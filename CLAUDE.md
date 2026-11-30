# Fashion pose-to-video

Short fashion catalog videos with motion transfer in ComfyUI.
Project folder: `E:\dev\Fashion-pose-to-video` (replaces the old `E:\dev\Image Studio\motion`).
The user speaks Portuguese: talk to them in Portuguese. Everything in the repository (docs, code, workflow labels, CHANGELOG) is in English.

## Folder layout (since 2026-11-27, CHANGELOG #70)
- `00_docs\` — `plans\` (current: `plan-2026-11-27-pose-catalog-and-inputs.md`, PT reading copy `.pt.md` not versioned), `research\`, `decisions.md` (one line per decision), `troubleshooting.md` (known problem → cause → fix + untested ideas: **update it whenever a new problem or fix appears**).
- `01_pipeline\workflows\` — all `build_*.py` + `*_api.json` together (builds import earlier versions); UI workflows in `ui\production\` (the 3), `ui\tools\` (W7), `ui\archive\` (old/tests).
- `01_pipeline\scripts\` — `catalog.py`, `generation_report.py`, `generation_review.py`, `pose_compare_page.py`, `W4_*.py`, `convert_kandinsky_sr.py`.
- `02_library\` — source of truth for inputs: `poses\` (skeletons + `catalog.csv` with status), `products\<product>\` (`meta.json`, description; images not versioned), `models\` (future).
- `03_references\pose-videos\` — reference videos and `ecommerce\` clips (not versioned, README only). To use one in ComfyUI, copy it to `input\motion\sources\`.
- `04_experiments\EXP-<nnn>_<date>_<slug>\` — every test: `plan.md` (written first), `runs.csv`, `result.md`; `reviews\` local only. See `04_experiments\README.md`.
- `05_approvals\approvals.csv` — what was approved, by whom, when, evidence.
- `docs\media\` — example video, GIF and images used in the README.
- ComfyUI side: `input\motion\poses\` (W5 pose list: look-02 + candidates), `input\motion\poses_parked\rejected|untested\`, `input\motion\products\`, `input\motion\sources\`, `input\motion\_archive\`; `output\motion\production\`, `output\motion\experiments\`, `output\motion\_archive\` (old W2…W6 v1, W5_v1…v19, catalogo, producao), `output\motion\reports.html`.
- The old empty folder `3 - Assets\referencias de pose\` could not be removed (in use by a session): delete it when no session runs there.

## Goal
Extract the motion (pose) from reference videos and apply it to a photo of a model wearing an e-commerce garment, producing short videos. Phase 1 is 100% local (no paid credits). Seedream/API only in a future phase.

## Working rules
- NEVER run workflows (no POST /prompt, no "Run"). Claude builds and saves; the user runs them manually and reports back.
- Use NATIVE ComfyUI nodes (do not install custom nodes) and start from the installed official templates.
- Cheap resolution (480p) for tests; high quality only after approval.
- Model downloads only with authorization.
- **Version, never overwrite:** a change to an existing workflow = new file `_v2`, `_v3`… (in ComfyUI, in the API copy and in `build_*.py`).
- **Log every change in `CHANGELOG.md`** (what, where, before → after, why), newest entry on top, in English.
- Videos/images the user asks for also go in the chat (SendUserFile).
- **Every generation (W5 run) gets a report:** product image | original pose video | skeleton | generated video, side by side and in sync (`generation_report.py <name> <pose> <product>` → `report.mp4` in the generation folder + local index `output/motion/reports.html`; then `generation_review.py <name>` → `review_sheet.jpg` + flags). Names are relative to `output/motion/` (`production/…` or `experiments/EXP-…/…`). Tests write to `output/motion/experiments/EXP-<nnn>_…/<product>__<pose>__s<seed>/` (override W5 node 2 `string_a` to `motion/experiments/EXP-…/` when queuing). Local only: the original pose videos are third-party.
- **Every comparison (version A vs B, before vs after) becomes a SIDE-BY-SIDE VIDEO playing simultaneously, with labels** (`W4_compare_versions.py` / `W4_side_by_side.py`), plus a zoomed side by side when detail matters. Only after ComfyUI is idle (nothing heavy while it renders).

## Repository
- **No brand, store, product name, product code or store URL in the repository** (public). Use aliases: products by description (`printed-dress-bag`…), stores as `store A/B/C`, pose sources as `src-…`. The real names and URLs live only in the local, gitignored `02_library/products/_sources.local.csv`. Same for experiment folder names and share folders.
- Public GitHub: https://github.com/LuanVelo/fashion-pose-to-video (branch `main`). `README.md` is the public documentation: keep it up to date (workflows, models, examples in `docs/media/`).
- Never commit models or the videos in `03_references/` (see `.gitignore`). After each CHANGELOG entry: commit + push.

## Environment
- GPU RTX 4090 24 GB, Windows.
- ComfyUI Desktop, instance **cfui01**: `D:\Comfy-Desktop\ComfyUI-Installs\cfui01` — version 0.46.2, at http://127.0.0.1:8188. Zero custom nodes.
- venv Python: `D:\Comfy-Desktop\ComfyUI-Installs\cfui01\ComfyUI\.venv\Scripts\python.exe` (use with `-I -X utf8`).
- Shared models: `D:\Comfy-Desktop\ComfyUI-Shared\models` (also used by the portable install in `E:\dev\ComfyUI_windows_portable`).
- Input/Output: `D:\Comfy-Desktop\ComfyUI-Shared\input` and `\output`, subfolders `input\motion\` and `output\motion\`.
- UI workflows saved in: `D:\Comfy-Desktop\ComfyUI-Installs\cfui01\ComfyUI\user\default\workflows\` (prefix `motion_`).
  **Only the production workflows stay in ComfyUI.** Test/old versions go to `01_pipeline\workflows\ui\archive\` (and leave ComfyUI); a copy of the production ones lives in `01_pipeline\workflows\ui\production\`.
- Official templates: `...\cfui01\ComfyUI\.venv\Lib\site-packages\comfyui_workflow_templates_json\templates\`
- Building a UI JSON without running: load the API JSON in the frontend (browser at 127.0.0.1:8188, `app.loadApiJson`, or load an existing UI and edit it), arrange, and save with `api.storeUserData('workflows/<name>.json')`. Then check that `graphToPrompt()` matches the generator's API JSON.

## Available models
- Full MiniMax H3 (ref2va, fl2va, turbo LoRAs 4/8 steps, qwen3vl_32b text encoder, video/audio VAEs) — also used by the h3_* and vovo_* workflows.
- Flux 2 Klein 9B base + qwen_3_8b (image editing/variation). Klein 9B **KV distilled** fp8 (4 steps, CFG 1, `FluxKVCache`) downloaded 2026-11-23 for the W5 v18 speed test (#54).
- Downloaded for this project: sdpose_wholebody_fp16 (checkpoints), rt_detr_v4-x-hgnet_fp16 (diffusion_models), minimax_h3_fun_controlnet_union_pruned_int8_convrot (model_patches), minimax_h3_video_vae_fp16 (vae), flux2-vae (vae), RelayVSR x2 + flash VAE.
- Plan B NOT downloaded: Wan Animate 2 (~26 GB, template video_wan_animate2) and Qwen Image Edit 2511 (~31 GB).
- The README has the full table with original links.

## Production flow (3 workflows in ComfyUI + stage 4 colour match in Python, English since 2026-11-22, CHANGELOG #38, #98)
1. **`motion_W1_extract-pose_v3`** (PRODUCTION 1/3, `build_W1_v3.py`): reference video + pose name + clip in seconds (start, length 5.2 s) → cut by fps (ComfyMathExpression) → 124 frames → SDPose without face, with head → `output/motion/catalog/<pose>/` (pose_*.mp4, original_*.mp4, keyframes). Then `catalog.py pose <pose>` copies to `input/motion/poses/<pose>/pose.mp4` + `original.mp4`. **Bug (ComfyUI 0.46.2, #68): the clip start is ignored** (`VideoFrameSample` decodes from the file start, dropping the `VideoTemporalCrop` trim) → always feed a pre-cut clip with start 0 (e.g. `input/motion/sources/<pose>_clip.mp4`) until a W1 v4 fixes it.
2. **W5 v21 = two workflows** (PRODUCTION 2/3 since 2026-11-28, approved by the user after EXP-009, CHANGELOG #79; `build_W5_v21.py` builds both API JSONs from the v20 graph):
   - **`motion_W5_frame0_v21`** (stage 1 only, ~5 s): reframed product + skeleton frame 0 → first frame 1088×1920 → `output/motion/frame0/<product>__<pose>/s<seed>/`. v20 stage-1 prompt + "arms, hands and legs exactly as in image 2 … exactly two arms and two hands" (EXP-007). Run several image seeds (node 120) and **choose one by eye** (extra hand, painted lines, wrong sleeves, extra accessories, hand in pocket).
   - **`motion_W5_video_v21`** (stage 2 only, ~3.5 min): chosen first frame (LoadImage node 250, `input/motion/frame0/<product>__<pose>__s<seed>.png`) + reframed product + `pose.mp4` → `output/motion/video/<product>__<pose>/<run>/`. Video prompt = EXP-006 (no "stripes", no "stands", "She follows the pose guide exactly, with a calm confident expression.").
   - **Flow script `01_pipeline/scripts/run_product.py`**: `prep <product> <photo> <pose…>` (photo keypoints + `reframe_product.py` keypoint mode, eyes + ankles; poses need `input/motion/poses/<pose>/keypoints.json`) → `frame0 <product> <pose> 6` (candidates + `candidates.html`) → `video <product> <pose> <frame0 seed> [video seeds]` (+ `generation_report.py`, `generation_review.py`, `detail_sheet.py`). Prep files in `input/motion/prep/<product>/`.
   - W5 v20 (`motion_W5_quality_v20`, one workflow) is archived in `01_pipeline/workflows/ui/archive/` and removed from ComfyUI.
3. **`motion_W6_upscale_v3`** (PRODUCTION 3/3, `build_W6_v3.py`): RelayVSR x2 from `input/motion/production/<name>.mp4` → same production folder (video_2x 1792×3200, video_1080x1920). ~1 min. Batch: `upscale_batch.py <src folder> <tag>` → `output/motion/upscale/<tag>/<name>/` (#94; EXP-014 done 2026-11-29).
4. **Colour match** (PRODUCTION stage 4 since 2026-11-29, EXP-015 approved, #96–#98; Python, CPU, no ComfyUI): `color_batch.py <tag>` (or `color_match.py <video> <video> <out> --mode=bg`) → `video_1080x1920_color_v3.mp4` next to each upscaled video. Per frame and channel, gain = background of frame 0 ÷ background of the frame (border strips, pixels near the frame-0 background colour), **no smoothing since #99** (v2 smoothed 12 frames and left a blink: W5 flash at frames 0–3, W6 block step at frame 16); fixes the video model's darkening, the start blink and white-balance drift.
- Side tool (TEST, not part of the motion flow): **`motion_W7_image-sr_v3`** (x2) and **`motion_W7_image-sr-x4_v2`** (x4) — Kandinsky ImageSR 2.0 still-image upscale, native nodes, model converted by `convert_kandinsky_sr.py` (one file per timestep: t0.15 x2, t0.244 x4). Inputs `input/image-sr/`, outputs `output/image-sr/x2|x4/`. Not for video (no temporal consistency). CHANGELOG #60–#64.
- `01_pipeline\scripts\catalog.py` = output→input bridge (ComfyUI only lists files in `input`): `pose`, `upscale`, `compare`, `list`. Never deletes; the previous file becomes `.previous-<date>`.
- The Portuguese production versions (W1 v2, W5 v10, W6 v2, `catalogo.py`) are superseded; their outputs went to `output/motion/_archive/catalogo/` and `output/motion/_archive/producao/`.

## Inputs to prepare
- Videos: 1 person, full body, static camera, good light, ≥5 s, ideally 24 fps, 9:16.
- Product: front full-body photo, back (if the video has a turn), close-up of print/logo.

## Open items (decided by the user, not started)
- ~~Colour and light of the generated video~~ **Solved 2026-11-29 (EXP-015, approved, CHANGELOG #96–#97):** the video drifts darker from its frame 0; `color_match.py --mode=bg` (default) / `color_batch.py <tag>` after W6 brings each frame's background back to frame 0 (−10.3 → −1.6 levels, white balance kept). Possible follow-up (not planned): a person tone step if the person still looks darker on low-motion poses; the cause in generation (prompt background) untested.

## Current state (2026-11-28)
- **EXP-014 (2026-11-29, CHANGELOG #86): 8 store A products × 6 poses = 46/48 (user)**, free-hands products 42/42; failures = bag product on the 2 free-hands poses → `run_product.py` `hands_warning` (product `meta.json` `holds_object` × `catalog.csv` `free_hands_only`). Tools: `frame0-batch`, `progress_page.py` (live card `OUT/motion/video/EXP-014_status.html`). Share folders: `OUT/motion/share/EXP-014_store-a*` (the `_report` one includes third-party originals: internal only).
- **Approved poses (6):** `look-02`, `w-side-05`, `w-side-04` (cut, 4.2 s)*, `w-shift-02` (4.5 s)*, `w-shift-03`, `m-shift-01` (4.7 s) — * products with free hands only (CHANGELOG #85). New poses: `pose_scan.py` + `pose_prescreen.py` over the 131 local source videos (EXP-012), then W1 v3 with length override. Cap/hat changes on head turns accepted (model bias).
- **Production W5 = v21 split** (EXP-009: 3 products × 2 poses × 2 seeds, 10/12 clean, 2 partial = store A turn, cap/bag changed from the back → turning poses need a back photo). Lessons of EXP-001…009 (`04_experiments/`): seed luck is large; reframe the product to the pose (not the skeleton to the product); the old video prompt asked for "stripes" and fought turns; frame-0 defects are seed-dependent → candidates + human choice; keypoint score and the review flags do not see extra hands, and the flags fail on light garments on white. Visual approval stays human (user's rule). EXP-010 (non-turning poses, CHANGELOG #80): `w-side-05` validated 3/3; `w-side-04` validated after a cut before its end turn (EXP-011, #81, `trim_pose.py`, video length follows the pose); `m-side-05` partial; `m-side-04` isolated (crossed arms → three hands at frame 0); `w-walk-01` rejected. `normalize_pose.py` scales poses that fill the frame. Rule (user): poses with both hands on the body are not for products holding a bag (request mismatch). Next: test `m-side-03`/`w-hands-02`/`w-side-01`, crossed-arms case, back photos for turns, more products.

## History (2026-11-22)
- **Production W5 = v20** (v19 approved by the user, CHANGELOG #57/#58), ~4.9 min (+47 s W6). Example: `output/motion/_archive/W5_v19/caramel-tank-jeans_look-02/video_00001_.mp4`. Previous: v16 (#48, 8.4 min, klein base 28 steps), `output/motion/_archive/W5_v15/caramel-tank-jeans_look-02/video_00001_.mp4`. Previous quality base: W5 v9 (#31), `output/motion/_archive/W5_v9/regata-caramelo-jeans_look-02_q9/video_00001_.mp4` (20 steps, ~27 min, slightly sharper face).
- W6 v2 upscale of the v9 video ran fine (#34): `output/motion/_archive/producao/regata-caramelo-jeans_look-02/` (video_2x, video_1080x1920, side-by-side videos).
- W6 v3 ran (#51, 47 s) on the v15 video: clearly sharper face/curls/knit at 1080×1920 → keep the upscale in the fast flow. W1 v3 ran in a 30-clip batch (#68); W5 v20 = the v19 graph (ran). Suggested next: W1 v3 for new poses → `catalog.py pose <pose>` → W5 v20 → W6 v3; confirm v20 with another product (print/logo: the product reference is now 2 MP).
- Test history (W1 v1, W2, W3a, W5 v1–v10, W6 v1/v2): see CHANGELOG.md. Key lessons: description text beats image 1 (leave it empty); `flux2-vae` full decoder; 896×1600 is the local sweet spot (1088×1920 changes the garment, 59 min); never remove the head from the skeleton (v8: lines drawn on clothes); upscale does not fix face defects; a bag carried in the hand disappears in the video; ComfyUI 0.46.2 occasionally throws IndexError in free_memory on VAEDecode (re-run).
- Face research: `00_docs\research-eyes-pose-h3.md` (plan A loosen the ControlNet = done in v9 → B head retargeting, translation only → C second face pass with H3's native inpaint).
- Reference video not yet used in production: `03_references\referencias de pose\pozze_black-friday_DfEy39VA9dX.mp4` (720×1280, 30 fps, 11 s; back turn; cut at the thigh).
- **Speed work (CHANGELOG #39–#48):** W5 v12–v15 (tests, in `01_pipeline/workflows/ui/archive/`, outputs `output/motion/_archive/W5_v12..v15/`) → v15 approved and promoted as **W5 v16**: ~27 min → **8.4 min** end to end. Lessons: turbo LoRA + ControlNet 1.0 paints the skeleton on the body (fix: strength 0.6, end 0.5); native INT8 attention (`ModelAttentionBackend` → `comfy kitchen attention`) ≈ SageAttention, ~2× on H3, ~1.6× on FLUX, no visible change, nothing to install. W5 v17–v19 (#52–#57): sparse attention on H3 (~20 s), klein 9B KV distilled first frame (3 min → 3 s; needs skeleton 2 MP + prompt "pose only from image 2", else it copies the product pose) → v20. Next speed candidates: split W5 into a first-frame batch + a video batch for catalogs (no model swaps, approve frame0 before the video); sparse start 0.0.
- Pose `look-02` in the catalog (`input/motion/poses/look-02/pose.mp4`) = the v9 skeleton (no `original.mp4`).
- **Pose catalog (2026-11-27, CHANGELOG #66–#68):** 26 new skeletons from store B/store C product videos (5.2 s, 124 frames), named `<w|m>-<turn|side|hands|shift|walk>-<nn>`, in `input/motion/poses/<pose>/` (pose.mp4 + original.mp4 + keyframes) and, skeletons only, in the repo at `02_library/poses/` (+ `catalog.csv`, contact sheet). Originals are third-party: local only, never in the repo. Local review/source files (gitignored): `03_references/pose-videos/ecommerce/` (`manifest.csv`, `review.json`, `review_clips_5.2s.json`, `review_clips_3s.json` = 94 clips of 3 s kept for a future 3 s flow, `review_pose_plan.json` = pose ↔ source clip). User's rule: test with the 5.2 s poses only for now. Local comparison page: `pose_compare_page.py` → `input/motion/poses/compare.html`. The W1 batch was run by Claude on the user's explicit request (exception to "never run workflows").
- **W5 with the new poses (2026-11-27, CHANGELOG #69): NOT working reliably.** Stage 2 changes the garment and paints the skeleton lines as stripes with most new skeletons; it depends on pose AND product (`look-02` fails with the navy polo product `input/motion/products/navy-polo-jeans_front.png`). Skeletons now cropped to 9:16 (576×1024, 4:5 kept as `.previous-…`); local folders `input/motion/poses/` (7 candidates + look-02), `poses_parked/rejected/` (5), `poses_parked/untested/` (14). Not the cause (1 seed each): aspect ratio, CN 0.45, skeleton 80%, CN end 0.25, turbo off. The user stopped the trial-and-error chain: **follow the approved plan `00_docs/plans/plan-2026-11-27-pose-catalog-and-inputs.md`** (PT copy `.pt.md`): 3 video seeds per condition (node 221), full review (every 8th frame + `generation_review.py` flags), always comparisons, one hypothesis at a time. Phase 2 = baseline 2 products × (`look-02`, `w-turn-03`) × 3 seeds. Input standardization = a Python prep step before ComfyUI.
- Next: plan phases 2 → 4; W1 v4 with the start bug fixed; more 5.2 s poses need sources with longer takes.
