# TacticTwin v0.2: Implementation and validation dossier

## Implemented stages

| Stage | Implemented artifact | Validation | What it does NOT establish |
|---|---|---|---|
| Real match reconstruction | SkillCorner `import-corpus`, tracker/vision adapters | Synthetic SkillCorner schema fixture | Native SoccerNet TrackLab inference and camera calibration on real footage |
| Basic video frontend | Optional `process-video`: YOLO + ByteTrack, CV2 annotations, homography to pitch-state bridge | Mock YOLO on synthetic MP4 and source modules | Actual RTX 4050/real-football YOLO accuracy, referee class, moving-camera calibration |
| Verified-looking event extraction | `events.py`: *explicit* `line_breaking_pass` subset | Fixture aligns 10 Hz frames to start_frame - 2, checks observed ball and passer proximity | Does not parse every pass; cannot prove start_frame is the physical kick time without video auditing |
| Spatial analytics | 22 causal-pre-release spatial features + possession/expected-threat proxies | Deterministic unit tests | xT is a hand-designed proxy, not empirically fitted on goals |
| Pass choice | Conditional multinomial logit | Synthetic examples + match holdout | Chosen option need not be optimal |
| Completion | Scaled logistic and temporal GNN | Synthetic input training + match holdout | No real-match accuracy established in distributed artifact |
| Cross-match analogues | kNN LOMO | Synthetic examples | Observational examples cannot identify outcomes of unchosen actions |
| Publication-ready benchmark scaffold | `research.py`: geometrical/full/no-defender ablations, match bootstrap, calibration plot, out-of-fold CSV | Synthetic smoke test; output schema checks | No real-data confidence interval measured here |
| Future movement | `forecast.py`: social graph attention + GRU residual against constant-velocity baseline | Synthetic held-out match forward/backprop/serialization test | No demonstrated advantage over CV on real matches |
| Observational defender co-movement | `response.py`: ridge of defender innovation conditioned on observed attacker innovation | Synthetic match-holdout test + permutation placebo | Not deployable as a t-only forecast: evaluation supplies **future attacker movement**; not causal |
| Action what-if | `simulate.py`: ball and player rollout with response rules and varied speed/reaction assumptions | Deterministic scenario tests | The sensitivity fraction is **NOT** a calibrated pass-success probability |
| Interactive app | Streamlit scenario editing, pass rollout, forecast overlay, conditioned defender response | Syntax and core library tests; no browser E2E here | Full-rate multi-match history: app downsamples for preview |

## Exact real-data workflow (Windows)

1. Install Python 3.11, Git and Git LFS, and a compatible PyTorch build if training neural models.
2. Run `setup_windows.bat`.
3. Run `powershell -ExecutionPolicy Bypass -File scripts/get_skillcorner_windows.ps1` (network required). Data is not redistributed.
4. Run `python -m tactictwin import-corpus --root upstream/opendata --out data/skillcorner_corpus --strict`. This processes local matches at 10 Hz. Missing tracking Git LFS blobs cause errors.
5. Inspect `data/skillcorner_corpus/import_report.json`, especially event counts, alignment skips, and ball-distance failures. Check raw match footage for a sample of *event start_frame* values. Fix provider-specific timing if necessary **before** use as ground truth.
6. Run `python -m tactictwin benchmark --states data/skillcorner_corpus/states.jsonl --labels data/skillcorner_corpus/explicit_line_breaking_passes.csv --out outputs/real_benchmark`.
7. For trajectory work, use `train-forecast --states ... --test-match MATCH --horizon 1 --epochs 15` and compare learned vs constant-velocity errors; holdout match must be present and absent from training.
8. For observational defender response, use `train-response --states ... --test-match MATCH --horizon 1`, examine matched CV/placebo baselines, and describe conditioning as *future attacker movement supplied*, not a one-step-ahead forecast.
9. Open app with `streamlit run app.py -- --states data/skillcorner_corpus/states.jsonl`; it samples preview states for efficiency. Neural temporal training MUST use the original full-rate JSONL, not the downsampled viewer representation.

## Dataset and scientific caveats

- SkillCorner open data are *broadcast* tracking: extrapolations are preserved as `observed=False` and provenance `estimated`.
- Provider event schema includes off-ball, line-breaking-pass, on-ball-engagement and player-possession rows. The converter intentionally extracts ONLY line-breaking-pass rows with explicit outcome and receiver. Treating this as the whole distribution of attempted passes is selection bias.
- Event `start_frame` is *assumed* release time for the explicit subset. The converter rejects missing pre-release tracked state, unobserved ball and ball more than 5 m from passer. This is a plausibility gate, not hand verification of release timing.
- Missing metadata or unknown team assignment must not be invented; check the actual SkillCorner version and field mappings before publishing.
- Leave-one-match-out does not guarantee cross-league generalization. Report matches, sample counts, missingness, event subset, splits and how tuning was done.
- Spatial error under interventions does NOT prove the real physical outcome would follow the same trajectory. No randomized treatment data are provided. OOD state edits may invalidate learned predictions.
- Real-world speed requires pitch-calibrated trajectories, not uncalibrated YOLO image pixels.
- The GNN completion model evaluates attempted actions with observed receiver labels, which could be unavailable at inference time. Compare the distinct pass-choice baseline.

## Work still requiring evidence or additional inputs

1. **Actual upstream data transfer and real hardware GPU run:** This execution environment cannot reach GitHub via the command line; generated ZIP contains code and synthetic examples, not Git LFS match blobs. Download on your networked laptop and rerun.
2. **Full video-to-pitch end-to-end:** SoccerNet sn-gamestate's GPL TrackLab stack must be run in its own environment with model weights and pretrained video calibration. The provided adapter accepts exported pitch-coordinate CSV but does not reproduce that stack automatically. The optional `process-video` module implements a simpler YOLO/ByteTrack frontend, not SoccerNet GSR.
3. **All-pass outcome ground truth:** The subset from SkillCorner's dynamic events cannot evaluate the general pass population. Obtain synchronized complete pass annotations (with failed passes and intended receiver) and audit timing to train an unrestricted outcome model.
4. **Counterfactual world-model validation:** The kinematic and co-movement modules are functional, but not experimentally validated interventions. To claim a tactical benefit, design new evaluations with expert feedback, natural experiments, explicit uncertainty calibration and opponent-policy placebo comparisons.
5. **Fair model selection:** Current scaffold fits the neural model once per specified held-out match and computes ablations for logistic. For a paper, reserve separate validation matches for hyperparameters; rerun and publish every holdout split, confidence interval and negative result.
6. **Deployable UI validation:** Browser-level integration testing and performance profiling on actual RTX 4050 not executed in this environment.

## Sources and licensing

- SoccerNet GSR: https://github.com/SoccerNet/sn-gamestate (GPL-3.0; not bundled)
- SkillCorner open data: https://github.com/SkillCorner/opendata (MIT repository; attribution requested, data stays upstream)
- The Invisible Game: https://github.com/co-rtex/the-invisible-game (MIT code; alternative project, not copied wholesale)
- Official SkillCorner README: https://raw.githubusercontent.com/SkillCorner/opendata/master/README.md

The project reuses concepts and public data-format descriptions, not third-party proprietary model weights or copied large upstream implementations. Synthetic labels/models are never represented as empirical football results.
