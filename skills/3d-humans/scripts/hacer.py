"""Todo el camino, paso a paso:

    python hacer.py <proyecto> voz              TEXTO o audio propio -> salida/voz.wav y salida/tiempos.json
    python hacer.py <proyecto> hoja [1,4-6]     3 cuadros por toma + avisos -> salida/HOJA_n.jpg      (segundos)
    python hacer.py <proyecto> borrador [tomas] video chico para ver el movimiento                    (minutos)
    python hacer.py <proyecto> final [tomas]    1080 x 1920 con subtítulos, sin subtítulos y .srt      (cerca de 1 hora por minuto; si se corta, sigue donde quedó; si cambia el guion, rehace solo lo que cambió)
Opciones: --pct 67 (tamaño del final) · --muestras 48 · --cada 2 (borrador salteando cuadros)"""
import argparse
import subprocess
import sys

import comun as C

C.en_venv()
import proyecto as PR


def corre(n, *a):
    r = subprocess.run([sys.executable, "-X", "utf8", str(C.SKILL / "scripts" / n), *map(str, a)])
    if r.returncode:
        raise SystemExit(r.returncode)


def rodar(p, modo, *a):
    if C.blender("--", p.dir, f"modo={modo}", *a, script=C.SKILL / "motor" / "rodar.py"):
        raise SystemExit(f"El rodaje ({modo}) no terminó: ver el error de arriba")


def previas(p, rehacer):
    """Fotos y pantallas de los teléfonos, marca de la remera."""
    fo = [k for k, q in p.fotos.items() if isinstance(q, dict) and "actores" in q and (rehacer or not (p.sal / "fotos" / f"{k}.png").exists())]
    if fo:
        rodar(p, "fotos")
    if p.pantallas or p.g.get("MARCA"):
        corre("pantallas.py", p.dir)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("proyecto")
    a.add_argument("paso", choices=("voz", "hoja", "borrador", "final"))
    a.add_argument("tomas", nargs="?")
    a.add_argument("--pct", type=int)
    a.add_argument("--muestras", type=int)
    a.add_argument("--cada", type=int)
    o = a.parse_args()
    p = PR.Proyecto(o.proyecto)
    if o.paso == "voz":
        return corre("voz.py", p.dir)
    if not p.tiempos:
        raise SystemExit("Primero la voz: hacer.py <proyecto> voz")
    PR.armar_tomas(p)                                           # avisa enseguida si algo no cierra
    previas(p, o.paso == "hoja" and not o.tomas)
    ex = [f"{k}={v}" for k, v in (("tomas", o.tomas), ("pct", o.pct), ("muestras", o.muestras), ("cada", o.cada)) if v]
    if o.paso == "borrador" and not o.tomas:
        for f in (p.sal / "cuadros_borrador").glob("*.png"):
            f.unlink()
    rodar(p, o.paso, *ex)
    corre("hoja.py", p.dir) if o.paso == "hoja" else corre("montar.py", p.dir, o.paso)


if __name__ == "__main__":
    main()
