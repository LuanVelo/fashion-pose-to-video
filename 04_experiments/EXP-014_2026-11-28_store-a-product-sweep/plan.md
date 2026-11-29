# EXP-014 — store A product sweep: each approved pose × a random group of products

**Requested by the user on 2026-11-28:** take 5–10 store A products (full-body photo required), run every approved pose, one pose per phase with its own review. Goal: find edge cases and measure how often each pose (and the model) gets it right.

## 1. Products (before any generation)
- Source: (store site) product pages, browsed in the built-in browser (read only: no login, no cart, no forms; a CAPTCHA or bot wall stops the step).
- Pick **8 products**: random from the women's catalog listings, then completed by hand so the group covers the known risk factors, one per product at least:
  | Risk factor | Why |
  |---|---|
  | long dress / maxi skirt (legs and feet hidden) | skeleton legs vs garment |
  | mini dress or shorts | lots of skin, short hem |
  | dense all-over print | print drift |
  | light garment on a light background | review flags fail, garment edge |
  | long sleeves | sleeve length drift (seen on navy) |
  | jumpsuit / one-piece | waist and leg continuity |
  | object in the hand (bag) | hand-movement rule (EXP-011/013) |
  | hat or head accessory | head-turn bias (EXP-013) |
- Required: **front, full body, head to feet, one person, plain background**. Photos where the feet or head are cut are skipped.
- **Download asks first** (list of files, source, approx. size). Images stay local (`IN/motion/products/store A-<slug>_front.png`, `02_library/products/<slug>/meta.json` with the product name and URL; images never in the repo).
- `run_product.py prep` for every product × the 6 poses; overlays checked (reframing cut).

## 2. Phases (one pose per phase, then review, then the next)
Order: `look-02` → `w-side-05` → `w-shift-03` → `m-shift-01` → `w-side-04`* → `w-shift-02`* (* free-hands poses: products with an object in the hand are still run once to confirm the rule, marked as expected mismatch).
Per phase: 8 products × 6 first-frame candidates → Claude picks one per product (zoom: hands counted, sleeves, accessories; if none is clean, 6 more candidates, never accept a known defect) → 8 videos, 1 video seed (20261121) → Claude review (detail sheets + motion vs skeleton sheet) → one review page → user check → next phase.
Time per phase: ~20 min first frames + ~30 min videos + review ≈ **1 h of machine time**; 6 phases ≈ 6 h, run one at a time.

## 3. What is measured
- Per video: PASS / PARTIAL / FAIL + defect tags: `extra-hand`, `garment-change`, `print-drift`, `sleeve`, `accessory-added`, `accessory-changed`, `hat-turn`, `bag-hand`, `motion-not-followed`, `face`, `feet`, `framing`, `first-frame` (defect already in the chosen first frame).
- Also logged: how many first-frame candidates were clean (stage-1 success rate per product).
- Final table: pass rate per pose, per product, per risk factor → edge-case list and the rules for which product goes with which pose.

## 4. Pass criteria
As EXP-013 (two checks, user final). Bag / object-in-hand on poses that move the hand = request mismatch, not counted as a pose failure; hat changing on a head turn = accepted model bias (user, EXP-013), still tagged.

## Out of scope
Back photos / side references, new poses, workflow changes (W5 v21 stays as is).
