"""Live progress card for a product x pose sweep (EXP-014): one page, regenerated from the files on disk.

Reads a plan JSON (phases = poses, items = products) and the state of every pair from the folders:
  first-frame candidates  OUT/motion/frame0/<product>__<pose>/s*/frame0_*.png
  chosen first frame      IN/motion/frame0/<product>__<pose>__s<seed>.png
  video                   OUT/motion/video/<product>__<pose>/s<seed>-v<vseed>/video_*.mp4 (+ report.mp4 = finished)
  rendering now           ComfyUI /queue (the running prompt's name)
  verdicts                <experiment>/verdicts.json  {"<product>__<pose>": {"claude": "PASS|PARTIAL|FAIL", "note": "...", "user": "..."}}
Delivery %: per pair 25 % first frame chosen, 60 % video finished, 15 % reviewed by Claude; the user's check is shown apart.
ETA from the measured average durations. The page reloads itself every 20 s.

Usage: python -I -X utf8 progress_page.py <plan.json> <out.html> [--loop]
"""
import sys, os, json, glob, time, html, datetime, urllib.request

IN = r"D:\Comfy-Desktop\ComfyUI-Shared\input"
OUT = r"D:\Comfy-Desktop\ComfyUI-Shared\output"


def running_name():
    try:
        q = json.loads(urllib.request.urlopen("http://127.0.0.1:8188/queue", timeout=3).read())
        r = q.get("queue_running") or []
        return r[0][2].get("1", {}).get("inputs", {}).get("value", "") if r else ""
    except Exception:
        return ""


def state(prod, pose, vseed, run):
    name = f"{prod}__{pose}"
    cands = sorted(glob.glob(os.path.join(OUT, "motion", "frame0", name, "s*", "frame0_*.png")))
    chosen = glob.glob(os.path.join(IN, "motion", "frame0", f"{name}__s*.png"))
    seed = chosen[0].rsplit("__s", 1)[1][:-4] if chosen else None
    vdir = os.path.join(OUT, "motion", "video", name, f"s{seed}-v{vseed}") if seed else None
    vids = sorted(glob.glob(os.path.join(vdir, "video_0*.mp4"))) if vdir else []
    done = bool(vdir) and os.path.exists(os.path.join(vdir, "report.mp4"))
    t = lambda p: os.path.getmtime(p)
    s = dict(name=name, n_cands=len(cands), seed=seed, video=bool(vids), done=done,
             rendering=bool(run) and run.startswith(name + "/"),
             f0_start=min(map(t, cands)) if cands else None, f0_end=max(map(t, cands)) if cands else None,
             v_end=t(vids[-1]) if vids else None,
             rel=os.path.relpath(vdir, os.path.join(OUT, "motion", "video")).replace(os.sep, "/") if vdir else None)
    return s


def hands_conflict(name):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import run_product, io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        return run_product.hands_warning(*name.split("__"))


def build(plan_path, out):
    plan = json.load(open(plan_path, encoding="utf-8"))
    vpath = os.path.join(os.path.dirname(plan_path), "verdicts.json")
    verdicts = json.load(open(vpath, encoding="utf-8")) if os.path.exists(vpath) else {}
    run = running_name()
    vseed = plan.get("video_seed", 20261121)
    phases, all_pct, f0_durs, v_durs = [], [], [], []
    for ph in plan["phases"]:
        items = []
        for prod in plan["products"]:
            s = state(prod, ph["pose"], vseed, run)
            v = verdicts.get(s["name"], {})
            pct = (25 if s["seed"] else 0) + (60 if s["done"] else 0) + (15 if v.get("claude") else 0)
            s.update(pct=pct, verdict=v)
            items.append(s)
            all_pct.append(pct)
        # durations: first frames per product (consecutive end times), video per product
        f0e = sorted(i["f0_end"] for i in items if i["f0_end"])
        f0_durs += [b - a for a, b in zip(f0e, f0e[1:]) if 0 < b - a < 900]
        ve = sorted(i["v_end"] for i in items if i["v_end"])
        v_durs += [b - a for a, b in zip(ve, ve[1:]) if 0 < b - a < 900]
        phases.append((ph, items))
    f0_avg = sum(f0_durs) / len(f0_durs) if f0_durs else 150
    v_avg = sum(v_durs) / len(v_durs) if v_durs else 230
    total = sum(all_pct) / (100 * len(all_pct)) * 100 if all_pct else 0

    def chip(label, cls):
        return f'<span class="c {cls}">{label}</span>'

    rows_html = []
    remaining_s = 0
    all_left = 0
    for ph, items in phases:
        ppct = sum(i["pct"] for i in items) / len(items)
        started = any(i["n_cands"] for i in items)
        user_done = all(i["verdict"].get("user") for i in items)
        # ETA for this phase (only phases started or the next one)
        left_f0 = sum(1 for i in items if not i["seed"] and i["n_cands"] < 6)
        left_v = sum(1 for i in items if not i["done"])
        ph_left = left_f0 * f0_avg + left_v * v_avg
        all_left += ph_left
        remaining_s += ph_left if started else 0
        status = ("✅ revisada por você" if user_done else "aguardando sua revisão" if ppct >= 100 else
                  "em andamento" if started else "não iniciada")
        trs = []
        for i in items:
            v = i["verdict"]
            f0 = (chip(f"1º quadro s{i['seed']}", "ok") if i["seed"] else
                  chip(f"candidatos {i['n_cands']}/6", "run" if i["n_cands"] else "todo"))
            vid = (chip("vídeo pronto", "ok") if i["done"] else chip("gerando vídeo…", "run") if i["seed"] and (i["rendering"] or i["video"]) else
                   chip("vídeo", "todo"))
            cl = (chip("Claude: " + v["claude"], {"PASS": "ok", "PARTIAL": "warn", "FAIL": "bad"}.get(v["claude"], "ok"))
                  if v.get("claude") else chip("revisão Claude", "todo"))
            us = (chip("Você: " + v["user"], "bad" if v["user"] == "FAIL" else "ok") if v.get("user") else chip("sua revisão", "todo"))
            link = f'<a href="{i["rel"]}/report.mp4" target="_blank">report</a>' if i["done"] else ""
            note = html.escape(v.get("note", ""))
            if hands_conflict(i["name"]):
                note = '<b style="color:#e0b040">⚠ objeto na mão × pose de mãos livres.</b> ' + note
            trs.append(f'<tr><td><b>{html.escape(i["name"].split("__")[0])}</b></td><td>{f0}</td><td>{vid}</td><td>{cl}</td>'
                       f'<td>{us}</td><td class=n>{note}</td><td>{link}</td>'
                       f'<td><div class=bar><i style="width:{i["pct"]}%"></i></div></td></tr>')
        eta = (datetime.datetime.now() + datetime.timedelta(seconds=ph_left)).strftime("%H:%M") if ph_left and started else ""
        rows_html.append(
            f'<details {"open" if started else ""}><summary><b>Fase {ph["n"]}: {html.escape(ph["pose"])}</b> — {status} — '
            f'{ppct:.0f}%{" · termina ~" + eta if eta else ""}<div class=bar><i style="width:{ppct}%"></i></div></summary>'
            f'<table><colgroup><col style=width:14%><col style=width:12%><col style=width:11%><col style=width:12%><col style=width:10%><col style=width:28%><col style=width:6%><col style=width:7%></colgroup><tr><th>Produto</th><th>1º quadro</th><th>Vídeo</th><th>Claude</th><th>Você</th><th>Nota</th><th></th><th>%</th></tr>'
            + "".join(trs) + "</table></details>")
    now = datetime.datetime.now()
    page = ("<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=20><title>" + html.escape(plan["title"]) + "</title>"
            "<style>body{font:14px system-ui;background:#111;color:#eee;margin:18px;max-width:1200px}a{color:#8cf}"
            ".bar{height:8px;background:#333;border-radius:4px;overflow:hidden;margin:4px 0}.bar i{display:block;height:100%;background:#2a7}"
            "details{background:#1b1b1b;border-radius:6px;padding:8px 12px;margin:10px 0}summary{cursor:pointer}"
            "table{border-collapse:collapse;width:100%;margin-top:6px;table-layout:fixed}td,th{padding:4px 6px;border-bottom:1px solid #2a2a2a;text-align:left;vertical-align:top}"
            ".c{padding:1px 7px;border-radius:9px;font-size:12px;white-space:nowrap}.ok{background:#1f5f3a}.run{background:#7a5a10}"
            ".todo{background:#333;color:#999}.warn{background:#8a6a00}.bad{background:#8a2a2a}.n{color:#bbb;font-size:12px;max-width:340px}"
            ".big{font-size:28px;font-weight:700}</style>"
            f"<h2>{html.escape(plan['title'])}</h2>"
            f"<div class=big>{total:.0f}% entregue</div><div class=bar><i style='width:{total}%'></i></div>"
            f"<p>Agora: <b>{html.escape(run) or 'ComfyUI parado'}</b> · média medida: 6 candidatos {f0_avg / 60:.1f} min/produto, vídeo {v_avg / 60:.1f} min · "
            f"máquina restante: fase atual ~{remaining_s / 60:.0f} min, todas as fases ~{all_left / 3600:.1f} h (sem contar as revisões) · atualizado {now:%H:%M:%S}</p>"
            f"<p><a href='{html.escape(plan.get('review_page', ''))}'>página de revisão</a> · fases só avançam depois da sua revisão</p>"
            + "".join(rows_html))
    tmp = out + ".tmp"
    open(tmp, "w", encoding="utf-8").write(page)
    os.replace(tmp, out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--loop" in sys.argv:
        while True:
            try:
                build(args[0], args[1])
            except Exception as e:
                print("error", e, flush=True)
            time.sleep(15)
    else:
        build(args[0], args[1])
