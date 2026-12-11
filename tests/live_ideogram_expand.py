r"""Manual check (not part of run_all.py): Ideogram 4.6 Expand image through the real bridge (user 10.12.).

Expand with Ideogram 4.6 left the margin unfilled with the generic "Replace white (The white margin ...)" text; the fix
sends bridge.IDEOGRAM46_OUTPAINT_PROMPT. Every case grows a photo with a transparent margin and runs the plugin's Expand
twice with the same seed (window factory settings of Ideogram 4.6 / Expand):

    N  the plugin today (the new sentence)
    O  the old generic text (bridge.outpaint_prompt without a workflow name)

    python tests\live_ideogram_expand.py run [--dry] [--seeds 1]
    python tests\live_ideogram_expand.py view <folder>

Output: data\ideogram-expand\<time>\ (eingabe\, bilder\, records.json, vergleich.html). Needs the GPU: remind the user first.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_teststrecke as ts  # noqa: E402  (isolates PCCOMFY_HOME; window_request, run_one)

from PIL import Image  # noqa: E402

import test_reference_mode as T  # noqa: E402
from pccomfy import bridge  # noqa: E402
from pccomfy.comfy import ComfyUI  # noqa: E402

PHOTOS = Path(r"C:\programs\testpics magnific\2MP")
OUT = ts.ROOT / "data" / "ideogram-expand"
GROW = 0.25
# (file, margin sides as fractions of the picture: left, top, right, bottom, typed text)
CASES = (
    ("10_trees-growing-forest.png", (0, GROW, 0, 0), ""),
    ("06_happy-family-park.png", (0, 0, 0, GROW), ""),
    ("11_view-modern-construction.png", (GROW, 0, 0, GROW), ""),
    ("03_father-with-little.png", (0, 0, GROW, 0), "a sunny garden with a wooden fence"),
)
# --portrait: tall pictures with a bottom margin, the shape of the failing runs of 10.12. (672 x 1536 on the canvas)
PORTRAIT = (("04_front-view-boy.png", (0, 0, 0, 0.33), ""), ("05_full-shot-kid.png", (0, 0, 0, 0.33), ""),
            ("07_man-with-tablet.png", (0, 0, 0, 0.33), ""))
USERPIC = (("userpic.png", None, ""),)
FORMS = (("N", "neuer Satz (Plugin heute)"), ("O", "alter Text (Replace white …)"),
         ("U", "dein Text: outpaint the white area, + alter Text"))
_orig = bridge.outpaint_prompt
PORTRAITS = [False]


def grown(name: str, sides) -> Image.Image:
    if name == "userpic.png":              # the user's own failing picture (10.12.): white 475 px on the left, made transparent
        im = Image.open(OUT / name).convert("RGBA")
        im.paste((0, 0, 0, 0), (0, 0, 475, im.height))
        return im
    im = Image.open(PHOTOS / name).convert("RGBA")
    im.thumbnail((1280, 1280))
    if PORTRAITS[0]:                       # crop to a tall 7:12 picture first
        w = min(im.width, round(im.height * 7 / 12))
        im = im.crop(((im.width - w) // 2, 0, (im.width + w) // 2, im.height))
    l, t, r, b = (round(v * s) for v, s in zip(sides, (im.width, im.height, im.width, im.height)))
    c = Image.new("RGBA", (im.width + l + r, im.height + t + b), (0, 0, 0, 0))
    c.paste(im, (l, t))
    return c


def cmd_run(a) -> int:
    if not ts.comfy_up():
        sys.exit(f"ComfyUI is not running ({ts.URL}).")
    real = ComfyUI(ts.URL)
    app = ts.base.make_app(ts.URL)
    app.inv = ts.make_inventory(real)
    out = (OUT / (("dry-" if a.dry else "") + time.strftime("%Y%m%d-%H%M%S"))).resolve()
    for sub in ("eingabe", "bilder"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    recs, failed, t0 = {}, 0, time.time()
    cases = USERPIC if a.userpic else PORTRAIT if a.portrait else CASES
    PORTRAITS[0] = a.portrait
    jobs = [(c, k, f) for c in range(len(cases)) for k in range(a.seeds) for f in FORMS if f[0] in a.forms]
    for i, (c, k, (form, what)) in enumerate(jobs, 1):
        name, sides, text = cases[c]
        pic = grown(name, sides)
        req = ts.window_request(app, "ideogram46", "outpaint", text)
        req.params = replace(req.params, seed=ts.SEED + k)
        req.variants = 1
        if a.turbo:
            req.turbo = True
        jid = f"c{c + 1:02d}-s{k + 1}-{form}"
        if form == "N" and k == 0:
            pic.save(out / "eingabe" / f"c{c + 1:02d}.png")
        bridge.outpaint_prompt = {"N": _orig,
                                  "O": lambda p, e, kp, cv, wf=None: _orig(p, e, kp, cv, None),
                                  "U": lambda p, e, kp, cv, wf=None: _orig("outpaint the white area" + (", " + p if p else ""), e, kp, cv, None)}[form]
        comfy = T.FakeComfy() if a.dry else real
        t1 = time.time()
        try:
            res, rec = ts.run_one(comfy, req, pic, None)
        except Exception as e:                   # noqa: BLE001  one failing picture must not stop the round
            failed += 1
            recs[jid] = {"error": f"{type(e).__name__}: {e}"}
            print(f"{i}/{len(jobs)} {jid}: FAILED {recs[jid]['error']}", flush=True)
            continue
        finally:
            bridge.outpaint_prompt = _orig
        recs[jid] = dict(case=c + 1, seed=k + 1, form=form, what=what, prompt=rec.get("prompt", ""), file=name,
                         seconds=round(time.time() - t1, 1))
        if a.dry:
            print(f"{i}/{len(jobs)} {jid}: {len(comfy.graphs)} graph(s); {recs[jid]['prompt'][:110]!r}", flush=True)
            continue
        res.save(out / "bilder" / f"{jid}.png")
        (out / "records.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
        left = (time.time() - t0) / i * (len(jobs) - i) / 60
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s (noch etwa {left:.0f} min)", flush=True)
    app.root.destroy()
    if a.dry:
        print(f"DRY: {len(jobs)} runs, {failed} failed")
        return failed
    page = write_view(out)
    print(f"\nDONE in {(time.time() - t0) / 60:.1f} min, {failed} failed\nView: {page.as_uri()}", flush=True)
    return failed


def write_view(out: Path) -> Path:
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rows = []
    for c in sorted({r["case"] for r in recs.values() if "case" in r}):
        cid = f"c{c:02d}"
        rr = [(k, r) for k, r in sorted(recs.items()) if r.get("case") == c]
        cells = [f'<div class="cell"><a href="eingabe/{cid}.png"><img src="eingabe/{cid}.png"></a><div class="meta">Eingabe</div></div>']
        for k, r in rr:
            cells.append(f'<div class="cell"><a href="bilder/{k}.png"><img src="bilder/{k}.png"></a>'
                         f'<div class="meta"><b>{r["form"]}</b> {html.escape(r["what"])} · {r["seconds"]} s<br>{html.escape(r["prompt"][:160])}</div></div>')
        rows.append(f"<h2>Fall {c}: {html.escape(rr[0][1]['file'])}</h2><div class=\"row\">{''.join(cells)}</div>")
    page = out / "vergleich.html"
    page.write_text(f"<!doctype html><meta charset=utf-8><title>Ideogram 4.6 Expand</title><style>{ts.CSS}</style>"
                    f"<h1>Ideogram 4.6 Expand: N (neuer Satz) gegen O (alter Text)</h1>{''.join(rows)}", encoding="utf-8")
    return page


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--dry", action="store_true")
    r.add_argument("--turbo", action="store_true", help="Turbo checkbox on, as in the window runs of 10.12. 14:39")
    r.add_argument("--userpic", action="store_true")
    r.add_argument("--portrait", action="store_true")
    r.add_argument("--forms", default="NOU")
    r.add_argument("--seeds", type=int, default=1)
    v = sub.add_parser("view")
    v.add_argument("folder")
    a = ap.parse_args(argv)
    if a.cmd == "view":
        print(write_view(Path(a.folder)).as_uri())
        return 0
    return cmd_run(a)


if __name__ == "__main__":
    sys.exit(main())
