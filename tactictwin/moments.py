"""Shortlist pressure moments in a tracking file. No looking at pass outcomes."""
from .spatial import pressure_on_carrier

def shortlist(frames, limit=6):
    """Select distinct moments with known possession, opposition and a passing option."""
    candidates = []
    for i, f in enumerate(frames):
        p = f.player(f.possession_id)
        if not p or p.team not in ('home','away') or not f.eligible_receivers():
            continue
        distance = pressure_on_carrier(f)['nearest_defender_m']
        if distance is None:
            continue
        candidates.append((distance, i, f.match_id, f.period, f.frame, f.fps, p.id))
    kept = []
    for distance, i, match, period, number, fps, carrier in sorted(candidates):
        if any(d['match']==match and d['period']==period and abs(number-d['frame']) < fps*2 for d in kept):
            continue
        kept.append(dict(index=i, match=match, frame=number, period=period, carrier=carrier,
                         seconds=round(number/fps,2), nearest_m=round(distance,2)))
        if len(kept)>=limit:
            break
    return sorted(kept,key=lambda r:r['index'])
