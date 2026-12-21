from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient
from webapp.server import app
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'webapp/static/index.html').read_text(encoding='utf8')
CSS=(ROOT/'webapp/static/filmroom.css').read_text(encoding='utf8')

def test_mobile_hero_is_full_image_not_cropped_background():
    assert 'mobile-hero-still' in HTML
    assert '<img src="/assets/visuals/hero_night.webp" width="1814" height="867"' in HTML
    assert 'object-fit:contain' in CSS
    assert 'aspect-ratio:1814/867' in CSS

def test_original_research_image_and_functional_paths():
    sample=ROOT/'webapp/static/visuals/sample_pitch.webp'
    with Image.open(sample) as image: assert image.size[0]>1000
    for route in ('video','tactics','guide'):
        assert f'data-route="{route}"' in HTML
    for hook in ('videoFile','analyzeBtn','jobBar','resultVideo','datasetSelect','pitchContainer','optionsList','simulateBtn','moveBtn'):
        assert f'id="{hook}"' in HTML
    assert 'Synthetic' in HTML or 'synthetic' in HTML

def test_live_routes_and_assets():
    with TestClient(app) as c:
        for url in ('/','/assets/filmroom.css','/assets/visuals/sample_pitch.webp','/assets/visuals/hero_night.webp'):
            assert c.get(url).status_code==200
        assert c.get('/api/health').json()['version'] == '2.0.0'
        data=c.get('/api/datasets/demo/frame?index=20').json()
        assert len(data['frame']['players'])==22 and len(data['options'])>0
