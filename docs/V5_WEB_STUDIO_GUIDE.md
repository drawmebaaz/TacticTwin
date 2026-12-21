# TacticTwin v0.5 — Football Intelligence Website

TacticTwin now includes a **standalone local website** rather than relying on Streamlit. It uses FastAPI + plain HTML/CSS/JS, with the same Python football video and tactical engines. **No Node, npm, React CDN or internet connection is needed to display the interface.** The first YOLO weight download can require internet; installed weights can be reused.

## Windows — upgrading an existing working project

1. Close the previous Streamlit window (`Ctrl+C` in its PowerShell terminal).
2. Extract `TacticTwin_v0.5_Web_Upgrade_From_v0.3_or_v0.4.zip` **into your existing `TacticTwin_v0.3` or `TacticTwin_v0.4` folder**, choose *Replace* for conflicting files. Your `.venv`, input videos and existing results remain in place. Extract into the folder that contains `app.py` and `.venv`, **not a new nested directory**.
3. Run in PowerShell:

   ```powershell
   .\upgrade_to_web_windows.bat
   .\launch_windows.bat
   ```

   The launcher automatically finds the first free port 8501–8510 and opens the correct address, such as `http://127.0.0.1:8501`.

If you instead use the complete ZIP, extract it into a new folder and run `setup_windows.bat` (Python **3.11**), then `launch_windows.bat`. When applying the patch to an existing CUDA-enabled environment, keep its `.venv` **in the same original folder**: do not copy the virtual environment to a different directory or reinstall PyTorch unnecessarily.

## End-user workflow

- **Overview:** start an analysis or immediately explore the sample match.
- **Video analysis:** drag-and-drop MP4/MOV/AVI/MKV, choose a preset and frame limit, monitor progress, watch the annotated output, download video and CSV.
- **Tactical board:** choose a sample or calibrated tracking dataset, scrub frames, override the current ball carrier if ball tracking is missing, click a teammate for pass options. Use *Explore alternative futures* to sample defensive reactions and *Try a different run* to compare moving a player.
- **Getting started:** definitions, capabilities and scientific limitations.

## Performance

The web interface avoids Streamlit's page-wide reruns and imports no vision models until analysis is requested. Video jobs run on a background worker and report progress to the interface. YOLO weights are cached in process memory between sequential analyses, and exact completed jobs are cached across app restarts in `outputs/web_runs/`. Background analysis uses at most one GPU-intensive task at a time to reduce memory pressure on a laptop RTX 4050.

The **Quality** preset preserves YOLO 640px, full-frame inference and FP32; **Balanced** keeps 640px/full frames while using faster optical flow and GPU FP16, which may lead to minor numeric differences; **Fast preview** uses YOLO 512px and can miss small objects. Quality is the default to preserve the original processing method. The interface alone cannot accelerate the neural network: verify CUDA with `check_gpu_windows.bat`, and install a CUDA-enabled PyTorch build using `enable_cuda_windows.bat` if necessary.

For a first video, start with 120–240 frames. First model download may be slower and needs network access; processing all footage on CPU can still be slow. H.264 FFmpeg encoding is attempted in one pass, avoiding a redundant post-processing transcode.

## Calibration & boundaries

Uncalibrated pixel boxes are **not pitch metres**. To unlock tactical analysis from uploaded video, supply verified pitch-landmark coordinates in a JSON file containing `image_points` and `pitch_points_m`, on a **fixed camera**. Points must be the same physical landmarks, and pitch coordinates are centred on a 105 x 68 metre field. See `docs/PITCH_CALIBRATION.md`. Tracking IDs and jersey-team clusters may be wrong; make sure team assignments and ball carrier are correct.

The recommended passes are geometry-derived *heuristics*, not proven optimal tactics; pass completion values are not calibrated probabilities. Simulated alternative futures vary assumptions about player/ball movement. They are **not verified predictions of unchosen real-world outcomes**. The software exposes warnings instead of pretending otherwise.

## Development / tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn webapp.server:app --host 127.0.0.1 --port 8501
```

`/api/docs` documents the local API. The server binds only to `127.0.0.1`. Uploaded videos and outputs stay locally under `outputs/web_runs/`. There is a 600 MB video cap and 40 MB JSONL upload cap. The UI loads at most 3500 tracking frames; full match training/evaluation still uses the CLI.

**What was verified locally:** unchanged Python regression suite, new API and scenario tests, mocked video upload end-to-end, and static web UI visual render. **Not verified:** actual live RTX 4050 processing, real-match tactical prediction accuracy, or a complete Windows browser session on the user's hardware.
