# EXP-015 — Result: correct each frame against the video's own frame 0

Plan: [plan.md](plan.md). Post-process only, on the 48 upscaled EXP-014 videos (1080×1920). No ComfyUI.

## Numbers (48 videos, middle and end frames, gap to the original's frame 0)

| | background Y: mean gap | background Y: worst | background B/R: mean abs gap | B/R: worst |
|---|---|---|---|---|
| **O** original | −10.3 | 25.6 | 0.004 | 0.015 |
| **A** white-point gain to the still (#95) | −4.4 | 13.0 | 0.018 | 0.029 |
| **B** background gain to frame 0 (`--mode=bg`) | **−1.6** | **2.7** | **0.003** | 0.010 |

- Background brightness: **B within 3 levels on 48/48** (criterion ≤ 3), never darker than O.
- White balance: B within ±0.01 on 95 of 96 measures (one at 0.0103, `printed-trousers-jacket__w-shift-03` middle). A made the white balance worse than O (warmer, 0.018 on average); B does not.
- Person: the central-box measure moves with the pose (a dark garment leaving the box reads as "brighter"), so it cannot judge the light on its own. Where the pose barely moves (`look-02`) the person stays darker than frame 0 after B (−8 to −21 levels at the end, O −13 to −36): part of the person drift is larger than the background's.
- The strict "no measure worse than O" check flags 15 B/R values (O ~0.001 → B up to 0.010): all inside the ±0.01 criterion, not visible.

## Visual review (Claude, 8 videos: frame 0 | original last | A last | B last)
Sheets: `OUT/motion/upscale/EXP-014/EXP-015_sheet_a.jpg`, `_b.jpg`; videos with 4 panels: `compare_color_v2.mp4` in each folder; page `EXP-015_review.html` (local).
- B brings the background back to frame 0 on every sample; the grey/dim look of the original's last frame is gone (`printed-trousers-jacket__w-side-05`, `white-long-dress__look-02`, `printed-dress-bag__look-02`).
- A looks yellowish on light backgrounds (white-long-dress, printed-dress-bag); B is neutral.
- The 3 cases A made darker (striped-knit-dress, black-jumpsuit and dense-print-set on `w-side-04`): B leaves them as they were (little drift there).
- No colour cast on skin or hair, garment colours unchanged (red dress, prints), whites not clipped.
- Flicker cannot be judged on stills: to be checked by playback (user).

## Answer
Hypothesis confirmed for the **background and the white balance**: the drift is global and slow, and a per-frame gain to the video's own frame 0, measured on the background, removes it (−10.3 → −1.6 levels, 48/48 within criterion), without the side effects of A. The **person** may still be slightly darker than frame 0 on poses with little motion; whether that is visible is the user's call (condition C, a person tone step, only with its own plan).

## Decision
**Approved by the user (2026-11-29).** `--mode=bg` is the default of `color_match.py` and a flow step after W6 (`color_batch.py <tag>`). The 48 corrected videos: `OUT/motion/share/EXP-014_store-a_1080_color/` (by pose).
