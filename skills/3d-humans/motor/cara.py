"""La cara que se mueve: labios, párpados, cejas, mirada y ojos que brillan.

    c = Cara(h)                       (con la persona recién creada, en reposo)
    c.poner({"abre": .5, "mira_x": .3})

Cada gesto es una deformación de MakeHuman sobre la piel; dientes, pestañas y cejas copian a la piel que tienen al lado."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

from humano import OBJ, TS

U = "expression/units/caucasian/"
GESTOS = {
    # labios
    "abre": U + "mouth-open", "junta": U + "mouth-pursing", "trompa": U + "mouth-protusion", "vuelca": U + "mouth-eversion", "ancha": U + "mouth-retraction", "sonrie": U + "mouth-corner-puller",
    "triste": U + "mouth-depression", "mueca": U + "mouth-depression-retraction", "sube_labio": U + "mouth-upward-retraction", "aprieta": U + "mouth-compression", "separa": U + "mouth-part-later",
    # ojos y cejas
    "cierra_l": U + "eye-left-closure", "cierra_r": U + "eye-right-closure", "ojo_l": U + "eye-left-opened-up", "ojo_r": U + "eye-right-opened-up", "entre_l": U + "eye-left-slit", "entre_r": U + "eye-right-slit",
    "ceja_l": U + "eyebrows-left-up", "ceja_r": U + "eyebrows-right-up", "interior_l": U + "eyebrows-left-inner-up", "interior_r": U + "eyebrows-right-inner-up", "baja_l": U + "eyebrows-left-down", "baja_r": U + "eyebrows-right-down",
    # nariz y cuello
    "arruga": U + "nose-compression", "cuello": U + "neck-platysma",
}


def _par(**k):
    """ceja=.5 -> ceja_l y ceja_r"""
    d = {}
    for n, v in k.items():
        for m in ((n + "_l", n + "_r") if n + "_l" in GESTOS else (n,)):
            d[m] = v
    return d


# ------------------------------------------------------------------ expresiones (cara= en guion.py)
EXPRESIONES = {
    "neutra": {},
    "seria": _par(baja=.45, aprieta=.10),                       # la de todo el video: mirada fija, ni una sonrisa
    "fija": _par(baja=.75, ojo_l=.35, ojo_r=.35, aprieta=.15),
    "concentrada": _par(baja=.60, entre=.45, aprieta=.35),
    "enojada": _par(baja=1.05, entre=.25, aprieta=.45, arruga=.5, triste=.25),
    "interesada": _par(sonrie=.38, separa=.18, entre=.15, ceja_l=.45, baja_r=.20),       # media sonrisa, una ceja arriba
    "sonrisa": _par(sonrie=.80, ceja=.25, separa=.12),
    "sonrisa_mala": _par(sonrie=.75, baja=.80, entre=.25),
    "carcajada": _par(sonrie=.9, abre=.50, separa=.25, ceja=.5, entre=.55),
    "sorpresa": _par(ceja=1.1, interior=.45, ojo_l=1., ojo_r=1., abre=.42, junta=.2),
    "horror": _par(ceja=1.0, interior=.6, ojo_l=1.7, ojo_r=1.7, separa=.85, ancha=.5, mueca=.25, cuello=.25),      # dientes apretados y ojos desorbitados
    "grito": _par(ceja=.9, interior=.7, ojo_l=1.5, ojo_r=1.5, abre=.66, junta=.15, separa=.15),
    "asco": _par(arruga=1., sube_labio=.65, entre=.6, baja=.6, mueca=.25),
    "miedo": _par(interior=1., ceja=.6, ojo_l=1.1, ojo_r=1.1, mueca=.40, separa=.15),
    "triste": _par(interior=.9, triste=.85, entre=.25),
    "duda": _par(ceja_l=.9, baja_r=.6, junta=.25, triste=.25),
    "beso": _par(junta=1., trompa=.74, abre=-.46, vuelca=.10, entre=.10, ceja=.20),      # la trompa: labios juntos, hacia adelante y dados vuelta
    "silbido": _par(junta=.9, trompa=.70, ceja=.3),
    "dormida": _par(cierra=1.),
    "muerta": _par(cierra=1., triste=.15),
    "desmayo": _par(cierra=.62, abre=.30, triste=.2),
}
FUERZA_PARPADO = {"dormida", "muerta", "desmayo"}               # con estas no parpadea


def boca(vis):
    """Visema (abre 0 a 1, ancho -1 junta a +1 estira, dientes 0 a 1) -> labios. Los saca voz.py de cada palabra."""
    a, w, d = vis
    return dict(abre=.55 * a, junta=.70 * max(0, -w), trompa=.30 * max(0, -w), ancha=.35 * max(0, w), separa=.30 * d * (1 - .5 * a), aprieta=.20 * max(0, 1 - 5 * a) * (1 - d) * (abs(w) > .01))


class Cara:
    def __init__(s, h):
        s.h, V = h, h.V0
        s.obs, D = [h.cuerpo], {}
        for k, t in GESTOS.items():                             # en la piel
            TS.load_target(h.cuerpo, str(OBJ / (t + ".target.gz")), weight=0., name="g_" + k)
            ks = h.cuerpo.data.shape_keys
            b = ks.key_blocks["g_" + k]
            b.slider_min, b.slider_max = -1, 2
            D[k] = np.array([p.co for p in b.data]) - np.array([p.co for p in ks.reference_key.data])
        kt = kdtree.KDTree(len(V))
        for i in np.nonzero(h.es_piel)[0]:
            kt.insert(V[i], int(i))
        kt.balance()
        for n in ("eyelashes01", "cejas"):                      # lo que va pegado a la piel
            o = h.partes[n]
            P = np.array([o.matrix_world @ v.co for v in o.data.vertices])
            I, W = np.zeros((len(P), 3), int), np.zeros((len(P), 3))
            tira = 10 if n == "cejas" else 1                    # cada pelito de la ceja (10 puntos) se mueve entero, con su raíz
            for i, p in enumerate(P[::tira]):
                q = kt.find_n(p, 3)
                w = np.array([1 / (x[2] + 1e-4) for x in q])
                r = slice(i * tira, (i + 1) * tira)
                I[r], W[r] = [x[1] for x in q], w / w.sum()
            s._claves(o, {k: (d[I] * W[..., None]).sum(1) for k, d in D.items()})
        # dientes: los de arriba quietos; los de abajo y la lengua bajan enteros con el mentón
        men = h.es_piel & (abs(V[:, 0]) < .02) & (V[:, 2] < h.bz - .025 * h.u) & (V[:, 2] > h.bz - .05 * h.u) & (V[:, 1] < h.cy - .04)
        o = h.partes["teeth_base"]
        P = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        ed = np.array([e.vertices[:] for e in o.data.edges])
        g = np.arange(len(P))
        while True:                                             # separa las piezas sueltas
            m = g.copy()
            np.minimum.at(m, ed[:, 0], g[ed[:, 1]])
            np.minimum.at(m, ed[:, 1], g[ed[:, 0]])
            if (m == g).all():
                break
            g = m
        ab, zm = np.zeros(len(P)), (P[:, 2].max() + P[:, 2].min()) / 2
        for q in np.unique(g):
            ab[g == q] = P[g == q, 2].mean() < zm
        s._claves(o, {k: ab[:, None] * (D[k][men].mean(0) * .85)[None] for k in ("abre",)})
        for sl in o.material_slots:                             # menos blancos
            t = sl.material.node_tree
            for n in [n for n in t.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]:
                e = n.inputs["Base Color"]
                x = t.nodes.new("ShaderNodeMix")
                x.data_type, x.blend_type = "RGBA", "MULTIPLY"
                x.inputs[0].default_value, x.inputs[6].default_value, x.inputs[7].default_value = 1, e.default_value, (.90, .86, .80, 1)
                if e.links:
                    t.links.new(e.links[0].from_socket, x.inputs[6])
                t.links.new(x.outputs[2], e)
        # ojos: giran sobre su centro (1 = 18 grados; mira_x + = hacia su izquierda, mira_z + = arriba)
        o = h.partes["low-poly"]
        P = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        K = {}
        for k, eje in (("mira_x", (0, 0, 1)), ("mira_z", (-1, 0, 0))):
            q = np.zeros_like(P)
            for sg in (1, -1):
                i = P[:, 0] * sg > 0
                q[i] = np.cross(np.array(eje, float), P[i] - (P[i].max(0) + P[i].min(0)) / 2) * math.sin(math.radians(18))
            K[k] = q
        s._claves(o, K)
        s._faros()

    def _claves(s, o, K):
        if not o.data.shape_keys:
            o.shape_key_add(name="Basis")
        B = np.array([p.co for p in o.data.shape_keys.reference_key.data])
        inv = np.linalg.inv(np.array(o.matrix_world)[:3, :3])
        s.obs.append(o)
        for k, q in K.items():
            if abs(q).max() < 1e-5:
                continue
            b = o.shape_key_add(name="g_" + k, from_mix=False)
            b.slider_min, b.slider_max = -2, 2
            b.data.foreach_set("co", (B + q @ inv.T).astype(np.float32).ravel())
            b.value = 0

    def _faros(s):
        """Las dos luces de la mirada que brilla: van pegadas a la cabeza y se prenden con brillo > 0."""
        h, s.faros = s.h, []
        for sg in (1, -1):
            d = bpy.data.lights.new("faro_" + h.n, "POINT")
            d.energy, d.shadow_soft_size, d.color, d.use_shadow = 0., .010, (1., .98, .94), False
            o = bpy.data.objects.new("faro_" + h.n, d)
            bpy.context.scene.collection.objects.link(o)
            s.faros.append((o, Vector((sg * h.ex, h.oy - .030, h.oz))))

    def poner(s, v):
        for o in s.obs:
            for b in o.data.shape_keys.key_blocks:
                if b.name.startswith("g_"):
                    b.value = v.get(b.name[2:], 0.)
        k = v.get("brillo", 0.)
        s.h.mat_ojos.inputs["Emission Strength"].default_value = 9. * k
        a = s.h.arm
        M = a.matrix_world @ a.pose.bones["head"].matrix @ a.data.bones["head"].matrix_local.inverted()
        for o, p in s.faros:
            o.hide_render = k <= 0
            o.data.energy = .15 * k
            o.location = M @ p
