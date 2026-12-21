import csv
import json
from dataclasses import replace
import numpy as np
import pytest
from tactictwin.schema import Player,Frame,frame_from_dict,frame_to_dict,save_jsonl,load_jsonl
from tactictwin.synthetic import generate,write_demo
from tactictwin.spatial import pass_options,pass_features,expected_threat,FEATURE_NAMES,pressure_on_carrier
from tactictwin.counterfactual import move_player,defender_response,compare_scenarios
from tactictwin.supervision import build_examples,load_labels,to_xy
from tactictwin.skillcorner import load_skillcorner,find_match_files
from tactictwin.evaluation import metrics,expected_calibration_error
from tactictwin.visualize import save_pitch
from tactictwin.csv_adapter import import_tracker_csv


def small_frame():
    return Frame('m1',20,1,10.,(Player('a','home',-8,0),Player('b','home',10,6),
         Player('c','away',2,2),Player('d','away',20,14)),(-8,0),'a',1,105,68,True,'test')


def test_roundtrip(tmp_path):
    f=small_frame(); path=tmp_path/'frames.jsonl';save_jsonl([f],path)
    assert list(load_jsonl(path))==[f]


def test_no_duplicate_ids():
    f=small_frame()
    with pytest.raises(ValueError,match='Duplicate'):
        replace(f,players=f.players+(f.players[0],)).validate()


def test_geometry_direction():
    f=small_frame()
    assert expected_threat(f,30,0,'home') > expected_threat(f,-30,0,'home')
    assert expected_threat(f,-30,0,'away') > expected_threat(f,30,0,'away')


def test_options_features():
    f=small_frame();x=pass_features(f,'a','b')
    assert len(x)==len(FEATURE_NAMES) and np.isfinite(x).all()
    options=pass_options(f)
    assert len(options)==1 and 0<options[0]['score']<1
    assert options[0]['score_kind']=='uncalibrated'
    assert pressure_on_carrier(f)['nearest_defender_m'] is not None


def test_invalid_pass():
    with pytest.raises(ValueError):pass_features(small_frame(),'a','c')


def test_movement_envelope():
    f=small_frame()
    with pytest.raises(ValueError,match='impossible'):
        move_player(f,'b',30,20,horizon_s=1)
    changed=move_player(f,'b',12,7,horizon_s=1)
    assert changed.player('b').provenance=='hypothetical'
    assert f.player('b').x==10


def test_response_and_comparison():
    f=small_frame();edited=move_player(f,'b',12,6)
    moved=defender_response(f,edited,'b','marker_follows')
    assert any(p.provenance=='simulated' for p in moved.players)
    res=compare_scenarios(f,'b',12,6,'lane_cover')
    assert 'NOT A CAUSAL EFFECT' in res['assumptions']['label']
    assert 'delta_score' in res['changes'][0]


def test_outside_pitch_rejected():
    with pytest.raises(ValueError,match='outside field'):
        move_player(small_frame(),'b',200,4)


def test_synthetic_generator_and_alignment(tmp_path):
    states,labels=write_demo(tmp_path,frames_per_match=30)
    frames=list(load_jsonl(states)); rows=load_labels(labels)
    assert len(frames)==90 and len(rows)>0
    examples,skipped=build_examples(frames,rows)
    assert len(examples)==len(rows)
    assert all(x['decision_frame']<=x['release_frame']-2 for x in examples)
    x,y,g=to_xy(examples)
    assert x.shape[1]==len(FEATURE_NAMES)


def test_guard_prevents_release_leakage():
    f=small_frame()
    x=replace(f,frame=19)
    label=[dict(match_id='m1',period=1,frame=20,passer_id='a',receiver_id='b',success=1,label_source='real')]
    ex,skipped=build_examples([x,f],label,guard_frames=2,max_lag_frames=0)
    assert ex==[] and skipped['missing_guard_frame']==1
    ex,skipped=build_examples([replace(f,frame=18),f],label,guard_frames=2,max_lag_frames=0)
    assert ex[0]['decision_frame']==18


def test_metrics():
    y=[0,0,1,1];p=[0.1,0.2,0.8,0.9]
    score=metrics(y,p)
    assert score['roc_auc']==1 and score['log_loss']>0 and score['ece_10']>=0


def test_skillcorner_adapter(tmp_path):
    d=tmp_path/'data'/'matches'/'123';d.mkdir(parents=True)
    meta={'id':123,'home_team':{'id':7},'away_team':{'id':8},'home_team_side':['right_to_left','left_to_right'],
          'players':[{'id':41,'team_id':7,'trackable_object':141,'player_role':{'acronym':'CM'}},
                     {'id':51,'team_id':8,'trackable_object':151,'player_role':{'acronym':'GK'}}]}
    (d/'123_match.json').write_text(json.dumps(meta))
    lines=[]
    for k in range(4):
        lines.append({'frame':k,'period':1,'ball_data':{'x':k,'y':1,'is_detected':k%2==0},
           'possession':{'player_id':141,'group':'home'},
           'player_data':[{'player_id':141,'x':k,'y':1,'is_detected':True},
                          {'player_id':151,'x':3,'y':4,'is_detected':False}]})
    with (d/'123_tracking_extrapolated.jsonl').open('w') as out:
        out.write('\n'.join(json.dumps(z) for z in lines)+'\n')
    m,t=find_match_files(tmp_path,'123')
    frames=load_skillcorner(m,t,stride=1,max_frames=None)
    assert len(frames)==4 and frames[-1].possession_id=='41'
    assert frames[-1].player('41').vx==10. and frames[-1].player('51').observed is False
    assert frames[0].player('51').provenance=='estimated' and frames[0].ball_observed
    assert frames[0].home_attacks == -1  # official SkillCorner right_to_left value


def test_pitch_output(tmp_path):
    out=save_pitch(small_frame(),tmp_path/'pitch.png')
    assert out.exists() and out.stat().st_size>5000


def test_tracker_csv(tmp_path):
    p=tmp_path/'t.csv'
    with p.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['match_id','period','frame','player_id','team','x','y','ball_x','ball_y','possession_id'])
        writer.writeheader()
        for id_,team,x in [('p1','home','1'),('p2','away','-2')]:
            writer.writerow(dict(match_id='A',period=1,frame=7,player_id=id_,team=team,x=x,y=3,ball_x=1,ball_y=3,possession_id='p1'))
    frames=import_tracker_csv(p)
    assert len(frames)==1 and len(frames[0].players)==2 and frames[0].ball==(1.,3.)


def test_vision_adapter_requires_calibration(tmp_path):
    from tactictwin.vision_adapter import load_football_vision_csv
    path=tmp_path/'out.csv'
    fields=['frame','track_id','role','team','pitch_x_m','pitch_y_m','has_ball']
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        w.writerow(dict(frame=0,track_id=1,role='player',team=0,pitch_x_m='',pitch_y_m='',has_ball=1))
    with pytest.raises(ValueError,match='No calibrated'):
        load_football_vision_csv(path,'a','home','away')
    with path.open('a',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writerow(dict(frame=1,track_id=1,role='player',team=0,pitch_x_m=3,pitch_y_m=2,has_ball=1))
        w.writerow(dict(frame=1,track_id=2,role='player',team=1,pitch_x_m=-2,pitch_y_m=-2,has_ball=0))
        w.writerow(dict(frame=1,track_id=9,role='ball',team='',pitch_x_m=3,pitch_y_m=2,has_ball=0))
    frames=load_football_vision_csv(path,'a','home','away')
    assert len(frames)==1 and frames[0].possession_id=='1' and frames[0].ball==(3.,2.)
