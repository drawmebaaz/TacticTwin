# v1.9.1 Image and Footer Hotfix

Fixes:
- Bundles `/webapp/static/visuals/filmroom_vertical.webp` directly in the patch rather than relying on older updates.
- Adds a cache-busting query string to the tall feature artwork.
- Left-aligns the footer signature at every screen width.
- Leaves the model, tracking pipeline, simulations, and Python dependencies unchanged.

Install: extract the patch **into the directory that contains `launch_cinematic_windows.bat`**, replacing existing files. Ensure `webapp\static\visuals\filmroom_vertical.webp` exists. Restart the local server, hard-refresh the browser.
