import json
from types import SimpleNamespace
import numpy as np
import pytest
cv2=pytest.importorskip("cv2")
from football_vision.core import Detection, TeamClassifier, CameraMotion, PitchMapper, MovementStats, Possession
from football_vision.pipeline import analyze, infer_class_map

def test_foot_and_possession():
    p=Detection(5,'player',(20,20,40,100),team=1)
    ball=Detection(8,'ball',(27,90,32,95))
    assert p.foot()==(30,100)
    obj=Possession(20)
    assert obj.update([p],ball)==(5,1)
    assert obj.percentages()==[0.,100.]
    assert obj.update([p],None)==(None,None)
    assert obj.unknown==1

def test_homography(tmp_path):
    d={'image_points':[[0,0],[100,0],[100,100],[0,100]],'pitch_points_m':[[0,0],[105,0],[105,68],[0,68]]}
    path=tmp_path/'points.json';path.write_text(json.dumps(d))
    mapper=PitchMapper(path)
    assert np.allclose(mapper.project((50,50)),(52.5,34),atol=.01)
    stats=MovementStats(10,True)
    p=Detection(1,'player',(0,0,10,10))
    stats.update([p],0,mapper,np.zeros(2))
    p.xyxy=(10,0,20,10)
    stats.update([p],10,mapper,np.zeros(2))
    assert 0<stats.distance[1]<12

def test_jersey_clustering():
    frame=np.full((200,300,3),(0,120,0),np.uint8)
    frame[30:90,20:70]=(240,40,20)
    frame[30:90,150:200]=(20,40,230)
    a=Detection(1,'player',(20,30,70,160))
    b=Detection(2,'player',(150,30,200,160))
    # Ensure tops of the players in first half of frame contain distinct kits
    frame[30:92,20:70]=(240,40,20)
    frame[30:92,150:200]=(20,40,230)
    team=TeamClassifier(min_samples=6)
    for _ in range(5):team.observe(frame,[a,b])
    assert a.team in (0,1) and b.team in (0,1) and a.team!=b.team

def test_camera_initialization():
    camera=CameraMotion()
    assert np.allclose(camera.update(np.zeros((40,40,3),np.uint8)),(0,0))
    assert np.allclose(camera.update(np.zeros((40,40,3),np.uint8)),(0,0))

def test_class_map(tmp_path):
    obj=SimpleNamespace(names={0:'person',32:'sports ball'})
    assert infer_class_map(obj)=={0:'player',32:'ball'}
    p=tmp_path/'map.json';p.write_text('{"referee": [4]}')
    assert infer_class_map(obj,p)[4]=='referee'

class FakeTensor:
    def __init__(self,arr):self.arr=np.asarray(arr)
    def cpu(self):return self
    def numpy(self):return self.arr
    def int(self):return FakeTensor(self.arr.astype('int32'))
class MockYOLO:
    names={0:'person',32:'sports ball'}
    def track(self, frame, **kwargs):
        boxes=SimpleNamespace(xyxy=FakeTensor([[10,10,32,86],[100,20,125,95],[15,78,20,83]]),cls=FakeTensor([0,0,32]),conf=FakeTensor([.9,.89,.7]),id=FakeTensor([1,2,3]))
        return [SimpleNamespace(boxes=boxes)]

def test_end_to_end(tmp_path):
    path=tmp_path/'input.mp4'
    writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),10,(160,120))
    assert writer.isOpened()
    for n in range(8):
        img=np.full((120,160,3),(0,90,0),dtype=np.uint8)
        cv2.rectangle(img,(10,10),(32,86),(255,0,0),-1)
        cv2.rectangle(img,(100,20),(125,95),(0,0,255),-1)
        writer.write(img)
    writer.release()
    args=SimpleNamespace(source=str(path),output=str(tmp_path/'out.mp4'),csv=None,model='unused',class_map=None,calibration=None,device='cpu',tracker='bytetrack.yaml',imgsz=640,conf=.2,iou=.5,team_samples=4,possession_px=60,max_frames=8,preview=False)
    result=analyze(args,model=MockYOLO())
    assert result['frames']==8
    assert (tmp_path/'out.mp4').stat().st_size>100
    assert (tmp_path/'out.csv').stat().st_size>100
    assert (tmp_path/'out.json').exists()
