"""Action-conditioned physically bounded scenario ensembles.

These are stochastic ASSUMPTION rollouts. Their ensemble frequencies quantify
sensitivity to priors, NOT real-world event probabilities. There is no causal
identification or learned response until tested against real held-out data.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, replace
import math
import random
import numpy as np
from .schema import Frame, Player
from .simulate import simulate_pass

POLICIES=('static','mark_lane','press_carrier')


def _result_summary(sim):
    return {
        'reached_receiver':bool(sim['reached_receiver']),
        'intercepted_by':sim['intercepted_by'],
        'duration_s':float(sim['duration_s']),
        'steps':len(sim['steps']),
    }


def ensemble_rollout(frame:Frame,receiver_id:str,draws:int=80,seed:int=2026,
                     defender_policy:str='mixed',keep_samples:int=6):
    """Generate multiple outcomes and trajectories from uncertain physical inputs.

    Inputs are sampled from deliberately broad priors, not fitted distributions.
    Every sample is a physically limited rollout from simulate_pass.
    """
    if defender_policy not in (*POLICIES,'mixed'):raise ValueError('unknown defender policy')
    if draws<1 or draws>1000:raise ValueError('draws must be between 1 and 1000')
    r=frame.player(receiver_id);p=frame.player(frame.possession_id)
    if not r or not p or r.team!=p.team or p.id==r.id:raise ValueError('Valid possessing player and teammate required')
    rng=random.Random(seed)
    successful=0;time_s=[];interceptors=Counter();retained=[];policies=[]
    for i in range(draws):
        policy=rng.choice(POLICIES) if defender_policy=='mixed' else defender_policy
        params={
            'ball_speed':rng.uniform(11,24),
            'reaction_s':rng.uniform(.10,.55),
            'defender_speed':rng.uniform(4.5,8),
            'intercept_radius':rng.uniform(.8,1.7),
        }
        sim=simulate_pass(frame,receiver_id,policy=policy,dt=.1,
                          record_steps=(len(retained)<keep_samples),**params)
        successful+=int(sim['reached_receiver'])
        time_s.append(sim['duration_s'])
        interceptors[str(sim['intercepted_by']) if sim['intercepted_by'] else 'none']+=1
        policies.append(policy)
        if len(retained)<keep_samples:
            retained.append({'policy':policy,'parameters':{k:round(v,3) for k,v in params.items()},
                             'outcome':_result_summary(sim),'trajectory':[
                                 {'t_s':round((i+1)*.1,2),'ball_x':float(s.ball[0]),'ball_y':float(s.ball[1]),
                                  'player_positions':{u.id:[round(u.x,3),round(u.y,3)] for u in s.players}}
                                 for i,s in enumerate(sim['steps'])]})
    low,median,high=np.quantile(np.asarray(time_s),[.05,.5,.95]).tolist()
    return {'action':'pass','receiver_id':receiver_id,'sample_count':draws,
            'completion_fraction_under_assumptions':round(successful/draws,4),
            'duration_s_p05_p50_p95':[round(low,3),round(median,3),round(high,3)],
            'interceptors':dict(interceptors),'policies_used':dict(Counter(policies)),
            'examples':retained,'provenance':'assumption-conditioned scenario sampling',
            'uncertainty_type':'physical-parameter sensitivity, NOT empirical confidence intervals',
            'validation':'NOT validated against unobserved alternative match futures',
            'warning':'Illustrative scenarios only. A high completion fraction is NOT a true pass probability.'}


def rollout_pitch_frame(original:Frame,sample:dict,step:int)->Frame:
    """Materialize the chosen simulation step for the existing tactical renderer."""
    trajectory=sample['trajectory']
    if not trajectory:raise ValueError('Empty trajectory')
    point=trajectory[min(max(0,int(step)),len(trajectory)-1)]
    players=tuple(replace(p,x=float(point['player_positions'][p.id][0]),
                          y=float(point['player_positions'][p.id][1]),provenance='simulated')
                  for p in original.players if p.id in point['player_positions'])
    return replace(original,players=players,ball=(point['ball_x'],point['ball_y']),
                   frame=original.frame+round(point['t_s']*original.fps),
                   possession_id=None,ball_observed=False,source='hypothetical_simulation')
