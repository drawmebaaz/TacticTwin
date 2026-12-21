"""Regression checks for responsive layout repair (does not require Chromium)."""
from pathlib import Path
from fastapi.testclient import TestClient
from webapp.server import app

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'webapp' / 'static'
HTML = (STATIC / 'index.html').read_text(encoding='utf-8')
CSS = (STATIC / 'layout-fixes.css').read_text(encoding='utf-8')


def test_new_responsive_layer_is_last_and_has_all_breakpoints():
    links = [line for line in HTML.splitlines() if 'rel="stylesheet"' in line]
    assert any('layout-fixes.css?v=15' in item for item in links)
    assert links.index(next(item for item in links if 'layout-fixes.css?v=15' in item)) < len(links) - 1
    assert 'header-hero-fixes.css?v=17' in ''.join(links)
    assert 'v18-full-bleed.css?v=18' in ''.join(links)
    assert 'v19-responsive.css?v=19' in links[-1]
    for breakpoint in ('1100px', '680px', '370px'):
        assert breakpoint in CSS
    assert 'aspect-ratio:1814/867' in CSS  # Original photograph stays complete.


def test_illustrations_and_video_are_never_cover_cropped():
    assert 'reel-art' in HTML
    assert HTML.count('class="reel-art"') == 3
    assert 'object-fit:contain' in CSS
    assert '#page-home .moment-visual img' in CSS
    assert '#page-video #resultVideo' in CSS
    assert '#page-tactics .pitch-container svg' in CSS


def test_core_interfaces_preserved():
    for name in ('videoFile','analyzeBtn','resultVideo','datasetSelect',
                 'pitchContainer','simResults','moveResults','simulateBtn','moveBtn'):
        assert f'id="{name}"' in HTML
    for route in ('home','video','tactics','guide'):
        assert f'id="page-{route}"' in HTML


def test_layout_asset_served_and_demo_analysis_unchanged():
    with TestClient(app) as client:
        r = client.get('/assets/layout-fixes.css?v=15')
        assert r.status_code == 200
        assert 'reel-art' in r.text
        sample = client.get('/api/datasets/demo/frame?index=20')
        assert sample.status_code == 200
        assert len(sample.json()['frame']['players']) == 22
