"""Estudia un video de referencia:  python analizar.py <video.mp4> [carpeta] [--voz]
Deja cortes.txt (dónde cambia de plano), hojas con un cuadro por plano y, con --voz, la transcripción con tiempos."""
import json
import re
import subprocess
import sys
from pathlib import Path

import comun as C

C.en_venv()
import numpy as np
from PIL import Image, ImageDraw

A = [a for a in sys.argv[1:] if not a.startswith("--")]
v = Path(A[0]).resolve()
d = Path(A[1]) if len(A) > 1 else v.with_name(v.stem + "_analisis")
d.mkdir(parents=True, exist_ok=True)
i = subprocess.run([C.ffmpeg(), "-hide_banner", "-i", str(v)], stderr=subprocess.PIPE, env=C.entorno()).stderr.decode("utf8", "replace")
fps = float(re.search(r"([\d.]+) fps", i)[1])
h, m, s = map(float, re.search(r"Duration: (\d+):(\d+):([\d.]+)", i).groups())
dur = h * 3600 + m * 60 + s
w0, h0 = map(int, re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", i).groups())
w, al = 72, round(72 * h0 / w0)
X = np.frombuffer(C.ff("-i", v, "-vf", f"scale={w}:{al}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-", sale=True), np.uint8).reshape(-1, al, w, 3).astype(np.int16)
e = np.abs(np.diff(X, axis=0)).mean((1, 2, 3))
co_ = [np.histogramdd(q.reshape(-1, 3), bins=(8, 8, 8), range=[(0, 256)] * 3)[0].ravel() / (w * al) for q in X]
col = [np.abs(a - b).sum() / 2 for a, b in zip(co_, co_[1:])]   # cuánto cambian los colores: algo que se mueve rápido no los cambia, un corte sí
co = [0]
for k in range(1, len(X)):                                      # un corte es un salto mucho más grande que lo que se venía moviendo
    ve = np.r_[e[max(0, k - 7):k - 1], e[k:k + 6]]
    if e[k - 1] > 9 and e[k - 1] > 3.2 * (np.median(ve) + .8) and col[k - 1] > .09 and k - co[-1] > 5:
        co.append(k)
fin = co[1:] + [len(X)]
(d / "cortes.txt").write_text("\n".join(f"{a / fps:7.2f}  {(b - a) / fps:5.2f} s" for a, b in zip(co, fin)), encoding="utf8")
I = []
for n, (a, b) in enumerate(zip(co, fin)):
    for t in {(a + 2) / fps, (a + b) / 2 / fps} if b - a > 1.6 * fps else {(a + b) / 2 / fps}:
        q = np.frombuffer(C.ff("-ss", f"{t:.3f}", "-i", v, "-frames:v", 1, "-vf", "scale=-2:400", "-f", "rawvideo", "-pix_fmt", "rgb24", "-", sale=True), np.uint8)
        im = Image.fromarray(q.reshape(400, -1, 3))
        ImageDraw.Draw(im).text((5, 4), f"{n + 1} · {t:.2f}s", fill="yellow", stroke_width=2, stroke_fill="black")
        I.append((t, im))
I = [q for _, q in sorted(I, key=lambda z: z[0])]
for c in range(0, len(I), 30):
    L = I[c:c + 30]
    H = Image.new("RGB", (L[0].width * min(10, len(L)), 400 * ((len(L) + 9) // 10)))
    for k, q in enumerate(L):
        H.paste(q, ((k % 10) * q.width, (k // 10) * 400))
    H.save(d / f"hoja_{c // 30 + 1}.jpg", quality=88)
print(f"{v.name}: {w0}x{h0}, {fps:g} fps, {dur:.1f} s, {len(co)} planos (promedio {dur / len(co):.1f} s)\n{d}")
if "--voz" in sys.argv:
    import voz
    f = d / "voz.wav"
    C.ff("-i", v, "-vn", "-ac", 1, "-ar", 16000, f)
    P = (voz.assemblyai if C.config().get("transcripcion") == "assemblyai" else voz.whisper)(f, "es")
    (d / "palabras.json").write_text(json.dumps(P, ensure_ascii=False), encoding="utf8")
    print(" ".join(p[0] for p in P))
