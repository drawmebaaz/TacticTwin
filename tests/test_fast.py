"""v0.4 performance improvements: accuracy-preserving default and fast options."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from types import SimpleNamespace
import cv2
import numpy as np
import pytest

from football_vision.core import CameraMotion
from football_vision.pipeline import unpack_results, analyze
from football_vision.video_writer import VideoSink,ffmpeg_binary
from tactictwin.video_ui import run_video_pipeline


class Transfer:
    def __init__(self,data):self.arr=np.asarray(data);self.calls=0
    def cpu(self):self.calls+=1;return self
    def numpy(self):return self.arr
    def int(self):return Transfer(self.arr.astype(int))
    def __len__(self):return len(self.arr)


def test_boxes_data_gpu_transfer_only_once():
    data=Transfer([[20,10,40,100,8,0.95,0],[44,75,50,82,9,0.7,32]])
    # No .cpu() access is needed on xyxy if Boxes.data is available.
    xy=Transfer([[20,10,40,100],[44,75,50,82]])
    result=SimpleNamespace(boxes=SimpleNamespace(data=data,xyxy=xy))
    found=unpack_results(result,{0:'player',32:'ball'})
    assert [(d.kind,d.track_id) for d in found]==[('player',8),('ball',9)]
    assert data.calls==1
    assert xy.calls==0


def test_untracked_tensor_layout():
    data=Transfer([[10,10,30,90,.8,0]])
    result=SimpleNamespace(boxes=SimpleNamespace(data=data,xyxy=Transfer([[10,10,30,90]])))
    found=unpack_results(result,{0:'player'})
    assert len(found)==1 and found[0].track_id<0


def test_camera_downscale_approximates_translation():
    rng=np.random.default_rng(7)
    frame=rng.integers(0,256,(280,400,3),dtype=np.uint8)
    shifted=np.roll(frame,4,axis=1)
    cam=CameraMotion(scale=.5,interval=1)
    cam.update(frame);delta=cam.update(shifted)
    assert abs(delta[0]-4)<1.5
    assert abs(delta[1])<1.5


def test_camera_interval_preserves_full_scale_default():
    camera=CameraMotion()
    assert camera.scale==1 and camera.interval==1
    tiny=np.zeros((40,40,3),np.uint8)
    assert np.allclose(camera.update(tiny),[0,0])
    half=CameraMotion(scale=.5,interval=3)
    for _ in range(7): assert np.isfinite(half.update(tiny)).all()


class FakeYOLO:
    names={0:'person',32:'sports ball',2:'car'}
    def __init__(self):self.kwargs=[]
    def track(self,frame,**kw):
        self.kwargs.append(kw)
        box=SimpleNamespace(data=Transfer([[10,10,38,82,10,.91,0],
                                            [90,20,122,88,11,.89,0],
                                            [10,79,17,85,12,.76,32]]),
                            xyxy=Transfer([[10,10,38,82],[90,20,122,88],[10,79,17,85]]))
        return [SimpleNamespace(boxes=box)]


def make_video(tmp_path,frames=5):
    filename=tmp_path/'video.mp4'
    v=cv2.VideoWriter(str(filename),cv2.VideoWriter_fourcc(*'mp4v'),10,(160,120))
    assert v.isOpened()
    for i in range(frames):
        img=np.full((120,160,3),(20,80,15),np.uint8)
        cv2.circle(img,(i*3+25,40),16,(20,15,220),-1)
        v.write(img)
    v.release()
    return filename


@pytest.mark.parametrize('count', [5, 7, 8])
def test_cpu_batch_preserves_frame_order_and_motion(tmp_path, count, monkeypatch):
    class BatchDetector(FakeYOLO):
        def track(self, images, **kwargs):
            frames = images if isinstance(images, list) else [images]
            assert kwargs.get('batch', 1) == len(frames)
            assert kwargs['persist']
            return [FakeYOLO.track(self, frame, **kwargs)[0] for frame in frames]

    def translate(camera, frame):
        camera.cumulative[0] += 1
        return np.array([1., 0.])

    monkeypatch.setattr(CameraMotion, 'update', translate)
    src = make_video(tmp_path, frames=count)
    outputs = []
    for size in (1, 4):
        detector = BatchDetector()
        result = run_video_pipeline(src, tmp_path / str(size), max_frames=count + 1,
                                    injected_model=detector, profile='balanced', inference_batch=size)
        assert result['summary']['frames'] == count
        assert detector.kwargs[0].get('batch', 1) == size
        with open(result['csv_path'], newline='') as fh:
            rows = list(csv.DictReader(fh))
        assert [int(r['frame']) for r in rows[::3]] == list(range(count))
        assert float(rows[-3]['distance']) == count - 1
        outputs.append(rows)
    assert outputs[0] == outputs[1]


def test_h264_one_pass_writes_playable_file(tmp_path):
    if ffmpeg_binary() is None:pytest.skip('FFmpeg not available')
    dest=tmp_path/'one_pass.mp4'
    sink=VideoSink(dest,10,160,120,browser_ready=True)
    for _ in range(5):sink.write(np.full((120,160,3),(100,10,40),np.uint8))
    ready=sink.browser_ready
    sink.release()
    assert ready
    cap=cv2.VideoCapture(str(dest))
    assert cap.isOpened()
    decoded=0
    while True:
        ok,_=cap.read()
        if not ok:break
        decoded+=1
    cap.release()
    assert decoded==5


def test_quality_and_balanced_preserve_frame_count_and_boxes(tmp_path):
    src=make_video(tmp_path,frames=8)
    outputs=[]
    for profile in ('quality','balanced'):
        fake=FakeYOLO()
        result=run_video_pipeline(src,tmp_path/profile,device='cpu',max_frames=8,
                                  injected_model=fake,profile=profile,browser_ready=True)
        assert result['summary']['frames']==8
        assert len(fake.kwargs)==8
        assert all(kw.get('classes')==[0,32] for kw in fake.kwargs)
        assert all(kw['imgsz']==640 for kw in fake.kwargs)
        assert not any(kw.get('half',False) for kw in fake.kwargs)
        assert result['summary']['processing_wall_s']>0
        assert result['summary']['effective_fps']>0
        assert Path(result['video_path']).is_file()
        assert Path(result['csv_path']).is_file()
        with open(result['csv_path'],newline='') as f:
            outputs.append(list(csv.DictReader(f)))
    assert len(outputs[0])==len(outputs[1])==8*3
    for r1,r2 in zip(*outputs):
        assert (r1['frame'],r1['role'],r1['track_id'],r1['x1'],r1['y1']) == \
               (r2['frame'],r2['role'],r2['track_id'],r2['x1'],r2['y1'])


def test_invalid_profile_rejected(tmp_path):
    src=make_video(tmp_path,frames=1)
    with pytest.raises(ValueError,match='profile'):
        run_video_pipeline(src,tmp_path/'bad',profile='unknown',injected_model=FakeYOLO())
