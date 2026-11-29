"""Compare colour corrections of one video: N panels playing together + drift numbers against the video's own frame 0.

Panels: original | chosen still | each corrected version (labelled). Numbers (per version, middle and end frame vs the
ORIGINAL's frame 0): background luminance gap, person luminance gap, background blue/red ratio gap.
Regions as in EXP-015: background = left/right 12 % strips + top 6 %; person = central box (30-70 % x, 15-85 % y).

Usage: python -I -X utf8 color_eval.py <original.mp4> <still.png> <out.mp4|-> <label>=<video.mp4> ... [--h=640]
       (out "-" = numbers only). Prints one JSON line.
"""
import json, sys
from fractions import Fraction
import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

Y = np.array([0.299, 0.587, 0.114], dtype=np.float32)


def frames(path):
    c = av.open(path)
    s = c.streams.video[0]
    rate = s.average_rate
    out = [f.to_ndarray(format="rgb24") for f in c.decode(s)]
    c.close()
    return out, rate


def regions(a):
    a = a[::2, ::2].astype(np.float32)
    H, W = a.shape[:2]
    bg = np.concatenate([a[:, :int(W * .12)].reshape(-1, 3), a[:, -int(W * .12):].reshape(-1, 3), a[:int(H * .06)].reshape(-1, 3)])
    pe = a[int(H * .15):int(H * .85), int(W * .3):int(W * .7)].reshape(-1, 3)
    return float((bg @ Y).mean()), float((pe @ Y).mean()), float(bg[:, 2].mean() / bg[:, 0].mean())


def label(img, text, size):
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", size)
    except OSError:
        font = ImageFont.load_default()
    d.rectangle([0, 0, img.width, int(size * 1.6)], fill=(0, 0, 0))
    d.text((10, int(size * 0.25)), text, fill=(255, 255, 255), font=font)
    return img


def main(orig, still, out, versions, h=640):
    o, rate = frames(orig)
    vids = [("original", o)] + [(lab, frames(p)[0]) for lab, p in versions]
    ref = regions(o[0])
    res = {}
    for lab, fr in vids:
        res[lab] = {}
        for pos, i in (("mid", len(fr) // 2), ("end", len(fr) - 1)):
            r = regions(fr[i])
            res[lab][pos] = {"bgY": round(r[0] - ref[0], 1), "peY": round(r[1] - ref[1], 1), "bgBR": round(r[2] - ref[2], 4)}
    print(json.dumps(res))
    if out == "-":
        return
    w = round(o[0].shape[1] * h / o[0].shape[0]) // 2 * 2
    fs = max(14, h // 32)
    panels = [("original", o), ("chosen still", None)] + vids[1:]
    sp = label(Image.open(still).convert("RGB").resize((w, h), Image.LANCZOS), "chosen still", fs)
    oc = av.open(out, "w")
    st = oc.add_stream("libx264", rate=rate)
    st.width, st.height, st.pix_fmt, st.options = w * len(panels), h, "yuv420p", {"crf": "16"}
    for i in range(min(len(fr) for _, fr in vids)):
        canvas = Image.new("RGB", (w * len(panels), h))
        for k, (lab, fr) in enumerate(panels):
            img = sp if fr is None else label(Image.fromarray(fr[i]).resize((w, h), Image.LANCZOS), lab, fs)
            canvas.paste(img, (k * w, 0))
        vf = av.VideoFrame.from_image(canvas)
        vf.pts, vf.time_base = i, Fraction(1) / rate
        for p in st.encode(vf):
            oc.mux(p)
    for p in st.encode():
        oc.mux(p)
    oc.close()


if __name__ == "__main__":
    opts = {x[2:].split("=")[0]: x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--")}
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(args[0], args[1], args[2], [tuple(v.split("=", 1)) for v in args[3:]], h=int(opts.get("h", 640)))
