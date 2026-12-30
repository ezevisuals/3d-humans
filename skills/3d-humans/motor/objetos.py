"""Cosas que se llevan en la mano o se apoyan. Cada función arma el objeto alrededor del origen y devuelve cómo se agarra.

    o = crear("taza")   ->  Vacío de Blender con todo adentro (o["agarre"] dice cómo va en la mano)
Agarres: "puño" (el eje z cruza la palma), "telefono" y "hoja" (apoyado en las yemas), "dos" (de frente, entre las dos manos), "rueda" (parado en el piso, al lado de la mano).
Marco del puño: x = hacia los dedos, y = hacia afuera de la palma, z = hacia el pulgar.   Uno nuevo en guion.py: @objeto_nuevo def mi_cosa(): …"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import base
import kit as K

COSAS = {}


def objeto_nuevo(f):
    COSAS[f.__name__] = f
    return f


def crear(nombre, que, **op):
    if que not in COSAS:
        raise SystemExit(f"No existe el objeto '{que}'. Hay: {', '.join(sorted(COSAS))}")
    with K.ambiente("obj_" + nombre) as c:
        r = COSAS[que](**op) or {}
    v = bpy.data.objects.new(nombre, None)
    bpy.context.scene.collection.objects.link(v)
    for o in list(c.objects):
        o.parent = v
    v["que"], v["agarre"] = que, r.get("agarre", "puño")
    v["corre"] = r.get("corre", (0., 0., 0.))
    bpy.context.view_layer.update()
    P = [v.matrix_world.inverted() @ o.matrix_world @ Vector(q) for o in c.objects for q in o.bound_box] or [Vector()]
    v["ancho"], v["alto"] = max(p.x for p in P) - min(p.x for p in P), max(p.z for p in P)
    return v


def ver(v, si):
    for o in (v, *v.children):
        o.hide_render = o.hide_viewport = not si


@objeto_nuevo
def telefono(pantalla=None, brillo=1.05):
    """x = ancho, y = alto, z = hacia donde mira la pantalla. pantalla = ruta de una imagen (9:19) o None (apagado)."""
    ne, le = K.mat("tel", "#1b1c20", .34, .2, .5), K.mat("lente", "#8a93a5", .12, .7)
    K.caja(-.038, .038, -.076, .076, -.0075, .0045, ne, .0022)
    for y in (.058, .040):
        K.tubo((-.022, y, -.0105), (-.022, y, -.007), .0072, le, 20)
    m = base.con_imagen("pantalla_tel", pantalla, brillo) if pantalla else K.mat("tel_v", "#0a0a0d", .08, brillo=.8)
    x, y = .0350, .0735
    o = K.objeto("pantalla_tel", [(-x, -y, .0048), (x, -y, .0048), (x, y, .0048), (-x, y, .0048)], [(0, 1, 2, 3)], m, False)
    u = o.data.uv_layers.new(name="UVMap")
    u.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    return dict(agarre="telefono")


@objeto_nuevo
def despertador(hora="3:00", color="#c0261f"):
    """Mira a -y, apoyado en z = 0."""
    ro, me, ne = K.mat("reloj", color, .35, .1, .5), K.mat("cromo", "#d9dce0", .15, .9), K.mat("aguja", "#141416", .5)
    q = dict(z=.075)
    for r, a, b, m in ((.062, -.022, .025, ro), (.054, -.0235, -.0215, K.mat("cuadrante", "#efece2", .6))):
        K.tubo((0, a, .075), (0, b, .075), r, m, 48)
    h, mi = (int(v) for v in hora.split(":"))
    for i in range(12):
        a = math.radians(30 * i)
        w, l0 = (.0032, .036) if i % 3 == 0 else (.0017, .042)
        d, n = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
        c = Vector((0, -.0245, .075))
        K.plano([c + d * l0 - n * w, c + d * l0 + n * w, c + d * .050 + n * w, c + d * .050 - n * w], ne)
    for g, l, w, m, y in ((30 * (h % 12) + mi / 2, .030, .0034, ne, -.0255), (6 * mi, .043, .0024, ne, -.0265)):
        a = math.radians(g)
        d, n, c = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a))), Vector((0, y, .075))
        K.plano([c - d * .008 - n * w, c - d * .008 + n * w, c + d * l + n * w * .6, c + d * l - n * w * .6], m)
    K.tubo((0, -.028, .075), (0, -.024, .075), .005, ne, 20)
    for s in (-1, 1):
        K.esfera(s * .036, 0, .148, .026, me, .75)
        K.tubo((s * .034, 0, .125), (s * .036, 0, .145), .004, me, 8)
        K.tubo((s * .034, 0, .026), (s * .050, 0, 0), .006, ro, 10)
    return {}


@objeto_nuevo
def taza(color="#c0453a"):
    K.torno([(.036, 0), (.041, .004), (.042, .092), (.037, .092), (.035, .012)], K.mat("loza_" + color, color, .3), lados=32)
    K.torno([(.0365, .078), (.001, .0785)], K.mat("cafe", "#3a2114", .2), lados=24)
    for i in range(7):
        a, b = (math.pi * (k / 7) - math.pi / 2 for k in (i, i + 1))
        K.tubo((.042 + .024 * math.cos(a), 0, .046 + .028 * math.sin(a)), (.042 + .024 * math.cos(b), 0, .046 + .028 * math.sin(b)), .005, K.mat("loza_" + color, color, .3), 8)
    return dict(corre=(0, 0, -.045))


@objeto_nuevo
def copa(vino="#6d0f1e"):
    K.torno([(.034, 0), (.005, .006), (.005, .085), (.030, .105), (.040, .145), (.035, .185)], K.velo("copa", "#eaf1f8", .35, .9), lados=28)
    K.torno([(.006, .092), (.029, .107), (.038, .135), (.001, .135)], K.mat("vino", vino, .1, brillo=.6), lados=24)
    return dict(corre=(0, 0, -.06))


@objeto_nuevo
def papel(texto=None, ancho=.21, alto=.297):
    """Hoja con renglones (contrato, cuenta, examen) y un título grande si se le pasa texto. z = cara escrita."""
    m, t = K.mat("papel", "#ece9e2", .9), K.mat("tinta", "#4a4d55", .9)
    K.caja(-ancho / 2, ancho / 2, -alto / 2, alto / 2, -.001, 0, m)
    if texto:                                                   # un título grande y pocos renglones
        o = _letras(texto, .11, t)
        k = min(1., (ancho - .04) / max(.01, o.dimensions.x))
        o.scale, o.location = (k, k, 1), (0, alto * .16, .0006)
    rg = np.random.default_rng(2)
    for i in range(13):
        if texto and i < 8:
            continue
        y = alto / 2 - .045 - i * .0175
        if i in (1, 7):
            continue
        K.caja(-ancho / 2 + .022, -ancho / 2 + .022 + (ancho - .044) * (.55 if i == 0 else rg.uniform(.7, 1)), y, y + (.007 if i == 0 else .0035), 0, .0004, t)
    return dict(agarre="hoja")


@objeto_nuevo
def ramo(color="#c93a4e"):
    rg = np.random.default_rng(3)
    K.torno([(.018, 0), (.022, .10), (.075, .22), (.070, .22), (.015, .10)], K.mat("envoltorio", "#e7dcc6", .8), lados=14)
    fl, ho = K.mat("flor_" + color, color, .7, grano=.08), K.mat("hojas", "#5d7a4e", .8)
    for i in range(16):
        a, r = rg.uniform(0, 6.28), .068 * math.sqrt(rg.random())
        K.esfera(r * math.cos(a), r * math.sin(a), .245 + .03 * rg.random() - r * .3, .024, fl if i % 5 else ho, .85)
    return dict(corre=(0, 0, -.05))


@objeto_nuevo
def caja_carton(an=.36, fo=.28, al=.24):
    K.caja(-an / 2, an / 2, -fo / 2, fo / 2, 0, al, K.mat("carton", "#b08e63", .85, grano=.05), .004)
    K.caja(-.025, .025, -fo / 2 - .001, fo / 2 + .001, al - .001, al + .001, K.mat("cinta", "#d6c39a", .4))
    return dict(agarre="dos")


@objeto_nuevo
def regalo(color="#2f6fb0", cinta="#e8c14c", lado=.22):
    m, c = K.mat("papel_" + color, color, .5), K.mat("cinta_" + cinta, cinta, .35)
    a = lado / 2
    K.caja(-a, a, -a, a, 0, lado, m, .004)
    K.caja(-.018, .018, -a - .002, a + .002, -.001, lado + .002, c)
    K.caja(-a - .002, a + .002, -.018, .018, -.001, lado + .002, c)
    for s in (-1, 1):
        K.esfera(s * .035, 0, lado + .02, .034, c, .5)
    return dict(agarre="dos")


@objeto_nuevo
def valija(color="#8b3a34"):
    m = K.mat("valija_" + color, color, .5)
    K.caja(-.22, .22, -.12, .12, .05, .66, m, .03)
    for i in range(5):
        K.caja(-.18 + i * .08, -.14 + i * .08, -.126, .126, .09, .62, m, .006)
    for s in (-1, 1):
        K.tubo((s * .12, .06, .64), (s * .12, .06, 1.0), .008, K.mat("cromo", "#d9dce0", .15, .9), 8)
        K.tubo((s * .17, 0, 0), (s * .17, 0, .05), .02, K.mat("aguja", "#141416", .5), 12)
    K.tubo((-.12, .06, 1.0), (.12, .06, 1.0), .012, K.mat("aguja", "#141416", .5), 10)
    return dict(agarre="rueda", corre=(0, -.06, 0))


@objeto_nuevo
def libro(color="#2f5d8c"):
    K.caja(-.075, .075, -.11, .11, 0, .028, K.mat("tapa_" + color, color, .6), .002)
    K.caja(-.071, .078, -.106, .106, .003, .025, K.mat("papel", "#ece9e2", .9))
    return dict(agarre="hoja")


@objeto_nuevo
def dinero(n=8):
    for i in range(n):
        a = math.radians((i - n / 2) * 2.4)
        with K.en(0, 0, math.degrees(a), i * .0008):
            K.caja(-.078, .078, -.033, .033, 0, .0006, K.mat("billete", "#7fa37c" if i % 2 else "#8db089", .85, grano=.06, escala=60.))
            K.caja(-.018, .018, -.018, .018, .0006, .0009, K.mat("billete_c", "#5f8560", .85))
    return dict(agarre="hoja")


@objeto_nuevo
def caca_pixel(lado=.30):
    """La montañita de cubos marrones de la referencia (en estos videos lo asqueroso se muestra pixelado)."""
    rg = np.random.default_rng(1)
    n = 9
    q = lado / n
    M = [K.mat(f"px{i}", c, .7) for i, c in enumerate(("#6b3f1c", "#8a5423", "#a5682c", "#593213"))]
    for k in range(n):
        r = (n / 2) * (1 - k / n) ** .8
        for i in range(n):
            for j in range(n):
                x, y = i - (n - 1) / 2 + .6 * math.sin(k), j - (n - 1) / 2
                if math.hypot(x, y) < r - .2 * rg.random():
                    K.caja(x * q, (x + 1) * q, y * q, (y + 1) * q, k * q, (k + 1) * q, M[rg.integers(4)])
    return {}


@objeto_nuevo
def cartel(texto="PASO 1", color="#f2c230", tinta="#1b1b1d", alto=.16):
    """Cartel con texto (de pie, mira a -y)."""
    o = _letras(texto, alto, K.mat("tinta_" + tinta, tinta, .6), .004)
    an, al = o.dimensions.x / 2 + alto * .6, alto * 1.1
    o.location, o.rotation_euler = (0, -.014, al), (math.pi / 2, 0, 0)
    K.caja(-an, an, -.01, .01, 0, 2 * al, K.mat("cartel_" + color, color, .6), .006)
    return dict(agarre="dos")


def _letras(texto, alto, m, grueso=.0004):
    """Texto en 3D con la letra de los subtítulos, acostado en el plano xy."""
    c = bpy.data.curves.new("texto", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude = texto, alto, "CENTER", "CENTER", grueso
    c.font = bpy.data.fonts.load(str(Path(__file__).resolve().parent.parent / "fuentes" / "Poppins-ExtraBold.ttf"), check_existing=True)
    c.materials.append(m)
    o = bpy.data.objects.new("texto", c)
    K._e["col"].objects.link(o)
    bpy.context.view_layer.update()
    return o


# ------------------------------------------------------------------ cómo va en la mano
def donde(a, r, l, v, H, i):
    """Matriz del objeto en el cuadro i de una actuación (r = lo que devolvió actuar)."""
    if H is not None:
        return Matrix(r[l][i]) @ H
    ma = [Matrix(r[k][i]) @ (a.r["hand_" + k].inverted() @ ((a.r["hand_" + k].translation + a.r["middle_01_" + k].translation) / 2)) for k in ("lr" if l == "dos" else l)]
    T = r["torso"][i]
    if l == "dos":                                              # derecho, delante del pecho, a mitad de camino entre las manos
        p = T.inverted() @ (sum(ma, Vector()) / 2)
        return T @ Matrix.Translation(p - Vector((0, 0, v["alto"] / 2)))
    f = T.to_3x3() @ Vector((0, -1, 0))
    return Matrix.Translation((ma[0].x, ma[0].y, 0)) @ Matrix.Rotation(math.atan2(f.x, -f.y), 4, "Z") @ Matrix.Translation(Vector(v["corre"]))


def en_mano(a, l, v, cierre):
    """Matriz del objeto respecto del hueso de la mano, para la persona a. cierre = los dedos con los que lo sostiene."""
    mu, F = a.base_mano(l)
    H = a.r["hand_" + l].inverted()
    que = v["agarre"]
    if que in ("dos", "rueda"):
        return None                                             # ver donde()
    if que in ("telefono", "hoja"):                             # apoyado en las yemas: el plano sale de dónde quedan las puntas
        P = [a.punta(l, d, cierre) for d in ("index", "middle", "ring")]
        pu = sum(P, Vector()) / 3
        nu = Vector((a.lm, a.gp, 0))
        i = math.atan2(pu.y + .004 - nu.y, pu.x - nu.x)
        ej, no = Vector((math.cos(i), math.sin(i), 0)), Vector((-math.sin(i), math.cos(i), 0))
        c = nu + ej * .024 + no * (.0175 if que == "telefono" else .010) + Vector((0, 0, P[1].z + (.012 if l == "r" else -.012)))
        X = ej.cross(no)
        R = F @ Matrix((X, ej, no)).transposed()
        return H @ (Matrix.Translation(mu + F @ c) @ R.to_4x4())
    # en el puño: el eje z del objeto cruza la palma, hacia el lado del pulgar
    s = 1 if l == "r" else -1
    ce = Vector((a.lm * .92, a.gp + .026, 0))
    z = Vector((-.12, 0, s)).normalized()                       # hacia el pulgar
    x = Vector((1, 0, 0))
    y = z.cross(x).normalized()
    x = y.cross(z)
    R = F @ Matrix((x, y, z)).transposed()
    return H @ (Matrix.Translation(mu + F @ ce) @ R.to_4x4() @ Matrix.Translation(Vector(v["corre"])))
