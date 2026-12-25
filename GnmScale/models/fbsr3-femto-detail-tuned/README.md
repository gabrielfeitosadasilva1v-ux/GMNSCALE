# FBSR3 Femto Detail Tuned — experimental candidate

Model ID: `fbsr3-femto-detail-tuned`

This is an isolated fourth model folder candidate. It reuses the exact installed Femto manifest and compiled GNM compute shader; only the 672-byte FP32 weight file differs.

The weights were trained for 150 epochs on 3 captured RDR2 frames with synthetic blur/resampling degradation. Structural checks passed (168 finite FP32 values; manifest count matches), but image quality, model selector discovery, and runtime behavior have NOT been validated on a physical PS4. Treat this as experimental and keep the original `fbsr3-pico-fidelity-femto` folder unchanged.

Installation test:
1. Copy this folder to `/data/GnmScale/models/fbsr3-femto-detail-tuned/`.
2. Do not replace any existing model or the plugin.
3. Keep the active profile model unchanged until the new entry is visible and can be selected.
4. If selected later, test at intensity 1.00 and restore the original model if artifacts appear.

No Frame Generation, FPS, FBFG assets, PRX, or existing profiles are modified.
