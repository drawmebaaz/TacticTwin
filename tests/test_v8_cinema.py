"""Cinematic redesign regression tests, keeping the existing football API untouched."""
from pathlib import Path
from xml.etree import ElementTree as ET
import re
from fastapi.testclient import TestClient
from webapp.server import app

ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'webapp/static/index.html').read_text()
CSS=(ROOT/'webapp/static/cinema.css').read_text()
JS=(ROOT/'webapp/static/app.js').read_text()


def test_media_navigation_and_original_core_routes():
    assert 'class="site-header sidebar"' in HTML
    assert 'class="cinema-hero"' in HTML
    assert 'class="reel-layout"' in HTML
    for name in ['home','video','tactics','guide']:
        assert f'id="page-{name}"' in HTML
        assert f'data-route="{name}"' in HTML
    for name in ['analyzeBtn','videoFile','jobBar','resultVideo','datasetSelect',
                 'frameRange','pitchContainer','optionsList','simulateBtn','moveBtn']:
        assert f'id="{name}"' in HTML


def test_original_cover_art_is_bundled_and_xml_valid():
    for name in ['hero_match','cover_tracking','cover_tactics','cover_futures']:
        svg=ROOT/'webapp/static/visuals'/f'{name}.svg'
        assert svg.exists()
        root=ET.parse(svg).getroot()
        assert root.tag.endswith('svg')
        assert len(svg.read_bytes())<100_000
    assert 'hero_match.svg' in CSS
    for name in ['cover_tactics','cover_futures']:
        assert f'/assets/visuals/{name}.webp' in HTML
    assert '/assets/visuals/filmroom_vertical.webp' in HTML


def test_accessibility_and_offline_assets():
    assert 'aria-label="Main navigation"' in HTML
    assert 'aria-expanded="false"' in HTML
    assert 'prefers-reduced-motion' in CSS
    assert '.site-header.open .site-nav' in CSS
    assert '<img ' in HTML and ' alt=' in HTML
    assert '@import' not in CSS
    assert not re.search(r'<(?:link|script)[^>]+(?:href|src)="https?://',HTML)
    assert "'aria-expanded','false'" in JS


def test_backend_serves_new_website_and_assets():
    with TestClient(app) as c:
        for uri in ['/','/assets/cinema.css','/assets/visuals/hero_match.svg',
                    '/assets/visuals/cover_tracking.svg','/assets/visuals/cover_tactics.svg',
                    '/assets/visuals/cover_futures.svg']:
            resp=c.get(uri)
            assert resp.status_code==200,uri
        assert c.get('/api/health').json()['version'] == '2.0.0'
        snap=c.get('/api/datasets/demo/frame?index=20').json()
        assert len(snap['frame']['players'])==22
        assert len(snap['options'])>1
