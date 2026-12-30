"""La voz y sus tiempos:  python voz.py <proyecto>

VOZ en guion.py:
    dict(modo="archivo", archivo="mi_voz.mp3")      audio propio (lo mejor)
    dict(modo="elevenlabs", voz="ID de la voz")     con la clave de la persona
    dict(modo="piper", voz="es_MX-claude-high")     gratis, en esta PC   (python voz.py --voces  muestra las que hay en español)
    y además: velocidad=1.0, pausa=.30 (acorta los silencios más largos que eso; None = no tocar), idioma="es"
Deja salida/voz.wav y salida/tiempos.json: {"duracion", "palabras": [[texto, desde, hasta], …]} con la ortografía del guion."""
import base64
import difflib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import comun as C

if __name__ == "__main__":
    C.en_venv()
import numpy as np

import proyecto as PR

K = 48000


def leer(ruta):
    """Cualquier audio -> mono 48 kHz (-1 a 1)."""
    return np.frombuffer(C.ff("-i", ruta, "-vn", "-ac", 1, "-ar", K, "-f", "f32le", "-", sale=True), np.float32).copy()


def escribir(x, ruta, k=K):
    C.ff("-f", "f32le", "-ar", k, "-ac", 1, "-i", "-", "-c:a", "pcm_s16le", ruta, entra=np.asarray(x, np.float32).tobytes())


class SinDesvios(urllib.request.HTTPRedirectHandler):
    """Si el servicio manda a otra dirección, no se sigue: la clave viajaría también."""
    def redirect_request(s, *a):
        return None


RED = urllib.request.build_opener(SinDesvios)


def http(url, datos=None, cab=None):
    try:
        r = RED.open(urllib.request.Request(url, data=datos, headers={"User-Agent": "3d-humans", **(cab or {})}), timeout=300)
        return json.loads(r.read())
    except urllib.error.HTTPError as e:
        t = e.read().decode("utf8", "replace")
        for c in (cab or {}).values():                          # por si el servicio repite la clave en el error
            t = t.replace(c, "***")
        raise SystemExit(f"{url.split('/')[2]} respondió {e.code}: " + ("la clave no es válida" if e.code == 401 else t[:300]))


# ------------------------------------------------------------------ de dónde sale la voz
def _piper():
    """El paquete se llama piper o piper_tts según la versión."""
    try:
        import piper_tts as m
    except ImportError:
        try:
            import piper as m
        except ImportError:
            raise SystemExit(f"La voz gratis no está instalada. Instalarla:\n    python \"{C.SKILL / 'scripts' / 'configurar.py'}\" --voz piper --instalar\no cambiar VOZ en guion.py (modo=\"archivo\" o \"elevenlabs\")") from None
    return m


def piper(texto, v):
    _piper()
    d = C.CASA / "voces"
    d.mkdir(parents=True, exist_ok=True)
    n = v.get("voz", "es_MX-claude-high")
    if not (d / (n + ".onnx")).exists():
        print("Descargando la voz", n, "(~60 MB)…", flush=True)
        subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", _piper().__name__ + ".download_voices", "--data-dir", str(d), n], check=True, env=C.entorno())
    PiperVoice, SynthesisConfig = _piper().PiperVoice, _piper().SynthesisConfig
    m = PiperVoice.load(str(d / (n + ".onnx")))
    L = [np.frombuffer(q.audio_int16_bytes, np.int16) for q in m.synthesize(texto, syn_config=SynthesisConfig(length_scale=v.get("largo", 1.), noise_w_scale=v.get("varia", .8)))]
    k = m.config.sample_rate
    si = np.zeros(int(k * .28), np.int16)
    x = np.concatenate([y for q in L for y in (q, si)])
    t = C.ff("-f", "s16le", "-ar", k, "-ac", 1, "-i", "-", "-ar", K, "-f", "f32le", "-", entra=x.tobytes(), sale=True)
    return np.frombuffer(t, np.float32).copy(), None


def elevenlabs(texto, v):
    k = C.clave("elevenlabs") or C.pedir_clave("elevenlabs")
    if not v.get("voz"):
        r = http("https://api.elevenlabs.io/v1/voices", cab={"xi-api-key": k})
        raise SystemExit("Elegir una voz en VOZ=dict(modo=\"elevenlabs\", voz=\"ID\"):\n" + "\n".join(f"  {q['voice_id']}  {q['name']}" for q in r["voices"]))
    c = dict(text=texto, model_id=v.get("modelo", "eleven_multilingual_v2"), voice_settings=v.get("ajustes", dict(stability=.45, similarity_boost=.8)))
    r = http(f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(v['voz'], safe='')}/with-timestamps?output_format=mp3_44100_128", json.dumps(c).encode(), {"xi-api-key": k, "Content-Type": "application/json"})
    x = np.frombuffer(C.ff("-i", "-", "-ac", 1, "-ar", K, "-f", "f32le", "-", entra=base64.b64decode(r["audio_base64"]), sale=True), np.float32).copy()
    a, P, w = r["alignment"], [], None                          # ya trae el tiempo de cada letra
    for q, i, f in zip(a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"]):
        if q.isspace():
            w = None
        elif w is None:
            w = [q, i, f]
            P.append(w)
        else:
            w[0], w[2] = w[0] + q, f
    return x, P


# ------------------------------------------------------------------ ritmo: velocidad y silencios
def ritmo(x, P, vel, pausa):
    if vel != 1.:
        x = np.frombuffer(C.ff("-f", "f32le", "-ar", K, "-ac", 1, "-i", "-", "-af", f"atempo={vel}", "-f", "f32le", "-", entra=x.tobytes(), sale=True), np.float32).copy()
        P = P and [[t, a / vel, b / vel] for t, a, b in P]
    h = K // 100
    n = len(x) // h
    e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))
    ruido = e < max(1e-4, np.percentile(e, 95) * .018)
    corta, i = [], 0                                            # tramos (en centésimas) que se sacan
    while i < n:
        if not ruido[i]:
            i += 1
            continue
        j = i
        while j < n and ruido[j]:
            j += 1
        if i == 0:
            corta.append((0, max(0, j - 5)))
        elif j >= n:
            corta.append((min(n, i + 45), n))
        elif pausa is not None and j - i > pausa * 100:
            m = (i + j) // 2
            s = j - i - round(pausa * 100)
            corta.append((m - s // 2, m - s // 2 + s))
        i = j
    L, u = [], 0
    for a, b in corta:
        if b > a:
            L.append(x[u:a * h])
            u = b * h
    L.append(x[u:])
    f = int(.004 * K)                                           # uniones sin chasquidos
    for q in L:
        if len(q) > 2 * f:
            q[:f] *= np.linspace(0, 1, f)
            q[-f:] *= np.linspace(1, 0, f)
    mueve = lambda t: t - sum(max(0., min(t, b / 100) - a / 100) for a, b in corta if b > a)
    return np.concatenate(L), P and [[t, mueve(a), mueve(b)] for t, a, b in P]


# ------------------------------------------------------------------ de quién salen los tiempos
def whisper(wav, idioma):
    os.environ.update(HF_HUB_DISABLE_SYMLINKS_WARNING="1", HF_HUB_VERBOSITY="error", HF_HUB_DISABLE_TELEMETRY="1")
    from faster_whisper import WhisperModel
    c = C.config()
    print("Transcribiendo en esta PC (la primera vez descarga el modelo, ~500 MB)…", flush=True)
    m = WhisperModel(c.get("whisper_modelo", "small"), device="cpu", compute_type="int8", download_root=str(C.CASA / "whisper"))
    x = np.frombuffer(C.ff("-i", wav, "-ac", 1, "-ar", 16000, "-f", "f32le", "-", sale=True), np.float32).copy()
    S, _ = m.transcribe(x, language=idioma, word_timestamps=True, condition_on_previous_text=False)
    return [[w.word.strip(), w.start, w.end] for s in S for w in s.words]


def assemblyai(wav, idioma):
    h = {"authorization": C.clave("assemblyai") or C.pedir_clave("assemblyai")}
    A = "https://api.assemblyai.com/v2"
    u = http(A + "/upload", Path(wav).read_bytes(), {**h, "Content-Type": "application/octet-stream"})["upload_url"]
    j = http(A + "/transcript", json.dumps(dict(audio_url=u, language_code=idioma, punctuate=True, format_text=True)).encode(), {**h, "Content-Type": "application/json"})["id"]
    while True:
        r = http(f"{A}/transcript/{j}", cab=h)
        if r["status"] == "completed":
            return [[w["text"], w["start"] / 1000, w["end"] / 1000] for w in r["words"]]
        if r["status"] == "error":
            raise SystemExit("AssemblyAI: " + r["error"])
        time.sleep(3)


def alinear(P, texto):
    """Pone la ortografía del guion sobre los tiempos de la transcripción."""
    W = texto.split()
    n = lambda t: "".join(PR.limpia(t))
    A, B = [n(p[0]) for p in P], [n(w) for w in W]
    S = difflib.SequenceMatcher(None, A, B, autojunk=False)
    R = []
    for op, i0, i1, j0, j1 in S.get_opcodes():
        if op == "equal":
            R += [[W[j], *P[i][1:]] for i, j in zip(range(i0, i1), range(j0, j1))]
        elif j1 > j0:                                           # palabras que la transcripción entendió distinto: se reparten el lugar
            a = P[i0][1] if i1 > i0 else (P[i0 - 1][2] if i0 else 0.)
            b = P[i1 - 1][2] if i1 > i0 else (P[i0][1] if i0 < len(P) else a + .3 * (j1 - j0))
            if b - a < .06 * (j1 - j0):
                a, b = max(0, a - .1), b + .1
            L = np.r_[0, np.cumsum([len(B[j]) + 1 for j in range(j0, j1)])].astype(float)
            q = a + (b - a) * L / L[-1]
            R += [[W[j], float(q[k]), float(q[k + 1])] for k, j in enumerate(range(j0, j1))]
    return R, S.ratio(), [W[j] for op, i0, i1, j0, j1 in S.get_opcodes() if op != "equal" for j in range(j0, j1)]


def main():
    if "--voces" in sys.argv:
        s = subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", _piper().__name__ + ".download_voices"], capture_output=True, text=True, env=C.entorno()).stdout.split()
        print("\n".join(q for q in s if q.startswith("es")))
        return
    p = PR.Proyecto(sys.argv[1])
    c, v = C.config(), dict(p.voz)
    modo = v.get("modo") or c.get("voz") or "piper"
    texto = " ".join(p.texto.split())
    if modo == "archivo":
        f = p.dir / v.get("archivo", "voz.mp3")
        if not f.exists():
            raise SystemExit(f"No encuentro el audio {f} (VOZ=dict(modo=\"archivo\", archivo=\"…\"))")
        x, P = leer(f), None
    else:
        if not texto:
            raise SystemExit("Falta TEXTO en guion.py")
        x, P = dict(piper=piper, elevenlabs=elevenlabs)[modo](texto, v)
    x, P = ritmo(x, P, v.get("velocidad", 1.), v.get("pausa", .30 if modo != "archivo" else None))
    w = p.sal / "voz.wav"
    escribir(x, w)
    if P is None:
        P = dict(whisper=whisper, assemblyai=assemblyai)[c.get("transcripcion") or "whisper"](w, v.get("idioma", "es"))
    if texto:
        P, igual, dif = alinear(P, texto)
        if dif:
            print("La transcripción entendió distinto (se usa el texto del guion):", " ".join(dif))
        if igual < .7:
            print(f"AVISO: el audio y TEXTO coinciden solo en un {igual:.0%}. Revisar que TEXTO sea lo que dice la voz.")
    for a, b in zip(P, P[1:]):                                  # sin superponerse
        a[2] = min(a[2], b[1]) if b[1] > a[1] else a[2]
    ap = [t for t, a, b in P if b - a < .045]
    if len(ap) > 2:
        print("AVISO: estas palabras casi no tienen tiempo, puede que la voz no las diga:", " ".join(ap))
    d = len(x) / K
    (p.sal / "tiempos.json").write_text(json.dumps(dict(duracion=round(d, 3), palabras=[[t, round(a, 3), round(b, 3)] for t, a, b in P]), ensure_ascii=False, indent=0), encoding="utf8")
    print(f"VOZ lista: {d:.1f} s, {len(P)} palabras\n")
    L, u = [], 0.
    for t, a, b in P:
        if not L or a - u > .28 or L[-1][1][-1:] in ".?!:":
            L.append([a, ""])
        L[-1][1] = (L[-1][1] + " " + t).strip()
        u = b
    print("\n".join(f"{a:6.2f}  {t}" for a, t in L))


if __name__ == "__main__":
    main()
