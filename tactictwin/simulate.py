"""Action-conditioned *assumption-based* multi-agent rollouts, not causal models."""
from dataclasses import replace
import math
import random
import numpy as np
from .schema import Frame
from .spatial import expected_threat


def _travel(x,y,tx,ty,speed,dt):
    dist=math.hypot(tx-x,ty-y)
    scale=min(1.,speed*dt/max(dist,1e-9))
    return x+(tx-x)*scale,y+(ty-y)*scale


def simulate_pass(frame:Frame,receiver_id:str,policy='mark_lane',ball_speed=16.,
                  reaction_s=.25,defender_speed=6.,dt=.1,intercept_radius=1.25,
                  carry_speed=6.5,record_steps=True):
    """Simulate player & ball positions at each substep under explicitly scripted policies.

    Returns deterministic simulated frames plus potential interception. Defender
    reaction to hypothetical passes is assumed, NOT learned from interventions.
    """
    passer=frame.player(frame.possession_id);receiver=frame.player(receiver_id)
    if passer is None or receiver is None or passer.team!=receiver.team or passer.id==receiver.id:
        raise ValueError('Need possession-holding passer and an eligible teammate')
    if not 3. <= ball_speed <= 36. or not 0.<=reaction_s<=3. or not 1.<=defender_speed<=10.:
        raise ValueError('Ball/reaction/defender speeds out of physical envelope')
    if policy not in ('static','mark_lane','press_carrier'):
        raise ValueError('policy must be static, mark_lane, press_carrier')
    if dt<=0 or dt>0.5: raise ValueError('dt must be in (0,0.5]')
    start=np.array((passer.x,passer.y),float)
    # Aim for the moving runner, bounded by the pitch and the receiver speed limit.
    origin=np.array((receiver.x,receiver.y),float)
    velocity=np.array((receiver.vx,receiver.vy),float)
    velocity*=min(1.,carry_speed/max(1e-8,float(np.linalg.norm(velocity))))
    bounds=np.array((frame.pitch_length/2,frame.pitch_width/2))
    end=origin
    for _ in range(8):
        travel_time=min(4.,float(np.linalg.norm(end-start))/ball_speed)
        end=np.clip(origin+velocity*travel_time,-bounds,bounds)
    length=np.linalg.norm(end-start)
    duration=float(np.clip(length/ball_speed+0.25,0.3,4.0))
    n=min(100,int(math.ceil(duration/dt)))
    frames=[]; positions={p.id:(p.x,p.y) for p in frame.players}
    vx,vy = float(end[0]-start[0]),float(end[1]-start[1])
    len_sq = vx*vx+vy*vy
    intercepted_by=None
    for k in range(1,n+1):
        time=k*dt
        fraction=min(1.,ball_speed*time/max(length,1e-9))
        ball=tuple(start+(end-start)*fraction)
        updated=[] if record_steps else None
        for p in frame.players:
            x,y=positions[p.id]
            if p.id==receiver.id:
                tx,ty=end
                x,y=_travel(x,y,tx,ty,float(math.hypot(*velocity)),dt)
            elif p.team != passer.team and p.team in ('home','away') and time>=reaction_s:
                if policy=='mark_lane':
                    # Defender tries to cover closest point along remaining pass trajectory.
                    # Analytic scalar projection instead of temporary NumPy
                    # arrays and dot products for every defender/time step.
                    u=max(fraction,min(1.,((x-start[0])*vx+(y-start[1])*vy)/max(1e-9,len_sq)))
                    tx,ty=start[0]+u*vx,start[1]+u*vy
                    x,y=_travel(x,y,float(tx),float(ty),defender_speed,dt)
                elif policy=='press_carrier':
                    x,y=_travel(x,y,passer.x,passer.y,defender_speed,dt)
                else:
                    x,y=x+p.vx*dt,y+p.vy*dt
            else:
                x,y=x+p.vx*dt,y+p.vy*dt
            x=float(np.clip(x,-frame.pitch_length/2,frame.pitch_length/2))
            y=float(np.clip(y,-frame.pitch_width/2,frame.pitch_width/2))
            positions[p.id]=(x,y)
            if record_steps:
                updated.append(replace(p,x=x,y=y,provenance='simulated'))
        if intercepted_by is None:
            for p in frame.players:
                if p.team in ('home','away') and p.team!=passer.team:
                    x,y=positions[p.id]
                    if math.hypot(x-ball[0],y-ball[1]) < intercept_radius:
                        intercepted_by=p.id;break
        if record_steps:
            state=replace(frame,frame=frame.frame+int(round(time*frame.fps)),
                          players=tuple(updated),ball=ball,ball_observed=False,
                          possession_id=intercepted_by if intercepted_by else
                          receiver.id if fraction>=1. else None,source='hypothetical_simulation')
            frames.append(state)
        if intercepted_by or fraction>=1.: break
    xt_gain=expected_threat(frame,float(end[0]),float(end[1]),passer.team)-expected_threat(frame,passer.x,passer.y,passer.team)
    return {'receiver_id':receiver_id,'intercepted_by':intercepted_by,
            'reached_receiver':intercepted_by is None and fraction>=1.,
            'duration_s':round(k*dt,3),'steps':frames,'heuristic_xt_delta':float(xt_gain),
            'provenance':'simulated','policy':policy,
            'warning':'NOT a probabilistic forecast, causal intervention or verified pass completion.'}


def scenario_ensemble(frame,receiver_id,draws=100,seed=42,policy='mark_lane'):
    """Sensitivity range over *assumed* physical parameters, not statistical confidence."""
    if not 1<=draws<=10000:raise ValueError('draws must be 1..10000')
    rng=random.Random(seed);count=0;durations=[]
    for i in range(draws):
        result=simulate_pass(frame,receiver_id,policy=policy,
                 ball_speed=rng.uniform(12.,24.),reaction_s=rng.uniform(.1,.6),
                 defender_speed=rng.uniform(4.,8.),intercept_radius=rng.uniform(.8,1.7),record_steps=False)
        count+=bool(result['reached_receiver']);durations.append(result['duration_s'])
    return {'draws':draws,'completion_fraction_under_assumed_parameters':round(count/draws,4),
            'travel_time_range_s':[round(min(durations),2),round(max(durations),2)],
            'policy':policy,'provenance':'simulated','warning':'Sensitivity only. NOT an empirically calibrated success probability.'}
