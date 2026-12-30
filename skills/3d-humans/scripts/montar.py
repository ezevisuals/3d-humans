"""Junta cuadros, subtítulos y audio:  python montar.py <proyecto> [borrador]
Final: VIDEO.mp4 (con subtítulos), VIDEO_sin_subtitulos.mp4 y VIDEO.srt en la carpeta del proyecto."""
import json
import re
import subprocess
import sys

import comun as C

if __name__ == "__main__":
    C.en_venv()
import numpy as np
from PIL import Image

import proyecto as PR
import sonidos
from subtitulos import Subtitulos
from voz import K, leer


def audio(p, n):
    """Voz + efectos + música opcional, llevado a -14 LUFS como las referencias."""
    m = int(n / 30 * K)
    x = np.zeros(m, np.float32)
    v = p.sal / "voz.wav"
    if v.exists():
        q = leer(v)[:m]
        x[:len(q)] += q
    pico = max(1e-3, float(abs(x).max()))
    for s in p.sonidos:
        t, que, vol = (*s, .5)[:3]
        a = PR.buscar(p.palabras, t) if isinstance(t, str) else float(t)
        if a is None:
            raise SystemExit(f"SONIDOS: no encuentro «{t}» en la voz")
        q = sonidos.hacer(que) if que in sonidos.TODOS else leer(p.dir / que)
        i = max(0, int(a * K))
        q = q[:m - i]
        x[i:i + len(q)] += q / max(1e-6, abs(q).max()) * vol * pico
    mu = p.g.get("MUSICA")                                      # dict(archivo="tema.mp3", vol=.08)
    if mu:
        q = leer(p.dir / mu["archivo"])
        q = np.tile(q, m // max(1, len(q)) + 1)[:m] * mu.get("vol", .08)
        x += q * np.minimum(1, (m - np.arange(m)) / (.6 * K))
    f = p.sal / "mezcla.wav"
    cr = ["-f", "f32le", "-ar", K, "-ac", 1, "-i", "-"]
    if abs(x).max() < 1e-4:
        C.ff(*cr, "-ac", 2, f, entra=x.tobytes())
        return f
    r = subprocess.run([C.ffmpeg(), "-hide_banner", *map(str, cr), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], input=x.tobytes(), stderr=subprocess.PIPE, env=C.entorno()).stderr.decode("utf8", "replace")
    d = json.loads(re.search(r"\{[^{}]*\}\s*$", r[:r.rindex("}") + 1])[0])
    C.ff(*cr, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:" + ":".join(f"measured_{a}={d[b]}" for a, b in (("I", "input_i"), ("TP", "input_tp"), ("LRA", "input_lra"), ("thresh", "input_thresh"))) + f":offset={d['target_offset']},aresample={K},afade=t=out:st={max(0, n / 30 - .05):.4f}:d=0.05", "-ac", 2, f, entra=x.tobytes())
    return f


def abre(ruta, w, h, wav, crf):
    return subprocess.Popen([C.ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a", "-shortest", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
                             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(ruta)], stdin=subprocess.PIPE, env=C.entorno())


def nombre(p):
    return re.sub(r"[^\w-]+", "_", p.titulo).strip("_") or "video"


def main():
    p = PR.Proyecto(sys.argv[1])
    bor = "borrador" in sys.argv[2:]
    d = p.sal / ("cuadros_borrador" if bor else "cuadros")
    n = round(p.duracion * 30)
    F = {int(f.stem[1:]): f for f in d.glob("f*.png")}
    falta = [i for i in range(n) if i not in F]
    if falta and (not bor or len(F) < 2):
        raise SystemExit(f"Faltan {len(falta)} cuadros de {n} (el primero: {falta[0]}). Volver a correr el render: sigue donde quedó.")
    w, h = Image.open(next(iter(F.values()))).size
    w, h = w // 2 * 2, h // 2 * 2
    s, wav = Subtitulos(p), audio(p, n)
    b = p.dir / nombre(p)
    S = [("borrador", abre(f"{b}_BORRADOR.mp4", w, h, wav, 20))] if bor else [("con", abre(f"{b}.mp4", w, h, wav, 15)), ("sin", abre(f"{b}_sin_subtitulos.mp4", w, h, wav, 15))]
    ult = None
    for i in range(n):
        if i in F:                                              # en un borrador con cuadros salteados, se repite el anterior
            ult = np.asarray(Image.open(F[i]).convert("RGB"))[:h, :w]
        for k, v in S:
            v.stdin.write((ult if k == "sin" else s.poner(ult, i)).tobytes())
    for k, v in S:
        v.stdin.close()
        if v.wait():
            raise SystemExit("ffmpeg falló al guardar el video")
    if not bor:
        s.srt(b.with_name(b.name + ".srt"))
    print("VIDEO", *(f"{b}{x}" for x in (("_BORRADOR.mp4",) if bor else (".mp4", "_sin_subtitulos.mp4", ".srt"))), sep="\n  ")


if __name__ == "__main__":
    main()
