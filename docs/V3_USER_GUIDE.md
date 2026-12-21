# TacticTwin v0.3 — User Guide and Scientific Scope

## What actually works

1. **Direct football video upload.** An MP4, MOV, AVI, MKV or M4V file is saved locally into `outputs/user_runs/<random-id>/` and decoded with OpenCV. You can inspect its first frame with a pixel-coordinate grid.
2. **YOLO player/ball detection and ByteTrack tracking.** From the Upload tab, run a built-in `yolo11n.pt` / `yolo11s.pt` checkpoint (first use may download weights) or a local custom checkpoint. Output is an annotated video, per-frame tracking CSV, JSON summary, and potentially an H.264 browser MP4 if local FFmpeg is available.
3. **Pitch-metre tactical analysis IF calibrated.** The optional image-to-pitch homography works for footage with a fixed camera. Provide at least 4 matched image/pitch points and verify home/away jersey cluster assignments and home attacking direction. For uncalibrated footage the app **does not** fabricate metre coordinates, xT values or tactical recommendations. Moving broadcasts require tracking/calibration per frame and are not currently reconstructed automatically by v0.3.
4. **Tactical decision advisor.** Rank candidate passes with a transparent spatial heuristic and an assumed turnover penalty. Explain lane clearance, receiver pressure, forward advancement and xT proxy. Optional trusted externally-trained `.joblib` completion scores supported. **None of these recommendations is proven optimal.**
5. **What-if and alternative futures.** Edit player locations under physically bounded conditions; simulate attempted passes under different policies (static, cover lane, press carrier). Draw an ensemble across assumed ball-speed, defender speed, reaction delay and interception radius. Inspect per-frame positions and download JSON scenarios. **The fraction of scripted successful rollouts is not a calibrated probability.**
6. **Observed-data evaluation.** Real-match evaluation checks for multiple independent matches and explicit pass labels. There are three distinct checks: real attempted-pass scoring, constant-velocity real player movement, and observed-pass replay of defender positions. NONE proves the outcome for an unattempted alternative pass.
7. The **Research Lab** page retains the original v0.2 graph, GRU, logistic, SkillCorner and scientific controls.

## Run on Windows 10/11 (RTX 4050)

**Clean install** (Python 3.11 and Python launcher installed):

```powershell
cd "$env:USERPROFILE\Downloads\TacticTwin_v0.3"
.\setup_windows.bat
.\launch_windows.bat
```

**Update in-place without losing `.venv`** (if you already run v0.2):

1. Download the smaller v0.3 PATCH ZIP, and extract its contents **directly into** the current `TacticTwin_v0.2` project folder, replacing files when asked. The ZIP's `app.py` and `tactictwin/` folder must end up in the same folder as your existing `.venv`.
2. Run:

```powershell
cd "$env:USERPROFILE\Downloads\TacticTwin_v0.2"
.\upgrade_windows.bat
.\launch_windows.bat
```

The old `demo_windows.bat` now also skips tests when launching. The scripts use `python -m streamlit run app.py` and run no model-training jobs at startup.

If the video analyzer fails due to CUDA setup, choose **CPU** in the UI. To accelerate inference, install the NVIDIA-compatible CUDA version of PyTorch following https://pytorch.org/get-started/locally/ and verify `.venv\Scripts\python.exe -c "import torch; print(torch.cuda.is_available())"` prints `True`.

## Typical UI use

### Simple upload with no calibration

1. Open **Upload & analyze video**.
2. Choose a short match clip and press **Prepare video**.
3. Choose `yolo11n.pt`, `auto` device and 120–240 frames.
4. Leave *fixed-camera pitch analytics* unchecked, select **Run YOLO analysis locally**.
5. Watch/download annotated video and CSV.
6. To get tactical recommendations in pitch metres, obtain proper pitch calibration (see below) or import existing SoccerNet/SkillCorner calibrated tracking.

### Calibrated pitch-analysis upload

1. Use video from a **static, fixed viewpoint** with **4 known pitch landmarks visible**. See `docs/PITCH_CALIBRATION.md`.
2. Prepare video; use the pixel grid to find exact corresponding image landmarks.
3. Enable pitch-metre analytics and enter 4+ *real* landmark pairs, or upload calibration JSON. Do not accept the illustrative input default values unchanged.
4. Check jersey cluster mapping and attacking direction **manually**. For the demo automatic jersey clustering may be approximate.
5. Confirm the landmark/identifier assignments and run detection.
6. Switch the left sidebar to `Processed uploaded video`, select a frame and inspect passing recommendations. Where the ball or carrier was missed, manually select the current carrier in **Correct missing/wrong possession**.

### Explore a synthetic demonstration

Start in **Tactical studio** with `Synthetic demo`. Select an index with known possession, compare pass rankings, move a winger in the counterfactual section and generate 40+ scenario rollouts. This is **not football evidence**: it tests UI mechanics and scenario code.

## Scientific limitations / ethics of claims

- A generic YOLO person model may incorrectly include fans, coaches or referees. The COCO sports-ball class may frequently miss a small football.
- ByteTrack IDs can switch across occlusions or scene cuts; jersey clustering produces arbitrary team labels until a user verifies them.
- Manual perspective transformation of a single video frame is NOT valid across camera panning, zooming or scene cuts. Real metres and player movement metrics then become invalid.
- The pass score is an uncalibrated geometric heuristic unless a trained model has been independently tested on multiple held-out real matches. Even a calibrated completion probability on observed passes does not prove the *best* tactical choice.
- The xT function is a transparent spatial proxy, not an xG model trained on goals or a causal effect estimate.
- Physical ensembles draw from programmer-chosen parameter ranges. Their quantiles and outcome frequencies describe model sensitivity, not genuine prediction intervals.
- A model predicting defender movement on actual observed passes may still perform poorly under interventions (different passes, different roles, different opponents). Claims about counterfactual realism require additional randomized/natural-experiment or calibrated off-policy evidence and expert auditing.

## Troubleshooting

**Streamlit stalls at startup:** run `launch_windows.bat`. It does not run tests, training, or model download on startup.

**No suitable Python runtime found:** install Python 3.11 and use `py -3.11 --version` to check.

**YOLO import error:** run `upgrade_windows.bat` or `pip install -e ".[app,vision]"` in the venv.

**CUDA unavailable:** select CPU; CUDA-enabled PyTorch must be installed separately and verified.

**Video decoder error:** convert your input into ordinary H.264 MP4; OpenCV cannot decode every codec.

**No team or ball possession:** generic COCO detectors do not have a referee classifier and small-ball recall may be low. Use shorter/high-definition footage, custom trained weights, or the manual correction controls.

**No tactical options from uploaded video:** you need physically calibrated pitch metres and both teams plus an identifiable ball carrier. Uncalibrated video offers overlays and tracking only.

**Browser won't show annotated MP4:** download the file; install `imageio-ffmpeg` to allow H.264 transcode where supported.

**File storage:** uploaded videos and model outputs are local to `outputs/user_runs/`. You can delete old run folders after downloading reports.
