"""Build one row per ACTUAL attempted pass; do not fabricate outcomes for alternatives.

CSV schema: match_id,period,frame,passer_id,receiver_id,success
CSV frame = observed pass-release frame; model reads at (frame - guard_frames).
"""
from __future__ import annotations
import csv
import bisect
import numpy as np
from .spatial import pass_features, FEATURE_NAMES


def load_labels(path):
    rows=[]
    with open(path,newline="",encoding="utf8") as f:
        reader=csv.DictReader(f)
        required={"match_id","period","frame","passer_id","receiver_id","success"}
        if not reader.fieldnames or not required <= set(reader.fieldnames):
            raise ValueError(f"Label CSV must have columns {sorted(required)}")
        for line_no,r in enumerate(reader,2):
            if r["success"].strip() not in ("0","1"):
                raise ValueError(f"Invalid binary pass-success label at CSV row {line_no}")
            rows.append({"match_id":str(r["match_id"]),"period":int(r["period"]),
                         "frame":int(r["frame"]),"passer_id":str(r["passer_id"]),
                         "receiver_id":str(r["receiver_id"]),"success":int(r["success"]),
                         "label_source":r.get("label_source","unknown")})
    return rows


def build_examples(frames, labels, guard_frames=2, max_lag_frames=2):
    """Pick nearest available frame at or BEFORE release-guard in same period and match."""
    if guard_frames < 0 or max_lag_frames < 0:
        raise ValueError("Guard/lag must be nonnegative")
    keys={}
    for frame in sorted(frames,key=lambda f:(f.match_id,f.period,f.frame)):
        keys.setdefault((frame.match_id,frame.period),[]).append(frame)
    indices={k:[f.frame for f in v] for k,v in keys.items()}
    examples=[]; skipped={}
    for r in labels:
        group=(r["match_id"],r["period"])
        members=keys.get(group,[])
        if not members:
            skipped["missing_match_period"]=skipped.get("missing_match_period",0)+1
            continue
        target=r["frame"]-guard_frames
        index=bisect.bisect_right(indices[group],target)-1
        if index<0 or target-members[index].frame>max_lag_frames:
            skipped["missing_guard_frame"]=skipped.get("missing_guard_frame",0)+1
            continue
        state=members[index]
        p,q=state.player(r["passer_id"]),state.player(r["receiver_id"])
        if not p or not q or p.team!=q.team or p.team=="unknown":
            skipped["missing_player_or_team"]=skipped.get("missing_player_or_team",0)+1
            continue
        x=pass_features(state,p.id,q.id)
        examples.append({"x":x,"y":r["success"],"state":state,"passer_id":p.id,
                         "receiver_id":q.id,"match_id":state.match_id,"decision_frame":state.frame,
                         "release_frame":r["frame"],"label_source":r["label_source"]})
    return examples,skipped


def to_xy(examples):
    if not examples:
        raise ValueError("No valid examples; use stride=1 and check matching frame IDs")
    return (np.stack([e["x"] for e in examples]).astype(float),
            np.asarray([e["y"] for e in examples],dtype=int),
            np.asarray([e["match_id"] for e in examples],dtype=str))
