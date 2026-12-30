"""Rueda el proyecto en Blender. Lo llama scripts/hacer.py:
    blender -b --factory-startup -P rodar.py -- <proyecto> [modo=hoja|borrador|final|fotos|revisar] [tomas=1,3-5] [pct=100] [muestras=48] [cada=1]"""
import ast
import hashlib
import json
import math
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector

AR = sys.argv[sys.argv.index("--") + 1:]
OP = dict(a.split("=", 1) for a in AR[1:])
MODO = OP.get("modo", "hoja")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

import ambientes as AM
import camara as CA
import cara as C
import cuerpo as CU
import direccion as DI
import elenco as EL
import gestos as GE
import humano as H
import kit as K
import labios
import objetos as O
import proyecto as PR
from base import FPS


# ------------------------------------------------------------------ todo lo que hay en escena
class Escena:
    def __init__(s, p):
        s.p, s.palabras, s.gente, s.ambientes, s._cosas = p, p.palabras, {}, {}, {}
        n = max(30, round(p.duracion * FPS) + 60)
        s.vis = labios.visemas(p.palabras, n) if p.palabras else np.zeros((n, 3))
        v = p.sal / "voz.wav"
        s.env = labios.fuerza(v, n) if v.exists() else np.zeros(n)

    def preparar(s, tomas):
        """Crea solo la gente y los ambientes que usan estas tomas."""
        nom = [k for k in s.p.elenco if any(k in q.get("actores", {}) for q in tomas)]
        for k in nom:
            t = time.time()
            r = s.p.elenco[k]
            if isinstance(r, str) and r not in EL.ELENCO:
                raise SystemExit(f"ELENCO: no existe '{r}'. Hay: {', '.join(EL.ELENCO)}")
            h = H.Humano(k, EL.ELENCO[r] if isinstance(r, str) else r)
            c = C.Cara(h)
            s.gente[k] = dict(h=h, cara=c, actor=CU.Actor(h))
            h.ver(False)
            print("PERSONA", k, round(time.time() - t, 1), "s", flush=True)
        s.gente.update({k: None for k in s.p.elenco if k not in s.gente})
        us = {q.get("ambiente") or next(iter(s.p.ambientes), None) for q in tomas}
        for k, v in s.p.ambientes.items():
            if k in us:
                v = dict(tipo=v) if isinstance(v, str) else dict(v)
                s.ambientes[k] = AM.armar(k, v.pop("tipo", k), **v)

    def cosa(s, clave, que, op=None):
        """Objeto (se crea una vez). Para el teléfono, op puede ser el nombre de una pantalla."""
        if que == "telefono" and isinstance(op, str):
            f = s.p.sal / "pantallas" / (op + ".png")
            if not f.exists() and MODO != "fotos":
                f = s.p.dir / op
            op = dict(pantalla=str(f)) if f.exists() else {}
        op = op or {}
        k = f"{clave}_{que}_{sorted(op.items())}"
        if k not in s._cosas:
            s._cosas[k] = O.crear(clave + "_" + que, que, **op)
            O.ver(s._cosas[k], False)
        return s._cosas[k]


def motor(e, muestras, pct, tam):
    R = e.render
    R.engine = "BLENDER_EEVEE"
    R.image_settings.file_format, R.image_settings.color_mode, R.fps = "PNG", "RGB", FPS
    R.resolution_x, R.resolution_y, R.resolution_percentage, R.filter_size = *tam, pct, 1.2
    e.view_settings.view_transform = "AgX"
    v = e.eevee
    v.taa_render_samples = muestras
    v.use_raytracing, v.ray_tracing_options.resolution_scale = True, "2"
    v.use_fast_gi, v.fast_gi_method, v.fast_gi_distance = True, "GLOBAL_ILLUMINATION", 0
    v.shadow_ray_count, v.shadow_step_count, v.shadow_pool_size = 2, 6, "1024"


def elegidas(tomas):
    if "tomas" not in OP:
        return tomas
    S = set()
    for x in OP["tomas"].split(","):
        a, _, b = x.partition("-")
        S |= set(range(int(a), int(b or a) + 1))
    return [q for q in tomas if q["i"] in S]


def huellas(p, tomas, *extra):
    """Un código por toma que cambia si cambia algo de lo que se ve en ella: así, al repetir el final, se rehace solo eso."""
    t = (p.dir / "guion.py").read_text(encoding="utf8")
    propio = [ast.get_source_segment(t, q) for q in ast.parse(t).body if isinstance(q, ast.FunctionDef)]      # objetos, gestos y ambientes del guion
    R = {}
    for q in tomas:
        de = {k: v for k, v in p.elenco.items() if k in q.get("actores", {})}
        pal = [w for w in p.palabras if w[2] > q["f0"] / FPS - 1 and w[1] < q["f1"] / FPS + 1]
        am = p.ambientes.get(q["ambiente"]) if isinstance(q.get("ambiente"), str) else None
        tel = [p.pantallas, p.fotos, p.g.get("MARCA")] if "telefono" in repr(q) or "MARCA" in p.g else 0
        R[q["i"]] = hashlib.md5(repr((q, de, am, pal, tel, propio, p.formato, extra)).encode()).hexdigest()
    return R


# ------------------------------------------------------------------ revisión de cada toma
def tapado(e, dg, de, a, ignora=()):
    """Qué hay entre la cámara y un punto: (nombre del objeto, dónde) o None."""
    d = a - de
    L, d = d.length, d.normalized()
    o, falta = de + d * .02, L - .09
    for _ in range(12):
        ok, p, n, i, ob, _m = e.ray_cast(dg, o, d, distance=max(.001, falta - (o - de).length))
        if not ok:
            return None
        m = ob.active_material if ob else None
        pasa = (m and m.use_backface_culling and n.dot(d) > 0) or (m and m.surface_render_method == "BLENDED") or not ob.visible_camera
        if not pasa and ob.name not in ignora:
            return ob.name, p.copy()
        o = p + d * .004
    return None


def despejar(e, T):
    """Como en un decorado: si una pared o una puerta tapa la cara, la cámara la atraviesa; si tapa alguien que no es de la toma, no se lo ve."""
    cam = T.cam
    if cam["spec"].get("plano") == "pantalla" or cam["spec"].get("tapado"):
        return
    duenio = {o.name: n for n in T.actores for o in T.esc.gente[n]["h"].todo()}
    for i in (0, T.n // 2, T.n - 1):
        for vuelta in range(5):
            colocar(e, T, i)
            dg = bpy.context.evaluated_depsgraph_get()
            q, t = cam["giro"][i], T.t0 + i / FPS
            hondo = lambda p: (q.inverted() @ (Vector(p) - Vector(cam["pos"][i]))).z * -1
            G = [n for n in dict.fromkeys(cam["gente"])]
            if not G:
                break
            cerca = min(hondo(T.punto(n + ".nariz")(t)) for n in G)
            hecho = False
            for n in G:
                yo = {o.name for o in T.esc.gente[n]["h"].todo()} | {o.name for x in T.lleva.get(n, []) for o in x[1].children}
                d = q @ Vector((0, 0, -1))
                r = tapado(e, dg, Vector(cam["pos"][i]) + d * cam["corta"], T.punto(n + ".nariz")(t), yo)
                if not r:
                    continue
                o = duenio.get(r[0])
                if o and o not in G and o != cam["spec"].get("de"):
                    cam["sin"].add(o)
                    hecho = True
                elif not o and cam["corta"] < hondo(r[1]) + .02 < cerca - .30 and cam["spec"].get("tam", 0) < 2:
                    cam["corta"] = hondo(r[1]) + .02
                    hecho = True
            if not hecho:
                break
            _v["toma"] = None


def revisar(e, T):
    L = T.avisos()
    cam = T.cam
    for i in {0, T.n // 2, T.n - 1}:
        colocar(e, T, i)
        dg = bpy.context.evaluated_depsgraph_get()
        po = Vector(cam["pos"][i])
        for n in dict.fromkeys(cam["gente"]):
            if cam["spec"].get("plano") == "pantalla":
                continue
            t = T.t0 + i / FPS
            v = CA.ver_punto(cam, i, T.punto(n + ".cara")(t))
            cu = f"cuadro {i + 1} de {T.n}"
            if v is None or not (.03 < v[0] < .97 and .02 < v[1] < .97):
                L.append(f"{n}: la cara queda fuera de cuadro ({cu})")
                continue
            if .555 < v[1] < .645 and cam["spec"].get("plano") not in ("detalle",):
                L.append(f"{n}: el subtítulo le tapa la cara ({cu}); probar ojos_en o corre")
            for m in CA.senas(T, n, t):
                w = CA.ver_punto(cam, i, m)
                if w is None or not (.06 < w[0] < .94 and .05 < w[1] < .97):
                    L.append(f"{n}: la mano que hace el gesto queda fuera de cuadro ({cu})")
            yo = {o.name for o in T.esc.gente[n]["h"].todo()} | {o.name for q in T.lleva.get(n, []) for o in q[1].children}
            q = tapado(e, dg, po + cam["giro"][i] @ Vector((0, 0, -cam["corta"])), T.punto(n + ".nariz")(t), yo)
            if q and cam["spec"].get("tapado") is not True:
                L.append(f"{n}: hay algo delante de la cara: {q[0]} ({cu})")
    return list(dict.fromkeys(L))


# ------------------------------------------------------------------ poner la toma en escena
_v = dict(toma=None)


def montar(e, T):
    """Prende lo que se ve en esta toma y apaga el resto."""
    for a in T.esc.ambientes.values():
        a.ver(a is T.amb)
    for k, g in T.esc.gente.items():
        if g:
            g["h"].ver(k in T.actores)
            if k not in T.actores:
                for o, _ in g["cara"].faros:
                    o.hide_render = True
    for o in T.esc._cosas.values():
        O.ver(o, False)
    for n in T.actores:                                         # los que tapaban: siguen dando sombra, pero no se ven
        for o in T.esc.gente[n]["h"].todo():
            o.visible_camera = n not in T.cam["sin"]
    fr = T.amb.partes
    if "frazada" in fr:                                         # la manta tiene bulto solo si hay alguien acostado (y frazada no es False)
        ac = [n for n in T.actores if T.extras[n].get("pose") == "acostado" and T.actores[n].get("pose", "acostado") == "acostado"]
        m = T.q.get("frazada", True)
        fr["frazada"].hide_render = fr["frazada"].hide_viewport = not (ac and m)
        fr["frazada_lisa"].hide_render = fr["frazada_lisa"].hide_viewport = bool(ac) or not m
    T.puestas = []
    for k, o in T.cosas.items():
        v = T.esc.cosa(k, o["que"], o.get("op"))
        p, g = T.sitio(o)
        v.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(g), 4, "Z") @ Matrix.Rotation(math.radians(o.get("inclina", 0)), 4, "X") @ Matrix.Scale(o.get("escala", 1.), 4)
        O.ver(v, True)
    for n in T.actores:
        for l, v, _ in T.lleva.get(n, []):
            O.ver(v, True)


def colocar(e, T, i):
    if _v["toma"] is not T:
        montar(e, T)
        _v["toma"] = T
    for n, r in T.R.items():
        g = T.esc.gente[n]
        g["actor"].poner(r, i)
        g["cara"].poner(r["cara"][i])
        for l, v, Hm in T.lleva.get(n, []):
            v.matrix_world = O.donde(g["actor"], r, l, v, Hm, i)
    CA.poner(_v["cam"], _v["luz"], T.cam, i)
    bpy.context.view_layer.update()


def camara_nueva(e):
    c = bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
    e.collection.objects.link(c)
    e.camera = c
    c.data.sensor_fit, c.data.sensor_height, c.data.clip_start, c.data.clip_end = "VERTICAL", CA.SENSOR, .02, 400
    l = bpy.data.objects.new("relleno", bpy.data.lights.new("relleno", "AREA"))
    l.data.use_shadow, l.visible_camera = False, False
    e.collection.objects.link(l)
    _v.update(cam=c, luz=l)


def rodar(e, ruta):
    e.render.filepath = str(ruta)
    bpy.ops.render.render(write_still=True)


def main():
    p = PR.Proyecto(AR[0], vestir=EL.vestir, ambiente_nuevo=AM.ambiente_nuevo, objeto_nuevo=O.objeto_nuevo, gesto=GE.gesto, g=GE.g, K=K)
    e = bpy.context.scene
    s = Escena(p)
    camara_nueva(e)
    if MODO == "fotos":                                         # las fotos que se ven en los teléfonos
        (p.sal / "fotos").mkdir(exist_ok=True)
        L = [dict(q, i=k, f0=0, n=8) for k, q in p.fotos.items() if isinstance(q, dict) and "actores" in q]
        s.preparar(L)
        motor(e, int(OP.get("muestras", 32)), 100, (540, 1140))
        for q in L:
            T = DI.Toma(s, q).actuar()
            despejar(e, T)
            colocar(e, T, 4)
            rodar(e, p.sal / "fotos" / (q["i"] + ".png"))
            print("FOTO", q["i"], flush=True)
        print("LISTO fotos", flush=True)
        return
    todas = PR.armar_tomas(p)
    L = elegidas(todas)
    pct, mu = {"hoja": (30, 10), "revisar": (30, 1), "borrador": (40, 12), "final": (100, 48)}[MODO]
    motor(e, int(OP.get("muestras", mu)), int(OP.get("pct", pct)), p.formato)
    dest = p.sal / {"hoja": "hoja", "revisar": "hoja", "borrador": "cuadros_borrador", "final": "cuadros"}[MODO]
    dest.mkdir(exist_ok=True)
    if MODO == "final":                                         # lo que no cambió no se vuelve a hacer; si se cortó, sigue donde estaba
        fh, hue = dest / "huellas.json", huellas(p, todas, OP.get("muestras", mu), OP.get("pct", pct))
        vie = json.loads(fh.read_text(encoding="utf8")) if fh.exists() else {}
        L = [q for q in L if "tomas" in OP or vie.get(str(q["i"])) != hue[q["i"]] or any(not (dest / f"f{k:05d}.png").exists() for k in range(q["f0"], q["f1"]))]
        for q in L:
            if "tomas" in OP or vie.get(str(q["i"])) != hue[q["i"]]:
                for k in range(q["f0"], q["f1"]):
                    (dest / f"f{k:05d}.png").unlink(missing_ok=True)
        ya = sorted((f for f in dest.glob("f*.png")), key=lambda f: f.stat().st_mtime)
        if ya and "tomas" not in OP and any(vie.get(str(q["i"])) == hue[q["i"]] for q in L):      # se había cortado: el último cuadro pudo quedar por la mitad
            ya[-1].unlink()
            L += [q for q in todas if q not in L and q["f0"] <= int(ya[-1].stem[1:]) < q["f1"]]
        fh.write_text(json.dumps({**vie, **{str(q["i"]): hue[q["i"]] for q in L}}), encoding="utf8")
        print("TOMAS A HACER", ", ".join(str(q["i"]) for q in L) or "ninguna: no cambió nada", flush=True)
    s.preparar(L)
    cada = int(OP.get("cada", 1))
    inf, t0, hechos = {}, time.time(), 0
    total = sum(len(range(0, q["n"], cada)) for q in L)
    for q in L:
        T = DI.Toma(s, q).actuar()
        despejar(e, T)
        if MODO in ("hoja", "revisar"):
            inf[q["i"]] = dict(desde=q["f0"], cuadros=q["n"], avisos=revisar(e, T), camara=[[round(float(v), 2) for v in T.cam["pos"][T.n // 2]], round(T.cam["D"], 2)])
            for a in inf[q["i"]]["avisos"]:
                print(f"AVISO toma {q['i']}: {a}", flush=True)
            FS = [0, T.n // 2, T.n - 1] if MODO == "hoja" else []
            for k, i in enumerate(FS):
                colocar(e, T, i)
                rodar(e, dest / f"t{q['i']:03d}_{'abc'[k]}.png")
            print("TOMA", q["i"], flush=True)
            continue
        for i in range(0, T.n, cada):
            f = dest / f"f{q['f0'] + i:05d}.png"
            hechos += 1
            if f.exists() and MODO == "final":
                continue
            colocar(e, T, i)
            rodar(e, f)
            if hechos % 20 == 0:
                v = (time.time() - t0) / hechos
                print(f"CUADRO {hechos} de {total} · {v:.1f} s por cuadro · faltan {v * (total - hechos) / 60:.0f} min", flush=True)
    if inf:
        f = p.sal / "revision.json"
        v = json.loads(f.read_text(encoding="utf8")) if f.exists() and "tomas" in OP else {}
        v.update({str(k): x for k, x in inf.items()})
        f.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf8")
    print("LISTO", MODO, round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
