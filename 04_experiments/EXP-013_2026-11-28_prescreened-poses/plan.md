# EXP-013 — test the 3 poses found by the pre-screen (EXP-012)

**Requested by the user on 2026-11-28** ("Sim, testar as 3"), after the EXP-012 pre-screen of the 131 source videos.

## Poses (new names; type `shift` = standing with small moves)
| Pose | Source window | Length | Notes |
|---|---|---|---|
| `w-shift-02` | `asos_211823311.mp4` 6.0–10.5 s | 4.5 s | frontal, calm, arms down, head moves |
| `w-shift-03` | `zalando_gu121c23c-q11.mp4` 0.0–4.8 s | 4.8 s | nearly still, 3/4 with the face to the camera at the end; a cut to a close-up at 4.88 s |
| `m-shift-01` | `zalando_th342f0li-q11.mp4` 0.0–4.8 s | 4.8 s | same as above (man) |

## Preparation
- Clip cut from the source to `IN/motion/sources/<pose>_clip.mp4` (start 0: W1 v3 ignores the start, #68).
- W1 v3 with a queue-time override: length = clip length and frame sampler (node 17) = round(length × 24), so the pose keeps real speed (not stretched to 124 frames).
- `catalog.py pose` → 9:16 crop → keypoints (`pose_keypoints.py`) → `normalize_pose.py`.
- `run_product.py prep` for the 3 products.

## Runs
3 products × 3 poses: 6 first-frame candidates each, chosen by zoom review (hands counted), 1 video seed (20261121) = 9 videos. W5 video length follows the pose (EXP-011).

## Pass criteria
Two checks (Claude, then the user): motion follows the skeleton over time, garment, hands (count), feet, face across frames, accessories. Bag issues on poses with hands on the body = request mismatch (user rule, EXP-011). Goal: ≥ 2 new approved poses.
