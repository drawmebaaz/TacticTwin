from pathlib import Path
from fastapi.testclient import TestClient
from webapp.server import app

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT/'webapp/static/index.html').read_text(encoding='utf-8')
CSS = (ROOT/'webapp/static/v19-responsive.css').read_text(encoding='utf-8')

def test_footer_only_heart_emoji():
    assert 'Made with <span aria-label="heart" role="img">❤️</span> by <strong>Sourabh</strong>' in HTML
    assert 'Made with love' not in HTML

def test_responsive_styles_are_last_and_cover_main_workspaces():
    assert HTML.index('v18-full-bleed.css') < HTML.index('v19-responsive.css')
    for selector in ['.process-steps', '.reel-index', '.site-nav', '.pitch-view-switch',
                     '.simulation-result', '.download-row', '.guide-grid', '.scenario-playback']:
        assert selector in CSS, selector
    for w in ['1180px','1100px','820px','680px','380px']:
        assert w in CSS

def test_new_css_served_and_core_api_retained():
    with TestClient(app) as c:
        assert c.get('/assets/v19-responsive.css').status_code == 200
        data = c.get('/api/datasets/demo/frame?index=20').json()
        assert len(data['frame']['players']) == 22
        assert len(data['options']) > 0
