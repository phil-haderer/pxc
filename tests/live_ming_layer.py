"""Manual check (not part of run_all.py): GPU probe ML1 of Ming Image 0.2 Design Layer (docs/plan/ming-ebenen.md,
section "Probe ML1"). Builds the core-node graph of LayerGen's workflow.json, sends one picture at a time to ComfyUI
and saves the layers as PNG; measures time, VRAM peak (nvidia-smi) and the lowest free RAM.

    python tests\\live_ming_layer.py --images <folder or file> [...] [--size 512] [--layers 4] [--short]
                                     [--prompt "<full prompt>"] [--seed 1] [--into <folder>] [--dry]
    python tests\\live_ming_layer.py --view <run folder> [...]     (writes ansicht.html, prints its file:/// link)

Output: data\\ming-layer-probe\\<time>\\<picture>_<size>_<n>L\\ (original.png, layer_1.png …, info.json).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data" / "ming-layer-probe"
URL = "http://127.0.0.1:8188"
UNET = "ming_image_0.2_design_layer_int8_convrot.safetensors"
CLIP = "ming_image_0.2_ling_mini_2.0_layer_w4a8.safetensors"
VAE = "ming_image_vae_bf16.safetensors"
EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def size_for(w: int, h: int, side: int) -> tuple[int, int]:
    """About side*side pixels in the picture's aspect ratio, both multiples of 16."""
    scale = math.sqrt(side * side / (w * h))
    return max(16, round(w * scale / 16) * 16), max(16, round(h * scale / 16) * 16)


def prompt_for(layers: int, short: bool) -> str:
    if short:
        return f"Decompose this image into {layers} layers."
    lines = [f"Decompose this image into {layers} layers with the following specifications:",
             f"Number of layers: {layers}"]
    lines += [f"Layer {i}: foreground element {i}" for i in range(1, layers)]
    lines.append(f"Layer {layers}: the remaining background")
    return "\n".join(lines)


def graph(image_name: str, w: int, h: int, layers: int, prompt: str, seed: int, prefix: str) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "qwen_image", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
        "4": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "5": {"class_type": "ImageScale", "inputs": {"image": ["4", 0], "upscale_method": "bilinear",
                                                      "width": w, "height": h, "crop": "disabled"}},
        "6": {"class_type": "ModelSamplingFlux", "inputs": {"model": ["1", 0], "max_shift": 1.15, "base_shift": 0.5,
                                                             "width": w, "height": h}},
        "7": {"class_type": "TextEncodeMingImageEdit", "inputs": {"clip": ["2", 0], "vae": ["3", 0], "prompt": prompt,
                                                                   "images.image_1": ["5", 0]}},
        "8": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["7", 0]}},
        "9": {"class_type": "CFGGuider", "inputs": {"model": ["6", 0], "positive": ["7", 0], "negative": ["8", 0],
                                                     "cfg": 2.0}},
        "10": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "11": {"class_type": "BasicScheduler", "inputs": {"model": ["6", 0], "scheduler": "simple", "steps": 12,
                                                           "denoise": 1.0}},
        "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "13": {"class_type": "EmptyQwenImageLayeredLatentImage", "inputs": {"width": w, "height": h,
                                                                            "layers": layers, "batch_size": 1}},
        "14": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["12", 0], "guider": ["9", 0],
                                                                  "sampler": ["10", 0], "sigmas": ["11", 0],
                                                                  "latent_image": ["13", 0]}},
        "15": {"class_type": "LatentCutToBatch", "inputs": {"samples": ["14", 0], "dim": "t", "slice_size": 1}},
        "16": {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["3", 0]}},
        "17": {"class_type": "SaveImage", "inputs": {"images": ["16", 0], "filename_prefix": prefix}},
    }


def http(path: str, data: bytes | None = None, headers: dict | None = None, timeout: float = 60):
    req = urllib.request.Request(URL + path, data=data, headers={"Connection": "close", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def upload(path: Path) -> str:
    boundary = uuid.uuid4().hex
    name = f"ml1_{path.stem}{path.suffix}"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + path.read_bytes() + \
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()
    out = json.loads(http("/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return out["name"]


class Meter(threading.Thread):
    """VRAM peak from nvidia-smi and the lowest free RAM from /system_stats, every second."""

    def __init__(self):
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.vram_peak_mb = 0
        self.ram_free_min_gb = None

    def run(self):
        while not self.stop.is_set():
            try:
                out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                     capture_output=True, text=True, timeout=5).stdout
                self.vram_peak_mb = max(self.vram_peak_mb, int(out.split()[0]))
            except Exception:
                pass
            try:
                free = json.loads(http("/system_stats", timeout=5))["system"]["ram_free"] / 2 ** 30
                self.ram_free_min_gb = free if self.ram_free_min_gb is None else min(self.ram_free_min_gb, free)
            except Exception:
                pass
            self.stop.wait(1.0)


def run_one(src: Path, side: int, layers: int, prompt: str, seed: int, folder: Path, dry: bool) -> dict:
    with Image.open(src) as im:
        w0, h0 = im.size
    w, h = size_for(w0, h0, side)
    tag = f"{src.stem}_{side}_{layers}L" + ("_kurz" if prompt.startswith("Decompose this image into") and
                                             "\n" not in prompt else "")
    g = graph(f"ml1_{src.stem}{src.suffix}", w, h, layers, prompt, seed, f"ml1/{tag}")
    if dry:
        print(json.dumps(g, indent=1)[:400], "…")
        return {}
    out_dir = folder / tag
    out_dir.mkdir(parents=True, exist_ok=True)
    upload(src)
    with Image.open(src) as im:
        im.convert("RGB").resize((w, h), Image.BILINEAR).save(out_dir / "original.png")
    meter = Meter()
    meter.start()
    t0 = time.time()
    pid = json.loads(http("/prompt", json.dumps({"prompt": g, "client_id": "ml1"}).encode(),
                          {"Content-Type": "application/json"}))["prompt_id"]
    print(f"{tag}: {w}x{h}, queued {pid}", flush=True)
    entry = None
    while entry is None:
        time.sleep(2)
        hist = json.loads(http(f"/history/{pid}"))
        entry = hist.get(pid)
        if entry and not entry.get("status", {}).get("completed", True) and \
                entry.get("status", {}).get("status_str") != "error":
            entry = None
    secs = time.time() - t0
    meter.stop.set()
    meter.join(3)
    status = entry.get("status", {})
    info = {"picture": src.name, "size": [w, h], "layers": layers, "seed": seed, "prompt": prompt,
            "seconds": round(secs, 1), "vram_peak_mb": meter.vram_peak_mb,
            "ram_free_min_gb": round(meter.ram_free_min_gb or 0, 1), "status": status.get("status_str")}
    if status.get("status_str") == "error":
        info["messages"] = status.get("messages")
        print(f"  FEHLER: {json.dumps(status.get('messages'))[:1500]}", flush=True)
    files = []
    for node in entry.get("outputs", {}).values():
        for i, img in enumerate(node.get("images", [])):
            q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"],
                                        "type": img["type"]})
            data = http(f"/view?{q}")
            name = "gesamt.png" if i == 0 else f"layer_{i}.png"
            (out_dir / name).write_bytes(data)
            with Image.open(out_dir / name) as lay:
                files.append({"file": name, "mode": lay.mode, "size": list(lay.size)})
    info["files"] = files
    (out_dir / "info.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"  {info['status']}, {secs:.0f} s, VRAM-Spitze {meter.vram_peak_mb} MB, RAM frei min "
          f"{info['ram_free_min_gb']} GB, {len(files)} Bilder {[f['mode'] for f in files]}", flush=True)
    return info


def viewer(folders: list[Path]) -> Path:
    """One local HTML page: per run the original, Ming's whole picture, the layers put together again and every
    layer on a checkerboard; click a picture for 100 %."""
    css = ("body{font-family:Segoe UI,sans-serif;background:#222;color:#eee;margin:16px}"
           ".row{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:28px}"
           "figure{margin:0}figcaption{font-size:12px;color:#aaa}"
           ".cb{background:repeating-conic-gradient(#bbb 0 25%,#fff 0 50%) 0 0/16px 16px;position:relative}"
           ".cb img{display:block;max-width:420px;cursor:zoom-in}.cb img.full{max-width:none}"
           ".stack{position:relative}.stack img{position:absolute;left:0;top:0}.stack img:first-child{position:static}"
           "pre{font-size:12px;color:#aaa;white-space:pre-wrap}")
    parts = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Ming Layer ML1</title><style>{css}</style>"
             "</head><body><h1>Ming Layer, Probe ML1</h1>"]
    out = folders[0].parent / "ansicht.html" if len(folders) > 1 else folders[0] / "ansicht.html"
    for base in folders:
        for run in sorted(p for p in base.iterdir() if (p / "info.json").exists()):
            info = json.loads((run / "info.json").read_text(encoding="utf-8"))
            layers = sorted(run.glob("layer_*.png"), key=lambda p: int(p.stem.split("_")[1]))
            rel = lambda p: p.relative_to(out.parent).as_posix()
            fig = lambda p, cap: (f"<figure><div class='cb'><img src='{rel(p)}' "
                                  f"onclick=\"this.classList.toggle('full')\"></div><figcaption>{cap}</figcaption></figure>")
            stack = "".join(f"<img src='{rel(p)}'>" for p in reversed(layers))
            parts.append(f"<h2>{run.parent.name} / {run.name}</h2><pre>{info['prompt']}\n{info['seconds']} s, "
                         f"VRAM-Spitze {info['vram_peak_mb']} MB, RAM frei min {info['ram_free_min_gb']} GB, "
                         f"{info['size'][0]}x{info['size'][1]}</pre><div class='row'>"
                         + fig(run / "original.png", "Original (verkleinert)")
                         + (fig(run / "gesamt.png", "Ming: Gesamtbild") if (run / "gesamt.png").exists() else "")
                         + f"<figure><div class='cb stack' style='max-width:420px'>{stack}</div>"
                         "<figcaption>Ebenen zusammengesetzt</figcaption></figure>"
                         + "".join(fig(p, f"Ebene {p.stem.split('_')[1]} (vorne = 1)") for p in layers)
                         + "</div>")
    parts.append("<style>.stack img{max-width:420px}</style></body></html>")
    out.write_text("".join(parts), encoding="utf-8")
    return out


def main() -> int:
    if len(sys.argv) > 2 and sys.argv[1] == "--view":
        out = viewer([Path(p).resolve() for p in sys.argv[2:]])
        print("file:///" + out.as_posix())
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", nargs="+", required=True)
    ap.add_argument("--size", type=int, nargs="+", default=[512])
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--short", action="store_true", help="also the short prompt")
    ap.add_argument("--prompt", help="full prompt instead of the generated one")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--into")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    pics: list[Path] = []
    for item in a.images:
        p = Path(item)
        pics += sorted(q for q in p.iterdir() if q.suffix.lower() in EXTS) if p.is_dir() else [p]
    folder = Path(a.into) if a.into else BASE / time.strftime("%Y-%m-%d_%H%M")
    prompts = [a.prompt] if a.prompt else [prompt_for(a.layers, False)] + \
        ([prompt_for(a.layers, True)] if a.short else [])
    results = []
    for src in pics:
        for side in a.size:
            for pr in prompts:
                results.append(run_one(src, side, a.layers, pr, a.seed, folder, a.dry))
    if not a.dry:
        print(f"Ordner: {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
