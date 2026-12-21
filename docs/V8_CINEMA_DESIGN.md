# TacticTwin v0.8 — Cinema UI redesign

Reference: [Moctale](https://www.moctale.in/), particularly its film-first visual hierarchy, prominently displayed cover artwork, dark palette, horizontal content rails, and contextual browsing language. The live site was not fully renderable from the build environment, so this is a **design interpretation** using the published homepage section structure and third-party interface references, not a pixel-exact copy.

## Applied design decisions

- Replaced the fixed left navigation with a single top navigation bar, like a media library.
- Introduced a wide cinematic match-feature cover with user-owned vector artwork and no external image requests.
- Three horizontal football-analysis chapters (video, tactical board, what-if), each with an original distinct match image.
- Coral action accent and restrained dark palette, carefully keeping disabled controls and uncertainty badges visible.
- Clear task entry points; persistent experimental-model caveats.
- Updated upload, calibration controls, result player and what-if controls with a matching dark-workstation skin.
- Responsive layout: single-column controls and horizontal touch-scrolling feature chapters on narrow viewports.
- Local HTML/CSS/JS only. No frameworks, CDN assets, tracking scripts, fonts, login, or new Python dependencies.

## Functionality and limitations

All v0.7 route IDs, upload inputs, action controls, data attributes and backend API calls are retained. Tactical algorithms, YOLO settings, benchmark results and GPU performance are **unchanged**. Visual changes do not turn estimates into experimentally validated decisions.

## Installation

Close your existing server, extract the patch into the TacticTwin project folder containing `.venv` and `webapp`, replace conflicting files, and run `./upgrade_cinema_windows.bat` then `./launch_windows.bat` from PowerShell (prefix with ` .\ ` as needed). Refresh Chrome with Ctrl+F5 to invalidate previous CSS cache.
