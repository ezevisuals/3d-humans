"""Hoja de contacto para revisar de un vistazo:  python hoja.py <proyecto> [tomas]
Muestra principio, medio y final de cada toma con su subtítulo, y los avisos de la revisión."""
import json
import sys

import comun as C

if __name__ == "__main__":
    C.en_venv()
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import proyecto as PR
from subtitulos import Subtitulos

AL, POR = 420, 12


def main():
    p = PR.Proyecto(sys.argv[1])
    R = json.loads((p.sal / "revision.json").read_text(encoding="utf8"))
    s = Subtitulos(p)
    f = ImageFont.truetype(str(C.SKILL / "fuentes" / "Poppins-ExtraBold.ttf"), 15)
    I = []
    for k in sorted(R, key=int):
        r = R[k]
        for j, q in enumerate("abc"):
            a = p.sal / "hoja" / f"t{int(k):03d}_{q}.png"
            if not a.exists():
                continue
            i = r["desde"] + [0, r["cuadros"] // 2, r["cuadros"] - 1][j]
            im = Image.fromarray(s.poner(np.asarray(Image.open(a).convert("RGB")), i))
            im = im.resize((round(im.width * AL / im.height), AL), Image.LANCZOS)
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 118, 20), fill="#c0261f" if r["avisos"] else "#1b1b1d")
            d.text((5, 1), f"{k}{q}  {i / 30:.2f}s", font=f, fill="#ffffff")
            I.append(im)
    n = 0
    w = I[0].width
    for c in range(0, len(I), POR * 3):
        L = I[c:c + POR * 3]
        H = Image.new("RGB", (w * min(POR, len(L)), AL * ((len(L) + POR - 1) // POR)))
        for k, im in enumerate(L):
            H.paste(im, ((k % POR) * w, (k // POR) * AL))
        n += 1
        H.save(p.sal / f"HOJA_{n}.jpg", quality=88)
        print("HOJA", p.sal / f"HOJA_{n}.jpg")
    A = [(k, a) for k in sorted(R, key=int) for a in R[k]["avisos"]]
    print(f"{len(A)} avisos" if A else "Sin avisos")
    for k, a in A:
        print(f"  toma {k}: {a}")


if __name__ == "__main__":
    main()
