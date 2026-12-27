#!/usr/bin/env python3
"""Bangun skin PANGGUNG 'stage-soundhoreg' (Sound Horeg Team SOTOK) dari tiga gambar green screen.
Pakai:  python3 tools/gen_stage_soundhoreg.py <folder berisi CERAH.png SUNSET.png MALAM.png>
Hasil:  skins/stage-soundhoreg/{stage.json, scene-cerah.webp, scene-sunset.webp, scene-malam.webp}
3 layar hijau (kiri, tengah, kanan) diubah jadi TRANSPARAN (chroma key + despill), sehingga media pengguna
digambar di belakang gambar dan muncul tepat di dalam layar; rangka & tumpukan speaker tetap di depan media."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tools", "src")
OUT = os.path.join(ROOT, "skins", "stage-soundhoreg")
os.makedirs(OUT, exist_ok=True)
SCENES = [("cerah", "CERAH.png", 0.30), ("sunset", "SUNSET.png", 0.65), ("malam", "MALAM.png", 1.00)]
PAD = 5


def find_boxes(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (g > 180) & (r < 110) & (b < 110) & (g - r > 100) & (g - b > 100)
    lab, k = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, k + 1))
    boxes = []
    for sl, sz in zip(ndi.find_objects(lab), sizes):
        if sz > 2000:  # titik hijau kecil (rumput) diabaikan
            boxes.append((sl[1].start, sl[0].start, sl[1].stop - sl[1].start, sl[0].stop - sl[0].start))
    return sorted(boxes, key=lambda b: b[0])


def slot_list(boxes, W, H):
    return [dict(id=i, x=round(b[0] / W, 4), y=round(b[1] / H, 4), w=round(b[2] / W, 4), h=round(b[3] / H, 4))
            for i, b in zip(("kiri", "tengah", "kanan"), boxes)]


def key(a, boxes):
    h, w, _ = a.shape
    alpha = np.ones((h, w), dtype=float)
    out = a.astype(float).copy()
    for (x, y, bw, bh) in boxes:
        x0, y0, x1, y1 = max(0, x - PAD), max(0, y - PAD), min(w, x + bw + PAD), min(h, y + bh + PAD)
        reg = out[y0:y1, x0:x1]
        gr = reg[..., 1] - np.maximum(reg[..., 0], reg[..., 2])
        al = 1.0 - np.clip((gr - 45) / 80.0, 0, 1)
        alpha[y0:y1, x0:x1] = np.minimum(alpha[y0:y1, x0:x1], al)
        edge = al > 0.01
        reg[..., 1] = np.where(edge, np.minimum(reg[..., 1], np.maximum(reg[..., 0], reg[..., 2])), reg[..., 1])
    return out, alpha


scene_json, W, H = {}, None, None
for name, fn, gain in SCENES:
    a = np.asarray(Image.open(os.path.join(SRC, fn)).convert("RGB"))
    H, W = a.shape[:2]
    boxes = find_boxes(a)
    assert len(boxes) == 3, f"{fn}: harus 3 layar hijau, ketemu {len(boxes)}"
    rgb, alpha = key(a, boxes)
    rgba = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, f"scene-{name}.webp"), "WEBP", quality=86, alpha_quality=100, method=6)
    scene_json[name] = {"image": f"scene-{name}.webp", "lightGain": gain, "slots": slot_list(boxes, W, H)}

BEAM, LAMP = "beam", "lamp"
_n = [0]
def L(i, t, x, y, col, **kw):
    d = {"id": i, "type": t, "x": x, "y": y, "color": col, "on": True, "phase": round((_n[0] * 0.137) % 1, 3)}
    _n[0] += 1
    d.update(kw); return d

lights = [
    # moving head atas (4 buah di rangka atas + 2 di sayap)
    L("sorot-1", BEAM, .242, .071, "#00E5FF", angle=-20, angleTo=20, motion="sapu", period=6, length=.45, spread=12, intensity=.9, blink="tetap", bpm=0),
    L("sorot-2", BEAM, .403, .071, "#FF2DAA", angle=15, angleTo=-25, motion="ayun", period=5, length=.45, spread=12, intensity=.9, blink="tetap", bpm=0),
    L("sorot-3", BEAM, .596, .071, "#FF2DAA", angle=-15, angleTo=25, motion="ayun", period=5, length=.45, spread=12, intensity=.9, blink="tetap", bpm=0),
    L("sorot-4", BEAM, .758, .071, "#00E5FF", angle=20, angleTo=-20, motion="sapu", period=6, length=.45, spread=12, intensity=.9, blink="tetap", bpm=0),
    L("sorot-5", BEAM, .150, .133, "#7C4DFF", angle=10, angleTo=35, motion="ayun", period=7, length=.40, spread=11, intensity=.85, blink="tetap", bpm=0),
    L("sorot-6", BEAM, .850, .133, "#7C4DFF", angle=-10, angleTo=-35, motion="ayun", period=7, length=.40, spread=11, intensity=.85, blink="tetap", bpm=0),
    # moving head samping kiri-kanan
    L("sorot-7", BEAM, .095, .298, "#FFD60A", angle=5, angleTo=40, motion="ayun", period=6, length=.38, spread=11, intensity=.85, blink="tetap", bpm=0),
    L("sorot-8", BEAM, .092, .441, "#FFFFFF", angle=0, angleTo=35, motion="sapu", period=8, length=.38, spread=11, intensity=.8, blink="tetap", bpm=0),
    L("sorot-9", BEAM, .905, .298, "#FFD60A", angle=-5, angleTo=-40, motion="ayun", period=6, length=.38, spread=11, intensity=.85, blink="tetap", bpm=0),
    L("sorot-10", BEAM, .908, .441, "#FFFFFF", angle=0, angleTo=-35, motion="sapu", period=8, length=.38, spread=11, intensity=.8, blink="tetap", bpm=0),
    # moving head bawah (di depan tumpukan speaker)
    L("sorot-11", BEAM, .255, .533, "#00E5FF", angle=-25, angleTo=25, motion="ayun", period=5, length=.35, spread=10, intensity=.8, blink="tetap", bpm=0),
    L("sorot-12", BEAM, .393, .533, "#FF2DAA", angle=20, angleTo=-20, motion="sapu", period=7, length=.35, spread=10, intensity=.8, blink="tetap", bpm=0),
    L("sorot-13", BEAM, .607, .533, "#FF2DAA", angle=-20, angleTo=20, motion="sapu", period=7, length=.35, spread=10, intensity=.8, blink="tetap", bpm=0),
    L("sorot-14", BEAM, .748, .533, "#00E5FF", angle=25, angleTo=-25, motion="ayun", period=5, length=.35, spread=10, intensity=.8, blink="tetap", bpm=0),
    # lampu blinder kotak di puncak tengah + strobo LED di rangka
    L("blinder", LAMP, .503, .057, "#FFFFFF", size=.045, intensity=1.0, blink="denyut", bpm=128),
    L("strobo-1", LAMP, .212, .165, "#FFFFFF", size=.028, intensity=.8, blink="kedip", bpm=240),
    L("strobo-2", LAMP, .787, .165, "#FFFFFF", size=.028, intensity=.8, blink="kedip", bpm=240),
    L("strobo-3", LAMP, .176, .565, "#FFFFFF", size=.028, intensity=.8, blink="kedip", bpm=240),
    L("strobo-4", LAMP, .824, .565, "#FFFFFF", size=.028, intensity=.8, blink="kedip", bpm=240),
]
stage = {"schemaVersion": 1, "name": "Sound Horeg SOTOK", "version": "1.0", "author": "MIXJOS", "aspect": [W, H],
         "scenes": scene_json,
         "schedule": [{"from": "00:00", "scene": "malam"}, {"from": "06:00", "scene": "cerah"},
                      {"from": "17:00", "scene": "sunset"}, {"from": "18:30", "scene": "malam"}],
         "defaultLights": lights}
json.dump(stage, open(os.path.join(OUT, "stage.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(os.path.join(OUT, f)))
