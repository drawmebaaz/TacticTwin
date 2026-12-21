"""Cinematic artwork and data-driven tactical interaction smoke tests."""
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient
from webapp.server import app

ROOT = Path(__file__).resolve().parents[1]
STAT = ROOT / 'webapp' / 'static'
HTML = (STAT / 'index.html').read_text(encoding='utf-8')
CSS = (STAT / 'editorial.css').read_text(encoding='utf-8')
JS = (STAT / 'app.js').read_text(encoding='utf-8')
FX = (STAT / 'filmroom_fx.js').read_text(encoding='utf-8')


def test_all_cinematic_artworks_locally_bundled():
    for item in ('hero_night.webp','cover_tracking.webp','cover_tactics.webp',
                 'cover_futures.webp','scene_stadium.webp','scene_match.webp',
                 'sample_pitch.webp','pitch_grass.webp'):
        file = STAT / 'visuals' / item
        assert file.is_file() and file.stat().st_size > 10_000, item
        with Image.open(file) as im:
            assert im.format == 'WEBP'
            assert im.width >= 900, item


def test_editorial_copy_and_controls_present():
    assert 'READ THE' in HTML and 'UNSEEN.' in HTML
    assert 'The footage tells a story' in HTML
    assert 'id="perspectiveToggle"' in HTML
    assert 'id="pitchContainer"' in HTML
    assert 'id="simResults"' in HTML
    assert 'id="uploadPreview"' in HTML
    assert 'editorial.css?v=13' in HTML
    assert 'font-family:var(--editorial-text)' in CSS


def test_motion_and_scenario_playback_provide_respectful_fallbacks():
    assert 'prefers-reduced-motion' in CSS and 'prefers-reduced-motion' in FX
    assert 'pointer: coarse' in FX
    assert 'requestAnimationFrame' in FX
    assert 'simPlay' in JS and 'simRewind' in JS
    assert 'broadcast-view' in CSS and 'pitch_grass.webp' in JS
    assert 'requestAnimationFrame(animate)' in JS and 'cancelAnimationFrame(state.simTimer)' in JS


def test_backend_static_and_real_simulation_unchanged():
    with TestClient(app) as client:
        assert client.get('/api/health').json()['version']  == '2.0.0'
        for path in ('/assets/editorial.css','/assets/filmroom_fx.js',
                     '/assets/visuals/pitch_grass.webp','/assets/visuals/cover_tactics.webp'):
            assert client.get(path).status_code == 200, path
        snap = client.get('/api/datasets/demo/frame?index=20').json()
        assert len(snap['frame']['players']) == 22
        candidate = snap['options'][0]['receiver_id']
        scenario = client.post('/api/what-if/pass', json={
            'dataset_id': 'demo', 'index': 20, 'receiver_id': candidate,
            'policy': 'mixed', 'draws': 12
        })
        assert scenario.status_code == 200
        result = scenario.json()
        assert result['sample_count'] == 12
        assert result['examples'] and result['examples'][0]['trajectory']
