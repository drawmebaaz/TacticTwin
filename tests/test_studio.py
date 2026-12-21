"""Regression contracts for the 2.0 app. All fixture labels are synthetic."""
import json
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tactictwin.moments import shortlist
from tactictwin.schema import Frame,Player,frame_to_dict
from tactictwin.simulate import simulate_pass
from tactictwin.video_ui import validate_calibration
from tactictwin.vision_adapter import load_football_vision_csv
from webapp import server

def frame():
    return Frame("M", 3, 1, 25, (
        Player("10","home",0,0),Player("9","home",14,0,3,0),
        Player("4","away",3,9)),(0,0),"10")

def test_moving_receiver_and_ball_meet():
    result=simulate_pass(frame(),"9",policy="static")
    final=result['steps'][-1]
    assert result['reached_receiver'] and final.player('9').x>16.5
    assert final.player('9').distance_to(*final.ball)<.05

def test_pressure_shortlist_separates_match_period_and_time():
    f=frame()
    rows=[f, replace(f,frame=4),replace(f,period=2),replace(f,frame=54),
          replace(f,match_id='B'),replace(f,frame=77,possession_id=None)]
    chosen=shortlist(rows)
    assert [s['index'] for s in chosen]==[0,2,3,4]
    assert chosen[0]['carrier']=='10'
    assert not shortlist([replace(f,players=f.players[:2])])

def test_studio_is_default_and_classic_remains():
    with TestClient(server.app) as client:
        home=client.get('/').text
        assert 'studio/main.mjs' in home and 'cinema.css' not in home
        assert 'cinema.css' in client.get('/classic').text
        for path in (Path('webapp')/'studio').rglob('*'):
            if path.is_file():
                r=client.get('/'+path.relative_to('webapp').as_posix())
                assert r.status_code==200
                if path.suffix=='.mjs':
                    assert 'javascript' in r.headers['content-type']
        assert 'videoFile' in home and 'calFrame' in home and 'scrub' in home

def test_moments_api():
    with TestClient(server.app) as c:
        data=c.get('/api/datasets/demo/moments').json()['moments']
        assert 1<=len(data)<=6
        for m in data:
            f=c.get('/api/datasets/demo/frame',params={'index':m['index']}).json()
            assert m['carrier']==f['frame']['possession_id']
            assert m['nearest_m']==round(f['pressure']['nearest_defender_m'],2)

def test_calibration_example_and_format():
    validate_calibration(json.loads(Path('examples/calibration_EXAMPLE.json').read_text()),1280,720)
    with pytest.raises(ValueError):validate_calibration([],1280,720)

@pytest.mark.parametrize("field,value",[('ball',[1]),('match_id',{}),('fps',float('inf')),('pitch_length',100000)])
def test_malformed_import(field,value,tmp_path,monkeypatch):
    monkeypatch.setattr(server,'RUNS',tmp_path)
    d=frame_to_dict(frame());d[field]=value
    r=TestClient(server.app).post('/api/datasets/import',files={'file':('f.jsonl',json.dumps(d))})
    assert r.status_code==422

def test_track_velocity_and_ball_confidence(tmp_path):
    p=tmp_path/'tracks.csv'
    p.write_text('frame,track_id,role,team,pitch_x_m,pitch_y_m,has_ball,confidence\n'
                 '0,1,player,0,0,0,1,.8\n1,1,player,0,.2,0,1,.9\n'
                 '1,2,ball,-1,2,1,0,.9\n1,3,ball,-1,3,4,0,.3\n'
                 '2,1,player,0,30,0,0,.9\n2,5,player,1,70,2,0,.5\n')
    audit={}
    states=load_football_vision_csv(p,'T','home','away',fps=25,audit=audit)
    assert [f.players[0].vx for f in states]==[0,5,0]
    assert states[1].ball==(2.,1.) and audit['outside']==1
    with pytest.raises(ValueError):load_football_vision_csv(p,'T','home','away')

def test_completed_result_hides_local_paths():
    j={'output_dir':'private','result':{'summary':{'output':'private','frames':2}}}
    assert server._safe_job(j)=={'result':{'summary':{'frames':2}}}
    assert 'output' in j['result']['summary']
