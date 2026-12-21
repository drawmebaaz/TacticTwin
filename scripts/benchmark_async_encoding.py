"""Compare legacy and bounded encoder modes using REAL YOLO on the user's GPU.

Unlike the bundled mock benchmark, this script reports hardware-dependent times.
Quality settings (YOLO size, tracker, detections, optical flow) stay fixed.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import cv2
from argparse import Namespace
from pathlib import Path
from football_vision.pipeline import analyze


def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def run():
    parser=argparse.ArgumentParser(description='Benchmark v1.4 encoder overlap using real YOLO')
    parser.add_argument('--source',required=True)
    parser.add_argument('--frames',type=int,default=120)
    parser.add_argument('--model',default='yolo11n.pt')
    parser.add_argument('--device',choices=['auto','gpu','cpu'],default='auto')
    parser.add_argument('--output-dir',default='outputs/encoder_benchmark')
    args=parser.parse_args()
    src=Path(args.source)
    if not src.is_file():parser.error('Source video does not exist')
    if not 1<=args.frames<=30000:parser.error('--frames must be between 1 and 30000')
    import torch
    cuda=torch.cuda.is_available()
    if args.device=='gpu' and not cuda:parser.error('CUDA PyTorch is unavailable')
    device='0' if cuda and args.device!='cpu' else 'cpu'
    from ultralytics import YOLO
    model=YOLO(args.model)
    # Warm CUDA/model initialization outside timing; the pipeline resets trackers.
    cap=cv2.VideoCapture(str(src))
    try:
        ok,first=cap.read()
        if not ok:raise RuntimeError('Video has no decodable frames')
        model.track(first,persist=True,verbose=False,device=device,tracker='bytetrack.yaml',imgsz=640,conf=.20,iou=.50)
    finally:
        cap.release()
    root=Path(args.output_dir);root.mkdir(parents=True,exist_ok=True)
    trials=[]
    for name,queue in [('legacy',0),('overlap',2)]:
        output=root/f'{name}.mp4';csv_path=root/f'{name}.csv'
        opt=Namespace(source=str(src),output=str(output),csv=str(csv_path),
              model=args.model,device=device,tracker='bytetrack.yaml',imgsz=640,conf=.20,iou=.50,
              team_samples=12,possession_px=60,max_frames=args.frames,preview=False,
              class_map=None,calibration=None,browser_ready=True,filter_classes=True,
              fp16=False,camera_scale=1.0,camera_interval=1,prefetch_frames=2,encoder_queue=queue)
        print(f'Running {name} Quality mode...',flush=True)
        summary=analyze(opt,model=model)
        trials.append({'mode':name,'summary':summary,'csv_sha256':sha(csv_path),
                       'mp4_sha256':sha(output)})
    baseline,optimized=trials
    report={'device':device,'gpu':torch.cuda.get_device_name(0) if cuda and device=='0' else None,
        'source':str(src),'model':args.model,'frames':args.frames,
        'quality_settings':'YOLO 640 / FP32 / every frame / camera scale 1.0 / ByteTrack',
        'speedup_wall':round(baseline['summary']['processing_wall_s']/optimized['summary']['processing_wall_s'],3),
        'tracking_equal':baseline['csv_sha256']==optimized['csv_sha256'],
        'video_equal':baseline['mp4_sha256']==optimized['mp4_sha256'],
        'trials':trials,'warning':'Inference on your device determines real speedup; first run may include model warm-up. Byte equality is an exact-output check, not tracking accuracy evaluation.'}
    (root/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='trials'},indent=2))

if __name__=='__main__':run()
