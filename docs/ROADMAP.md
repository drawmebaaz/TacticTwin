# Staged implementation plan

| Part | Deliverable | Status in ZIP |
|---|---|---|
| 0 | Understand three upstream repositories + contracts, licenses, failure modes | READMEs/technical reports reviewed; detailed upstream code audit pending |
| 1 | Canonical pitch schema, SkillCorner loader, generic tracker CSV bridge | Implemented, fixture-tested |
| 2 | Spatial analytics, team-controlled pass options, pressure, geometry xT proxy | Implemented, heuristic; no calibration claim |
| 3 | Supervised attempted-pass baseline and observed receiver-choice model with per-match held-out metrics | Implemented for user-supplied verified labels; real labels unavailable here |
| 4 | Spatiotemporal graph-attention + GRU, PyTorch CUDA-ready training | Implemented and smoke-tested, not trained on real matches |
| 5 | Transparent what-if kinematics and simplistic defender response policies | Implemented, non-causal/unvalidated policies |
| 6 | Interactive Streamlit tactical pitch and alternatives viewer | Implemented, not browser-tested here (Streamlit unavailable) |
| 7 | Native SoccerNet/TrackLab adapters, automatic calibration, jersey tracking | Not implemented; separated upstream scripts and CSV interchange available |
| 8 | Reliable synchronized events and real data training/evaluation | Not completed; requires downloading + validating event annotations |
| 9 | True trajectory world-model (future states, ball physics, uncertainty) | Not implemented |
| 10 | Tested causal-style response policies, domain shift, publication-level study | Not implemented |

**Definition of 'baseline complete' here:** runnable analytical pipeline on synthetic records; importer written for real SkillCorner schema; CSV bridge for video output; evaluation/training code exists. **Not** the union of all third-party source code, trained weights, or any empirical real-match claim.


## v0.2 implementation note
Event subset conversion, full multi-match ingestion, kNN LOMO, logistic feature ablations/bootstrapping, observed-movement graph forecaster, conservative action rollouts, conditional observational defender regression and interactive previews are now implemented. They are **not** validated on real data in this distributed package. See `V2_RESEARCH_AND_VALIDATION.md` for precise boundaries.
