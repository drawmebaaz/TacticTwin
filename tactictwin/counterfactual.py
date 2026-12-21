"""Editable state & what-if geometry with explicit noncausal assumptions."""
from __future__ import annotations
from dataclasses import replace
import math
from .schema import Frame, Player
from .spatial import pass_options, _distance_point_segment


def move_player(f: Frame, player_id: str, x: float, y: float, horizon_s: float = 1.0,
                top_speed: float = 9.0, allow_unreachable: bool = False) -> Frame:
    p = f.player(player_id)
    if p is None:
        raise ValueError("Unknown player")
    if abs(x) > f.pitch_length / 2 or abs(y) > f.pitch_width / 2:
        raise ValueError("Move is outside field")
    distance = p.distance_to(x,y)
    if not allow_unreachable and distance > top_speed * horizon_s + 1e-9:
        raise ValueError(f"Movement {distance:.1f}m impossible in {horizon_s:.1f}s at speed <= {top_speed:.1f}m/s")
    new_players=tuple(replace(q,x=float(x),y=float(y),provenance="hypothetical") if q.id==p.id else q for q in f.players)
    new_ball=(float(x),float(y)) if f.possession_id==p.id and f.ball is not None else f.ball
    return replace(f,players=new_players,ball=new_ball)


def defender_response(before: Frame, after: Frame, changed_id: str, policy: str, horizon_s: float=1.0):
    """Geometric response policy (not learned nor causally validated)."""
    if policy=="static":
        return after
    original, moved = before.player(changed_id), after.player(changed_id)
    if original is None or moved is None:
        raise ValueError("Invalid changed player")
    poss=before.player(before.possession_id)
    if poss is None or original.team != poss.team:
        raise ValueError("Defender-response rules only apply when moving a member of the possessing team; use static for defender edits")
    enemies = [q for q in before.players if q.team in {"home","away"} and q.team != original.team]
    if not enemies:
        return after
    if policy == "marker_follows":
        d = min(enemies,key=lambda e:e.distance_to(original.x,original.y))
        target=(d.x+0.65*(moved.x-original.x),d.y+0.65*(moved.y-original.y))
    elif policy == "lane_cover":
        poss = after.player(after.possession_id)
        if poss is None or poss.team != moved.team:
            return after
        d = min(enemies,key=lambda e:_distance_point_segment((e.x,e.y),(poss.x,poss.y),(moved.x,moved.y))[0])
        target=(d.x+0.5*(moved.x-d.x),d.y+0.5*(moved.y-d.y))
    else:
        raise ValueError("policy must be static, marker_follows or lane_cover")
    # Velocity envelope. Defenders do not teleport beyond 9 m/s * horizon.
    dx,dy=target[0]-d.x,target[1]-d.y
    dist=math.hypot(dx,dy)
    fraction=min(1.,(9.*horizon_s)/max(dist,1e-9))
    nx=max(-after.pitch_length/2,min(after.pitch_length/2,d.x+dx*fraction))
    ny=max(-after.pitch_width/2,min(after.pitch_width/2,d.y+dy*fraction))
    return replace(after,players=tuple(replace(p,x=nx,y=ny,provenance="simulated") if p.id==d.id else p for p in after.players))


def compare_scenarios(f: Frame, changed_id: str, x: float, y: float, policy="static", horizon_s=1.0,estimator=None):
    edited=move_player(f,changed_id,x,y,horizon_s=horizon_s)
    resulting=defender_response(f,edited,changed_id,policy,horizon_s=horizon_s)
    before={o["receiver_id"]:o for o in pass_options(f,estimator)}
    after={o["receiver_id"]:o for o in pass_options(resulting,estimator)}
    changes=[]
    for rid in sorted(before.keys() & after.keys()):
        changes.append({"receiver_id":rid,"before_score":before[rid]["score"],
                        "after_score":after[rid]["score"],
                        "delta_score":after[rid]["score"]-before[rid]["score"],
                        "before_value":before[rid]["heuristic_value"],
                        "after_value":after[rid]["heuristic_value"],
                        "delta_value":after[rid]["heuristic_value"]-before[rid]["heuristic_value"]})
    changes.sort(key=lambda x:x["delta_value"],reverse=True)
    return {"edited_frame":resulting,"changes":changes,
            "assumptions":{"response_policy":policy,"horizon_seconds":horizon_s,
                           "label":"MODEL-BASED, NOT A CAUSAL EFFECT",
                           "response_evidence":"Unvalidated heuristics in TacticTwin v0.1"}}
