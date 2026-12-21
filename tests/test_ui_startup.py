"""Smoke test that the upload landing page no longer builds the tactical tab."""
from __future__ import annotations
import runpy
import sys
from pathlib import Path
from contextlib import nullcontext
from types import ModuleType


def test_ui_upload_landing_is_lazy(monkeypatch):
    stub=ModuleType('streamlit')
    stub.session_state={}
    stub.sidebar=nullcontext()
    stub.set_page_config=lambda **kw:None
    stub.markdown=lambda *a,**kw:None
    stub.title=lambda *a,**kw:None
    stub.caption=lambda *a,**kw:None
    stub.header=lambda *a,**kw:None
    stub.info=lambda *a,**kw:None
    stub.subheader=lambda *a,**kw:None
    stub.write=lambda *a,**kw:None
    stub.file_uploader=lambda *a,**kw:None
    stub.tabs=lambda *a,**kw:(_ for _ in ()).throw(AssertionError('Eager tabs are prohibited'))
    stub.radio=lambda label,options,**kw:options[0]
    stub.text_input=lambda label,value='',**kw:value
    stub.cache_data=lambda **kw:(lambda fn:fn)
    monkeypatch.setitem(sys.modules,'streamlit',stub)
    runpy.run_path(str(Path(__file__).resolve().parents[1]/'app.py'),run_name='__tactictwin_ui_smoke__')
