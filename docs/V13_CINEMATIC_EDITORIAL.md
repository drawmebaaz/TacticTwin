# TacticTwin v1.3: Cinematic Editorial

## Design references and rationale

The UI follows cinematic/editorial conventions common in high-end film publications and premium sport broadcasts: oversized display typography, deliberate serif contrast, a restrained monochrome/acid-green palette, photographic framing, chapter indexing, and concise functional labels. The original project artwork has been supplemented with locally bundled cinematic football images.

## Interaction design

- `filmroom_fx.js` provides subtle cursor depth/parallax and scroll transitions only on fine-pointer, non-reduced-motion devices.
- The mobile hero displays the original aspect ratio instead of cropping the players.
- Tactical board remains an interactive 105 x 68 m coordinate plot rendered from real game-state arrays. A lightweight texture improves visual presentation but does not change coordinates.
- Optional `Angled view` is a CSS-only perspective tilt. It does not imply camera calibration or 3D reconstruction.
- Scenario playback animates the existing trajectory points returned from the `/api/what-if/pass` engine; no invented positions are rendered.
- Cinematic image cards are illustrative artwork and should not be interpreted as actual match detections or real-world predicted results.

## Scientific limits

The project is still a research prototype. Real-match pass recommendations are not proven optimal; scenarios are conditional on physical/defender assumptions and do not establish causal alternative outcomes. Real tactical distances require calibrated camera footage or metre-based tracking.

## Performance and accessibility

Artwork is compressed WebP and served locally. The release does not require an internet font service or Node.js. Motion is automatically disabled for `prefers-reduced-motion` and coarse pointer devices. Keyboard interactions for player selection, navigation, and native form fields are retained.
