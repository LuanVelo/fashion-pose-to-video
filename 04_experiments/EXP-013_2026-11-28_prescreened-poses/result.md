# EXP-013 — the 3 poses found by the pre-screen: result

Videos: `output/motion/video/<product>__<pose>/s<frame0 seed>-v20261121/`. Review page (local): `output/motion/video/EXP-013_review.html`; motion sheets (skeleton | original | 3 products): `EXP-013_motion_<pose>.jpg`. Per-run verdicts: `runs.csv`.

## Result (two checks; the user's is final)
| Pose | caramel | navy polo | store A | Decision |
|---|---|---|---|---|
| `w-shift-02` (4.5 s) | FAIL: bag floats, the hand goes to it | PASS | FAIL: same | **approved, products with free hands only** |
| `w-shift-03` (4.7 s) | PASS | FAIL: invented black wristband (first frame) | PASS | **approved** (the navy failure came from the first-frame candidates, not from the pose) |
| `m-shift-01` (4.7 s) | PASS | PASS | PASS | **approved** |

The motion follows the skeleton in all 9 videos (including the 3/4 turn of the head and shoulders at the end of the store C poses). No extra hands, no painted lines, no garment swaps.

**3 new approved poses** (goal: ≥ 2). Approved list: `look-02`, `w-side-05`, `w-side-04`*, `w-shift-02`*, `w-shift-03`, `m-shift-01` (* = products with free hands only).

## User decisions (2026-11-28)
- A hand-held object (bag) + a pose that moves that hand = error ("a bolsa fica boiando e a mão vai até ela"). The pose stays usable, flagged: not for products holding something in the hand.
- The cap that becomes a headscarf when the head turns is a model bias; the fix would be side/back references of the model, out of scope for this project → accepted.

## Lessons
1. The pre-screen (EXP-012) worked: 3 poses tested, 3 approved (vs 3 of 15 before it).
2. MiniMax H3 rounds the video length UP to its frame grid (seen 100 → 107, 108 → 124): the last 11–16 frames were unguided (stable here). `run_product.py` now snaps the length DOWN to the grid (17 t − 12).
3. First-frame candidates for the navy polo often get long sleeves (4 of 6 here); when no candidate is clean, generate more candidates instead of accepting a defect.
