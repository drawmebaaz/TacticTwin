"""Website/API regression tests. Actual CUDA/Ultralytics inference requires user's hardware."""
from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from webapp import server
from webapp.launcher import choose_port


@pytest.fixture
def client():
    return TestClient(server.app)


def test_frontend_is_self_contained(client):
    html = client.get('/classic')
    assert html.status_code == 200
    assert 'TacticTwin' in html.text
    assert 'Drop a match clip here' in html.text
    assert 'Tactical board' in html.text
    assert 'streamlit' not in html.text.lower()
    js = client.get('/assets/app.js')
    css = client.get('/assets/styles.css')
    assert js.status_code == css.status_code == 200
    assert 'startVideo' in js.text and 'renderPitch' in js.text
    assert 'workflow-list' in css.text and 'home-masthead' in css.text
    assert 'https://' not in html.text


def test_demo_dataset_api(client):
    assert client.get('/api/health').json()['status'] == 'ok'
    assert any(d['id'] == 'demo' for d in client.get('/api/datasets').json()['datasets'])
    meta = client.get('/api/datasets/demo/meta').json()
    assert meta['frames'] > 10
    result = client.get('/api/datasets/demo/frame?index=20').json()
    assert len(result['frame']['players']) == 22
    assert result['options'] and result['recommendations']
    assert result['evidence']['validated'] is False
    assert result['frame']['source'] == 'synthetic'


def test_manual_ball_carrier(client):
    actual = client.get('/api/datasets/demo/frame?index=20&carrier_id=h2')
    assert actual.status_code == 200
    assert actual.json()['frame']['possession_id'] == 'h2'
    bad = client.get('/api/datasets/demo/frame?index=20&carrier_id=missing')
    assert bad.status_code == 422


def test_frame_index_bounds(client):
    assert client.get('/api/datasets/demo/frame?index=-1').status_code == 422
    assert client.get('/api/datasets/demo/frame?index=999999').status_code == 422
    assert client.get('/api/datasets/nonexistent/meta').status_code == 404


def test_scenario_and_movement(client):
    snap = client.get('/api/datasets/demo/frame?index=20').json()
    receiver = snap['options'][0]['receiver_id']
    result = client.post('/api/what-if/pass', json={'receiver_id': receiver, 'draws': 12})
    assert result.status_code == 200, result.text
    assert result.json()['sample_count'] == 12
    assert 'NOT' in result.json()['validation']
    source = next(p for p in snap['frame']['players'] if p['id'] == receiver)
    result = client.post('/api/what-if/move', json={'player_id': receiver,
        'x': source['x'] + 1.0, 'y': source['y'], 'policy': 'static'})
    assert result.status_code == 200, result.text
    assert result.json()['changes']
    assert result.json()['edited_frame']['players']


def test_scenario_rejects_invalid_policy(client):
    snap = client.get('/api/datasets/demo/frame?index=20').json()
    receiver = snap['options'][0]['receiver_id']
    r = client.post('/api/what-if/pass', json={'receiver_id': receiver, 'policy': 'invented'})
    assert r.status_code == 422
    assert client.post('/api/what-if/pass', json={'receiver_id': receiver, 'draws': 400}).status_code == 422


def test_import_tracking_data(client):
    lines = Path(server.DEMO).read_text().splitlines()[:2]
    result = client.post('/api/datasets/import', files={'file': ('example.jsonl', '\n'.join(lines).encode(), 'application/x-ndjson')})
    assert result.status_code == 200, result.text
    ds = result.json()['dataset_id']
    assert client.get(f'/api/datasets/{ds}/meta').json()['frames'] == 2
    reject = client.post('/api/datasets/import', files={'file': ('notvalid.jsonl', b'{"bad": 1}\n', 'text/plain')})
    assert reject.status_code == 422
    wrong_suffix = client.post('/api/datasets/import', files={'file': ('test.csv', b'a,b\n1,2', 'text/csv')})
    assert wrong_suffix.status_code == 422


def test_video_invalid_extension(client):
    result = client.post('/api/videos/analyze', files={'file': ('virus.exe', b'not an actual video', 'application/octet-stream')})
    assert result.status_code == 422


def test_video_upload_background_and_cache(client, tmp_path, monkeypatch):
    path = tmp_path / 'tiny.mp4'
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), 10., (96, 64))
    assert writer.isOpened()
    for i in range(7):
        writer.write(np.full((64,96,3), (20+i*10,70,90), dtype=np.uint8))
    writer.release()
    calls = []
    def fake_pipeline(input_path, output_dir, **kwargs):
        calls.append((input_path, output_dir))
        out = Path(output_dir)
        (out/'annotated.mp4').write_bytes(b'mock playable video bytes')
        (out/'tracks.csv').write_text('frame,track_id\n0,1\n', encoding='utf-8')
        kwargs['progress'](7, 7)
        return {'summary': {'frames': 7, 'effective_fps': 200, 'processing_wall_s': .01},
                'warnings': ['Uncalibrated video only'], 'states_path': None}
    import tactictwin.video_ui as video_ui
    monkeypatch.setattr(video_ui, 'run_video_pipeline', fake_pipeline)
    monkeypatch.setattr(server, '_cached_yolo', lambda weights: object())
    payload = path.read_bytes()
    first = client.post('/api/videos/analyze', files={'file': ('tiny.mp4', payload, 'video/mp4')},
                        data={'max_frames': 7, 'device': 'cpu', 'profile': 'quality'})
    assert first.status_code == 202, first.text
    job_id = first.json()['id']
    for _ in range(100):
        job = client.get('/api/jobs/'+job_id).json()
        if job['status'] in ('complete','error'): break
        time.sleep(.03)
    assert job['status'] == 'complete', job
    assert job['progress'] == 1.
    assert client.get(f'/api/jobs/{job_id}/artifacts/tracks').status_code == 200
    assert client.get(f'/api/jobs/{job_id}/artifacts/video').status_code == 200
    assert client.get(f'/api/jobs/{job_id}/artifacts/states').status_code == 404
    assert 'input_path' not in job and 'output_dir' not in job
    second = client.post('/api/videos/analyze', files={'file': ('tiny.mp4', payload, 'video/mp4')},
                         data={'max_frames': 7, 'device': 'cpu', 'profile': 'quality'})
    assert second.status_code == 200 and second.json()['id'] == job_id
    assert len(calls) == 1
    # Remove fake artifacts so the next run doesn't treat test bytes as an actual MP4.
    import shutil
    shutil.rmtree(server.RUNS / job_id, ignore_errors=True)
    with server._locks:
        server._jobs.pop(job_id, None)


def test_local_port_selection():
    selected = choose_port()
    assert 8501 <= selected <= 8510
