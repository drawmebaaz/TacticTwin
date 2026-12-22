"""FastAPI facade over unchanged TacticTwin video and tactical engines.

Local-only web server; background video jobs never execute on a request thread.
The web UI is static HTML/CSS/JS, so there is no npm, CDN or JS build step.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import shutil
import threading
import time
import uuid
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from dataclasses import replace
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from tactictwin.schema import frame_to_dict, load_jsonl
from webapp.indexed_frames import IndexedFrames

ROOT = Path(__file__).resolve().parents[1]
STATIC = Path(__file__).resolve().parent / 'static'
RUNS = ROOT / 'outputs' / 'web_runs'
DEMO = ROOT / 'data' / 'demo' / 'states.jsonl'
MAX_UPLOAD = 600 * 1024 * 1024
MAX_DATASET = 40 * 1024 * 1024
RUNS.mkdir(parents=True, exist_ok=True)

app = FastAPI(title='TacticTwin Local API', version='2.0.0', docs_url='/api/docs', redoc_url=None)
mimetypes.add_type('text/javascript', '.mjs')
STUDIO = Path(__file__).parent / 'studio'
app.mount('/studio', StaticFiles(directory=STUDIO), name='studio')
app.mount('/assets', StaticFiles(directory=STATIC), name='assets')
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='tactictwin-video')
_jobs: dict[str, dict] = {}
_datasets: dict[str, Path] = {'demo': DEMO}
_locks = threading.RLock()
_frame_cache: dict[str, tuple[tuple[int, int], IndexedFrames]] = {}


def _safe_job(job: dict) -> dict:
    public = {k: v for k, v in job.items() if k not in ('input_path', 'calibration_path', 'output_dir', 'hash')}
    if job.get('result'):
        summary = {k:v for k,v in job['result']['summary'].items() if k not in ('input','output','csv')}
        public['result'] = dict(job['result'], summary=summary)
    return public


def _job(job_id: str) -> dict:
    with _locks:
        found = _jobs.get(job_id)
        if not found:
            raise HTTPException(404, 'Job not found in this app session')
        return found


def _change_job(job_id: str, **updates):
    with _locks:
        _jobs[job_id].update(updates)


def _frames(dataset_id: str):
    with _locks:
        path = _datasets.get(dataset_id)
        if path is None:
            raise HTTPException(404, 'Dataset not found')
    if not path.is_file():
        raise HTTPException(404, 'Dataset file is missing')
    signature = (path.stat().st_mtime_ns, path.stat().st_size)
    with _locks:
        cached = _frame_cache.get(dataset_id)
        if cached and cached[0] == signature:
            return cached[1]
    # Index the file once; decode only the requested frames for the dashboard.
    # This avoids constructing up to 3,500 * 22 Player objects on page load.
    frames = IndexedFrames(path, max_frames=3500)
    if not frames:
        raise HTTPException(422, 'The tracking dataset contains no frames')
    with _locks:
        _frame_cache[dataset_id] = (signature, frames)
    return frames


def _snapshot(frame, index: int, count: int):
    from tactictwin.advisor import recommendations, evidence_status
    from tactictwin.spatial import pass_options, pressure_on_carrier
    d = frame_to_dict(frame)
    # Reuse the same geometric features for recommendations.  Computing
    # pass_options twice can double 22-player tactical frame cost.
    options, features = pass_options(frame, with_features=True)
    advice = recommendations(frame, limit=10, options=options, cached_features=features)
    return {
        'dataset_index': index,
        'dataset_count': count,
        'frame': d,
        'options': options,
        'recommendations': advice,
        'evidence': evidence_status(frame),
        'pressure': pressure_on_carrier(frame),
    }


@app.get('/')
def index():
    return FileResponse(STUDIO / 'index.html', media_type='text/html')


@app.get('/classic')
def classic():
    return FileResponse(STATIC / 'index.html', media_type='text/html')


@app.get('/api/health')
def health():
    return {'status': 'ok', 'version': '2.0.0', 'engine': 'TacticTwin 2', 'server': 'local'}


@lru_cache(maxsize=1)
def _hardware_cached():
    return _inspect_hardware()


def _inspect_hardware():
    result = {'device': 'cpu', 'cuda': False, 'torch': None, 'gpu': None,
              'note': 'CUDA PyTorch enables GPU inference; CPU also works, but may be much slower.'}
    try:
        import torch
        result['torch'] = torch.__version__
        if torch.cuda.is_available():
            result.update(cuda=True, device='0', gpu=torch.cuda.get_device_name(0), note='GPU acceleration is available.')
    except (ImportError, RuntimeError, OSError) as exc:
        result['note'] = f'PyTorch / CUDA unavailable: {exc}'
    return result


@app.get('/api/hardware')
def hardware():
    # A cached CUDA query keeps repeated uploads responsive; restart after
    # changing drivers/PyTorch to refresh the device configuration.
    return _hardware_cached()


@app.get('/api/datasets')
def datasets():
    with _locks:
        sources = dict(_datasets)
    items = []
    for dataset_id, path in sources.items():
        if path.is_file():
            label = ('Sample match · Explore instantly' if dataset_id == 'demo' else
                     'Previous calibrated video · '+dataset_id[-8:] if dataset_id.startswith('prior_') else
                     'Processed video · '+dataset_id[-8:] if dataset_id.startswith('video_') else
                     'Imported tracking · '+dataset_id[-8:])
            items.append({'id': dataset_id, 'title': label,
                          'source': 'synthetic demonstration' if dataset_id == 'demo' else 'imported / processed video'})
    return {'datasets': items}


@app.get('/api/datasets/{dataset_id}/meta')
def dataset_meta(dataset_id: str):
    frames = _frames(dataset_id)
    return {'id': dataset_id, 'frames': len(frames), 'matches': frames.matches,
            'source': frames[0].source, 'fps': frames[0].fps,
            'note': 'Only the first 3,500 frames are loaded into the interactive UI.'}


@lru_cache(maxsize=128)
def _snapshot_cached(dataset_id: str, signature: tuple, index: int, carrier_id: str):
    frames = _frames(dataset_id)
    frame = frames[index]
    if carrier_id:
        player = frame.player(carrier_id)
        if player is None or player.team not in ('home', 'away'):
            raise HTTPException(422, 'Select a tracked home or away player for the ball-carrier override')
        frame = replace(frame, possession_id=player.id, ball=(player.x, player.y), ball_observed=False)
    return _snapshot(frame, index, len(frames))


@app.get('/api/datasets/{dataset_id}/frame')
def dataset_frame(dataset_id: str, index: int = 20, carrier_id: str | None = None):
    frames = _frames(dataset_id)
    if index < 0 or index >= len(frames):
        raise HTTPException(422, f'Choose frame index in [0,{len(frames)-1}]')
    signature = (frames.path.stat().st_mtime_ns, frames.path.stat().st_size)
    return _snapshot_cached(dataset_id, signature, index, carrier_id or '')


@lru_cache(maxsize=16)
def _moments(dataset_id: str, signature: tuple):
    from tactictwin.moments import shortlist
    return shortlist(_frames(dataset_id))


@app.get('/api/datasets/{dataset_id}/moments')
def pressure_moments(dataset_id: str):
    path = _frames(dataset_id).path
    return {'moments': _moments(dataset_id, (path.stat().st_mtime_ns, path.stat().st_size))}


class ScenarioInput(BaseModel):
    dataset_id: str = 'demo'
    index: int = Field(20, ge=0)
    carrier_id: str | None = None
    receiver_id: str
    policy: str = 'mixed'
    draws: int = Field(60, ge=1, le=300)


class MoveInput(BaseModel):
    dataset_id: str = 'demo'
    index: int = Field(20, ge=0)
    carrier_id: str | None = None
    player_id: str
    x: float
    y: float
    policy: str = 'static'
    horizon_s: float = Field(2.0, gt=0, le=10)


def _source_frame(dataset_id: str, index: int, carrier_id: str | None):
    frames = _frames(dataset_id)
    if not 0 <= index < len(frames):
        raise HTTPException(422, 'Frame index out of range')
    frame = frames[index]
    if carrier_id:
        p = frame.player(carrier_id)
        if p is None or p.team not in ('home', 'away'):
            raise HTTPException(422, 'Invalid ball-carrier ID')
        frame = replace(frame, possession_id=p.id, ball=(p.x, p.y), ball_observed=False)
    return frame


@app.post('/api/what-if/pass')
def simulate_scenario(request: ScenarioInput):
    from tactictwin.world import ensemble_rollout
    frame = _source_frame(request.dataset_id, request.index, request.carrier_id)
    try:
        return ensemble_rollout(frame, request.receiver_id, draws=request.draws,
                                defender_policy=request.policy, keep_samples=5)
    except (ValueError, KeyError) as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post('/api/what-if/move')
def simulate_move(request: MoveInput):
    from tactictwin.counterfactual import compare_scenarios
    from tactictwin.advisor import recommendations
    frame = _source_frame(request.dataset_id, request.index, request.carrier_id)
    try:
        result = compare_scenarios(frame, request.player_id, request.x, request.y,
                                   policy=request.policy, horizon_s=request.horizon_s)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {'edited_frame': frame_to_dict(result['edited_frame']),
            'changes': result['changes'], 'recommendations': recommendations(result['edited_frame'], limit=5),
            'assumptions': result['assumptions']}


async def _save_upload(upload: UploadFile, destination: Path, limit: int) -> str:
    """Bounded streamed write avoids loading match videos entirely into RAM."""
    h = hashlib.sha256()
    size = 0
    try:
        with destination.open('wb') as file:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise HTTPException(413, f'Upload exceeds {limit // 1024 // 1024} MB limit')
                h.update(chunk)
                file.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()
    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(422, 'Empty uploaded file')
    return h.hexdigest()


@app.post('/api/datasets/import')
async def import_dataset(file: UploadFile = File(...)):
    if Path(file.filename or '').suffix.lower() != '.jsonl':
        raise HTTPException(422, 'Upload a tracking JSONL file')
    ident = uuid.uuid4().hex[:12]
    folder = RUNS / ident
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'states.jsonl'
    await _save_upload(file, path, MAX_DATASET)
    try:
        frames = list(load_jsonl(path, max_frames=3500))
        if not frames:
            raise ValueError('No frames present')
        for f in frames:
            if not isinstance(f.match_id,str) or not isinstance(f.frame,int) or not isinstance(f.period,int):
                raise ValueError("Use string match identifiers and integer frame and period numbers")
            if not 15<f.pitch_length<200 or not 15<f.pitch_width<200 or f.pitch_length/f.pitch_width<.65:
                raise ValueError("Unsupported pitch dimensions")
            if any(p.team not in ('home','away','unknown') or max(abs(p.x), abs(p.y), abs(p.vx), abs(p.vy))>=1000 for p in f.players):
                raise ValueError("Check team labels and coordinate units")
        if any(len(f.players)>100 or not all(isinstance(p.id,str) and 0<len(p.id)<=80 for p in f.players) for f in frames):
            raise ValueError("Use up to 100 players with nonempty string IDs per frame")
    except (ValueError, TypeError, KeyError, UnicodeError, OverflowError, json.JSONDecodeError) as exc:
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(422, f'Invalid tracking format: {exc}') from exc
    dataset_id = f'upload_{ident}'
    with _locks:
        _datasets[dataset_id] = path
        _frame_cache[dataset_id] = ((path.stat().st_mtime_ns, path.stat().st_size), IndexedFrames(path))
    return {'dataset_id': dataset_id, 'frame_count': len(frames),
            'note': 'Tracking data assumed calibrated; verify provenance and coordinate units yourself.'}


@lru_cache(maxsize=2)
def _cached_yolo(weights: str):
    """Load weights once and reuse sequentially; analyze resets tracker state."""
    from ultralytics import YOLO
    return YOLO(weights)


def _inference_batch(device: str, profile: str) -> int:
    return 4 if device == 'cpu' and profile in ('balanced', 'fast') else 1


def _run_job(job_id: str, calibration: dict | None):
    from tactictwin.video_ui import run_video_pipeline
    job = _job(job_id)
    _change_job(job_id, status='running', stage='Loading detector', progress=0.01, started_at=time.time())
    try:
        calibration_path = None
        if calibration is not None:
            calibration_path = Path(job['output_dir']) / 'calibration.json'
            calibration_path.write_text(json.dumps(calibration), encoding='utf-8')
        def on_progress(done: int, total: int):
            _change_job(job_id, status='running', stage='Detecting and tracking',
                        progress=min(.98, done / max(1, total)), processed=done, total=total)
        model_instance = _cached_yolo(job['model'])
        result = run_video_pipeline(job['input_path'], job['output_dir'],
                                   model=job['model'], device=job['device'], max_frames=job['max_frames'],
                                   confidence=job['confidence'], calibration=calibration_path,
                                   progress=on_progress, profile=job['profile'], browser_ready=True,
                                   team0=job['team0'], team1=job['team1'], home_attacks=job['home_attacks'],
                                   injected_model=model_instance,
                                   inference_batch=_inference_batch(job['device'], job['profile']))
        if not result['summary'].get('browser_ready', False):
            result['warnings'].append('Browser playback codec could not be guaranteed. If the video does not play here, download the MP4 and use VLC. Install FFmpeg for browser-compatible H.264.')
        dataset_id = None
        if result['states_path'] and Path(result['states_path']).is_file():
            dataset_id = 'video_' + job_id
            with _locks:
                _datasets[dataset_id] = Path(result['states_path'])
        _change_job(job_id, status='complete', stage='Ready', progress=1.0, result={
            'summary': result['summary'], 'warnings': result['warnings'], 'dataset_id': dataset_id,
            'video_url': f'/api/jobs/{job_id}/artifacts/video',
            'csv_url': f'/api/jobs/{job_id}/artifacts/tracks',
            'states_url': f'/api/jobs/{job_id}/artifacts/states' if dataset_id else None,
        }, completed_at=time.time())
        # Cache results across local website restarts, not just UI navigation.
        (Path(job['output_dir']) / 'job_manifest.json').write_text(
            json.dumps(_jobs[job_id], indent=2), encoding='utf-8')
    except Exception as exc:
        _change_job(job_id, status='error', stage='Could not finish analysis', error=f'{type(exc).__name__}: {exc}',
                    completed_at=time.time())


@app.post('/api/videos/analyze', status_code=202)
async def analyze_video(file: UploadFile = File(...), model: str = Form('yolo11n.pt'),
                        profile: str = Form('quality'), device: str = Form('auto'),
                        max_frames: int = Form(240), confidence: float = Form(.20),
                        calibration_json: str = Form(''), team0: str = Form('home'),
                        home_attacks: int = Form(1)):
    from tactictwin.video_ui import safe_video_extension, probe_video, validate_calibration
    try:
        suffix = safe_video_extension(file.filename or '')
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if model not in ('yolo11n.pt', 'yolo11s.pt'):
        raise HTTPException(422, 'Select one of the supported YOLO models')
    if profile not in ('quality', 'balanced', 'fast') or device not in ('auto', 'gpu', 'cpu'):
        raise HTTPException(422, 'Invalid processing profile or device')
    if not 1 <= max_frames <= 30000 or not .05 <= confidence <= .9:
        raise HTTPException(422, 'Invalid frame count or detection threshold')
    if team0 not in ('home', 'away') or home_attacks not in (-1, 1):
        raise HTTPException(422, 'Invalid team labels')
    ident = uuid.uuid4().hex[:14]
    folder = RUNS / ident
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / ('input' + suffix)
    try:
        digest = await _save_upload(file, source, MAX_UPLOAD)
        probe = probe_video(source)
        meta = {k: v for k, v in probe.items() if k != 'first_frame_bgr'}
        calibration = None
        if calibration_json.strip():
            calibration = validate_calibration(json.loads(calibration_json), meta['width'], meta['height'])
        if device == 'gpu':
            info = hardware()
            if not info['cuda']:
                raise HTTPException(422, 'GPU requested but CUDA PyTorch is unavailable. Select CPU or fix CUDA setup.')
        if device == 'auto':
            device = '0' if hardware()['cuda'] else 'cpu'
        elif device == 'gpu':
            device = '0'
    except HTTPException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    except (ValueError, TypeError, json.JSONDecodeError, OSError) as exc:
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(422, str(exc)) from exc
    # Only invalidate earlier single-image results when batching changes inference.
    engine = '2.0.1' if _inference_batch(device, profile) > 1 else '2.0.0'
    run_config = json.dumps(dict(digest=digest, model=model, profile=profile, device=device,
                                 engine=engine, frames=max_frames, confidence=confidence, calibration=calibration,
                                 team0=team0, direction=home_attacks), sort_keys=True)
    config_hash = hashlib.sha256(run_config.encode('utf-8')).hexdigest()
    with _locks:
        # Reuse a fully completed analysis with the exact same settings.
        existing = next((j for j in _jobs.values() if j.get('hash') == config_hash and j['status'] in ('queued', 'running', 'complete')), None)
        if existing:
            shutil.rmtree(folder, ignore_errors=True)
            return JSONResponse(status_code=200, content=_safe_job(existing))
        job = {'id': ident, 'status': 'queued', 'stage': 'In queue', 'progress': 0.,
               'processed': 0, 'total': max_frames, 'created_at': time.time(),
               'meta': meta, 'hash': config_hash, 'input_path': str(source),
               'output_dir': str(folder), 'model': model, 'device': device,
               'profile': profile, 'max_frames': max_frames, 'confidence': confidence,
               'team0': team0, 'team1': 'away' if team0 == 'home' else 'home',
               'home_attacks': home_attacks, 'result': None, 'error': None}
        _jobs[ident] = job
    _executor.submit(_run_job, ident, calibration)
    return _safe_job(job)


@app.get('/api/jobs/{job_id}')
def job_status(job_id: str):
    return _safe_job(_job(job_id))


@app.get('/api/jobs/{job_id}/artifacts/{kind}')
def job_artifact(job_id: str, kind: str):
    job = _job(job_id)
    if job['status'] != 'complete':
        raise HTTPException(409, 'Job has not completed')
    result = job.get('result') or {}
    if kind == 'video':
        path = Path(job['output_dir']) / 'annotated.mp4'
        media = 'video/mp4'
    elif kind == 'tracks':
        path = Path(job['output_dir']) / 'tracks.csv'
        media = 'text/csv'
    elif kind == 'states' and result.get('dataset_id'):
        path = Path(job['output_dir']) / 'states.jsonl'
        media = 'application/x-ndjson'
    else:
        raise HTTPException(404, 'Artifact not found')
    if not path.is_file():
        raise HTTPException(404, 'Output file missing')
    return FileResponse(path, media_type=media, filename=path.name if kind != 'video' else None)


@app.get('/api/jobs')
def jobs():
    with _locks:
        return {'jobs': [_safe_job(v) for v in sorted(_jobs.values(), key=lambda j: j['created_at'], reverse=True)[:25]]}


def _restore_completed_jobs():
    """Recover completed local runs after app restart; verify required artifacts."""
    for manifest in sorted(RUNS.glob('*/job_manifest.json'))[-100:]:
        try:
            j = json.loads(manifest.read_text(encoding='utf-8'))
            ident = manifest.parent.name
            if not isinstance(j, dict) or j.get('id') != ident or j.get('status') != 'complete':
                continue
            if not (manifest.parent / 'annotated.mp4').is_file() or not (manifest.parent / 'tracks.csv').is_file():
                continue
            j['input_path'] = str(manifest.parent / ('input' + Path(j.get('input_path', '')).suffix))
            j['output_dir'] = str(manifest.parent)
            with _locks:
                _jobs[ident] = j
                if j.get('result', {}).get('dataset_id') and (manifest.parent / 'states.jsonl').is_file():
                    _datasets[j['result']['dataset_id']] = manifest.parent / 'states.jsonl'
        except (ValueError, OSError, KeyError, TypeError):
            continue


_restore_completed_jobs()


def _restore_prior_streamlit_runs():
    """Expose earlier v0.3/v0.4 calibrated states without rerunning video inference."""
    root = ROOT / 'outputs' / 'user_runs'
    if not root.is_dir():
        return
    for path in sorted(root.glob('*/results/*/states.jsonl'))[-100:]:
        ident = 'prior_' + hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:12]
        with _locks:
            _datasets[ident] = path


_restore_prior_streamlit_runs()
