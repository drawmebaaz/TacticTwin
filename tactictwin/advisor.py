"""Transparent decision support. No action is proven optimal from observational data.

Scores are *unvalidated estimates* unless supplied with a separately audited,
held-out-match evidence report. Never confuse pass-choice with pass-completion.
"""
from __future__ import annotations
import math
from .schema import Frame
from .spatial import pass_options, pass_features, FEATURE_NAMES, expected_threat, pressure_on_carrier, attack_direction


def _why(features: dict, forward: float, xt_gain: float, score: float) -> list[str]:
    lines=[]
    if forward>12: lines.append(f"advances play {forward:.0f} m")
    elif forward < -5: lines.append("recycles possession backwards")
    if features['lane_clearance'] < 2.8: lines.append("defender close to passing lane")
    else: lines.append("relatively clear passing lane")
    if features['receiver_nearest_def'] < 3.5: lines.append("receiver under immediate pressure")
    else: lines.append("receiver has space")
    if features['pass_distance'] > 30: lines.append("long-pass execution risk")
    if xt_gain>0.02: lines.append("increases expected-threat proxy")
    if score<0.55: lines.append("low uncalibrated completion score")
    return lines


def recommendations(frame: Frame, estimator=None, limit: int=5, turnover_penalty: float=.06,
                    *, options=None, cached_features=None) -> list[dict]:
    """Rank feasible attempted passes with estimated threat-after-completion vs loss proxy.

    The quantity is a deliberate, auditable *decision heuristic*, not a learned
    outcome distribution, expected goals, or empirically calibrated win probability.
    """
    if not 0<=turnover_penalty<=1: raise ValueError("turnover_penalty must be in [0,1]")
    carrier=frame.player(frame.possession_id)
    if not carrier or carrier.team not in ("home","away"):
        return []
    if options is None:
        options, cached_features = pass_options(frame,estimator,with_features=True)
    cached_features = cached_features or {}
    baseline_xt=expected_threat(frame,carrier.x,carrier.y,carrier.team)
    result=[]
    for option in options:
        receiver=frame.player(option['receiver_id'])
        if receiver is None:continue
        feat=dict(zip(FEATURE_NAMES,cached_features.get(receiver.id)
                      if receiver.id in cached_features else pass_features(frame,carrier.id,receiver.id)))
        score=float(option['score'])
        post_xt=expected_threat(frame,receiver.x,receiver.y,carrier.team)
        # Scoring includes an explicitly assumed penalty for loss of possession;
        # negative forward actions can still be chosen if sufficiently safe.
        utility=score*(post_xt-baseline_xt) - (1-score)*(baseline_xt+turnover_penalty)
        result.append({
            'rank':0,'action':'Pass','receiver_id':receiver.id,
            'estimated_success_score':round(score,4),
            'expected_threat_gain_if_completed':round(post_xt-baseline_xt,5),
            'decision_utility_proxy':round(float(utility),5),
            'forward_metres':option['forward_m'],
            'distance_metres':option['distance_m'],
            'evidence':'uncalibrated geometry' if estimator is None else 'external trained model (requires independent validation)',
            'reasoning':_why(feat,float(option['forward_m']),post_xt-baseline_xt,score),
            'confidence_label':'NOT a validated optimal tactic',
            'parameter_turnover_penalty':turnover_penalty,
        })
    result.sort(key=lambda r:(r['decision_utility_proxy'],r['estimated_success_score']),reverse=True)
    for i,r in enumerate(result):r['rank']=i+1
    return result[:limit]


def evidence_status(frame:Frame, report:dict|None=None)->dict:
    """Expose verification state, never silently promote demo or toy results."""
    if frame.source in ('synthetic','hypothetical_simulation'):
        return {'level':'DEMO ONLY','reason':'Synthetic inputs are not observational match evidence', 'validated':False}
    if not report:
        return {'level':'UNVALIDATED ESTIMATES','reason':'No external held-out real-match evaluation has been provided', 'validated':False}
    if report.get('real_matches_evaluated',0)<3 or not report.get('human_verified_labels',False):
        return {'level':'INSUFFICIENT EVIDENCE','reason':'Need >=3 held-out real matches and independently verified pass outcomes', 'validated':False}
    # This is a descriptive verified-EVALUATION status, not an optimal-tactic proof.
    return {'level':'EVALUATED ON OBSERVED PASSES', 'reason':'The report covers observed pass outcomes only, not counterfactual optimality', 'validated':False}
