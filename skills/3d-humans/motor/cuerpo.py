"""El movimiento, calculado hueso por hueso: pasos con huella fija (nadie se desliza), brazos que llegan exactos, dedos, cabeza que mira y cara.

    a = Actor(h);  r = a.actuar(papel, t0, n)   ->  dict(B, M, cara, cabeza, l, r)

Espacio del cuerpo: +x = SU izquierda, -y = adelante, +z = arriba. giro: 0 mira a -Y del mundo, 90 a +X, 180 a +Y, 270 a -X.
papel = diccionario de claves [(segundo, valor)]; entre clave y clave el valor pasa suave (para quedarse quieto, repetir el valor). Todo es opcional menos ruta y giro:
    ruta (x, y) · giro grados (los dos pueden ser función de t) · andar "rara" | "normal" | "suelta" | "sigilosa" | "apurada"
    l, r        None (brazo suelto) o dict(m=muñeca, d=hacia dónde van los dedos, p=palma, c=dedos, o=codo, w=True si es punto del mundo,
                pega=hueso al que va pegado, toca=punto de la mano que llega a m, arco=desvío del camino)
    baja (cuánto baja la cadera, None = parado) · pies función(t) -> {l: (tobillo, giro, inclina, dobla), r: …} · torso, cabeza (giro, costado, adelante)
    mira        [(t, punto del mundo, función de t o None)]
    cara        {gesto: [(t, valor)]} · habla [(t, 0 o 1)] · acostado = matriz del cuerpo tirado
No sabe de guiones ni de ambientes: eso lo traduce direccion.py."""
import bisect
import math

import numpy as np
from mathutils import Matrix, Quaternion as Q, Vector

from base import FPS, X, Y, Z, giro as gr, paso as sua, suave, vago
from cara import boca

DEDOS = ("ind", "mid", "rin", "pin", "thu")
CIERRES = (4, 13, 45, 78)                                       # dedos: 4 casi rectos, 13 flojos, 78 cerrados

# ------------------------------------------------------------------ maneras de caminar
#   pies: medio ancho entre huellas al andar y parado (negativo = las piernas se cruzan) · cad: cadera (corre al costado en m, gira, cae)
#   lado: el torso se inclina hacia la pierna libre · incl: torso adelante · espalda: hombros vencidos · braz: vaivén del brazo · rebote en m
#   zancada: cuánto avanza en cada ciclo · barre: la pierna libre se abre hacia afuera (m) · alza: cuánto levanta el pie · tarda: la pierna libre se queda atrás
_N = dict(pies=(.053, .088), cad=(.022, 7.5, 4.), lado=0., incl=4., espalda=4., braz=20., rebote=.015, peso=1, zancada=1., barre=.020, alza=.045, tarda=0., agacha=0.)
ANDAR = {
    "normal": _N,
    "rara": {**_N, "pies": (-.125, .088), "cad": (.105, 13., 6.), "lado": 11., "incl": -1., "espalda": 2., "braz": 12., "rebote": .022, "zancada": 1.22, "barre": .46, "alza": .075, "tarda": .24},      # LA caminata del estilo
    "suelta": {**_N, "pies": (-.085, .088), "cad": (.080, 11., 5.), "lado": 6., "incl": 1., "braz": 24., "rebote": .02, "zancada": 1.15, "barre": .30, "alza": .09, "tarda": .16},      # igual, más suave: la del que va adelante
    "sigilosa": {**_N, "pies": (.03, .08), "cad": (.03, 5., 3.), "incl": 16., "espalda": 14., "braz": 6., "rebote": .03, "zancada": .72, "alza": .17, "tarda": .10, "agacha": .10},
    "apurada": {**_N, "incl": 9., "braz": 34., "rebote": .024, "zancada": 1.12, "alza": .08},
}


def clave(K, t, de=0.):
    """Valor suave entre claves [(t, v)]; v número o tupla."""
    if not K:
        return de
    i = bisect.bisect_right([k[0] for k in K], t) - 1
    if i < 0:
        return K[0][1]
    if i >= len(K) - 1:
        return K[-1][1]
    (ta, va), (tb, vb) = K[i], K[i + 1]
    u = sua(ta, tb, t)
    return tuple(x + (y - x) * u for x, y in zip(va, vb)) if isinstance(va, (tuple, list)) else va + (vb - va) * u


def marco(d, p):
    """Giro de una mano con los dedos hacia d y la palma hacia p."""
    d, p = Vector(d).normalized(), Vector(p)
    p = (p - d * p.dot(d)).normalized()
    return Matrix((d, p, d.cross(p))).transposed()


# ------------------------------------------------------------------ pose de partida
def _palma(h, l):
    P = h.arm.pose.bones
    a, b, c = P["hand_" + l].head, P["index_01_" + l].head, P["pinky_01_" + l].head
    n = (b - a).cross(c - a).normalized()
    return n if l == "r" else -n


def _palma_a(h, l, hacia):
    """Gira antebrazo y mano hasta que la palma mire hacia ahí."""
    P = h.arm.pose.bones

    def falta():
        e = (P["middle_01_" + l].head - P["hand_" + l].head).normalized()
        p, t = _palma(h, l), Vector(hacia)
        p, t = (p - e * p.dot(e)).normalized(), (t - e * t.dot(e)).normalized()
        return e, math.degrees(math.atan2(e.dot(p.cross(t)), p.dot(t)))
    h.girar("lowerarm_" + l, (P["hand_" + l].head - P["lowerarm_" + l].head).normalized(), falta()[1] * .5)
    h.girar("hand_" + l, *falta())


def _parado(h, cierre):
    """Brazos caídos, piernas juntas, dedos doblados `cierre` grados por falange."""
    P = h.arm.pose.bones
    pie = {l: (P["foot_" + l].tail - P["foot_" + l].head).copy() for l in "lr"}
    for l, s in (("l", 1), ("r", -1)):
        h.apuntar("thigh_" + l, (s * .03, -.05 if l == "r" else .0, -1))
        h.apuntar("calf_" + l, (s * .03, .06, -1))
        h.apuntar("foot_" + l, (pie[l].x + s * .02, pie[l].y, pie[l].z))
        h.apuntar("upperarm_" + l, (s * .20, .06, -1))
        h.apuntar("lowerarm_" + l, (s * .08, -.24, -1))
        h.apuntar("hand_" + l, (s * .02, -.22, -1))
        _palma_a(h, l, (-s, .15, 0))
        for d in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                b = P[f"{d}_{k}_{l}"]
                eje = (b.tail - b.head).normalized().cross(_palma(h, l))
                if eje.length > 1e-4:
                    h.girar(b.name, eje.normalized(), cierre * (1.15 if d in ("ring", "pinky") else 1))
    h.girar("head", (1, 0, 0), 2)


# ------------------------------------------------------------------ pasos
class Pasos:
    """Dónde está cada pie en cada cuadro. Cada huella queda fija en el piso; arranca, frena, sigue y gira en el lugar con pasitos.
    F = vueltas del ciclo (un ciclo = dos pasos) · D = parte del ciclo con el pie apoyado."""
    D = .60

    def __init__(s, P, g, pierna, AN, tob, bola, esc):
        s.AN, s.tob, s.bola, s.esc = AN, tob, bola, esc
        s.sep = [x * (max(.72, esc) if x > 0 else esc) for x in AN["pies"]]
        n = len(P)
        s.P, s.g = np.array(P, float), np.unwrap(np.radians(g))
        v = np.r_[0, np.linalg.norm(np.diff(s.P, axis=0), axis=1)] * FPS
        w = np.r_[0, abs(np.diff(s.g))] * FPS
        s.v = v = suave(v, 1.2)
        w = suave(w, 1.2)
        amp = 30 * (1 - np.exp(-v / (.95 * pierna / .85)))
        d = v / FPS / (4 * pierna * np.sin(np.radians(np.maximum(amp, 9)))) / AN["zancada"] + w / FPS / math.radians(130)
        an = (v > .05) | (w > .35)
        tr, ini = [], None                                      # tramos en marcha
        for i in range(n):
            if an[i] and ini is None:
                ini = i
            if ini is not None and (not an[i] or i == n - 1):
                if i - ini >= 4:
                    if tr and ini - tr[-1][1] < 8:
                        tr[-1] = (tr[-1][0], i)
                    else:
                        tr.append((ini, i))
                ini = None
        s.marchas = tr
        F, s.fija, act = np.full(n, .06), {}, .06
        if not tr or tr[0][0] > 1:                              # empieza parado
            s._fijar(0, act)
        for a, b in tr:                                         # cada marcha termina con los dos pies apoyados
            obj = max(0, round(d[a:b + 1].sum() * 2)) / 2
            if b < n - 1 and (np.linalg.norm(s.P[b] - s.P[a]) > .05 or abs(s.g[b] - s.g[a]) > .30):
                obj = max(obj, 1.)
            if b >= n - 1 or a <= 1:                            # entra o sale andando: no hace falta que cierre el paso
                obj = max(obj, d[a:b + 1].sum())
            cu = np.cumsum(d[a:b + 1])
            F[a:b + 1] = act + cu / max(cu[-1], 1e-9) * obj
            act += obj
            F[b + 1:] = act
            if b < n - 1:
                s._fijar(b, act)
        s.F = F
        s.q = np.clip(np.maximum(v / (.55 * pierna / .85), suave((w > .35) * 1., 2) * .42), .12, 1)
        s.anda = np.clip(v / .35, 0, 1)
        s._x = F + np.arange(n) * 1e-9

    def _fijar(s, i, f):
        for l, o in (("l", 0.), ("r", .5)):
            s.fija.setdefault((l, math.floor(f - o + 1e-7)), (float(s.P[i][0]), float(s.P[i][1]), float(s.g[i])))

    def _tobillo(s, n, l, p):
        """Tobillo en la huella n con el pie inclinado p grados (+ = talón arriba)."""
        c0 = n + (0. if l == "l" else .5) + s.D / 2
        if (l, n) in s.fija:
            (x, y, g), k = s.fija[(l, n)], 0.
        else:
            x, y, g, k = (float(np.interp(c0, s._x, c)) for c in (s.P[:, 0], s.P[:, 1], s.g, s.q))
            # la ruta sigue más allá del último cuadro: la huella se adelanta en la misma dirección
            if c0 > s._x[-1] and s.v[-1] > .05:
                pf = max(1e-6, (s.F[-1] - s.F[-6]) / 5)
                x, y = s.P[-1] + (s.P[-1] - s.P[-6]) / 5 * min(40, (c0 - s._x[-1]) / pf)
            if c0 < s._x[0] and s.v[1] > .05:
                pf = max(1e-6, (s.F[5] - s.F[0]) / 5)
                x, y = s.P[0] - (s.P[5] - s.P[0]) / 5 * min(40, (s._x[0] - c0) / pf)
        q = (1 if l == "l" else -1) * (s.sep[1] + (s.sep[0] - s.sep[1]) * min(1, max(0, (k - .3) / .6)))
        R = gr(Z, math.degrees(g))
        H = Vector((x, y, 0)) + R @ Vector((q, 0, 0))
        a = Vector((0, s.tob[0], s.tob[1]))
        c = Vector((0, s.bola if p > 0 else s.tob[0] + .045, 0))
        return H + R @ (c + gr(X, p) @ (a - c)), math.degrees(g)

    def pie(s, f, l):
        """tobillo, giro, inclinación, cuánto se dobla la punta y si apoya"""
        a = s.F[f] - (0 if l == "l" else .5)
        n = math.floor(a + 1e-7)
        r, q, AN, sg = a - n, s.q[f], s.AN, 1 if l == "l" else -1
        punta = lambda r: q * float(np.interp(r, [0, .09, .32, .46, s.D], [-15, 0, 0, 9, 36]))
        if r <= s.D:
            p = punta(r)
            A, g = s._tobillo(n, l, p)
            return A, g, p, max(0, p), True
        k = (r - s.D) / (1 - s.D)
        A, ga = s._tobillo(n, l, punta(s.D))
        B, gb = s._tobillo(n + 1, l, punta(0))
        e = sua(AN["tarda"], 1, k)
        p = q * float(np.interp(k, [0, .22, .7, 1], [36, 44, -4, -15]))
        fuera = AN["barre"] * s.esc * q * math.sin(math.pi * k ** (1. if AN["barre"] < .1 else .72))
        return (A.lerp(B, e) + Z * (AN["alza"] * s.esc * q * math.sin(math.pi * k)) + gr(Z, ga) @ Vector((sg * fuera, 0, 0)),
                ga + (gb - ga) * e + sg * fuera * 70, p, max(0, p) * (1 - k) ** 2, False)


# ------------------------------------------------------------------ actor
class Actor:
    def __init__(s, h):
        s.h, s.arm = h, h.arm
        bo = s.arm.data.bones
        s.orden = [b.name for b in bo]
        s.r = {b.name: b.matrix_local.copy() for b in bo}
        s.pa = {b.name: b.parent.name if b.parent else None for b in bo}
        s.co = {b.name: b.tail_local.copy() for b in bo}
        s.hi = {k: [j for j in s.orden if s.pa[j] == k] for k in s.orden}
        P = s.arm.pose.bones
        reposo = {b.name: b.matrix_basis.copy() for b in P}

        def soltar():
            for b in P:
                b.matrix_basis = reposo[b.name]
        es_dedo = lambda n: n[:3] in DEDOS
        _parado(h, 13)
        s.base = {b.name: (b.matrix @ s.r[b.name].inverted()).copy() for b in P}
        s.ded = []
        for c in CIERRES:
            soltar()
            _parado(h, c)
            s.ded.append({b.name: b.matrix_basis.copy() for b in P if es_dedo(b.name)})
        soltar()
        _parado(h, 4)                                           # mano plana, con los dedos juntos
        for l in "lr":
            n = _palma(h, l)
            d = (P["middle_01_" + l].head - P["hand_" + l].head).normalized()
            la = d.cross(n) * (1 if l == "r" else -1)
            for f, ab in (("index", .05), ("middle", .0), ("ring", -.05), ("pinky", -.12), ("thumb", .42)):
                for k in ("01", "02", "03"):
                    h.apuntar(f"{f}_{k}_{l}", d + la * ab + n * (.10 if f == "thumb" and k == "01" else 0.))
        s.plana = {b.name: b.matrix_basis.copy() for b in P if es_dedo(b.name)}
        soltar()
        z = [float(h.evaluada(o)[:, 2].min()) for k, o in h.partes.items() if k.startswith("shoes")]
        s.suela = -min(z) if z else 0.                          # el zapato pisa el piso (el cuerpo lo pisa descalzo)
        s.l1 = (s.r["calf_l"].translation - s.r["thigh_l"].translation).length
        s.l2 = (s.r["foot_l"].translation - s.r["calf_l"].translation).length
        s.esc = (s.l1 + s.l2) / .85                             # tamaño respecto de un adulto promedio
        s.ojos = Vector((0, h.cy, h.oz))
        mu, F = s.base_mano("r")                                # largo y grosor de la palma
        s.lm = (s.r["middle_01_r"].translation - mu).length
        gi = {g.index for g in h.cuerpo.vertex_groups if g.name in ("hand_r", "index_01_r", "middle_01_r", "ring_01_r", "pinky_01_r")}
        x = (h.V0 - np.array(mu)) @ np.array(F)
        w = np.array([sum(g.weight for g in v.groups if g.group in gi) for v in h.cuerpo.data.vertices]) * h.es_piel
        m = (w > .5) & (abs(x[:, 0] - .65 * s.lm) < .2 * s.lm) & (abs(x[:, 2]) < .02)
        s.gp = float(x[m, 1].max())
        s._puno, s._agarra = {}, {}
        r = lambda n: s.r[n].translation
        s.med = dict(hombro=r("upperarm_l").z, hombro_x=r("upperarm_l").x, cadera=r("thigh_l").z, cadera_x=r("thigh_l").x, ojos=h.oz, boca=h.bz, alto=h.top,
                     brazo=(r("lowerarm_l") - r("upperarm_l")).length + (r("hand_l") - r("lowerarm_l")).length)

    # -------------------------------------------------------------- huesos (g = deformación de cada hueso en el espacio del cuerpo)
    def cab(s, b):
        return s.g[b] @ s.r[b].translation

    def aplicar(s, b, M):
        todo = [b]
        for k in todo:
            s.g[k] = M @ s.g[k]
            todo += s.hi[k]

    def girar(s, b, q, c=None):
        c = s.cab(b) if c is None else c
        s.aplicar(b, Matrix.Translation(c) @ q.to_matrix().to_4x4() @ Matrix.Translation(-c))

    def hacia(s, b, hijo, a):
        """La articulación siguiente queda en a."""
        s.girar(b, (s.cab(hijo) - s.cab(b)).rotation_difference(a - s.cab(b)))

    @staticmethod
    def codo(a, c, l1, l2, polo):
        """Rodilla o codo entre a y c, doblando hacia polo."""
        d = c - a
        L = min(d.length, (l1 + l2) * .9985)
        u = d.normalized()
        k = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
        polo = (polo - u * polo.dot(u)).normalized()
        return a + u * k + polo * math.sqrt(max(0, l1 * l1 - k * k)), a + u * L

    # -------------------------------------------------------------- manos
    def palma(s, l):
        a, b, c = s.cab("hand_" + l), s.cab("index_01_" + l), s.cab("pinky_01_" + l)
        n = (b - a).cross(c - a).normalized()
        return n if l == "r" else -n

    def base_mano(s, l):
        """Muñeca y marco (dedos, palma, costado) de la mano en reposo."""
        mu = s.r["hand_" + l].translation
        n = (s.r["index_01_" + l].translation - mu).cross(s.r["pinky_01_" + l].translation - mu).normalized()
        return mu, marco(s.r["middle_01_" + l].translation - mu, n if l == "r" else -n)

    def _cadena(s, l, D):
        """Dedos dibujados por dirección de cada falange, en el marco de la mano."""
        mu, F = s.base_mano(l)
        o = {}
        for f, vs in D.items():
            M, pa = s.r["hand_" + l].copy(), "hand_" + l
            for k, v in vs:
                b = f"{f}_{k}_{l}"
                M0 = M @ s.r[pa].inverted() @ s.r[b]
                q = (M0.to_3x3() @ Y).normalized().rotation_difference((F @ Vector(v)).normalized())
                R = q.to_matrix() @ M0.to_3x3()
                o[b] = (M0.to_3x3().inverted() @ R).to_quaternion()
                M, pa = Matrix.Translation(M0.translation) @ R.to_4x4(), b
        return o

    def puno(s, l):
        if l not in s._puno:
            la = 1 if l == "r" else -1
            D = {f: (("01", (.22, .97, ab * la)), ("02", (-.93, .36, ab * .3 * la)), ("03", (-.55, -.83, 0))) for f, ab in (("index", .03), ("middle", .02), ("ring", .0), ("pinky", -.04))}
            D["thumb"] = (("01", (.50, .74, .44 * la)), ("02", (.50, .52, -.69 * la)), ("03", (.05, .16, -.98 * la)))
            s._puno[l] = s._cadena(l, D)
        return s._puno[l]

    def agarra(s, l):
        """Pulgar que cruza por delante de lo que se sostiene."""
        if l not in s._agarra:
            la = 1 if l == "r" else -1
            s._agarra[l] = s._cadena(l, {"thumb": (("01", (.42, .84, .34 * la)), ("02", (.80, .50, -.33 * la)), ("03", (.80, .20, -.56 * la)))})
        return s._agarra[l]

    def dedo(s, b, c):
        """Giro y lugar de una falange. c: grados · "abierta" · "plana" · "puño" · "agarra" · dict por dedo (ind, mid, rin, pin, thu)"""
        if isinstance(c, dict):
            c = c.get(b[:3], 13)
        tr = s.ded[0][b].translation
        if c == "abierta":
            return Q(), tr
        if c == "plana":
            return s.plana[b].to_quaternion(), tr
        if c == "puño":
            return s.puno(b[-1])[b], tr
        if c == "agarra":
            return s.agarra(b[-1]).get(b) or s.dedo(b, 13)[0], tr
        i = min(len(CIERRES) - 2, max(0, bisect.bisect_right(CIERRES, c) - 1))
        u = min(1, max(0, (c - CIERRES[i]) / (CIERRES[i + 1] - CIERRES[i])))
        return s.ded[i][b].to_quaternion().slerp(s.ded[i + 1][b].to_quaternion(), u), tr

    def punta(s, l, dedo, c):
        """Dónde queda la yema de un dedo respecto de la muñeca, en el marco (dedos, palma, costado)."""
        mu, F = s.base_mano(l)
        M, pa = s.r["hand_" + l].copy(), "hand_" + l
        for k in ("01", "02", "03"):
            b = f"{dedo}_{k}_{l}"
            q, tr = s.dedo(b, c)
            M, pa = M @ s.r[pa].inverted() @ s.r[b] @ Matrix.LocRotScale(tr, q, None), b
        return F.transposed() @ (M @ Vector((0, (s.co[pa] - s.r[pa].translation).length, 0)) - mu)

    def brazo(s, l, W, hd, pa, k, polo=None):
        """Muñeca en W, dedos hacia hd y palma hacia pa, con fuerza k. La clavícula acompaña: si no, el hombro se descalza."""
        cl, b, a, m = "clavicle_" + l, "upperarm_" + l, "lowerarm_" + l, "hand_" + l
        sg = 1 if l == "l" else -1
        mu = s.cab(m)
        q0 = marco(s.cab("middle_01_" + l) - mu, s.palma(l)).to_quaternion()
        qd = q0.slerp(marco(hd, pa).to_quaternion(), k)
        mt = mu.lerp(W, k) + Vector((sg * .03, -.05, 0)) * math.sin(math.pi * k)
        ho, co = s.cab(b), s.cab(a)
        l1, l2 = (co - ho).length, (mu - co).length
        po = (co - ho).normalized().lerp(Vector(polo or (sg * .55, .45, -.85)).normalized(), k)
        for v_ in range(2):
            K, M_ = s.codo(ho, mt, l1, l2, po)
            u, v = (K - ho).normalized(), (mt - ho) / (l1 + l2)
            if v_ == 0:
                sube = 24 * max(0., u.z + .62) / 1.62 + 9 * max(0., v.z)
                ade = 13 * max(0., -v.y) + 16 * max(0., -v.x * sg)
                s.girar(cl, Q().slerp(gr(Y, -sg * sube) @ gr(Z, -sg * ade), k))
                ho = s.cab(b)
        s.hacia(b, a, K)
        s.hacia(a, m, M_)
        e = (s.cab(m) - s.cab(a)).normalized()                  # el antebrazo reparte el giro de la mano
        pl, ab = s.palma(l), qd @ Y
        pl, ab = pl - e * pl.dot(e), ab - e * ab.dot(e)
        g = math.atan2(e.dot(pl.cross(ab)), pl.dot(ab)) if min(pl.length, ab.length) > .15 else 0.
        s.girar(a, Q(e, max(-1.4, min(1.4, g)) * .55))
        s.girar(m, qd @ marco(s.cab("middle_01_" + l) - s.cab(m), s.palma(l)).to_quaternion().inverted())

    def _mano(s, K, t, Mi, fijo=None):
        """Muñeca, dedos, palma, fuerza, cierres y codo en el segundo t. fijo = dedos cerrados sobre lo que lleva."""
        if not K:
            return None
        c0 = fijo or 13
        i = max(0, bisect.bisect_right([k[0] for k in K], t) - 1)
        a, b = K[i], K[min(i + 1, len(K) - 1)]
        u = sua(a[0], b[0], t) if b[0] > a[0] else 0.
        R = Mi.to_3x3()

        def val(v):
            if v is None:
                return None
            f = lambda x: Vector(x(t) if callable(x) else x)
            m, d, p = f(v["m"]), f(v["d"]).normalized(), f(v["p"])
            if v.get("pega"):                                   # el gesto va pegado a un hueso (medido en reposo): se mueve con él
                G = s.g[v["pega"]]
                m, d, p = G @ m, G.to_3x3() @ d, G.to_3x3() @ p
            p = (p - d * p.dot(d)).normalized()
            if v.get("toca"):                                   # m es el punto que toca la yema del índice (o la palma), no la muñeca
                y = v["toca"]
                m = m - marco(d, p) @ Vector(y)
            return (Mi @ m, R @ d, R @ p) if v.get("w") else (m, d, p)
        va, vb = val(a[1]), val(b[1])
        ca, cb = (c0 if x[1] is None else fijo or x[1].get("c", 10) for x in (a, b))
        if va is None and vb is None:
            return None
        ka, kb = float(va is not None), float(vb is not None)
        oa, ob = ((x[1] or {}).get("o") for x in (a, b))
        va, vb, oa, ob = va or vb, vb or va, oa or ob, ob or oa
        arco = Vector((b[1] or a[1] or {}).get("arco", (0, 0, 0))) * (math.sin(math.pi * u) if b is not a else 0.)
        qm = marco(va[1], va[2]).to_quaternion().slerp(marco(vb[1], vb[2]).to_quaternion(), u)
        return va[0].lerp(vb[0], u) + arco, qm @ X, qm @ Y, ka + (kb - ka) * u, ca, cb, u, tuple(p + (q - p) * u for p, q in zip(oa, ob)) if oa else None

    # -------------------------------------------------------------- la actuación
    def actuar(s, pa, t0, n, vis=None, env=None, pre=10):
        """pre = cuadros de antes: la escena arranca ya en movimiento."""
        AN, esc = ANDAR[pa.get("andar", "normal")], s.esc
        T = [t0 + (i - pre) / FPS for i in range(n + pre)]
        N = len(T)
        at = lambda k, t, de=0.: clave(pa.get(k), t, de)
        ruta, gi = ([pa[k](t) if callable(pa[k]) else at(k, t) for t in T] for k in ("ruta", "giro"))
        cu = lambda t: max(0, round(t * FPS))
        ens = suave([env[min(len(env) - 1, cu(t))] * at("habla", t) if env is not None and t >= t0 else 0. for t in T], 4)
        tb, L = s.r["foot_l"].translation, s.l1 + s.l2
        s.pas = pas = Pasos(ruta, gi, L, AN, (tb.y, tb.z + s.suela), s.r["ball_l"].translation.y, esc)
        # cadera: corre, gira y cae con cada paso; quieto, descansa el peso en una pierna
        quieto = suave(1 - (pas.anda > .15) * 1., 7)
        hb = pa.get("baja")
        cad = []
        for f, t in enumerate(T):
            k, w, va = pas.anda[f], 2 * math.pi * (pas.F[f] - pas.D / 2), 1 + .16 * vago(t, 1)
            st = AN["peso"] * quieto[f] * (.75 + .5 * vago(t * .45, 2)) * (0 if hb and clave([(a, 0. if b is None else 1.) for a, b in hb], t) > .5 or pa.get("firme") else 1)
            cad.append((k, esc * (AN["cad"][0] * k * math.cos(w) + .026 * st), AN["cad"][1] * k * va * math.sin(w) + 4 * st, -AN["cad"][2] * k * va * math.cos(w - .25) - 3. * st, 2. * k, esc * (AN["rebote"] * k * (1 + math.cos(2 * w - math.pi)) / 2 + AN["agacha"] * k)))
        cad = np.stack([suave(c, 2) for c in np.array(cad).T], 1)
        MS = [Matrix.Translation((*ruta[f], s.suela)) @ Matrix.Rotation(math.radians(gi[f]), 4, "Z") for f in range(N)]      # de pie
        MM = [Matrix(pa["acostado"]) for _ in T] if pa.get("acostado") else MS                                               # donde queda de verdad
        if pa.get("sube"):
            MM = MS = [Matrix.Translation((0, 0, at("sube", t))) @ m for t, m in zip(T, MS)]
        pie = [{l: pas.pie(f, l) for l in "lr"} for f in range(N)]
        if pa.get("sube"):
            pie = [{l: (v[0] + Z * at("sube", T[f]), *v[1:]) for l, v in p.items()} for f, p in enumerate(pie)]
        if pa.get("pies"):
            for f, t in enumerate(T):
                for l, v in (pa["pies"](t) or {}).items():
                    k, a = v[4] if len(v) > 4 else 1., pie[f][l]
                    pie[f][l] = (a[0].lerp(Vector(v[0]), k), *(a[j] + (v[j] - a[j]) * k for j in (1, 2, 3)), True)
        baja = np.full(N, -.014 * esc)                          # lo justo para que las dos piernas lleguen
        c = s.r["pelvis"].translation
        for f in range(N):
            k, sx, ya, ro, cp, rb = cad[f]
            R = gr(Z, ya) @ gr(Y, ro) @ gr(X, cp)
            for l in "lr":
                ho = MS[f] @ (c + R @ (s.r["thigh_" + l].translation - c) + Vector((sx, 0, 0)))
                P = pie[f][l][0]
                baja[f] = max(baja[f], ho.z - P.z - math.sqrt(max(1e-4, (L * .994) ** 2 - (ho.xy - P.xy).length_squared)))
        baja = suave([baja[max(0, f - 2):f + 3].max() for f in range(N)], 1.6) + cad[:, 5]
        if hb:
            si, va = [(a, 0. if b is None else 1.) for a, b in hb], [(a, b) for a, b in hb if b is not None]
            baja = np.array([b + (clave(va, t) - b) * clave(si, t) for b, t in zip(baja, T)])
        if pa.get("dobla"):                                      # afloja las rodillas (se suma a lo demás)
            baja = baja + np.array([pa["dobla"](t) for t in T])
        # mirada: los ojos llegan primero y la cabeza va detrás
        mk = pa.get("mira") or [(T[0], None)]
        ts = [k[0] for k in mk]

        def angulo(p, f, t):
            if p is None:
                return np.array((0., 4.))
            p = Vector(p(t) if callable(p) else p)
            o = MM[f] @ (s.ojos + Vector((0, 0, -baja[f])))
            d = MM[f].inverted().to_3x3() @ (p - o)
            return np.array((math.degrees(math.atan2(d.x, -d.y)), math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))))
        MI = np.zeros((N, 2))
        for f, t in enumerate(T):
            i = max(0, bisect.bisect_right(ts, t) - 1)
            a, b = angulo(mk[max(0, i - 1)][1], f, t), angulo(mk[i][1], f, t)
            if abs(a[0]) < 175:
                b[0] = a[0] + (b[0] - a[0] + 180) % 360 - 180
            MI[f] = a + (b - a) * sua(ts[i], ts[i] + .42, t)
        MI = np.clip(MI, (-72, -40), (72, 40))
        MI = np.stack([suave(MI[:, 0], 2.), suave(MI[:, 1], 2.)], 1)
        # parpadeo: al cambiar la mirada y cada tanto
        rg = np.random.default_rng(sum(map(ord, s.h.n)) + int(t0 * 10))
        par, gol, tp = np.zeros(N), [k for k in ts if k > T[0]], T[0] + rg.uniform(.5, 2.4)
        while tp < T[-1]:
            gol.append(tp)
            tp += rg.uniform(2.2, 4.4)
        ojo = pa.get("cara", {}).get("ojo_l")
        if not pa.get("sin_parpadeo"):
            for g in gol:
                if ojo and max(clave(ojo, g + d) for d in (-.25, 0, .25)) > .3:    # con los ojos como platos no parpadea
                    continue
                for j, v in enumerate((.5, 1, 1, .75, .4, .1)):
                    i = min(N - 1, max(0, round((g - T[0]) * FPS) + j))
                    par[i] = max(par[i], v)

        B, CA, s.cabezas, s.torsos = np.zeros((N, len(s.orden), 4, 4)), [], [], []
        MA = {l: np.zeros((N, 4, 4)) for l in "lr"}
        s.lejos, s.resbala, corta, ant = {}, 0., -9., {}
        ESP = (("spine_01", .3), ("spine_02", .35), ("spine_03", .35))
        for f, t in enumerate(T):
            s.t, s.f = t, f
            s.g = {k: v.copy() for k, v in s.base.items()}
            k, sx, ya, ro, cp, rb = cad[f]
            w = 2 * math.pi * (pas.F[f] - pas.D / 2)
            s.fase = w
            s.MMi = Mi = MM[f].inverted()
            to = at("torso", t, (0., 0., 0.))
            R = gr(Z, ya) @ gr(Y, ro) @ gr(X, cp + to[2] * .30)
            s.aplicar("Root", Matrix.Translation((sx, -at("adel", t) - .010 * k * math.sin(2 * w), -baja[f])) @ Matrix.Translation(c) @ R.to_matrix().to_4x4() @ Matrix.Translation(-c))
            res = math.sin(t * 1.9 + len(s.h.n))                # respira
            la = AN["lado"] * k * math.cos(w - .1)
            for b, u in ESP:
                s.girar(b, gr(Z, (-ya * 1.85 + to[0]) * u))
                s.girar(b, gr(Y, (-ro * 1.45 + 1.3 * k * vago(t, 5) + .8 * vago(t * .7, 9) + to[1] - la) * u))
                s.girar(b, gr(X, ((AN["incl"] - 2 + 1.6 * math.cos(2 * w + .9) + 1.2 * vago(t, 3)) * k + .7 * res + 1.2 * ens[f] + to[2] * .70) * u))
            es = AN["espalda"]
            s.girar("spine_03", gr(X, es * (.6 + .4 * k)))
            s.girar("neck_01", gr(X, es * .25))
            s.girar("head", gr(X, -(es * .85 + (AN["incl"] - 1) * k * .8 + 1.1 * k * math.cos(2 * w + .2) + to[2])))
            s.girar("neck_01", gr(Y, la * .45 - to[1] * .3))
            s.girar("head", gr(Y, la * .45 - to[1] * .35 + 1.4 * k * math.cos(w - .7)))
            su = at("cabeza", t, (0., 0., 0.))
            gy = MI[f, 0] + su[0] + 1.5 * vago(t * .8, 11)
            ax = MI[f, 1] + su[2] + 3. * ens[f] + 1.2 * vago(t, 13)
            eje = Q(Z, math.radians(gy)) @ X
            for b, u in (("spine_03", .16), ("neck_01", .30), ("head", .54)):
                s.girar(b, gr(Z, gy * u))
            s.girar("neck_01", Q(eje, math.radians(ax * .35)))
            s.girar("head", Q(eje, math.radians(ax * .65 - 1.5 * k)))
            s.girar("head", Q(eje.cross(Z), math.radians(su[1] + 1.6 * vago(t * .6, 17))))
            for _ in range(2):                                  # se mide hacia dónde quedó la cara y se corrige
                d = s.g["head"].to_3x3() @ Vector((0, -1, 0))
                eg, ep = gy - math.degrees(math.atan2(d.x, -d.y)), ax - math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))
                for b, u in (("neck_01", .35), ("head", .65)):
                    s.girar(b, gr(Z, eg * u))
                    s.girar(b, Q(eje, math.radians(ep * u)))
            # ojos
            i = max(0, bisect.bisect_right(ts, t) - 1)
            oj, Ri = s.g["head"] @ s.ojos, s.g["head"].to_3x3().inverted()

            def al_ojo(p):
                if p is None:
                    return np.zeros(2)
                v = Ri @ (Mi @ Vector(p(t) if callable(p) else p) - oj)
                return np.array((math.degrees(math.atan2(v.x, -v.y)), math.degrees(math.atan2(v.z, math.hypot(v.x, v.y)))))
            o0, o1 = (np.clip(al_ojo(mk[j][1]), (-27, -14), (27, 14)) for j in (max(0, i - 1), i))
            ojo = o0 + (o1 - o0) * sua(ts[i] - .02, ts[i] + .12, t)
            # piernas y brazos sueltos
            Mp = MS[f].inverted()
            for l, sg in (("l", 1), ("r", -1)):
                P, ga, p, pt, ap = pie[f][l]
                ta, dg, ho = Mp @ P, ga - gi[f], s.cab("thigh_" + l)
                corta = max(corta, (ta - ho).length - L)
                K, C = s.codo(ho, ta, s.l1, s.l2, gr(Z, dg * .6 + sg * 3) @ Vector((0, -1, 0)))
                s.hacia("thigh_" + l, "calf_" + l, K)
                s.hacia("calf_" + l, "foot_" + l, C)
                for b, qd in (("foot_" + l, gr(Z, dg + sg * 5) @ gr(X, p)), ("ball_" + l, gr(Z, dg + sg * 5) @ gr(X, p - pt))):
                    s.girar(b, qd @ s.g[b].to_quaternion().inverted())
                x = (MS[f] @ s.cab("ball_" + l)).xy
                if f > pre and ap and p >= 0 and l in ant and not pa.get("pies"):
                    s.resbala = max(s.resbala, (x - ant[l]).length)
                ant.pop(l, None)
                if ap and p >= 0:
                    ant[l] = x
                fa, fb, fc = (math.sin(2 * math.pi * (pas.F[f] - r - (0 if l == "l" else .5)) + 1.57) for r in (.06, .11, .16))
                br = AN["braz"] * (1 + .18 * vago(t, 7 + sg)) * (1.08 if sg < 0 else .92)      # el brazo va con la pierna contraria
                s.girar("clavicle_" + l, gr(Y, sg * 2.5))
                s.girar("upperarm_" + l, gr(X, (br * fa - 3) * k + 1.0 * res))
                s.girar("upperarm_" + l, gr(Z, -sg * 7 * max(0, -fa) * k))
                s.girar("upperarm_" + l, gr(Y, -sg * (3 + abs(la) * .8)))
                s.girar("lowerarm_" + l, gr(X, -(15 - 12 * fb) * k))
                s.girar("hand_" + l, gr(X, -8 * fc * k))
            # manos con algo que hacer
            ce = {}
            for l in pa.get("orden", "lr"):
                fijo = pa.get("cierre", {}).get(l)
                r = s._mano(pa.get(l), t, Mi, fijo)
                ce[l] = (fijo or 13, fijo or 13, 0.)
                if r is None:
                    continue
                W, hd, pl, kk, ca, cb, u, po = r
                ce[l] = (ca, cb, u)
                if kk > 1e-3:
                    s.brazo(l, W, hd, pl, kk, po)
                    d = (s.cab("hand_" + l) - W).length
                    if kk > .99 and f >= pre and d > s.lejos.get(l, (.03,))[0]:
                        s.lejos[l] = (round(d, 3), round(t - t0, 2))
            s.codos = {l: s.cab("lowerarm_" + l).copy() for l in "lr"}      # para la mano que sostiene el otro codo: el del cuadro anterior
            for l in "lr":
                MA[l][f] = np.array(MM[f] @ s.g["hand_" + l] @ s.r["hand_" + l])
            for i, b in enumerate(s.orden):
                p = s.pa[b]
                if p and b[:3] in DEDOS:
                    ca, cb, u = ce[b[-1]]
                    (q1, tr), (q2, _) = s.dedo(b, ca), s.dedo(b, cb)
                    B[f, i] = np.array(Matrix.LocRotScale(tr, q1.slerp(q2, u), None))
                else:
                    m = s.g[b] @ s.r[b]
                    B[f, i] = np.array(s.r[b].inverted() @ (s.r[p] @ (s.g[p] @ s.r[p]).inverted() @ m if p else m))
            s.cabezas.append(MM[f] @ s.g["head"])
            s.torsos.append(MM[f] @ s.g["spine_03"])
            # cara
            v = {g: clave(K, t) for g, K in pa.get("cara", {}).items()}
            h_ = at("habla", t)
            if h_ > 0 and vis is not None and t >= t0:
                for g, x in boca(vis[min(len(vis) - 1, cu(t))]).items():
                    v[g] = v.get(g, 0) * (1 - .4 * h_) + x * h_
                for g in ("ceja_l", "ceja_r"):
                    v[g] = v.get(g, 0) + .25 * ens[f]
            pp = max(par[f] * (1 - min(1, max(v.get("cierra_l", 0), 0))), 0)
            for g in ("cierra_l", "cierra_r"):
                v[g] = max(pp, v.get(g, 0)) if pp > 0 or v.get(g, 0) > 0 else -s.h.r.get("parpado", 0.)
            for g in ("ojo_l", "ojo_r"):
                v[g] = v.get(g, 0) * (1 - pp)
            CA.append({**v, "mira_x": math.tan(math.radians(ojo[0])) / .309, "mira_z": math.tan(math.radians(ojo[1])) / .309, "brillo": at("brillo", t)})
        s.corta = corta
        cz = pre
        return dict(B=B[cz:], M=np.array([np.array(m) for m in MM[cz:]]), cara=CA[cz:], l=MA["l"][cz:], r=MA["r"][cz:], cabeza=s.cabezas[cz:], torso=s.torsos[cz:],
                    avisos=dict(resbala=round(s.resbala, 4), pierna=round(corta, 3), manos=s.lejos))

    def poner(s, r, f):
        """Pone a la persona como está en el cuadro f de una actuación."""
        for b, m in zip(s.orden, r["B"][f]):
            s.arm.pose.bones[b].matrix_basis = Matrix(m)
        s.arm.matrix_world = Matrix(r["M"][f])
