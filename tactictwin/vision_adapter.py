"""Bridge specifically for the earlier Football Vision YOLO project CSV.

Requires valid pitch_x_m/pitch_y_m. Pixel coordinates cannot be mistaken for
field metres. Clustering team 0/1 assignments are arbitrary and must be mapped
by a user who inspected the original video.
"""
from __future__ import annotations
import csv
import math
from collections import defaultdict
from .schema import Player,Frame


def _coordinate(row,key):
    value=row.get(key,"")
    try:
        z=float(value)
        return z if math.isfinite(z) else None
    except (ValueError,TypeError):
        return None


def load_football_vision_csv(path,match_id,team0,team1,fps=25.,origin="centered", *, audit=None):
    if team0 not in {"home","away"} or team1 not in {"home","away"} or team0==team1:
        raise ValueError("Must explicitly map team clusters 0 and 1 to opposite home/away teams")
    if fps<=0:
        raise ValueError("fps must be positive")
    if origin not in ("centered","corner"):
        raise ValueError("origin must be centered or corner")
    groups=defaultdict(list)
    with open(path,newline="",encoding="utf8") as fp:
        reader=csv.DictReader(fp)
        need={"frame","track_id","role","team","pitch_x_m","pitch_y_m","has_ball"}
        if not reader.fieldnames or not need<=set(reader.fieldnames):
            raise ValueError(f"CSV must contain {sorted(need)}")
        for row in reader:
            groups[int(row['frame'])].append(row)
    # Causal velocity from recent track positions. Reset after large jumps, label changes and gaps.
    from collections import deque
    history = defaultdict(deque)
    frames=[]
    for number,items in sorted(groups.items()):
        players=[];ball=None;holder=None;best_confidence=-1.
        for row in items:
            x=_coordinate(row,'pitch_x_m'); y=_coordinate(row,'pitch_y_m')
            if x is None or y is None:
                continue
            if origin=="corner":
                x-=52.5
                y-=34.
            # Strict CSV imports flag a coordinate convention mismatch. The web
            # video path can also contain spectators, bench staff and false detections.
            if audit is not None and (abs(x)>52.5 or abs(y)>34):
                audit['outside']=audit.get('outside',0)+1
                continue
            if abs(x)>55 or abs(y)>37:
                raise ValueError('Pitch coordinates out of 105x68m field; check calibration and --origin')
            role=str(row['role']).lower()
            if role=='ball':
                confidence=_coordinate(row,'confidence') or 0.
                if confidence>best_confidence:
                    best_confidence=confidence
                    ball=(x,y)
                continue
            if role not in ('player','goalkeeper','referee'):
                continue
            try:
                pid=int(row['track_id'])
            except (ValueError,TypeError):
                continue
            if pid<0:
                continue
            cluster=str(row.get('team','')).strip()
            team={'0':team0,'1':team1}.get(cluster,'unknown')
            if role=='referee':team='unknown'
            past=history[pid]
            if past and (number-past[-1][0] > max(1, .15*fps) or team!=past[-1][3]):
                past.clear()
            while past and number-past[0][0] > max(1, round(.32*fps)):
                past.popleft()
            vx=vy=0.
            if past and number>past[0][0]:
                elapsed=(number-past[0][0])/fps
                vx=(x-past[0][1])/elapsed
                vy=(y-past[0][2])/elapsed
                if math.hypot(vx,vy)>11.5:
                    past.clear()
                    vx=vy=0.
            past.append((number,x,y,team))
            players.append(Player(str(pid),team,x,y,vx,vy,observed=True,role=role))
            if str(row.get('has_ball','')).strip().lower() in ('1','true','yes'):
                holder=str(pid)
        if players:
            fr=Frame(str(match_id),number,1,float(fps),tuple(players),ball,holder,1,105.,68.,ball is not None,'football_vision')
            fr.validate();frames.append(fr)
    if not frames:
        raise ValueError('No calibrated player coordinates found. Supply --calibration in Football Vision first; do not treat pixels as metres.')
    return frames
