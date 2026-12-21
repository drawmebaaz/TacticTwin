"""Portable interchange adapter for external trackers (including after SoccerNet export).

Not a reader for TrackLab's native internal DB: upstream must export this documented CSV.
"""
from __future__ import annotations
import csv
from collections import defaultdict
from .schema import Frame,Player


def import_tracker_csv(path, default_fps=25., pitch_length=105., pitch_width=68.):
    required={"match_id","period","frame","player_id","team","x","y"}
    groups=defaultdict(list)
    with open(path,newline="",encoding="utf8") as fp:
        reader=csv.DictReader(fp)
        if not reader.fieldnames or not required <= set(reader.fieldnames):
            raise ValueError(f"Tracker CSV missing required columns: {sorted(required)}")
        for row in reader:
            if not row["player_id"].strip():
                continue
            groups[(row["match_id"],int(row["period"]),int(row["frame"]))].append(row)
    frames=[]
    for (match,period,frame_number),rows in sorted(groups.items()):
        people=[]
        for row in rows:
            detected=str(row.get("observed", "1")).lower() in ("1","true","yes")
            people.append(Player(row["player_id"],row["team"],float(row["x"]),float(row["y"]),
                                 float(row.get("vx") or 0),float(row.get("vy") or 0), detected,
                                 row.get("role") or "player","observed" if detected else "estimated"))
        first=rows[0]
        ball=((float(first["ball_x"]),float(first["ball_y"]))
              if first.get("ball_x") not in (None,"") and first.get("ball_y") not in (None,"") else None)
        f=Frame(match,frame_number,period,float(first.get("fps") or default_fps),tuple(people),ball,
                first.get("possession_id") or None,int(first.get("home_attacks") or 1),
                pitch_length,pitch_width,bool(ball),"tracker_csv")
        f.validate();frames.append(f)
    if not frames:
        raise ValueError("No valid player rows")
    return frames
