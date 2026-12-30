"""Lee un proyecto (carpeta con guion.py) y ubica sus archivos. No usa Blender: sirve también para los scripts de afuera."""
import json
import re
import unicodedata
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
FPS = 30


def _nada(*a, **k):
    return a[0] if a and callable(a[0]) else ("receta", a, k)


class Proyecto:
    def __init__(s, carpeta, **nombres):
        s.dir = Path(carpeta).resolve()
        f = s.dir / "guion.py"
        if not f.exists():
            raise SystemExit(f"No encuentro {f}. Crear el proyecto con scripts/nuevo.py")
        s.sal = s.dir / "salida"
        s.sal.mkdir(exist_ok=True)
        # el guion no importa nada: acá se le dan los nombres que puede usar
        e = dict(__file__=str(f), vestir=_nada, ambiente_nuevo=_nada, objeto_nuevo=_nada, gesto=_nada, g=_nada, K=None, CARPETA=s.dir)
        e.update(nombres)
        exec(compile(f.read_text(encoding="utf8"), str(f), "exec"), e)
        s.g = e
        for k, de in (("TITULO", s.dir.name), ("TEXTO", ""), ("VOZ", {}), ("ELENCO", {}), ("AMBIENTES", {}), ("TOMAS", []), ("FOTOS", {}), ("PANTALLAS", {}), ("SONIDOS", []), ("SUBTITULOS", {}), ("FORMATO", (1080, 1920))):
            setattr(s, k.lower(), e.get(k, de))
        t = s.sal / "tiempos.json"
        s.tiempos = json.loads(t.read_text(encoding="utf8")) if t.exists() else None

    @property
    def palabras(s):
        return s.tiempos["palabras"] if s.tiempos else []

    @property
    def duracion(s):
        return s.tiempos["duracion"] if s.tiempos else 0.


def limpia(t):
    """Texto sin tildes, signos ni mayúsculas, para comparar."""
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", t).split()


def buscar(palabras, frase, desde=0.):
    """Segundo en que empieza la frase, a partir de `desde`. None si no está."""
    f = limpia(frase)
    L = [(q, i) for i, p in enumerate(palabras) for q in limpia(p[0])]
    for k in range(len(L) - len(f) + 1):
        if [x[0] for x in L[k:k + len(f)]] == f and palabras[L[k][1]][1] >= desde - .02:
            return palabras[L[k][1]][1]
    return None


def armar_tomas(p):
    """TOMAS -> lista con desde/hasta en segundos y en cuadros. El corte cae 2 cuadros antes de la palabra."""
    R, t = [], 0.
    for i, q in enumerate(p.tomas):
        d = q.get("desde", 0. if i == 0 else None)
        if i == 0:
            a = 0.
        elif isinstance(d, str):
            a = buscar(p.palabras, d, t)
            if a is None:
                raise SystemExit(f"TOMA {i + 1}: no encuentro «{d}» en la voz después del segundo {t:.2f}. Revisar TEXTO, el orden de las tomas o salida/tiempos.json")
            a = max(0., a - 2 / FPS)
        elif d is None:
            raise SystemExit(f"TOMA {i + 1}: falta desde=\"palabras con las que empieza\" (o un número de segundos)")
        else:
            a = float(d)
        R.append(dict(q, i=i + 1, f0=round(a * FPS)))
        t = a + .05
    fin = round(p.duracion * FPS)
    for i, q in enumerate(R):
        q["f1"] = R[i + 1]["f0"] if i + 1 < len(R) else fin
        q["n"] = q["f1"] - q["f0"]
        if q["n"] < 6:
            raise SystemExit(f"TOMA {q['i']}: dura {q['n']} cuadros (mínimo 6). Revisar sus palabras.")
    return R
