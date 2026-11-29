"""Side-by-side check of a colour correction: original video | chosen still | corrected video, playing together.

Also prints the mean luminance (Rec.601) of the still and of the middle-to-end frames of both videos, so the
correction can be judged by numbers as well as by eye.

Usage: python -I -X utf8 color_compare.py <original.mp4> <still.png> <corrected.mp4> <out.mp4> [--h=960]
"""
import sys
from fractions import Fraction
import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def frames(path):
    c = av.open(path)
    s = c.streams.video[0]
    rate = s.average_rate
    out = [f.to_image() for f in c.decode(s)]
    c.close()
    return out, rate


def luma(img):
    a = np.asarray(img, dtype=np.float32)[::4, ::4]
    return float((a @ [0.299, 0.587, 0.114]).mean())


def label(img, text):
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    d.rectangle([0, 0, img.width, 44], fill=(0, 0, 0))
    d.text((12, 8), text, fill=(255, 255, 255), font=font)
    return img


def main(orig, still, corr, out, h=960):
    a, rate = frames(orig)
    b, _ = frames(corr)
    s = Image.open(still).convert("RGB")
    w = round(a[0].width * h / a[0].height) // 2 * 2
    mid = slice(len(a) // 2, None)
    print(f"luma still {luma(s.resize(a[0].size)):.1f} | original {np.mean([luma(f) for f in a[mid]]):.1f}"
          f" | corrected {np.mean([luma(f) for f in b[mid]]):.1f} (mid to end)")
    sp = label(s.resize((w, h), Image.LANCZOS), "chosen still")
    oc = av.open(out, "w")
    st = oc.add_stream("libx264", rate=rate)
    st.width, st.height, st.pix_fmt, st.options = w * 3, h, "yuv420p", {"crf": "16"}
    for i, (fa, fb) in enumerate(zip(a, b)):
        canvas = Image.new("RGB", (w * 3, h))
        canvas.paste(label(fa.resize((w, h), Image.LANCZOS), "original"), (0, 0))
        canvas.paste(sp, (w, 0))
        canvas.paste(label(fb.resize((w, h), Image.LANCZOS), "colour corrected"), (w * 2, 0))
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
    main(*args[:4], h=int(opts.get("h", 960)))
