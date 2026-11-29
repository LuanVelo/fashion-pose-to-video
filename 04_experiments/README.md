# 04_experiments — every test, one folder each

A test is anything that is not a production delivery: a new setting, a new pose, a new product, a fix. Each one gets a folder `EXP-<nnn>_<yyyy-mm-dd>_<slug>/`, numbered in order, and follows the rules of the plan (`00_docs/plans/plan-2026-11-27-pose-catalog-and-inputs.md`, section 3).

## Folder content
| File | Written | Content |
|---|---|---|
| `plan.md` | **before** running | question, hypothesis, control, conditions, seeds, what confirms / refutes it, pass criteria |
| `runs.csv` | while running | one line per generation: name, product, pose, video seed, workflow + changed values, time, flags, verdict |
| `result.md` | after the review | what happened (with the review sheets), the answer to the question, the decision, the next step |
| `reviews/` | after each run | `review_sheet.jpg` copies — **local only, not versioned** (they show generated people from product photos) |

The videos stay in ComfyUI: `output/motion/experiments/EXP-<nnn>_…/<product>__<pose>__s<seed>/` (video, `report.mp4`, `review_sheet.jpg`, `review.json`). The local page `output/motion/reports.html` lists every generation (product | original | skeleton | generated).

## Rules (short)
1. `plan.md` first. One question per experiment.
2. 3 video seeds per condition (W5 node 221); the image seed stays fixed.
3. Review the whole video: `generation_review.py` sheet + flags, and the report video.
4. Every result is shown as a comparison.
5. Each experiment ends with a line in `CHANGELOG.md`; an approval also goes to `05_approvals/approvals.csv`.

## Index
| ID | Date | Question | Result |
|---|---|---|---|
| [EXP-000](EXP-000_2026-11-27_trial-chain/result.md) | 2026-11-27 | (no plan) trial-and-error chain on the new poses | garment drift with most new skeletons; process stopped, plan written |
| [EXP-001](EXP-001_2026-11-27_seed-baseline/result.md) | 2026-11-27 | are the failures systematic or seed luck? (2 products × 2 poses × 3 seeds) | **seed luck**: no pair 3/3; seed 111 passed all 4, seed 222 failed all 4 (stripes), also on `look-02` + caramel |
| [EXP-002](EXP-002_2026-11-27_skeleton-alignment/result.md) | 2026-11-27 | does aligning the skeleton to the product person fix the neck face and the stripes? | neck face **fixed**; stripes **not** (4 passes → 0 clean); new defects: hair cut by the frame, a third shoe → next: reframe the product to the skeleton (H-c) |
| [EXP-003](EXP-003_2026-11-27_product-reframing/result.md) | 2026-11-27 | product photo reframed to the skeleton (skeleton unchanged) | **7/12 clean** (corrected: extra hand in caramel w-turn-03) (EXP-001 4, EXP-002 0); stage 1 clean in all pairs; `look-02` 6/6; remaining fails in the `w-turn-03` back turn → adopt reframing; next: per-bone retargeting |
| [EXP-004](EXP-004_2026-11-28_bone-retargeting/result.md) | 2026-11-28 | per-bone retargeting on top of reframing | **not adopted: 6/12** (EXP-003 8): better for caramel (limbs visible), worse for navy (hands behind the back → wrong bone estimates, third shoe back) → keep reframing; next: skeleton without hands / ControlNet / prompt |
| [EXP-005](EXP-005_2026-11-28_video-prompt/result.md) | 2026-11-28 | video prompt, on the 4 EXP-003 failures: A motion words / B remove "stripes" | **prompt was a major cause:** A 3/4, B 3/4 (EXP-003 0/4); B removes all stripes; A's "turn around" wording made a non-turning pose turn → next: B + pose-neutral motion sentence |
| [EXP-006](EXP-006_2026-11-28_neutral-prompt/result.md) | 2026-11-28 | B + pose-neutral motion sentence (failures first, then the rest) | **9/12 clean** (corrected: extra hand in the 3 caramel `w-turn-03` runs from frame 0; the jeans line in navy s222 is the real crease, OK) → prompt fix stands; frame-0 / stage-1 mismatch to fix before W5 v21 |
| [EXP-007](EXP-007_2026-11-28_frame0-selection/result.md) | 2026-11-28 | frame-0 candidates: image seeds × stage-1 prompt; can a score pick the good one? | defects are seed-dependent (extra hand, painted lines, sleeves); P1 arms sentence helps (extra hand 4/6 → 1/6); keypoint score does **not** see the extra hand → candidates + human choice |
| [EXP-008](EXP-008_2026-11-28_store-a-new-product/result.md) | 2026-11-28 | store A product (new model, printed T-shirt), EXP-006 setup | `look-02` 3/3; `w-turn-03` partial: garment ok, but cap and bag reinvented from the back → turning poses need a back photo |
| [EXP-009](EXP-009_2026-11-28_v21-split-flow/result.md) | 2026-11-28 | W5 v21 split flow end to end (3 products × 2 poses × 2 seeds) | **10/12 clean, 2 partial** (store A turn: accessories from the back); first frame chosen among 6 candidates → to be confirmed by the user |
| [EXP-010](EXP-010_2026-11-28_non-turning-poses/result.md) | 2026-11-28 | non-turning poses with the v21 flow (3 products × 5 poses, 1 seed) | **1/5 validated** (`w-side-05` 3/3); `w-side-04` end turn not followed (re-cut); `m-side-04` crossed arms → three hands at frame 0 (isolated); `w-walk-01` motion not followed (rejected); `m-side-05` partial |
| [EXP-011](EXP-011_2026-11-28_w-side-04-recut/result.md) | 2026-11-28 | `w-side-04` cut before its end turn (100 frames) | follows the skeleton **3/3** → validated; the bag issue (caramel, store A) is a product/pose mismatch, not generation (user) |
| [EXP-012](EXP-012_2026-11-28_pose-prescreen/result.md) | 2026-11-28 | pre-screen the 131 source videos for frontal windows (keypoints only) | 2 videos at 5.2 s, 10 at 4.5 s; most turn before 5 s; 3 windows chosen |
| [EXP-013](EXP-013_2026-11-28_prescreened-poses/result.md) | 2026-11-28 | test the 3 pre-screened poses (4.5-4.7 s) | **3/3 approved**: `w-shift-02` (free hands only), `w-shift-03`, `m-shift-01`; H3 rounds the length up → snapped down |
| [EXP-014](EXP-014_2026-11-28_store-a-product-sweep/result.md) | 2026-11-28 | 8 store A products × the 6 approved poses (edge cases, accuracy) | free-hands products **48/48** after first-frame choice; the bag product fails only on the 2 free-hands poses (rule → automatic warning); new edge case: feet together → extra foot at frame 0 |
| [EXP-015](EXP-015_2026-11-29_colour-drift/result.md) | 2026-11-29 | colour/light drift: per-frame background gain to the video's own frame 0 (post-process, 48 upscaled videos) | background −10.3 → −1.6 levels (48/48 ≤ 3), white balance kept; person may stay slightly darker on low-motion poses; waiting for the user |
