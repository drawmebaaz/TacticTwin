# TacticTwin 0.4 — Faster user interface and video analysis

## Upgrade from your existing v0.3/v0.2 install on Windows

1. Close Streamlit in PowerShell with **Ctrl+C**.
2. Extract the **v0.4 patch ZIP** into the same project directory that contains `app.py` and `.venv`. Confirm file replacement. Do **not** overwrite or delete `.venv`.
3. Run in PowerShell, from that directory:

```powershell
.\upgrade_fast_windows.bat
.\check_gpu_windows.bat
.\launch_windows.bat
```

4. If `CUDA enabled: False` in the GPU report, your RTX 4050 is **not** being used by PyTorch. Optionally run `./enable_cuda_windows.bat` (on PowerShell use `.\enable_cuda_windows.bat`) to install official CUDA 12.8 PyTorch wheels. It **changes PyTorch packages in your venv**, so review the prompt, NVIDIA driver, and current compatibility first. You may instead use the [official install selector](https://pytorch.org/get-started/locally/). Close and relaunch Streamlit after changing PyTorch.
5. Go to **Upload & analyze video**. Use `yolo11n.pt`, **Device: auto**, **120 frames**, and **Balanced** on a working CUDA laptop. Use **Quality** for closest parity with the original.

The optimized launcher does not run tests, and disables the Streamlit file watcher. Restart the app if you change its Python files.

## What has improved

* **Lazy page navigation.** The app now runs only the selected page. Previously `st.tabs` executed all tabs during every UI rerun, including Matplotlib pitch figures even when viewing video upload.
* **One YOLO model per Streamlit session.** The detector weights stay resident across repeated analyses. The tracking state is reset between different videos.
* **CUDA visibility.** The UI shows whether PyTorch detects your NVIDIA GPU instead of silently falling back to CPU. `check_gpu_windows.bat` and optional `enable_cuda_windows.bat` help with this.
* **A single GPU-to-CPU bounding-box transfer.** When a genuine Ultralytics `Boxes.data` tensor is available, coordinates, IDs, classes and confidences are read together, avoiding several CUDA sync points per frame.
* **Detection class selection.** Only relevant player, ball and referee categories are passed into YOLO tracking. This can speed CPU-side postprocessing and prevent unrelated classes occupying the tracker, but it *can change tracking IDs* in real scenes.
* **Single-pass browser H.264.** If imageio-ffmpeg or FFmpeg with libx264 is installed, each annotated frame is encoded to browser-compatible H.264 on the fly, removing the previous full-video conversion stage. If unavailable, fall back to OpenCV MP4 and the existing converter.
* **Content-addressed upload reuse and analysis cache.** Re-uploading identical bytes (and revisiting matching analysis settings) reuses files/results, even across app restarts. Change settings or untick reuse to reprocess.
* **Cached pitch renders.** The common tactical pitch PNG is cached, rather than being recreated on every unrelated UI rerun.
* **Faster optical flow is optional.** Half-sized input for camera motion can save CPU cycles. It can make camera-motion and movement statistics differ slightly; full-resolution flow remains available.

## Quality / speed modes

| Mode | YOLO input | Frames | Compute | Motion estimation | Comments |
| --- | --- | --- | --- | --- | --- |
| **Quality** | 640px | Every | FP32 | Full-size, every frame | Closest to prior version. Annotated H.264 compression may change pixels visually, but tracker inference stays FP32 and 640. |
| **Balanced** | 640px | Every | FP16 if CUDA | Half-size optical flow, every frame | Similar detection resolution; *not bitwise identical* owing to FP16 and motion approximation. |
| **Fast preview** | 512px | Every | FP16 if CUDA | Half-size optical flow every second frame | Faster but small-ball/player detection and movement statistics may suffer. |

**No profile promises identical actual YOLO detections.** Check a real held-out annotated clip and compare false positives, missed balls, identity switches and pitch metrics. The default 640px COCO model is not football-specialized and no algorithmic speed-up fixes its detection limits.

## Performance verification

In this build environment a **mock YOLO** processed a 120-frame, 640x360 test clip:

- v0.3: **1.90 s** (processing + H.264 conversion).
- v0.4 Quality: **1.55 s** (processing + single-pass H.264).
- All **600 tracking CSV rows were identical** in this local mock test.

That is an approximate **18% wall-time reduction** on this artificial benchmark. It excludes actual neural inference, model downloads and real CUDA/RTX 4050 behavior. It is **not** a speed claim for your hardware.

To measure your own NVIDIA inference and compare Quality with Balanced using real weights:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_video_speed.py --source input_videos\match.mp4 --max-frames 120 --device auto
```

The script writes `outputs/performance_benchmark/report.json`, two annotated videos and per-frame tracking tables. Compare their output quality visually before choosing a faster mode.

## If it still feels slow

- Check `CUDA enabled: True` using `check_gpu_windows.bat` before attempting a long real YOLO run. Having an RTX 4050 is not enough if you installed CPU-only PyTorch.
- Begin with **120 frames** and `yolo11n.pt` so you can inspect output quality. Larger YOLO models or frame counts naturally take longer.
- On real 720p clips, GPU inference, optical flow, video decoding and video encoding can each limit throughput. The app displays wall time, effective fps, and processing stage times (inference/camera/drawing/writer) to guide optimization.
- For model/download initialization, the first run can be slower than subsequent runs.
- If uploading the same video, leave **Reuse completed analysis** checked.
- If your notebook browser does not play H.264, download the MP4 and check its local playback. The encoder falls back when FFmpeg is not installed.

## Scientific limitations unchanged

Camera calibration must be valid for that view; broadcast panning/cuts invalidate a fixed homography. Pass rankings are uncalibrated hypotheses until audited on held-out real matches. The scenario simulator cannot predict causal alternative match histories. This upgrade targets performance, *not* a new validated ML model.
