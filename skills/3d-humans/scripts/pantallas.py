"""Lo que se ve en los teléfonos. PANTALLAS en guion.py; se usan con  lleva=dict(der=("telefono", "nombre")):

    "mis_fotos": dict(app="galeria", fotos=["pantalones", "archivo.jpg", …])   las fotos son nombres de FOTOS o archivos del proyecto
    "la_foto":   dict(app="foto", foto="pantalones")
    "busqueda":  dict(app="buscador", busca="cómo…", lineas=["…", "…"])         sin lineas = renglones ilegibles, como en la referencia
    "chat":      dict(app="chat", nombre="Jefe", mensajes=[("el", "¿Dónde estás?"), ("yo", "Llegando")])
    "llamada":   dict(app="llamada", nombre="Mamá")
    "color":     dict(app="color", color="#ffffff")                             pantalla lisa"""
import sys

import comun as C

if __name__ == "__main__":
    C.en_venv()
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import proyecto as PR

W, H = 720, 1512
MUESTRAS = ["#e07a55", "#5aa0d0", "#dcb95c", "#7fb873", "#b56aa6", "#6379bb", "#dd9b7f"]


def F(t):
    return ImageFont.truetype(str(C.SKILL / "fuentes" / "Poppins-ExtraBold.ttf"), t)


def imagen(p, n):
    for f in (p.sal / "fotos" / f"{n}.png", p.dir / n, p.dir / "fotos" / n):
        if f.is_file():
            return ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    raise SystemExit(f"PANTALLAS: no encuentro la foto '{n}' (ni en FOTOS ni como archivo del proyecto)")


def base(fondo="#0a0d18"):
    im = Image.new("RGB", (W, H), fondo)
    return im, ImageDraw.Draw(im)


def barras(d, oscuro="#0a0d18", colores=True):
    d.rectangle((0, 0, W, 150), fill=oscuro)
    d.line([(74, 66), (44, 100), (74, 134)], fill="#4c8fe8", width=11, joint="curve")
    d.rectangle((0, H - 190, W, H), fill=oscuro)
    if colores:
        a = (W - 40) / 7
        for i, c in enumerate(MUESTRAS):
            d.rounded_rectangle((24 + i * a, H - 165, 24 + i * a + a - 12, H - 72), 10, fill=c)
    d.rounded_rectangle((W / 2 - 130, H - 38, W / 2 + 130, H - 26), 6, fill="#e9e9ec")


def galeria(p, fotos=(), **_):
    im, d = base()
    c, q = 3, (W - 8) // 3
    L = [ImageOps.fit(imagen(p, n), (q, q), centering=(.5, .3)) for n in fotos] or [Image.new("RGB", (q, q), m) for m in MUESTRAS]
    for i in range(18):
        im.paste(L[(i * 5 + i // 3) % len(L)], ((i % c) * (q + 4), 154 + (i // c) * (q + 4)))
    barras(d)
    return im


def foto(p, foto, **_):
    im, d = base()
    im.paste(ImageOps.fit(imagen(p, foto), (W, H - 340), centering=(.5, .35)), (0, 150))
    barras(d)
    return im


def renglon(d, x, y, t, tam, color, ancho):
    f = F(tam)
    while f.getlength(t) > ancho and len(t) > 3:
        t = t[:-2].rstrip() + "…"
    d.text((x, y), t, font=f, fill=color, anchor="lm")


def buscador(p, busca="", lineas=(), **_):
    im, d = base("#f3f3f1")
    barras(d, colores=False)
    d.rectangle((0, H - 190, W, H), fill="#f3f3f1")
    d.rounded_rectangle((36, 186, W - 36, 286), 50, outline="#b9bcc2", width=5, fill="#ffffff")
    if busca:
        renglon(d, 120, 236, busca, 34, "#2b2d33", W - 190)
    rg = np.random.default_rng(3)
    for i in range(11):
        y = 356 + i * 88
        for u, v in ((70, y), ) + (((70, 236), ) if i == 0 else ()):
            d.ellipse((u - 15, v - 17, u + 13, v + 11), outline="#8b8f97", width=5)
            d.line((u + 11, v + 9, u + 22, v + 20), fill="#8b8f97", width=6)
        if i < len(lineas):
            renglon(d, 120, y, lineas[i], 32, "#33353b", W - 220)
        elif not lineas:
            d.rounded_rectangle((120, y - 13, 120 + rg.uniform(230, 440), y + 13), 13, fill="#4a4c52")
        d.ellipse((W - 76, y - 13, W - 50, y + 13), outline="#c3c5ca", width=4)
    return im


def chat(p, nombre="", mensajes=(), **_):
    im, d = base("#e8e2d8")
    d.rectangle((0, 0, W, 170), fill="#1f6f63")
    d.line([(66, 72), (40, 104), (66, 136)], fill="#ffffff", width=10, joint="curve")
    d.ellipse((104, 58, 196, 150), fill="#d7dbe0")
    d.text((220, 104), nombre, font=F(42), fill="#ffffff", anchor="lm")
    y, f = 220, F(40)
    for q, t in mensajes:
        R, u = [], ""
        for w in t.split():
            if f.getlength((u + " " + w).strip()) > 470:
                R.append(u)
                u = w
            else:
                u = (u + " " + w).strip()
        R.append(u)
        an, al = max(f.getlength(r) for r in R) + 56, 56 * len(R) + 40
        x = W - an - 28 if q == "yo" else 28
        d.rounded_rectangle((x, y, x + an, y + al), 26, fill="#cdeebd" if q == "yo" else "#ffffff")
        for i, r in enumerate(R):
            d.text((x + 28, y + 48 + 56 * i), r, font=f, fill="#20242a", anchor="lm")
        y += al + 24
    d.rounded_rectangle((24, H - 130, W - 140, H - 40), 45, fill="#ffffff")
    d.ellipse((W - 116, H - 130, W - 26, H - 40), fill="#1f6f63")
    return im


def llamada(p, nombre="", **_):
    im, d = base("#1c2430")
    d.ellipse((W / 2 - 150, 300, W / 2 + 150, 600), fill="#5b6a80")
    d.ellipse((W / 2 - 58, 350, W / 2 + 58, 466), fill="#d7dbe0")
    d.chord((W / 2 - 108, 470, W / 2 + 108, 720), 180, 360, fill="#d7dbe0")
    d.text((W / 2, 720), nombre, font=F(64), fill="#ffffff", anchor="mm")
    d.text((W / 2, 800), "Llamando…", font=F(36), fill="#a9b3c2", anchor="mm")
    for x, c in ((W * .28, "#d8453c"), (W * .72, "#3fae5a")):
        d.ellipse((x - 70, H - 330, x + 70, H - 190), fill=c)
    return im


def color(p, color="#ffffff", **_):
    return base(color)[0]


APPS = dict(galeria=galeria, foto=foto, buscador=buscador, chat=chat, llamada=llamada, color=color)


def marca(p, texto):
    """Texto para la espalda de la remera del protagonista."""
    f = F(120)
    x0, y0, x1, y1 = f.getbbox(texto)
    im = Image.new("RGBA", (x1 - x0 + 20, y1 - y0 + 20))
    ImageDraw.Draw(im).text((10 - x0, 10 - y0), texto, font=f, fill="#1b1b1d")
    im.save(p.sal / "marca.png")


def main():
    p = PR.Proyecto(sys.argv[1])
    if p.g.get("MARCA"):
        marca(p, p.g["MARCA"])
    (p.sal / "pantallas").mkdir(exist_ok=True)
    for n, q in p.pantallas.items():
        q = dict(q)
        a = q.pop("app")
        if a not in APPS:
            raise SystemExit(f"PANTALLAS['{n}']: no existe la app '{a}'. Hay: {', '.join(APPS)}")
        APPS[a](p, **q).save(p.sal / "pantallas" / f"{n}.png")
        print("PANTALLA", n)


if __name__ == "__main__":
    main()
