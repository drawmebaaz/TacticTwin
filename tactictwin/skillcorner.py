"""SkillCorner open-data adapter. No player/ball observations are invented."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import json
import math
from .schema import Frame, Player


def find_match_files(root: str | Path, match_id: str):
    root = Path(root)
    # Accept repo root, data directory, or a single match folder.
    possibilities = [root / "data" / "matches" / str(match_id), root / "matches" / str(match_id), root / str(match_id), root]
    for d in possibilities:
        meta = d / f"{match_id}_match.json"
        tracking = d / f"{match_id}_tracking_extrapolated.jsonl"
        if meta.is_file() and tracking.is_file():
            return meta, tracking
    raise FileNotFoundError(f"Cannot find {match_id}_match.json and tracking_extrapolated.jsonl below {root}. Git LFS files must be downloaded, not just pointers.")


def _finite_num(value):
    try:
        v = float(value)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _pitch_dimensions(meta):
    length = _finite_num(meta.get("pitch_length")) or _finite_num((meta.get("pitch") or {}).get("length")) or 105.
    width = _finite_num(meta.get("pitch_width")) or _finite_num((meta.get("pitch") or {}).get("width")) or 68.
    return length, width


def _orientation(meta, period: int):
    """Return home attacking side, if explicitly supplied. Unknown: +1 is a visualization convention, not ground truth."""
    side = meta.get("home_team_side")
    if isinstance(side, (list, tuple)) and side:
        idx = min(max(period - 1, 0), len(side) - 1)
        label = str(side[idx]).lower().strip()
        if label in {"right_to_left", "right-to-left", "rtl", "right"}:
            return -1
        if label in {"left_to_right", "left-to-right", "ltr", "left"}:
            return 1
        raise ValueError(f"Unsupported home_team_side convention: {side[idx]!r}")
    # Unknown orientation, visual convention only; explicitly report in documentation.
    return 1 if period == 1 else -1


def _build_roster(meta):
    home_id = str((meta.get("home_team") or {}).get("id"))
    away_id = str((meta.get("away_team") or {}).get("id"))
    known = {}
    for person in meta.get("players", []):
        team_id = str(person.get("team_id"))
        team = "home" if team_id == home_id else "away" if team_id == away_id else "unknown"
        role = "goalkeeper" if (person.get("player_role") or {}).get("acronym") == "GK" else "player"
        for key in (person.get("id"), person.get("trackable_object"), person.get("team_player_id")):
            if key is not None:
                known[str(key)] = (str(person.get("id", key)), team, role)
    return known


def load_skillcorner(meta_path, tracking_path, stride: int = 10, max_frames: int | None = 300):
    """Load sampled frames, augment causal velocity from prior sampled observation only.

    Stride 10 at native 10 Hz = one state per second. Set stride=1 for model training.
    Frames may have extrapolated off-camera players: marked estimated, never measured.
    """
    if stride < 1:
        raise ValueError("stride must be >=1")
    meta = json.loads(Path(meta_path).read_text(encoding="utf8"))
    roster = _build_roster(meta)
    length, width = _pitch_dimensions(meta)
    previous = {}  # (period,id) -> (frame,x,y)
    results = []
    with open(tracking_path, encoding="utf8") as source:
        first_line=source.readline()
        if first_line.startswith("version https://git-lfs.github.com/spec/v1"):
            raise ValueError("Git LFS pointer, not tracking data. Run git lfs pull in SkillCorner repository.")
        source.seek(0)
        for i, line in enumerate(source):
            if not line.strip() or i % stride:
                continue
            raw = json.loads(line)
            if isinstance(raw, str):
                raise ValueError("Tracking file is a Git LFS pointer; run git lfs pull in upstream repository")
            frame_id = int(raw.get("frame", i))
            period = int(raw.get("period") or 1)
            persons = []
            for record in raw.get("player_data") or []:
                x, y = _finite_num(record.get("x")), _finite_num(record.get("y"))
                if x is None or y is None:
                    continue
                source_id = record.get("player_id", record.get("trackable_object"))
                if source_id is None:
                    continue
                player_id, team, role = roster.get(str(source_id), (str(source_id), "unknown", "player"))
                observed = bool(record.get("is_detected", False))
                vx = vy = 0.
                last = previous.get((period, player_id))
                if last is not None:
                    old_frame, ox, oy = last
                    dt = (frame_id - old_frame) / 10.
                    if 0 < dt <= 2:
                        vx = max(-10., min(10., (x - ox) / dt))
                        vy = max(-10., min(10., (y - oy) / dt))
                previous[(period, player_id)] = (frame_id, x, y)
                persons.append(Player(player_id, team, x, y, vx, vy, observed, role, "observed" if observed else "estimated"))
            ball_data = raw.get("ball_data") or {}
            bx, by = _finite_num(ball_data.get("x")), _finite_num(ball_data.get("y"))
            possession = raw.get("possession") or {}
            holder = possession.get("player_id")
            poss_id = None if holder is None else roster.get(str(holder), (str(holder), None, None))[0]
            fr = Frame(str(meta.get("id", "unknown")), frame_id, period, 10., tuple(persons),
                       (bx, by) if bx is not None and by is not None else None,
                       poss_id, _orientation(meta, period), length, width,
                       bool(ball_data.get("is_detected", False)), "skillcorner")
            fr.validate()
            results.append(fr)
            if max_frames is not None and len(results) >= max_frames:
                break
    if not results:
        raise ValueError("No frames parsed. Check file is real tracking data, not an LFS pointer.")
    return results
