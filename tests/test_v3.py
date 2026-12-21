"""v0.3 end-to-end tests: conservative validity, interactive backend, video mock."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest

from tactictwin.synthetic import generate
from tactictwin.advisor import recommendations,evidence_status
from tactictwin.world import ensemble_rollout,rollout_pitch_frame
from tactictwin.validation import evaluate_passes,evaluate_constant_velocity
from tactictwin.video_ui import validate_calibration,safe_video_extension,probe_video,run_video_pipeline


def demo():
    frames,labels=generate(seed=7,match_count=3,frames_per_match=90)
    return frames,labels


def test_recommendations_are_explained_and_ranked():
    frames,_=demo()
    result=recommendations(frames[15])
    assert 1<=len(result)<=5
    assert result[0]['rank']==1
    assert all(result[i]['decision_utility_proxy']>=result[i+1]['decision_utility_proxy'] for i in range(len(result)-1))
    assert all('NOT a validated' in r['confidence_label'] for r in result)
    assert all(len(r['reasoning'])>=2 for r in result)


def test_recommendations_reject_bad_parameters():
    frames,_=demo()
    with pytest.raises(ValueError):recommendations(frames[0],turnover_penalty=-1)
    f=replace(frames[0],possession_id=None)
    assert recommendations(f)==[]


def test_evidence_never_claims_proven_tactics():
    frames,_=demo()
    assert evidence_status(frames[0])['level']=='DEMO ONLY'
    real=replace(frames[0],source='skillcorner')
    assert not evidence_status(real,{'real_matches_evaluated':30,'human_verified_labels':True})['validated']


def test_scenario_distribution_reproducible_and_visualizable():
    frames,_=demo()
    f=frames[20];receiver=f.eligible_receivers()[0].id
    a=ensemble_rollout(f,receiver,draws=14,seed=3)
    b=ensemble_rollout(f,receiver,draws=14,seed=3)
    assert a==b
    assert a['sample_count']==14
    assert 0<=a['completion_fraction_under_assumptions']<=1
    assert len(a['examples'])==6
    pic=rollout_pitch_frame(f,a['examples'][0],999)
    assert pic.source=='hypothetical_simulation'
    assert pic.ball is not None


def test_scenario_disallows_invalid_input():
    frames,_=demo()
    f=frames[0];receiver=f.eligible_receivers()[0].id
    with pytest.raises(ValueError):ensemble_rollout(f,receiver,draws=0)
    with pytest.raises(ValueError):ensemble_rollout(f,receiver,defender_policy='oracle')
    with pytest.raises(ValueError):ensemble_rollout(f,f.possession_id)


def test_validation_refuses_synthetic_evidence():
    frames,labels=demo()
    with pytest.raises(ValueError,match='Real observational'):
        evaluate_passes(frames,labels)
    with pytest.raises(ValueError,match='real motion'):
        evaluate_constant_velocity(frames)


def test_calibration_validation_accepts_known_homography():
    data={'image_points':[[10,10],[150,10],[150,110],[10,110]],
          'pitch_points_m':[[-52.5,-34.],[52.5,-34.],[52.5,34.],[-52.5,34.]]}
    checked=validate_calibration(data,160,120)
    assert checked['median_reprojection_error_m']<=0.01
    assert len(checked['image_points'])==4


def test_calibration_validation_rejects_invalid():
    bad={'image_points':[[1,1],[2,2],[3,3],[4,4]],'pitch_points_m':[[-40,-20],[40,-20],[40,20],[-40,20]]}
    with pytest.raises(ValueError,match='collinear'):validate_calibration(bad,160,120)
    bad['image_points']=[[1,1],[5,1],[5,100],[1,1000]]
    with pytest.raises(ValueError,match='outside'):validate_calibration(bad,160,120)


def test_extensions_whitelist():
    assert safe_video_extension('match.MP4')=='.mp4'
    with pytest.raises(ValueError):safe_video_extension('malware.exe')


def test_observational_validation_with_real_label_metadata():
    frames,labels=demo()
    real=[replace(f,source='skillcorner') for f in frames]
    real_labels=[{**row,'label_source':'manually_verified'} for row in labels]
    report=evaluate_passes(real,real_labels)
    assert report['n_matches']==3
    assert report['evaluation']['n']>=30
    assert 'NOT' in report['warning']
    motion=evaluate_constant_velocity(real,horizon_s=.2,stride=12)
    assert motion['all']['observations']>0
    assert motion['all']['constant_velocity_mae_m']>=0
    # Fixture content is synthetic even though labeled as provider-like; this
    # test ONLY checks evaluation code plumbing, not real evidence.


def test_quality_gate_rejects_unknown_label_sources():
    frames,labels=demo()
    real=[replace(f,source='skillcorner') for f in frames]
    with pytest.raises(ValueError,match='audited'):
        evaluate_passes(real,[{**row,'label_source':'inferred'} for row in labels])


cv2=pytest.importorskip('cv2')
class FakeTensor:
    def __init__(self,a):self.a=np.asarray(a)
    def cpu(self):return self
    def numpy(self):return self.a
    def int(self):return FakeTensor(self.a.astype(int))
class MockYOLO:
    names={0:'person',32:'sports ball'}
    def track(self,frame,**kw):
        b=SimpleNamespace(xyxy=FakeTensor([[15,12,40,80],[107,22,130,92],[22,69,26,73]]),
            cls=FakeTensor([0,0,32]),conf=FakeTensor([.92,.87,.8]),id=FakeTensor([1,2,3]))
        return [SimpleNamespace(boxes=b)]


def test_uploaded_video_processes_to_annotated_csv_and_calibrated_states(tmp_path):
    inp=tmp_path/'match.mp4'
    writer=cv2.VideoWriter(str(inp),cv2.VideoWriter_fourcc(*'mp4v'),10,(160,120))
    assert writer.isOpened()
    for _ in range(16):
        img=np.full((120,160,3),(0,110,0),np.uint8)
        cv2.rectangle(img,(15,12),(40,80),(250,20,20),-1)
        cv2.rectangle(img,(107,22),(130,92),(20,20,240),-1)
        writer.write(img)
    writer.release()
    assert probe_video(inp)['width']==160
    calib=tmp_path/'calib.json';calib.write_text(json.dumps(validate_calibration({
         'image_points':[[0,0],[159,0],[159,119],[0,119]],
         'pitch_points_m':[[-52.5,-34],[52.5,-34],[52.5,34],[-52.5,34]]},160,120)))
    updates=[]
    result=run_video_pipeline(inp,tmp_path/'results',max_frames=16,device='cpu',
           calibration=calib,injected_model=MockYOLO(),progress=lambda n,total:updates.append((n,total)))
    assert result['summary']['frames']==16
    assert result['summary']['calibrated'] is True
    assert Path(result['video_path']).stat().st_size>0
    assert Path(result['csv_path']).stat().st_size>100
    assert Path(result['states_path']).stat().st_size>50
    assert result['state_count']>1
    assert updates[0][0]==1 and updates[-1][0]==16


def test_uncalibrated_video_does_not_forge_pitch_states(tmp_path):
    inp=tmp_path/'input.mp4';writer=cv2.VideoWriter(str(inp),cv2.VideoWriter_fourcc(*'mp4v'),10,(160,120))
    for _ in range(3):writer.write(np.zeros((120,160,3),np.uint8))
    writer.release()
    result=run_video_pipeline(inp,tmp_path/'result',max_frames=3,injected_model=MockYOLO())
    assert result['states_path'] is None
    assert any('No calibration' in warning for warning in result['warnings'])


def test_replay_scoring_rejects_synthetic_and_wrong_input():
    from tactictwin.validation import evaluate_observed_pass_replays
    frames,labels=demo()
    with pytest.raises(ValueError,match='REAL'):
        evaluate_observed_pass_replays(frames,labels)
    real=[replace(f,source='skillcorner') for f in frames]
    with pytest.raises(ValueError,match='verified'):
        evaluate_observed_pass_replays(real,labels)


def test_replay_measures_observed_frames_with_explicit_fixture_labels():
    from tactictwin.validation import evaluate_observed_pass_replays
    frames,labels=demo()
    real=[replace(f,source='skillcorner') for f in frames]
    trusted=[{**r,'label_source':'manual_checked'} for r in labels]
    report=evaluate_observed_pass_replays(real,trusted,policy='static')
    assert report['overall']['observed_passes']>0
    assert report['n_matches_compared']==3
    assert 'NOT COUNTERFACTUAL' in report['status']
    # Input is still synthetic fixtures dressed as observed for TESTING CODE ONLY.
