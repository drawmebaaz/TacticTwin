# TacticTwin v1.8 — Full-Bleed Filmroom & Scenario Playback

## User-facing changes

- Home hero uses viewport-wide art direction, preserving the complete image on smaller screens.
- Main `WATCH IT / READ IT / OWN IT` card uses a new portrait-format reframe of locally bundled original art. The photo fills the complete card, with HTML text over a bottom gradient—no empty letterbox.
- Removed the topbar phrase `PRIVATE BY DESIGN — LOCAL ANALYSIS`.
- Increased the space between the video-intro banner and its three-step workflow.
- Footer now reads `Made with love ❤️ by Sourabh`.

## Simulation playback

- Existing Python scenario outputs, player coordinates and tactical calculations are unchanged.
- Uses `requestAnimationFrame` for continuous temporal playback and interpolates between reported trajectory samples, preserving their endpoints.
- The lit pass trail is projected from recorded simulation ball positions, rather than invented artwork.
- Controls: play/pause, restart, smooth scrubbing and playback speed (0.5×–2×).
- Pitch overlay explicitly labels the sequence hypothetical; observed and counterfactual outcomes must not be confused.
- Pauses motion when leaving the Tactics page, changing the frame or hiding the browser tab.

## What the imagery means

All homepage artwork is illustrative. The new vertical feature cover is a portrait-format reframe of the bundled cinematic football scene, without burned-in titles. It is not a photograph of user-uploaded game footage. In contrast, the interactive tactical pitch is data-driven.

## Installation

For an existing v1.7 setup, stop the server and extract the patch into the same folder as `webapp` and `.venv`, choosing Replace for duplicates. Start with `launch_cinematic_windows.bat`. Hard-refresh Chrome with Ctrl+Shift+R if old CSS is cached.

For a clean install, extract the full ZIP, run `setup_windows.bat`, verify CUDA with `check_gpu_windows.bat`, then run `launch_cinematic_windows.bat`. The Windows GPU-specific PyTorch setup is separate from this UI-only release.

## Verification limits

Python regression tests, desktop/mobile static rendering and an offline browser simulation interaction test were performed. YOLO/CUDA performance on a physical RTX 4050 was not retested (the inference engine is unchanged).
