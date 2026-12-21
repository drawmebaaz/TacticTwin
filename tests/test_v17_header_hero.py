"""Targeted regression checks: header alignment and non-overlapping hero CTAs."""
from pathlib import Path
from fastapi.testclient import TestClient
from webapp.server import app
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'webapp/static/index.html').read_text(encoding='utf-8')
CSS=(ROOT/'webapp/static/header-hero-fixes.css').read_text(encoding='utf-8')


def test_brand_is_centered_and_dataset_removed_from_visible_nav():
    assert '.site-header.sidebar .brand' in CSS
    assert 'margin:0 !important' in CSS
    assert 'align-self:center' in CSS
    assert 'class="dataset-tile" hidden aria-hidden="true"' in HTML
    # Retain the hidden elements used by existing dataset update code.
    assert 'id="sideDataset"' in HTML
    assert 'id="sideDatasetSub"' in HTML
    assert '.dataset-tile[hidden]' in CSS


def test_hero_controls_have_contrast_and_safe_flow():
    assert 'hero-cta' in HTML and 'hero-secondary' in HTML
    assert '#10190b' in CSS  # Dark text on bright lime
    assert '#f3f8ed' in CSS  # Near-white on dark secondary action
    assert 'height:auto' in CSS
    assert 'padding-bottom:140px' in CSS
    assert '@media (max-width:1100px)' in CSS
    assert '@media (max-width:680px)' in CSS
    assert 'position:static !important' in CSS


def test_override_served_and_existing_functionality_preserved():
    with TestClient(app) as c:
        assert c.get('/assets/header-hero-fixes.css?v=17').status_code==200
        frame=c.get('/api/datasets/demo/frame?index=20').json()
        assert len(frame['frame']['players'])==22
        assert len(frame['options'])>0
