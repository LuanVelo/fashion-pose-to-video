"""Rank 5.2 s pose windows in source videos from their keypoints (EXP-012). No generation.

Input: the JSON files written by pose_scan.py (one per source video, sampled at a few fps).
For every window of LEN seconds (step STEP) it applies the hard rules learned in EXP-000…011 and scores the windows
that pass. Writes <out dir>/prescreen.csv (best window per video + why the others failed) and prints a summary.

Hard rules (a window fails if any fails):
  frontal   every sample with the body seen: both eyes seen (>= 0.3), right shoulder on the image left (not from the back),
            shoulder width / torso length >= FRONT x the video's frontal reference (no profile)
  framed    every sample: head and ankles seen; after a centered 9:16 crop the body stays MARGIN inside the edges
  complete  >= 90 % of samples with head, shoulders, hips, knees, ankles (arms may hide in pockets)
            (the other samples are skipped by the frontal test: short detection dips)
  in place  hip-center drift <= 0.15 x crop width and nose-to-ankle height change <= 15 % (no walking)
  arms      at the first sample the wrists are not crossed over the body midline
Score (windows that pass): neutral first frame (arms down along the body) + moderate motion.
Tag hands_on_body: both wrists at the hips/pockets in >= 40 % of samples -> products with free hands only.

  no cut    with --videos=<root>: the window does not contain a hard cut (jump to a close-up)
Usage: python -I -X utf8 pose_prescreen.py <keypoints dir> <out dir> [--len=5.2] [--videos=<videos root>]
"""
import sys, os, json, glob, csv
import numpy as np

STEP, FRONT, MARGIN, CONF = 0.25, 0.20, 0.03, 0.5  # FRONT: 3/4 views with the face to the camera pass (w-side-05 follows them)
NOSE, NECK, RSHO, RELB, RWRI, LSHO, LELB, LWRI, RHIP, RKNE, RANK, LHIP, LKNE, LANK, REYE, LEYE = range(16)
BODY = [NOSE, NECK, RSHO, LSHO, RHIP, LHIP, RKNE, LKNE, RANK, LANK]  # arms may hide (hand in a pocket)


def people_kp(fr):
    """Largest person's body keypoints (18 x 3), or None."""
    best, area = None, 0
    for p in fr["people"]:
        b = np.array(p["pose_keypoints_2d"], dtype=float).reshape(-1, 3)
        ok = b[b[:, 2] >= CONF]
        if len(ok) < 4:
            continue
        a = np.ptp(ok[:, 0]) * np.ptp(ok[:, 1])
        if a > area:
            best, area = b, a
    return best


def seen(b, *idx, conf=CONF):
    return b is not None and all(b[i, 2] >= conf for i in idx)


def shot_cuts(video):
    """Times of hard cuts (e.g. a jump to a close-up), from a low-res decode."""
    import av
    cuts, prev = [], None
    c = av.open(video)
    for f in c.decode(video=0):
        a = np.asarray(f.to_image().resize((48, 64)), dtype=float)
        if prev is not None and np.abs(a - prev).mean() > 25:
            cuts.append(float(f.time))
        prev = a
    c.close()
    return cuts


def analyse(path, win_len, root=None):
    d = json.load(open(path))
    cuts = []
    if root:  # cached next to the keypoints dir: <keypoints dir>/../cuts/<video>.json
        cache = os.path.join(os.path.dirname(os.path.abspath(path)), "..", "cuts", os.path.basename(path))
        if os.path.exists(cache):
            cuts = json.load(open(cache))
        else:
            cuts = shot_cuts(os.path.join(root, d["file"]))
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            json.dump(cuts, open(cache, "w"))
    frames, times = d["frames"], d["times"]
    W, H = frames[0]["canvas_width"], frames[0]["canvas_height"]
    cw = H * 9 / 16  # width of the 9:16 crop
    K = [people_kp(f) for f in frames]
    n = len(K)
    per = len(times) / max(times[-1] - times[0], 1e-6)  # samples per second
    nwin = int(round(win_len * per))
    # frontal reference: shoulder width / torso length, 90th percentile of the front-facing samples
    ratios = []
    for b in K:
        if seen(b, RSHO, LSHO, NECK, RHIP, LHIP) and b[RSHO, 0] < b[LSHO, 0]:
            torso = np.linalg.norm(b[NECK, :2] - (b[RHIP, :2] + b[LHIP, :2]) / 2)
            ratios.append((b[LSHO, 0] - b[RSHO, 0]) / max(torso, 1))
    ref = np.percentile(ratios, 90) if ratios else 1.0
    best, fails = None, {}
    step = max(1, int(round(STEP * per)))
    for s in range(0, n - nwin + 1, step):
        idx = range(s, s + nwin)
        why = None
        if any(times[s] < c <= times[min(s + nwin, n - 1)] + 0.2 for c in cuts):
            fails["shot cut (close-up)"] = fails.get("shot cut (close-up)", 0) + 1
            continue
        hips, torsos, heights, onbody, missing = [], [], [], 0, 0
        for i in idx:
            b = K[i]
            if not seen(b, *BODY, conf=0.3):  # hips/ankles under long garments score 0.3-0.5; short dips tolerated below
                missing += 1
                continue
            if not (b[REYE, 2] >= 0.3 and b[LEYE, 2] >= 0.3):
                why = "not frontal (eyes hidden)"
                break
            if b[RSHO, 0] >= b[LSHO, 0]:
                why = "from the back"
                break
            torso = np.linalg.norm(b[NECK, :2] - (b[RHIP, :2] + b[LHIP, :2]) / 2)
            if (b[LSHO, 0] - b[RSHO, 0]) / max(torso, 1) < FRONT * ref:
                why = "profile / turned"
                break
            hips.append((b[RHIP, 0] + b[LHIP, 0]) / 2)
            torsos.append(torso)
            heights.append((b[RANK, 1] + b[LANK, 1]) / 2 - b[NOSE, 1])  # nose-to-ankle: walking in depth scales it
            hy = (b[RHIP, 1] + b[LHIP, 1]) / 2
            near = [abs(b[w, 1] - hy) < 0.25 * torso and abs(b[w, 0] - b[h, 0]) < 0.3 * torso
                    for w, h in ((RWRI, RHIP), (LWRI, LHIP)) if b[w, 2] >= CONF]
            onbody += len(near) == 2 and all(near)
        if not why and missing > 0.10 * nwin:
            why = "skeleton incomplete"
        if not why:
            cx = min(max(np.mean(hips), cw / 2), W - cw / 2)
            x0, x1 = cx - cw / 2 + MARGIN * cw, cx + cw / 2 - MARGIN * cw
            for i in idx:
                if K[i] is None:
                    continue
                ok = K[i][K[i][:, 2] >= CONF]
                if ok[:, 0].min() < x0 or ok[:, 0].max() > x1 or ok[:, 1].min() < MARGIN * H or ok[:, 1].max() > (1 - MARGIN) * H:
                    why = "leaves the 9:16 frame"
                    break
        if not why and (np.ptp(hips) > 0.15 * cw or np.ptp(heights) > 0.15 * np.mean(heights)):
            why = "walks / moves in depth"
        if not why:
            b = next(K[i] for i in idx if K[i] is not None)
            mid = (b[NECK, 0] + (b[RHIP, 0] + b[LHIP, 0]) / 2) / 2
            if (b[RWRI, 2] >= CONF and b[RWRI, 0] > mid) or (b[LWRI, 2] >= CONF and b[LWRI, 0] < mid):
                why = "arms crossed at the first frame"
        if why:
            fails[why] = fails.get(why, 0) + 1
            continue
        # score: neutral first frame + moderate motion
        b = next(K[i] for i in idx if K[i] is not None)
        torso = np.mean(torsos)
        hy = (b[RHIP, 1] + b[LHIP, 1]) / 2
        neutral = np.mean([float(b[w, 1] > hy - 0.05 * torso and abs(b[w, 0] - b[h, 0]) < 0.45 * torso)
                           for w, h in ((RWRI, RHIP), (LWRI, LHIP))])
        wr = np.array([[K[i][RWRI, :2], K[i][LWRI, :2]] for i in idx if K[i] is not None])
        mot = float(np.mean(np.linalg.norm(np.diff(wr, axis=0), axis=2)) * per / torso)  # torso lengths / s
        mscore = 1.0 if 0.08 <= mot <= 0.8 else (0.5 if mot < 0.08 else 0.3)
        score = round(0.6 * neutral + 0.4 * mscore, 3)
        cand = dict(start=round(times[s], 2), end=round(times[min(s + nwin, n - 1)], 2), score=score,
                    neutral_start=round(neutral, 2), motion=round(mot, 2),
                    hands_on_body=onbody / nwin >= 0.4)
        if best is None or score > best["score"]:
            best = cand
    return d["file"], best, fails, round(times[-1], 1)


def main(kdir, odir, win_len, root=None):
    os.makedirs(odir, exist_ok=True)
    rows = []
    for p in sorted(glob.glob(os.path.join(kdir, "*.json"))):
        f, best, fails, dur = analyse(p, win_len, root)
        top = ", ".join(f"{k} {v}" for k, v in sorted(fails.items(), key=lambda x: -x[1])[:3])
        rows.append(dict(file=f, duration=dur, passes=bool(best), **(best or {}), main_fails=top))
    rows.sort(key=lambda r: (-r["passes"], -r.get("score", 0)))
    keys = ["file", "duration", "passes", "start", "end", "score", "neutral_start", "motion", "hands_on_body", "main_fails"]
    with open(os.path.join(odir, "prescreen.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{sum(r['passes'] for r in rows)} / {len(rows)} videos with a passing {win_len} s window")
    for r in rows[:20]:
        if r["passes"]:
            print(f"  {r['file']}: {r['start']}-{r['end']} s score {r['score']} neutral {r['neutral_start']} "
                  f"motion {r['motion']} hands_on_body {r['hands_on_body']}")


if __name__ == "__main__":
    opts = {a[2:].split("=")[0]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--")}
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], args[1], float(opts.get("len", 5.2)), opts.get("videos"))
