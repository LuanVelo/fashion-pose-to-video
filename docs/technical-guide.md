# Technical guide

How the pipeline works, stage by stage: what goes in, which models run, which ComfyUI nodes do the work, the settings and why they were chosen, and how the scripts tie it together. Read it top to bottom once; after that, use the [settings reference](#10-settings-reference) and the [troubleshooting guide](../00_docs/troubleshooting.md).

**Contents**
1. [The idea](#1-the-idea)
2. [Architecture](#2-architecture)
3. [Environment](#3-environment)
4. [Stage 0 · Pose library](#4-stage-0--pose-library)
5. [Stage 1 · Product preparation](#5-stage-1--product-preparation)
6. [Stage 2a · First frame](#6-stage-2a--first-frame-w5_frame0_v21)
7. [Stage 2b · Video](#7-stage-2b--video-w5_video_v21)
8. [Stage 3 · Upscale](#8-stage-3--upscale-w6_upscale_v3)
9. [Stage 4 · Colour match](#9-stage-4--colour-match-color_matchpy)
10. [Settings reference](#10-settings-reference)
11. [Automation: `run_product.py`](#11-automation-run_productpy)
12. [Quality control](#12-quality-control)
13. [Design decisions](#13-design-decisions-and-why)
14. [Performance](#14-performance)
15. [Models and licences](#15-models-and-licences)

---

## 1. The idea

An e-commerce store has a **front, full-body photo** of a model wearing the product. It wants a **short catalog video** of the same model, same outfit, moving naturally. Filming every product costs time and money.

This project separates the two things a catalog video needs:
- **the motion**, extracted once from a reference clip as a **pose skeleton** and stored in a pose library;
- **the appearance** (model, garment, accessories), taken from the product photo.

Any product can then be combined with any pose of the library. Everything runs locally on one GPU, in ComfyUI, with native nodes only.

![Original clip, skeleton, generated video and upscale](media/example_4-stages.gif)

---

## 2. Architecture

```mermaid
flowchart TB
    subgraph S0["Stage 0 · Pose library (once per pose)"]
        R["Reference clip<br/>studio, full body, static camera"] --> W1["W1 · SDPose<br/>skeleton video"]
        W1 --> N["9:16 crop · keypoints ·<br/>normalize framing · trim"]
        N --> L[("Pose library<br/>pose.mp4 + keypoints.json")]
    end
    subgraph S1["Stage 1 · Product preparation (per product × pose)"]
        P["Product photo<br/>front, full body"] --> K["SDPose keypoints<br/>of the photo"]
        K --> RF["Reframe the photo to the pose<br/>(eyes + ankles)"]
        L --> RF
    end
    subgraph S2["Stage 2 · Generation"]
        RF --> F0["2a · First frame<br/>FLUX.2 klein 9B KV<br/>6 candidates, ~5 s each"]
        L --> F0
        F0 --> CH{"Human choice<br/>hands, feet, garment"}
        CH --> V["2b · Video<br/>MiniMax H3 + pose ControlNet<br/>~3.5 min"]
        RF --> V
        L --> V
    end
    subgraph S3["Stages 3–4 · Delivery"]
        V --> UP["3 · W6 · RelayVSR x2<br/>→ 1080×1920"]
        UP --> CM["4 · Colour match<br/>to the video's frame 0"]
        V --> QA["Report + review<br/>product · original · skeleton · generated"]
    end
```

**Why two generation stages.** A video model that must invent the first frame, follow a pose and keep a garment at the same time drifts. Here an image model first makes **one frame** that already has the right garment in the right pose (cheap: seconds), a person checks it, and only then the video model **animates from that frame** (expensive: minutes). Most visible defects are decided in the first frame, so choosing it is where quality is won.

**Workflows and scripts.** Each stage is a ComfyUI workflow, kept in three forms in the repo: the UI file (`01_pipeline/workflows/ui/production/*.json`), the API file (`*_api.json`) and the Python generator that writes it (`build_*.py`, the source of truth for each version). Python scripts in `01_pipeline/scripts/` prepare inputs, queue the workflows through ComfyUI's HTTP API and build the review material.

---

## 3. Environment

| Item | Value |
|---|---|
| GPU | NVIDIA RTX 4090, 24 GB |
| ComfyUI | 0.46.2 (ComfyUI Desktop), **no custom nodes** |
| Native nodes used | `SDPoseKeypointExtractor`, `SDPoseDrawKeypoints`, `MiniMaxH3*`, `FluxKVCache`, `ReferenceLatent`, `RelayVSRConditioning`, `VSRDecode`, `ModelAttentionBackend`, `BlockSparseAttention`, `ComfyMathExpression`, `VideoFrameSample`, `VideoTemporalCrop`, `ComfySwitchNode` |
| Disk | ~69 GB of models ([list](../README.md#models-download)) |
| Scripts | run with ComfyUI's own Python: `python -I -X utf8 <script>` (needs `av`, `Pillow`, `numpy`, `torch`, all shipped with ComfyUI) |

ComfyUI only lists files from its `input/` folder and writes to `output/`. All project files live under `input/motion/` and `output/motion/`:

```text
input/motion/
├── poses/<pose>/            pose.mp4 · original.mp4 · keypoints.json · keyframes/   ← the pose library
├── products/<product>_front.png                                                     ← product photos
├── prep/<product>/<pose>.png                                                        ← photo reframed to each pose
├── frame0/<product>__<pose>__s<seed>.png                                            ← chosen first frames
└── sources/<pose>_clip.mp4                                                          ← pre-cut reference clips
output/motion/
├── catalog/<pose>/          W1 output
├── frame0/<product>__<pose>/s<seed>/frame0_*.png + candidates.html                  ← first-frame candidates
└── video/<product>__<pose>/s<f0>-v<seed>/  video · report.mp4 · detail_sheet.jpg     ← videos + review material
```

---

## 4. Stage 0 · Pose library

A pose is a **skeleton video**: 24 fps, 576×1024 (9:16), 4.2–5.2 s, plus the keypoints of every frame. It is made once and reused for every product.

### 4.1 Choosing source clips

Good sources are studio product videos: one person, plain backdrop, static camera, full body in every frame. Most of them turn to the back within a few seconds or cut to a close-up, so candidate windows are found automatically before any generation:

| Script | What it does |
|---|---|
| `pose_scan.py` | runs SDPose (same model as W1) on every source video at 6 fps and stores the keypoints (~20 s per video, no generation) |
| `pose_prescreen.py` | slides a window of N seconds over each video and keeps only windows that pass every rule below, ranked by a neutral start and moderate motion |

Pre-screen rules (each one comes from a test, see the troubleshooting guide):
- **frontal** the whole window (3/4 with the face to the camera is fine; profile or back is not);
- **full body inside a 9:16 crop** with a margin, head and ankles visible;
- **stays in place** (no walking, no move toward the camera: nose-to-ankle height stable);
- **no crossed arms** at the first frame;
- **no cut** to a close-up inside the window;
- skeleton complete in ≥ 90 % of samples.

### 4.2 W1 · extract the skeleton (`motion_W1_extract-pose_v3`)

```mermaid
flowchart LR
    A["LoadVideo<br/>pre-cut clip"] --> B["GetVideoComponents<br/>(fps)"]
    B --> C["ComfyMathExpression<br/>seconds → frames"]
    C --> D["VideoTemporalCrop"] --> E["VideoFrameSample<br/>N frames, uniform"]
    E --> F["ResizeImageMaskNode<br/>longer side 1024, 32 px grid"]
    F --> G["SDPoseKeypointExtractor<br/>sdpose_wholebody_fp16"]
    G --> H["SDPoseDrawKeypoints<br/>body + hands + feet + head, no face"]
    H --> I["CreateVideo 24 fps → pose.mp4"]
    E --> J["CreateVideo → original.mp4"]
```

| Setting | Value | Why |
|---|---|---|
| Frames | 124 for 5.2 s; `round(length × 24)` for shorter clips | real speed at 24 fps |
| Draw | body, hands, feet, **head on**, face points off, stick width 4, score ≥ 0.5 | the head must stay: without it the pose ControlNet reads the figure as a line drawing |
| Clip | pre-cut so it starts at 0 s (`input/motion/sources/`) | the clip start input is not reliable in ComfyUI 0.46.2 |

### 4.3 Into the library

| Step | Tool |
|---|---|
| copy W1 output to `input/motion/poses/<pose>/` | `catalog.py pose <pose>` |
| crop to 9:16 around the body (576×1024) | crop script (scratch, same logic as `normalize_pose.py`) |
| keypoints of every frame (for the reframing) | `pose_keypoints.py extract original.mp4 keypoints.json --frames=N` |
| framing: eye line at 14.5 % of the height, ankles at 87.5 % | `normalize_pose.py` (uniform scale anchored on the floor; old files kept as `.previous-<date>`) |
| cut an ending the video cannot follow (e.g. a turn) | `trim_pose.py <pose folder> <frames>` |

Each pose is tested on several products before approval. The library has 6 approved poses ([`02_library/poses/catalog.csv`](../02_library/poses/catalog.csv)); two of them move the hands to the body and are flagged `free_hands_only`.

---

## 5. Stage 1 · Product preparation

The product photo and the pose must agree on **where the person is in the frame**. If the skeleton's head sits on the photo's neck, or its feet below the photo's feet, the models invent extra parts (a face on the neck, a third shoe). So the photo is moved to the pose, never the other way round.

![Product photo, pose frame 0, photo reframed to the pose, input to stage 1](media/guide_prep.jpg)

`run_product.py prep <product> <photo> <pose…>`:
1. `pose_keypoints.py` finds the person's keypoints in the photo (once per product);
2. `reframe_product.py --kp-product --kp-pose` scales and places the photo so its **eye line and ankles** match frame 0 of the pose, on a 1088×1920 canvas filled with the photo's own background colour (soft seam);
3. an overlay (`<pose>_overlay.jpg`) shows the skeleton on the reframed photo for a quick check.

Eyes and ankles are used instead of the silhouette so that a hat, hair volume or shoes do not shift the match.

---

## 6. Stage 2a · First frame (`W5_frame0_v21`)

One image of the product's model, in the outfit of the photo, in the **pose of the skeleton's frame 0**.

```mermaid
flowchart LR
    P["LoadImage<br/>reframed product"] --> P2["ImageScaleToTotalPixels 2 MP"] --> PE["VAEEncode"]
    S["LoadVideo pose.mp4 → ImageFromBatch 0"] --> S2["ImageScaleToTotalPixels 2 MP"] --> SE["VAEEncode"]
    T["CLIPTextEncode<br/>prompt (qwen_3_8b)"] --> R1["ReferenceLatent ×2<br/>image 1 = product · image 2 = skeleton"]
    PE --> R1
    SE --> R1
    M["UNETLoader klein 9B KV fp8"] --> AT["ModelAttentionBackend INT8"] --> KV["FluxKVCache"]
    KV --> G["CFGGuider cfg 1"]
    R1 --> G
    G --> SA["SamplerCustomAdvanced<br/>euler · Flux2Scheduler 4 steps<br/>EmptyFlux2LatentImage 1088×1920"]
    SA --> D["VAEDecode flux2-vae"] --> O["SaveImage"]
```

| Setting | Value |
|---|---|
| Model | FLUX.2 klein 9B **KV** (distilled), fp8 · text encoder `qwen_3_8b_fp8mixed` · VAE `flux2-vae` (full decoder) |
| References | image 1 = product, **2 MP** · image 2 = skeleton frame 0, **2 MP** (`ReferenceLatent`, positive and negative); `FluxKVCache` caches them |
| Size | 1088×1920 |
| Sampling | 4 steps, CFG 1, euler, `Flux2Scheduler` |
| Attention | INT8 (`ModelAttentionBackend` → `comfy kitchen attention`) |
| Garment description field | **empty** (a text description wins over the image) |
| Time | ~5 s per candidate (models loaded) |

**Prompt (summary).** The prompt tells the model to copy the clothing **only from image 1** (every garment and accessory, same colours, print, length and fit, nothing invented), and the pose, framing and size **only from the skeleton in image 2**; keep face, hair, background and light from image 1; arms, hands and legs exactly as in image 2; *"The person has exactly two arms and two hands"*; no skeleton lines or dots. The full text is in `build_W5_v21.py`.

### Candidates and choice

Stage 1 varies with the seed: one candidate can have perfect hands and another a long sleeve or a heel. Because a candidate costs seconds and the video minutes, the flow makes **6 candidates per product × pose** and a person picks one.

![Six first-frame candidates for the same product and pose](media/guide_frame0_candidates.jpg)

Checklist for the choice (look at full resolution):
- **count the hands and the feet** (exactly two of each);
- sleeves, neckline, length and fit as in the photo;
- no added accessory (bracelet, wristband, tattoo), shoes unchanged;
- the pose matches the skeleton's frame 0.

If none of the 6 is clean, make 6 more (`frame0` with other seeds); never send a known defect to the video stage.

---

## 7. Stage 2b · Video (`W5_video_v21`)

```mermaid
flowchart LR
    U["UNETLoader H3 ref2va int8"] --> LO["LoraLoaderModelOnly<br/>turbo 8-step"] --> SW["ComfySwitchNode<br/>turbo on/off"]
    SW --> CN["MiniMaxH3FunControlNetApply<br/>pose · strength 0.6 · end 0.5"]
    PV["LoadVideo pose.mp4 → VideoFrameSample N"] --> CN
    CN --> AT["ModelAttentionBackend INT8"] --> BS["BlockSparseAttention<br/>sol-attn, from 20 %"]
    PR["LoadImage reframed product"] --> RV["MiniMaxH3ReferenceToVideo<br/>896×1600 · N frames · ref max"]
    TX["CLIPLoader qwen3vl 32B<br/>video prompt"] --> RV
    F0["LoadImage chosen first frame"] --> AG["MiniMaxH3AddGuide<br/>frame 0"]
    RV --> AG
    BS --> GU["BasicGuider"]
    AG --> GU
    GU --> SM["SamplerCustomAdvanced<br/>res_multistep · 8 steps"]
    SM --> VD["VAEDecode video fp16<br/>+ VAEDecodeAudio"] --> SV["CreateVideo 24 fps → SaveVideo"]
```

| Setting | Value |
|---|---|
| Model | MiniMax H3 ref2va (int8) · text encoder qwen3vl 32B · video VAE fp16 · audio VAE fp32 |
| Speed LoRA | `minimax_h3_fl2v_turbo_8step_v1.0`, strength 1.0 → **8 steps** (switch off = 20 steps) |
| Sampler | `res_multistep`, scheduler `simple`, denoise 1.0 |
| Size / length | **896×1600**, N frames = the pose length snapped to H3's frame grid (124 for 5.2 s) |
| Pose control | Fun ControlNet *union*, **strength 0.6, start 0, end 0.5** |
| References | product photo (`ref_image_size: max`) + **chosen first frame on frame 0** (`MiniMaxH3AddGuide`) |
| Attention | INT8 + block-sparse (`sol-attn`, tau 1.3, from 20 % of the steps) |
| Time | ~3.5 min per video |

**Video prompt:**

> A fashion e-commerce video. The model from &lt;Picture 1&gt; is shown full body on a plain light grey studio background, wearing exactly the outfit from &lt;Picture 1&gt;: keep every garment and accessory identical to &lt;Picture 1&gt;, same colors, fabric texture, length and fit, nothing added or removed. She follows the pose guide exactly, with a calm confident expression. Static camera, whole body in frame from head to feet for the entire video, soft even studio light. Photorealistic, natural motion, no text.

The motion sentence is deliberately **pose-neutral** ("follows the pose guide exactly"): words like "turns" or "shifts her weight" make the model add that motion to every pose.

![Skeleton (top) and generated video (bottom), frames 0–123](media/guide_video_follows_skeleton.jpg)

**Video length.** The video follows the pose length, so a 4.5 s pose gives a 4.5 s video at real speed. H3 works on a frame grid (17·t − 12 frames: 107, 124…); `run_product.py` snaps the requested length down to that grid so every generated frame has a skeleton to follow.

---

## 8. Stage 3 · Upscale (`W6_upscale_v3`)

| Node | Setting |
|---|---|
| `UNETLoader` | `relayvsr_x2_lightx2v_int8_convrot` |
| `VAELoader` | `relayvsr_flash_vae_x2_fp32` |
| `RelayVSRConditioning` → `KSampler` | 1 step, CFG 1, euler, simple (do not change) |
| `VSRDecode` | detail 1.0 |
| Output | `video_2x` 1792×3200 and `video_1080x1920` (Lanczos downscale, centre crop) |
| Time | ~1 min |

The upscale sharpens face, hair and fabric and delivers the 1080×1920 size platforms expect. It adds detail; it does not repair a generation defect, which is why quality is decided in stage 2.

![Generated (896×1600) vs upscaled, zoom](media/upscale_zoom_v16.jpg)

---

## 9. Stage 4 · Colour match (`color_match.py`)

**Why.** The first frame of the video matches the chosen still, then the video model drifts slowly darker (on 48 videos: background −10, person −11 levels of 255 by the middle of the clip, product-dependent) with a small white-balance shift. Nothing is regenerated: the fix is a post-process on the upscaled file (EXP-015, approved).

**How.** A Python script (PyAV + NumPy, CPU only, no ComfyUI, no AI model):

1. Decode the video into frames (arrays of RGB values, 0–255).
2. In every frame, take the **background**: left and right strips (12 % of the width each) and a top strip (6 % of the height), keeping only pixels close to the frame-0 background colour (within 45 levels per channel), so arms and hair that enter the strips are ignored.
3. Per colour channel, gain = background mean of frame 0 ÷ background mean of this frame (frame 0 gives 1.00; mid-clip typically 1.05–1.10).
4. No smoothing over time (since #99): each frame gets its own gain. The background is static and measured on many pixels, so the gain is stable from frame to frame (±0.15 levels), and a per-frame gain also removes the **fast** changes: the W5 flash (frames 0–3 darken by up to 20 levels) and the W6 step at frame 16 (the upscaler works in blocks; the first block comes out 2–8 levels brighter). The first version smoothed over 12 frames and missed both, which showed as a blink at the start of the clip.
5. Multiply every pixel of the frame by its channel gain (values above 255 are clipped). A different gain per channel also brings the white balance back.
6. Re-encode H.264 (crf 14) and copy the audio unchanged → `video_1080x1920_color_v3.mp4` next to the upscaled file, which is kept.

**What changes:** only the colour values of the pixels (a multiplication per channel). Resolution, frame count, fps, audio, shapes, motion and faces are unchanged; nothing moves or is invented. The only side effect is one more H.264 encode, not visible at crf 14.

| Setting | Value |
|---|---|
| Command | `color_batch.py <tag>` (all videos of a batch) or `color_match.py <video> <video> <out> --mode=bg` (one) |
| Reference | the video's own frame 0 (not the still) |
| Background region | left/right 12 % + top 6 %, tolerance 45 levels (`BG_TOL`) |
| Smoothing | none (`--smooth=1`; the v2 files used 12) |
| Time | seconds per video (CPU) |

**Result (48 videos):** background gap to frame 0 −10.3 → −1.6 levels (worst 2.7), white balance within ±0.01, no cast on skin or garments. The first attempt (whole-frame 90th percentile matched to the still) fixed only half of the gap and warmed the image; it is kept as `--mode=white` for reference. Blink check (#99, worst videos): largest background step between frames 13 → ≤1.1 levels; the person's start drop ~22 → ~6 levels. Limit: the background is the ruler, so if the person drifts more than the background (low-motion poses) that extra part stays.

---

## 10. Settings reference

| | Stage 0 · W1 | Stage 2a · first frame | Stage 2b · video | Stage 3 · W6 |
|---|---|---|---|---|
| Model | SDPose wholebody fp16 | FLUX.2 klein 9B KV fp8 | MiniMax H3 ref2va int8 + turbo LoRA | RelayVSR x2 int8 |
| Text encoder | — | qwen_3_8b fp8 | qwen3vl 32B nvfp4 | — |
| VAE | — | flux2-vae | H3 video fp16 + audio fp32 | flash VAE x2 |
| Resolution | 576×1024 skeleton | 1088×1920 | 896×1600 | 1792×3200 → 1080×1920 |
| Steps / CFG | — | 4 / 1 | 8 / guidance 1 | 1 / 1 |
| Sampler | — | euler | res_multistep | euler |
| Control | draw head on, face off | refs at 2 MP | ControlNet 0.6, end 0.5 | — |
| Attention | — | INT8 | INT8 + sparse | — |
| Seed | — | 6 candidates (20261121, 1…5) | 20261121 | 42 |
| Time | ~40 s per pose | ~5 s per candidate | ~3.5 min | ~1 min |

Stage 4 (colour match) has no model: see [its section](#9-stage-4--colour-match-color_matchpy) for its settings.

---

## 11. Automation: `run_product.py`

The flow is a few commands, run with ComfyUI's Python while ComfyUI is open:

```bash
# once per product: keypoints + photo reframed to each pose (+ overlays)
python -I -X utf8 01_pipeline/scripts/run_product.py prep <product> <photo.png> <pose> [<pose> ...]

# first-frame candidates for one product (6) — writes candidates.html
python -I -X utf8 01_pipeline/scripts/run_product.py frame0 <product> <pose> 6

# or for many products and one pose, all queued at once (faster: the image model stays loaded)
python -I -X utf8 01_pipeline/scripts/run_product.py frame0-batch <pose> 6 <product> [<product> ...]

# video from the chosen candidate (+ report.mp4, review sheet, detail sheet)
python -I -X utf8 01_pipeline/scripts/run_product.py video <product> <pose> <chosen seed> [<video seed> ...]
```

What the script does for you:
- overrides the workflow inputs at queue time (product, pose, seeds, output names, video length); the workflow files never change;
- copies the chosen first frame to `input/motion/frame0/` for the video workflow;
- **warns** when a product holds an object in the hand (`02_library/products/<product>/meta.json` → `holds_object`) and the pose needs free hands (`catalog.csv` → `free_hands_only`);
- after each video, builds `report.mp4` (product | original | skeleton | generated), `review_sheet.jpg` and `detail_sheet.jpg` (hands and feet at native resolution every 12 frames).

For a batch of products × poses, `progress_page.py <plan.json> <out.html> --loop` keeps a live page with every step, verdicts and an ETA.

---

## 12. Quality control

Every generated video gets a report and a two-step review: a first check against the detail sheets and the skeleton, then a person's final verdict.

| What to check | Where |
|---|---|
| the motion follows the skeleton over the whole clip | `report.mp4` (skeleton next to the result) |
| hands and feet: count and shape | `detail_sheet.jpg` (native-resolution crops) |
| garment: colours, print, sleeves, length, fit | `report.mp4`, `review_sheet.jpg` |
| accessories: nothing added, nothing lost | `report.mp4` |
| face stable across frames | `report.mp4` |

Judge at normal playback speed: small redraws that only show on a still are not defects. Automatic flags (`generation_review.py`) are hints only. Tests are run as experiments with a written plan, several seeds and side-by-side comparisons ([`04_experiments/`](../04_experiments/README.md)).

---

## 13. Design decisions and why

| Decision | Reason |
|---|---|
| Two stages (image, then video) | the first frame fixes garment and pose cheaply; the video model only animates |
| Human choice among 6 first-frame candidates | defects vary by seed and cost seconds to avoid, minutes to regenerate |
| Reframe the **photo** to the pose (eyes + ankles) | when skeleton and photo disagree, the models invent extra parts |
| Video at 896×1600 | the best balance on 24 GB: faithful garment and good face; larger sizes change the garment and offload to RAM |
| ControlNet strength 0.6, end 0.5 | with the turbo LoRA a stronger control paints the skeleton on the body; releasing the end lets the face and fabric form freely |
| Skeleton with head, without face points | the head keeps the figure readable as a pose; the 68 face points did not help |
| Product and skeleton at 2 MP in stage 1, explicit "pose only from image 2" | the distilled model otherwise copies the pose of the product photo |
| Empty garment description | a text description overrides the image |
| Pose-neutral video prompt, no "stripes" | motion words add motion to every pose; garment words get painted on every product |
| Full `flux2-vae` decoder | the reduced decoder blurs the first frame |
| Poses frontal, no turns (for now) | without a back photo, the back of garments and accessories is invented |

![Face with ControlNet to the end (top) and released at the end (bottom)](media/face_v7_vs_v9.jpg)

---

## 14. Performance

RTX 4090, one product × one pose, models already in cache:

| Step | Time |
|---|---|
| prep (keypoints + reframing) | a few seconds |
| 6 first-frame candidates | ~30 s (~1 min per product in a batch) |
| video | ~3.5 min |
| reports | ~20 s |
| upscale | ~1 min |
| colour match | seconds (CPU) |
| **total per video** | **~5 min** (+ the human choice of the first frame) |

How the video went from ~27 min to ~3.5 min: turbo LoRA (20 → 8 steps), native INT8 attention (~2×), block-sparse attention (~20 s), distilled first frame (3 min → 5 s).

![Speed versions side by side](media/speed_v9_to_v16.jpg)

---

## 15. Models and licences

The full download table with links is in the [README](../README.md#models-download). Licences to keep in mind for commercial use:

| Model | Licence note |
|---|---|
| FLUX.2 klein 9B (base and KV) | FLUX **non-commercial** licence |
| MiniMax H3 + Fun ControlNet + turbo LoRA | check each repository's licence before commercial use |
| SDPose, RelayVSR | check each repository's licence |
| Kandinsky ImageSR 2.0 (side tool) | MIT |

Product photos and reference clips used in tests are third-party material and are **not** in this repository; only the derived skeletons are.
