"""Video pipeline and command-line entrypoint."""
import argparse
import csv
import json
import logging
import time
from itertools import islice
from pathlib import Path
import cv2
import numpy as np
from .core import Detection, TeamClassifier, CameraMotion, PitchMapper, MovementStats, Possession, draw
from .video_writer import VideoSink, AsyncVideoSink
from .reader import VideoFrameReader
LOG=logging.getLogger(__name__)

def infer_class_map(model, custom_map=None):
    names=model.names
    if isinstance(names,list):names=dict(enumerate(names))
    mapping={}
    for k,v in names.items():
        label=str(v).lower().strip().replace('_',' ')
        if label in ('person','player','players','football player'):mapping[int(k)]='player'
        elif label in ('referee','ref','official'):mapping[int(k)]='referee'
        elif label in ('sports ball','ball','football','soccer ball'):mapping[int(k)]='ball'
    if custom_map:
        overrides=json.loads(Path(custom_map).read_text(encoding='utf-8'))
        for label,ids in overrides.items():
            if label not in ('player','ball','referee'):raise ValueError('Unknown class role: '+label)
            for idx in ids:mapping[int(idx)]=label
    if not any(v=='player' for v in mapping.values()):raise ValueError(f'No player class found: model names={names}. Supply --class-map')
    return mapping

def unpack_results(result,mapping):
    output=[]
    b=result.boxes
    if b is None or b.xyxy is None:return output
    if getattr(b,'data',None) is not None:
        if len(b.data)==0:return output
    elif len(b.xyxy.cpu().numpy())==0:return output
    # Ultralytics Boxes stores [xyxy, id, confidence, class] in one tensor.
    # One GPU->CPU transfer avoids four synchronizations per frame on CUDA.
    raw=getattr(b,'data',None)
    if raw is not None:
        data=raw.cpu().numpy()
        if data.ndim==2 and data.shape[1] in (6,7):
            boxes=data[:,:4]
            if data.shape[1]==7:
                ids=data[:,4].astype(int);conf=data[:,5];clss=data[:,6].astype(int)
            else:
                ids=np.full(len(boxes),-1,dtype=int)
                conf=data[:,4];clss=data[:,5].astype(int)
        else:
            raise ValueError('Unexpected Ultralytics bounding box tensor shape')
    else:
        boxes=b.xyxy.cpu().numpy()
        clss=b.cls.int().cpu().numpy()
        conf=b.conf.cpu().numpy()
        ids=b.id.int().cpu().numpy() if b.id is not None else np.full(len(boxes),-1)
    # Untracked detections get stable unique negative IDs per frame, excluded from stats.
    for j,(box,cls,score,tid) in enumerate(zip(boxes,clss,conf,ids)):
        kind=mapping.get(int(cls))
        if kind is not None:
            output.append(Detection(int(tid) if tid>=0 else -100000-j,kind,tuple(map(float,box)),float(score)))
    return output

def _tracked_frames(reader, model, track_args, batch_size, timings):
    """Feed consecutive images to one persistent tracker, including a short tail."""
    frames = iter(reader)
    while True:
        started = time.perf_counter()
        batch = list(islice(frames, batch_size))
        timings['decode_wait_s'] += time.perf_counter() - started
        if not batch:
            return
        started = time.perf_counter()
        images = [item[0] for item in batch]
        if len(images) == 1:
            results = model.track(images[0], **track_args)
        else:
            # An image list uses one tracker in order, unlike independent streams.
            results = model.track(images, batch=len(images), **track_args)
        timings['infer_s'] += time.perf_counter() - started
        yield from zip(batch, results, strict=True)
        # The background reader's end sentinel can be consumed only once.
        if len(batch) < batch_size:
            return


def analyze(args, model=None, progress=None):
    started=time.perf_counter()
    if model is None:
        from ultralytics import YOLO
        model=YOLO(args.model)
    source=str(args.source)
    cap=cv2.VideoCapture(int(source) if source.isdigit() and not Path(source).exists() else source)
    if not cap.isOpened():raise RuntimeError(f'Unable to open video: {source}')
    fps=float(cap.get(cv2.CAP_PROP_FPS))
    if not np.isfinite(fps) or fps<=0:fps=25.0
    w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if w<=0 or h<=0:
        cap.release();raise RuntimeError('Video dimensions unavailable')
    output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True)
    stats_path=Path(args.csv) if args.csv else output.with_suffix('.csv')
    stats_path.parent.mkdir(parents=True,exist_ok=True)
    summary_path=output.with_suffix('.json')
    # Validate model labels, calibration and performance arguments BEFORE opening
    # the video output. Invalid settings must not leak an FFmpeg process or cap.
    try:
        mapping=infer_class_map(model,args.class_map)
        camera_scale=float(getattr(args,'camera_scale',1.0))
        camera_interval=int(getattr(args,'camera_interval',1))
        prefetch_frames=int(getattr(args,'prefetch_frames',2))
        batch_size=int(getattr(args,'inference_batch',1))
        if not 1 <= batch_size <= 4:
            raise ValueError('inference_batch must be in [1,4]')
        if not (0<camera_scale<=1) or camera_interval<1:
            raise ValueError('Camera scale must be in (0,1], interval >=1')
        if not 0<=prefetch_frames<=8:
            raise ValueError('prefetch_frames must be in [0,8]')
        encoder_queue=int(getattr(args, 'encoder_queue', 0))
        if not 0<=encoder_queue<=8:
            raise ValueError('encoder_queue must be in [0,8]')
        pitch=PitchMapper(args.calibration)
    except Exception:
        cap.release()
        raise
    try:
        writer=VideoSink(output,fps,w,h,browser_ready=bool(getattr(args,'browser_ready',False)))
        if encoder_queue:
            writer=AsyncVideoSink(writer, max_pending=encoder_queue)
    except Exception:
        cap.release()
        raise
    # Limit NMS/tracker bookkeeping to relevant person, referee, and ball classes.
    relevant_classes=sorted(mapping)
    if getattr(model,'predictor',None) is not None:
        for tracker_instance in getattr(model.predictor,'trackers',[]):
            if hasattr(tracker_instance,'reset'):tracker_instance.reset()
    timings={'decode_wait_s':0.,'infer_s':0.,'team_s':0.,'camera_s':0.,
             'projection_s':0.,'drawing_s':0.,'writing_s':0.,'csv_s':0.,'finalize_s':0.}
    LOG.info('Class map: %s; CUDA device: %s',mapping,args.device)
    teams=TeamClassifier(min_samples=args.team_samples)
    camera=CameraMotion(scale=camera_scale,interval=camera_interval)
    movement=MovementStats(fps,calibrated=pitch.H is not None)
    possession=Possession(args.possession_px)
    frame_index=0;errors=0
    total_frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if args.max_frames:
        total_frames=min(total_frames,args.max_frames) if total_frames>0 else args.max_frames
    def prepare_frame(frame):
        # Optical flow only needs consecutive decoded images. Keep it on the
        # ordered reader and snapshot the offset before it advances again.
        started_camera = time.perf_counter()
        shift = camera.update(frame)
        timings['camera_s'] += time.perf_counter() - started_camera
        return frame, shift, camera.cumulative.copy()

    reader=VideoFrameReader(cap,max_frames=args.max_frames,prefetch=prefetch_frames,
                            prepare=prepare_frame)
    track_args=dict(persist=True,verbose=False,conf=args.conf,iou=args.iou,
                    imgsz=args.imgsz,device=args.device,tracker=args.tracker)
    if getattr(args,'filter_classes',False):track_args['classes']=relevant_classes
    if getattr(args,'fp16',False) and str(args.device)!='cpu':track_args['half']=True
    try:
        with stats_path.open('w',newline='',encoding='utf-8') as fh:
            csvwriter=csv.writer(fh)
            csvwriter.writerow(['frame','time_s','track_id','role','team','confidence','x1','y1','x2','y2','pitch_x_m','pitch_y_m','speed','distance','units','has_ball'])
            for (frame, shift, offset), result in _tracked_frames(reader, model, track_args, batch_size, timings):
                detected=unpack_results(result,mapping)
                players=[p for p in detected if p.kind=='player']
                refs=[p for p in detected if p.kind=='referee']
                balls=[p for p in detected if p.kind=='ball']
                start_team=time.perf_counter()
                teams.observe(frame,players)
                timings['team_s']+=time.perf_counter()-start_team
                start_projection=time.perf_counter()
                projected={}
                if pitch.H is not None:
                    objects=[p for p in detected if p.kind in ('player','ball')]
                    coords=[p.center() if p.kind=='ball' else p.foot() for p in objects]
                    projected={id(p):pos for p,pos in zip(objects,pitch.project_many(coords))}
                movement.update([p for p in players if p.track_id>=0],frame_index,pitch,
                                offset,projected_positions=projected)
                timings['projection_s']+=time.perf_counter()-start_projection
                ball=max(balls,key=lambda d:d.confidence) if balls else None
                possession.update(players,ball)
                start_draw=time.perf_counter()
                annotated=draw(frame,players,refs,balls,movement,possession,shift,frame_index,fps,pitch)
                timings['drawing_s']+=time.perf_counter()-start_draw
                start_write=time.perf_counter()
                writer.write(annotated)
                timings['writing_s']+=time.perf_counter()-start_write
                start_csv=time.perf_counter()
                for p in detected:
                    x1,y1,x2,y2=p.xyxy
                    point=projected.get(id(p)) if p.kind in ('player','ball') else None
                    csvwriter.writerow([frame_index,round(frame_index/fps,3),p.track_id,p.kind,p.team,round(p.confidence,4),round(x1,1),round(y1,1),round(x2,1),round(y2,1),*([round(v,3) for v in point] if point is not None else ['','']),round(movement.speed[p.track_id],3) if p.kind=='player' else '',round(movement.distance[p.track_id],3) if p.kind=='player' else '','m/s & m' if pitch.H is not None else 'px/s & px',int(p.track_id==possession.owner and p.kind=='player')])
                timings['csv_s']+=time.perf_counter()-start_csv
                frame_index+=1
                if progress is not None and (frame_index==1 or frame_index%10==0 or frame_index==total_frames):
                    progress(frame_index,total_frames)
                if frame_index%100==0:LOG.info('Processed %d frames (%.1f sec)',frame_index,frame_index/fps)
                if args.preview:
                    cv2.imshow('Football Vision (press q to quit)',annotated)
                    if cv2.waitKey(1)&0xff==ord('q'):break
    finally:
        reader.close()
        cap.release()
        start_finalize=time.perf_counter()
        try:
            writer.release()
        finally:
            timings['finalize_s']+=time.perf_counter()-start_finalize
        if args.preview:cv2.destroyAllWindows()
    summary={'processing_wall_s':round(time.perf_counter()-started,3),'effective_fps':round(frame_index/max(time.perf_counter()-started,1e-6),2),'stages_s':{k:round(v,3) for k,v in timings.items()},'browser_ready':writer.browser_ready,'decoder_prefetch_frames':prefetch_frames,'encoder_queue_frames':encoder_queue,'frames':frame_index,'fps':fps,'input':source,'output':str(output),'csv':str(stats_path),'calibrated':pitch.H is not None,'speed_units':'m/s' if pitch.H is not None else 'px/s','distance_units':'m' if pitch.H is not None else 'px','possession_team_frames':possession.counts.tolist(),'possession_unknown_frames':possession.unknown,'possession_percent_known_frames':possession.percentages(),'distances_by_track':{str(k):round(v,2) for k,v in movement.distance.items()},'warning':'Possession is a proximity estimate, not ground truth. Fixed-camera calibration required for metre measurements; moving broadcasts need per-frame pitch registration.'}
    summary['inference_batch'] = batch_size
    summary_path.write_text(json.dumps(summary,indent=2),encoding='utf-8')
    LOG.info('Done: %s, %s, %s',output,stats_path,summary_path)
    return summary

def make_parser():
    p=argparse.ArgumentParser(description='Football analysis with YOLO and OpenCV')
    p.add_argument('--source',required=True,help='Path to match video or webcam index')
    p.add_argument('--output',default='outputs/analysis.mp4')
    p.add_argument('--csv',default=None)
    p.add_argument('--model',default='yolo11n.pt',help='YOLO pretrained weights or custom football weights')
    p.add_argument('--class-map',default=None,help='Optional JSON mapping player/ball/referee roles to class IDs')
    p.add_argument('--calibration',default=None,help='Fixed-camera image-to-pitch calibration JSON')
    p.add_argument('--device',default='0',help='0 for NVIDIA GPU; cpu for CPU')
    p.add_argument('--tracker',default='bytetrack.yaml',choices=['bytetrack.yaml','botsort.yaml'])
    p.add_argument('--imgsz',type=int,default=640)
    p.add_argument('--conf',type=float,default=.2)
    p.add_argument('--iou',type=float,default=.5)
    p.add_argument('--team-samples',type=int,default=12)
    p.add_argument('--possession-px',type=float,default=60)
    p.add_argument('--max-frames',type=int,default=0)
    p.add_argument('--preview',action='store_true')
    p.add_argument('--encoder-queue',type=int,default=0,help='Overlap video encoding in a bounded worker thread (0=legacy)')
    p.add_argument('--browser-ready',action='store_true',help='Encode directly to browser-ready H.264 using local FFmpeg')
    p.add_argument('--filter-classes',action='store_true',help='Track only player/referee/ball classes')
    p.add_argument('--fp16',action='store_true',help='Use CUDA half precision (small numerical differences possible)')
    p.add_argument('--camera-scale',type=float,default=1.0,help='Optical-flow image scale; 0.5 faster, approximate camera shift')
    p.add_argument('--camera-interval',type=int,default=1,help='Compute optical flow every N frames; approximates camera movement')
    return p

def main():
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    args=make_parser().parse_args()
    analyze(args)
if __name__=='__main__':main()
