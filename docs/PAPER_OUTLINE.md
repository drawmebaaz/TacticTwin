# Possible research paper — pre-registration outline

**Provisional title:** Causal-time Graph Models for Evaluating Football Passing Decisions Under Incomplete Broadcast Tracking

*This is a research proposal, not a completed paper.*

## RQ1 — Do graph temporal features help held-out *attempted-pass* completion?
Use held-out match, and ideally league, splits. Metrics: logloss, Brier, AUC, ECE and calibration charts. Compare class prior, geometry-only, no-defender logistic, full spatial logistic, kNN similar moments, static GNN, temporal graph GNN; bootstrap matched deltas clustered by match. Negative results matter.

## RQ2 — How accurately do we forecast multi-agent positions?
Train social graph forecaster against constant velocity. Report separate 0.5, 1, 2 second horizons; Euclidean displacement MAE at fixed horizon (and ADE/FDE only for *multistep trajectories*). Separate visible and extrapolated states. Do not use future positions in model inputs.

## RQ3 — Does a conditional opponent-response model explain observed defender innovations?
Condition on **observed future attacker movement**, explicitly distinguishing this from t-only forecasting. Compare to CV, permutation-placebo attacker innovation, and shape-matched heuristics on heldout matches. Learned co-movement is observational and does not identify the effect of interventions.

## RQ4 — Can tactical actions be scored more reliably?
Do not claim unchosen counterfactual passes are ground-truth scored. Do model uncertainty, policy sensitivity, OOD detection; use expert-designed case studies, held-out play windows, or natural experiments. Distinguish pass selection, pass completion, possession value, and intervention policies.

## Methodology checklist

- Report provider/version IDs, licensing, number of matches and actual pass-label coverage.
- Pre-release features at least 0.2 seconds earlier; inspect event-frame timing using raw video.
- Fit normalization and hyperparameters strictly on train/validation matches; untouched test match.
- Across-model comparisons use the same qualifying event rows and bootstrap match-level clusters.
- Avoid interpreting observational correlations as caused by a counterfactual.
- Publish failures (e.g. physics probability model calibration) alongside successes.
- Try at least two independent providers/competitions if claiming generality.
