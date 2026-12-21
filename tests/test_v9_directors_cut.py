"""Director's Cut: visual layer, assets and API compatibility checks."""
from pathlib import Path
from fastapi.testclient import TestClient
from webapp.server import app
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp/static/index.html').read_text(encoding='utf-8')
CSS = (ROOT / 'webapp/static/directors-cut.css').read_text(encoding='utf-8')
JS = (ROOT / 'webapp/static/app.js').read_text(encoding='utf-8')


def test_cinematic_assets_are_real_local_files():
    for item in ('hero_night.webp', 'scene_match.webp', 'scene_stadium.webp'):
        file = ROOT / 'webapp/static/visuals' / item
        assert file.is_file() and 10_000 < file.stat().st_size < 500_000
        with Image.open(file) as im:
            assert im.format == 'WEBP' and im.width >= 1000 and im.height >= 600
    assert '/assets/visuals/hero_night.webp' in CSS


def test_new_interface_preserves_backend_hooks():
    assert 'READ THE' in HTML and 'UNSEEN.' in HTML
    assert 'id="commandDialog"' in HTML
    assert 'id="commandButton"' in HTML
    for hook in ('videoFile','analyzeBtn','jobBar','resultVideo','datasetSelect',
                 'pitchContainer','optionsList','simulateBtn','moveBtn'):
        assert f'id="{hook}"' in HTML
    for route in ('home','video','tactics','guide'):
        assert f'id="page-{route}"' in HTML
    assert 'function initCommand()' in JS
    assert "e.ctrlKey||e.metaKey" in JS


def test_accessibility_and_small_screen_rules():
    assert 'aria-label="Choose a workflow"' in HTML
    assert 'aria-labelledby="commandTitle"' in HTML
    assert 'prefers-reduced-motion' in CSS
    assert '#page-home .poster-rail {margin-right:-15px' in CSS
    assert 'outline-color:#daf67c' in CSS


def test_new_assets_are_served_without_remote_dependency():
    with TestClient(app) as c:
        for path in ('/assets/directors-cut.css','/assets/visuals/hero_night.webp',
                     '/assets/visuals/scene_match.webp','/assets/visuals/scene_stadium.webp'):
            assert c.get(path).status_code == 200, path
        assert c.get('/api/health').json()['version']  == '2.0.0'
        snap = c.get('/api/datasets/demo/frame?index=20').json()
        assert len(snap['options']) > 0
        assert len(snap['frame']['players']) == 22
