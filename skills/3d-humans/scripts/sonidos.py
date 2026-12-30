"""Efectos de sonido hechos por código (nada que descargar ni licenciar). En las referencias no hay música ni efectos: solo la voz.
Si se quieren:  SONIDOS = [("palabras de la voz" o segundos, "golpe", .5), …]   y/o un archivo propio: ("palabras", "archivo.mp3", .4)"""
import numpy as np

K = 48000


def _t(d): return np.arange(int(d * K)) / K
def _ruido(d, s=1): return np.random.default_rng(s).standard_normal(int(d * K))


def _filtro(x, a, b):
    """Deja pasar entre a y b Hz."""
    X, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / K)
    return np.fft.irfft(X / (1 + (a / np.maximum(f, 1)) ** 4) / (1 + (f / b) ** 4), len(x))


def golpe():
    t = _t(1.1)
    return np.sin(2 * np.pi * (46 * t + 34 * (1 - np.exp(-t * 14)) / 14)) * np.exp(-t * 4.2) + .25 * _filtro(_ruido(1.1), 60, 900) * np.exp(-t * 26)


def zumbido():
    """Pasada rápida."""
    t = _t(.45)
    e = np.sin(np.pi * t / .45) ** 2
    return sum(_filtro(_ruido(.45, i), 300 * 2 ** i, 700 * 2 ** i) * np.exp(-((t - .10 - .07 * i) / .09) ** 2) for i in range(4)) * e


def brillo():
    """Ojos que se encienden."""
    t = _t(1.3)
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * (2.2 + .4 * i)) for i, f in enumerate((880, 1318, 1760, 2637, 3520))) * np.minimum(1, t / .05) * .3


def campana():
    t = _t(2.2)
    return sum(a * np.sin(2 * np.pi * 220 * r * t) * np.exp(-t * d) for r, a, d in ((1, .5, 1.2), (2, 1, 1.6), (2.4, .6, 2.), (3, .5, 2.6), (4.5, .3, 4)))


def alarma():
    t = _t(1.2)
    return np.sin(2 * np.pi * 2350 * t) * (np.sin(2 * np.pi * 13 * t) > -.2) * np.exp(-((t % .4) * 2.5)) * .6


def tictac():
    x = np.zeros(int(2 * K))
    for i in range(4):
        t = _t(.05)
        x[int(i * .5 * K):][:len(t)] += np.sin(2 * np.pi * (2300 if i % 2 else 1900) * t) * np.exp(-t * 130)
    return x


def pop():
    t = _t(.12)
    return np.sin(2 * np.pi * (420 * t + 2600 * t * t)) * np.exp(-t * 34)


def beso():
    t = _t(.16)
    return _filtro(_ruido(.16, 5), 1500, 5200) * (np.exp(-((t - .03) / .012) ** 2) + .8 * np.exp(-((t - .10) / .010) ** 2))


def latido():
    t = _t(.9)
    p = lambda a: np.where(t > a, np.sin(2 * np.pi * 52 * (t - a)) * np.exp(-np.maximum(0, t - a) * 17), 0)
    return p(.02) + .7 * p(.28)


def grillos():
    t = _t(3.)
    return np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0) * (np.sin(2 * np.pi * 1.1 * t) > .2) * .3


TODOS = {k: v for k, v in list(globals().items()) if callable(v) and not k.startswith("_") and k != "np"}


def hacer(n):
    x = TODOS[n]()
    return (x / max(1e-9, abs(x).max())).astype(np.float32)
