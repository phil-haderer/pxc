r"""Manual check (not part of run_all.py): Ideogram 4.6 Edit with a box, step 1 of docs/plan/ideogram46-bbox.md
(user 11.12.: "ja probe machen").

Does Ideogram 4.6 Edit follow a box ([ymin, xmin, ymax, xmax] on 0-1000, y first) in its edit caption? Six photos, each
with one change whose place is hard to name in words (the brown goat of two, the cup of two ...). Per photo and seed:

    a  today's Edit: the Magic Prompt writes the caption (it sees the picture and the typed text)
    b  the caption of (a) with "bbox" in every content_change_instructions entry, writer off (same seed)
    c  (b) only inside the box (soft edge), the rest the original: what a layer mask around the box would give (no GPU)
    d  way B: PxC builds the caption itself from the typed text with the box, no Magic Prompt (same seed)

    python tests\live_ideogram46_bbox.py open --images "<testpics magnific>\2MP"   (the six photos into PhotoCraft)
    python tests\live_ideogram46_bbox.py run --from-pc [--seeds 2]   (the open ones: his selection is the box)
    python tests\live_ideogram46_bbox.py run --images "<testpics magnific>\2MP" [--dry] [--seeds 2]   (the boxes below)
    python tests\live_ideogram46_bbox.py view <folder>

The graph is workflows/ideogram46-edit.json without the reference slots, the picture scaled to about 1 MP (multiple of 32,
as the window's base_res 1024). Output: data\ideogram46-bbox\<time>\ (eingabe\, bilder\, captions\, records.json,
vergleich.html). Needs the GPU: remind the user first. Nothing in the plugin changes.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import socket
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from pccomfy import workflows  # noqa: E402

URL = "http://127.0.0.1:8188"
OUT = ROOT / "data" / "ideogram46-bbox"
GRAPH = ROOT / "workflows" / "ideogram46-edit.json"
SEED = 1234
OUT_NODE, WRITER, VGL = "16", "7", "52"

# (photo file, typed text, box [ymin, xmin, ymax, xmax] on 0-1000, what the box holds)
CASES = [
    ("05_full-shot-kid.png", "Turn the goat into a sheep.", [410, 715, 920, 1000], "die braune Ziege rechts (zwei Ziegen)"),
    ("06_happy-family-park.png", "Give the child a red baseball cap.", [330, 280, 780, 520],
     "das kleine Kind links (zwei Kinder)"),
    ("08_psychological-therapy-support.png", "Make the man's sweater red.", [390, 340, 720, 460],
     "der Mann hinten in der Mitte (nicht der vorne)"),
    ("09_students-working-study.png", "Turn the paper cup into a red apple.", [355, 225, 420, 275],
     "der linke Becher neben dem Handy (zwei Becher)"),
    ("10_trees-growing-forest.png", "Turn the tree into a birch tree with white bark.", [0, 700, 830, 770],
     "der dicke Stamm rechts der Mitte (viele Bäume)"),
    ("11_view-modern-construction.png", "Make the truck blue.", [0, 670, 330, 1000],
     "der Lkw hinten rechts oben (nicht der vorne)"),
]
FORMS = {
    "a": "heute: Magic Prompt, ohne Kasten",
    "b": "Beschriftung von a + Kasten",
    "c": "b nur im Kasten (weicher Rand), sonst Original",
    "d": "Weg B: eigene Beschriftung mit Kasten, ohne Magic Prompt",
}


def one_mp(pic: Image.Image) -> Image.Image:
    """About 1 MP, both sides a multiple of 32 (the window's base_res 1024 for Edit)."""
    w, h = pic.size
    s = math.sqrt(1024 * 1024 / (w * h))
    return pic.resize((max(32, round(w * s / 32) * 32), max(32, round(h * s / 32) * 32)), Image.LANCZOS)


def box_px(box, size) -> tuple[int, int, int, int]:
    """[ymin, xmin, ymax, xmax] on 0-1000 -> (left, top, right, bottom) in pixels."""
    w, h = size
    y0, x0, y1, x1 = box
    return round(x0 * w / 1000), round(y0 * h / 1000), round(x1 * w / 1000), round(y1 * h / 1000)


def box_mask(box, size) -> Image.Image:
    """The box grown by 3 % of the short side, then blurred: the soft layer mask of form c."""
    w, h = size
    g = round(0.03 * min(w, h))
    l, t, r, b = box_px(box, size)
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rectangle([l - g, t - g, r + g, b + g], fill=255)
    return m.filter(ImageFilter.GaussianBlur(g))


def base_graph(prompt: str, image_name: str, seed: int) -> dict:
    g = json.loads(GRAPH.read_text(encoding="utf-8"))
    for slot in ("301", "302", "303"):
        g.pop(slot)
    for n in g.values():
        for k in [k for k, v in n.get("inputs", {}).items() if isinstance(v, list) and v and v[0] in ("301", "302", "303")]:
            del n["inputs"][k]
    g["55"]["inputs"]["image"] = image_name
    g[WRITER]["inputs"]["prompt"] = prompt
    g["11"]["inputs"]["noise_seed"] = seed
    return g


def parse_caption(text: str):
    """The writer's caption as a dict, or None."""
    try:
        return json.loads(text)
    except ValueError:
        i, j = text.find("{"), text.rfind("}")
        if 0 <= i < j:
            try:
                return json.loads(text[i:j + 1])
            except ValueError:
                return None
    return None


def with_box(cap: dict, box) -> tuple[dict, int]:
    """A copy of the caption with "bbox" (after "type") in every content_change_instructions entry; (caption, count)."""
    cap = json.loads(json.dumps(cap))
    inner = cap.get("instruction_caption", cap)
    n = 0
    entries = inner.get("content_change_instructions") or []
    for i, e in enumerate(entries):
        if isinstance(e, dict):
            entries[i] = {**{k: v for k, v in e.items() if k == "type"}, "bbox": list(box),
                          **{k: v for k, v in e.items() if k not in ("type", "bbox")}}
            n += 1
    return cap, n


def own_caption(prompt: str, box) -> dict:
    """Way B: the caption from the typed text alone."""
    return {"instruction_caption": {
        "high_level_instruction": prompt,
        "content_change_instructions": [{"type": "obj", "bbox": list(box), "desc": prompt}],
        "content_that_stay_the_same": [], "style_change_instructions": [], "style_that_stay_the_same": []}}


def compact(cap: dict) -> str:
    return json.dumps(cap, ensure_ascii=False, separators=(",", ":"))


def comfy_up(url: str) -> bool:
    host, port = url.split("//")[-1].split(":")[0], int(url.rsplit(":", 1)[-1].strip("/"))
    try:
        socket.create_connection((host, port), timeout=2).close()
        return True
    except OSError:
        return False


def cmd_dry(a) -> int:
    from live_layout_flux3_probe import check_graph, fetch_info
    sample = own_caption(CASES[0][1], CASES[0][2])
    graphs = {"a": base_graph(CASES[0][1], "x.png", SEED),
              "b/d": workflows.bypass_prompt_writer(base_graph(CASES[0][1], "x.png", SEED), compact(sample))}
    info = fetch_info(a.url, {n["class_type"] for g in graphs.values() for n in g.values()})
    failed = 0
    for name, g in graphs.items():
        bad = check_graph(g, info) if info is not None else ["ComfyUI antwortet nicht"]
        failed += bool(bad)
        print(f"{name}: {'ok' if not bad else 'PROBLEM: ' + '; '.join(bad)}  ({len(g)} Knoten, "
              f"Schreiber {'drin' if WRITER in g else 'raus'})")
    fake = {"instruction_caption": {"high_level_instruction": "x", "content_change_instructions": [
        {"type": "obj", "desc": "y"}], "content_that_stay_the_same": []}}
    print("with_box:", compact(with_box(fake, [1, 2, 3, 4])[0]))
    for name, *_r in CASES:
        if not (Path(a.images) / name).exists():
            failed += 1
            print(f"FEHLT: {name}")
    print(f"DRY: {failed} Probleme")
    return failed


DOC = "ideo46bbox-c"     # the name of the opened copies: ideo46bbox-c01.png ...


def connect_pc():
    from pccomfy import config as cfgmod
    from pccomfy.photocraft import PhotoCraft
    pcc = cfgmod.load()["photocraft"]
    pc = PhotoCraft(pcc["host"], int(pcc["port"]), token_file=pcc["token_file"], headless=False)
    pc.connect()
    ex = Path(pcc["exchange_dir"]).expanduser()
    ex.mkdir(parents=True, exist_ok=True)
    return pc, ex


def cmd_open(a) -> int:
    """Copies of the six photos (about 1 MP) into PxC's exchange folder, each opened in PhotoCraft."""
    pc, ex = connect_pc()
    for c, (name, prompt, _box, what) in enumerate(CASES, 1):
        f = f"{DOC}{c:02d}.png"
        one_mp(Image.open(Path(a.images) / name).convert("RGB")).save(ex / f)
        pc.open(f)
        print(f"c{c:02d} geöffnet: {f}  ·  „{prompt}“  ·  Auswahl um {what}")
    return 0


def from_pc() -> dict[int, tuple[Image.Image, list[int]]]:
    """The open ideo46bbox documents that hold a selection: {case: (picture, box on 0-1000 from the selection)}."""
    import re
    from pccomfy.bridge import Bridge
    pc, ex = connect_pc()
    br = Bridge(pc, None, ex)
    got = {}
    for d in pc.session().get("documents", []):
        m = re.search(DOC + r"(\d\d)", str(d.get("name", "")))
        if not m:
            continue
        c = int(m.group(1))
        pc.activate(d["index"])
        if not pc.document().get("hasSelection"):
            print(f"c{c:02d}: keine Auswahl, übersprungen")
            continue
        pic, mask = br._export(d["index"], f"bbox{c:02d}", need_mask=True)
        bb = mask.point(lambda v: 255 if v >= 128 else 0).getbbox()
        if not bb:
            print(f"c{c:02d}: leere Auswahl, übersprungen")
            continue
        w, h = pic.size
        l, t, r, b = bb
        got[c] = (pic.convert("RGB"), [round(t * 1000 / h), round(l * 1000 / w), round(b * 1000 / h), round(r * 1000 / w)])
        print(f"c{c:02d}: Kasten {got[c][1]}")
    return got


def cmd_run(a) -> int:
    if a.dry:
        return cmd_dry(a)
    if not comfy_up(a.url):
        sys.exit(f"ComfyUI is not running ({a.url}).")
    if a.from_pc:
        open_pcs = from_pc()
        if not open_pcs:
            sys.exit("Kein offenes ideo46bbox-Bild mit Auswahl in PhotoCraft.")
    else:
        if not a.images:
            sys.exit("--images oder --from-pc angeben.")
        open_pcs = {c: (Image.open(Path(a.images) / CASES[c - 1][0]).convert("RGB"), CASES[c - 1][2])
                    for c in range(1, len(CASES) + 1)}
    from live_progress import Left
    from pccomfy.comfy import ComfyUI
    comfy = ComfyUI(a.url)
    out = Path(a.into) if a.into else OUT / time.strftime("%Y%m%d-%H%M%S")
    for sub in ("eingabe", "bilder", "captions"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    save = lambda: rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")  # noqa: E731
    pics, uploaded = {}, {}
    boxes = {}
    for c, (src, box) in sorted(open_pcs.items()):
        name, prompt, _b, what = CASES[c - 1]
        boxes[c] = box
        pic = one_mp(src)
        pics[c] = pic
        cid = f"c{c:02d}"
        pic.save(out / "eingabe" / f"{cid}.png")
        shown = pic.copy()
        ImageDraw.Draw(shown).rectangle(box_px(box, pic.size), outline=(255, 40, 40), width=4)
        shown.save(out / "eingabe" / f"{cid}-kasten.png")
        uploaded[c] = comfy.upload_image(pic, f"ideo46bbox-{cid}.png")
        recs[cid] = {**recs.get(cid, {}), "file": name, "prompt": prompt, "box": box, "what": what,
                     "size": list(pic.size), "kasten_aus": "PhotoCraft-Auswahl" if a.from_pc else "fest im Skript"}
    save()
    seeds = [SEED + k for k in range(a.seeds)]
    jobs = [(form, c, s) for form in ("a", "b", "d") for c in sorted(open_pcs) for s in seeds]
    failed, t0, left = 0, time.time(), Left(len(jobs))
    for i, (form, c, s) in enumerate(jobs, 1):
        cid, (name, prompt, _b, _w), box = f"c{c:02d}", CASES[c - 1], boxes[c]
        jid = f"{cid}-s{s - SEED + 1}-{form}"
        if (out / "bilder" / f"{jid}.png").exists():
            continue
        g = base_graph(prompt, uploaded[c], s)
        if form == "a":
            sent = None
        elif form == "b":
            cap = parse_caption(recs[cid].get(f"caption-s{s - SEED + 1}", ""))
            if cap is None:
                failed += 1
                print(f"{i}/{len(jobs)} {jid}: keine lesbare Beschriftung von a, übersprungen", flush=True)
                continue
            cap, n = with_box(cap, box)
            recs[cid][f"kasten-eintraege-s{s - SEED + 1}"] = n
            sent = compact(cap)
        else:
            sent = compact(own_caption(prompt, box))
        if sent is not None:
            g = workflows.bypass_prompt_writer(g, sent)
            (out / "captions" / f"{jid}.json").write_text(sent, encoding="utf-8")
        t1 = time.time()
        try:
            h = comfy.wait(comfy.queue(g), timeout=1800)
            im = comfy.output_images(h, OUT_NODE)[0].convert("RGB")
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            print(f"{i}/{len(jobs)} {jid}: FAILED {type(e).__name__}: {e}", flush=True)
            continue
        if form == "a":
            text = "\n".join(str(x) for x in (h.get("outputs", {}).get(VGL, {}).get("text") or []))
            recs[cid][f"caption-s{s - SEED + 1}"] = text
            (out / "captions" / f"{jid}.json").write_text(text, encoding="utf-8")
        if im.size != pics[c].size:
            im = im.resize(pics[c].size, Image.LANCZOS)
        im.save(out / "bilder" / f"{jid}.png")
        if form == "b":
            Image.composite(im, pics[c], box_mask(box, im.size)).save(out / "bilder" / f"{jid[:-1]}c.png")
        recs[cid][f"sek-{jid}"] = round(time.time() - t1, 1)
        save()
        print(f"{i}/{len(jobs)} {jid}: {recs[cid][f'sek-{jid}']} s" + left(i), flush=True)
    page = write_view(out)
    print(f"\nDONE in {(time.time() - t0) / 60:.1f} min, {failed} failed\nView: {page.as_uri()}", flush=True)
    return failed


CSS = """body{background:#1e1e1e;color:#ddd;font:14px Segoe UI,sans-serif;margin:16px}
h2{font-size:16px;margin:22px 0 6px}.row{display:flex;flex-wrap:wrap;gap:8px}.cell{width:380px}
.cell img{width:380px;cursor:pointer;display:block}.meta{font-size:12px;color:#aaa;margin-top:3px}
details{font-size:12px;color:#aaa;margin:4px 0}pre{white-space:pre-wrap;word-break:break-all;background:#2a2a2a;padding:6px}
.hint{color:#9a9a9a}"""
JS = """document.querySelectorAll('img[data-orig]').forEach(im=>{const r=im.src;
im.addEventListener('click',()=>{im.src=im.src.endsWith(im.dataset.orig)?r:im.dataset.orig;
im.nextElementSibling.querySelector('.st').textContent=im.src.endsWith(im.dataset.orig)?'ORIGINAL':''});});"""


def write_view(out: Path) -> Path:
    """Per photo: the original with its box, then per seed a, b, c, d; a click toggles result / original."""
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rows = []
    for cid, r in sorted(recs.items()):
        cells = [f'<div class="cell"><a href="eingabe/{cid}-kasten.png"><img src="eingabe/{cid}-kasten.png"></a>'
                 f'<div class="meta">Original, Kasten: {html.escape(r["what"])}</div></div>']
        seeds = sorted({p.stem.split("-")[1] for p in (out / "bilder").glob(f"{cid}-s*-a.png")})
        for s in seeds:
            for form in "abcd":
                f = out / "bilder" / f"{cid}-{s}-{form}.png"
                if not f.exists():
                    continue
                cells.append(f'<div class="cell"><img src="bilder/{f.name}" data-orig="eingabe/{cid}.png">'
                             f'<div class="meta"><b>{form}</b> {FORMS[form]} · Seed {s[1:]} '
                             f'<b class="st"></b> · <a href="bilder/{f.name}">100 %</a></div></div>')
        caps = "".join(f"<details><summary>Beschriftung {p.stem}</summary><pre>{html.escape(p.read_text(encoding='utf-8'))}</pre></details>"
                       for p in sorted((out / "captions").glob(f"{cid}-*.json")))
        rows.append(f"<h2>{cid}: „{html.escape(r['prompt'])}“, Kasten {r['box']}</h2><div class=\"row\">{''.join(cells)}</div>{caps}")
    page = out / "vergleich.html"
    page.write_text(f"<!doctype html><meta charset=utf-8><title>Ideogram 4.6 Edit mit Kasten</title><style>{CSS}</style>"
                    f"<h1>Ideogram 4.6 Edit mit Kasten (Probe)</h1><p class=hint>Klick aufs Bild: Original / Ergebnis "
                    f"umschalten. „100 %“ öffnet die volle Größe. Frage je Bild: trifft es die Stelle im Kasten, "
                    f"und bleibt der Rest heil?</p>{''.join(rows)}<script>{JS}</script>", encoding="utf-8")
    return page


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--images", help="the folder with the six photos (testpics magnific 2MP)")
    r.add_argument("--from-pc", action="store_true", help="the open ideo46bbox pictures, his selection is the box")
    o = sub.add_parser("open")
    o.add_argument("--images", required=True)
    r.add_argument("--dry", action="store_true", help="check the graphs against /object_info, queue nothing")
    r.add_argument("--seeds", type=int, default=2)
    r.add_argument("--into", help="resume in this folder")
    r.add_argument("--url", default=URL)
    v = sub.add_parser("view")
    v.add_argument("folder")
    a = ap.parse_args(argv)
    if a.cmd == "view":
        print(write_view(Path(a.folder)).as_uri())
        return 0
    if a.cmd == "open":
        return cmd_open(a)
    return 1 if cmd_run(a) else 0


if __name__ == "__main__":
    sys.exit(main())
