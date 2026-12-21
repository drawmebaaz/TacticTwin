# Repository investigation — 15 December 2026

This is a review of official GitHub READMEs, configuration files, selected source modules (pitch-control and passing-lane implementations), a model JSON file, metadata and technical report/model cards, **not a byte-for-byte audit of all upstream source files**. The machine used to build this ZIP has no outbound GitHub access. You can clone upstream repos using `scripts/clone_upstreams.ps1`.

## 1. SoccerNet/sn-gamestate
- https://github.com/SoccerNet/sn-gamestate
- GPL-3.0 licensed; based on TrackLab. Benchmark with 200 clips; release includes calibration, tracking, athlete role/team/number identification, mini-map visualization and GS-HOTA metric (evaluation on position *and* identities). Latest documented dataset version 1.3. The upstream `pyproject.toml` constrains Python >=3.9,<3.10, older Torch/MMDet/TrackLab dependency versions.
- Strongest reuse: its original upstream pipeline for independent video -> calibrated pitch states. **No SoccerNet source code or weights bundled**; license and dependency isolation are deliberate. Reproduce GSR in upstream's own environment, export player identities/pitch coordinates into `data/standardized_tracker_columns.csv` format, then TacticTwin `import-tracker-csv`.
- Upstream outputs are **not** automatically parsed natively; exporter mapping depends on TrackLab output format and the exact upstream version.

## 2. SkillCorner/opendata
- https://github.com/SkillCorner/opendata
- MIT license. README documents 10 FPS tracking as `{id}_tracking_extrapolated.jsonl`, metadata `{id}_match.json`, dynamic event CSV, phases CSV and a top-level match index. At time of review, metadata index listed more than 10 matches; advertised number in top-level README not necessarily the current file count.
- Data coordinates in *metres*, origin at pitch centre. `player_data`: `player_id`, `x`, `y`, `is_detected`. Frame: `frame`, `period`, `ball_data`, `possession`, `player_data`. Off-camera extrapolations have `is_detected=false`. Source acknowledges player-ID errors and recommends smoothing velocities.
- TacticTwin **implements native loader** plus identity mapping from metadata, missing-position handling, provenance and causal prior-frame velocity estimates. Git LFS tracking blobs are not redistributed. Use `git lfs pull` to download them.
- This adaptation is checked against the documented field schema and local fixture-based tests; a real 100 MB SkillCorner LFS match was not downloaded here. **No provider-level integration test has been completed against real match bytes.**

## 3. co-rtex/the-invisible-game
- https://github.com/co-rtex/the-invisible-game
- MIT license. Released FootyMind v1.0 Nov 15 2026 (per repo). Includes real data ingestion (3 Metrica, 20 SkillCorner matches), pitch control & passing lanes, calibrated logistic passing-option models, what-if edits and opponent responses, React/FastAPI demo, spatial and temporal model evaluation, negative-results reporting.
- Its technical report reports spatial tracking context reduces held-out attempted-pass log loss vs event-only model, on both providers, while simple pitch-control probability is miscalibrated, Defender Shadow doesn't outperform naive baselines, and off-ball run attribution is sensitive to counterfactual assumptions.
- The repo recommends reading features before the action: 0.2 seconds before release for SkillCorner tracking, as release frames sometimes reveal the kick.
- TacticTwin independently implements a geometry baseline, a fitted logistic baseline, transparent scenario edits, leave-one-match-out protocol, and an original native-PyTorch temporal graph network. **It does not claim to reimplement every FootyMind research experiment or import its pretrained model files.** The repository remains available separately for rigorous baseline reproduction.

## Licensing and credit
No third-party code, weights, tracking files, or proprietary data redistributed in this ZIP. All upstream repository names/links and licenses acknowledged. A project's GitHub code license may not cover all media/data/weights, so inspect upstream terms separately.

## Sources (canonical)
- SoccerNet README: https://github.com/SoccerNet/sn-gamestate/blob/main/README.md
- SoccerNet pyproject: https://github.com/SoccerNet/sn-gamestate/blob/main/pyproject.toml
- SkillCorner README: https://github.com/SkillCorner/opendata/blob/master/README.md
- SkillCorner metadata sample: https://raw.githubusercontent.com/SkillCorner/opendata/master/data/matches/1925299/1925299_match.json
- FootyMind README: https://github.com/co-rtex/the-invisible-game/blob/main/README.md
- FootyMind technical report: https://github.com/co-rtex/the-invisible-game/blob/main/docs/RESEARCH_REPORT.md
- FootyMind model cards: https://github.com/co-rtex/the-invisible-game/blob/main/docs/MODEL_CARDS.md

- FootyMind model JSON example: https://raw.githubusercontent.com/co-rtex/the-invisible-game/main/src/footymind/spatial/option_model_v2_skillcorner.json
- FootyMind published lane source: https://raw.githubusercontent.com/co-rtex/the-invisible-game/main/src/footymind/spatial/lanes.py
- SoccerNet default pipeline config: https://raw.githubusercontent.com/SoccerNet/sn-gamestate/main/sn_gamestate/configs/soccernet.yaml
