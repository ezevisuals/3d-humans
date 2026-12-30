"""Los subtítulos del estilo: Poppins ExtraBold blanca con borde negro, una a tres palabras por vez, cambio seco, a un 60 % de la altura.

SUBTITULOS en guion.py (todo opcional): dict(ver=True, y=.5996, tam=36.5, color="#fcfcfc", borde="#000000", letras=15)
    cambios={"texto como sale": "texto como tiene que salir"}   para tapar una palabra o abreviar"""
import functools
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import comun as C
import proyecto as PR

# palabras que no pueden quedar colgadas al final de un grupo
DEBILES = set("a al ante con de del desde e el en entre es ese esa eso esta este está esto estos estas la las le les lo los me mi mis muy ni no nos o para pero por que qué se sin sobre su sus tan te tu tus un una uno unas unos y ya si sí cada más como cuando donde hasta hacia porque todo toda todos todas".split())
CIERRA = ".,;:?!…)»\""


def grupos(palabras, letras=15):
    """[[texto, desde, hasta]] -> [(desde, texto)]: parte cada frase donde menos molesta."""
    L, fr = [], []
    for p in palabras:
        fr.append(p)
        if p[0][-1] in CIERRA:
            L.append(fr)
            fr = []
    if fr:
        L.append(fr)
    G = []
    for fr in L:
        n = len(fr)
        mejor = [(0., -1)] + [(1e9, 0)] * n
        for j in range(1, n + 1):
            for i in range(max(0, j - 4), j):
                t = " ".join(p[0] for p in fr[i:j])
                c = 1.0 + max(0, len(t) - letras) ** 1.6 * .8 + (2.5 if j - i > 3 else 0)
                u = fr[j - 1][0].lower().strip("¿¡\"«(")
                if j < n and u in DEBILES:
                    c += 2.2
                hasta = fr[j][1] if j < n else fr[j - 1][2]
                c += 4. * max(0., .34 - (hasta - fr[i][1])) / .1    # que dé tiempo a leerlo
                if len(t) < 5 and n > 1:
                    c += .7
                if j - i > 1:                                   # una pausa adentro del grupo
                    c += 3. * max(0., max(b[1] - a[2] for a, b in zip(fr[i:j], fr[i + 1:j])) - .18) / .2
                if mejor[i][0] + c < mejor[j][0]:
                    mejor[j] = (mejor[i][0] + c, i)
        k, q = n, []
        while k:
            i = mejor[k][1]
            q.append((fr[i][1], " ".join(p[0] for p in fr[i:k])))
            k = i
        G += q[::-1]
    return G


@functools.lru_cache(None)
def _fuente(t):
    return ImageFont.truetype(str(C.SKILL / "fuentes" / "Poppins-ExtraBold.ttf"), t)


@functools.lru_cache(256)
def capas(t, W, s=36.5, esp=7., tr=.5, st=4.6, sup=3):
    """Relleno y borde (0 a 1) de una franja de 110 px en base 720, con la tinta centrada."""
    while True:
        k = W / 720 * sup
        F = _fuente(s * k)
        xs, x = [], 0
        for i, c in enumerate(t):
            xs.append(x)
            sig = t[i + 1] if i + 1 < len(t) else " "
            x += esp * k if c == " " else (F.getlength(c + sig) - F.getlength(sig) if sig != " " else F.getlength(c)) + tr * k
        if x < 640 * k:
            break
        s *= 640 * k / x * .99                                  # no entra: más chico
    n = (round(720 * k), round(110 * k))
    a, b = Image.new("L", n), Image.new("L", n)
    da, db = ImageDraw.Draw(a), ImageDraw.Draw(b)
    cj = [(q, F.getbbox(c, anchor="ls")) for q, c in zip(xs, t) if c != " "]
    X0, X1 = min(q + r[0] for q, r in cj), max(q + r[2] for q, r in cj)
    ox, oy = n[0] / 2 - (X0 + X1) / 2, n[1] / 2 + F.getbbox("x", anchor="ls")[1] * -.5
    for c, q in zip(t, xs):
        if c != " ":
            db.text((ox + q, oy), c, font=F, fill=255, stroke_width=st * k, anchor="ls")
            da.text((ox + q, oy), c, font=F, fill=255, anchor="ls")
    z = (W, round(110 * W / 720))
    return [np.asarray(q.resize(z, Image.LANCZOS)).astype(np.float32)[..., None] / 255 for q in (a, b)]


class Subtitulos:
    def __init__(s, p):
        o = dict(p.subtitulos)
        s.ver = o.pop("ver", True)
        s.y, s.tam, s.letras = o.get("y", .5996), o.get("tam", 36.5), o.get("letras", 15)
        rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        s.color, s.borde = rgb(o.get("color", "#fcfcfc")), rgb(o.get("borde", "#000000"))
        ca = o.get("cambios", {})
        G = grupos(p.palabras, s.letras)
        co = [q["f0"] for q in PR.armar_tomas(p)] if p.tomas and p.tiempos else []
        s.G = []
        for t, x in G:                                          # cambia junto con el corte de la toma, no un cuadro después
            f = max(0, round(t * 30) - 1)
            s.G.append((next((c for c in co if abs(c - f) <= 3), f), ca.get(x, x)))
        s.fin = round((p.palabras[-1][2] + .6) * 30) if p.palabras else 0

    def texto(s, f):
        t = ""
        for a, x in s.G:
            if a > f:
                break
            t = x
        return t if f <= s.fin else ""

    def poner(s, im, f):
        """im: arreglo alto x ancho x 3 (0 a 255)."""
        t = s.texto(f)
        if not s.ver or not t:
            return im
        H, W = im.shape[:2]
        a, b = capas(t, W, s.tam)
        y = round(s.y * H - a.shape[0] / 2)
        S = im[y:y + a.shape[0]].astype(np.float32)
        S = S * (1 - b) + s.borde * b
        S = S * (1 - a) + s.color * a
        o = im.copy()
        o[y:y + a.shape[0]] = np.clip(S, 0, 255).astype(np.uint8)
        return o

    def srt(s, ruta):
        h = lambda f: "{:02d}:{:02d}:{:02d},{:03d}".format(int(f / 108000), int(f / 1800) % 60, int(f / 30) % 60, round(f % 30 * 1000 / 30))
        L = [f"{i + 1}\n{h(a)} --> {h(s.G[i + 1][0] if i + 1 < len(s.G) else s.fin)}\n{t}\n" for i, (a, t) in enumerate(s.G)]
        ruta.write_text("\n".join(L), encoding="utf8")
