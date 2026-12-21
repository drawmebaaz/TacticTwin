"""Deterministic synthetic football-like states for smoke tests and UI demo ONLY."""
from __future__ import annotations
import csv
from pathlib import Path
import numpy as np
from .schema import Player, Frame, save_jsonl
from .spatial import heuristic_pass_success


def generate(seed=18, match_count=3, frames_per_match=90):
    rng=np.random.default_rng(seed)
    frames=[]
    label_rows=[]
    for match in range(match_count):
        base=[]
        for team in ("home","away"):
            for i in range(11):
                # Alternating lines, non-realistic but within pitch.
                x= float(rng.uniform(-38,17) if team=="home" else rng.uniform(-17,38))
                y= float(rng.uniform(-29,29))
                base.append((f"{team[0]}{i}",team,x,y))
        for frame_id in range(frames_per_match):
            t=frame_id/10
            players=[]
            for id_,team,x,y in base:
                vx=0.5*np.sin(0.32*t+len(id_)*0.4 + (2 if team=="away" else 0))
                vy=0.65*np.cos(0.13*t+int(id_[-1])*0.5)
                xx=np.clip(x+vx*t,-49,49)
                yy=np.clip(y+vy*t,-31,31)
                players.append(Player(id_,team,float(xx),float(yy),float(vx),float(vy)))
            poss_team="home" if (frame_id//30)%2==0 else "away"
            passer=next(p for p in players if p.id==f"{poss_team[0]}5")
            f=Frame(f"synthetic_{match}",frame_id,1,10.,tuple(players),
                    (passer.x,passer.y),passer.id,1,105.,68.,True,"synthetic")
            frames.append(f)
            if frame_id >= 2 and frame_id%5==0:
                receivers=f.eligible_receivers()
                q=receivers[int(rng.integers(0,len(receivers)))]
                prob=heuristic_pass_success(f,passer.id,q.id)
                # This is a Bernoulli draw from a heuristic, NOT observed football.
                success=int(rng.random() < prob)
                label_rows.append({"match_id":f.match_id,"period":f.period,
                                   "frame":f.frame,"passer_id":passer.id,
                                   "receiver_id":q.id,"success":success,"label_source":"synthetic"})
    return frames,label_rows


def write_demo(directory, seed=18,match_count=3,frames_per_match=90):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    frames,labels=generate(seed,match_count,frames_per_match)
    save_jsonl(frames,directory/"states.jsonl")
    with (directory/"passes.csv").open("w",newline="",encoding="utf8") as f:
        writer=csv.DictWriter(f,fieldnames=list(labels[0].keys()))
        writer.writeheader()
        writer.writerows(labels)
    return directory/"states.jsonl",directory/"passes.csv"
