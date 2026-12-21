"""Provider-neutral coordinates: metres, origin at centre, x toward right goal."""
from __future__ import annotations
from dataclasses import dataclass, asdict, replace
from typing import Literal
import math

Provenance = Literal["observed", "estimated", "derived", "hypothetical", "simulated"]


@dataclass(frozen=True)
class Player:
    id: str
    team: str    # "home", "away", or "unknown"; unknown isn't scored
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    observed: bool = True
    role: str = "player"
    provenance: Provenance = "observed"

    def distance_to(self, x: float, y: float) -> float:
        return math.hypot(self.x - x, self.y - y)


@dataclass(frozen=True)
class Frame:
    match_id: str
    frame: int
    period: int
    fps: float
    players: tuple[Player, ...]
    ball: tuple[float, float] | None
    possession_id: str | None
    home_attacks: int = 1   # +1 positive x, -1 negative x
    pitch_length: float = 105.0
    pitch_width: float = 68.0
    ball_observed: bool = True
    source: str = "unknown"

    def player(self, id_: str | int | None) -> Player | None:
        return next((p for p in self.players if p.id == str(id_)), None) if id_ is not None else None

    def eligible_receivers(self, passer_id: str | None = None) -> list[Player]:
        p = self.player(passer_id if passer_id is not None else self.possession_id)
        if p is None or p.team == "unknown":
            return []
        return [q for q in self.players if q.team == p.team and q.id != p.id and q.role != "referee"]

    def validate(self) -> None:
        if self.home_attacks not in (-1, 1):
            raise ValueError("home_attacks must be -1 or +1")
        if not all(math.isfinite(v) and v > 0 for v in (self.fps,self.pitch_length,self.pitch_width)):
            raise ValueError("Invalid FPS or pitch dimensions")
        ids = [p.id for p in self.players]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate player IDs in a frame")
        for p in self.players:
            if not all(map(math.isfinite, (p.x, p.y, p.vx, p.vy))):
                raise ValueError("Nonfinite coordinates/velocity")
        if self.ball is not None and (len(self.ball) != 2 or not all(map(math.isfinite, self.ball))):
            raise ValueError("Nonfinite ball coordinate")


def frame_to_dict(f: Frame) -> dict:
    d = asdict(f)
    d["players"] = [asdict(p) for p in f.players]
    return d


def frame_from_dict(d: dict) -> Frame:
    kw = dict(d)
    kw["players"] = tuple(Player(**p) for p in kw["players"])
    if kw.get("ball") is not None:
        kw["ball"] = tuple(kw["ball"])
    frame = Frame(**kw)
    frame.validate()
    return frame


def save_jsonl(frames, path) -> int:
    import json
    from pathlib import Path
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf8") as out:
        for frame in frames:
            out.write(json.dumps(frame_to_dict(frame), allow_nan=False) + "\n")
            n += 1
    return n


def load_jsonl(path, max_frames=None):
    import json
    with open(path, encoding="utf8") as f:
        for i, line in enumerate(f):
            if max_frames is not None and i >= max_frames:
                return
            if line.strip():
                yield frame_from_dict(json.loads(line))
