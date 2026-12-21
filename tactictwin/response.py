"""Observational attacker->defender co-movement model.

This is a CONDITIONAL association trained using observed attacker motion during
an interval. It is not a causal reaction to moving attackers in an editor.
"""
from __future__ import annotations
from dataclasses import replace
from collections import defaultdict
from pathlib import Path
import json
import bisect
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from .schema import Frame

RESPONSE_FEATURES=[
  'attacker_dx_rel','attacker_dy_rel','defender_vx','defender_vy',
  'attacker_vx','attacker_vy','distance_to_attacker',
  'attacker_innovation_x','attacker_innovation_y',
]


def _nearest_attack(defender,players,team):
    candidates=[p for p in players if p.team!=team and p.team in ('home','away') and p.observed]
    return min(candidates,key=lambda a:a.distance_to(defender.x,defender.y)) if candidates else None


def _cv(player,horizon):
    return np.array([player.x+player.vx*horizon,player.y+player.vy*horizon],float)


def _feats(defender,attacker,innovation):
    return np.array([attacker.x-defender.x,attacker.y-defender.y,
       defender.vx,defender.vy,attacker.vx,attacker.vy,
       defender.distance_to(attacker.x,attacker.y),innovation[0],innovation[1]],float)


def response_dataset(frames,horizon=1.,stride=10):
    """Future attackers known => conditional response. Not deployable as t-only prediction."""
    if horizon<=0 or horizon>3 or stride<1:raise ValueError('Invalid horizon or stride')
    groups=defaultdict(list)
    for f in frames:groups[(f.match_id,f.period)].append(f)
    x=[];y=[];matches=[]
    for (match,period),series in groups.items():
        series.sort(key=lambda f:f.frame)
        seq=[f.frame for f in series]
        for f in series[::stride]:
            wanted=f.frame+round(f.fps*horizon)
            idx=bisect.bisect_left(seq,wanted)
            if idx==len(series) or abs(seq[idx]-wanted)>1:continue
            future=series[idx]
            for defender in f.players:
                if defender.team not in ('home','away') or not defender.observed:continue
                d_future=future.player(defender.id)
                if d_future is None or not d_future.observed:continue
                attack=_nearest_attack(defender,f.players,defender.team)
                if attack is None:continue
                a_future=future.player(attack.id)
                if a_future is None or not a_future.observed:continue
                a_innovation=np.array([a_future.x,a_future.y])-_cv(attack,horizon)
                d_innovation=np.array([d_future.x,d_future.y])-_cv(defender,horizon)
                if np.linalg.norm(a_innovation)>12 or np.linalg.norm(d_innovation)>12:continue
                x.append(_feats(defender,attack,a_innovation))
                y.append(d_innovation);matches.append(match)
    if not x:raise ValueError('Insufficient observed attacker-defender pairs at desired horizon')
    return np.stack(x),np.stack(y),np.asarray(matches)


def _report(actual,predicted,cv=None):
    def mean_error(estimate):return float(np.linalg.norm(actual-estimate,axis=1).mean())
    result={'n_defender_positions':len(actual),'mean_innovation_error_m':mean_error(predicted),
            'constant_velocity_error_m':mean_error(np.zeros_like(actual))}
    return result


def train_response(frames,path,test_match,horizon=1.,stride=10,alpha=30.,seed=17):
    providers={f.source for f in frames}
    if len(providers)!=1:raise ValueError('Do not pool different tracking providers')
    provider=next(iter(providers))
    x,y,match=response_dataset(frames,horizon,stride)
    train=match!=str(test_match);test=~train
    if not train.any() or not test.any():raise ValueError('Need both train and held-out matches')
    scaler=StandardScaler().fit(x[train]);model=Ridge(alpha=alpha).fit(scaler.transform(x[train]),y[train])
    prediction=model.predict(scaler.transform(x[test]))
    # Permute only attacker innovation components (placebo with same distribution).
    placebo=x[test].copy();rng=np.random.default_rng(seed)
    placebo[:,-2:]=placebo[rng.permutation(len(placebo)),-2:]
    placebo_pred=model.predict(scaler.transform(placebo))
    doc={'features':RESPONSE_FEATURES,'mean':scaler.mean_.tolist(),'scale':scaler.scale_.tolist(),
         'coef':model.coef_.tolist(),'intercept':model.intercept_.tolist(),
         'train_matches':sorted(set(match[train])),'heldout_match':str(test_match),
         'horizon_s':horizon,'alpha':alpha,'provider':provider,'model_kind':'observational_conditional_response_not_causal'}
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(doc,indent=2),encoding='utf8')
    return {'path':str(path),'test_match':str(test_match),'train_n':int(train.sum()),
            'test_n':int(test.sum()),'evaluation':_report(y[test],prediction),
            'placebo_mean_innovation_error_m':_report(y[test],placebo_pred)['mean_innovation_error_m'],
            'evaluation_uses_future_attacker_motion':True,
            'warning':'Observed attacker motion is supplied as input. Improvement is NOT causal evidence.'}


def load_response(path):
    doc=json.loads(Path(path).read_text(encoding='utf8'))
    if doc.get('features')!=RESPONSE_FEATURES:raise ValueError('Incorrect response feature contract')
    co=np.array(doc['coef']);mean=np.array(doc['mean']);scale=np.array(doc['scale']);intercept=np.array(doc['intercept'])
    def estimate(feats):
        return ((np.asarray(feats)-mean)/scale)@co.T+intercept
    return doc,estimate


def conditioned_response(before:Frame,edited:Frame,model_path,horizon=None,max_movement=8.):
    """Illustrate *assumed* changed attacker positions with an observational model.

    Does NOT assert a player would react causally this way under intervention.
    """
    if before.match_id!=edited.match_id or before.frame!=edited.frame:
        raise ValueError('Edited frame must correspond to source frame')
    doc,score=load_response(model_path)
    if before.source!=doc.get('provider'):
        raise ValueError(f"Provider mismatch: model={doc.get('provider')}, state={before.source}")
    duration=doc['horizon_s'] if horizon is None else float(horizon)
    if abs(duration-doc['horizon_s'])>1e-6:raise ValueError('Model horizon mismatch')
    modified=[]
    for p in before.players:
        if p.team not in ('home','away'):continue
        update=edited.player(p.id)
        if update is None:continue
        if abs(update.x-p.x)>1e-6 or abs(update.y-p.y)>1e-6:
            modified.append(p)
    teams={p.team for p in modified}
    if len(teams)!=1:raise ValueError('Move players on one team only')
    team=next(iter(teams));changed=[]
    for d in before.players:
        if d.team==team or d.team not in ('home','away'):
            changed.append(edited.player(d.id) or d);continue
        a=_nearest_attack(d,before.players,d.team)
        if a is None:
            changed.append(d);continue
        modified_a=edited.player(a.id)
        if modified_a is None:
            changed.append(d);continue
        innovation=np.array([modified_a.x,modified_a.y])-_cv(a,duration)
        extra=score(_feats(d,a,innovation))
        raw=_cv(d,duration)+extra
        distance=float(np.linalg.norm(raw-np.array([d.x,d.y])))
        step=min(1.,max_movement*duration/max(1e-9,distance))
        end=np.array([d.x,d.y])+step*(raw-np.array([d.x,d.y]))
        changed.append(replace(d,x=float(np.clip(end[0],-before.pitch_length/2,before.pitch_length/2)),
                        y=float(np.clip(end[1],-before.pitch_width/2,before.pitch_width/2)),
                        provenance='simulated'))
    return replace(edited,players=tuple(changed),source='hypothetical_observational_response')
