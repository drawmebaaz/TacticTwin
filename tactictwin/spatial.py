"""Transparent geometry-based baseline. Scores are heuristics, NOT calibrated frequencies."""
from __future__ import annotations
import math
import numpy as np
from .schema import Frame, Player

FEATURE_NAMES = [
    "pass_distance", "forward_m", "lateral_m", "target_goal_distance",
    "carrier_goal_distance", "carrier_nearest_def", "receiver_nearest_def",
    "lane_clearance", "defenders_near_lane_3m", "defenders_near_lane_6m",
    "receiver_speed_toward_goal", "receiver_speed_toward_carrier", "carrier_speed",
    "passer_touches_line", "receiver_touches_line", "forwardness_cos",
    "time_to_interception_margin", "receiver_control_margin", "ball_to_passer",
    "receiver_x_attacking", "defenders_ahead_receiver", "distance_to_sideline",
]


def _distance_point_segment(point, a, b):
    """Distance to a finite 2D segment, without allocating temporary arrays."""
    px, py = point
    ax, ay = a
    vx, vy = b[0]-ax, b[1]-ay
    vv = vx*vx + vy*vy
    t = max(0.,min(1.,((px-ax)*vx+(py-ay)*vy)/vv)) if vv >= 1e-8 else 0.
    return math.hypot(px-(ax+t*vx),py-(ay+t*vy)),t


def attack_direction(f: Frame, team: str) -> int:
    return f.home_attacks * (1 if team == "home" else -1)


def expected_threat(f: Frame, x: float, y: float, team: str) -> float:
    """Smooth geometry proxy in [0,1], NOT a learned xT grid or goal probability."""
    goal_x = attack_direction(f, team) * f.pitch_length / 2
    d = math.hypot(goal_x - x, y)
    central = math.exp(-abs(y) / 22)
    return float(np.clip(0.66 * math.exp(-d / 23) + 0.34 * math.exp(-d / 55) * central, 0, 1))


def _enemy_players(f: Frame, p: Player):
    return [q for q in f.players if q.team in ("home", "away") and q.team != p.team]


def _interception_margin(p: Player, q: Player, defenders: list[Player], ball_speed: float = 17.) -> float:
    """Defender arrival time minus ball arrival time. Simple constant-speed model."""
    if not defenders:
        return 5.
    a, b = np.array([p.x, p.y]), np.array([q.x, q.y])
    v = b - a
    length = np.linalg.norm(v)
    if length < 1e-9:
        return 0.
    # Ignore first and last 10% due to ball carrier/receiver contacts.
    times = []
    for d in defenders:
        distance, t = _distance_point_segment((d.x, d.y), a, b)
        t = max(0.1, min(0.9, t))
        point = a + t * v
        distance = float(np.linalg.norm(np.asarray([d.x, d.y]) - point))
        defender_arrival = 0.2 + max(0., distance - 0.75) / 6.0
        ball_arrival = t * length / ball_speed
        times.append(defender_arrival - ball_arrival)
    return float(min(times))


def pass_features(f: Frame, passer_id: str, receiver_id: str) -> np.ndarray:
    p, q = f.player(passer_id), f.player(receiver_id)
    if not p or not q or p.id == q.id or p.team != q.team or p.team == "unknown":
        raise ValueError("Passer/receiver must be distinct teammates with known teams")
    defenders = _enemy_players(f, p)
    direction = attack_direction(f, p.team)
    dx, dy = q.x-p.x, q.y-p.y
    length = math.hypot(dx, dy)
    vv = length*length
    near_carrier = 45.
    near_receiver = 45.
    lane_clearance = 35.
    lane_3 = lane_6 = ahead = 0
    margin = 5. if not defenders else float('inf')
    # One pass over defenders provides lane clearance, pressure, interception
    # margin and ahead-of-receiver counts. Previously lane geometry ran twice.
    for d in defenders:
        cx, cy = d.x-p.x, d.y-p.y
        near_carrier = min(near_carrier, math.hypot(cx,cy))
        near_receiver = min(near_receiver, math.hypot(d.x-q.x,d.y-q.y))
        t = max(0., min(1., (cx*dx+cy*dy)/vv)) if vv >= 1e-8 else 0.
        clearance = math.hypot(cx-t*dx,cy-t*dy)
        lane_clearance = min(lane_clearance,clearance)
        lane_3 += clearance < 3
        lane_6 += clearance < 6
        ahead += (d.x-q.x)*direction>0
        if length < 1e-9:
            candidate_margin = 0.
        else:
            u = max(.1,min(.9,t))
            distance = math.hypot(cx-u*dx,cy-u*dy)
            defender_arrival = .2 + max(0.,distance-.75)/6.
            ball_arrival = u*length/17.
            candidate_margin = defender_arrival-ball_arrival
        margin = min(margin,candidate_margin)
    goal_x = direction * f.pitch_length / 2
    carrier_goal = math.hypot(goal_x-p.x,p.y)
    target_goal = math.hypot(goal_x-q.x,q.y)
    rx = q.vx*direction
    along = (q.vx*(p.x-q.x)+q.vy*(p.y-q.y))/max(length,1.)
    ball_to_p = math.hypot(f.ball[0]-p.x,f.ball[1]-p.y) if f.ball is not None else 0.
    values = [
        length, direction*dx, abs(dy), target_goal, carrier_goal,
        near_carrier, near_receiver, lane_clearance, lane_3, lane_6,
        rx, along, math.hypot(p.vx,p.vy),
        float(abs(p.y)>f.pitch_width/2-5),float(abs(q.y)>f.pitch_width/2-5),
        direction*dx/max(length,1.),margin,
        near_receiver/max(length/17,.2),ball_to_p,
        direction*q.x,ahead,max(0.,f.pitch_width/2-abs(q.y)),
    ]
    result = np.asarray(values,dtype=np.float64)
    if len(result)!=len(FEATURE_NAMES) or not np.isfinite(result).all():
        raise AssertionError("Feature contract broken")
    return result


def _score_feature_vector(values: np.ndarray) -> float:
    # Same heuristic formula as v0.5. Never describe as a calibrated probability.
    x = dict(zip(FEATURE_NAMES,values))
    z = (1.85 - 0.037*x["pass_distance"]
         + .075*min(x["receiver_nearest_def"],12)
         + .18*min(x["lane_clearance"],8)
         - .42*x["defenders_near_lane_3m"]
         - .12*x["defenders_near_lane_6m"]
         - .06*max(0.,5.-x["carrier_nearest_def"])
         + .32*max(-2.,min(2.,x["time_to_interception_margin"]))
         - .005*max(0.,x["forward_m"]))
    return float(1/(1+math.exp(-float(np.clip(z,-20,20)))))


def heuristic_pass_success(f: Frame, passer_id: str, receiver_id: str) -> float:
    return _score_feature_vector(pass_features(f,passer_id,receiver_id))


def pass_options(f: Frame, estimator=None, passer_id=None, *, with_features=False):
    p = f.player(passer_id or f.possession_id)
    if p is None:
        return ([],{}) if with_features else []
    rows=[]
    features={}
    xt_before=expected_threat(f,p.x,p.y,p.team)
    direction=attack_direction(f,p.team)
    for q in f.eligible_receivers(p.id):
        # Compute features once and reuse in recommendations, not three times.
        if estimator is None or estimator is heuristic_pass_success or with_features:
            vector=pass_features(f,p.id,q.id)
            if with_features:features[q.id]=vector
        else:
            vector=None
        score=float((estimator(f,p.id,q.id) if estimator is not None and
                     estimator is not heuristic_pass_success else _score_feature_vector(vector)))
        xt_after=expected_threat(f,q.x,q.y,p.team)
        gain=xt_after-xt_before
        rows.append({"passer_id":p.id,"receiver_id":q.id,"team":q.team,
                     "score":score,"estimated_xt_gain":round(gain,5),
                     "heuristic_value":round(score*gain,5),
                     "forward_m":round(direction*(q.x-p.x),2),
                     "distance_m":round(p.distance_to(q.x,q.y),2),
                     "provenance":"estimated","score_kind":"uncalibrated" if estimator is None else "model_estimate"})
    rows.sort(key=lambda r:r['heuristic_value'],reverse=True)
    return (rows,features) if with_features else rows


def pressure_on_carrier(f: Frame) -> dict:
    p = f.player(f.possession_id)
    if p is None:
        return {"nearest_defender_m":None,"defenders_within_5m":None,"provenance":"unavailable"}
    distances = [q.distance_to(p.x,p.y) for q in _enemy_players(f,p)]
    return {"nearest_defender_m":min(distances) if distances else None,
            "defenders_within_5m":sum(d<5 for d in distances),"provenance":"derived"}
