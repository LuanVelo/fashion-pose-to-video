# Decisions

One line per decision: date, decision, why, where it is detailed. Newest on top. (What changed in files goes to `CHANGELOG.md`; approvals of deliverables go to `05_approvals/approvals.csv`.)

| Date | Decision | Why | Details |
|---|---|---|---|
| 2026-11-29 | No brand, store, product name/code or store URL in the public repo: aliases only (store A/B/C, descriptive product slugs, `src-…`); real names in the local gitignored `_sources.local.csv`; git history not rewritten | naming third-party brands/products could become a problem; repo stays public (user) | CHANGELOG #89 |
| 2026-11-28 | Product holding an object (bag) + pose that needs free hands → the flow warns (`run_product.py` prep/frame0/video, review card); not a pose or generation failure | object vanished in `w-side-04` × printed dress (bag) (user, EXP-014) | product `meta.json` `holds_object`, pose `catalog.csv` `free_hands_only` |
| 2026-11-28 | Approved poses: `look-02`, `w-side-05`, `w-side-04`*, `w-shift-02`*, `w-shift-03`, `m-shift-01` (* products with free hands only) | EXP-009…013, user review | catalog.csv, CHANGELOG #85 |
| 2026-11-28 | A cap/hat that changes when the head turns is accepted (model bias; side/back references are out of scope) | user | EXP-013 |
| 2026-11-28 | Poses of ~4.5-5 s are accepted (video length follows the pose); new poses come from the keypoint pre-screen | most sources turn before 5.2 s | EXP-012 |
| 2026-11-28 | Approved pose list = poses that do not turn: `look-02`, `w-side-05`, `w-side-04` (cut). `w-turn-03` works but stays out | no turns for now (user) | catalog.csv, CHANGELOG #83 |
| 2026-11-28 | `m-side-03`, `w-hands-02`, `w-side-01` not used | they turn to the back in the second half; cut before the turn they would last only 2-2.5 s | catalog.csv, CHANGELOG #82 |
| 2026-11-28 | A pose that puts both hands on the body is not matched with a product holding an object in the hand (bag); a bag that floats or changes there is a request mismatch, not a generation defect | the hand cannot be on the hips and hold the bag (user, EXP-011) | EXP-011 result, CHANGELOG #81 |
| 2026-11-28 | A pose whose end does something the flow cannot follow (e.g. a turn) is cut before it (`trim_pose.py`); the video is shorter, at real speed | `w-side-04` followed 3/3 once cut | EXP-011, CHANGELOG #81 |
| 2026-11-28 | Crossed-arm poses (`m-side-04`) isolated; walking pose `w-walk-01` rejected | three hands at frame 0; motion not followed | EXP-010, CHANGELOG #80 |
| 2026-11-27 | New folder structure: `00_docs`, `01_pipeline`, `02_library`, `03_references`, `04_experiments`, `05_approvals` | the project was hard to follow; tests, library and production were mixed | CHANGELOG #70 |
| 2026-11-27 | Every test is an experiment folder with a plan written first, 3 video seeds, full review, comparisons | ~20 single-seed runs gave contradictory conclusions | plan, CHANGELOG #69 |
| 2026-11-27 | Input standardization is a Python prep step **before** ComfyUI; ComfyUI only generates | deterministic checks, fail before spending GPU, same for 1 or 20 products | plan phase 3 |
| 2026-11-27 | Every W5 generation gets a report: product, original pose video, skeleton, generated | to see in practice what each generation does | CHANGELOG #69 |
| 2026-11-27 | Depth control (Depth Anything 3) postponed | may copy the original garment's silhouette; needs a 542 MB download | plan phase 4 (H-e) |
| 2026-11-27 | Pose skeletons are 9:16 (576×1024) like `look-02` | W5 renders 9:16; 4:5 skeletons were stretched | CHANGELOG #69 |
| 2026-11-27 | Use only the 5.2 s clips for now; 3 s clips kept apart | do not change the W1 → W5 flow while testing | CHANGELOG #67 |
| 2026-11-27 | Pose skeletons may be public; e-commerce originals never | originals are third-party | CHANGELOG #67, #68 |
| 2026-11-27 | Pose sources: fashion e-commerce (store B, store C) instead of stock video | stock video poses were not catalog-like | CHANGELOG #67 |
| 2026-11-22 | Production stays 100% local, native ComfyUI nodes only, no custom nodes | project goal phase 1 | CLAUDE.md |
| 2026-11-21 | A workflow change = a new version file; nothing overwritten | traceability | CHANGELOG (versioning rule) |
