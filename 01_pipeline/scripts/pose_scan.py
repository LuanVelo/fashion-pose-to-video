"""Pose keypoints for whole source videos (EXP-012 pre-screen). No generation.

Runs SDPose (sdpose_wholebody_fp16, the W1 v3 model) in-process on every source video, sampled at FPS frames per
second, and writes one OpenPose-frames JSON per video (plus the sample times) to <out dir>/<video name>.json.
Videos already done are skipped. Free ComfyUI's VRAM first (POST /free).

Usage: python -I -X utf8 pose_scan.py <review.json> <videos root> <out dir> [--fps=8]
Only the videos with verdict "ok" in review.json are scanned.
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose_keypoints as pk  # sets up the ComfyUI path
import numpy as np, torch, av
from PIL import Image

W = 576  # canvas width; height follows the video aspect ratio (multiple of 8)


def frames(path, fps):
    c = av.open(path)
    s = c.streams.video[0]
    out, times, nxt = [], [], 0.0
    for f in c.decode(s):
        t = float(f.pts * f.time_base)
        if t + 1e-6 >= nxt:
            out.append(f.to_image().convert("RGB"))
            times.append(round(t, 3))
            nxt += 1.0 / fps
    c.close()
    return out, times


def main(review, root, outdir, fps):
    import comfy.sd, comfy.sample  # noqa: F401
    from comfy_extras.nodes_sdpose import SDPoseKeypointExtractor
    os.makedirs(outdir, exist_ok=True)
    vids = [v for v in json.load(open(review, encoding="utf-8")) if v["verdict"] == "ok"]
    model, _, vae, *_ = comfy.sd.load_checkpoint_guess_config(pk.CKPT, output_vae=True, output_clip=False)
    t0 = time.time()
    for i, v in enumerate(vids):
        name = os.path.splitext(os.path.basename(v["file"]))[0]
        out = os.path.join(outdir, name + ".json")
        if os.path.exists(out):
            continue
        ims, times = frames(os.path.join(root, v["file"]), fps)
        H = round(W * ims[0].height / ims[0].width / 8) * 8
        arr = np.stack([np.asarray(im.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0 for im in ims])
        with torch.inference_mode():
            res = SDPoseKeypointExtractor.execute(model, vae, torch.from_numpy(arr), 16)
        kp = res.result[0] if hasattr(res, "result") else res[0]
        json.dump({"file": v["file"], "fps": fps, "times": times, "frames": kp}, open(out, "w"))
        print(f"[{i + 1}/{len(vids)}] {name}: {len(kp)} frames, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    opts = {a[2:].split("=")[0]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--")}
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], args[1], args[2], float(opts.get("fps", 8)))
