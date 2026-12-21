# Honest fixed-camera pitch calibration

TacticTwin uses **metres on a 105 × 68 m playing rectangle**, origin `(0,0)` at centre, left goal `x=-52.5`, right goal `x=+52.5`; far/top touchline `y=-34`, near/bottom touchline `y=+34` **only if the supplied image orientation corresponds to this mapping**. If the camera is mirrored/rotated or you see a field from an unusual angle, match the true landmark identities, not an arbitrary image-corner convention.

Select four or more pitch markings whose exact physical locations you know and can also identify in pixels. Non-collinear points are essential. Example points for the standard 105×68 pitch (actual stadium dimensions may differ):

| Marking | Field X m | Field Y m |
|---|---:|---:|
| Far left corner | -52.5 | -34 |
| Far right corner | 52.5 | -34 |
| Near right corner | 52.5 | 34 |
| Near left corner | -52.5 | 34 |
| Centre line / far touchline intersection | 0 | -34 |
| Centre line / near touchline intersection | 0 | 34 |
| Right penalty box top/front corner | 36 | -20.16 |
| Right penalty box bottom/front corner | 36 | 20.16 |
| Left penalty box top/front corner | -36 | -20.16 |
| Left penalty box bottom/front corner | -36 | 20.16 |

Only use landmarks ACTUALLY visible. Four arbitrary pixels at the image boundary are almost never true pitch corners in broadcast footage.

Example JSON (replace pixel coordinates with measurements from your specific video):

```json
{
  "image_points": [[120, 410], [470, 310], [850, 460], [390, 650]],
  "pitch_points_m": [[0, -34], [36, -20.16], [36, 20.16], [0, 34]],
  "pitch_length_m": 105,
  "pitch_width_m": 68
}
```

The four sample image coordinates above are invented and are NOT a valid calibration for your video. If you choose different landmarks, change BOTH image and field points to those landmarks.

To confirm accuracy, measure **extra landmarks not used for calibration**. Test the transformed positions. In-sample homography reprojection error on the same four points can be zero even for a totally wrong mapping.

This static homography breaks as soon as the camera pans, zooms, changes angle, or cuts. For moving broadcasts use a SoccerNet pitch registration pipeline with frame-by-frame camera estimation and quality checks instead of reusing a single initial calibration.
