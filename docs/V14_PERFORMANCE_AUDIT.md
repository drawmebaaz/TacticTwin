# TacticTwin 1.4 — performance audit

## What changed

1. **Video encoding**: an optional bounded encoding worker permits frame processing to overlap FFmpeg/OpenCV writes. Frames remain in original order; the default web pipeline enables a 2-frame queue. The command-line pipeline still defaults to the previous synchronous behavior unless `--encoder-queue 2` is selected. The queue imposes backpressure (no unbounded buffering or dropped frames).
2. **Tactical endpoint**: reuse `pass_options(..., with_features=True)` results for `recommendations()`. This avoids calculating the same geometric features twice. Model formulas are unchanged.
3. **Scenario playback**: the web client now moves existing SVG actors and ball markers rather than rebuilding a textured pitch and registering 22 event listeners at every playback step.
4. **Home startup**: loads CUDA information only on entering Video, and datasets only on entering Tactics, avoiding unnecessary initial requests.
5. **Parallax motion**: pointer updates are throttled to one `requestAnimationFrame` and cancelled on pointer exit. Reduced-motion and coarse-pointer rules remain.

## Controlled benchmark

For a 120-frame, 960×540 video with a deterministic **mock detector**, same class rows and Quality settings:

| Pipeline | v1.3 synchronous | v1.4 encoder overlap |
|---|---:|---:|
| Total time | 1.758 s | 1.420 s |
| Throughput | 68.25 FPS | 84.52 FPS |
| Video frame count | 120 | 120 |
| Tracking CSV bytes | baseline | identical |
| Final MP4 bytes | baseline | identical |

The controlled speedup is **1.24×**, reflecting Python/OpenCV/FFmpeg work. Actual YOLO inference on RTX 4050 is not tested here and could diminish or increase the benefit. A separate 90-frame uncached tactical test went from 0.0791 s to 0.0610 s (1.30×). These are single-run CPU measurements, not robust statistical estimates.

## On-device benchmark

```powershell
.\benchmark_performance_windows.bat input_videos\match.mp4
```

The script runs actual YOLO twice at unchanged Quality settings, producing `outputs/encoder_benchmark/report.json`, CSV hashes and MP4 hashes. Do not compare GPU speedups until PyTorch confirms CUDA. For first-run model load time, treat hardware-dependent results cautiously.

## Trade-offs and limits

- The queue holds up to two annotated frames in RAM. At 1080p this is approximately 12 MB plus existing decode buffers.
- On systems where CPU camera optical flow fully dominates, video speedups may be modest. The balanced/fast profiles reduce camera workload but can change predictions; they are opt-in.
- No claim is made that the tactical simulations have gained physical realism or research validity from these rendering changes.
- The cinematic imagery, page copy, YOLO model, tracker configuration, and dataset schemas are preserved.
