"""Targeted coverage of the v1.8 full-bleed visual redesign."""
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient
from webapp.server import app

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT/'webapp/static'
HTML = (STATIC/'index.html').read_text(encoding='utf-8')
CSS = (STATIC/'v18-full-bleed.css').read_text(encoding='utf-8')
JS = (STATIC/'app.js').read_text(encoding='utf-8')

def test_full_bleed_and_vertical_no_gaps():
    assert 'width:100vw' in CSS
    assert 'margin-left:calc(50% - 50vw)' in CSS
    assert '#page-home .reel-main .reel-art' in CSS
    assert 'min-height:100% !important' in CSS
    assert 'object-fit:cover !important' in CSS
    img=STATIC/'visuals/filmroom_vertical.webp'
    with Image.open(img) as im:
        assert im.height > im.width

def test_requested_navigation_footer_and_steps():
    assert 'PRIVATE BY DESIGN' not in HTML
    assert 'Made with <span aria-label="heart"' in HTML and 'Sourabh' in HTML and '❤️' in HTML
    assert 'Made with love' not in HTML
    assert 'FRAME BY FRAME / LOCAL WORKSPACE' not in HTML
    assert '#page-video .process-steps' in CSS
    assert 'margin-top:24px' in CSS

def test_simulation_uses_modelled_trajectories_not_artificial_frames():
    assert 'id="scenarioHud"' in HTML
    assert 'scenarioPointAt(' in JS
    assert 'fastSimPitch({...base,players' in JS
    assert 'requestAnimationFrame(animate)' in JS
    assert 'buildScenarioTrail(' in JS
    assert 'getTotalLength()' in JS
    assert 'simSpeed' in JS
    assert 'modelled movement' in JS
    assert 'not historical completion probabilities' in JS

def test_server_assets_and_original_game_state():
    with TestClient(app) as client:
        for path in ('/assets/v18-full-bleed.css','/assets/visuals/filmroom_vertical.webp'):
            assert client.get(path).status_code == 200
        r=client.get('/api/datasets/demo/frame?index=20')
        assert r.status_code == 200 and len(r.json()['frame']['players'])==22
