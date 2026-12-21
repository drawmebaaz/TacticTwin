# TacticTwin 2.0 project review

## What the original application does

The supplied 1.9.1 archive contains three overlapping workflows. The local web app processes uploaded recordings, the tactics room scores one frame at a time, and a research toolkit trains and compares models on labelled tracking data. They share a representation of players, possession and centred pitch coordinates. They have different evidence requirements.

| Workflow | Actual starting point | Main limitation found |
|---|---|---|
| Video tracking | OpenCV decode, pretrained YOLO11, ByteTrack, torso colour clustering, camera motion, possession proximity, background H.264 encoding | A camera view supplies pixels. A fixed homography is required to infer metres. Several ball detections could leave the last candidate in the CSV adapter even when another had higher confidence. |
| Frame analysis | FastAPI, indexed JSONL, 22 spatial features, turnover penalty and threat proxy | The endpoint supplies no trained estimator. A favourable score has no demonstrated real-match success probability. |
| Simulation | Scripted reaction policies and repeated parameter sampling | The requested runner travelled to their current position, which pinned them in place. The original video adapter supplied zero velocity. |
| Research | Separate Python commands for supervised pass outcomes, choices, temporal graph models, trajectory forecasts, response and retrieval | Both bundled demonstration directories contain identical synthetic bytes. Neither supplies independent match evidence. |
| Interface | A primary FastAPI site with nine cascading stylesheets, alongside an earlier Streamlit implementation | Multiple release patches competed over layout and art direction. Several tests specified exact old CSS strings. |
| Packaging | Multiple historical upgrade launchers and conflicting version strings | The calibration example used corner-origin pitch coordinates, while the upload validator requires a centred pitch. |

## Plan and changes delivered

1. **Start with a football decision.** Replace the front page with a full-width campaign image and four playable situations. Keep text on the page, serve local fonts and give mobile its own composition. Preserve classic and research access.
2. **Make the decision testable.** Add a browser kernel with moving endpoints, acceleration limits, rolling resistance, lofted passes and defender interception. Pin the first choice and synchronize a second route. Compare speeds across receivers under paired parameter draws.
3. **Show the relevant moment.** Add a fixed-camera landmark picker, confidence-based ball selection, short track histories for velocity and a shortlist of separated pressure moments. Display source imagery next to calibrated frames. Keep raw video measurements separate from simulated motion.
4. **Support replay outside the app.** Provide an installation-free demo, local bookmarks, exportable play JSON and in-browser video capture. Use one set of browser sources for the server and bundled edition.
5. **Check failure paths and delivery.** Verify no-WebGL operation, imports, malformed data, relative motion, pitch limits, file loading and exports. Retain old frontend assertions against the classic implementation. Update version checks and add coverage for the primary app.

## Engineering map

| Current component | Responsibility |
|---|---|
| webapp/studio/index.html and studio.css | New primary interface, layouts and responsive controls. Historical CSS stays isolated under the classic route. |
| webapp/studio/main.mjs and common.mjs | Navigation, selection, paired replays, sound, local saves, file transfer, stale-request guards and timeline. |
| webapp/studio/engine.mjs and scan.mjs | Four formations, pass dynamics, common seeded trial inputs, speed grid, offside-position screen and selection heuristic. |
| webapp/studio/pitch.mjs and stadium.mjs | Projection, picking, pitch texture, WebGL scene, instanced player limbs, time-based movement and 2D fallback. |
| webapp/studio/calibrate.mjs and video.mjs | Marker ordering, pixel mapping, local job management, preview, analysis and export. |
| webapp/studio/clip.mjs | Composites the pitch and route canvases for real-time video capture. |
| tactictwin/moments.py | Shortlists up to six frames by nearest defender with at least two seconds between picks in a match period. |
| tactictwin/vision_adapter.py | Uses past track coordinates for velocity, resets on implausible jumps, filters off-field detections on the web path and chooses the highest-confidence ball. |
| tactictwin/simulate.py | Fixes the fixed receiver endpoint for classic Python rollouts. The classic engine remains distinct from the richer studio physics. |
| webapp/server.py | Serves both frontends, checks imported coordinates and identifiers, indexes tracking, caches shortlists and protects local paths in job summaries. |
| scripts/build_demo.mjs and scripts/browser_smoke.py | Package the offline experience and exercise it in Chromium. |

## Verification and limits

The archive inventory below was produced from every original entry, including binary image decoding, source structure checks, data parsing and duplicate-byte detection. It records the **input** tree. The runtime review focused on the application and research paths. Historical installers and every possible model-training command were not run.

- **Python** passed 129 tests on Linux with CPU PyTorch, including the original suite and 11 new cases.
- **Browser engine** passed seven Node tests. The trajectory test exercised 4 scenes × 10 receivers × 3 policies × 2 pass types and checked fast versus recorded results, field bounds and speed limits.
- **Browser behaviour** covered navigation, saves, export, reload, frame changes, comparison, playback, the 3D and overhead views, and the standalone bundle. Layout checks sampled 16 viewport sizes from 320 to 1920 pixels. Those were browser viewports, not physical-device tests.
- **Video bridge** processed an 18-frame repeated artwork fixture using YOLO11 Nano and ByteTrack on CPU. The browser loaded H.264 output. The calibration smoke run used artificial correspondences solely to exercise the data path, including track export and opening the reference frame.
- **Remaining work for a scientific claim** includes hand-checked real footage, match-isolated baselines, measured tracking error, camera registration under pan and zoom, and out-of-sample pass calibration. A simulation can compare assumptions. A single observed match cannot show what an unattempted pass would actually have done.

## Original archive inventory

Entries are grouped by their original paths. The byte counts and structural notes describe version 1.9.1. The historical README and obsolete upgrade scripts now live under docs/history. The original executable upgrade scripts are retained as text for reference.

| Original path | Bytes | Component or check |
|---|---:|---|
| `.gitignore` | 132 | Local environments, model weights, data, outputs and cache exclusions |
| `.streamlit/config.toml` | 81 | [server] maxUploadSize = 600 headless = true  [browser] gatherUsageStats = false |
| `README.md` | 29655 | v1.9.1 hotfix |
| `WEB_START_HERE.txt` | 924 | Previous Windows startup information |
| `app.py` | 34389 | TacticTwin 0.3 user-facing Streamlit studio. get_frames, cached_pitch_png, make_grid, store_upload, gpu_status, session_yolo, get_device |
| `benchmark_performance_windows.bat` | 415 | Run the local encoder benchmark |
| `check_gpu_windows.bat` | 886 | Inspect NVIDIA and PyTorch device support |
| `data/demo/passes.csv` | 1902 | 51 rows • match_id, period, frame, passer_id, receiver_id, success, label_source |
| `data/demo/states.jsonl` | 1235754 | 270 frames, 3 matches, sources {'synthetic'} |
| `data/demo_v2/passes.csv` | 1902 | Same bytes as data/demo/passes.csv |
| `data/demo_v2/states.jsonl` | 1235754 | Same bytes as data/demo/states.jsonl |
| `data/passes_template.csv` | 122 | 1 rows • match_id, period, frame, passer_id, receiver_id, success, label_source |
| `data/standardized_tracker_columns.csv` | 284 | 3 rows • match_id, period, frame, player_id, team, x, y, vx, vy, observed, role, ball_x, ball_y, possession_id, fps, home_attacks |
| `demo_windows.bat` | 287 | Generate synthetic states and score an example frame |
| `docs/PAPER_OUTLINE.md` | 2380 | Possible research paper — pre-registration outline |
| `docs/PITCH_CALIBRATION.md` | 2300 | Honest fixed-camera pitch calibration |
| `docs/REPOSITORY_REVIEW.md` | 5286 | Repository investigation — 15 December 2026 |
| `docs/RESEARCH_PROTOCOL.md` | 4834 | TacticTwin — pre-registration draft and research checklist |
| `docs/ROADMAP.md` | 2293 | Staged implementation plan |
| `docs/ROADMAP_v2.md` | 2293 | Same bytes as docs/ROADMAP.md |
| `docs/V11_DESIGN_NOTES.md` | 427 | The Filmroom v1.1 |
| `docs/V13_CINEMATIC_EDITORIAL.md` | 1932 | TacticTwin v1.3: Cinematic Editorial |
| `docs/V14_PERFORMANCE_AUDIT.md` | 2823 | TacticTwin 1.4 — performance audit |
| `docs/V15_LAYOUT_REPAIR.md` | 1103 | TacticTwin v1.5 — Responsive Layout and Image Art Direction |
| `docs/V17_HEADER_HERO_FIXES.md` | 560 | v1.7 — Header & Hero Layout Repair |
| `docs/V18_FULLBLEED_SIMULATION_UPDATE.md` | 2313 | TacticTwin v1.8 — Full-Bleed Filmroom & Scenario Playback |
| `docs/V191_IMAGE_FOOTER_HOTFIX.md` | 606 | v1.9.1 Image and Footer Hotfix |
| `docs/V19_RESPONSIVE_AUDIT.md` | 1184 | v1.9 responsive refinement |
| `docs/V2_RESEARCH_AND_VALIDATION.md` | 8233 | TacticTwin v0.2: Implementation and validation dossier |
| `docs/V3_USER_GUIDE.md` | 7643 | TacticTwin v0.3 — User Guide and Scientific Scope |
| `docs/V4_PERFORMANCE_GUIDE.md` | 6318 | TacticTwin 0.4 — Faster user interface and video analysis |
| `docs/V5_WEB_STUDIO_GUIDE.md` | 4973 | TacticTwin v0.5 — Football Intelligence Website |
| `docs/V6_PERFORMANCE_AUDIT.md` | 6377 | TacticTwin v0.6 — End-to-end performance audit |
| `docs/V7_UI_RESEARCH_AND_DECISIONS.md` | 6980 | TacticTwin v0.7 — Interface research and design review |
| `docs/V8_CINEMA_DESIGN.md` | 1992 | TacticTwin v0.8 — Cinema UI redesign |
| `docs/V9_DESIGN_NOTES.md` | 1878 | Director's Cut: rationale and implementation notes |
| `enable_cuda_windows.bat` | 1276 | Interactive optional CUDA wheel replacement |
| `examples/calibration_EXAMPLE.json` | 362 | description, pitch_length_m, pitch_width_m, image_points, pitch_points_m |
| `examples/class_map.json` | 30 | player, ball |
| `football_vision/__init__.py` | 51 | Football Vision package. |
| `football_vision/__main__.py` | 34 | Run the video CLI |
| `football_vision/core.py` | 10431 | Pure CV/analytics components; YOLO lives in pipeline.py. Detection, TeamClassifier, CameraMotion, PitchMapper, MovementStats, Possession, draw |
| `football_vision/pipeline.py` | 13491 | Video pipeline and command-line entrypoint. infer_class_map, unpack_results, analyze, make_parser, main |
| `football_vision/reader.py` | 2430 | Ordered bounded frame prefetcher: overlap OpenCV decode with model inference. VideoFrameReader |
| `football_vision/video_writer.py` | 6281 | Single-pass annotated H.264 encoder for browser playback, with OpenCV fallback. ffmpeg_binary, VideoSink, AsyncVideoSink |
| `input_videos/README.txt` | 48 | Place your own locally licensed match.mp4 here. |
| `launch_cinematic_windows.bat` | 208 | Alternative shortcut to the local launcher |
| `launch_web_windows.bat` | 41 | Forwarding alias for the primary launcher |
| `launch_windows.bat` | 640 | Primary local web launcher with dependency check |
| `pages/2_Research_Lab.py` | 11306 | Run: streamlit run app.py -- --states data/demo/states.jsonl get_frames |
| `pyproject.toml` | 1030 | Build metadata, package discovery, optional dependency groups, CLI and pytest configuration |
| `real_pipeline_windows.bat` | 805 | Import a local SkillCorner corpus and benchmark observed passes |
| `requirements-windows.txt` | 137 | Legacy optional app dependency instructions |
| `run_video_windows.bat` | 864 | Process the local match video using the Python CLI |
| `scripts/benchmark_async_encoding.py` | 3695 | Compare legacy and bounded encoder modes using REAL YOLO on the user's GPU. sha, run |
| `scripts/benchmark_video_speed.py` | 3326 | Optional on-device quality-vs-balanced benchmark; needs YOLO weights and actual video. main |
| `scripts/clone_upstreams.ps1` | 1046 | Optional upstream repository helper |
| `scripts/get_skillcorner_windows.ps1` | 892 | Optional SkillCorner data checkout |
| `scripts/profile_real_video.py` | 2793 | Measure actual on-device YOLO/ByteTrack and downstream stage timings. main |
| `setup_windows.bat` | 655 | Create a Python 3.11 virtual environment and install the web and vision package extras |
| `tactictwin/__init__.py` | 116 | TacticTwin v0.1 — research prototype. Do not interpret hypothetical outputs causally. |
| `tactictwin/__main__.py` | 29 | Run the research CLI |
| `tactictwin/advisor.py` | 4632 | Transparent decision support. No action is proven optimal from observational data. _why, recommendations, evidence_status |
| `tactictwin/baseline.py` | 2776 | Strong transparent supervised baseline: scaled logistic regression, grouped by match. make_model, lomo_evaluate, train_all, load_estimator |
| `tactictwin/choice.py` | 5413 | Multinomial conditional-logit pass *choice* baseline. choice_examples, _train, _predict_choice, choice_metrics, lomo_choices, fit_choice… |
| `tactictwin/cli.py` | 19466 | CLI for synthetic smoke tests, real-data ingestion, geometry and supervised research. _emit, _examples, main |
| `tactictwin/counterfactual.py` | 4254 | Editable state & what-if geometry with explicit noncausal assumptions. move_player, defender_response, compare_scenarios |
| `tactictwin/csv_adapter.py` | 1992 | Portable interchange adapter for external trackers (including after SoccerNet export). import_tracker_csv |
| `tactictwin/evaluation.py` | 1000 | Held-out-match evaluation. ECE bins are descriptive, not a confidence bound. expected_calibration_error, metrics |
| `tactictwin/events.py` | 6114 | Conservative SkillCorner Dynamic Events conversion. _pick, _canonical_id, extract_explicit_passes, save_passes_csv |
| `tactictwin/forecast.py` | 12133 | Multi-agent 2D trajectory forecasting: CV baseline + trainable graph/temporal residual. _groups, forecast_input, forecast_dataset… |
| `tactictwin/graph.py` | 8987 | Lightweight spatiotemporal graph attention model written with native PyTorch. graph_input, make_graph_dataset, _torch, make_graph_model… |
| `tactictwin/realdata.py` | 2927 | Build multi-match corpus from already-downloaded SkillCorner open-data files. discover_matches, import_corpus |
| `tactictwin/research.py` | 4814 | Research benchmarking: match-isolated OOF predictions, ablations, CI and plots. _base_estimator, oof_benchmark |
| `tactictwin/response.py` | 7800 | Observational attacker-&gt;defender co-movement model. _nearest_attack, _cv, _feats, response_dataset, _report, train_response, load_response… |
| `tactictwin/retrieval.py` | 2633 | Cross-match nearest-neighbour pass completion baseline and uncertainty diagnostics. lomo_neighbors, paired_cluster_bootstrap |
| `tactictwin/schema.py` | 3326 | Provider-neutral coordinates: metres, origin at centre, x toward right goal. Player, Frame, frame_to_dict, frame_from_dict, save_jsonl… |
| `tactictwin/simulate.py` | 5650 | Action-conditioned *assumption-based* multi-agent rollouts, not causal models. _travel, simulate_pass, scenario_ensemble |
| `tactictwin/skillcorner.py` | 6220 | SkillCorner open-data adapter. No player/ball observations are invented. find_match_files, _finite_num, _pitch_dimensions, _orientation… |
| `tactictwin/spatial.py` | 7798 | Transparent geometry-based baseline. Scores are heuristics, NOT calibrated frequencies. _distance_point_segment, attack_direction… |
| `tactictwin/supervision.py` | 3216 | Build one row per ACTUAL attempted pass; do not fabricate outcomes for alternatives. load_labels, build_examples, to_xy |
| `tactictwin/synthetic.py` | 2697 | Deterministic synthetic football-like states for smoke tests and UI demo ONLY. generate, write_demo |
| `tactictwin/validation.py` | 9486 | Honest observational evaluation; doesn't certify counterfactuals. evaluate_passes, evaluate_constant_velocity, evaluate_observed_pass_replays |
| `tactictwin/video_ui.py` | 8074 | Streamlit-independent local video import glue, testable without Streamlit or YOLO. probe_video, safe_video_extension, validate_calibration… |
| `tactictwin/vision_adapter.py` | 3048 | Bridge specifically for the earlier Football Vision YOLO project CSV. _coordinate, load_football_vision_csv |
| `tactictwin/visualize.py` | 2735 | Matplotlib tactical pitch and annotated passing options. pitch_figure, save_pitch |
| `tactictwin/world.py` | 4455 | Action-conditioned physically bounded scenario ensembles. _result_summary, ensemble_rollout, rollout_pitch_frame |
| `tests/test_choice.py` | 893 | choice_train_predict_and_lomo |
| `tests/test_fast.py` | 4989 | v0.4 performance improvements: accuracy-preserving default and fast options. Transfer, boxes_data_gpu_transfer_only_once… |
| `tests/test_learning.py` | 2078 | baseline_lomo, graph_input_only_past, graph_forward_and_short_training |
| `tests/test_tactictwin.py` | 6926 | small_frame, roundtrip, no_duplicate_ids, geometry_direction, options_features, invalid_pass, movement_envelope, response_and_comparison… |
| `tests/test_ui_startup.py` | 1116 | Smoke test that the upload landing page no longer builds the tactical tab. ui_upload_landing_is_lazy |
| `tests/test_v11_filmroom.py` | 1514 | mobile_hero_is_full_image_not_cropped_background, original_research_image_and_functional_paths, live_routes_and_assets |
| `tests/test_v13_cinematic_editorial.py` | 2792 | Cinematic artwork and data-driven tactical interaction smoke tests. all_cinematic_artworks_locally_bundled, editorial_copy_and_controls_present… |
| `tests/test_v14_performance.py` | 3785 | Regression tests for the v1.4 quality-preserving performance path. _Tensor, _Detector, tactical_snapshot_matches_independent_existing_model… |
| `tests/test_v15_responsive_layout.py` | 2083 | Regression checks for responsive layout repair (does not require Chromium). new_responsive_layer_is_last_and_has_all_breakpoints… |
| `tests/test_v17_header_hero.py` | 1595 | Targeted regression checks: header alignment and non-overlapping hero CTAs. brand_is_centered_and_dataset_removed_from_visible_nav… |
| `tests/test_v18_fullbleed.py` | 2008 | Targeted coverage of the v1.8 full-bleed visual redesign. full_bleed_and_vertical_no_gaps, requested_navigation_footer_and_steps… |
| `tests/test_v191_image_footer.py` | 1085 | feature_artwork_is_present_and_served, footer_left_aligned_in_final_stylesheet |
| `tests/test_v19_responsive.py` | 1234 | footer_only_heart_emoji, responsive_styles_are_last_and_cover_main_workspaces, new_css_served_and_core_api_retained |
| `tests/test_v2.py` | 8897 | Tests new components on synthetic fixtures, NOT real benchmark claims. make_skillcorner_fixture, real_explicit_labels_and_audit… |
| `tests/test_v3.py` | 7954 | v0.3 end-to-end tests: conservative validity, interactive backend, video mock. demo, recommendations_are_explained_and_ranked… |
| `tests/test_v6_performance.py` | 8176 | v0.6 quality-preserving optimizations; no wall-clock assertions (CI variance). FakeCapture, prefetch_uses_same_video_order_and_exact_limit… |
| `tests/test_v7_design.py` | 2154 | UI regression checks relying only on the Python standard library. unique_ids_and_four_working_sections, core_workflow_controls_still_exist… |
| `tests/test_v8_cinema.py` | 2545 | Cinematic redesign regression tests, keeping the existing football API untouched. media_navigation_and_original_core_routes… |
| `tests/test_v9_directors_cut.py` | 2297 | Director's Cut: visual layer, assets and API compatibility checks. cinematic_assets_are_real_local_files, new_interface_preserves_backend_hooks… |
| `tests/test_video.py` | 3531 | foot_and_possession, homography, jersey_clustering, camera_initialization, class_map, FakeTensor, MockYOLO, end_to_end |
| `tests/test_web.py` | 6703 | Website/API regression tests. Actual CUDA/Ultralytics inference requires user's hardware. client, frontend_is_self_contained, demo_dataset_api… |
| `upgrade_cinema_windows.bat` | 562 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_design_windows.bat` | 745 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_directors_cut_windows.bat` | 1106 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_fast_windows.bat` | 745 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_filmroom_windows.bat` | 239 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_performance_windows.bat` | 662 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_to_web_windows.bat` | 434 | Prior upgrade script, archived as text in 2.0 |
| `upgrade_windows.bat` | 403 | Prior upgrade script, archived as text in 2.0 |
| `webapp/__init__.py` | 72 | TacticTwin local-first web studio. No Streamlit or Node required. |
| `webapp/indexed_frames.py` | 2177 | Lazy access to large tracking JSONL files for the local web viewer. IndexedFrames |
| `webapp/launcher.py` | 1005 | Windows-friendly entrypoint: starts a local-only web app on a free port. choose_port, main |
| `webapp/server.py` | 20343 | FastAPI facade over unchanged TacticTwin video and tactical engines. _safe_job, _job, _change_job, _frames, _snapshot, index, health… |
| `webapp/static/app.js` | 35991 | Classic routing, jobs, SVG rendering, motion playback and keyboard controls |
| `webapp/static/cinema.css` | 24281 | 221 top-level rules, 12 important overrides |
| `webapp/static/directors-cut.css` | 22466 | 166 top-level rules, 12 important overrides |
| `webapp/static/editorial.css` | 12969 | 99 top-level rules, 20 important overrides |
| `webapp/static/filmroom.css` | 16038 | 97 top-level rules, 13 important overrides |
| `webapp/static/filmroom_fx.js` | 3099 | Pointer and scroll depth, reveal observer |
| `webapp/static/header-hero-fixes.css` | 5605 | 24 top-level rules, 30 important overrides |
| `webapp/static/index.html` | 27703 | Classic four-section site with upload, tactical board and playback controls |
| `webapp/static/layout-fixes.css` | 16644 | 78 top-level rules, 32 important overrides |
| `webapp/static/styles.css` | 30137 | 275 top-level rules, 4 important overrides |
| `webapp/static/v18-full-bleed.css` | 9433 | 59 top-level rules, 50 important overrides |
| `webapp/static/v19-responsive.css` | 7826 | 65 top-level rules, 3 important overrides |
| `webapp/static/visuals/cover_futures.svg` | 1435 | SVG 0 0 900 500 |
| `webapp/static/visuals/cover_futures.webp` | 326042 | 1672 × 941 |
| `webapp/static/visuals/cover_tactics.svg` | 1619 | SVG 0 0 900 500 |
| `webapp/static/visuals/cover_tactics.webp` | 232244 | 1672 × 941 |
| `webapp/static/visuals/cover_tracking.svg` | 1578 | SVG 0 0 900 500 |
| `webapp/static/visuals/cover_tracking.webp` | 241026 | 1672 × 941 |
| `webapp/static/visuals/filmroom_vertical.webp` | 102224 | 800 × 1080 |
| `webapp/static/visuals/hero_match.svg` | 3961 | SVG 0 0 1600 770 |
| `webapp/static/visuals/hero_night.webp` | 100160 | 1814 × 867 |
| `webapp/static/visuals/pitch_grass.webp` | 61152 | 1200 × 760 |
| `webapp/static/visuals/sample_pitch.webp` | 243192 | 1672 × 941 |
| `webapp/static/visuals/scene_match.webp` | 213880 | 1672 × 941 |
| `webapp/static/visuals/scene_stadium.webp` | 210090 | 1672 × 941 |
