"""Multi-agent 2D trajectory forecasting: CV baseline + trainable graph/temporal residual.

Observational forecasting, not counterfactual identification. Trains on future
positions with match-level isolation and missing-observation masks.
"""
from __future__ import annotations
from collections import defaultdict
import bisect
import json
from pathlib import Path
import numpy as np
from .graph import _torch

MAX_PLAYERS=24
N_FEATS=10


def _groups(frames):
    groups=defaultdict(list)
    for f in frames:groups[(f.match_id,f.period)].append(f)
    for key in groups:groups[key].sort(key=lambda f:f.frame)
    return groups


def forecast_input(history, state, steps=5, interval_s=.2):
    """[T,24,10], visibility mask, and deterministic slot order.

    Use stable IDs from current frame, no IDs from future state. Position scales
    normalized to 105 x 68 metres; x velocity in m/s.
    """
    if steps<1 or interval_s<=0:raise ValueError('Invalid history steps/interval')
    ordered=sorted(state.players,key=lambda p:p.id)[:MAX_PLAYERS]
    ids=[p.id for p in ordered]
    xs=np.zeros((steps,MAX_PLAYERS,N_FEATS),np.float32)
    valid=np.zeros((steps,MAX_PLAYERS),bool)
    current_ids={p.id:i for i,p in enumerate(ordered)}
    sorted_h=sorted((f for f in history if f.match_id==state.match_id and
                     f.period==state.period and f.frame<=state.frame),key=lambda f:f.frame)
    frids=[f.frame for f in sorted_h]
    for step in range(steps):
        desired=state.frame-int(round((steps-1-step)*interval_s*state.fps))
        j=bisect.bisect_right(frids,desired)-1
        if j<0 or desired-frids[j]>1:continue
        f=sorted_h[j]
        for p in f.players:
            slot=current_ids.get(p.id)
            if slot is None:continue
            nearest_ball=p.distance_to(*f.ball) if f.ball is not None else 80.
            xs[step,slot]=[
                p.x/(state.pitch_length/2),p.y/(state.pitch_width/2),p.vx/10,p.vy/10,
                1. if p.team=='home' else -1. if p.team=='away' else 0.,
                1. if p.observed else 0.,1. if f.possession_id==p.id else 0.,
                min(1.,nearest_ball/80.),1. if p.role=='goalkeeper' else 0.,
                1.,
            ]
            valid[step,slot]=True
    return xs,valid,ids


def forecast_dataset(frames,horizon_s=1.,steps=5,interval_s=.2,stride=5):
    """Create pre-registered causal-input -> future-position samples.

    Targets require observed player at both endpoints. No interpolation; no
    same-match future positions used to create network inputs.
    """
    if horizon_s<=0 or horizon_s>5 or stride<1:raise ValueError('Invalid horizon/stride')
    inputs=[]; masks=[]; targets=[]; target_masks=[]; cv=[]; groups=[]
    for (match,period),series in _groups(frames).items():
        numbers=[f.frame for f in series]
        for current in series[::stride]:
            desired=current.frame+int(round(horizon_s*current.fps))
            end_idx=bisect.bisect_left(numbers,desired)
            if end_idx==len(series) or abs(numbers[end_idx]-desired)>1:continue
            future=series[end_idx]
            x,m,ids=forecast_input(series,current,steps,interval_s)
            if not m[-1].any():continue
            target=np.zeros((MAX_PLAYERS,2),dtype=np.float32)
            mask=np.zeros((MAX_PLAYERS,),dtype=bool)
            predicted=np.zeros((MAX_PLAYERS,2),dtype=np.float32)
            for j,pid in enumerate(ids):
                p=current.player(pid);q=future.player(pid)
                if q is None or not (p.observed and q.observed):continue
                if p.team not in ('home','away'):continue
                # Clip constant-velocity prediction to pitch, same units as target.
                tx=float(np.clip(p.x+p.vx*horizon_s,-current.pitch_length/2,current.pitch_length/2))
                ty=float(np.clip(p.y+p.vy*horizon_s,-current.pitch_width/2,current.pitch_width/2))
                predicted[j]=[tx,ty]
                target[j]=[q.x,q.y]
                mask[j]=True
            if mask.sum()<2:continue
            # residual relative to constant velocity and in 10-metre units.
            inputs.append(x); masks.append(m);targets.append((target-predicted)/10.)
            target_masks.append(mask);cv.append(predicted);groups.append(match)
    if not inputs:
        raise ValueError('No valid forecast windows; use native FPS, enough consecutive frames and observed players')
    return {'x':np.stack(inputs),'valid':np.stack(masks),'residual':np.stack(targets),
            'target_mask':np.stack(target_masks),'cv':np.stack(cv),'match':np.asarray(groups)}


def make_forecast_model(hidden=48):
    torch,nn=_torch()
    class SocialForecaster(nn.Module):
        def __init__(self):
            super().__init__()
            self.embed=nn.Sequential(nn.Linear(N_FEATS,hidden),nn.ReLU(),nn.Linear(hidden,hidden))
            self.q=nn.Linear(hidden,hidden);self.k=nn.Linear(hidden,hidden)
            self.v=nn.Linear(hidden,hidden)
            self.norm=nn.LayerNorm(hidden)
            self.temporal=nn.GRU(hidden,hidden,batch_first=True)
            self.head=nn.Sequential(nn.Linear(hidden,hidden),nn.ReLU(),nn.Linear(hidden,2))
        def forward(self,x,valid):
            if x.ndim!=4:raise ValueError('Expected [B,T,N,F]')
            B,T,N,F=x.shape
            h=self.embed(x)*valid.unsqueeze(-1)
            logits=(self.q(h)@self.k(h).transpose(-1,-2))*(hidden**-.5)
            dist=torch.cdist(x[...,:2],x[...,:2]);logits=logits-2.0*dist
            logits=logits.masked_fill(~valid.unsqueeze(-2),-1e4)
            att=torch.softmax(logits,-1)
            ctx=att@self.v(h)
            h=self.norm(h+ctx)*valid.unsqueeze(-1)
            ordered=h.transpose(1,2).contiguous().reshape(B*N,T,hidden)
            _,hidden_states=self.temporal(ordered)
            final=hidden_states[0].reshape(B,N,hidden)
            return self.head(final)*valid[:,-1].unsqueeze(-1)
    return SocialForecaster()


def _errors(prediction,truth,mask):
    delta=np.linalg.norm((prediction-truth),axis=-1)
    selected=delta[mask]
    return float(selected.mean()) if len(selected) else None,int(len(selected))


def forecast_metrics(y_residual,model_residual,cv,mask):
    true=cv+10*y_residual
    forecast=cv+10*model_residual
    base,n=_errors(cv,true,mask)
    learned,_=_errors(forecast,true,mask)
    return {'n_player_predictions':n,'constant_velocity_mae_m':base,
            'graph_temporal_mae_m':learned,
            'metric':'mean Euclidean position error at fixed horizon; ADE/FDE require multistep trajectories'}


def train_forecaster(frames,model_path,heldout_match,horizon_s=1.,epochs=5,
                     batch_size=24,seed=23,stride=5,hidden=48):
    """Train on all OTHER matches; test match is held out by construction."""
    sources={f.source for f in frames}
    if len(sources)!=1:raise ValueError('Do not pool different tracking providers')
    torch,nn=_torch();torch.manual_seed(seed);np.random.seed(seed)
    data=forecast_dataset(frames,horizon_s,stride=stride)
    train_idx=np.flatnonzero(data['match']!=str(heldout_match))
    test_idx=np.flatnonzero(data['match']==str(heldout_match))
    if len(train_idx)==0 or len(test_idx)==0:
        raise ValueError('Need forecast windows for both train and held-out match')
    device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model=make_forecast_model(hidden).to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.002)
    data_t=torch.utils.data.TensorDataset(*[torch.tensor(data[k][train_idx]) for k in
                           ('x','valid','residual','target_mask')])
    loader=torch.utils.data.DataLoader(data_t,batch_size=batch_size,shuffle=True)
    for epoch in range(epochs):
        model.train(); losses=[]
        for x,valid,residual,mask in loader:
            x,valid,residual,mask=[arr.to(device) for arr in (x,valid,residual,mask)]
            opt.zero_grad()
            pred=model(x,valid)
            mse=((pred-residual)**2*mask.unsqueeze(-1)).sum()/(2*mask.sum().clamp(min=1))
            mse.backward();nn.utils.clip_grad_norm_(model.parameters(),2.)
            opt.step();losses.append(float(mse.detach().cpu()))
        print(f'forecast epoch={epoch+1}/{epochs} residual_mse_100={np.mean(losses):.4f}')
    model.eval();preds=[]
    with torch.no_grad():
        for i in np.array_split(test_idx,max(1,int(np.ceil(len(test_idx)/batch_size)))):
            x=torch.tensor(data['x'][i],device=device);m=torch.tensor(data['valid'][i],device=device)
            preds.append(model(x,m).cpu().numpy())
    predicted=np.concatenate(preds)
    metrics=forecast_metrics(data['residual'][test_idx],predicted,data['cv'][test_idx],data['target_mask'][test_idx])
    ckpt={'state_dict':model.cpu().state_dict(),'feature_count':N_FEATS,'hidden':hidden,
          'steps':5,'interval_s':.2,'horizon_s':float(horizon_s),'seed':seed,
          'trained_matches':sorted({str(g) for g in data['match'][train_idx]}),
          'heldout_match':str(heldout_match),'source':'observational_motion_only','provider':next(iter(sources))}
    path=Path(model_path);path.parent.mkdir(parents=True,exist_ok=True)
    torch.save(ckpt,path)
    return {'checkpoint':str(path),'heldout_match':str(heldout_match),
            'train_windows':len(train_idx),'test_windows':len(test_idx),
            'horizon_s':horizon_s,'device':str(device),'evaluation':metrics,
            'warning':'Observational motion prediction only. No pass-outcome or edited-action validity established.'}


def evaluate_forecaster(frames,path,test_match,stride=5):
    torch,_=_torch()
    ckpt=torch.load(path,map_location='cpu',weights_only=True)
    if any(f.source!=ckpt.get('provider') for f in frames):
        raise ValueError('Tracking provider differs from training checkpoint')
    if str(test_match) in ckpt['trained_matches']:
        raise ValueError('LEAKAGE: evaluation match appears in trained_matches')
    ds=forecast_dataset(frames,float(ckpt['horizon_s']),steps=int(ckpt['steps']),
                        interval_s=float(ckpt['interval_s']),stride=stride)
    idx=np.flatnonzero(ds['match']==str(test_match))
    if not len(idx):raise ValueError('No evaluation windows for requested match')
    model=make_forecast_model(int(ckpt['hidden']))
    model.load_state_dict(ckpt['state_dict']);model.eval()
    with torch.inference_mode():
        predictions=model(torch.tensor(ds['x'][idx]),torch.tensor(ds['valid'][idx])).numpy()
    return {'heldout_match':str(test_match),'horizon_s':ckpt['horizon_s'],
            'windows':len(idx),**forecast_metrics(ds['residual'][idx],predictions,
                                       ds['cv'][idx],ds['target_mask'][idx])}


def forecast_current(frames,frame,model_path):
    """Forecast all visible current IDs; model estimates are not ground truth."""
    torch,_=_torch()
    ckpt=torch.load(model_path,map_location='cpu',weights_only=True)
    if frame.source!=ckpt.get('provider'):
        raise ValueError('Tracking provider differs from training checkpoint')
    model=make_forecast_model(int(ckpt['hidden']))
    model.load_state_dict(ckpt['state_dict']);model.eval()
    x,valid,ids=forecast_input(frames,frame,int(ckpt['steps']),float(ckpt['interval_s']))
    with torch.inference_mode():
        residual=model(torch.tensor(x[None]),torch.tensor(valid[None]))[0].numpy()
    horizon=float(ckpt['horizon_s']);results=[]
    for j,id_ in enumerate(ids):
        p=frame.player(id_)
        if p is None:continue
        cv=(p.x+p.vx*horizon,p.y+p.vy*horizon)
        proposed=(cv[0]+10.*float(residual[j,0]),cv[1]+10.*float(residual[j,1]))
        proposed=(float(np.clip(proposed[0],-frame.pitch_length/2,frame.pitch_length/2)),
                  float(np.clip(proposed[1],-frame.pitch_width/2,frame.pitch_width/2)))
        results.append({'id':id_,'team':p.team,'x_now':p.x,'y_now':p.y,
                        'cv_x':cv[0],'cv_y':cv[1],
                        'predicted_x':proposed[0],'predicted_y':proposed[1],
                        'horizon_s':horizon,'provenance':'estimated'})
    return results
