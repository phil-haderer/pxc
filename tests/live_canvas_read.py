"""Probe A of docs/plan/live-malen.md (11.12.): how fast PxC can read the open PhotoCraft canvas, for a live mode.

Manual check, not part of run_all.py. Needs the real PhotoCraft open with a picture (best a test picture, not his
work), no GPU and no ComfyUI. Changes nothing in the picture: it only saves copies into PxC's exchange folder.

    python tests/live_canvas_read.py info              document.inspect: keys, history, time
    python tests/live_canvas_read.py measure [--n 5]   today's way (duplicate, save, close) against app.save PNG / TGA /
                                                       TIFF directly and ui.screenshot; checks whether a direct save marks
                                                       the document as saved or changes its path
    python tests/live_canvas_read.py draw [--sec 60] [--every 1.5] [--fmt png]
                                                       saves directly every n s while he paints with the tablet; prints
                                                       time per save and whether the history changed (change detection)

Results are printed; `measure` and `draw` also write a line each into data/exchange/canvas-read-probe.jsonl.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pccomfy import config as cfgmod          # noqa: E402
from pccomfy.photocraft import PhotoCraft, PhotoCraftError   # noqa: E402

HISTORY_KEYS = ("history", "historyStates", "states", "current", "undo", "modified", "dirty", "changed", "path",
                "file", "title", "name", "saved", "revision", "version")


def connect() -> tuple[PhotoCraft, Path]:
    cfg = cfgmod.load()
    pcc = cfg["photocraft"]
    pc = PhotoCraft(pcc["host"], int(pcc["port"]), token_file=pcc["token_file"], headless=False)
    pc.connect()
    ex = Path(pcc["exchange_dir"]).expanduser()
    ex.mkdir(parents=True, exist_ok=True)
    return pc, ex


def timed(fn, *a, **kw):
    t = time.perf_counter()
    res = fn(*a, **kw)
    return (time.perf_counter() - t) * 1000, res


def short(v, n=160) -> str:
    s = json.dumps(v, ensure_ascii=False, default=str)
    return s if len(s) <= n else s[:n] + f" … ({len(s)} Zeichen)"


def state_of(doc: dict) -> dict:
    """The fields that may tell a change or a save: everything top-level that is no list of layers/channels."""
    return {k: v for k, v in doc.items() if k not in ("layers", "channels", "paths", "guides")}


def history_sig(doc: dict) -> str:
    if "revision" in doc:          # PhotoCraft 0.24.6: a change counter of the document (11.12.)
        return str(doc["revision"])
    for k in ("history", "historyStates", "states"):
        if k in doc:
            return short(doc[k], 400)
    return short({k: doc.get(k) for k in HISTORY_KEYS if k in doc}, 400)


def log(ex: Path, rec: dict) -> None:
    rec["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(ex / "canvas-read-probe.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def wait_file(p: Path, since: float, timeout=20.0) -> float:
    """ms until the file exists with a new mtime and a stable size (app.save should already have written it)."""
    end = time.monotonic() + timeout
    t0 = time.perf_counter()
    last = -1
    while time.monotonic() < end:
        try:
            st = p.stat()
            if st.st_mtime >= since and st.st_size == last and st.st_size > 0:
                return (time.perf_counter() - t0) * 1000
            last = st.st_size
        except OSError:
            pass
        time.sleep(0.02)
    raise SystemExit(f"Datei {p} kam nicht innerhalb {timeout:.0f} s.")


def cmd_info(pc: PhotoCraft, ex: Path) -> None:
    print("PhotoCraft:", pc.version())
    ses = pc.session()
    print("Dokumente:", short(ses.get("documents"), 400), "aktiv:", ses.get("active"))
    ms, doc = timed(pc.document)
    print(f"document.inspect: {ms:.0f} ms, {doc.get('width')}×{doc.get('height')}, {len(doc.get('layers', []))} Ebenen")
    print("Schlüssel:", ", ".join(sorted(doc)))
    for k, v in state_of(doc).items():
        print(f"  {k}: {short(v)}")
    times = [timed(pc.document)[0] for _ in range(10)]
    print(f"document.inspect 10×: Median {statistics.median(times):.0f} ms, max {max(times):.0f} ms")


def old_way(pc: PhotoCraft, ex: Path, orig: int, i: int) -> float:
    t = time.perf_counter()
    pc.execute("image.duplicate", {"name": f"pccomfy-probe{i}", "mergedOnly": True})
    name = f"pcc-probe-old-{i}.png"
    since = time.time() - 1
    pc.save(name)
    wait_file(ex / name, since)
    pc.close_active()
    pc.activate(orig)
    return (time.perf_counter() - t) * 1000


def direct(pc: PhotoCraft, ex: Path, fmt: str, i: int) -> float:
    name = f"pcc-probe-direct-{i}.{fmt}"
    since = time.time() - 1
    t = time.perf_counter()
    pc.save(name)
    wait_file(ex / name, since)
    return (time.perf_counter() - t) * 1000


def screenshot(pc: PhotoCraft) -> tuple[float | None, str]:
    for params in ({"window": "document", "focus": False}, {"focus": False}, {}):
        try:
            ms, res = timed(pc.call, "ui.screenshot", params)
            size = len(json.dumps(res, default=str))
            return ms, f"Parameter {params}, Antwort {size // 1024} KB"
        except PhotoCraftError as e:
            last = f"{params}: {e}"
    return None, f"ging nicht ({last})"


def cmd_measure(pc: PhotoCraft, ex: Path, n: int) -> None:
    ses = pc.session()
    orig = ses.get("active")
    doc0 = pc.document()
    print(f"Bild {doc0.get('width')}×{doc0.get('height')}, {len(doc0.get('layers', []))} Ebenen, aktiv {orig}")
    res: dict[str, list[float] | str] = {}
    res["heute (Kopie, PNG, schließen)"] = [old_way(pc, ex, orig, i) for i in range(n)]
    before = state_of(pc.document())
    for fmt in ("png", "tga", "tif"):
        try:
            res[f"app.save direkt {fmt.upper()}"] = [direct(pc, ex, fmt, i) for i in range(n)]
        except PhotoCraftError as e:
            res[f"app.save direkt {fmt.upper()}"] = f"Fehler: {e}"
    after = state_of(pc.document())
    ms_list, notes = [], ""
    for _ in range(n):
        ms, notes = screenshot(pc)
        if ms is None:
            break
        ms_list.append(ms)
    res["ui.screenshot"] = ms_list or notes
    print()
    for k, v in res.items():
        if isinstance(v, str):
            print(f"{k:34s} {v}")
        else:
            print(f"{k:34s} Median {statistics.median(v):6.0f} ms   min {min(v):6.0f}   max {max(v):6.0f}")
    if ms_list:
        print("  ui.screenshot:", notes)
    changed = {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}
    print("\nNach dem direkten Speichern geändert:", "nichts" if not changed else "")
    for k, (a, b) in changed.items():
        print(f"  {k}: {short(a, 80)} → {short(b, 80)}")
    print("Bitte in PhotoCraft nachsehen: Titel des Reiters (Sternchen?), File › Open Recent (pcc-probe-…?).")
    log(ex, {"probe": "measure", "n": n, "size": [doc0.get("width"), doc0.get("height")],
             "results": res, "changed_after_direct_save": changed})


def cmd_draw(pc: PhotoCraft, ex: Path, sec: float, every: float, fmt: str, wait: int = 0) -> None:
    for left in range(wait, 0, -5):
        print(f"Start in {left} s …", flush=True)
        time.sleep(min(5, left))
    print(f"LOS: male jetzt {sec:.0f} s mit dem Tablett; alle {every} s ein direktes Speichern ({fmt.upper()}).", flush=True)
    end = time.monotonic() + sec
    sig = history_sig(pc.document())
    rows, i = [], 0
    try:
        while time.monotonic() < end:
            t0 = time.monotonic()
            ims, doc = timed(pc.document)
            new = history_sig(doc)
            changed = new != sig
            sig = new
            ms = direct(pc, ex, fmt, 1000 + i) if changed else None
            rows.append({"inspect_ms": round(ims), "changed": changed, "save_ms": None if ms is None else round(ms)})
            print(f"{i:3d}  inspect {ims:5.0f} ms  {'geändert, gespeichert in ' + format(ms, '.0f') + ' ms' if changed else 'unverändert'}")
            i += 1
            time.sleep(max(0.0, every - (time.monotonic() - t0)))
    except KeyboardInterrupt:
        pass
    saves = [r["save_ms"] for r in rows if r["save_ms"] is not None]
    if saves:
        print(f"\n{len(saves)} Speicherungen von {len(rows)} Runden: Median {statistics.median(saves):.0f} ms, max {max(saves):.0f} ms")
    print("Frage an dich: Hat der Strich geruckelt oder ist ein Strich verloren gegangen? Sprang der Fokus weg?")
    log(ex, {"probe": "draw", "sec": sec, "every": every, "fmt": fmt, "rows": rows})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info")
    m = sub.add_parser("measure")
    m.add_argument("--n", type=int, default=5)
    d = sub.add_parser("draw")
    d.add_argument("--sec", type=float, default=60)
    d.add_argument("--every", type=float, default=1.5)
    d.add_argument("--fmt", default="png", choices=("png", "tga", "tif"))
    d.add_argument("--wait", type=int, default=20, help="countdown in s before the test starts")
    a = ap.parse_args()
    pc, ex = connect()
    try:
        if not pc.session().get("documents"):
            raise SystemExit("In PhotoCraft ist kein Bild offen: bitte ein Testbild öffnen (nicht deine Arbeit).")
        if a.cmd == "info":
            cmd_info(pc, ex)
        elif a.cmd == "measure":
            cmd_measure(pc, ex, a.n)
        else:
            cmd_draw(pc, ex, a.sec, a.every, a.fmt, a.wait)
    finally:
        pc.close()


if __name__ == "__main__":
    main()
