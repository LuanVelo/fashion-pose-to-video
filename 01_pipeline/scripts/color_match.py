"""Bring a generated video's brightness/colour back to its chosen first frame, without regenerating.

The W5 video drifts darker than the first frame it starts from (measured on 78 videos: -8 levels at frame 0,
about -19 mid/end, mostly the background). This applies a per-channel tone match to every frame:
for each channel, the frame's 2nd and 98th percentiles are mapped linearly onto the reference's, the correction is
smoothed over time (so it never flickers) and blended by --strength. The reference is the chosen first frame.
Mode "white": a per-channel GAIN only, from the bright end (90th percentile: background, light fabric),
so whites come back to the first frame's level and blacks stay black (no lifted shadows, no colour cast on hair/skin).
Mode "bg" (default, EXP-015, approved): per-channel gain that brings the BACKGROUND of each frame (border strips, pixels close to the
frame-0 background colour) back to the background of the video's own frame 0 (frame 0 matches the still; the video
then drifts darker). Fixes brightness and white-balance drift together; the first_frame argument is not used.
Mode "levels": the 2nd-98th percentile linear map (stronger, but it lifts shadows and can tint dark areas).

Smoothing (--smooth, frames): 1 since #99 (per-frame gain, mode bg). The background is static, so a per-frame gain is
stable, and it also removes the fast changes: the W5 flash of frames 0-3 and the W6 step at frame 16 (12 frames
of smoothing, EXP-015 / color_v2, missed them). Use 12 for modes white/levels.

Writes a NEW file (the original video is never touched), copying the audio track.

Usage: python -I -X utf8 color_match.py <video.mp4> <first_frame.png> <out.mp4> [--mode=white|levels|bg] [--strength=1.0] [--smooth=1]
"""
import sys
from fractions import Fraction
import av
import numpy as np
from PIL import Image

LO, HI = 2, 98
MODE = "bg"  # default since EXP-015 (approved 2026-11-29)
BG_TOL = 45  # mode bg: a border pixel counts as background if every channel is within this of the frame-0 background colour


def pct(a):
    small = a[::4, ::4].reshape(-1, 3)
    return np.percentile(small, LO, axis=0), np.percentile(small, HI, axis=0)


def main(src, ref_path, out, strength=1.0, smooth=1):
    c = av.open(src)
    vs = c.streams.video[0]
    rate = vs.average_rate
    frames = [f.to_ndarray(format="rgb24").astype(np.float32) for f in c.decode(vs)]
    c.close()
    H, W = frames[0].shape[:2]
    if MODE != "bg":  # modes white/levels compare to the still; mode bg uses the video's own frame 0
        ref = np.asarray(Image.open(ref_path).convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)
        rlo, rhi = pct(ref)
        rw = np.percentile(ref[::4, ::4].reshape(-1, 3), 90, axis=0)
    g, o = [], []
    if MODE == "bg":  # EXP-015: background of each frame back to the background of the video's own frame 0
        bw, bh = int(W * 0.12), int(H * 0.06)

        def border(a):
            return np.concatenate([a[:, :bw].reshape(-1, 3), a[:, -bw:].reshape(-1, 3), a[:bh, bw:-bw].reshape(-1, 3)])

        b0 = border(frames[0])
        bg_col = np.median(b0, axis=0)
        keep0 = np.abs(b0 - bg_col).max(1) < BG_TOL
        ref_bg = b0[keep0].mean(0)
    for a in frames:
        if MODE == "bg":
            b = border(a)
            keep = keep0 & (np.abs(b - bg_col).max(1) < BG_TOL)  # background in frame 0 and still background-like now
            g.append(ref_bg / np.maximum(b[keep].mean(0), 1.0) if keep.sum() > 1000 else np.ones(3))
            o.append(np.zeros(3))
        elif MODE == "white":  # x' = x * ref_white / frame_white
            fw = np.percentile(a[::4, ::4].reshape(-1, 3), 90, axis=0)
            g.append(rw / np.maximum(fw, 1.0))
            o.append(np.zeros(3))
        else:  # x' = (x - lo) * (rhi - rlo) / (hi - lo) + rlo
            lo, hi = pct(a)
            gain = (rhi - rlo) / np.maximum(hi - lo, 1.0)
            g.append(gain)
            o.append(rlo - lo * gain)
    g, o = np.array(g), np.array(o)
    if smooth > 1:  # moving average over time, edge-padded
        k = np.ones(smooth) / smooth
        pad = smooth // 2
        g = np.stack([np.convolve(np.pad(g[:, ch], pad, mode="edge"), k, "valid")[:len(frames)] for ch in range(3)], 1)
        o = np.stack([np.convolve(np.pad(o[:, ch], pad, mode="edge"), k, "valid")[:len(frames)] for ch in range(3)], 1)
    g = 1 + (g - 1) * strength
    o = o * strength

    ic = av.open(src)
    has_audio = bool(ic.streams.audio)
    oc = av.open(out, "w")
    ov = oc.add_stream("libx264", rate=rate)
    ov.width, ov.height, ov.pix_fmt, ov.options = W, H, "yuv420p", {"crf": "14"}
    oa = oc.add_stream_from_template(ic.streams.audio[0]) if has_audio else None
    for i, a in enumerate(frames):
        b = np.clip(a * g[i] + o[i], 0, 255).astype(np.uint8)
        vf = av.VideoFrame.from_ndarray(b, format="rgb24")
        vf.pts, vf.time_base = i, Fraction(1) / rate
        for p in ov.encode(vf):
            oc.mux(p)
    for p in ov.encode():
        oc.mux(p)
    if has_audio:
        for pkt in ic.demux(ic.streams.audio[0]):
            if pkt.dts is None:
                continue
            pkt.stream = oa
            oc.mux(pkt)
    oc.close()
    ic.close()
    print(f"{len(frames)} frames -> {out}; mean gain {g.mean(0).round(3)}, mean offset {o.mean(0).round(1)}")


if __name__ == "__main__":
    opts = {a[2:].split("=")[0]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--")}
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    MODE = opts.get("mode", "bg")
    main(args[0], args[1], args[2], float(opts.get("strength", 1.0)), int(opts.get("smooth", 1)))
