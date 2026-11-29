"""Queue W6 v3 (RelayVSR x2 -> 1080x1920) for every video in a folder, without touching the originals.

Each <src>/**/<name>.mp4 is copied to IN/motion/upscale/<tag>/<name>.mp4 (ComfyUI only reads input/) and queued with
W6_upscale_v3_api.json, overriding the video file, the name and the base folder, so the outputs land in
OUT/motion/upscale/<tag>/<name>/video_2x_*.mp4 and video_1080x1920_*.mp4. Videos already upscaled there are skipped.
Waits for ComfyUI to answer before queuing. Only queues: run it only when the user asked for the upscale.

Usage: python -I -X utf8 upscale_batch.py <src folder> <tag>
"""
import glob, json, os, shutil, sys, time, urllib.request

IN = r"D:\Comfy-Desktop\ComfyUI-Shared\input\motion"
OUT = r"D:\Comfy-Desktop\ComfyUI-Shared\output\motion"
URL = "http://127.0.0.1:8188"
API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "workflows", "W6_upscale_v3_api.json")


def wait_comfy():
    while True:
        try:
            urllib.request.urlopen(URL + "/queue", timeout=3).read()
            return
        except Exception:
            print("waiting for ComfyUI...", flush=True)
            time.sleep(10)


def main(src, tag):
    base = json.load(open(API, encoding="utf-8"))
    vids = sorted(glob.glob(os.path.join(src, "**", "*.mp4"), recursive=True))
    wait_comfy()
    queued = 0
    for v in vids:
        name = os.path.splitext(os.path.basename(v))[0]
        if glob.glob(os.path.join(OUT, "upscale", tag, name, "video_1080x1920*.mp4")):
            print("skip (done)", name)
            continue
        dst = os.path.join(IN, "upscale", tag, name + ".mp4")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst):
            shutil.copy2(v, dst)
        g = json.loads(json.dumps(base))
        g["1"]["inputs"]["value"] = name
        g["2"]["inputs"]["string_a"] = f"motion/upscale/{tag}/"
        g["10"]["inputs"]["file"] = f"motion/upscale/{tag}/{name}.mp4"
        req = urllib.request.Request(URL + "/prompt", data=json.dumps({"prompt": g}).encode(),
                                     headers={"Content-Type": "application/json"})
        r = json.loads(urllib.request.urlopen(req).read())
        queued += 1
        print("queued", name, r.get("prompt_id"), flush=True)
    print(f"{queued} queued, {len(vids) - queued} skipped -> OUT/motion/upscale/{tag}/")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
