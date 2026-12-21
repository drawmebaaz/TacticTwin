"""v0.6 quality-preserving optimizations; no wall-clock assertions (CI variance)."""
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from football_vision.reader import VideoFrameReader
from football_vision.core import CameraMotion, PitchMapper, MovementStats, Possession, draw
from tactictwin.spatial import pass_options
from tactictwin.advisor import recommendations
from tactictwin.schema import load_jsonl
from tactictwin.simulate import simulate_pass
from tactictwin.world import ensemble_rollout
from webapp.indexed_frames import IndexedFrames
from webapp import server


class FakeCapture:
    def __init__(self, n):
        self.frames = n
        self.reads = 0

    def read(self):
        self.reads += 1
        i = self.reads - 1
        return (i < self.frames, np.full((12, 16, 3), i, np.uint8) if i < self.frames else None)


@pytest.mark.parametrize('ahead', [0, 2, 4])
def test_prefetch_uses_same_video_order_and_exact_limit(ahead):
    cap = FakeCapture(15)
    reader = VideoFrameReader(cap, max_frames=7, prefetch=ahead)
    try:
        values = [int(frame[0, 0, 0]) for frame in reader]
    finally:
        reader.close()
    assert values == list(range(7))
    assert cap.reads == 7  # don't read an extra frame after max_frames


def test_batch_pitch_projection_same_as_individual(tmp_path):
    path = tmp_path / 'calibration.json'
    path.write_text(json.dumps({
        'image_points': [[0, 0], [400, 0], [400, 200], [0, 200]],
        'pitch_points_m': [[-52.5, -34], [52.5, -34], [52.5, 34], [-52.5, 34]],
    }))
    mapper = PitchMapper(path)
    points = [(10.2, 45.5), (115.9, 93.7), (350.3, 190.6)]
    assert mapper.project_many([]) == []
    assert np.allclose(mapper.project_many(points), [mapper.project(p) for p in points], atol=1e-5)
    assert PitchMapper().project_many(points) == [None] * len(points)


def test_tactical_matches_v05_golden_data():
    f = list(load_jsonl('data/demo/states.jsonl', max_frames=21))[-1]
    options = pass_options(f)
    assert options[0]['receiver_id'] == 'h3'
    assert options[0]['estimated_xt_gain'] == .08915
    assert options[0]['heuristic_value'] == .07071
    assert options[0]['score'] == pytest.approx(.793146962821323, abs=1e-12)
    advice = recommendations(f, limit=10)
    options_cached, features = pass_options(f, with_features=True)
    assert recommendations(f, limit=10, options=options_cached, cached_features=features) == advice
    assert advice[0]['decision_utility_proxy'] == .04216


def test_unrecorded_rollout_preserves_outcome_and_reduces_allocation():
    frame = list(load_jsonl('data/demo/states.jsonl', max_frames=21))[-1]
    target = frame.eligible_receivers()[0].id
    for policy in ('static', 'mark_lane', 'press_carrier'):
        verbose = simulate_pass(frame, target, policy=policy)
        fast = simulate_pass(frame, target, policy=policy, record_steps=False)
        assert fast['steps'] == []
        assert verbose['steps']
        assert all(fast[k] == verbose[k] for k in
                   ('reached_receiver', 'intercepted_by', 'duration_s', 'heuristic_xt_delta'))
    a = ensemble_rollout(frame, target, draws=40, seed=21, keep_samples=3)
    b = ensemble_rollout(frame, target, draws=40, seed=21, keep_samples=3)
    assert a == b


def test_indexed_frames_lazily_loads_and_caches(tmp_path, monkeypatch):
    sample = Path('data/demo/states.jsonl').read_text().splitlines()[:6]
    dest = tmp_path / 'tracking.jsonl'
    dest.write_text('\n'.join(sample) + '\n')
    import webapp.indexed_frames as mod
    real = mod.frame_from_dict
    calls = []
    def counted(x):
        calls.append(True)
        return real(x)
    monkeypatch.setattr(mod, 'frame_from_dict', counted)
    fs = IndexedFrames(dest)
    assert len(fs) == 6 and sum(fs.matches.values()) == 6
    assert not calls
    assert fs[1].frame == 1
    assert fs[1].frame == 1 and len(calls) == 1
    assert fs[-1].frame == 5 and len(calls) == 2


def test_server_snapshot_cache_avoids_duplicate_geometry(monkeypatch):
    from fastapi.testclient import TestClient
    client = TestClient(server.app)
    calls = []
    original = server._snapshot
    def instrument(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)
    monkeypatch.setattr(server, '_snapshot', instrument)
    server._snapshot_cached.cache_clear()
    a = client.get('/api/datasets/demo/frame?index=12')
    b = client.get('/api/datasets/demo/frame?index=12')
    assert a.status_code == b.status_code == 200
    assert a.json() == b.json()
    assert len(calls) == 1
    client.get('/api/datasets/demo/frame?index=13')
    assert len(calls) == 2
    server._snapshot_cached.cache_clear()


def test_video_hud_matches_old_full_image_blending_exactly():
    from football_vision.core import Detection
    rng = np.random.default_rng(17)
    frame = rng.integers(0, 256, (220, 640, 3), np.uint8)
    stats = MovementStats(25)
    possession = Possession()
    mapper = PitchMapper()
    got = draw(frame, [], [], [], stats, possession, np.zeros(2), 5, 25, mapper)
    expected = frame.copy()
    overlay = expected.copy()
    cv2.rectangle(overlay, (0, 0), (min(640, 470), min(220, 100)), (15, 20, 23), -1)
    cv2.addWeighted(overlay, .72, expected, .28, 0, expected)
    for i, line in enumerate(['Frame 5  0.2s',
                               'Possession (detected frames): T1 0.0% / T2 0.0%',
                               'Camera flow: dx=0.0px dy=0.0px']):
        cv2.putText(expected, line, (10, 25 + i*25), cv2.FONT_HERSHEY_SIMPLEX,
                    .54, (250, 250, 250), 1, cv2.LINE_AA)
    assert np.array_equal(got, expected)


def test_frontend_does_not_force_snapshot_fetch_on_home():
    js = Path('webapp/static/app.js').read_text(encoding='utf-8')
    assert "if(state.route==='tactics')await loadSnapshot()" in js
    assert 'AbortController()' in js

class _BoxTensor:
    def __init__(self, values):
        self.values = np.asarray(values, dtype=np.float32)
    def cpu(self):
        return self
    def numpy(self):
        return self.values
    def __len__(self):
        return len(self.values)


class _QualityDetector:
    names = {0: 'person', 32: 'sports ball'}
    def track(self, frame, **kwargs):
        rows = [[18, 12, 37, 83, 1, .9, 0],
                [105, 15, 127, 89, 2, .8, 0],
                [25, 72, 34, 81, 3, .75, 32]]
        boxes = _BoxTensor(rows)
        return [SimpleNamespace(boxes=SimpleNamespace(data=boxes, xyxy=boxes))]


def test_calibrated_video_exact_tracking_with_and_without_prefetch(tmp_path):
    from football_vision.pipeline import analyze
    source = tmp_path / 'source.mp4'
    writer = cv2.VideoWriter(str(source), cv2.VideoWriter_fourcc(*'mp4v'), 10, (160, 120))
    assert writer.isOpened()
    for _ in range(9):
        frame = np.full((120, 160, 3), (25, 90, 25), np.uint8)
        writer.write(frame)
    writer.release()
    cal = tmp_path / 'calibration.json'
    cal.write_text(json.dumps({'image_points': [[0,0],[159,0],[159,119],[0,119]],
                              'pitch_points_m': [[-52.5,-34],[52.5,-34],[52.5,34],[-52.5,34]]}))
    result_rows = []
    for prefetch in (0, 2):
        out = tmp_path / f'out_{prefetch}.mp4'
        args = SimpleNamespace(source=str(source), output=str(out), csv=str(out.with_suffix('.csv')),
             model='unused', class_map=None, calibration=str(cal), device='cpu', tracker='bytetrack.yaml',
             imgsz=640, conf=.2, iou=.5, team_samples=4, possession_px=60, max_frames=7,
             preview=False, browser_ready=False, filter_classes=True, fp16=False,
             camera_scale=1., camera_interval=1, prefetch_frames=prefetch)
        cv2.setRNGSeed(9)
        summary = analyze(args, model=_QualityDetector())
        assert summary['frames'] == 7 and summary['decoder_prefetch_frames'] == prefetch
        assert 'finalize_s' in summary['stages_s']
        with out.with_suffix('.csv').open(newline='') as file:
            result_rows.append(list(csv.DictReader(file)))
    assert len(result_rows[0]) == 21
    assert result_rows[0] == result_rows[1]
