"""Stage 4 of the flow (after W6): remove the colour/light drift of every upscaled video in a batch (EXP-015, approved).

For each OUT/motion/upscale/<tag>/<name>/video_1080x1920_*.mp4 (newest), runs `color_match.py --mode=bg`
(background of each frame back to the background of the video's own frame 0, per-frame gain since #99:
also removes the flash of frames 0-3 and the upscale step at frame 16) and writes video_1080x1920_color_v3.mp4
next to it. The upscaled file is kept. Videos already corrected are skipped.

Usage: python -I -X utf8 color_batch.py <tag>          e.g. color_batch.py EXP-014
"""
import glob, os, subprocess, sys

OUT = r"D:\Comfy-Desktop\ComfyUI-Shared\output\motion"
HERE = os.path.dirname(os.path.abspath(__file__))


def main(tag):
    done = 0
    for d in sorted(glob.glob(os.path.join(OUT, "upscale", tag, "*", ""))):
        vids = sorted(glob.glob(os.path.join(d, "video_1080x1920_0*.mp4")), key=os.path.getmtime)
        out = os.path.join(d, "video_1080x1920_color_v3.mp4")
        if not vids or os.path.exists(out):
            continue
        # mode bg does not use the first-frame argument; the video itself is passed to keep the call signature
        subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(HERE, "color_match.py"), vids[-1], vids[-1], out,
                        "--mode=bg", "--smooth=1"], check=True)
        done += 1
    print(f"{done} corrected -> video_1080x1920_color_v3.mp4 in OUT/motion/upscale/{tag}/*/")


if __name__ == "__main__":
    main(sys.argv[1])
