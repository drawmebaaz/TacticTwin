"""Regression tests for the v1.4 quality-preserving performance path."""
from __future__ import annotations
import csv
from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace
import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from football_vision.pipeline import analyze
from tactictwin.schema import load_jsonl
from tactictwin.spatial import pass_options
from tactictwin.advisor import recommendations
from webapp.server import _snapshot, app

class _Tensor:
    def __init__(self, a): self.a=np.asarray(a,np.float32)
    def cpu(self):return self
    def numpy(self):return self.a
    def __len__(self):return len(self.a)

class _Detector:
    names={0:'person', 32:'sports ball'}
    def track(self, frame, **kwargs):
        t=_Tensor([[12,10,32,76,1,.9,0], [64,12,89,81,2,.84,0],
                   [120,11,142,76,3,.83,0], [40,67,48,75,4,.71,32]])
        return [SimpleNamespace(boxes=SimpleNamespace(data=t,xyxy=t))]

def test_tactical_snapshot_matches_independent_existing_model():
    frame=list(load_jsonl('data/demo/states.jsonl',max_frames=21))[-1]
    actual=_snapshot(frame,20,90)
    assert actual['options']==pass_options(frame)
    assert actual['recommendations']==recommendations(frame, limit=10)
    assert actual['frame']['players'][0]['id'] == frame.players[0].id


def test_async_encoder_preserves_csv_and_mp4_bytes(tmp_path):
    source=tmp_path/'source.mp4'
    out=cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'mp4v'),12,(192,128))
    assert out.isOpened()
    for i in range(12):
        frame=np.full((128,192,3),(38+i*2,79,42),np.uint8)
        cv2.rectangle(frame,(10+i,15),(35+i,100),(135,75,140),-1)
        out.write(frame)
    out.release()
    outputs=[]
    for queue in (0,2):
        destination=tmp_path/f'out_{queue}.mp4'
        args=Namespace(source=str(source),output=str(destination),csv=str(tmp_path/f'out_{queue}.csv'),
                       model='unused',class_map=None,calibration=None,device='cpu',tracker='bytetrack.yaml',
                       imgsz=640,conf=.2,iou=.5,team_samples=12,possession_px=60,max_frames=12,
                       preview=False,browser_ready=True,filter_classes=True,fp16=False,
                       camera_scale=1.0,camera_interval=1,prefetch_frames=2,encoder_queue=queue)
        cv2.setRNGSeed(11)
        result=analyze(args,model=_Detector())
        assert result['frames']==12
        assert result['encoder_queue_frames']==queue
        outputs.append((destination.read_bytes(),Path(args.csv).read_bytes()))
    assert outputs[0]==outputs[1]


def test_async_writer_error_propagates_without_deadlock():
    from football_vision.video_writer import AsyncVideoSink
    class BrokenSink:
        browser_ready=False
        released=False
        def write(self, frame):raise OSError('injected encoder failure')
        def release(self):self.released=True
    broken=BrokenSink()
    writer=AsyncVideoSink(broken,max_pending=1)
    writer.write(np.zeros((3,3,3),np.uint8))
    with pytest.raises(RuntimeError,match='Background encoder'):
        writer.release()
    assert broken.released


def test_frontend_lightweight_start_and_incremental_simulation():
    static=Path('webapp/static')
    js=(static/'app.js').read_text(encoding='utf-8')
    assert 'function prepareSimPitch(' in js
    assert 'function fastSimPitch(' in js
    assert 'fastSimPitch({...base,players' in js
    assert "state.simFastCache=null" in js
    init=js[js.index('function init(){'):]
    assert 'loadHardware()' not in init
    assert 'loadDatasetList()' not in init
    with TestClient(app) as c:
        assert c.get('/api/health').json()['version']=='2.0.0'
        assert c.get('/api/datasets/demo/frame?index=20').status_code==200
