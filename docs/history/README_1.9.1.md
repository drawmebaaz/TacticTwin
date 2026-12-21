## v1.9.1 hotfix

The tall `filmroom_vertical.webp` image is explicitly packaged and the footer is left aligned. No ML changes.

# TacticTwin v1.9 — Responsive Refinement

This update keeps the cinematic v1.8 website and Python football models. The footer now says **Made with ❤️ by Sourabh** (no word "love"). A final responsive stylesheet improves phone/tablet/desktop alignment, tap targets and workspace controls.

**Existing v1.8 installation:** extract the v1.9 patch directly into your TacticTwin project root, replace matching files, then run `./launch_cinematic_windows.bat` from PowerShell as `.\launch_cinematic_windows.bat`. Keep your `.venv` untouched. Hard refresh (`Ctrl+Shift+R`) if the prior CSS remains cached.

**New installation:** extract the full project ZIP, run `.\setup_windows.bat`, then `.\launch_cinematic_windows.bat`.

## Verification

The original automated suite passed after the change. Offline Chromium checks used the actual HTML/CSS/JavaScript with real API-shaped demo responses, across **320, 360, 375, 390, 430, 540, 600, 680, 768, 820, 900, 1024, 1100, 1280, 1440 and 1920 px**. All four pages were checked for horizontal overflow and uncaught JS errors. Interactive checks exercised navigation, advanced upload controls, calibration, player view, pass simulation and footer on phone/tablet/desktop/landscape sizes. This is not a test on every physical browser/device and does not verify CUDA inference.

---

# v1.8 — Full-Bleed Filmroom

The latest visual update adds a viewport-wide hero, a tall edge-to-edge feature photo, a simplified footer and smoother, explicitly hypothetical scenario playback. The Python inference and scoring engine is unchanged. See `docs/V18_FULLBLEED_SIMULATION_UPDATE.md` for details.

## v1.6 Clean Artwork Update

This version replaces image assets that had embedded text with cleaner cinematic artwork that contains no written labels or numbers, reducing clashes with website typography.

> **v1.5 responsive layout update:** The website now uses full-frame tactical imagery, dedicated tablet/mobile film layouts, uncropped footage, aligned controls, and consistent responsive spacing. The YOLO and tactical models are unchanged. See `docs/V15_LAYOUT_REPAIR.md`.

# TacticTwin v1.4 — Performance Edition

**Faster processing, unchanged quality settings and cinematic design.** This release introduces a bounded background H.264 encoder, eliminates duplicate spatial scoring in the tactical API, reduces simulation playback DOM rebuilds, and defers hardware/dataset discovery until those pages are opened.

## Upgrade from v1.3 on Windows

1. Stop the existing website with `Ctrl+C`.
2. Extract `TacticTwin_v1.4_Performance_Patch_For_v1.3.zip` into the existing TacticTwin project root, replacing files. Keep the existing `.venv` folder and model weights.
3. In PowerShell run ` .\launch_cinematic_windows.bat `.
4. Press `Ctrl+F5` if the browser still shows cached files.

**No dependency reinstall is required for the patch.** For a fresh full-project install, run ` .\setup_windows.bat ` once, then ` .\launch_cinematic_windows.bat `.

## Measure on your own RTX 4050

Run ` .\benchmark_performance_windows.bat input_videos\match.mp4 ` after selecting a genuine match clip. This generates `outputs/encoder_benchmark/report.json` with real detector speed and CSV/MP4 hashes from both encoder modes.

See [v1.4 performance audit](docs/V14_PERFORMANCE_AUDIT.md) for the controlled test results and their limitations.

---

# TacticTwin v1.3 — Cinematic Editorial

This release refreshes the full local website with original cinematic illustrations, editorial typography and copy, subtle parallax (desktop only), responsive mobile imagery, a textured data-driven pitch, a presentation-only angled pitch toggle, and play/pause/replay controls for tactical what-if trajectories.

**No football model accuracy changes are claimed.** Generated sports imagery is illustrative, not reconstructed match footage. The live pitch and what-if animations still use actual coordinates returned by the existing Python analysis/simulation backend. Simulated outcomes are hypotheses, not validated counterfactual predictions.

## Fast start on Windows

For a fresh install: run `setup_windows.bat` once, then `launch_cinematic_windows.bat`. For an upgrade over v1.1/v1.2, copy the v1.3 patch contents into the project root, replacing matching files, and run `launch_cinematic_windows.bat`. Your existing `.venv` and model weights remain untouched.

---

# TacticTwin v1.1 — The Filmroom

This is a visual and responsive layout update based on v0.9. To start: `launch_web_windows.bat`. Existing installations can apply the UI patch directly; no Python reinstall is needed.

# TacticTwin v0.9 — Director's Cut

The v0.9 release is a **major website design upgrade**, not a change to the football inference algorithms. It retains the v0.6 optimized processing and original v0.8 Python research functionality. All artwork is original and locally bundled, including a compressed cinematic match image. No remote images, webfonts, front-end build tooling, or Node.js are required.

## Existing installation upgrade (recommended)

1. Close TacticTwin with Ctrl+C.
2. Extract `TacticTwin_v0.9_Directors_Cut_UI_Patch_For_v0.8.zip` **into your existing v0.8 folder**. Replace matching files. The correct folder contains `launch_windows.bat`, `webapp`, and `.venv`.
3. In that folder, run the following in PowerShell:

```powershell
.\upgrade_directors_cut_windows.bat
.\launch_windows.bat
```

4. Hard-refresh with Ctrl+F5 if the browser displays an older design.

The patch preserves the virtual environment, CUDA/PyTorch installation, locally processed match footage and tracking datasets. It does **not** rerun automated tests at every launch.

## Clean install

Install Python 3.11, extract the full ZIP and run:

```powershell
.\setup_windows.bat
.\launch_windows.bat
```

## What's new in the interface

- Full-bleed original cinematic match artwork, exported as a small WebP and hosted locally.
- Distinct editorial hierarchy and better contrast, with a restrained near-black and lime colour system.
- Clear **Analyze a match** and **Explore sample analysis** starting actions.
- Three task-based, scrollable film modules; functional routes to analysis, tactical board, and simulations.
- Redesigned headers for footage and tactical pages; richer focus, hover, and state feedback.
- **Ctrl+K** quick switcher with links to all four pages; **Alt+G / Alt+V / Alt+T** also navigate.
- Desktop/mobile layout, keyboard navigation, and reduced-motion CSS.

## What's unchanged

Detection / tracking model, quality settings, calibration requirements, exports, trained-model interfaces, and uncertainty limitations. The home photograph is **illustrative generated art**, not an actual analysed match frame. Tactical recommendations remain experimental estimates, not established optimal actions; counterfactuals remain scenario simulations, not verified real-world alternative outcomes.

## Verification

See `docs/V9_DESIGN_NOTES.md`. Run automated tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Browser screenshots are visual tests with local fixture data. They do not validate GPU inference or empirical match accuracy.

---

# TacticTwin v0.8 — Cinema Studio

**Moctale-inspired football film room.** A custom dark, cinematic, artwork-led website on top of the same locally running FastAPI tactical/video backend. No extra frontend or Node.js install needed.

## Upgrade from v0.7 (recommended)

1. Close TacticTwin with `Ctrl+C`.
2. Extract the v0.8 **UI-only patch** into your existing project directory (`.venv` and `webapp` should be in that folder). Replace matching files.
3. PowerShell: ` .\upgrade_cinema_windows.bat `, then ` .\launch_windows.bat `.
4. If your browser displays the old styling, press **Ctrl+F5**.

**Fresh install:** extract the complete ZIP, install Python 3.11, run ` .\setup_windows.bat ` and ` .\launch_windows.bat `.

No model weights, CUDA settings, trained models, tracking code, tactical algorithms, or video data are changed by this release. `docs/V8_CINEMA_DESIGN.md` explains the design and its research-reference limitations.

---

# TacticTwin v0.7 — Match Analysis Film Room

The v0.7 release redesigns the local FastAPI website with a distinctive editorial analyst-workspace interface. **No new frontend framework, Node.js installation, or Python package reinstall is needed.** The original video-analysis and tactical-scoring engines are unchanged.

**Upgrading v0.6 on Windows:** close the running website, extract the **v0.7 UI patch ZIP** into your existing folder alongside `.venv`, replacing matching files, then run `./upgrade_design_windows.bat` and `./launch_windows.bat` (PowerShell: prefix each with `.\`).

**Fresh install:** use the complete project ZIP, Python 3.11, `./setup_windows.bat`, then `./launch_windows.bat`.

**What's different:** restrained neutral theme, real tactical pitch preview, fewer generic cards, indexed workflow list, clearer video-upload steps, hidden-by-default advanced hardware settings, denser scannable pass options, more readable tactical controls, mobile responsiveness and accessible status messages.

**Research and visual QA:** [`docs/V7_UI_RESEARCH_AND_DECISIONS.md`](docs/V7_UI_RESEARCH_AND_DECISIONS.md). The 79 previous code tests and 4 new design checks all pass (83 total). The actual web UI was also inspected in a Chromium browser at desktop/mobile sizes and exercised with stubbed HTTP responses. No real NVIDIA/CUDA inference or human user-testing is implied.

**Important:** tactics are still experimental estimates. v0.7 does not establish pass accuracy or future outcomes from real games.

---

# TacticTwin v0.6 — Full-pipeline performance edition

**Upgrade an existing v0.5 installation**: stop the website (`Ctrl+C`), extract the **v0.6 performance patch** into the project folder containing `.venv` and `webapp`, replacing matching files. Then run `./upgrade_performance_windows.bat` (PowerShell: `.\upgrade_performance_windows.bat`), followed by `.\launch_windows.bat`. This patch installs **no new dependencies** and preserves your existing CUDA/PyTorch environment.

**Fresh Windows install**: extract the complete v0.6 ZIP, install Python 3.11, run `.\setup_windows.bat`, then `.\launch_windows.bat`.

**New:** Bounded decode prefetch, batched pitch projection, pixel-identical faster video overlays, lower-allocation H.264 input, faster geometric pass ranking, far less scenario-timeline allocation, lazy tracking-data indices, viewer snapshot caching and reduced frontend requests. The **Quality** preset retains the original YOLO model, all frames, 640px inference and FP32.

**Measured in an artificial CPU-side benchmark:** 1.28× whole-video throughput, 13.6× tactical-analysis throughput and 25× faster tracking-data indexing. The test used a deterministic **mock detector**; do not interpret those numbers as RTX 4050 inference performance. 2,760 CSV rows and the H.264 MP4 were identical in the controlled comparison. See [v0.6 performance audit](docs/V6_PERFORMANCE_AUDIT.md).

**Profile real inference**:

```powershell
.\check_gpu_windows.bat
.\.venv\Scripts\python.exe scripts\profile_real_video.py --source input_videos\match.mp4 --frames 120 --device auto --profile quality
```

**Existing limitations remain:** generic pretrained YOLO may miss the football; broadcasting pans/cuts invalidate a single fixed homography; passing scores and alternative futures are not empirically verified or causal.

---

# ⚽ TacticTwin v0.5 — Football Intelligence Website

**New:** a polished, local-first HTML/CSS/JavaScript website served by FastAPI; no Streamlit required. Your original Python ML and video engines remain available. Run `launch_windows.bat` to open the site, `setup_windows.bat` for a fresh install, or `upgrade_to_web_windows.bat` to preserve an existing Python environment.

**Guide:** [`docs/V5_WEB_STUDIO_GUIDE.md`](docs/V5_WEB_STUDIO_GUIDE.md)

**Main features:** drag-and-drop match video uploads, YOLO/ByteTrack processing, progressive status updates, H.264 annotated playback and downloads, searchable tactical state analysis, clickable football pitch and passing options, manual ball-carrier overrides, what-if movement comparison and uncertainty-labelled simulated pass futures.

**Verification:** 68 automated tests (including earlier research models); neural GPU inference and verified match outcome predictions require separate hardware/real-world testing.

---

## Original research and CLI documentation

# TacticTwin v0.4 — Faster Football AI Studio

**Upgrade existing installation:** extract `TacticTwin_v0.4_Fast_Patch_For_v0.3.zip` into your existing TacticTwin project directory (the one containing `.venv`, `app.py` and `launch_windows.bat`), then in PowerShell run `.\upgrade_fast_windows.bat`, `.\check_gpu_windows.bat`, and `.\launch_windows.bat`. Do not remove `.venv`. For a clean install, run `.\setup_windows.bat` first.

**New in v0.4:** only the selected UI page runs; detector reuse; upload/analysis cache; browser-ready H.264 produced while tracking; one-transfer GPU bounding-box extraction; relevant-class YOLO tracking; a GPU diagnostic/optional CUDA installation script; Quality, Balanced and Fast preview presets; performance metrics and a reproducible on-device benchmark.

**Read [docs/V4_PERFORMANCE_GUIDE.md](docs/V4_PERFORMANCE_GUIDE.md) before benchmarking.** The original tactical analysis, the graph/research features, and scientific limitations remain available. The real RTX 4050 speed has not been measured in this environment.

---

# TacticTwin v0.3 — Upload, Tactical Recommendations and Scenario Futures

**New simple start:** `launch_windows.bat` opens a lightweight Streamlit dashboard. **You no longer run tests during every launch.** The **Upload & analyze video** tab accepts MP4/MOV/AVI/MKV/M4V, processes YOLO/ByteTrack frames locally, and exports annotated video + CSV; optional **verified fixed-camera homography** enables pitch-space tactical analysis. The **Tactical studio** presents explained, evidence-labelled passing suggestions and action-conditioned alternative future scenarios; **Scientific verification** evaluates real observed passes and observed defensive movements, not unobservable counterfactuals. Old functionality remains under **Research Lab** in the sidebar.

**Downloads:** Full v0.3 ZIP for a clean install, or PATCH ZIP to extract over your existing v0.2 folder while retaining the `.venv` directory. For the PATCH, run `upgrade_windows.bat`, then `launch_windows.bat`. For the FULL, run `setup_windows.bat` then `launch_windows.bat`. See **`docs/V3_USER_GUIDE.md`** and **`docs/PITCH_CALIBRATION.md`**.

**Accuracy boundary:** The app cannot truthfully recommend **proven optimal** tactics or provide **validated unobserved future outcomes** from these data and pre-trained components. It instead implements hypothesis ranking, physically constrained stochastic simulations and a real-data replay/evaluation harness. It does not claim otherwise. Broadcast camera movement invalidates a single initial-frame homography. Generic YOLO weights have unreliable small-ball/referee recall. RTX 4050 inference, actual YOLO weights, and Streamlit browser behavior have not been run on physical target hardware in this build environment; the rest of the code and mock-detector video integration were tested.

---

# TacticTwin v0.2 — Football Tactical World Model

**Runnable research engineering project.** Tracks players on a metrically calibrated pitch, studies passing decisions, trains graph/temporal movement models, runs explicitly noncausal what-if simulations and produces honest evaluation reports. Designed for Python 3.11, Windows 11 and RTX 4050 (6 GB VRAM). CPU works for the baseline and demo. This code was tested locally with synthetic fixtures; the ZIP does **not** include Git LFS match data, professionally calibrated pass labels or pretrained real-match models.

## What is actually delivered

| Module | What is runnable | Ground truth / limitations |
|---|---|---|
| `skillcorner.py`, `realdata.py`, `events.py` | Import many real SkillCorner matches and explicit line-breaking-pass outcomes at 10 Hz | Some pass timing/IDs must be video-audited; covers only a SELECTED pass subtype |
| `football_vision/` + `process-video` | Optional YOLO/ByteTrack video tracking, team colour clustering, camera flow, annotated MP4 and CSV | Actual real-football model quality unverified; default YOLO lacks referee class; moving cameras need dynamic pitch registration |
| `csv_adapter.py`, `vision_adapter.py` | Convert metric SoccerNet/YOLO exports, support centred/corner homography origins | Does not run SoccerNet's GPL TrackLab model automatically |
| `spatial.py`, `counterfactual.py` | Pressure, lane geometry, passing scores, manually edited positions | Hand-built xT and lane scores are not empirically calibrated success probabilities |
| `baseline.py`, `choice.py`, `retrieval.py` | Calibratable logistic completion, conditional-logit chosen receiver, cross-match kNN | Choice ≠ completion; selection bias applies to unchosen passes |
| `graph.py` | Graph attention + temporal GRU pass completion model | Train on real labels before interpreting weights |
| `forecast.py` | Multi-agent temporal social forecaster; mask missing data, match-held-out test vs constant velocity | Observational player movement only; not a response to intervention |
| `response.py` | Ridge co-movement conditional on **known** attacker movement; held-out/placebo evaluation | Uses observed future attacker positions to condition the prediction; not a causal model |
| `simulate.py` | Action-conditioned ball and player rollout, multiple response policies, physical sensitivity ensemble | Parameter-frequency output is **not** empirical success probability |
| `research.py` | Matched ablation study, leave-one-match-out predictions, clustered CI and reliability image | Method is runnable; no real-match results were measured in this distribution |
| `app.py` | Interactive Streamlit pitch, pass choice, what-if, scripted trajectory and optional learned overlays | Real-match viewer samples sparse frames; training still uses full-rate JSONL |

## One-click Windows setup and synthetic smoke demo

1. Install Python **3.11 x64**, then run `setup_windows.bat` in the extracted folder.
2. Run `demo_windows.bat`. It generates test-only synthetic matches, verifies components and opens the Streamlit UI.
3. Or manually:

```bat
.venv\Scripts\python.exe -m tactictwin demo --out data\demo
.venv\Scripts\python.exe -m tactictwin analyze --states data\demo\states.jsonl --index 20
.venv\Scripts\python.exe -m tactictwin simulate-pass --states data\demo\states.jsonl --index 20 --receiver h1 --draws 100 --out outputs\scenario.json
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\streamlit.exe run app.py
```

**GPU:** For the neural modules, install a Python-3.11-compatible CUDA PyTorch wheel using the official selector at https://pytorch.org/get-started/locally/ . The system uses `cuda` automatically when available. Confirm:

```bat
.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

A CPU PyTorch build also works, though training is slower. We did **not** run the ZIP on a real RTX 4050.

## Real SkillCorner data: download, convert, audit, benchmark

**Install Git and Git LFS first.** Then:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/get_skillcorner_windows.ps1
.venv\Scripts\python.exe -m tactictwin import-corpus --root upstream/opendata --out data/skillcorner_corpus --strict
```

The download script clones the official data repository, pulls its Git LFS assets and prints the upstream commit for reproducibility. Data are **not** bundled. SkillCorner's open repository currently documents 10 A-League matches with tracking and dynamic events; see https://github.com/SkillCorner/opendata . The version you download may differ. <ins>Check data licenses and credit SkillCorner.</ins>

This creates `data/skillcorner_corpus/states.jsonl`, `explicit_line_breaking_passes.csv` and `import_report.json`. The pass table contains only explicit `line_breaking_pass` events with named receiver/outcome that align to a known pre-release tracking frame and pass a basic observed-ball proximity check. This is **not every pass**, and a ball proximity gate alone does not prove timing/annotation validity. The exact `start_frame` versus kick release convention needs visual audit on a sample of real matches. For a first short run:

```bat
.venv\Scripts\python.exe -m tactictwin import-corpus --root upstream/opendata --limit-matches 2 --max-frames 3000 --out data\skillcorner_short
```

For real benchmarks, use the **full** 10 Hz tracking (no `--max-frames`), check `import_report.json`, and collect at least 3 independently identifiable matches with positive/negative attempted-pass outcomes. A short, truncated import will often contain no aligned events; that is expected. Avoid reporting those numbers.

```bat
.venv\Scripts\python.exe -m tactictwin benchmark --states data\skillcorner_corpus\states.jsonl --labels data\skillcorner_corpus\explicit_line_breaking_passes.csv --out outputs\real_benchmark
.venv\Scripts\python.exe -m tactictwin evaluate-neighbors --states data\skillcorner_corpus\states.jsonl --labels data\skillcorner_corpus\explicit_line_breaking_passes.csv --k 35
```

The benchmark produces `benchmark.json`, `oof_predictions.csv` and `calibration.png` using leave-one-**match**-out splits. Reports include class-prevalence, geometry-only, no-defender and full spatial logistic models, plus bootstrap confidence intervals of matched differences. Those results describe selected attempted passes only. No synthetic outcomes are allowed by default—use `--allow-synthetic` explicitly for demonstration.

## Graph completion and trajectory forecasting

Pass completion, given a separately annotated attempted receiver:

```bat
.venv\Scripts\python.exe -m tactictwin train-gnn --states data\skillcorner_corpus\states.jsonl --labels data\skillcorner_corpus\explicit_line_breaking_passes.csv --holdout-match MATCH_ID --epochs 20 --out outputs\pass_graph.pt
.venv\Scripts\python.exe -m tactictwin evaluate-gnn --states data\skillcorner_corpus\states.jsonl --labels data\skillcorner_corpus\explicit_line_breaking_passes.csv --test-match MATCH_ID --model outputs\pass_graph.pt
```

Train **player movement** separately from pass completion. The forecaster uses historical player interactions and predicts a residual over a constant-velocity baseline, trained on observed 10 Hz positions. It reports Euclidean position error at a fixed horizon, **not** ADE/FDE for a multistep rollout:

```bat
.venv\Scripts\python.exe -m tactictwin train-forecast --states data\skillcorner_corpus\states.jsonl --test-match MATCH_ID --horizon 1.0 --epochs 15 --stride 5 --out outputs\forecaster.pt
.venv\Scripts\python.exe -m tactictwin evaluate-forecast --states data\skillcorner_corpus\states.jsonl --test-match MATCH_ID --model outputs\forecaster.pt --stride 5
```

`MATCH_ID` must be a real match ID from the import report. The model refuses evaluating a match listed among its training matches. Set horizons 0.5, 1.0 and 2.0 independently for an empirical horizon table. On an RTX 4050 try batch sizes in the internal trainer and start with short experiments first.

## Action-conditioned simulation: two different mechanisms

**Scripted scenario:** Given a canonical state with a ball carrier, `simulate-pass` moves the ball toward a selected receiver, propagates player positions and allows defenders to pursue a lane or press. The Monte Carlo *sensitivity* fraction is the share of rollouts that succeed under sampled hand-set reaction speeds/delays—not a calibrated success frequency and not a causal prediction.

```bat
.venv\Scripts\python.exe -m tactictwin simulate-pass --states data\demo\states.jsonl --index 20 --receiver h1 --policy mark_lane --draws 100 --out outputs\scenario.json
```

**Learned observational response:** Train a small conditional regression to predict defender deviation from CV, given the **known future** deviation of a nearby attacker. Evaluate it with a held-out match and permutation placebo. This studies observed co-movement, and does **not** establish how defenders would react to a controlled movement in a real game.

```bat
.venv\Scripts\python.exe -m tactictwin train-response --states data\skillcorner_corpus\states.jsonl --test-match MATCH_ID --horizon 1.0 --out outputs\response.json
.venv\Scripts\python.exe -m tactictwin simulate-response --states data\demo\states.jsonl --index 20 --player h1 --x -10 --y 0 --model outputs\response.json --out outputs\conditioned.json
```

For `simulate-response`, supply a checkpoint trained on the **same source/provider** as the states, not a different provider. Do not interpret out-of-distribution edits as validated evidence. For a network-trained real response model, use the real provider in both commands.

## Visual app and video bridge

```bat
.venv\Scripts\streamlit.exe run app.py -- --states data\skillcorner_corpus\states.jsonl
```

The app samples snapshots for UI performance, so full temporal input windows are *not* available there. For actual temporal training/evaluation use the CLI and full-resolution file. The editor shows both scripted defender responses and optional observational-response overlays. The toy expected-threat function is a field-proximity proxy, never a learned football value model.

**Integrated optional YOLO video frontend:** install CV packages with `.venv\Scripts\python.exe -m pip install -e ".[vision]"`, then run:

```bat
.venv\Scripts\python.exe -m tactictwin process-video --source input_videos\match.mp4 --output outputs\match_annotated.mp4 --model yolo11n.pt --device 0 --max-frames 300
```

It writes an annotated MP4, per-object CSV and summary JSON. That is **pixel-space CV** until calibrated. For a **fixed** camera, prepare true image/pitch landmark correspondences by editing `examples/calibration_EXAMPLE.json` into your own calibration, then run with `--calibration YOUR_CALIBRATION.json --origin corner --team0 home --team1 away --match your_match --out-states data\video_states.jsonl`. Set `--origin centered` if your landmark pitch coordinates were already centred on (0,0). Clusters 0/1 must be visually identified; don't assume they're home/away. The stock COCO detector does not recognise referees distinctly, and broadcast football detection can be noisy. The optional Ultralytics package has its own licensing obligations.

To connect SoccerNet GSR, run its TrackLab stack separately and export **calibrated, metric pitch** player and ball locations. Then use the `import-tracker-csv` or `import-vision-csv` commands (`data/standardized_tracker_columns.csv` is the contract). A static homography on panning broadcast video is invalid. The ZIP does not embed GPL SoccerNet TrackLab code or its model checkpoints; it includes our earlier independently written basic YOLO/OpenCV frontend as an optional component.

## Development, reproducibility and limitations

- Run `python -m pytest -q` and see `docs/V2_RESEARCH_AND_VALIDATION.md` for validation details.
- No real training data were available to execute this package in the current environment. The synthetic fixture verifies execution, not predictive performance.
- The model checkpoints in `outputs/` that start with `synthetic_` are **synthetic demonstrations only**.
- For publishing, audit event synchronisation against raw video, train/validate on separate matches, report missingness, demonstrate a calibrated pass-outcome improvement on held-out real matches, and clearly separate action-selection bias from hypothetical pass values.
- Neural trajectory forecasts are **observational**. Conditioned defender models that know future attacker movement do not qualify as one-step forecasts; their use under hypothetical edits is extrapolation, not causal estimation.
- Native SoccerNet GSR and moving-camera video calibration, proper expected-threat calibration, real-match learned action-conditioned ball trajectories, robust out-of-domain generalization, browser-level E2E and RTX-4050 hardware profiling **have not been validated or completed**.

See `docs/V2_RESEARCH_AND_VALIDATION.md` for an honest implementation inventory and `docs/PAPER_OUTLINE.md` for experiment plans. For upstream prior art and limitations, see `docs/REPOSITORY_REVIEW.md`. The Invisible Game (https://github.com/co-rtex/the-invisible-game) already explores calibrated pass options, co-movement and tactical interventions: reproduce strong existing benchmarks before claiming novelty. Its MIT code is not copied here; SoccerNet GSR (https://github.com/SoccerNet/sn-gamestate) is GPL-3.0 and also remains external.

### Core code layout

```
tactictwin/
  schema.py skillcorner.py realdata.py events.py csv_adapter.py vision_adapter.py
  spatial.py supervision.py baseline.py choice.py graph.py evaluation.py
  retrieval.py research.py forecast.py response.py simulate.py counterfactual.py
  synthetic.py visualize.py cli.py __main__.py
football_vision/                        # optional YOLO/OpenCV frontend
app.py                                  # Streamlit visual editor
scripts/get_skillcorner_windows.ps1     # Git + LFS acquisition
setup_windows.bat demo_windows.bat real_pipeline_windows.bat
tests/                                  # 35 unit/integration checks
```
