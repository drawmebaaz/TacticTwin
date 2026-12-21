"""Optional on-device quality-vs-balanced benchmark; needs YOLO weights and actual video.

Never claims that model outputs are equivalent. Reports per-frame detection counts
and measured throughput; users should visually check ball and player tracks.
"""
from __future__ import annotations
import argparse,csv,json
from argparse import Namespace
from pathlib import Path
import cv2
from football_vision.pipeline import analyze


def main():
    cli=argparse.ArgumentParser(description='Benchmark TacticTwin 0.4 with real YOLO weights')
    cli.add_argument('--source',required=True)
    cli.add_argument('--model',default='yolo11n.pt')
    cli.add_argument('--max-frames',type=int,default=120)
    cli.add_argument('--device',default='auto',choices=['auto','gpu','cpu'])
    cli.add_argument('--out',default='outputs/performance_benchmark')
    a=cli.parse_args()
    if not Path(a.source).is_file():raise FileNotFoundError(a.source)
    if not 1<=a.max_frames<=30000:raise ValueError('Invalid number of frames')
    import torch
    cuda=torch.cuda.is_available()
    if a.device=='gpu' and not cuda:raise RuntimeError('CUDA PyTorch not available')
    device='0' if cuda and a.device!='cpu' else 'cpu'
    from ultralytics import YOLO
    model=YOLO(a.model)
    # Warm up once so the model download, initialization and CUDA compilation
    # do not contaminate the comparison of the two processing profiles.
    v=cv2.VideoCapture(a.source)
    ok,first=v.read();v.release()
    if not ok:raise ValueError('Cannot read the source video')
    model.track(first,persist=True,verbose=False,device=device,tracker='bytetrack.yaml',imgsz=640)
    root=Path(a.out);root.mkdir(parents=True,exist_ok=True)
    results={}
    for profile in ['quality','balanced']:
        is_balanced=profile=='balanced'
        out=root/(profile+'.mp4')
        args=Namespace(source=a.source,output=str(out),csv=str(root/(profile+'.csv')),
              model=a.model,device=device,tracker='bytetrack.yaml',imgsz=640,conf=.2,iou=.5,
              team_samples=12,possession_px=60,max_frames=a.max_frames,preview=False,
              class_map=None,calibration=None,browser_ready=True,filter_classes=True,
              fp16=bool(cuda and is_balanced),camera_scale=.5 if is_balanced else 1.0,
              camera_interval=1)
        print('Running:',profile,flush=True)
        results[profile]=analyze(args,model=model)
        with (root/(profile+'.csv')).open(newline='',encoding='utf-8') as fh:
            rows=list(csv.DictReader(fh))
        count={}
        for row in rows:
            key=row['role'];count[key]=count.get(key,0)+1
        results[profile]['detection_role_counts']=count
    q=results['quality']['effective_fps'];b=results['balanced']['effective_fps']
    report={'video':a.source,'model':a.model,'device':device,'gpu':torch.cuda.get_device_name(0) if cuda else None,
            'frames':a.max_frames,'speedup_balanced_vs_quality':round(b/q,3) if q>0 else None,
            'profiles':results,
            'warning':'Different precision/optical flow can change outputs. Detection counts alone do not establish tracking accuracy. Not real-match tactical validation.'}
    (root/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
