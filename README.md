# TacticTwin 2.0

At 72:14, number 10 has the ball. The striker is asking for it. The wide player has started a run. Which pass survives the press?

TacticTwin is a local football analysis and replay studio. It combines video tracking, editable positions and a browser simulation. It also includes a separate Python research toolkit for evaluating observed passes and trajectories.

## Try it in a minute

Open **TacticTwin_Demo.html** in a current desktop browser. No installation, account or network connection is needed for the four playable scenarios. If your file viewer blocks scripts, download the file first and open it directly in Chrome or Edge.

1. Open **Break the press**. Play the first pass and watch D4 intercept it.
2. Select **Find a pass**. Click the cell for number 11 at 24 m/s. The studio pins the initial route in gold. The white route shows your new choice.
3. Play both routes, pause, or scrub the timeline. Try **Follow** to travel with the selected pass. Use **Tactical** to see every player.
4. Rewind and drag a player up to 18 m from their original position. Change the defence or amount of lead. Use **Reset play** to restore the starting shape.
5. **Save play** stores a snapshot in this browser. **Export play** creates portable JSON with positions, settings and replay samples. Open it from **Saved → Load play**. **Save video** records the pitch at half speed in WebM or MP4 when supported. Keep the tab visible while recording.

The keyboard shortcuts are Space for playback and the arrow keys for fine stepping when the page has focus. Escape leaves the expanded pitch. The speaker switches on synthesized ambience. WebGL 2 enables the 3D cameras. The overhead view works without WebGL.

## Full app on Windows

Extract this release to a fresh, writable folder. Keep any existing installation and its outputs separate. Python 3.11 x64 is recommended. Versions 3.10 and 3.12 also match the package requirements.

Run **START_TACTICTWIN.bat**. It checks Python and creates a local virtual environment on first use. Allow time for PyTorch and OpenCV installation. The browser opens a free loopback port from 8501 to 8510. Keep the terminal open. Press Ctrl+C to stop. If Python is missing, install it and reopen the terminal.

```powershell
winget install --id Python.Python.3.11 --exact
```

The CPU path works independently of CUDA. For an RTX laptop, run **check_gpu_windows.bat**. If CUDA is unavailable, check driver compatibility before choosing the optional **enable_cuda_windows.bat**. That script requests confirmation before replacing PyTorch in this environment with CUDA 12.8 wheels. Restart the app after a change. Use the device selector to verify the active processor.

## Other systems and manual setup

Use a source checkout or the extracted folder as your working directory. In an activated Python 3.10–3.12 virtual environment, run the following commands.

```sh
python -m pip install -e ".[web,vision,test]"
python -m webapp.launcher
```

The server uses the local files in webapp/studio directly. Node is optional and is only used to rebuild the standalone demo or run the browser engine tests. The app is designed for a private loopback session. It stores uploaded files and generated artifacts under outputs/web_runs. Remove unwanted run directories after stopping the server. A browser bookmark is local to the origin, which includes the port. Export important plays as JSON.

## From footage to a decision

1. **Analyze** accepts MP4, MOV, AVI, MKV and M4V up to 600 MB, subject to codec support. Start with 240 frames. The first analysis can download stock YOLO11 Nano or Small weights. The detector, ByteTrack, colour clustering, camera motion and overlays run locally.
2. Ordinary videos produce an annotated MP4 and tracks CSV. A calibrated export requires a **stationary** camera and a known pitch. Do not apply one transform across a moving broadcast, zoom or cut.
3. For a standard 105 × 68 m pitch, open **Fixed-camera calibration → Mark four corners**. Select the whole pitch or a visible penalty area. Mark the chosen rectangle clockwise from its upper left in the paused preview. Alternatively, provide a landmark file using matching image pixels and centred metres. The example is illustrative and needs your own points.
4. Verify which team wears the darker kit and the direction of play. Check the box after verifying. Detection, jersey grouping and estimated possession are fallible. A four-corner fit cannot validate the landmarks you picked.
5. Choose **Open in Film Room** on a usable calibrated run. Select a frame, inspect its source image and correct the ball carrier if necessary. The chips above the pitch jump to nearby-defender situations. Frames without two teammates cannot support a pass. Small ball errors, missing players and camera motion can invalidate the analysis.
6. You can also import centred JSONL directly via **Film Room → Switch**. Try data/demo/states.jsonl. A JSONL upload is limited to 40 MB and the viewer indexes up to 3,500 frames. Uploaded tracking files are registered for the current session. Completed video jobs with valid manifests are restored at startup.

In the web app, Balanced and Fast on CPU process up to four consecutive frames together. Tracking still runs in order on every frame. Balanced keeps the 640-pixel detector setting. Full quality uses one image at a time if you need to compare small numerical differences. Camera motion runs alongside detection, so the individual stage times can overlap.

## Meaning of the results

The four featured scenarios are scripted. Every studio replay starts at the selected carrier. The engine integrates player movement at 40 Hz and interpolates the display. It models reaction delay, limited acceleration, rolling drag, a simplified lofted arc, reach and pitch boundaries. It stops at an interception, a reception, a loose ball or the six-second horizon. A pinned comparison shows both balls. The fully animated team represents the selected branch.

**Find a pass** tests five speeds for every eligible teammate. Each combination faces the same 32 seeded variations of aim, ball speed, defender speed, reach and reaction. The suggestion adds the reception count, 0.38 times forward metres clipped to −20 through 28, and six points for receiving the nominal pass. A possible offside position excludes a suggestion when all eleven defenders are available. This centre-point check assumes open play. It cannot adjudicate the offside law.

The counts measure sensitivity to chosen assumptions. They have no real-world probability calibration. The initial target for server tracking frames uses the Python geometry heuristic. The browser search is independent. The temporal graph, choice, forecast and response training modules are research experiments. No learned tactical checkpoint or real-match accuracy claim is included.

## Development and evidence

- The primary entry point is webapp/server.py. Open /api/docs locally for the API. The previous web interface remains at /classic and is linked from How it works. The older Streamlit pages require the optional app extra.
- The previous release notes, research commands and upgrade references are preserved in docs/history. Use this README for 2.0 setup. See docs/PROJECT_REVIEW.md for the design plan, limitations, checks and inventory of the supplied archive.
- Test with `python -m pytest -q` and `node --test tests/studio.test.mjs`. The optional smoke test uses Playwright with a local Chromium installation. Install Playwright and its Chromium browser or set the CHROMIUM environment variable, then run `python scripts/browser_smoke.py`.
- Rebuild the demo after source edits with `npm install --no-save esbuild@0.28.2` and `node scripts/build_demo.mjs`. Serve the editable app using Python instead of opening webapp/studio/index.html directly.
- Three.js 0.169.0 is bundled under MIT. The Anton and Manrope fonts are bundled under the SIL Open Font License. Notices sit next to their respective files. Campaign images are generated artwork. YOLO weights, private videos and third-party datasets are excluded.
