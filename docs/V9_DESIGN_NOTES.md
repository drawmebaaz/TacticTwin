# Director's Cut: rationale and implementation notes

## Why v0.8 felt generic
The design had dark panels, a hero, and several similar illustrations, but its leading visual was vector/cartoon-like and its typography/card grid lacked a distinctive visual hierarchy. Making every area look like another panel was the larger problem, not the exact shade of orange.

## New composition
The first screen uses one full-width photographic-style image and a single oversized headline, with two clear task buttons. A restrained film-room index leads to three modules rather than a wall of metrics. The actual analysis workspace stays information dense. A one-tap sample dataset remains available to users without their own football clip.

## Product and performance integrity
The core football algorithms, calibration safeguards, data loaders, JSON contracts, and API endpoints are unchanged. Static assets remain local. The 1814 × 867 original generated hero image is compressed to WebP. The large hero photo is intentionally treated as *illustrative*, not as real output from YOLO. Motion is subtle and disabled under `prefers-reduced-motion: reduce`.

## Usability
- First actions are `Analyze a match` and `Explore sample analysis`, not model configurations.
- Navigation is accessible in the header and through Ctrl+K.
- User workflows keep intact all previous controls and data/status labels.
- At 390px width, horizontal poster cards scroll within their own rail instead of causing page overflow.
- Real-match output requires actual footage and calibration; synthetic demo labels remain prominent.

## Visual reference
Moctale (https://www.moctale.in/) inspired the content-first cinematic approach. No third-party logos, film posters, screenshots, or UI assets were copied. The hero image was generated specifically for the project, and other visuals are original local assets.
