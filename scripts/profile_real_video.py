"""Measure actual on-device YOLO/ByteTrack and downstream stage timings.

Use your own football clip and an RTX 4050 to learn the real bottleneck. This
is a diagnostic command, not an accuracy comparison or published benchmark.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description='Profile real TacticTwin video inference')
    parser.add_argument('--source', required=True, help='Input football clip MP4/MOV/etc')
    parser.add_argument('--frames', type=int, default=120)
    parser.add_argument('--profile', choices=['quality', 'balanced', 'fast'], default='quality')
    parser.add_argument('--model', choices=['yolo11n.pt', 'yolo11s.pt'], default='yolo11n.pt')
    parser.add_argument('--device', choices=['auto', 'gpu', 'cpu'], default='auto')
    parser.add_argument('--output', default='outputs/real_gpu_profile')
    args = parser.parse_args()
    if not 1 <= args.frames <= 30000:
        parser.error('--frames must be between 1 and 30,000')
    if not Path(args.source).is_file():
        parser.error('Input video not found')

    import torch
    cuda = bool(torch.cuda.is_available())
    if args.device == 'gpu' and not cuda:
        raise RuntimeError('GPU requested, but CUDA PyTorch is unavailable. Run check_gpu_windows.bat')
    device = '0' if cuda and args.device != 'cpu' else 'cpu'
    from tactictwin.video_ui import run_video_pipeline
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    print('Device:', torch.cuda.get_device_name(0) if device == '0' else 'CPU', flush=True)
    print('First run includes model loading and warm-up overhead.', flush=True)
    result = run_video_pipeline(args.source, out, model=args.model,
                                device=device, max_frames=args.frames,
                                profile=args.profile, browser_ready=True)
    summary = result['summary']
    stages = sorted(summary['stages_s'].items(), key=lambda x: x[1], reverse=True)
    report = {'device': torch.cuda.get_device_name(0) if device == '0' else 'cpu',
              'model': args.model, 'profile': args.profile, 'source': str(args.source),
              'wall_seconds': summary['processing_wall_s'], 'fps': summary['effective_fps'],
              'stages': dict(stages), 'frames': summary['frames'],
              'warning': 'Stage timers overlap asynchronous decoding; real accuracy must be checked separately.'}
    (out / 'profile_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)
    if device == 'cpu':
        print('WARNING: CPU inference; RTX 4050 not being used. Check CUDA installation.', flush=True)


if __name__ == '__main__':
    main()
