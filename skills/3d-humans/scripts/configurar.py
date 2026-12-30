"""Primera ejecución: busca lo que hace falta, instala lo que falta y guarda las preferencias en ~/.3d-humans/ (nunca en la skill).

    python configurar.py                       revisa y dice qué falta (no instala nada)
    python configurar.py --instalar            instala lo que falta: entorno de Python, ffmpeg, Blender, MPFB y los recursos de MakeHuman
    python configurar.py --voz piper|elevenlabs|archivo      de dónde sale la voz          (piper = gratis, en esta PC)
    python configurar.py --transcripcion whisper|assemblyai  quién saca los tiempos        (whisper = gratis, en esta PC)
    python configurar.py --clave assemblyai|elevenlabs       la persona escribe su clave (no se ve ni queda en el chat)
    python configurar.py --blender RUTA                      usar un Blender que ya está instalado"""
import argparse
import getpass
import hashlib
import os
import platform
import re
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import comun as C

BLENDER_V, MINIMO = "5.3.0", (5, 3)                          # la versión con la que está probado
# Huella (SHA-256) de cada descarga: si lo que llega no es exactamente esto, se borra y no se instala nada
BLENDER = dict(Windows=("windows-x64.zip", "3ac567a63d59d9934f7b9213bfb27ba05760e1fb366f8f55c381573ec3eabfa8"),
               Linux=("linux-x64.tar.xz", "dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05"))
MPFB_SHA = "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad"
MPFB = f"https://extensions.blender.org/download/sha256:{MPFB_SHA}/add-on-mpfb-v2.0.18.zip"
RECURSOS_SHA = "b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107"
RECURSOS = "https://files2.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip"
PAQUETES = ["numpy", "pillow", "imageio-ffmpeg"]
LOCAL = dict(voz=dict(piper=["piper-tts<2"]), transcripcion=dict(whisper=["faster-whisper<2"]))


def huella(f):
    h = hashlib.sha256()
    with open(f, "rb") as a:
        while b := a.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def bajar(url, dest, sha):
    """Descarga con avance y comprueba que sea el archivo oficial; no repite lo que ya está completo."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and huella(dest) == sha:
        return dest
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "3d-humans"}), timeout=60)
    n = int(r.headers.get("Content-Length") or 0)
    t, k, ult = dest.with_suffix(".parte"), 0, 0
    with open(t, "wb") as f:
        while b := r.read(1 << 20):
            f.write(b)
            k += len(b)
            if n and k * 10 // n > ult:
                ult = k * 10 // n
                print(f"  {dest.name}: {ult * 10}% de {n / 1e6:.0f} MB", flush=True)
    if huella(t) != sha:
        t.unlink()
        raise SystemExit(f"{dest.name} no es el archivo esperado (llegó incompleto o lo cambiaron). No se instaló. Probar de nuevo; si sigue igual, avisar en https://github.com/ezevisuals/3d-humans/issues")
    t.replace(dest)
    return dest


# ------------------------------------------------------------------ Blender
def version_blender(b):
    try:
        s = subprocess.run([str(b), "--version"], capture_output=True, text=True, timeout=60, env=C.entorno()).stdout
        m = re.search(r"Blender (\d+)\.(\d+)", s)
        return (int(m[1]), int(m[2])) if m else None
    except Exception:
        return None


def buscar_blender():
    L = [C.config().get("blender"), os.environ.get("BLENDER"), C.programa("blender")]
    L += sorted((C.CASA / "blender").glob("*/blender.exe" if C.WIN else "*/blender"), reverse=True)
    if C.WIN:
        for b in filter(None, (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA", "") + "/Programs")):
            L += sorted(Path(b).glob("Blender Foundation/Blender*/blender.exe"), reverse=True)
    elif platform.system() == "Darwin":
        L += ["/Applications/Blender.app/Contents/MacOS/Blender"]
    for b in L:
        if b and Path(b).is_file() and (version_blender(b) or (0, 0)) >= MINIMO:
            return str(Path(b).resolve())
    return None


def instalar_blender():
    s, m = platform.system(), platform.machine().lower()
    if s == "Darwin":
        raise SystemExit("En Mac, instalar Blender 5.3 o más nuevo desde https://www.blender.org/download/ (o: brew install --cask blender) y volver a correr esto.")
    if s not in BLENDER:
        raise SystemExit("Instalar Blender 5.3 o más nuevo desde https://www.blender.org/download/ y volver a correr esto.")
    n, sha = f"blender-{BLENDER_V}-{BLENDER[s][0]}", BLENDER[s][1]
    f = bajar(f"https://download.blender.org/release/Blender{BLENDER_V.rsplit('.', 1)[0]}/{n}", C.CASA / "descargas" / n, sha)
    d = C.CASA / "blender"
    d.mkdir(parents=True, exist_ok=True)
    print("  descomprimiendo Blender…", flush=True)
    if n.endswith("zip"):
        zipfile.ZipFile(f).extractall(d)
    else:
        tarfile.open(f).extractall(d, filter="data")
    f.unlink()
    return buscar_blender()


# ------------------------------------------------------------------ MPFB y recursos, dentro de Blender
SONDA = '''
import bpy, importlib, sys
from pathlib import Path
d = None
for q in bpy.context.preferences.extensions.repos:
    try:
        n = f"bl_ext.{q.module}.mpfb"
        if not (Path(q.directory) / "mpfb").is_dir():
            continue
        if bpy.ops.preferences.addon_enable(module=n) == {"FINISHED"}:
            L = importlib.import_module(n + ".services.locationservice").LocationService
            d = Path(L.get_user_data())
            break
    except Exception:
        pass
print("SONDA", "|".join((str(d or ""), str(bool(d and (d / "clothes" / "male_casualsuit06").exists() and (d / "skins" / "young_caucasian_male").exists())))))
'''


def sonda(b, datos=None):
    """(carpeta de datos de MPFB o "", tiene los recursos)"""
    e = C.entorno(**({"BLENDER_USER_RESOURCES": str(datos)} if datos else {}))
    s = subprocess.run([b, "-b", "--factory-startup", "--python-expr", SONDA], capture_output=True, text=True, encoding="utf8", errors="replace", env=e).stdout
    m = re.search(r"^SONDA (.*)\|(True|False)\s*$", s, re.M)
    return (m[1], m[2] == "True") if m else ("", False)


def instalar_mpfb(b):
    """Va a una carpeta de datos propia: no toca el Blender que use la persona."""
    datos = C.CASA / "blender_datos"
    datos.mkdir(parents=True, exist_ok=True)
    e = C.entorno(BLENDER_USER_RESOURCES=str(datos))
    d, ok = sonda(b, datos)
    if not d:
        z = bajar(MPFB, C.CASA / "descargas" / "mpfb.zip", MPFB_SHA)
        r = subprocess.run([b, "-b", "--command", "extension", "install-file", "-r", "user_default", "-e", str(z)], capture_output=True, text=True, encoding="utf8", errors="replace", env=e)
        d, ok = sonda(b, datos)
        if not d:
            raise SystemExit("No se pudo instalar MPFB:\n" + (r.stdout + r.stderr)[-1500:])
        z.unlink()
    if not ok:
        z = bajar(RECURSOS, C.CASA / "descargas" / "recursos.zip", RECURSOS_SHA)
        print("  descomprimiendo los recursos de MakeHuman…", flush=True)
        Path(d).mkdir(parents=True, exist_ok=True)
        zipfile.ZipFile(z).extractall(d)
        if not sonda(b, datos)[1]:
            raise SystemExit(f"Los recursos no quedaron en su lugar ({d})")
        z.unlink()
    C.guardar("config.json", dict(blender_datos=str(datos)))


# ------------------------------------------------------------------ Python
def pip(*p):
    """Solo paquetes ya armados (wheels): instalarlos no ejecuta código. Con -I, Python no carga nada suelto de la carpeta actual."""
    subprocess.run([str(C.python_venv()), "-I", "-m", "pip", "install", "-q", "--disable-pip-version-check", "--only-binary=:all:", *p], check=True, env=C.entorno())


def tiene(m):
    p = C.python_venv()
    return p.exists() and subprocess.run([str(p), "-I", "-c", f"import {m}"], capture_output=True, env=C.entorno()).returncode == 0


def estado():
    c = C.config()
    b = buscar_blender()
    d, ok = "", False
    if b:
        for x in ([c["blender_datos"]] if c.get("blender_datos") else [None, C.CASA / "blender_datos"]):
            if x is None or Path(x).exists():
                d, ok = sonda(b, x)
                if ok:
                    C.guardar("config.json", dict(blender=b, blender_datos=str(x) if x else ""))
                    break
    v, t = c.get("voz"), c.get("transcripcion")
    L = [("Python de la skill", tiene("numpy, PIL, imageio_ffmpeg"), "~80 MB"), (f"Blender {MINIMO[0]}.{MINIMO[1]} o más nuevo", bool(b), "~400 MB"), ("MPFB (personas de MakeHuman)", bool(d), "46 MB"), ("Ropa, pelos y pieles de MakeHuman", ok, "281 MB")]
    if v == "piper":
        L.append(("Voz gratis (Piper)", tiene("piper"), "~60 MB + la voz"))
    if t == "whisper":
        L.append(("Transcripción gratis (Whisper)", tiene("faster_whisper"), "~150 MB + 500 MB del modelo"))
    return L, dict(voz=v, transcripcion=t, blender=b)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--instalar", action="store_true")
    a.add_argument("--voz", choices=("piper", "elevenlabs", "archivo"))
    a.add_argument("--transcripcion", choices=("whisper", "assemblyai"))
    a.add_argument("--clave", choices=tuple(C.VARIABLE))
    a.add_argument("--blender")
    o = a.parse_args()
    if o.clave:
        if not sys.stdin.isatty():
            raise SystemExit("La clave la escribe la persona en su propia terminal (acá no se puede leer sin mostrarla).")
        k = getpass.getpass(f"Pegá tu clave de {o.clave} y apretá Enter (no se va a ver): ").strip()
        if k:
            C.guardar("claves.json", {o.clave: k})
            print(f"Guardada en {C.CASA / 'claves.json'}. No sale de esta computadora salvo para hablar con {o.clave}.")
        return
    if o.blender:
        v = version_blender(o.blender)
        if not v or v < MINIMO:
            raise SystemExit(f"Hace falta Blender {MINIMO[0]}.{MINIMO[1]} o más nuevo (ese es {v})")
        C.guardar("config.json", dict(blender=str(Path(o.blender).resolve())))
    for k in ("voz", "transcripcion"):
        if getattr(o, k):
            C.guardar("config.json", {k: getattr(o, k)})
    if o.instalar:
        if sys.version_info < (3, 10):
            raise SystemExit("Hace falta Python 3.10 o más nuevo")
        if not C.python_venv().exists():
            print("Creando el entorno de Python…", flush=True)
            subprocess.run([sys.executable, "-I", "-m", "venv", str(C.VENV)], check=True, env=C.entorno())
        c = C.config()
        q = [p for p in PAQUETES if not tiene({"pillow": "PIL", "imageio-ffmpeg": "imageio_ffmpeg"}.get(p, p))]
        q += [p for k, d in LOCAL.items() for p in d.get(c.get(k), []) if not tiene({"piper-tts<2": "piper", "faster-whisper<2": "faster_whisper"}[p])]
        if q:
            print("Instalando", ", ".join(q), "…", flush=True)
            pip(*q)
        b = buscar_blender()
        if not b:
            print("Descargando Blender…", flush=True)
            b = instalar_blender()
        C.guardar("config.json", dict(blender=b))
        if not sonda(b)[1]:
            print("Instalando MPFB y los recursos de MakeHuman…", flush=True)
            instalar_mpfb(b)
        else:
            C.guardar("config.json", dict(blender_datos=""))
    L, c = estado()
    print("\n3d-humans ·", C.CASA)
    for n, ok, peso in L:
        print(f"  {'[ok]   ' if ok else '[FALTA]'} {n}" + ("" if ok else f"  ({peso})"))
    print(f"  voz: {c['voz'] or 'SIN ELEGIR'} · transcripción: {c['transcripcion'] or 'SIN ELEGIR'}")
    for k, s in (("voz", "elevenlabs"), ("transcripcion", "assemblyai")):
        if c[k] == s:
            print(f"  clave de {s}: {'cargada' if C.clave(s) else 'FALTA (la carga la persona: configurar.py --clave ' + s + ')'}")
    falta = [n for n, ok, _ in L if not ok]
    print("\nTODO LISTO" if not falta and c["voz"] and c["transcripcion"] else "\nFALTA CONFIGURAR")


if __name__ == "__main__":
    main()
