"""De las palabras de la voz a los movimientos de los labios (visemas) y a la fuerza de la voz, cuadro por cuadro."""
import re
import unicodedata
import wave

import numpy as np

from base import FPS, suave

#          abre  ancho  dientes   duración relativa
_V = {"a": (1.00, .15, .25, 1.5), "e": (.62, .55, .45, 1.3), "i": (.32, .85, .55, 1.1), "o": (.72, -.75, .10, 1.4), "u": (.36, -1.0, .0, 1.2),
      "m": (.00, -.05, .0, 1.0), "b": (.00, -.05, .0, .8), "p": (.00, -.05, .0, .8), "f": (.10, .20, .80, .9), "v": (.02, .05, .3, .8),
      "s": (.16, .45, .90, 1.0), "z": (.16, .45, .90, 1.0), "t": (.22, .25, .55, .7), "d": (.24, .15, .40, .6), "n": (.24, .15, .35, .7), "l": (.34, .15, .25, .7),
      "r": (.28, .05, .30, .7), "k": (.34, .05, .15, .7), "g": (.32, -.10, .10, .7), "j": (.36, .0, .15, .9), "x": (.20, -.45, .70, 1.0), "y": (.26, .35, .5, .8), "w": (.25, -.9, .0, .7)}


def _letras(p):
    """Palabra en español -> sonidos."""
    p = p.lower().replace("ñ", "ni")
    p = "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn")
    for a, b in (("qu", "k"), ("gue", "ge"), ("gui", "gi"), ("ge", "je"), ("gi", "ji"), ("ch", "x"), ("sh", "x"), ("ll", "y"), ("rr", "r"), ("ce", "se"), ("ci", "si"), ("hu", "w"), ("h", ""), ("c", "k")):
        p = p.replace(a, b)
    return [c for c in re.sub(r"[^a-z]", "", p) if c in _V]


def visemas(palabras, n):
    """palabras = [[texto, desde, hasta], …] en segundos -> n filas (abre, ancho, dientes)."""
    A = np.zeros((n, 3))
    for t, a, b in palabras:
        L = _letras(t)
        if not L:
            continue
        w = np.array([_V[c][3] for c in L])
        q = a + (b - a) * np.r_[0, np.cumsum(w) / w.sum()]
        for i, c in enumerate(L):
            i0, i1 = int(q[i] * FPS), max(int(q[i] * FPS) + 1, int(round(q[i + 1] * FPS)))
            A[max(0, i0):i1] = _V[c][:3]
        for i, c in enumerate(L):                               # los labios se tocan sí o sí en m, b, p
            if c in "mbp":
                k = int((q[i] + q[i + 1]) / 2 * FPS)
                if 0 <= k < n:
                    A[k] = _V[c][:3]
    return np.stack([suave(c, .75) for c in A.T], 1)[:n]


def fuerza(audio, n):
    """Volumen de la voz por cuadro (0 a 1). Archivo .wav."""
    with wave.open(str(audio)) as w:
        k, ca, an, fr = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        x = np.frombuffer(w.readframes(fr), {1: np.uint8, 2: np.int16, 4: np.int32}[an]).astype(float).reshape(-1, ca).mean(1)
    p = k // FPS
    x = np.pad(x, (0, max(0, n * p - len(x))))[:n * p].reshape(n, p)
    e = np.sqrt((x ** 2).mean(1))
    return np.clip(suave(e / max(np.percentile(e, 95), 1e-9), 1.), 0, 1)
