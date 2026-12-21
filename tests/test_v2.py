"""Tests new components on synthetic fixtures, NOT real benchmark claims."""
from __future__ import annotations
import csv
import json
from dataclasses import replace
import numpy as np
import pytest
from tactictwin.schema import Frame,Player,save_jsonl,load_jsonl
from tactictwin.events import extract_explicit_passes,save_passes_csv
from tactictwin.realdata import import_corpus,discover_matches
from tactictwin.simulate import simulate_pass,scenario_ensemble
from tactictwin.synthetic import generate,write_demo
from tactictwin.supervision import build_examples
from tactictwin.retrieval import lomo_neighbors,paired_cluster_bootstrap
from tactictwin.forecast import forecast_input,forecast_dataset
from tactictwin.cli import main


def make_skillcorner_fixture(tmp_path):
    path=tmp_path/'data'/'matches'/'999';path.mkdir(parents=True)
    meta={'id':999,'home_team':{'id':7},'away_team':{'id':8},
      'home_team_side':['left_to_right','right_to_left'],
      'players':[{'id':41,'team_id':7,'trackable_object':141},
                 {'id':42,'team_id':7,'trackable_object':142},
                 {'id':51,'team_id':8,'trackable_object':151}]}
    m=path/'999_match.json';m.write_text(json.dumps(meta))
    events=[{'event_id':'10','event_type':'line_breaking_pass','period':'1',
             'start_frame':'5','player_in_possession_id':'41',
             'receiver_player_id':'42','pass_outcome':'successful'},
            {'event_id':'11','event_type':'line_breaking_pass','period':'1',
             'start_frame':'8','player_in_possession_id':'41',
             'receiver_player_id':'42','pass_outcome':'unsuccessful'},
            {'event_id':'12','event_type':'off_ball_run','period':'1','start_frame':'9'},
            {'event_id':'13','event_type':'line_breaking_pass','period':'1',
             'start_frame':'10','player_in_possession_id':'41',
             'receiver_player_id':'','pass_outcome':'successful'}]
    e=path/'999_dynamic_events.csv'
    with e.open('w',newline='') as o:
        writer=csv.DictWriter(o,fieldnames=events[0].keys());writer.writeheader();writer.writerows(events)
    tracking=path/'999_tracking_extrapolated.jsonl'
    with tracking.open('w') as o:
        for i in range(16):
            row={'frame':i,'period':1,'ball_data':{'x':1,'y':1,'is_detected':True},
                 'possession':{'player_id':141,'group':'home'},
                 'player_data':[{'player_id':141,'x':1,'y':1,'is_detected':True},
                                {'player_id':142,'x':10,'y':3,'is_detected':True},
                                {'player_id':151,'x':0,'y':-2,'is_detected':True}]}
            o.write(json.dumps(row)+'\n')
    return m,e


def test_real_explicit_labels_and_audit(tmp_path):
    m,e=make_skillcorner_fixture(tmp_path)
    from tactictwin.skillcorner import load_skillcorner
    frames=load_skillcorner(m,m.with_name('999_tracking_extrapolated.jsonl'),stride=1,max_frames=None)
    labels,report=extract_explicit_passes(e,m,frames)
    assert len(labels)==2 and [r['success'] for r in labels]==[1,0]
    assert labels[0]['passer_id']=='41' and labels[0]['receiver_id']=='42'
    assert report['missing_explicit_pass_fields']==1 and report['ball_proximity_passed']==2
    path=save_passes_csv(labels,tmp_path/'labels.csv');assert path.is_file()
    # Event release frame - 2 is used, never release-time state.
    ex,_=build_examples(frames,labels)
    assert all(v['decision_frame']==v['release_frame']-2 for v in ex)


def test_import_complete_local_corpus(tmp_path):
    make_skillcorner_fixture(tmp_path)
    assert discover_matches(tmp_path)==['999']
    result=import_corpus(tmp_path,tmp_path/'processed',max_frames=0)
    assert result['labels']==2 and len(list(load_jsonl(result['frames_jsonl'])))==16
    assert result['per_match']['999']['decision_states_aligned']==2


def test_simulation_not_calibrated_probability():
    f=Frame('x',10,1,10.,(Player('p','home',-10,0),Player('r','home',10,2),
                         Player('d','away',0,15)),(-10,0),'p')
    r=simulate_pass(f,'r',policy='mark_lane')
    assert len(r['steps'])>2
    assert r['steps'][0].players[0].provenance=='simulated'
    assert r['steps'][-1].source=='hypothetical_simulation'
    assert 'NOT' in r['warning']
    s=scenario_ensemble(f,'r',draws=5)
    assert 0<=s['completion_fraction_under_assumed_parameters']<=1
    with pytest.raises(ValueError):simulate_pass(f,'d')


def test_retrieval_and_paired_match_bootstrap():
    frames,labels=generate(seed=19,match_count=3,frames_per_match=75)
    ex,_=build_examples(frames,labels)
    r=lomo_neighbors(ex,k=5)
    assert r['overall']['n']==len(ex)
    assert r['base_rate']['n']==len(ex)
    b=paired_cluster_bootstrap([0,1,1,0],[.2,.6,.8,.1],
                               [.4,.4,.6,.6],['a','a','b','b'],samples=30)
    assert len(b['interval_95_pct'])==2


def test_forecast_masks_and_future_only_targets():
    frames,_=generate(seed=3,match_count=2,frames_per_match=40)
    x,v,ids=forecast_input(frames,frames[12])
    assert x.shape==(5,24,10) and v.shape==(5,24)
    assert v[-1].sum()==22
    ds=forecast_dataset(frames,horizon_s=.5,stride=5)
    assert ds['x'].shape[1:]==(5,24,10)
    assert all(g in ['synthetic_0','synthetic_1'] for g in ds['match'])
    assert ds['target_mask'].any()


def test_forecaster_train_and_holdout(tmp_path):
    torch=pytest.importorskip('torch')
    from tactictwin.forecast import train_forecaster,evaluate_forecaster
    frames,_=generate(seed=4,match_count=2,frames_per_match=38)
    result=train_forecaster(frames,tmp_path/'forecast.pt','synthetic_1',
                     horizon_s=.5,epochs=1,stride=5,hidden=16,batch_size=4)
    assert result['train_windows']>0 and result['test_windows']>0
    assert result['evaluation']['n_player_predictions']>0
    scored=evaluate_forecaster(frames,tmp_path/'forecast.pt','synthetic_1',stride=5)
    assert np.isfinite(scored['constant_velocity_mae_m'])
    with pytest.raises(ValueError,match='LEAKAGE'):
        evaluate_forecaster(frames,tmp_path/'forecast.pt','synthetic_0')


def test_cli_new_commands(tmp_path,capsys):
    path=tmp_path/'demo';write_demo(path,frames_per_match=40,match_count=2)
    main(['simulate-pass','--states',str(path/'states.jsonl'),'--index','20',
          '--receiver','h1','--draws','3','--out',str(tmp_path/'scenario.json')])
    assert (tmp_path/'scenario.json').is_file()
    main(['evaluate-neighbors','--states',str(path/'states.jsonl'),
          '--labels',str(path/'passes.csv'),'--allow-synthetic','--k','5'])
    assert 'base_rate' in capsys.readouterr().out


def test_research_benchmark_and_calibration(tmp_path):
    from tactictwin.research import oof_benchmark
    frames,labels=generate(seed=12,match_count=3,frames_per_match=110)
    ex,_=build_examples(frames,labels)
    report=oof_benchmark(ex,tmp_path/'bench',samples=30)
    assert (tmp_path/'bench'/'oof_predictions.csv').is_file()
    assert (tmp_path/'bench'/'calibration.png').stat().st_size>1000
    assert report['matches']==3
    assert 'geometry_only' in report['summary']


def test_observational_response_and_scenario(tmp_path):
    from tactictwin.response import train_response,conditioned_response
    from tactictwin.counterfactual import move_player
    frames,_=generate(seed=40,match_count=2,frames_per_match=36)
    result=train_response(frames,tmp_path/'response.json','synthetic_1',horizon=.5,stride=3)
    assert result['evaluation_uses_future_attacker_motion'] is True
    assert result['test_n']>0
    f=next(f for f in frames if f.match_id=='synthetic_1' and f.frame==10)
    p=next(p for p in f.players if p.team=='home')
    edited=move_player(f,p.id,p.x+1,p.y+1,horizon_s=.5)
    predicted=conditioned_response(f,edited,tmp_path/'response.json')
    assert predicted.source=='hypothetical_observational_response'
    assert predicted.player(p.id).provenance=='hypothetical'
    assert any(p.provenance=='simulated' for p in predicted.players)


def test_video_pitch_origin_conversion(tmp_path):
    from tactictwin.vision_adapter import load_football_vision_csv
    file=tmp_path/'c.csv'
    with file.open('w',newline='') as out:
        cols=['frame','track_id','role','team','pitch_x_m','pitch_y_m','has_ball']
        w=csv.DictWriter(out,fieldnames=cols);w.writeheader()
        w.writerow(dict(frame=0,track_id=1,role='player',team=0,pitch_x_m=52.5,pitch_y_m=34,has_ball=1))
        w.writerow(dict(frame=0,track_id=2,role='player',team=1,pitch_x_m=101,pitch_y_m=25,has_ball=0))
        w.writerow(dict(frame=0,track_id=9,role='ball',team='',pitch_x_m=53,pitch_y_m=34,has_ball=0))
    f=load_football_vision_csv(file,'m','home','away',fps=25,origin='corner')[0]
    assert f.player('1').x==0. and f.player('1').y==0.
    assert f.ball==(.5,0.)
    with pytest.raises(ValueError,match='out of'):
        load_football_vision_csv(file,'m','home','away',fps=25,origin='centered')
