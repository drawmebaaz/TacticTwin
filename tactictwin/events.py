"""Conservative SkillCorner Dynamic Events conversion.

Only explicit line_breaking_pass rows with named passer, receiver and outcome
become labels. Coverage is necessarily selective; never call them 'all passes'.
"""
from __future__ import annotations
import csv
import json
from collections import Counter
from pathlib import Path
from .skillcorner import _build_roster
from .supervision import build_examples

VALID_SUCCESS = {'successful': 1, 'success': 1, 'completed': 1,
                 'unsuccessful': 0, 'failed': 0, 'incomplete': 0}


def _pick(row, *names):
    for name in names:
        value = row.get(name)
        if value is not None and str(value).strip() not in {'', 'nan', 'None'}:
            return str(value).strip()
    return None


def _canonical_id(value):
    if value is None:return None
    # Some CSV serializers export integer IDs as floating text (e.g. 42.0).
    try:
        number=float(value)
        if number.is_integer() and 0 <= number < 2**53:
            return str(int(number))
    except ValueError:
        pass
    return value


def extract_explicit_passes(events_csv, metadata_json, frames=None, guard_frames=2,
                            max_lag_frames=2, max_ball_gap_m=5.):
    """Returns (labels, quality_report). Requires actual explicit provider labels.

    Event start_frame is treated as nominal release; this provider-specific
    assumption MUST be visually audited. Reports coverage only of explicit rows.
    Real false outcomes never inferred from ball/player proximity.
    """
    meta = json.loads(Path(metadata_json).read_text(encoding='utf8'))
    roster = _build_roster(meta)
    match = str(meta['id'])
    report = Counter()
    labels, seen = [], set()
    with Path(events_csv).open(newline='', encoding='utf-8-sig') as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or 'event_type' not in reader.fieldnames:
            raise ValueError('Expected SkillCorner dynamic_events.csv with event_type header')
        for line, row in enumerate(reader, start=2):
            report['total_dynamic_events'] += 1
            if (row.get('event_type') or '').strip().lower() != 'line_breaking_pass':
                continue
            report['line_breaking_pass_events'] += 1
            eid = _pick(row, 'event_id') or f'line:{line}'
            if eid in seen:
                report['duplicate_event_id'] += 1
                continue
            seen.add(eid)
            raw_p = _pick(row, 'player_in_possession_id', 'passer_player_id', 'player_id')
            raw_r = _pick(row, 'receiver_player_id', 'receiver_id')
            outcome = (_pick(row, 'pass_outcome') or '').lower()
            frame_str = _pick(row, 'start_frame')
            period_str = _pick(row, 'period')
            if not all((raw_p, raw_r, frame_str, period_str)) or outcome not in VALID_SUCCESS:
                report['missing_explicit_pass_fields'] += 1
                continue
            try:
                period, frame_id = int(float(period_str)), int(float(frame_str))
            except ValueError:
                report['invalid_frame'] += 1
                continue
            if period not in (1, 2, 3, 4) or frame_id < 0:
                report['invalid_frame'] += 1
                continue
            # Exclude ambiguous IDs, do not pretend events imply IDs are tracked.
            passer = roster.get(_canonical_id(raw_p))
            receiver = roster.get(_canonical_id(raw_r))
            if passer is None or receiver is None:
                report['unmatched_roster_id'] += 1
                continue
            if passer[1] != receiver[1] or passer[1] == 'unknown' or passer[0] == receiver[0]:
                report['invalid_teams'] += 1
                continue
            labels.append({'match_id':match, 'period':period, 'frame':frame_id,
                           'passer_id':passer[0], 'receiver_id':receiver[0],
                           'success':VALID_SUCCESS[outcome],
                           'label_source':'skillcorner_line_breaking_pass_explicit',
                           'event_id':eid})
    report["raw_explicit_pass_labels"] = len(labels)
    if frames is not None:
        aligned, skipped = build_examples(frames, labels, guard_frames, max_lag_frames)
        report['decision_states_aligned'] = len(aligned)
        report.update({f'align_{k}':v for k,v in skipped.items()})
        quality = []
        for example in aligned:
            state = example['state']; passer = state.player(example['passer_id'])
            if state.ball is None or not state.ball_observed:
                report['ball_not_observed_at_decision'] += 1
                continue
            if passer.distance_to(*state.ball) > max_ball_gap_m:
                report['ball_far_from_passer_at_decision'] += 1
                continue
            quality.append(example)
        report['ball_proximity_passed'] = len(quality)
        # Only *conservatively aligned* labels enter the training-ready file.
        accepted={(e['match_id'],e['state'].period,e['release_frame'],
                   e['passer_id'],e['receiver_id']) for e in quality}
        labels=[r for r in labels if (r['match_id'],r['period'],r['frame'],
                r['passer_id'],r['receiver_id']) in accepted]
        report['manual_event_timing_audit_required'] = 1
    report['labels_extracted'] = len(labels)
    report['label_scope'] = 'explicit_line_breaking_passes_ONLY_not_all_attempts'
    report['passing_quality_gate'] = 'pre-release ball directly observed and <= max_ball_gap_m; not manually verified'
    report['release_timing_assumption'] = 'event start_frame; inspect against ball flight'
    return labels, dict(report)


def save_passes_csv(labels, output):
    path=Path(output); path.parent.mkdir(parents=True,exist_ok=True)
    columns=['match_id','period','frame','passer_id','receiver_id','success','label_source','event_id']
    with path.open('w', newline='', encoding='utf8') as fh:
        w=csv.DictWriter(fh,fieldnames=columns,extrasaction='ignore'); w.writeheader();w.writerows(labels)
    return path
