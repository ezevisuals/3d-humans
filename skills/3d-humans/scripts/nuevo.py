"""Crea un proyecto:  python nuevo.py <carpeta>"""
import re
import sys
from pathlib import Path

import comun as C

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
d = Path(sys.argv[1]).resolve()
if (d / "guion.py").exists():
    raise SystemExit(f"Ya hay un guion en {d}")
d.mkdir(parents=True, exist_ok=True)
t = (C.SKILL / "plantilla" / "guion.py").read_text(encoding="utf8")
v = {"archivo": 'dict(modo="archivo", archivo="mi_voz.mp3")', "elevenlabs": 'dict(modo="elevenlabs", voz="")'}.get(C.config().get("voz"))
if v:                                                           # la voz que eligió la persona al configurar
    t = re.sub(r"(?m)^VOZ = .*$", lambda m: "VOZ = " + v, t)
(d / "guion.py").write_text(t, encoding="utf8")
print("Proyecto listo:", d / "guion.py")
