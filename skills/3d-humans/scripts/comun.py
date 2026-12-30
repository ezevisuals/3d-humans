"""Lo que comparten todos los scripts: dónde está cada programa, la configuración y las claves de quien usa la skill.

Nada personal vive en la carpeta de la skill. Todo queda en la carpeta del usuario:  ~/.3d-humans/
    config.json   programas y preferencias (sin secretos)
    claves.json   claves de AssemblyAI / ElevenLabs, si las usa (también sirven las variables ASSEMBLYAI_API_KEY y ELEVENLABS_API_KEY)
    venv/         Python con lo necesario · voces/ modelos de voz gratis · blender/ y blender_datos/ si los instaló configurar.py"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SKILL = Path(__file__).resolve().parent.parent
CASA = Path(os.environ.get("HUMANS3D_HOME") or Path.home() / ".3d-humans")
VENV = CASA / "venv"
sys.path.insert(0, str(SKILL / "motor"))
WIN = os.name == "nt"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    sys.stderr.reconfigure(encoding="utf8", errors="replace")


def _leer(n):
    f = CASA / n
    return json.loads(f.read_text(encoding="utf8")) if f.exists() else {}


def config():
    return _leer("config.json")


def guardar(n, cambios):
    CASA.mkdir(parents=True, exist_ok=True)
    f = CASA / n
    d = {**_leer(n), **cambios}
    if n == "claves.json":                                      # solo la puede leer el usuario, también si el archivo ya estaba
        f.touch(mode=0o600)
        f.chmod(0o600)
    f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf8")


VARIABLE = dict(assemblyai="ASSEMBLYAI_API_KEY", elevenlabs="ELEVENLABS_API_KEY")


def clave(servicio):
    """Clave de un servicio o None. Nunca se imprime."""
    return os.environ.get(VARIABLE[servicio]) or _leer("claves.json").get(servicio)


def entorno(**mas):
    """Variables para los programas de afuera (Blender, ffmpeg, pip…): las mismas, sin las claves."""
    return {**{k: v for k, v in os.environ.items() if k not in VARIABLE.values()}, **mas}


def programa(n):
    """Ruta de un programa instalado. Como shutil.which, pero nunca uno suelto en la carpeta actual: podría venir con un proyecto ajeno."""
    for d in os.environ.get("PATH", "").split(os.pathsep):
        d = Path(d.strip('"'))
        f = d / (n + ".exe" if WIN else n)
        if d.is_absolute() and d.resolve() != Path.cwd() and f.is_file() and os.access(f, os.X_OK):
            return str(f)
    return None


def pedir_clave(servicio):
    raise SystemExit(f"FALTA la clave de {servicio}. La carga la persona, en su propia terminal:\n    python \"{SKILL / 'scripts' / 'configurar.py'}\" --clave {servicio}")


def python_venv():
    return VENV / ("Scripts/python.exe" if WIN else "bin/python")


def en_venv():
    """Vuelve a lanzar el script con el Python de la skill."""
    p = python_venv()
    if not p.exists():
        raise SystemExit(f"FALTA la primera configuración. Correr: python \"{SKILL / 'scripts' / 'configurar.py'}\"")
    if Path(sys.prefix).resolve() != VENV.resolve():
        raise SystemExit(subprocess.run([str(p), "-X", "utf8", *sys.argv]).returncode)


def ffmpeg():
    f = config().get("ffmpeg") or programa("ffmpeg")
    if f and Path(f).exists():
        return str(f)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("FALTA ffmpeg: correr scripts/configurar.py")


def ff(*a, entra=None, sale=False):
    r = subprocess.run([ffmpeg(), "-y", "-v", "error", *map(str, a)], input=entra, stdout=subprocess.PIPE if sale else None, env=entorno())
    if r.returncode:
        raise SystemExit("ffmpeg falló")
    return r.stdout


MUESTRA = ("PERSONA", "TOMA", "AVISO", "CUADRO", "FOTO", "LISTO", "FALTA", "Error", "ELENCO")


def blender(*a, script=None):
    """Corre Blender sin ventana y muestra solo las líneas útiles. Devuelve el código de salida."""
    c = config()
    b = c.get("blender")
    if not b or not Path(b).exists():
        raise SystemExit("FALTA Blender: correr scripts/configurar.py")
    e = entorno(PYTHONDONTWRITEBYTECODE="1")
    if c.get("blender_datos"):
        e["BLENDER_USER_RESOURCES"] = c["blender_datos"]
    p = subprocess.Popen([b, "-b", "--factory-startup", *(["-P", str(script)] if script else []), *map(str, a)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=e)
    bien, cola = False, []
    for q in p.stdout:
        q = q.decode("utf8", "replace").rstrip()
        cola = (cola + [q])[-60:]
        bien = bien or q.startswith("LISTO")
        if q.startswith(MUESTRA):
            print(q, flush=True)
    p.wait()
    if not bien:                                                # algo falló: se muestra el error completo
        i = max((k for k, q in enumerate(cola) if q.startswith("Traceback")), default=len(cola) - 15)
        print("\n".join(q for q in cola[max(0, i):] if q and "OBJ import" not in q))
    return 0 if bien else 1
