# TacticTwin v0.6 — End-to-end performance audit

## What changed, from upload to the tactical dashboard

| Stage | v0.5 bottleneck | v0.6 action | Output / accuracy contract |
|---|---|---|---|
| Browser upload | Re-uploading same input repeated local disk I/O before cache lookup | Retained streamed SHA-256 upload and exact-settings deduplication | No data loss; repeat analysis reuses cached results |
| Validation & decoder | VideoCapture.read shared serial loop with model inference | Bounded **2-frame ordered decoding prefetch** in a background thread | No dropped/reordered frames; disable with `prefetch_frames=0` if diagnosing codec problems |
| YOLO model | Repeated `model.track()` per frame | Retained persistent weights, class filtering and single GPU→CPU box transfer; track arguments constructed once/run | **Same model, 640 input, FP32, all frames in Quality**; GPU gain unmeasured here |
| Jersey teams | Per-player torso crop and LAB median each frame | Preserved original colour classification for label fidelity | Same algorithm; can still dominate on high-resolution footage |
| Camera flow | Full-resolution Lucas–Kanade every frame in Quality | Preserved full-resolution flow in Quality; Balanced uses half-size flow | Quality unchanged. Balanced can modify motion estimates; evaluate on your footage |
| Pitch mapping | Each player and ball point projected separately, including repeated calls | One batched OpenCV homography for all detections in a frame | Tested same projected values/CSV precision |
| Overlay rendering | Copied and blended the **entire** image for a tiny top-left HUD | Blend only the HUD ROI, exactly including pixel borders | Pixel-for-pixel identical test frame |
| H.264 writer | Converted annotated NumPy frame to a full new Python `bytes` object | Pass a contiguous `memoryview` directly into the FFmpeg pipe | Encoded file binary-identical in the controlled comparison |
| Video finalization | Encoder flush time hidden in one wall clock | Added explicit `finalize_s` profile field | No change in video quality |
| CSV exports | Sequential projection calls inside row loop | Reuse batched projection results | **All 2,760 rows identical** in the controlled benchmark |
| Tracking-data browser | Parsed 3,500 JSONL frames and every Player object up front | Byte-offset index + 128-frame LRU | Validated same frame data, much lower memory |
| Tactical pass analysis | Each defender examined multiple times per potential pass; geometry recomputed 2–3 times by API | Single defender pass per candidate, reuse features for advice | Same formulas; floating results within 1e-12; rounded advice matches exactly |
| Repeated viewer frames | Computed passing advice again after slider revisit | API snapshot LRU (128 keys; invalidated by file stat signatures) | Same API response schema |
| Scenario ensembles | Built full Frame/Player timelines for *all* Monte Carlo draws, then discarded almost all | Record timelines only for the 5 displayed samples | **Exact same** example simulation JSON and aggregate outcomes in tested scenario |
| Frontend | Loaded tactical frame even when the home/video page was selected; stale slider requests competed | Lazy tactical page loading; abort obsolete browser requests | Same results; less background work |
| CUDA/H.264 | GPU can silently fall back to CPU | Keep device status and add a real-hardware CLI bottleneck profiler | CUDA must be measured on your own RTX 4050 |

## Controlled performance measurements

Environment: local CPU test environment, OpenCV 4.13; same 120-frame 960×540 synthetic match clip, **deterministic fake YOLO detector with a 4 ms sleep per frame**, H.264 output, calibrated CSV. Single-run timings: subject to CPU and filesystem variance; no real RTX 4050 in this environment.

| Measurement | v0.5 | v0.6 | Change |
|---|---:|---:|---:|
| Whole mock video pipeline, 120 frames | 3.099 s | 2.421 s | 21.9% less wall time, 1.28× throughput |
| Pass scoring + recommendations, 100 synthetic frames | 0.928 s | 0.068 s | 13.6× throughput |
| 60-draw scenario ensemble, keep five samples | 0.0423 s | 0.0305 s | 1.39× throughput |
| Draw 100 overlays, 1280×720 | 0.418 s | 0.277 s | 1.51× throughput |
| Index 3,500 tracking frames (16 MB JSONL) | 0.343 s | 0.0135 s | ~25.4× throughput |
| Frame index startup peak allocation (tracemalloc, separate run) | 35.88 MB | 0.37 MB | ~97% less peak allocation |
| CSV rows | 2,760 | 2,760 | **Identical values and ordering** |
| Encoded MP4 | 1,123,251 B | 1,123,251 B | **Same SHA-256 hash / binary-identical** |

Note: `tracemalloc` itself slows initialization. This memory experiment is not used for the 0.343 s vs 0.0135 s timing table. This test contains no genuine YOLO inference; GPU throughput may be limited by model, PCIe, decoding, or CUDA setup.

The *Quality* setting still uses the same model weights, full 640-pixel input, every frame and FP32. The Balanced and Fast options from v0.5 remain intentionally approximate and do **not** guarantee identical detections.

## Measure **your** actual RTX 4050

From PowerShell inside your project directory:

```powershell
.\check_gpu_windows.bat
.\.venv\Scripts\python.exe scripts\profile_real_video.py --source input_videos\match.mp4 --frames 120 --device auto --profile quality
```

Find `outputs\real_gpu_profile\profile_report.json`. Compare `infer_s`, `camera_s`, `team_s`, `drawing_s`, `writing_s` and `finalize_s` to the total wall time. Because decoder prefetch overlaps with analysis, these stages need not sum exactly to wall time.

If `Device: CPU`, CUDA PyTorch is not being used, regardless of having an RTX 4050. If most time is `camera_s`, try `--profile balanced` and verify motion estimates. If most time is `infer_s`, verify GPU drivers, CUDA PyTorch, power profile, thermal throttling and whether Nano weights are selected. For substantial additional inference acceleration, evaluating TensorRT is possible but requires separate conversion and rigorous numerical parity testing; it is **not** claimed to be implemented here.

## Scientific caveat

This release improves runtime, *not* detection validity. Passing scores remain heuristic unless rigorously trained/evaluated on real annotated matches. Tactical what-if trajectories remain assumption-conditioned scenarios, not causal predictions of true alternative match futures.
