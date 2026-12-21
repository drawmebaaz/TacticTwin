from pathlib import Path
from fastapi.testclient import TestClient
from webapp.server import app

ROOT = Path(__file__).resolve().parents[1]

def test_feature_artwork_is_present_and_served():
    image = ROOT / 'webapp/static/visuals/filmroom_vertical.webp'
    assert image.is_file() and image.stat().st_size > 50_000
    html=(ROOT/'webapp/static/index.html').read_text(encoding='utf8')
    assert 'filmroom_vertical.webp?v=191' in html
    with TestClient(app) as c:
        r=c.get('/assets/visuals/filmroom_vertical.webp?v=191')
        assert r.status_code==200 and r.headers['content-type'].startswith('image/webp')
        assert len(r.content)>50_000

def test_footer_left_aligned_in_final_stylesheet():
    css=(ROOT/'webapp/static/v19-responsive.css').read_text(encoding='utf8')
    assert 'footer.footer.filmroom-signature{justify-content:flex-start!important;text-align:left!important' in css
    html=(ROOT/'webapp/static/index.html').read_text(encoding='utf8')
    assert 'Made with <span aria-label="heart" role="img">❤️</span> by <strong>Sourabh</strong>' in html
