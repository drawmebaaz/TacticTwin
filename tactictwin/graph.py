"""Lightweight spatiotemporal graph attention model written with native PyTorch.

No PyTorch Geometric or CUDA-specific custom extensions are needed. Untrained outputs
are meaningless; use only after supervised training and held-out evaluation.
"""
from __future__ import annotations
import bisect
import numpy as np

NODE_FEATURES = 10
MAX_NODES = 24


def graph_input(frames: list, decision_state, passer_id: str, receiver_id: str,
                steps: int = 5, step_frames: int = 2, max_nodes: int = MAX_NODES):
    """Produces [T,N,F] and [T,N] valid masks, with only past and present frames.

    Every missing player at a timestep is masked out, NOT presented as an observed
    player at (0,0). For real training, tracking must be sampled at native 10 Hz.
    """
    p=decision_state.player(passer_id); q=decision_state.player(receiver_id)
    if p is None or q is None or p.team != q.team:
        raise ValueError("Passer and receiver must be present teammates")
    ids=[p.id,q.id]+[x.id for x in sorted(decision_state.players,key=lambda x:x.id)
                        if x.id not in (p.id,q.id)]
    if len(ids)>max_nodes:
        ids=ids[:max_nodes]
    same=[f for f in frames if f.match_id==decision_state.match_id and
          f.period==decision_state.period and f.frame<=decision_state.frame]
    same.sort(key=lambda f:f.frame)
    numbers=[f.frame for f in same]
    data=np.zeros((steps,max_nodes,NODE_FEATURES),dtype=np.float32)
    mask=np.zeros((steps,max_nodes),dtype=bool)
    direction=decision_state.home_attacks * (1 if p.team=="home" else -1)
    for t in range(steps):
        requested=decision_state.frame-(steps-1-t)*step_frames
        index=bisect.bisect_right(numbers,requested)-1
        if index<0 or requested-numbers[index]>1:
            continue
        fr=same[index]
        for j,id_ in enumerate(ids):
            player=fr.player(id_)
            if player is None:
                continue
            ball_distance=(player.distance_to(*fr.ball)/80) if fr.ball is not None else 0.
            data[t,j,:]=np.asarray([
                player.x*direction/52.5,player.y/34.,player.vx*direction/10,
                player.vy/10,1. if player.team==p.team else -1.,
                1. if id_==passer_id else 0.,1. if id_==receiver_id else 0.,
                ball_distance,1. if player.observed else 0.,
                1. if player.role=="goalkeeper" else 0.
            ],dtype=np.float32)
            mask[t,j]=True
    if not mask[-1,0] or not mask[-1,1]:
        raise AssertionError("Passer/receiver absent at decision frame")
    return data,mask


def make_graph_dataset(examples, frames, steps=5, step_frames=2):
    x=[]; masks=[]; y=[]; match=[]
    # Build once per match/period, rather than re-filtering all frames per event.
    by_group={}
    for f in frames:
        by_group.setdefault((f.match_id,f.period),[]).append(f)
    for e in examples:
        group=(e["match_id"],e["state"].period)
        state,mask=graph_input(by_group[group],e["state"],e["passer_id"],e["receiver_id"],steps,step_frames)
        x.append(state);masks.append(mask);y.append(e["y"]);match.append(e["match_id"])
    return np.asarray(x,dtype=np.float32),np.asarray(masks,dtype=bool),np.asarray(y,dtype=np.float32),np.asarray(match)


def _torch():
    try:
        import torch
        from torch import nn
        return torch,nn
    except ImportError as exc:
        raise RuntimeError("Graph training requires PyTorch: pip install -e '.[gnn]'") from exc

# Define the model through a factory so geometry + baseline work even without torch.
def make_graph_model(hidden=48,heads=2):
    torch,nn=_torch()
    class GraphLayer(nn.Module):
        def __init__(self):
            super().__init__()
            self.q=nn.Linear(hidden,hidden)
            self.k=nn.Linear(hidden,hidden)
            self.v=nn.Linear(hidden,hidden)
            self.o=nn.Linear(hidden,hidden)
            self.norm=nn.LayerNorm(hidden)
        def forward(self,h,coords,valid):
            # h: [B,T,N,H]. Attention to nearby and distant players.
            scale=hidden**-0.5
            scores=torch.matmul(self.q(h),self.k(h).transpose(-1,-2))*scale
            distances=torch.cdist(coords,coords,p=2)
            scores=scores-2.5*distances
            scores=scores.masked_fill(~valid.unsqueeze(-2),-1e5)
            weights=torch.softmax(scores,dim=-1)
            weights=weights*valid.unsqueeze(-1)
            combined=torch.matmul(weights,self.v(h))
            return self.norm(h+self.o(combined))*valid.unsqueeze(-1)
    class TemporalGraphNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.embed=nn.Sequential(nn.Linear(NODE_FEATURES,hidden),nn.ReLU(),nn.Linear(hidden,hidden))
            self.gnn1=GraphLayer();self.gnn2=GraphLayer()
            self.temporal=nn.GRU(hidden,hidden,batch_first=True)
            self.head=nn.Sequential(nn.Linear(hidden*4+3,hidden),nn.ReLU(),nn.Dropout(0.1),nn.Linear(hidden,1))
        def forward(self,x,valid):
            if x.ndim!=4 or valid.ndim!=3:
                raise ValueError("Expected x [B,T,N,F], valid [B,T,N]")
            h=self.embed(x)*valid.unsqueeze(-1)
            coords=x[...,:2]
            h=self.gnn1(h,coords,valid)
            h=self.gnn2(h,coords,valid)
            B,T,N,H=h.shape
            history=h.transpose(1,2).reshape(B*N,T,H)
            # Recurrent unobserved steps have no new signal; masked embeddings = 0.
            _,last=self.temporal(history)
            last=last.squeeze(0).reshape(B,N,H)
            a,b=last[:,0],last[:,1]
            raw=x[:,-1]
            geometry=torch.stack((raw[:,1,0]-raw[:,0,0],raw[:,1,1]-raw[:,0,1],
                                  (raw[:,1,:2]-raw[:,0,:2]).norm(dim=-1)),dim=-1)
            combined=torch.cat([a,b,b-a,a*b,geometry],dim=-1)
            return self.head(combined).squeeze(-1)
    return TemporalGraphNet()


def train_graph(examples, frames, path, epochs=10, seed=9, train_matches=None, hidden=48):
    import json
    from pathlib import Path
    torch,nn=_torch()
    torch.manual_seed(seed);np.random.seed(seed)
    x,mask,y,groups=make_graph_dataset(examples,frames)
    if len(y)==0:
        raise ValueError("No data")
    if train_matches is not None:
        select=np.isin(groups,list(train_matches)); x=x[select];mask=mask[select];y=y[select];groups=groups[select]
    if len(y)==0:
        raise ValueError("No training data for selected matches")
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model=make_graph_model(hidden).to(device)
    optim=torch.optim.AdamW(model.parameters(),lr=8e-4,weight_decay=1e-3)
    loss_fn=nn.BCEWithLogitsLoss()
    dataset=torch.utils.data.TensorDataset(torch.tensor(x),torch.tensor(mask),torch.tensor(y))
    loader=torch.utils.data.DataLoader(dataset,batch_size=32,shuffle=True)
    for epoch in range(epochs):
        model.train()
        losses=[]
        for xb,mb,yb in loader:
            xb,mb,yb=xb.to(device),mb.to(device),yb.to(device)
            optim.zero_grad()
            loss=loss_fn(model(xb,mb),yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),2.)
            optim.step();losses.append(float(loss.detach().cpu()))
        print(f"epoch={epoch+1}/{epochs} train_bce={np.mean(losses):.4f} device={device}")
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    torch.save({"state_dict":model.cpu().state_dict(),"hidden":hidden,"feature_count":NODE_FEATURES,
                "provider":examples[0]["state"].source,"steps":5,"step_frames":2,
                "seed":seed,"trained_matches":[str(g) for g in sorted(set(groups))]},path)
    return {"model":str(path),"n_examples":len(y),"device":str(device),
            "important":"Train loss only; use separate-match test data for generalization"}


def load_graph_estimator(model_path):
    """Load one trusted weights-only checkpoint and return an estimator callable.

    Callable signature: (frame, passer_id, receiver_id, history_frames).
    Input histories must contain the decision frame and relevant prior states.
    """
    torch,nn=_torch()
    bundle=torch.load(model_path,map_location="cpu",weights_only=True)
    model=make_graph_model(int(bundle["hidden"]))
    model.load_state_dict(bundle["state_dict"]);model.eval()
    def scorer(f,passer_id,receiver_id,history_frames):
        if bundle["provider"]!=f.source:
            raise ValueError(f"Provider mismatch: {f.source} != {bundle['provider']}")
        x,m=graph_input(history_frames,f,passer_id,receiver_id,
                        int(bundle["steps"]),int(bundle["step_frames"]))
        with torch.inference_mode():
            return float(torch.sigmoid(model(torch.tensor(x[None]),torch.tensor(m[None]))).item())
    return scorer


def graph_predict(model_path,frames,decision_state,passer_id,receiver_id):
    return load_graph_estimator(model_path)(decision_state,passer_id,receiver_id,frames)
