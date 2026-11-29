# EXP-015 — Colour and light drift: correct each frame against the video's own frame 0

**Requested by the user on 2026-11-29** after #95 (the white-point gain closed only half of the gap, 8 videos got darker): plan a new correction (brightness + white balance) before delivering the 48 upscaled EXP-014 videos.

## Diagnosis (measured before planning, 48 upscaled videos, video − chosen still)
Regions: background = left/right 12 % strips + top 6 %; person = central box. Luminance in levels of 255; B/R = blue/red ratio (higher = cooler).

| | background Y | person Y | background B/R | person B/R | contrast (Y std) | saturation |
|---|---|---|---|---|---|---|
| frame 0 | **0.0** | −2.7 | +0.013 | +0.009 | +2.9 | −0.008 |
| middle | **−10.0** | −11.4 | +0.009 | +0.035 | +2.9 | −0.003 |
| end | −10.5 | −11.5 | +0.009 | +0.033 | +1.7 | −0.010 |

What this says:
1. **Frame 0 already matches the still.** The darkening is a drift during the video (frame 0 → middle), not a fixed offset from the VAE or the upscale.
2. Background and person both lose ~10–11 levels. The amount depends on the product: −16/−25 for printed-trousers-jacket, −10/−15 for the light dresses, **~0 for striped-knit-dress** (that is why the #95 gain darkened it: it corrected a drift that was not there).
3. White balance: small shift (B/R +0.01 background, +0.03 person = slightly cooler skin/garment), not the main problem.
4. Contrast slightly higher, saturation unchanged.

Why #95 fell short: it compared every frame to the **still** using the 90th percentile of the **whole frame**, which moves with the pose and the garment (light fabric, stripes), not with the light.

## Hypothesis (one)
The drift is global and slow, so a per-frame, per-channel gain that brings the **background of each frame back to the background of frame 0 of the same video** (frame 0 ≈ still) removes the darkening and the white-balance shift together, without touching garment-specific tones.

## Conditions (post-process only; no ComfyUI, no regeneration)
| | Method |
|---|---|
| **O** (control) | upscaled video, no correction (`video_1080x1920_00001_.mp4`) |
| **A** (previous) | #95 white-point gain to the still (`video_1080x1920_color.mp4`) |
| **B** (test) | new `color_match.py --mode=bg`: per channel, gain = mean(background of frame 0) / mean(background of frame i), background = the border strips above plus pixels close to the frame-0 background colour (to avoid arms and hair entering the strips), smoothed over 12 frames → `video_1080x1920_color_v2.mp4` |

Only if B fixes brightness but leaves the person visibly off (skin, contrast), a later condition C (person tone curve) gets its own plan. One change at a time.

## Sample
All 48 upscaled EXP-014 videos (cheap: ~20 s each, ~15 min). Visual review on 8: one per product, with the 3 cases #95 made worse (striped-knit-dress, black-jumpsuit `w-side-04`, dense-print-set `w-side-04`) and the strongest drift (printed-trousers-jacket).

## Measures and pass criteria
Per video, against its own frame 0, middle and end frames:
- background Y gap ≤ 3 levels (O: ~10), person Y gap ≤ 4 levels (O: ~11);
- background B/R within ±0.01 of frame 0;
- **no video worse than O** on any of these;
- visual (Claude, then the user): no flicker, no tint on hair/skin, garment colours unchanged, whites not clipped.

## Outputs
- Each video folder: `video_1080x1920_color_v2.mp4` + `compare_color_v2.mp4` (4 panels playing together, labelled: original | still | A | B).
- A local review page with the 8 sample comparisons and the 48-row table.
- `result.md`, CHANGELOG entry, `troubleshooting.md` row updated.
- If approved: share folder `share/EXP-014_store-a_1080_color/` (B only) and the step goes into the flow after W6 (`run_product.py`).

## Out of scope (later, separate plans)
- Fixing the cause in generation (video prompt "light grey studio background" vs white photos; reference the background in the prompt). Needs new video runs.
- Grading choices (a "house look"): this experiment only brings the video back to its own first frame.
