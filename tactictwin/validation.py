"""Honest observational evaluation; doesn't certify counterfactuals.

This intentionally refuses synthetic evidence. Passing empirical accuracy does
not prove a recommended alternative action would have been better.
"""
from __future__ import annotations
from collections import defaultdict
import bisect
import math
import numpy as np
from .schema import Frame
from .spatial import heuristic_pass_success
from .supervision import build_examples
from .evaluation import metrics


def evaluate_passes(frames:list[Frame],labels:list[dict],guard_frames=2)->dict:
    if not frames or not labels:raise ValueError('Frames and verified labels are required')
    providers={f.source for f in frames}
    if len(providers)!=1 or next(iter(providers)) in ('synthetic','hypothetical_simulation'):
        raise ValueError('Real observational tracking from one provider required (not synthetic)')
    if any(str(row.get('label_source','')).strip().lower() in
           ('','unknown','synthetic','heuristic','inferred') for row in labels):
        raise ValueError('All pass labels must have an explicit audited origin; inferred/synthetic excluded')
    examples,skipped=build_examples(frames,labels,guard_frames=guard_frames)
    matches={e['match_id'] for e in examples}
    if len(matches)<3:raise ValueError('Need at least 3 independent matches for observational evaluation')
    if len(examples)<30:raise ValueError('At least 30 real attempted passes are required for this diagnostic')
    y=np.array([e['y'] for e in examples],dtype=int)
    if len(set(y))<2:raise ValueError('Both completed and intercepted/failed passes required')
    p=np.array([heuristic_pass_success(e['state'],e['passer_id'],e['receiver_id']) for e in examples])
    per_match=[]
    for match in sorted(matches):
        mask=np.array([e['match_id']==match for e in examples])
        per_match.append({'match_id':match,**metrics(y[mask],p[mask])})
    return {'status':'OBSERVATIONAL PASS BASELINE EVALUATED',
            'metric_definition':'Only actually ATTEMPTED passes; missing counterfactual labels',
            'evaluation':metrics(y,p),'per_match':per_match,'n_matches':len(matches),
            'skipped':skipped,'provider':next(iter(providers)),
            'warning':'Calibration of observed pass completion does NOT validate tactical optimality or what-if outcomes.'}


def evaluate_constant_velocity(frames:list[Frame],horizon_s:float=1.,stride:int=25)->dict:
    """Held-out-style motion baseline diagnostic with raw observed frames only.

    No training involved. Compares Euclidean endpoint errors in metres for
    nearest actual frame at `horizon_s` with fixed IDs and provider visibility.
    """
    if not frames:raise ValueError('No frames')
    if not 0<horizon_s<=5 or stride<1:raise ValueError('Invalid horizon/stride')
    providers={f.source for f in frames}
    if len(providers)!=1 or 'synthetic' in providers:
        raise ValueError('Use real motion tracking from one provider')
    groups=defaultdict(list)
    for f in frames:groups[(f.match_id,f.period)].append(f)
    if len(set(f.match_id for f in frames))<3:
        raise ValueError('At least 3 independent observed matches required')
    rows=[]
    for (match,period),seq in groups.items():
        seq.sort(key=lambda f:f.frame)
        indices=[f.frame for f in seq]
        for frame in seq[::stride]:
            desired=frame.frame+round(horizon_s*frame.fps)
            j=bisect.bisect_left(indices,desired)
            if j>=len(seq) or abs(indices[j]-desired)>1:continue
            future=seq[j]
            for p in frame.players:
                q=future.player(p.id)
                if not q or not p.observed or not q.observed:continue
                static_error=math.hypot(p.x-q.x,p.y-q.y)
                cx=np.clip(p.x+p.vx*horizon_s,-frame.pitch_length/2,frame.pitch_length/2)
                cy=np.clip(p.y+p.vy*horizon_s,-frame.pitch_width/2,frame.pitch_width/2)
                moving_error=math.hypot(cx-q.x,cy-q.y)
                rows.append((match,static_error,moving_error))
    if not rows:raise ValueError('No valid observed player trajectories for the chosen horizon')
    def summary(seq):
        return {'observations':len(seq),'stationary_mae_m':round(float(np.mean([r[1] for r in seq])),4),
                'constant_velocity_mae_m':round(float(np.mean([r[2] for r in seq])),4)}
    return {'status':'OBSERVED MOTION BENCHMARK ONLY',
            'horizon_s':horizon_s,'provider':next(iter(providers)),'all':summary(rows),
            'per_match':{m:summary([r for r in rows if r[0]==m]) for m in sorted(set(r[0] for r in rows))},
            'warning':'This does NOT establish accurate defender reactions to hypothetical passes or causal effects.'}


def evaluate_observed_pass_replays(frames:list[Frame],labels:list[dict],policy='mark_lane',max_events=400)->dict:
    """Replay only OBSERVED chosen passes; measure defender endpoint error.

    This is *not* counterfactual validation. An actual attempted pass has a
    recorded future; an unchosen pass does not. Compares scripted policy with
    a stationary and constant-velocity baseline on available observed players.
    """
    from .simulate import simulate_pass
    from .spatial import attack_direction
    if policy not in ('mark_lane','static','press_carrier'):
        raise ValueError('Unrecognized scripted policy')
    if not frames or not labels:raise ValueError('Need observed tracking and verified real pass labels')
    if len({f.match_id for f in frames})<3 or set(f.source for f in frames) & {'synthetic','hypothetical_simulation'}:
        raise ValueError('Need >=3 independent REAL observed matches')
    if len(set(f.source for f in frames))!=1:raise ValueError('Do not mix observation providers')
    if any(str(e.get('label_source','')).strip().lower() in
           ('','unknown','synthetic','inferred','heuristic') for e in labels):
        raise ValueError('Cannot evaluate from unverified or inferred pass outcomes')
    examples,skips=build_examples(frames,labels,guard_frames=0,max_lag_frames=1)
    lookup={(f.match_id,f.period,f.frame):f for f in frames}
    if len(examples)<30:raise ValueError('Need >=30 usable observed attempted passes')
    scored=[]
    for e in examples[:max_events]:
        f=e['state']
        if f.player(f.possession_id) is None or f.possession_id!=e['passer_id']:
            skips['mismatched_possession']=skips.get('mismatched_possession',0)+1;continue
        try:sim=simulate_pass(f,e['receiver_id'],policy=policy)
        except ValueError:
            skips['invalid_simulation']=skips.get('invalid_simulation',0)+1;continue
        last=sim['steps'][-1];target=lookup.get((f.match_id,f.period,last.frame))
        if target is None:
            skips['missing_future_frame']=skips.get('missing_future_frame',0)+1;continue
        errors=[]
        dt=(target.frame-f.frame)/f.fps
        for d in f.players:
            if d.team==f.player(e['passer_id']).team or d.team not in ('home','away') or not d.observed:
                continue
            q=target.player(d.id);sim_d=last.player(d.id)
            if not q or not q.observed or sim_d is None:continue
            # Missing IDs and unobserved defenders are excluded, never imputed.
            errors.append((math.hypot(d.x-q.x,d.y-q.y),
                           math.hypot(d.x+d.vx*dt-q.x,d.y+d.vy*dt-q.y),
                           math.hypot(sim_d.x-q.x,sim_d.y-q.y)))
        if not errors:
            skips['missing_observed_defenders']=skips.get('missing_observed_defenders',0)+1;continue
        values=np.array(errors)
        scored.append({'match_id':f.match_id,'event_frame':f.frame,
                       'receiver_id':e['receiver_id'],'observed_success':e['y'],
                       'scripted_success':int(sim['reached_receiver']),
                       'defenders_compared':len(errors),
                       'stationary_mae_m':float(np.mean(values[:,0])),
                       'constant_velocity_mae_m':float(np.mean(values[:,1])),
                       'scripted_policy_mae_m':float(np.mean(values[:,2]))})
    if not scored:raise ValueError('No matching observed future defender states. Check full-rate tracking and event timing.')
    bymatch=defaultdict(list)
    for row in scored:bymatch[row['match_id']].append(row)
    def metrics_from(rows):
        return {'observed_passes':len(rows),
                'defender_endpoint_errors_m':{
                    key:round(float(np.mean([r[key] for r in rows])),4)
                    for key in ('stationary_mae_m','constant_velocity_mae_m','scripted_policy_mae_m')},
                'scripted_outcome_match_fraction':round(float(np.mean([
                    r['observed_success']==r['scripted_success'] for r in rows])),4),
                'always_success_match_fraction':round(float(np.mean([
                    r['observed_success']==1 for r in rows])),4)}
    return {'status':'OBSERVED-ACTION REPLAY DIAGNOSTIC, NOT COUNTERFACTUAL VALIDATION',
            'policy':policy,'overall':metrics_from(scored),
            'per_match':{m:metrics_from(rows) for m,rows in sorted(bymatch.items())},
            'skips':skips,'n_matches_compared':len(bymatch),
            'note':'Predictions use starting player locations at the annotated pass-release frame and fixed script parameters.',
            'limitation':'A good replay is still NOT validation of unobserved alternative passes, optimal decisions, or causal response.'}
