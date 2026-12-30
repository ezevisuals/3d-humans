"""Piezas para armar ambientes. Medidas en metros; +z arriba. Todo lo que se crea va al ambiente que se está armando.

    with en(x, y, giro):  silla()        pone algo en un lugar (giro como el de las personas: 0 mira a -Y, 90 a +X, 180 a +Y, 270 a -X)
Las cajas y planos se juntan en una sola malla por material: se pueden usar miles."""
import contextlib
import functools
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import base
from base import lin

mat = functools.lru_cache(None)(base.material)
brilla = functools.lru_cache(None)(base.luminoso)
velo = functools.lru_cache(None)(base.velo)

_e = dict(col=None, M=Matrix(), lote={}, luces=0)


# ------------------------------------------------------------------ armado de un ambiente
@contextlib.contextmanager
def ambiente(nombre):
    """Todo lo que se cree adentro queda en una colección propia que se prende y se apaga."""
    c = bpy.data.collections.new("amb_" + nombre)
    bpy.context.scene.collection.children.link(c)
    viejo = dict(_e)
    _e.update(col=c, M=Matrix(), lote={})
    yield c
    for (m, bisel, sombra), (V, F) in _e["lote"].items():
        o = base.malla("piezas", V, F, m, False, c)
        o.visible_shadow = sombra
        if bisel:
            b = o.modifiers.new("bisel", "BEVEL")
            b.width, b.segments, b.limit_method = bisel, 2, "ANGLE"
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            o.modifiers.new("normales", "WEIGHTED_NORMAL")
    _e.update(viejo)


@contextlib.contextmanager
def en(x=0., y=0., giro=0., z=0.):
    M = _e["M"]
    _e["M"] = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    yield
    _e["M"] = M


def P(x, y, z=0.):
    return _e["M"] @ Vector((x, y, z))


def _suma(m, V, F, bisel=0., sombra=True):
    A, B = _e["lote"].setdefault((m, bisel, sombra), ([], []))
    n = len(A)
    A += [tuple(_e["M"] @ Vector(v)) for v in V]
    B += [tuple(i + n for i in f) for f in F]


def objeto(nombre, V, F, m, suaviza=True):
    """Pieza suelta (para lo que se mueve o necesita ser redondo)."""
    return base.malla(nombre, [_e["M"] @ Vector(v) for v in V], F, m, suaviza, _e["col"])


# ------------------------------------------------------------------ formas
def caja(x0, x1, y0, y1, z0, z1, m, bisel=0., sombra=True):
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    _suma(m, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], bisel, sombra)


def plano(pts, m, sombra=True):
    _suma(m, pts, [tuple(range(len(pts)))], 0., sombra)


def piso(x0, x1, y0, y1, m, z=0.):
    plano([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], m)


def techo(x0, x1, y0, y1, z, m):
    plano([(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], una_cara(m))


def una_cara(m):
    """La pared se ve solo desde adentro: la cámara puede quedar afuera del cuarto."""
    m.use_backface_culling = True
    return m


def pared(a, b, alto, m, huecos=(), z0=0.):
    """Pared de a hasta b (x, y); el cuarto queda a la izquierda de quien camina de a hacia b (recorrerlo en contra del reloj).
    huecos: [(desde, hasta, abajo, arriba)] en metros medidos desde a."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    d = (b - a) / L
    q = lambda u0, u1, h0, h1: u1 - u0 > 1e-4 and h1 - h0 > 1e-4 and plano([(*(a + d * u1), h0), (*(a + d * u0), h0), (*(a + d * u0), h1), (*(a + d * u1), h1)], una_cara(m))
    u = 0.
    for h in sorted(huecos):
        q(u, h[0], z0, alto)
        q(h[0], h[1], z0, h[2])
        q(h[0], h[1], h[3], alto)
        u = h[1]
    q(u, L, z0, alto)


def cuarto(x0, x1, y0, y1, alto, m, puertas=(), zocalo=None, techo_m=None):
    """Cuatro paredes. puertas: [(pared, desde, hasta, abajo, arriba)] con pared = "fondo" (+y), "frente" (-y), "izq" (-x) o "der" (+x).
    m: un material o un diccionario por pared. desde/hasta: coordenada x (fondo y frente) o y (izq y der)."""
    T = dict(frente=((x0, y0), (x1, y0), lambda a, b: (a - x0, b - x0)), der=((x1, y0), (x1, y1), lambda a, b: (a - y0, b - y0)),
             fondo=((x1, y1), (x0, y1), lambda a, b: (x1 - b, x1 - a)), izq=((x0, y1), (x0, y0), lambda a, b: (y1 - b, y1 - a)))
    for n, (a, b, f) in T.items():
        H = [(*f(p[1], p[2]), p[3], p[4]) for p in puertas if p[0] == n]
        pared(a, b, alto, m[n] if isinstance(m, dict) else m, H)
        if zocalo:                                              # el zócalo salta las puertas
            a_, b_ = Vector(a), Vector(b)
            L, d = (b_ - a_).length, (b_ - a_).normalized()
            no = Vector((-d.y, d.x)) * .014
            u = 0.
            for h in sorted(h for h in H if h[2] < .1) + [(L, L)]:
                if h[0] - u > .01:
                    p, q = a_ + d * u, a_ + d * h[0]
                    for z, w in ((0., .09),):
                        plano([(*(q + no), z), (*(p + no), z), (*(p + no), w), (*(q + no), w)], zocalo)
                        plano([(*(q + no), w), (*(p + no), w), (*p, w), (*q, w)], zocalo)
                u = h[1]
    if techo_m:
        techo(x0, x1, y0, y1, alto, techo_m)


def tubo(a, b, r, m, lados=12, nombre="tubo"):
    a, b = Vector(a), Vector(b)
    q = (b - a).to_track_quat("Z", "Y")
    A = [(math.cos(t) * r, math.sin(t) * r) for t in np.linspace(0, 2 * math.pi, lados + 1)[:-1]]
    V = [a + q @ Vector((x, y, 0)) for x, y in A] + [b + q @ Vector((x, y, 0)) for x, y in A]
    n = lados
    _suma(m, V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))])


def torno(perfil, m, x=0., y=0., z=0., lados=32, nombre="torno"):
    """Pieza redonda a partir de su perfil [(radio, alto), …] de abajo hacia arriba."""
    V, F = [], []
    for r, h in perfil:
        V += [(x + r * math.cos(t), y + r * math.sin(t), z + h) for t in np.linspace(0, 2 * math.pi, lados + 1)[:-1]]
    for k in range(len(perfil) - 1):
        F += [(k * lados + i, k * lados + (i + 1) % lados, (k + 1) * lados + (i + 1) % lados, (k + 1) * lados + i) for i in range(lados)]
    F += [tuple(range(lados))[::-1], tuple(range((len(perfil) - 1) * lados, len(perfil) * lados))]
    o = objeto(nombre, V, F, m)
    s = o.modifiers.new("filo", "EDGE_SPLIT")
    s.split_angle = math.radians(38)
    return o


def esfera(x, y, z, r, m, achata=1., nombre="esfera"):
    return torno([(max(1e-4, r * math.cos(t)), r * achata * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 18)], m, x, y, z, 28, nombre)


def blando(x0, x1, y0, y1, z0, z1, m, r=.05, nombre="blando"):
    """Caja mullida: colchones, almohadas, almohadones."""
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    o = objeto(nombre, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = r, 5
    o.modifiers.new("n", "WEIGHTED_NORMAL")
    return o


# ------------------------------------------------------------------ materiales con dibujo
@functools.lru_cache(None)
def baldosas(color, junta, tam=.5, alto=None, corrida=.5, rugoso=.75, variacion=.10, ancho_junta=.008, eje="z"):
    """Piso o pared de baldosas. eje = hacia dónde mira la superficie: "z" piso, "y" pared del fondo, "x" pared del costado."""
    m = base.material("baldosas", color, rugoso)
    t = m.node_tree
    co = t.nodes.new("ShaderNodeTexCoord")
    mp = t.nodes.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    mp.inputs["Rotation"].default_value = {"z": (0, 0, 0), "y": (-math.pi / 2, 0, 0), "x": (-math.pi / 2, 0, -math.pi / 2)}[eje]
    b = t.nodes.new("ShaderNodeTexBrick")
    b.offset = corrida
    c = lin(color)
    b.inputs["Color1"].default_value = tuple(v * (1 - variacion) for v in c[:3]) + (1,)
    b.inputs["Color2"].default_value = tuple(min(1, v * (1 + variacion)) for v in c[:3]) + (1,)
    b.inputs["Mortar"].default_value = lin(junta)
    b.inputs["Scale"].default_value, b.inputs["Mortar Size"].default_value = 1., ancho_junta
    b.inputs["Brick Width"].default_value, b.inputs["Row Height"].default_value = tam, alto or tam
    t.links.new(co.outputs["Object"], mp.inputs[0])
    t.links.new(mp.outputs[0], b.inputs["Vector"])
    t.links.new(b.outputs["Color"], t.nodes["Principled BSDF"].inputs["Base Color"])
    return m


@functools.lru_cache(None)
def madera(color, rugoso=.5, eje="y", veta=.22):
    """Madera con vetas a lo largo del eje."""
    m = base.material("madera", color, rugoso)
    t = m.node_tree
    co = t.nodes.new("ShaderNodeTexCoord")
    mp = t.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = {"x": (1.2, 26, 26), "y": (26, 1.2, 26), "z": (26, 26, 1.2)}[eje]
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.4, 4
    r = t.nodes.new("ShaderNodeValToRGB")
    c = lin(color)
    r.color_ramp.elements[0].color = tuple(v * (1 - veta) for v in c[:3]) + (1,)
    r.color_ramp.elements[1].color = tuple(min(1, v * (1 + veta)) for v in c[:3]) + (1,)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65
    for a, b in ((co.outputs["Object"], mp.inputs[0]), (mp.outputs[0], n.inputs[0]), (n.outputs[0], r.inputs[0]), (r.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])):
        t.links.new(a, b)
    return m


# ------------------------------------------------------------------ luces y cielo
def _luz(tipo, pos, W, color, hacia=None):
    d = bpy.data.lights.new("luz", tipo)
    d.energy, d.color = W, lin(color)[:3]
    o = bpy.data.objects.new("luz", d)
    _e["col"].objects.link(o)
    o.location = P(*pos)
    if hacia is not None:
        o.rotation_euler = (P(*hacia) - P(*pos)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o, d


def area(pos, hacia, W, tam=1., color="#ffffff", largo=None, sombra=True):
    o, d = _luz("AREA", pos, W, color, hacia)
    d.shape, d.size, d.size_y, d.use_shadow = "RECTANGLE", tam, largo or tam, sombra
    return o


def punto(pos, W, color="#ffd9a0", radio=.06, sombra=True):
    o, d = _luz("POINT", pos, W, color)
    d.shadow_soft_size, d.use_shadow = radio, sombra
    return o


def foco(pos, hacia, W, color="#ffffff", angulo=50, blando=.5, radio=.08):
    o, d = _luz("SPOT", pos, W, color, hacia)
    d.spot_size, d.spot_blend, d.shadow_soft_size = math.radians(angulo), blando, radio
    return o


def sol(rumbo, fuerza=3., color="#fff6ea", duro=.6):
    """rumbo = hacia dónde van los rayos (x, y, z)."""
    d = bpy.data.lights.new("sol", "SUN")
    d.energy, d.color, d.angle = fuerza, lin(color)[:3], math.radians(duro)
    o = bpy.data.objects.new("sol", d)
    _e["col"].objects.link(o)
    o.rotation_euler = Vector(rumbo).to_track_quat("-Z", "Y").to_euler()
    return o


def cielo(abajo, arriba=None, fuerza=1., nubes=None):
    """Luz del ambiente y lo que se ve de fondo."""
    w = bpy.data.worlds.new("cielo")
    w.use_nodes = True
    t = w.node_tree
    b = t.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = lin(abajo), fuerza
    if arriba:
        co = t.nodes.new("ShaderNodeTexCoord")
        se = t.nodes.new("ShaderNodeSeparateXYZ")
        r = t.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(abajo), lin(arriba)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .0, .55
        t.links.new(co.outputs["Generated"], se.inputs[0])
        t.links.new(se.outputs[2], r.inputs[0])
        s = r.outputs[0]
        if nubes:
            mp = t.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (2.2, 2.2, 6.)
            n = t.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.9, 5
            ra = t.nodes.new("ShaderNodeValToRGB")
            ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .46, .66
            x = t.nodes.new("ShaderNodeMix")
            x.data_type = "RGBA"
            x.inputs[7].default_value = lin(nubes)
            for i, j in ((co.outputs["Generated"], mp.inputs[0]), (mp.outputs[0], n.inputs[0]), (n.outputs[0], ra.inputs[0]), (ra.outputs[0], x.inputs[0]), (s, x.inputs[6])):
                t.links.new(i, j)
            s = x.outputs[2]
        t.links.new(s, b.inputs[0])
    return w


# ------------------------------------------------------------------ muebles
def marco_puerta(x, ancho, alto, m, g=.075, fondo=.11):
    """Marco en una pared que mira a -y (y = 0). Con en(…) va a cualquier pared."""
    for a, b, z0, z1 in ((x - ancho / 2 - g, x - ancho / 2, 0, alto + g), (x + ancho / 2, x + ancho / 2 + g, 0, alto + g), (x - ancho / 2, x + ancho / 2, alto, alto + g)):
        caja(a, b, -.02, fondo, z0, z1, m, .004)


def hoja(x, ancho, alto, m, abre=0., mano="izq", picaporte="#c9ccd2"):
    """Hoja de la puerta. abre = grados (positivo hacia adentro del otro cuarto)."""
    s = 1 if mano == "izq" else -1
    with en(x - s * ancho / 2, .05, s * abre):
        a, b = sorted((0, s * ancho))
        caja(a, b, 0, .04, .01, alto, m, .003)
        p = mat("picaporte", picaporte, .3, .8)
        for y in (-.03, .07):
            tubo((s * (ancho - .07), y, 1.0), (s * (ancho - .18), y, 1.0), .010, p, 10)


def cuadro(x, z, an, al, dibujo="#8fb4a6", marco="#7a5530", lomo=.03):
    """Cuadro colgado en una pared que mira a -y."""
    m = madera(marco, .5, "x")
    g = .035
    caja(x - an / 2, x + an / 2, -lomo, 0, z - al / 2, z + al / 2, m, .004)
    caja(x - an / 2 + g, x + an / 2 - g, -lomo - .002, -.01, z - al / 2 + g, z + al / 2 - g, mat("lamina", dibujo, .8, grano=.10, escala=9.))


def lampara_mesa(x, y, z, W=14., color="#ffd2a0", prende=True):
    torno([(.07, 0), (.07, .015), (.02, .03), (.028, .10), (.045, .15), (.02, .21), (.012, .30)], mat("pie_lampara", "#6b4a33", .4), x, y, z)
    torno([(.155, .24), (.105, .46)], brilla("pantalla", "#ffe9c8", 2.6 if prende else .35), x, y, z, 32, "pantalla").visible_shadow = False
    if prende:
        punto((x, y, z + .34), W, color, .09)


def silla(tapiz="#3d4a63", pata="#2c2f36", alto=.46):
    """Mira a -y; el asiento está en (0, 0)."""
    t, p = mat("tapiz", tapiz, .8, grano=.05), mat("pata", pata, .5, .3)
    blando(-.22, .22, -.23, .21, alto - .06, alto, t, .025)
    blando(-.21, .21, .19, .235, alto + .12, alto + .46, t, .02)
    for x in (-.19, .19):
        for y in (-.20, .19):
            tubo((x, y, 0), (x, y, alto - .05 if y < 0 else alto + .3), .013, p, 8)


def mesa(an, fo, alto=.74, tapa="#a9794e", pata="#6c4a2f"):
    caja(-an / 2, an / 2, -fo / 2, fo / 2, alto - .035, alto, madera(tapa, .45, "x"), .006)
    for x in (-an / 2 + .06, an / 2 - .06):
        for y in (-fo / 2 + .06, fo / 2 - .06):
            caja(x - .025, x + .025, y - .025, y + .025, 0, alto - .035, mat("pata_mesa", pata, .5), .004)


def sofa(an=1.9, tapiz="#5b7a74"):
    """Mira a -y; asiento a 0,43."""
    t = mat("sofa", tapiz, .85, grano=.05, relieve=.1)
    n = max(1, round((an - .3) / .8))
    for i in range(n):
        w = (an - .32) / n
        x = -an / 2 + .16 + i * w
        blando(x + .005, x + w - .005, -.42, .24, .24, .43, t, .045)
        blando(x + .005, x + w - .005, .16, .36, .40, .84, t, .06)
    blando(-an / 2, an / 2, -.40, .40, .10, .27, t, .03)
    for s in (-1, 1):
        a, b = sorted((s * an / 2, s * (an / 2 - .17)))
        blando(a, b, -.42, .38, .10, .60, t, .05)


def cama(an=1.6, largo=2.05, alto=.54, cabecera="#8c7f7a", colcha="#b9b4b0", tachas=True, almohadas=2):
    """La cabecera queda en y = 0 y los pies hacia -y. alto = altura del colchón."""
    c = mat("cabecera", cabecera, .8, grano=.04, relieve=.08)
    for i in range(3):
        w = (an + .1) / 3
        x = -an / 2 - .05 + i * w
        blando(x + .003, x + w - .003, -.09, -.01, .1, 1.16, c, .02)
        if tachas:
            for z in (.62, .84, 1.06):
                esfera(x + .035, -.09, z, .016, mat("tacha", "#b48a4c", .3, .9))
    blando(-an / 2, an / 2, -largo - .08, -.08, .06, alto - .22, c, .02)
    blando(-an / 2 + .01, an / 2 - .01, -largo - .07, -.09, alto - .23, alto, mat("sabana", "#d9d8d6", .9, grano=.02), .06)
    for i in range(almohadas):
        w = min(.72, (an - .1) / almohadas)
        x = (i - (almohadas - 1) / 2) * (w + .04)
        o = blando(x - w / 2, x + w / 2, -.55, -.13, alto - .02, alto + .13, mat("almohada", "#e6e5e3", .9), .065)
        s = o.modifiers.new("s", "SUBSURF")
        s.levels = s.render_levels = 1


def frazada(an, y0, y1, alto, cuerpo_x=0., color="#a89d98", nombre="frazada"):
    """Manta tendida sobre una cama centrada en x = 0, con el bulto de una persona acostada en cuerpo_x (cabeza hacia +y)."""
    nx, ny = 60, 60
    V, F = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, y = -an / 2 - .16 + (an + .32) * u, y0 + (y1 - y0) * v
            d = (x - cuerpo_x)
            pies = math.exp(-((v - .13) / .07) ** 2) * .13
            z = alto + .02 + (.255 + .055 * v + pies) * math.exp(-(d / (.31 + .10 * v)) ** 4) + .010 * math.sin(x * 17 + 3 * math.sin(y * 5)) * math.sin(y * 9 + x * 4)
            fuera = max(0, abs(x) - an / 2 + .02)
            z -= fuera * 2.3 + max(0, .05 - v) * 3.
            V.append((x - math.copysign(fuera * .55, x), y, max(.10, z)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            F.append((a, a + 1, a + nx + 2, a + nx + 1))
    o = objeto(nombre, V, F, mat("frazada", color, .92, grano=.03, relieve=.06))
    s = o.modifiers.new("grueso", "SOLIDIFY")
    s.thickness, s.offset = .025, 1
    return o


def planta(x, y, alto=1.1, maceta="#b9674a"):
    torno([(.13, 0), (.17, .28), (.155, .28), (.15, .24)], mat("maceta", maceta, .8), x, y)
    h = mat("hoja_planta", "#4a7a45", .6, grano=.15)
    rg = np.random.default_rng(int(abs(x * 91 + y * 37)) + 1)
    V, F = [], []
    for i in range(26):
        a, l, c = rg.uniform(0, 6.28), rg.uniform(.45, 1.) * (alto - .25), rg.uniform(.25, .75)
        for k in range(6):
            t = k / 5
            r, z = c * l * t ** 1.4 * .55, .24 + l * (t - .35 * t * t * c)
            w = .045 * math.sin(math.pi * min(1, t * .9 + .08))
            V += [(x + r * math.cos(a) - w * math.sin(a), y + r * math.sin(a) + w * math.cos(a), z), (x + r * math.cos(a) + w * math.sin(a), y + r * math.sin(a) - w * math.cos(a), z)]
        n = len(V) - 12
        F += [(n + 2 * k, n + 2 * k + 1, n + 2 * k + 3, n + 2 * k + 2) for k in range(5)]
    objeto("planta", V, F, h)


def ventana(x, z0, z1, an, vidrio=None, marco="#e9e8e4", hojas=2, fondo=.08):
    """Ventana en una pared que mira a -y: marco, travesaños y vidrio."""
    m = mat("marco_v", marco, .6)
    g = .05
    for a, b, c, d in ((x - an / 2 - g, x + an / 2 + g, z0 - g, z0), (x - an / 2 - g, x + an / 2 + g, z1, z1 + g), (x - an / 2 - g, x - an / 2, z0, z1), (x + an / 2, x + an / 2 + g, z0, z1)):
        caja(a, b, -.035, fondo, c, d, m, .004)
    for i in range(1, hojas):
        q = x - an / 2 + an * i / hojas
        caja(q - .02, q + .02, -.01, fondo - .02, z0, z1, m)
    caja(x - an / 2, x + an / 2, -.008, fondo - .03, (z0 + z1) / 2 - .015, (z0 + z1) / 2 + .015, m)
    plano([(x - an / 2, fondo - .03, z0), (x + an / 2, fondo - .03, z0), (x + an / 2, fondo - .03, z1), (x - an / 2, fondo - .03, z1)], vidrio or velo("vidrio", "#cfd8e2", .18, .8), False)
