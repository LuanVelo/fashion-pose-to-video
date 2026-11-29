# Fashion pose-to-video

**Turn one e-commerce product photo into short catalog videos.** A library of approved poses gives the motion; the product photo gives the model, the garment and the accessories. The result is a 9:16 video of the same model, in the same outfit, moving naturally: ready for product pages and social media.

![Original clip, skeleton, generated video and super-resolution playing together](docs/media/example_4-stages.gif)

**1 Reference clip** · **2 Pose skeleton** (the motion) · **3 Generated video** · **4 Final 1080×1920**. Higher quality: [`docs/media/example_4-stages.mp4`](docs/media/example_4-stages.mp4).

| | |
|---|---|
| **Input** | one front, full-body product photo |
| **Output** | 4–5 s catalog videos, 1080×1920, 24 fps, one per pose |
| **Runs on** | one local GPU (RTX 4090, 24 GB), ~5 min per video |
| **Built with** | [ComfyUI](https://github.com/comfyanonymous/ComfyUI), **native nodes only**: no custom nodes, no paid APIs |
| **Models** | SDPose (pose) · FLUX.2 klein 9B KV (first frame) · MiniMax H3 + pose ControlNet (video) · RelayVSR (upscale) |

---

## Contents

- [How it works](#how-it-works)
- [Pose library](#pose-library)
- [Results](#results)
- [Quick start](#quick-start)
- [Requirements](#requirements)
- [Models (download)](#models-download)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [What is not in this repository](#what-is-not-in-this-repository)

---

## How it works

```mermaid
flowchart LR
    A["Product photo<br/>front, full body"] --> B["Reframe the photo<br/>to the pose"]
    L[("Pose library<br/>skeleton videos")] --> B
    B --> C["First frame<br/>FLUX.2 klein · 6 candidates<br/>~5 s each"]
    C --> D{"Pick the best"}
    D --> E["Video<br/>MiniMax H3 + pose ControlNet<br/>~3.5 min"]
    L --> E
    E --> F["Upscale<br/>RelayVSR → 1080×1920"]
    F --> G["Colour match<br/>to the video's first frame"]
```

1. **Pose library.** Motion is extracted once from studio reference clips as a skeleton video (SDPose) and stored with its keypoints. New poses are found by scanning source videos automatically for frontal, in-frame, steady windows.
2. **Product preparation.** The product photo is moved and scaled so the model's eyes and ankles sit where the pose expects them.
3. **First frame.** An image model makes the model, in the outfit of the photo, in the first pose of the skeleton. Six candidates take seconds; a person picks the best one.
4. **Video.** A video model animates from that frame, following the skeleton with a pose ControlNet and keeping the product photo as a reference.
5. **Upscale.** Super-resolution to 1080×1920.
6. **Colour match.** Each frame's light and white balance are brought back to the video's own first frame, so the clip keeps the look of the chosen still from start to end.

A few commands run it end to end ([`run_product.py`](01_pipeline/scripts/run_product.py)); every video also gets a side-by-side report for review. The [technical guide](docs/technical-guide.md) explains every stage, node and setting.

![Pipeline in 5 steps](docs/media/pipeline.jpg)

---

## Pose library

| Pose | Length | Use |
|---|---|---|
| `look-02` | 5.2 s | any product |
| `w-side-05` | 5.2 s | any product |
| `w-shift-03` | 4.7 s | any product |
| `m-shift-01` | 4.7 s | any product |
| `w-side-04` | 4.2 s | products with free hands |
| `w-shift-02` | 4.5 s | products with free hands |

Skeletons live in [`02_library/poses/`](02_library/poses/) with their status in `catalog.csv`. Two poses bring the hands to the body, so they are used with products whose photo has free hands; the flow warns automatically when a product holds an object.

---

## Results

**Product sweep: 46 of 48 videos approved.** Eight products from a fashion store (long and mini dresses, dense prints, stripes, light fabric, a jumpsuit, printed trousers with a jacket, a dress with a bag) × the six poses. **Products with free hands: 42 of 42.** The two others are the bag product on the two free-hands poses, which the flow now flags in advance. Details: [EXP-014](04_experiments/EXP-014_2026-11-28_store-a-product-sweep/result.md).

![The skeleton (top) and the generated video (bottom), frames 0 to 123](docs/media/guide_video_follows_skeleton.jpg)

Every test is documented as an experiment with a plan, runs and a result in [`04_experiments/`](04_experiments/README.md).

---

## Quick start

1. **Install the models** from the [table below](#models-download).
2. **Import the production workflows** from `01_pipeline/workflows/ui/production/` into ComfyUI.
3. **Copy a pose** from `02_library/poses/<pose>/` to `ComfyUI/input/motion/poses/<pose>/` (or extract a new one with `motion_W1_extract-pose_v3`, see the [technical guide](docs/technical-guide.md#4-stage-0--pose-library)).
4. **Generate** (ComfyUI open; use ComfyUI's Python):
   ```bash
   python -I -X utf8 01_pipeline/scripts/run_product.py prep   <product> <photo.png> <pose>
   python -I -X utf8 01_pipeline/scripts/run_product.py frame0 <product> <pose> 6      # 6 first-frame candidates
   python -I -X utf8 01_pipeline/scripts/run_product.py video  <product> <pose> <seed> # video from the chosen one + report
   ```
5. **Upscale** with `motion_W6_upscale_v3` (~1 min; batch: `upscale_batch.py <folder> <tag>`).
6. **Colour match** to the video's own first frame (removes the slow darkening of the video model, a few seconds per video): `python -I -X utf8 01_pipeline/scripts/color_batch.py <tag>`.

Paths in the scripts point to `D:\Comfy-Desktop\ComfyUI-Shared\input|output`; change the `IN` / `OUT` constants to your install.

**Good product photo:** front, full body from head to feet, plain background, ideally free hands.

---

## Requirements

- **GPU:** tested on an NVIDIA RTX 4090 24 GB. Stage 2 at 896×1600 takes ~51 s per step and fits in 24 GB.
- **ComfyUI 0.46.2** (tested on ComfyUI Desktop), **no custom nodes**. Every node is native, including `SDPoseKeypointExtractor`, `MiniMaxH3*`, `RelayVSRConditioning`, `VSRDecode`, `ComfyMathExpression` and `VideoFrameSample`.
- **Disk:** ~69 GB of models.
- **Python** from ComfyUI itself for the scripts (`catalog.py`, `W4_*.py`, `build_*.py`).

---

## Models (download)

No model files are in this repository; download them from the original repositories. These are the same links used by the official ComfyUI templates.

| Folder in `ComfyUI/models/` | File | Size | Used in | Link |
|---|---|---:|---|---|
| `checkpoints/` | `sdpose_wholebody_fp16.safetensors` | 1.8 GB | W1 (skeleton) | [Comfy-Org/SDPose](https://huggingface.co/Comfy-Org/SDPose/resolve/main/checkpoints/sdpose_wholebody_fp16.safetensors) |
| `diffusion_models/` | `flux-2-klein-9b-kv-fp8.safetensors` | 9.8 GB | W5 stage 1 (v18+) | [black-forest-labs/FLUX.2-klein-9b-kv-fp8](https://huggingface.co/black-forest-labs/FLUX.2-klein-9b-kv-fp8/resolve/main/flux-2-klein-9b-kv-fp8.safetensors) ³ |
| `diffusion_models/` | `flux-2-klein-base-9b-fp8.safetensors` | 8.9 GB | W5 stage 1 up to v17 (archived) | [black-forest-labs/FLUX.2-klein-base-9b-fp8](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-9b-fp8) ¹ |
| `text_encoders/` | `qwen_3_8b_fp8mixed.safetensors` | 8.1 GB | W5 stage 1 | [Comfy-Org/flux2-klein-9B](https://huggingface.co/Comfy-Org/flux2-klein-9B/resolve/main/split_files/text_encoders/qwen_3_8b_fp8mixed.safetensors) |
| `vae/` | `flux2-vae.safetensors` | 320 MB | W5 stage 1 | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors) ² |
| `diffusion_models/` | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | 19.5 GB | W5 stage 2 | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors) |
| `text_encoders/` | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | 14.6 GB | W5 stage 2 | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors) |
| `vae/` | `minimax_h3_video_vae_fp16.safetensors` | 4.8 GB | W5 stage 2 | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_video_vae_fp16.safetensors) |
| `vae/` | `minimax_h3_audio_vae_fp32.safetensors` | 577 MB | W5 stage 2 | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_audio_vae_fp32.safetensors) |
| `model_patches/` | `minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors` | 2.1 GB | W5 stage 2 (pose ControlNet) | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/model_patches/minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors) |
| `loras/` | `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` | 1.8 GB | W5, optional (turbo mode, off by default) | [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors) |
| `loras/` | `minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors` | 2.0 GB | W5 (turbo on by default, 8 steps) | [lightx2v/Minimax-h3-Turbo](https://huggingface.co/lightx2v/Minimax-h3-Turbo/resolve/main/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors) |
| `diffusion_models/` | `relayvsr_x2_lightx2v_int8_convrot.safetensors` | 4.8 GB | W6 | [Comfy-Org/RelayVSR](https://huggingface.co/Comfy-Org/RelayVSR/resolve/main/diffusion_models/relayvsr_x2_lightx2v_int8_convrot.safetensors) |
| `vae/` | `relayvsr_flash_vae_x2_fp32.safetensors` | 121 MB | W6 | [Comfy-Org/RelayVSR](https://huggingface.co/Comfy-Org/RelayVSR/resolve/main/vae/relayvsr_flash_vae_x2_fp32.safetensors) |
| `diffusion_models/` | `kandinsky_imagesr2_t0.15_comfy_bf16.safetensors`, `..._t0.244_...` | 11.7 GB each | W7 (x2 / x4) | made by `convert_kandinsky_sr.py` from [kandinskylab/Kandinsky-ImageSR-2.0](https://huggingface.co/kandinskylab/Kandinsky-ImageSR-2.0) (10.4 GB download) ⁴ |
| `vae/` | `kandinsky_imagesr2_flux1_vae.safetensors` | 168 MB | W7 | the `vae/` of the same release (FLUX.1 VAE), renamed |
| `text_encoders/` | `qwen_2.5_vl_7b_fp8_scaled.safetensors` | 9.4 GB | W7 (required by the native model, output ignored) | [Comfy-Org/HunyuanVideo_1.5_repackaged](https://huggingface.co/Comfy-Org/HunyuanVideo_1.5_repackaged/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors) |
| `text_encoders/` | `clip_l.safetensors` | 246 MB | W7 (same) | [comfyanonymous/flux_text_encoders](https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors) |

¹ Gated repository: accept the Black Forest Labs license on Hugging Face before downloading.
² Use this full VAE. The `full_encoder_small_decoder` from the klein template makes the first frame blurry.
³ Public repository. Both klein 9B models are under the FLUX non-commercial license.
⁴ Download the release to `models/diffusers/Kandinsky-ImageSR-2.0/`, then run `python -I -X utf8 convert_kandinsky_sr.py --t 0.15` (and `--t 0.244`). MIT license.

```text
ComfyUI/models/
├── checkpoints/
│   └── sdpose_wholebody_fp16.safetensors
├── diffusion_models/
│   ├── flux-2-klein-9b-kv-fp8.safetensors
│   ├── flux-2-klein-base-9b-fp8.safetensors
│   ├── minimax_h3_ref2va_pruned_int8_convrot.safetensors
│   └── relayvsr_x2_lightx2v_int8_convrot.safetensors
├── loras/
│   ├── minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors
│   └── minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors
├── model_patches/
│   └── minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors
├── text_encoders/
│   ├── qwen_3_8b_fp8mixed.safetensors
│   └── qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
└── vae/
    ├── flux2-vae.safetensors
    ├── minimax_h3_audio_vae_fp32.safetensors
    ├── minimax_h3_video_vae_fp16.safetensors
    └── relayvsr_flash_vae_x2_fp32.safetensors
```

---

## Repository layout

One folder per job, numbered in the order of the work (since 2026-11-27, `CHANGELOG.md` #70):

```text
.
├── README.md · CHANGELOG.md · CLAUDE.md
├── docs/technical-guide.md     the technical guide (stages, models, nodes, settings)
├── 00_docs/                    what we think and decide
│   ├── plans/                  plans (e.g. the pose catalog / inputs plan)
│   ├── research/               research notes (e.g. the face problem, plan A/B/C)
│   ├── decisions.md            one line per decision: date, decision, why
│   └── troubleshooting.md      known problems → cause → fix, and untested ideas
├── 01_pipeline/                what runs
│   ├── workflows/
│   │   ├── build_*.py          API JSON generators (one per version; they import each other)
│   │   ├── *_api.json          workflows in API format
│   │   └── ui/production|tools|archive/   UI workflows: the 3 in production, side tools (W7), old/test versions
│   └── scripts/                run_product.py (the flow), catalog.py, reframe_product.py, pose_keypoints.py, normalize_pose.py, trim_pose.py,
│                               pose_scan.py + pose_prescreen.py (pose pre-screen), generation_report.py, generation_review.py,
│                               detail_sheet.py, progress_page.py (live progress card), W4_*.py, convert_kandinsky_sr.py
├── 02_library/                 the source of truth for inputs, with status
│   ├── poses/                  pose skeletons + catalog.csv (approved / candidate / turning / isolated / rejected, free_hands_only)
│   ├── products/<product>/     meta.json (source, risk factor, holds_object); images not versioned
│   └── models/                 (future) model identities
├── 03_references/pose-videos/  reference videos and e-commerce clips (not versioned, README only)
├── 04_experiments/             every test: EXP-<nnn>_<date>_<slug>/ with plan.md, runs.csv, result.md
├── 05_approvals/approvals.csv  what was approved, by whom, when, with which evidence
└── docs/media/                 video, GIF and images used in this README
```

| To find… | Look in |
|---|---|
| what changed in the project | `CHANGELOG.md` |
| why we decided something | `00_docs/decisions.md` |
| how to fix a known problem | `00_docs/troubleshooting.md` |
| what was tested and the result | `04_experiments/EXP-…/result.md` |
| what is approved | `05_approvals/approvals.csv`, `02_library/poses/catalog.csv` |

**Project rules:**
- A change to a workflow becomes a new version (`_v2`, `_v3`…); nothing is overwritten.
- Every change goes into `CHANGELOG.md`.
- Every test is an experiment folder with its plan written first (`04_experiments/README.md`).
- Every comparison becomes a side-by-side video; every W5 generation gets a report (product | original | skeleton | generated).

---

## Documentation

| Document | What it covers |
|---|---|
| [Technical guide](docs/technical-guide.md) | every stage, model, ComfyUI node and setting, with diagrams and examples; design decisions; performance |
| [Troubleshooting](00_docs/troubleshooting.md) | **many documented solutions**: known issues grouped by symptom, their cause and fix, plus ideas not tested yet |
| [`04_experiments/`](04_experiments/README.md) | every test with its plan, runs and result |
| [`00_docs/decisions.md`](00_docs/decisions.md) | one line per decision: what, why, where |
| [`CHANGELOG.md`](CHANGELOG.md) | every change, newest first |

---

## What is not in this repository

- **Models:** download them from the links above.
- **Reference videos** (`03_references/`): third-party content, not versioned. That includes the e-commerce clips behind the pose catalog: only their skeletons are published.
- **ComfyUI outputs**, apart from the examples in `docs/media/`.
