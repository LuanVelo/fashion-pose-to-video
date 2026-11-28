# EXP-012 — pose pre-screen of the 131 source videos: result

Scripts: `01_pipeline/scripts/pose_scan.py` (SDPose at 6 fps on every source video, ~45 min GPU, no generation) and `pose_prescreen.py` (hard rules + ranking, with shot-cut detection). Local outputs (gitignored): `03_references/pose-videos/ecommerce/keypoints/`, `cuts/`, `prescreen_<len>/prescreen.csv`.

## Calibration on known poses
Passes exactly on the validated `w-side-05` window (0–5.2 s); rejects the sources of `w-side-04`, `w-side-01`, `w-turn-03`, `w-walk-01`. Adjustments needed: arms may hide (hand in a pocket), detection dips tolerated (≤ 10 % of samples), 3/4 views with the face to the camera pass (FRONT 0.20 of the frontal shoulder ratio: `w-side-05` turns to 3/4 and the generation follows), walking measured by the nose-to-ankle height, hard cuts to a close-up excluded.

## Result
| Window length | Videos with a passing window |
|---|---|
| 5.2 s | 2 / 131 (one is the `w-side-05` source; the other is `zalando_puc22e0ka` 11.0–16.4 s with a hand to the face) |
| 4.8 s | 4 |
| 4.5 s | 10 |
Most e-commerce product videos turn to the back before 5 s; Zalando videos cut to a close-up at 4.88 s. Six windows were checked by eye; 3 were chosen and tested in EXP-013 (all 3 approved).
