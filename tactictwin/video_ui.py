"""Streamlit-independent local video import glue, testable without Streamlit or YOLO.

Video-to-metres requires user-supplied fixed-camera calibration; uncalibrated
pixel boxes remain video-only. Processing is done in bounded frame counts.
"""
from __future__ import annotations
from argparse import Namespace
from pathlib import Path
import json
import shutil
import subprocess
from typing import Callable
import cv2
import numpy as np
from .vision_adapter import load_football_vision_csv
from .schema import save_jsonl

SUPPORTED_EXTENSIONS={'.mp4','.mov','.avi','.mkv','.m4v'}


def probe_video(filename):
    cap=cv2.VideoCapture(str(filename))
    try:
        if not cap.isOpened():raise ValueError('Video codec unsupported or file cannot be opened by OpenCV')
        fps=float(cap.get(cv2.CAP_PROP_FPS))
        n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if width<=0 or height<=0:raise ValueError('Invalid video dimensions')
        ok,first=cap.read()
        if not ok:raise ValueError('Video opened, but could not decode its first frame')
        fps=fps if 1<=fps<=120 else 25.
        return {'fps':fps,'frames':n,'width':width,'height':height,
                'duration_s':round(n/fps,1) if n else None,'first_frame_bgr':first}
    finally:cap.release()


def safe_video_extension(filename):
    suffix=Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError('Unsupported video format (use MP4, MOV, AVI, MKV or M4V)')
    return suffix


def validate_calibration(data:dict,width:int,height:int)->dict:
    if not isinstance(data,dict):raise ValueError('Use a calibration JSON object')
    src=np.asarray(data.get('image_points',[]),dtype=np.float64)
    dst=np.asarray(data.get('pitch_points_m',[]),dtype=np.float64)
    if src.shape!=dst.shape or src.ndim!=2 or src.shape[1]!=2 or src.shape[0]<4:
        raise ValueError('Need at least four matching 2D pixel and pitch-coordinate landmarks')
    if not (np.isfinite(src).all() and np.isfinite(dst).all()):
        raise ValueError('Calibration contains invalid or infinite coordinates')
    if (src[:,0]<0).any() or (src[:,0]>=width).any() or (src[:,1]<0).any() or (src[:,1]>=height).any():
        raise ValueError('Pixel reference point outside video')
    if (abs(dst[:,0])>52.5).any() or (abs(dst[:,1])>34).any():
        raise ValueError('Pitch points must use CENTERED 105 x 68 m coordinates')
    # Degenerate collinear calibrations must be rejected explicitly.
    if np.linalg.matrix_rank(src-src.mean(axis=0))<2 or np.linalg.matrix_rank(dst-dst.mean(axis=0))<2:
        raise ValueError('Cannot calibrate from collinear reference points')
    if len(src)==4:
        H=cv2.getPerspectiveTransform(src.astype(np.float32),dst.astype(np.float32))
    else:
        H,_=cv2.findHomography(src,dst,cv2.RANSAC)
    if H is None or not np.isfinite(H).all() or abs(float(np.linalg.det(H)))<1e-12:
        raise ValueError('Degenerate pitch projection')
    # Mean reprojection error detects contradictory >4 correspondences.
    rep=cv2.perspectiveTransform(src.reshape(-1,1,2).astype(np.float32),H).reshape(-1,2)
    median=float(np.median(np.linalg.norm(rep-dst,axis=1)))
    if median>3:raise ValueError(f'Calibration inconsistent: median error {median:.1f} metres')
    return {'image_points':src.tolist(),'pitch_points_m':dst.tolist(),
            'pitch_length_m':105.0,'pitch_width_m':68.0,'median_reprojection_error_m':round(median,3),
            'warning':'Only valid while the camera viewpoint stays fixed. Broadcast cuts/pans require per-frame calibration.'}


def ensure_browser_mp4(source:Path)->tuple[Path,str]:
    """Try to make H.264 MP4 via a local FFmpeg, never require the internet."""
    try:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError,RuntimeError):
        exe=shutil.which('ffmpeg')
    if not exe:return source,'MP4 uses OpenCV mp4v, which some browsers cannot preview; use download.'
    out=source.with_name(source.stem+'_browser.mp4')
    try:
        p=subprocess.run([exe,'-hide_banner','-loglevel','error','-y','-i',str(source),
                         '-c:v','libx264','-preset','veryfast','-crf','25','-pix_fmt','yuv420p',
                         '-movflags','+faststart',str(out)],capture_output=True,text=True,timeout=900)
        if p.returncode or not out.is_file() or out.stat().st_size==0:
            return source,'H.264 transcode unavailable; video is downloadable.'
        return out,'H.264 browser-compatible video ready.'
    except (OSError,subprocess.TimeoutExpired):
        return source,'H.264 transcode unavailable; video is downloadable.'


def run_video_pipeline(input_path,output_dir,model='yolo11n.pt',device='cpu',
                       max_frames=300,confidence=.2,calibration=None,progress=None,
                       injected_model=None,team0='home',team1='away',home_attacks=1,
                       profile='quality',browser_ready=False,inference_batch=1):
    """Process user video, optionally export canonical pitch states if calibrated.

    Max 1<=frames<=30000 to prevent accidentally processing multi-hour uploads.
    Returns lightweight file locations + quality warnings.
    """
    if not 1<=int(max_frames)<=30000:raise ValueError('max_frames out of bounds')
    if profile not in ('quality','balanced','fast'):
        raise ValueError('profile must be quality, balanced or fast')
    # Balanced preserves full 640-pixel YOLO and every video frame. Optional
    # half precision and reduced optical flow can produce small differences.
    opts={'quality':dict(imgsz=640,camera_scale=1.,camera_interval=1),
          'balanced':dict(imgsz=640,camera_scale=.5,camera_interval=1),
          'fast':dict(imgsz=512,camera_scale=.5,camera_interval=2)}[profile]
    use_fp16=profile!='quality' and str(device)!='cpu'
    if home_attacks not in (-1,1):raise ValueError('home_attacks must be ±1')
    input_path=Path(input_path);output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    from football_vision.pipeline import analyze
    args=Namespace(source=str(input_path),output=str(output_dir/'annotated.mp4'),
                   csv=str(output_dir/'tracks.csv'),model=str(model),device=device,
                   tracker='bytetrack.yaml',imgsz=opts['imgsz'],conf=float(confidence),iou=.5,
                   class_map=None,calibration=str(calibration) if calibration else None,
                   team_samples=12,possession_px=60,max_frames=int(max_frames),preview=False,
                   browser_ready=bool(browser_ready),filter_classes=True,fp16=use_fp16,
                   camera_scale=opts['camera_scale'],camera_interval=opts['camera_interval'],
                   prefetch_frames=max(2, inference_batch), encoder_queue=2, inference_batch=inference_batch)
    summary=analyze(args,model=injected_model,progress=progress)
    result={'summary':summary,'performance_profile':profile,'video_path':str(output_dir/'annotated.mp4'),
            'csv_path':str(output_dir/'tracks.csv'),'states_path':None,'warnings':[]}
    if calibration:
        try:
            audit={}
            states=load_football_vision_csv(result['csv_path'],input_path.stem,team0,team1,
                                            fps=summary['fps'],origin='centered',audit=audit)
            if audit.get('outside'):
                result['warnings'].append(f"Excluded {audit['outside']} off-pitch detections. Check the calibration.")
            if not any(any(len(f.eligible_receivers(p.id)) for p in f.players) for f in states):
                result['warnings'].append('No pair of teammates found. Check the calibration or use a wider view.')
            from dataclasses import replace
            states=[replace(f,home_attacks=home_attacks) for f in states]
            result['states_path']=str(output_dir/'states.jsonl')
            save_jsonl(states,result['states_path'])
            result['state_count']=len(states)
        except ValueError as exc:
            result['warnings'].append('Tactical conversion unavailable: '+str(exc))
    else:
        result['warnings'].append('No calibration: video overlays only. Pitch tactical recommendations require metre-scale coordinates.')
    result['warnings'].append('Team identification is unsupervised jersey clustering; manually verify home/away and referee identities.')
    result['warnings'].append('Possession and ball tracking may fail with ordinary COCO YOLO weights; manually inspect outputs.')
    return result
