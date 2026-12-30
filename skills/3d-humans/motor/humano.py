"""Personas de proporciones reales hechas con MakeHuman (complemento MPFB 2 de Blender; sus recursos son CC0).

    h = Humano("chico", RECETA)     crea cuerpo, esqueleto, ropa, pelo, cejas y ojos

Una receta es un diccionario (ver elenco.py):
    macro    gender, age, muscle, weight, proportions, height (0 a 1) y race
    cara     {"nose/nose-hump-incr": .3, ...}   retoques de MakeHuman
    piel     nombre de la piel · tono = color que la multiplica · sat, val = saturación y brillo
    pelo     afro01, bob01, bob02, braid01, long01, ponytail01, short01 a short04 · pelo_c = color (opcional)
    ropa     lista de prendas y zapatos de MakeHuman
    colores  {prenda: [(zona, color o (oscuro, claro)), ...]}   zonas: ver ZONAS
    ojos, iris (tamaño), oscuro (0 a 1)   ·   cejas_c, cejas_g (grosor), cejas_forma"""
import importlib
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from base import lin, malla, material, paso, pasos_np as sua, rgb


# ------------------------------------------------------------------ MPFB
def _mpfb():
    """Prende MPFB esté en el repositorio que esté (instalado desde internet o desde un archivo)."""
    for r in bpy.context.preferences.extensions.repos:
        n = f"bl_ext.{r.module}.mpfb"
        if not (Path(r.directory) / "mpfb").is_dir():
            continue
        try:
            if bpy.ops.preferences.addon_enable(module=n) == {"FINISHED"}:
                return importlib.import_module(n)
        except Exception:
            continue
    raise SystemExit("FALTA MPFB: correr scripts/configurar.py")


_m = _mpfb().__name__
HS = importlib.import_module(_m + ".services.humanservice").HumanService
TS = importlib.import_module(_m + ".services.targetservice").TargetService
LS = importlib.import_module(_m + ".services.locationservice").LocationService
REC = Path(LS.get_user_data())                                  # ropa, pelo, pieles…
OBJ = Path(LS.get_mpfb_data("targets"))                         # deformaciones de la cara y el cuerpo
if not (REC / "clothes" / "male_casualsuit06").exists():
    raise SystemExit("FALTAN los recursos de MakeHuman: correr scripts/configurar.py")


# ------------------------------------------------------------------ zonas de cada prenda en su textura (x, y de 0 a 1, y hacia abajo)
def _azulada(c, x, y): return c[..., 2] > c[..., 0] * 1.1


ZONAS = {
    "male_casualsuit01": {"arriba": lambda c, x, y: ((x < .355) & (y > .305)) | ((x > .715) & (y > .20)), "abajo": lambda c, x, y: (x > .355) & (x < .715)},
    "male_casualsuit02": {"arriba": lambda c, x, y: (y < .408) | (x > .78) | ((x > .733) & (y > .64)), "abajo": lambda c, x, y: (y > .408) & (x < .76)},
    "male_casualsuit03": {"arriba": lambda c, x, y: ~_azulada(c, x, y), "abajo": _azulada},
    "male_casualsuit04": {"arriba": lambda c, x, y: y < .395, "abajo": lambda c, x, y: y > .395},
    "male_casualsuit05": {"arriba": lambda c, x, y: ~_azulada(c, x, y), "abajo": _azulada},
    "male_casualsuit06": {"arriba": lambda c, x, y: y < .43, "abajo": lambda c, x, y: y > .43},
    "male_worksuit01": {"arriba": lambda c, x, y: ~_azulada(c, x, y), "abajo": _azulada},
    "male_elegantsuit01": {"todo": lambda c, x, y: c.max(-1) < .45},
    "female_casualsuit01": {"arriba": lambda c, x, y: (y < .425) | (x > .725), "abajo": lambda c, x, y: (y > .425) & (x < .75)},
    "female_casualsuit02": {"arriba": lambda c, x, y: (y < .40) | (x > .725), "abajo": lambda c, x, y: (y > .40) & (x < .73)},
    "female_sportsuit01": {"arriba": lambda c, x, y: (y < .425) | (x > .725), "abajo": lambda c, x, y: (y > .425) & (x < .75)},
    "female_elegantsuit01": {"arriba": lambda c, x, y: c[..., 0] > c[..., 1] * 1.18, "abajo": lambda c, x, y: c[..., 0] <= c[..., 1] * 1.18},
}
# recuadro del logo que traen las remeras y de dónde se copia tela lisa: (x0, y0, x1, y1), (x, y)
LOGOS = {"female_casualsuit01": ((.68, .12, .89, .34), (.08, .12)), "female_casualsuit02": ((.68, .12, .89, .34), (.08, .12)), "female_sportsuit01": ((.68, .12, .89, .34), (.08, .12)),
         "male_casualsuit02": ((.49, .08, .63, .24), (.08, .10)), "male_casualsuit04": ((.48, .07, .63, .24), (.08, .10))}


# ------------------------------------------------------------------ texturas
def _imagenes(o):
    """Nodos con la imagen de color de un objeto."""
    return [n for sl in o.material_slots if sl.material for n in sl.material.node_tree.nodes
            if n.type == "TEX_IMAGE" and n.image and "diffuse" in (n.image.filepath + n.image.name).lower()]


def pintar(nodo, fn, nombre):
    """Cambia los colores de una textura: fn(color, x, y) -> color. La textura original no se toca."""
    w, h = nodo.image.size
    A = np.empty(w * h * 4, np.float32)
    nodo.image.pixels.foreach_get(A)
    A = A.reshape(h, w, 4)[::-1].copy()
    y, x = np.mgrid[0:h, 0:w]
    A[..., :3] = np.clip(fn(A[..., :3], x / w, y / h), 0, 1)
    im = bpy.data.images.new(nombre, w, h, alpha=True)
    im.colorspace_settings.name = nodo.image.colorspace_settings.name
    im.pixels.foreach_set(A[::-1].astype(np.float32).ravel())
    im.update()
    im.pack()
    nodo.image = im


def _tapar_logo(caja, de):
    def fn(c, x, y):
        h, w = c.shape[:2]
        x0, y0, x1, y1 = (int(a * b) for a, b in zip(caja, (w, h, w, h)))
        u, v = int(de[0] * w), int(de[1] * h)
        H, W = y1 - y0, x1 - x0
        P, b = c[v:v + H, u:u + W].copy(), c[y0:y1, x0:x1].copy()
        my = np.minimum(np.arange(H), np.arange(H)[::-1]) / (.08 * H)
        mx = np.minimum(np.arange(W), np.arange(W)[::-1]) / (.08 * W)
        k = np.clip(np.minimum(my[:, None], mx[None]), 0, 1)[..., None]
        P *= np.median(b, (0, 1)) / np.maximum(np.median(P, (0, 1)), 1e-4)
        c = c.copy()
        c[y0:y1, x0:x1] = b * (1 - k) + P * k
        return c
    return fn


def _tenir(zona, color):
    """Un color: la tela conserva sus arrugas. Dos colores (oscuro, claro): conserva también
    el dibujo (rayas). ("lunares", fondo, color, color…): tela a lunares."""
    def fn(c, x, y):
        m = zona(c, x, y)
        lum = c @ np.array([.3, .55, .15], np.float32)
        if isinstance(color, (tuple, list)) and color[0] == "lunares":
            n = np.broadcast_to(np.float32(rgb(color[1])), c.shape).copy()
            rg = np.random.default_rng(5)
            for i in range(900):
                cx, cy, r = rg.random(), rg.random(), rg.uniform(.008, .017)
                h, w = lum.shape
                y0, y1, x0, x1 = max(0, int((cy - r) * h)), int((cy + r) * h) + 1, max(0, int((cx - r) * w)), int((cx + r) * w) + 1
                n[y0:y1, x0:x1][np.hypot(x[y0:y1, x0:x1] - cx, y[y0:y1, x0:x1] - cy) < r] = rgb(color[2 + i % (len(color) - 2)])
            n *= np.clip(lum / max(np.median(lum[m]), 1e-4), .6, 1.15)[..., None]
        elif isinstance(color, (tuple, list)):
            a, b = np.percentile(lum[m], (12, 88))
            k = np.clip((lum - a) / max(b - a, 1e-4), 0, 1)[..., None]
            n = np.float32(rgb(color[0])) * (1 - k) + np.float32(rgb(color[1])) * k
        else:
            k = np.clip(lum / max(np.median(lum[m]), 1e-4), .35, 1.7)[..., None]
            n = np.float32(rgb(color)) * k + np.clip(k - 1, 0, 1) * .08
        return np.where(m[..., None], n, c)
    return fn


# ------------------------------------------------------------------ persona
class Humano:
    def __init__(s, nombre, r):
        s.n, s.r = nombre, r
        s.partes = {}
        mac = TS.get_default_macro_info_dict()
        mac.update(r["macro"])
        s.cuerpo = HS.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=.1, macro_detail_dict=mac)
        s.cuerpo.name = nombre
        for t, v in r.get("cara", {}).items():
            TS.load_target(s.cuerpo, str(OBJ / (t + ".target.gz")), weight=v, name=t.split("/")[-1])
        s.arm = HS.add_builtin_rig(s.cuerpo, "game_engine")
        s.arm.name = "esq_" + nombre
        HS.set_character_skin(str(REC / "skins" / r["piel"] / (r["piel"] + ".mhmat")), s.cuerpo, skin_type="GAMEENGINE")
        for ruta, tipo in (("eyes/low-poly/low-poly", "Eyes"), ("eyelashes/eyelashes01/eyelashes01", "Eyelashes"), ("teeth/teeth_base/teeth_base", "Teeth")):
            s._sumar(ruta, tipo)
        for p in r["ropa"]:
            s._sumar(f"clothes/{p}/{p}", "Clothes")
            s._ropa(p)
        s._ojos()
        bpy.context.view_layer.update()
        s._medidas()
        s._piel()
        s._pelo()
        s._cejas()
        s._suavizar()

    def _sumar(s, ruta, tipo):
        f = REC / (ruta + ".mhclo")
        if not f.exists():
            raise SystemExit(f"FALTA el recurso {f}")
        s.partes[ruta.split("/")[1]] = HS.add_mhclo_asset(str(f), s.cuerpo, asset_type=tipo, subdiv_levels=0, material_type="MAKESKIN")

    # -------------------------------------------------------------- ropa
    def _ropa(s, p):
        o = s.partes[p]
        for n in _imagenes(o):
            if p in LOGOS:
                pintar(n, _tapar_logo(*LOGOS[p]), p + "_liso")
            if p == "male_casualsuit06" and "arriba" not in dict(s.r.get("colores", {}).get(p, [])):
                pintar(n, lambda c, x, y: np.where((y < .43)[..., None], np.float32((.835, .84, .855)), c.mean(-1, keepdims=True) * -.18 + c * 1.18), "remera_lisa")
            for zona, color in s.r.get("colores", {}).get(p, []):
                pintar(n, _tenir(ZONAS[p][zona], color), f"{p}_{zona}")
            if s.r.get("estampa") and p == "male_casualsuit06":
                s._estampa(n, s.r["estampa"])
        if p == "shoes04":                                      # la media, más oscura y sin la caña que atraviesa el pantalón
            for n in _imagenes(o):
                pintar(n, lambda c, x, y: c * (1 - .88 * sua(.30, .50, c.max(-1)))[..., None], "zapatos")
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (o.matrix_world @ v.co).z > .135], context="VERTS")
            bm.to_mesh(o.data)
            bm.free()

    def _estampa(s, nodo, ruta):
        """Dibujo en la espalda de la remera (PNG con transparencia, apaisado): la marca del canal."""
        im = bpy.data.images.load(str(ruta))
        w, h = im.size
        E = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(E)
        E = E.reshape(h, w, 4)[::-1]

        def fn(c, x, y):
            H, W = c.shape[:2]
            an = int(.155 * W)
            al = max(1, int(an * h / w))
            q = E[(np.arange(al) * h // al)[:, None], (np.arange(an) * w // an)[None]]
            c = c.copy()
            x0, y0 = int(.536 * W - an / 2), int(.185 * H - al / 2)
            r = c[y0:y0 + al, x0:x0 + an]
            c[y0:y0 + al, x0:x0 + an] = r * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]
            return c
        pintar(nodo, fn, "estampa")

    def _suavizar(s):
        """Hombros, codos y axilas sin puntas al doblarse."""
        for k, o in s.partes.items():
            for m in o.modifiers:
                if m.type == "ARMATURE" and not k.startswith(("cejas", "low-poly", "teeth", "eye")):
                    m.use_deform_preserve_volume = True
            if "suit" in k:
                m = o.modifiers.new("alisa", "CORRECTIVE_SMOOTH")
                m.factor, m.iterations, m.smooth_type, m.use_pin_boundary = .5, 8, "LENGTH_WEIGHTED", True
        for m in s.cuerpo.modifiers:
            if m.type == "ARMATURE":
                m.use_deform_preserve_volume = True

    # -------------------------------------------------------------- ojos
    def _ojos(s):
        k, osc = s.r.get("iris", 1.1), s.r.get("oscuro", 0.)
        im = bpy.data.images.load(str(REC / "eyes" / "materials" / (s.r.get("ojos", "brown") + "_eye.png")))
        n = im.size[0]
        A = np.empty(n * n * 4, np.float32)
        im.pixels.foreach_get(A)
        A = A.reshape(n, n, 4)
        y, x = np.mgrid[0:n, 0:n] / n
        S = A.copy()
        for cx, cy in ((.706, .704), (.294, .298)):            # cada ojo ocupa un lugar de la textura
            dx, dy = x - cx, y - cy
            r = np.hypot(dx, dy)
            e = 1 / k + (1 - 1 / k) * sua(.114 * k, .27, r)
            q = A[np.clip(((cy + dy * e) * n).astype(int), 0, n - 1), np.clip(((cx + dx * e) * n).astype(int), 0, n - 1)][..., :3]
            ri = r / (.114 * k)
            g = q.mean(-1, keepdims=True)
            iris = np.clip(g + (q - g) * 1.7, 0, 1) * np.array([.80, .52, .34])
            iris *= (1 - .75 * sua(.74, .98, ri))[..., None] * sua(.30, .40, ri)[..., None]      # borde oscuro y pupila
            w = sua(1.03, .97, ri)[..., None]
            S[..., :3] = np.where((r < .27)[..., None], q * .93 * (1 - w) + iris * w, S[..., :3])
            S[..., :3] *= 1 - osc * (1 - sua(.105 * k, .125 * k, r))[..., None]
        o = bpy.data.images.new("iris_" + s.n, n, n)
        o.pixels.foreach_set(S.astype(np.float32).ravel())
        o.pack()
        m = bpy.data.materials.new("ojos_" + s.n)
        m.use_nodes = True
        t = m.node_tree
        b = t.nodes["Principled BSDF"]
        i = t.nodes.new("ShaderNodeTexImage")
        i.image = o
        t.links.new(i.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .22, .25 if osc < .3 else .10
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, 1, 1, 1), 0.
        s.mat_ojos = b                                          # la mirada que brilla: ver cara.py
        d = s.partes["low-poly"].data
        d.materials.clear()
        d.materials.append(m)

    # -------------------------------------------------------------- medidas de la cara, en reposo
    def evaluada(s, o):
        """Vértices de un objeto tal como se ven, en el espacio del mundo."""
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = e.to_mesh()
        V = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", V)
        M = np.array(o.matrix_world)
        e.to_mesh_clear()
        return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]

    def _meter_piel(s, V, claves):
        """La piel que está debajo de la ropa se hunde 1 cm, así no asoma cuando se mueve."""
        from mathutils import kdtree

        nu = np.zeros(len(V))
        no = np.array([v.normal for v in s.cuerpo.data.vertices])
        for n, o in s.partes.items():
            if not any(q in n for q in ("suit", "shirt", "pants", "dress")):
                continue
            W = s.evaluada(o)
            F = [tuple(p.vertices) for p in o.data.polygons]
            if len(W) != len(o.data.vertices):
                continue
            t = BVHTree.FromPolygons([Vector(v) for v in W], F)
            c = {}
            for f in F:                                         # bordes de la prenda: ahí la piel queda como está
                for a, b in zip(f, f[1:] + f[:1]):
                    e = (min(a, b), max(a, b))
                    c[e] = c.get(e, 0) + 1
            bo = sorted({v for e, q in c.items() if q == 1 for v in e})
            kd = kdtree.KDTree(max(1, len(bo)))
            for v in bo:
                kd.insert(Vector(W[v]), v)
            kd.balance()
            for i in range(len(V)):
                p, u = Vector(V[i]), Vector(no[i])
                q = t.ray_cast(p - u * .008, u, .05)[0]
                if q is not None:
                    nu[i] = max(nu[i], paso(.012, .035, kd.find(q)[2]) if bo else 1.)
        d = -no * (nu * .010)[:, None]
        if not nu.any():
            return
        for bl in (claves.key_blocks if claves else [None]):
            co = np.empty(len(V) * 3)
            x = bl.data if bl else s.cuerpo.data.vertices
            x.foreach_get("co", co)
            x.foreach_set("co", (co.reshape(-1, 3) + d).ravel())
        s.cuerpo.data.update()

    def _medidas(s):
        k = s.cuerpo.data.shape_keys
        V = np.array([v.co for v in s.cuerpo.data.vertices])
        if k:
            b0 = np.array([p.co for p in k.reference_key.data])
            V = V + sum(b.value * (np.array([p.co for p in b.data]) - b0) for b in k.key_blocks[1:] if b.value)
        V = V + np.array(s.cuerpo.matrix_world.translation)
        s._meter_piel(V, k)
        gi = s.cuerpo.vertex_groups["body"].index
        s.V0, s.es_piel = V, np.array([any(g.group == gi for g in v.groups) for v in s.cuerpo.data.vertices])
        ojos = s.evaluada(s.partes["low-poly"])
        s.oz, s.ex = ojos[:, 2].mean(), abs(ojos[:, 0]).mean()  # alto y separación de los ojos
        s.oy = ojos[:, 1].min()
        s.bz = s.evaluada(s.partes["teeth_base"])[:, 2].mean() + .002      # alto de la boca
        s.u = u = (s.oz - s.bz) / .076                          # escala de esta cara
        cab = s.es_piel & (V[:, 2] > s.oz + .02 * u)
        s.top, s.cy = V[cab, 2].max(), (V[cab, 1].min() + V[cab, 1].max()) / 2
        s.hx = abs(V[cab & (V[:, 2] > s.oz + .05 * u), 0]).max()
        labio = s.es_piel & (abs(V[:, 0]) < .006) & (abs(V[:, 2] - s.bz) < .012)
        s.labios = Vector((0, float(V[labio, 1].min()), s.bz - .004))
        nariz = s.es_piel & (abs(V[:, 0]) < .012) & (V[:, 2] < s.oz) & (V[:, 2] > s.bz)
        s.nariz = Vector(V[nariz][V[nariz][:, 1].argmin()].tolist())
        men = s.es_piel & (abs(V[:, 0]) < .010) & (V[:, 2] < s.bz - .030 * u) & (V[:, 2] > s.bz - .075 * u)
        s.menton = Vector(V[men][V[men][:, 1].argmin()].tolist())
        an = np.degrees(np.arctan2(abs(V[:, 0]), -(V[:, 1] - s.cy)))      # línea donde nace el pelo
        li = s.oz + u * np.interp(an, [0, 25, 45, 62, 74, 84, 104, 122, 150, 180], [.066, .069, .064, .046, .006, .022, .030, -.030, -.066, -.070])
        s.cuero = sua(-.004, .006, V[:, 2] - li) * ~((abs(V[:, 0]) > s.hx + .001) & (V[:, 2] < s.oz + .035 * u)) * s.es_piel

    # -------------------------------------------------------------- piel
    def _piel(s):
        t_, X, Z, W = s._curva_ceja()
        V, x = s.V0, abs(s.V0[:, 0])
        ceja = np.exp(-((V[:, 2] - np.interp(x, X, Z)) / (np.interp(x, X, W) * 1.25)) ** 2) * sua(X[0] - .003, X[0] + .002, x) * sua(X[-1] + .003, X[-1] - .003, x) * (V[:, 1] < s.cy) * s.es_piel
        a = s.cuerpo.data.attributes.new("sombra", "FLOAT", "POINT")
        a.data.foreach_set("value", np.maximum(s.cuero * s.r.get("cuero", .70), ceja * .30).astype(np.float32))
        for sl in s.cuerpo.material_slots:
            t = sl.material.node_tree
            for b in [n for n in t.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]:
                b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .62, .3
                e = b.inputs["Base Color"]
                if not e.links:
                    continue
                col = e.links[0].from_socket
                x_ = t.nodes.new("ShaderNodeMix")
                x_.data_type, x_.blend_type = "RGBA", "MULTIPLY"
                x_.inputs[0].default_value, x_.inputs[7].default_value = 1., lin(s.r.get("tono", "#ffffff"))
                t.links.new(col, x_.inputs[6])
                m = t.nodes.new("ShaderNodeMix")
                m.data_type = "RGBA"
                m.inputs[7].default_value = lin(s.r.get("cuero_c", "#2a1c14"))
                at = t.nodes.new("ShaderNodeAttribute")
                at.attribute_name = "sombra"
                t.links.new(at.outputs["Fac"], m.inputs[0])
                t.links.new(x_.outputs[2], m.inputs[6])
                hs = t.nodes.new("ShaderNodeHueSaturation")
                hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = s.r.get("sat", 1.), s.r.get("val", 1.)
                t.links.new(m.outputs[2], hs.inputs["Color"])
                t.links.new(hs.outputs[0], e)

    # -------------------------------------------------------------- pelo
    def _pelo(s):
        p = s.r.get("pelo")
        if not p:
            return
        s._sumar(f"hair/{p}/{p}", "Hair")
        q = s.partes[p]
        d = q.modifiers.new("d", "SUBSURF")
        d.levels = d.render_levels = 1 if p in ("long01", "ponytail01", "short04", "bob01", "bob02", "braid01") else 0
        for sl in q.material_slots:
            t = sl.material.node_tree
            for n in list(t.nodes):                             # bordes del pelo netos, sin transparencias a medias
                for i in n.inputs:
                    if (i.name == "Alpha" and i.links) or (n.bl_idname == "ShaderNodeMixShader" and i.name in ("Fac", "Factor") and i.links):
                        g = t.nodes.new("ShaderNodeMath")
                        g.operation = "GREATER_THAN"
                        t.links.new(i.links[0].from_socket, g.inputs[0])
                        g.inputs[1].default_value = .37
                        t.links.new(g.outputs[0], i)
            for b in [n for n in t.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]:
                b.inputs["Specular IOR Level"].default_value, b.inputs["Roughness"].default_value = .20, .66
                e = b.inputs["Base Color"]
                if s.r.get("pelo_c") and e.links:
                    bw = t.nodes.new("ShaderNodeRGBToBW")
                    t.links.new(e.links[0].from_socket, bw.inputs[0])
                    rp = t.nodes.new("ShaderNodeValToRGB")
                    c = lin(s.r["pelo_c"])
                    rp.color_ramp.elements[0].color = tuple(v * .25 for v in c[:3]) + (1,)
                    rp.color_ramp.elements[1].color = tuple(min(1, v * 2.6) for v in c[:3]) + (1,)
                    rp.color_ramp.elements[1].position = .45
                    t.links.new(bw.outputs[0], rp.inputs[0])
                    t.links.new(rp.outputs[0], e)

    # -------------------------------------------------------------- cejas (pelitos apoyados en la frente)
    def _curva_ceja(s):
        """largo (0 = junto a la nariz), x, alto y medio grosor de la ceja."""
        t = np.linspace(0, 1, 30)
        x, z, w = {"recta": ((-.0175, .0245), (.0112, .0128, .0136, .0082), (.0032, .0046, .0042, .0027, .0008)),
                   "tupida": ((-.0215, .0265), (.0108, .0128, .0128, .0092), (.0022, .0036, .0032, .0021, .0007)),
                   "arco": ((-.0175, .0235), (.0140, .0172, .0200, .0135), (.0028, .0038, .0031, .0018, .0006))}[s.r.get("cejas_forma", "recta")]
        return (t, s.ex + s.u * np.interp(t, [0, 1], x), s.oz + s.u * np.interp(t, [0, .27, .68, 1], z), s.u * np.interp(t, [0, .12, .5, .8, 1], w) * s.r.get("cejas_g", 1.))

    def _cejas(s):
        V, u, L = s.V0, s.u, 5
        F = [tuple(p.vertices) for p in s.cuerpo.data.polygons if s.es_piel[p.vertices[0]] and V[p.vertices[0], 2] > s.bz]
        bv = BVHTree.FromPolygons([Vector(v) for v in V], F)
        rg = np.random.default_rng(2)
        t_, X, Z, W = s._curva_ceja()
        VV, FF = [], []
        for k in range(440):
            t = rg.random() ** .85
            q = np.clip(rg.normal(0, .62), -1.25, 1.25)
            sg = 1 if k % 2 else -1
            x0, z0 = np.interp(t, t_, X), np.interp(t, t_, Z) + q * np.interp(t, t_, W)
            an = np.radians(np.interp(t, [0, .12, .4, .7, 1], [66, 42, 20, -8, -30]) - 14 * q + rg.normal(0, 5))
            lg = u * rg.uniform(.0062, .0090) * np.interp(t, [0, .15, 1], [.75, 1, .75])
            pts = []
            for r in np.linspace(0, 1, L):
                a = an - np.radians(16) * r
                p, no, _, _ = bv.ray_cast(Vector((sg * (x0 + np.cos(a) * lg * r), -1, z0 + np.sin(a) * lg * r)), Vector((0, 1, 0)))
                if p is None:
                    break
                pts.append(np.array(p + no * (.0005 + .0011 * r)))
            if len(pts) < L:
                continue
            pts = np.array(pts)
            la = np.cross(np.gradient(pts, axis=0), (0, -1, 0))
            la /= np.linalg.norm(la, axis=1)[:, None]
            e = (.00062 * u * (1 - np.linspace(0, 1, L) ** 2 * .8) * .5)[:, None]
            n0 = len(VV) * L * 2
            VV.append(np.stack([pts - la * e, pts + la * e], 1).reshape(-1, 3))
            FF += [(n0 + 2 * h, n0 + 2 * h + 1, n0 + 2 * h + 3, n0 + 2 * h + 2) for h in range(L - 1)]
        o = malla("cejas_" + s.n, np.concatenate(VV), FF, material("cejas_" + s.n, s.r.get("cejas_c", "#3a261b"), .75))
        g = o.vertex_groups.new(name="head")
        g.add(range(len(o.data.vertices)), 1., "REPLACE")
        m = o.modifiers.new("esq", "ARMATURE")
        m.object = s.arm
        o.parent, o.matrix_parent_inverse = s.arm, s.arm.matrix_world.inverted()
        s.partes["cejas"] = o

    # -------------------------------------------------------------- pose de base (la usa cuerpo.py al arrancar)
    def girar(s, hueso, eje, g):
        b = s.arm.pose.bones[hueso]
        bpy.context.view_layer.update()
        p = b.matrix.translation.copy()
        b.matrix = Matrix.Translation(p) @ Matrix.Rotation(np.radians(g), 4, eje) @ Matrix.Translation(-p) @ b.matrix.copy()
        bpy.context.view_layer.update()

    def apuntar(s, hueso, hacia):
        b = s.arm.pose.bones[hueso]
        bpy.context.view_layer.update()
        q = (b.tail - b.head).normalized().rotation_difference(Vector(hacia).normalized())
        p = b.head.copy()
        b.matrix = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p) @ b.matrix
        bpy.context.view_layer.update()

    def todo(s):
        """Todos los objetos de la persona."""
        return [s.arm, s.cuerpo, *s.partes.values()]

    def ver(s, si):
        for o in s.todo():
            o.hide_render = o.hide_viewport = not si
