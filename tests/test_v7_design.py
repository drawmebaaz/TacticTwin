"""UI regression checks relying only on the Python standard library."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'webapp/static/index.html').read_text(encoding='utf8')
CSS=(ROOT/'webapp/static/styles.css').read_text(encoding='utf8')
JS=(ROOT/'webapp/static/app.js').read_text(encoding='utf8')


def test_unique_ids_and_four_working_sections():
    ids=re.findall(r'\bid="([^"]+)"',HTML)
    assert len(ids)==len(set(ids))
    for route in ('home','video','tactics','guide'):
        assert f'id="page-{route}"' in HTML
        assert f'data-route="{route}"' in HTML
    assert 'class="skip-link" href="#content"' in HTML
    assert 'id="content"' in HTML
    assert HTML.count('<h1')>=4


def test_core_workflow_controls_still_exist():
    required=['videoFile','analyzeBtn','profileSelect','framesSelect','modelSelect','deviceSelect',
        'calibrationToggle','calibrationFile','jobPanel','jobBar','resultsPanel','resultVideo',
        'datasetSelect','frameRange','carrierSelect','pitchContainer','optionsList',
        'simulateBtn','moveBtn','receiverSelect']
    for control in required:
        assert f'id="{control}"' in HTML,control
    assert 'class="advanced-settings"' in HTML
    assert 'id="jobPanel"' in HTML and 'aria-live="polite"' in HTML
    assert 'role="progressbar"' in HTML


def test_self_contained_nongeneric_visual_system():
    assert not re.search(r'<(?:link|script)[^>]+(?:href|src)="https?://',HTML)
    assert 'class="cinema-hero"' in HTML
    assert 'class="reel-layout"' in HTML
    assert 'class="site-nav"' in HTML
    assert 'feature-grid' not in HTML
    assert '@media (prefers-reduced-motion: reduce)' in CSS
    assert ':focus-visible' in CSS
    assert 'linear-gradient' not in CSS
    assert 'radial-gradient' not in CSS
    assert 'backdrop-filter' not in CSS


def test_status_accessibility_and_navigation():
    assert "setAttribute('aria-current','page')" in JS
    assert "setAttribute('aria-valuenow'" in JS
    assert "'alert':'status'" in JS
    for ident in re.findall(r'<select[^>]+\bid="([^"]+)"', HTML):
        assert f'for="{ident}"' in HTML,ident
