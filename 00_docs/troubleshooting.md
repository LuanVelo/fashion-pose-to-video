# Troubleshooting: known problems, fixes and untested ideas

What goes wrong in this pipeline, why, and what to do. One row per problem. **Status** says how sure we are:
- **Fixed**: the cause was removed in the production flow (W1 v3 → W5 v21 → W6 v3, `run_product.py`).
- **Workaround**: the problem can still happen; the row says how to avoid or recover from it.
- **Rule**: a limit of the method; the fix is to not ask for it (choose another pose/photo).
- **Open**: seen, not solved.

Evidence points to `CHANGELOG.md` entries (#nn) and experiments (`04_experiments/EXP-nnn`). Ideas that were never tested are in the last section, kept apart on purpose.

---

## 1. Garment and accessories

| Symptom | Cause | Fix / what to do | Status | Evidence |
|---|---|---|---|---|
| Skeleton lines painted on the clothes as stripes, seams or "sleeves" | ControlNet too strong (turbo LoRA + strength 1.0), or the word "stripes" in the video prompt | ControlNet strength 0.6 / end 0.5; video prompt without "stripes" | Fixed | #41–#43, EXP-005 (#75) |
| Skeleton drawn on the clothes after removing the head from the skeleton | Fun ControlNet *union* reads a headless skeleton as a line/edge map | **Never remove the head** (`draw_head=True`) | Fixed (rule kept) | #28 |
| Garment changes (tank top → sweater, shirt → skirt) | Video at 1088×1920: H3 ignores the first frame and the reference at that size | Video at **896×1600** | Fixed | #21, #23 |
| Garment taken from an old text instead of the photo | The garment description text wins over the image | Leave the description empty; the photo is the only source | Fixed | #5 |
| Garment changes with a new pose; stripes in turns | Skeleton and product photo framed differently (scale, position) | **Reframe the product photo to the pose** (`reframe_product.py`, keypoint mode: eyes + ankles) | Fixed | EXP-002/003 (#72–#73) |
| Hat / cap / bag reinvented when the model turns her back or head | No view of the back or side of the accessory; model bias | Accepted for now (user). Real fix: a back/side photo of the product | Rule | EXP-008, EXP-013/014 |
| Bag floats, changes shape or vanishes | Product held in the hand + pose that moves that hand (hands to hips/chest) | Don't combine: product `meta.json` `holds_object` × pose `free_hands_only`; `run_product.py` prints a WARNING | Rule (warned) | EXP-011, EXP-013, EXP-014 (#86) |
| Video darker than the chosen first frame (mostly the background) | Frame 0 matches the still; the video model then drifts slowly darker (background −10, person −11 levels of 255 by the middle, product-dependent) with a small white-balance shift | **`color_match.py --mode=bg`** (default) / `color_batch.py <tag>` after W6: per-frame gain bringing the background back to the video's own frame 0 (−10.3 → −1.6, 48/48 within 3 levels, neutral). The older white-point gain to the still fixed only half and warmed the image (not used) | Fixed (post-process) | EXP-015, #95–#97 |
| Clip blinks at the start (first frames brighter, then a small drop near 0.7 s) | Two fast changes from generation: W5 darkens frames 0–3 by up to 20 levels after the still; W6 (RelayVSR, blocks) leaves a 2–8 level step at frame 16 in 45/48 videos. The colour match v2 smoothed its gain over 12 frames and could not follow them | `color_match.py` per-frame gain (`--smooth=1`, default since #99) → `color_v3` (background step ≤1.1 levels). The person still drops ~6 levels in the first frames (it darkens more than the background). Untested: fix W6 block boundary, or start the video model one frame later | Fixed (post-process) | #99 |
| Small redraws (sandal straps, bag pattern, print moving a little) | Normal video model drift | Not a defect at normal playback; noted, not failed | Accepted | EXP-014 phase 1 |
| Dark wide trousers / jumpsuit look like a long skirt for a moment | Dark wide fabric hides the leg separation | Accepted (user passed it); watch it in review | Open (minor) | EXP-014 |

## 2. First frame (stage 1, FLUX.2 klein)

Most visible defects are decided here, and a first frame costs ~5 s versus ~3.5 min for the video. **Always generate candidates and choose one by eye** (`run_product.py frame0` / `frame0-batch`, 6 candidates; 12 if none is clean). Never accept a known defect.

| Symptom | Cause | Fix / what to do | Status | Evidence |
|---|---|---|---|---|
| Extra hand (one in the pocket/on the body + one where the skeleton is) | The photo pose and the skeleton's frame 0 disagree; the model keeps both | Stage-1 sentence "arms, hands and legs exactly as in image 2 … exactly two arms and two hands" + choose a candidate; **count hands at full resolution** | Workaround | EXP-007 (#77–#78), EXP-014 phase 6 |
| Extra foot | Photo with feet together + pose starting with feet apart (`w-side-05`) | More candidates (up to 12); worst with short dresses, trousers, jumpsuits | Workaround | EXP-014 phase 2 |
| Three hands with crossed arms | Crossed arms at frame 0 hide which hand belongs where | Pose `m-side-04` isolated; the pre-screen rejects crossed arms | Rule | EXP-010 (#80) |
| Long sleeves instead of 3/4, invented wristband, tattoo, extra bracelets | Stage-1 variation per seed | Reject the candidate | Workaround | EXP-007, EXP-013 |
| Heel instead of flat sandal | Stage-1 variation per seed | Reject the candidate | Workaround | EXP-014 |
| First frame copies the photo's pose, not the skeleton | Distilled klein (KV) with a 4 MP product reference | Product 2 MP + skeleton 2 MP + "pose only from image 2" in the prompt | Fixed | #55–#57 |
| Hair or feet cut by the frame; face on the neck | Skeleton fills the frame or was scaled to the product | `normalize_pose.py` (pose to the working framing: eye line 0.145, ankles 0.875); reframe the photo, not the skeleton | Fixed | EXP-002, EXP-010 |
| Blurry first frame at 1:1 | Reduced VAE decoder (`full_encoder_small_decoder`) | `flux2-vae` (full decoder) | Fixed | #13–#15 |

## 3. Motion

| Symptom | Cause | Fix / what to do | Status | Evidence |
|---|---|---|---|---|
| The end of the pose is not followed (turn to profile/back) | Turns are not followed without a back reference | Cut the pose before the turn (`trim_pose.py`); the video gets shorter at real speed | Workaround | EXP-011 (#81) |
| Walking pose not followed; model leaves the frame | Walk-in / depth movement | Reject walking poses (pre-screen rule) | Rule | EXP-010 |
| The video turns around on a pose that never turns | Motion words in the prompt ("turn around") | Pose-neutral motion sentence: "She follows the pose guide exactly…" | Fixed | EXP-005/006 (#75–#76) |
| Last 11–16 frames unguided | MiniMax H3 rounds the length UP to its frame grid (100 → 107, 108 → 124) | `run_product.py` snaps the length DOWN to the grid (17 t − 12) | Fixed | EXP-013 (#85) |
| Pose stretched (slow motion) | Clip shorter than 5.2 s resampled to 124 frames | W1 with length override (`round(length × 24)`); video length follows the pose | Fixed | EXP-013 |

## 4. Face and image quality

| Symptom | Cause | Fix / what to do | Status | Evidence |
|---|---|---|---|---|
| Deformed, changing face | Face too small (~100 px wide at 704×1248) | Video at 896×1600 | Fixed | #17–#23 |
| Cross-eyed / misplaced eyes | ControlNet active until the end | ControlNet `end_percent` 0.7 (now 0.5 with turbo) | Fixed | #29–#30 |
| Face artifacts stay after upscale | Upscale doesn't fix generation defects | Fix in the generation; W6 only sharpens | Rule | #25 |
| Face changes mid-video in a few runs | Seed-dependent | Another video seed | Workaround | EXP-010 |
| 68 face landmarks in the skeleton | No effect on the face | Skeleton without face points, with head | Settled | #18–#19 |

## 5. Poses (sourcing and catalog)

| Symptom | Cause | Fix / what to do | Status | Evidence |
|---|---|---|---|---|
| Most e-commerce clips fail | They turn to the back before 5 s, cut to close-ups, walk | Pre-screen the source videos by keypoints before generating (`pose_scan.py` + `pose_prescreen.py`) | Fixed (process) | EXP-012 (#85) |
| A "side" pose turns after all | The earlier limb-colour facing check was wrong | Check original + skeleton every 12 frames, or the pre-screen | Fixed (process) | #82, #84 |
| Clip start ignored in W1 v3 | ComfyUI 0.46.2: `VideoFrameSample` drops the `VideoTemporalCrop` trim | Pre-cut the clip so it starts at 0 s | Workaround (until W1 v4) | #68 |
| Model enters the frame at frame 0 | Clip starts too early | Re-cut from a later second | Workaround | EXP-010 |

## 6. ComfyUI, speed, tooling

| Symptom | Cause | Fix / what to do | Status | Evidence |
|---|---|---|---|---|
| Occasional `IndexError` in `free_memory` during VAEDecode | ComfyUI 0.46.2 bug | Run again | Workaround | README |
| Video 59 min instead of ~18 | 1088×1920 offloads VRAM to RAM | 896×1600 | Fixed | #21 |
| Slow video (~27 min) | 20 steps, standard attention | Turbo LoRA 8 steps + native INT8 attention + sparse attention (~3.5 min) | Fixed | #39–#53 |
| Slow first frames when many products (~4 min/product) | One product at a time → model reload | `run_product.py frame0-batch` (whole phase queued, ~2×) | Fixed | EXP-014 |
| Image SR x4 fills 24 GB and crawls | VAE decode of a 16 MP output | x4 only for inputs ≤ ~600 px; otherwise x2 | Rule | #65 |
| ComfyUI doesn't list an output file | ComfyUI only lists `input/` | `catalog.py` copies outputs to `input/` (never deletes) | Fixed | README |

## 7. Review pitfalls (human and Claude)

| Pitfall | What to do | Evidence |
|---|---|---|
| Automatic flags (`generation_review.py`) false on light garments on white, blind to extra hands | Use the flags only as a hint; the gate is the human review | EXP-009 |
| Keypoint score does not see an extra hand | Count hands by eye at full resolution | EXP-007 |
| Stills/crops over-flag small redraws | FAIL only what is clearly visible at normal playback | EXP-014 phase 1 |
| A defect on frame 0 is copied into every video seed | Fix the first frame, not the video seed | #77 |
| A seed result is luck | Compare with ≥ 3 seeds before concluding (one hypothesis at a time) | EXP-001 |

---

## 8. Untested theories and open questions

Not proven. Test one at a time, with a plan (`04_experiments/README.md`), before relying on them.

| Idea | Why it might help | Notes |
|---|---|---|
| Fix the drift at its cause: prompt "plain white/off-white background, same light as <Picture 1>" instead of "light grey" | Would remove the darkening without post-process | The post-process (EXP-015) already fixes it; needs new video runs |
| Match the product's feet to the pose in the prep step (reframing per leg, or choose poses whose frame-0 feet match the photo) | Would remove the extra foot without extra candidates | From EXP-014 (`w-side-05`) |
| Automatic hand/foot count on the first frame (SDPose on the generated frame: number of wrists/ankles, hands off the body) | Removes the most common human-review miss | The keypoint score alone did not see it (EXP-007); a count might |
| Back (and side) photo of the product as a second reference | Would keep caps, bags and the back of garments in turns | Needed to approve turning poses (`w-turn-03` works with that limit) |
| Close-up face reference / second face pass (H3 native inpaint) | Sharper, more stable faces | `00_docs/research/research-eyes-pose-h3.md` plan B/C |
| Second H3 pass at 1088×1920 with partial denoise over the 896×1600 video | More detail without the garment change of a direct 1088×1920 run | Idea from #25, never run |
| Poses with crossed arms: start the clip after the arms uncross, or a dedicated stage-1 prompt | Would bring back `m-side-04` | Isolated case (#80) |
| Product-to-pose matching by frame-0 similarity (photo pose vs pose frame 0) | Fewer first-frame defects; automatic pose choice per product | Candidate rule from EXP-010 |
| 3 s clips (94 kept in `review_clips_3s.json`) | Many more poses from the same sources | User: 5.2 s only for now |
| W1 v4 with the start bug fixed (trim after sampling, or a native workaround) | No pre-cutting of clips | Bug #68 |
| Tiled VAE for image SR x4 on large inputs | x4 on images > 600 px | #65 |
