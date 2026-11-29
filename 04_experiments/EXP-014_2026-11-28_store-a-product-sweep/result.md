# EXP-014 — store A product sweep (8 products × 6 approved poses): result

48 videos, one pose per phase, W5 v21, video seed 20261121. Per-run verdicts and notes: `runs.csv` (from `verdicts.json`). Live card (local): `output/motion/video/EXP-014_status.html`. Share folders (local): `output/motion/share/EXP-014_store-a/` (generated videos only) and `EXP-014_store-a_report/` (4-panel reports, include third-party originals: internal only).

## Result (user's check final for all 6 phases)
| Pose | Result | Notes |
|---|---|---|
| `look-02` | **8/8** (user) | Claude over-flagged 4 (shoe, sheer fabric, bag, jumpsuit); user: all pass |
| `w-side-05` | **8/8** (user) | first frame: an extra foot in 4 products (photo feet together, pose feet apart) → up to 12 candidates needed |
| `w-shift-03` | **8/8** (user) | all first frames clean at once |
| `m-shift-01` | **8/8** (user) | all first frames clean at once |
| `w-side-04` | **7/8** (user) | printed dress (bag) (bag in the hand) FAIL: the bag vanishes when the hands go to the hips (user) — expected request mismatch |
| `w-shift-02` | **7/8** (user) | printed dress (bag) FAIL: two arms / extra hand (user) (bag hand stays down, a second hand drawn on the chest) — expected; dense-print set first attempt had an extra hand (caught by the user, not by Claude) → redone with a clean first frame, pass |

**46/48 approved by the user. Free-hands products: 42/42 work across the 6 poses** (after first-frame selection). Products holding an object fail exactly on the 2 free-hands poses, as the rule predicts.

## Edge cases found
1. **Feet together in the product photo + pose starting with feet apart → extra foot at frame 0** (`w-side-05`). Fixed by more candidates; a stage-1 hint or feet-matching prep could remove it.
2. **Object in the hand + pose that moves that hand → object vanishes / extra hand** → automatic warning added (product `meta.json` `holds_object`, pose `catalog.csv` `free_hands_only`; `run_product.py` prep/frame0/video and the card).
3. **Hand on the body at frame 0 (`w-shift-02`) → risk of 3 hands at frame 0**: count hands at full resolution before every video.
4. Dense prints, stripes (low-res photo), long/short dresses, light fabric, jumpsuit: no blocking defect at playback.

## Process changes
- `run_product.py frame0-batch` (whole phase queued at once): first frames ~36 → ~18 min per phase.
- `progress_page.py`: live per-phase card (steps, %, ETA, verdicts, warnings).
- Claude's review rule: FAIL only for what is clearly visible at normal playback; minor redraws as notes; hands counted at full resolution on frame 0.
