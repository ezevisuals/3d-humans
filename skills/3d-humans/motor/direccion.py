"""Traduce una toma del guion (lugares, poses, gestos, miradas) a los números que entienden cuerpo.py y camara.py.
El detalle de cada campo está en docs/ESCENA.md."""
import math

import numpy as np
from mathutils import Matrix, Vector

import gestos as G
import objetos as O
from base import FPS, Z, giro as gr, paso
from cara import EXPRESIONES, FUERZA_PARPADO
from cuerpo import ANDAR
from proyecto import buscar

VEL = dict(normal=1.25, rara=1.20, suelta=1.25, sigilosa=.62, apurada=2.0)      # m/s
DEDOS_TEL, DEDOS_PUNO = G.SOSTIENE, 58


class Error(SystemExit):
    pass


def rumbo(d):
    """Vector -> giro en grados (0 mira a -y)."""
    return math.degrees(math.atan2(d[0], -d[1]))


class Toma:
    """Una toma ya ubicada en el tiempo, con su ambiente y su gente."""

    def __init__(s, esc, q):
        s.esc, s.q, s.n, s.t0 = esc, q, q["n"], q["f0"] / FPS
        s.dur = s.n / FPS
        a = q.get("ambiente") or (next(iter(esc.ambientes)) if esc.ambientes else None)
        if a not in esc.ambientes:
            raise Error(f"TOMA {q['i']}: el ambiente '{a}' no está en AMBIENTES ({', '.join(esc.ambientes)})")
        s.amb = esc.ambientes[a]
        s.actores = q.get("actores", {})
        for k in s.actores:
            if k not in esc.gente:
                raise Error(f"TOMA {q['i']}: '{k}' no está en ELENCO ({', '.join(esc.gente)})")
        s.R, s.cam, s.cosas, s.lleva, s._cam_f = {}, None, {}, {}, {}
        for i, o in enumerate(q.get("objetos", [])):
            s.cosas[o.get("nombre", o["que"])] = o
        s.beso = {}

    # -------------------------------------------------------------- tiempos
    def seg(s, x):
        """Número = segundos desde el comienzo de la toma · "fin" · palabras de la voz -> segundo absoluto."""
        if isinstance(x, str):
            if x == "fin":
                return s.t0 + s.dur
            t = buscar(s.esc.palabras, x, s.t0 - .1)
            if t is None or t > s.t0 + s.dur + .5:
                raise Error(f"TOMA {s.q['i']}: no encuentro «{x}» en la voz de esta toma")
            return t
        return s.t0 + float(x)

    @staticmethod
    def es_linea(v):
        return isinstance(v, list) and v and isinstance(v[0], tuple) and len(v[0]) == 2

    def linea(s, v, dur, conv=lambda x: x):
        """Valor fijo o [(cuándo, valor), …] -> claves con un cambio suave de `dur` segundos en cada una."""
        if not s.es_linea(v):
            return [(-99., conv(v)), (9999., conv(v))]
        K, ant = [], None
        for i, (t, x) in enumerate(v):
            x = conv(x)
            if i == 0:
                K = [(-99., x)]
            else:
                t = s.seg(t)
                K += [(max(t, K[-1][0] + 1e-3), ant), (max(t, K[-1][0]) + dur, x)]
            ant = x
        return K + [(9999., ant)]

    # -------------------------------------------------------------- lugares y recorridos
    def lugar(s, v, quien=None):
        """Nombre de un lugar, (x, y), (x, y, giro) o relación con otra persona -> función t -> (x, y, giro), extras."""
        if isinstance(v, str):
            if v not in s.amb.lugares:
                raise Error(f"TOMA {s.q['i']}: el ambiente '{s.amb.nombre}' no tiene el lugar '{v}'. Hay: {', '.join(sorted(s.amb.lugares))}")
            v = s.amb.lugares[v]
        if isinstance(v[0], str):                               # ("frente", "hombre", distancia[, al costado])
            rel, otro, d = v[0], v[1], v[2] if len(v) > 2 else .9
            c = v[3] if len(v) > 3 else 0.
            de = s.camino(otro)
            dx, dy, g = {"frente": (c, -d, 180), "detras": (c, d, 0), "izquierda": (d, c, 0), "derecha": (-d, c, 0)}[rel]

            def f(t):
                x, y, a = de(t)
                p = gr(Z, a) @ Vector((dx, dy, 0))
                return x + p.x, y + p.y, a + g
            return f, {}
        x, y = v[:2]
        a = v[2] if len(v) > 2 and v[2] is not None and not isinstance(v[2], dict) else 0.
        return (lambda t: (x, y, a)), next((k for k in v if isinstance(k, dict)), {})

    def camino(s, n):
        """t -> (x, y, giro) de una persona."""
        if n in s._cam_f:
            return s._cam_f[n]
        if n not in s.actores:
            raise Error(f"TOMA {s.q['i']}: '{n}' no está en esta toma")
        s._cam_f[n] = lambda t: (0., 0., 0.)                    # corta las relaciones en círculo
        p = s.actores[n]
        f, ex = s.lugar(p.get("en", "centro" if "centro" in s.amb.lugares else (0, 0, 0)))
        s.extras = getattr(s, "extras", {})
        s.extras[n] = ex
        if p.get("va"):
            f = s._andando(p, f)
        g = p.get("giro")
        if g is not None:
            f0 = f
            K = s.linea(g, p.get("giro_dur", .7), lambda x: x)

            def hacia(x, t):
                if isinstance(x, str) and x in s.actores:
                    a, b = f0(t), s.camino(x)(t)
                    return rumbo((b[0] - a[0], b[1] - a[1]))
                if x == "camara":
                    c = s.cam["pos"][0] if s.cam else Vector((0, -5, 0))
                    a = f0(t)
                    return rumbo((c[0] - a[0], c[1] - a[1]))
                return float(x)

            def f(t):
                x, y, _ = f0(t)
                i = max(0, sum(k[0] <= t for k in K) - 1)
                a, b = K[i], K[min(i + 1, len(K) - 1)]
                ga, gb = hacia(a[1], t), hacia(b[1], t)
                gb = ga + (gb - ga + 180) % 360 - 180
                return x, y, ga + (gb - ga) * (paso(a[0], b[0], t) if b[0] - a[0] < 90 else 0.)
        b = s.beso.get(n)
        if b:
            f1 = f

            def f(t):
                x, y, a = f1(t)
                k = b["k"](t)
                return x + b["d"].x * k, y + b["d"].y * k, a
        s._cam_f[n] = f
        return f

    def _andando(s, p, f):
        """Recorrido a paso parejo: va="lugar" o va=[lugar, lugar…]. desde/llega = cuándo sale y cuándo llega (si no, a su paso natural)."""
        va = p["va"]
        P = [Vector(f(s.t0)[:2])] + [Vector(s.lugar(v)[0](s.t0)[:2]) for v in (va if isinstance(va, list) else [va])]
        L = [0.]
        for a, b in zip(P, P[1:]):
            L.append(L[-1] + (b - a).length)
        if L[-1] < .02:
            return f
        sale = s.seg(p["sale"]) if "sale" in p else s.t0 - .7   # sin "sale", ya viene caminando
        v = p.get("velocidad", VEL.get(p.get("camina", "rara"), 1.2))
        if "llega" in p:
            v = L[-1] / max(.2, s.seg(p["llega"]) - sale)
        elif "sale" not in p:
            P[0] = P[0] - (P[1] - P[0]).normalized() * v * .7   # en el primer cuadro está justo en su lugar
            L = [0.] + [x + v * .7 for x in L[1:]]
        ts = np.arange(sale - 1.5, s.t0 + s.dur + 2, 1 / FPS)
        d = np.clip((ts - sale) * v, 0, L[-1])
        k = np.exp(-.5 * (np.arange(-12, 13) / 4.) ** 2)
        d = np.convolve(np.pad(d, 12, "edge"), k / k.sum(), "valid")
        X, Y = (np.interp(d, L, [q[i] for q in P]) for i in (0, 1))
        X, Y = (np.convolve(np.pad(c, 12, "edge"), k / k.sum(), "valid") for c in (X, Y))
        dx, dy = np.gradient(X), np.gradient(Y)
        an = np.unwrap(np.arctan2(dx, -dy))
        quieto = np.hypot(dx, dy) < 1e-3
        an = np.interp(ts, ts[~quieto], an[~quieto]) if (~quieto).any() else an
        if p.get("de_espaldas"):
            an = an + math.pi
        g0 = f(s.t0)[2]
        an = np.degrees(an)
        if "sale" in p:                                         # arranca mirando como estaba
            a1 = an[0]
            g0 = a1 + (g0 - a1 + 180) % 360 - 180
            an = np.array([g0 + (a - g0) * paso(sale - .35, sale + .25, t) for a, t in zip(an, ts)])
        return lambda t: (float(np.interp(t, ts, X)), float(np.interp(t, ts, Y)), float(np.interp(t, ts, an)))

    # -------------------------------------------------------------- puntos del mundo
    PARTES = dict(ojos="cabeza", boca="cabeza", nariz="cabeza", cara="cabeza", menton="cabeza", cabeza="cabeza", coronilla="cabeza", pecho="torso", hombro_l="torso", hombro_r="torso", espalda="torso")

    def punto(s, v, parte="ojos"):
        """"hombre", "hombre.boca", "hombre.mano_der", "camara", un objeto, un lugar o (x, y, z) -> función t -> punto."""
        if callable(v):
            return v
        if not isinstance(v, str):
            q = Vector(v)
            return lambda t: q
        if v == "camara":
            return lambda t: Vector(s.cam["pos"][s._f(t)]) if s.cam else Vector((0, -5, 1.6))
        n, _, p = v.partition(".")
        if n in s.actores:
            p = {"hombro": "hombro_l", "hombro_der": "hombro_r", "hombro_izq": "hombro_l", "mano_izq": "mano_l", "mano_der": "mano_r", "telefono": "lleva", "pantalla": "lleva"}.get(p, p) or parte
            a, h = s.esc.gente[n]["actor"], s.esc.gente[n]["h"]
            if p == "lleva" and n in s.lleva:
                l, _, H = s.lleva[n][0]
                v = s.lleva[n][0][1]
                return lambda t: O.donde(a, s.R[n], l, v, H, s._f(t)) @ Vector((0, 0, v["alto"] / 2 if H is None else 0)) if n in s.R else s._aprox(n, "pecho", t)
            if p[:5] == "mano_":
                q = a.r["hand_" + p[-1]].inverted() @ ((a.r["hand_" + p[-1]].translation + a.r["middle_01_" + p[-1]].translation) / 2)
                return lambda t: Matrix(s.R[n][p[-1]][s._f(t)]) @ q if n in s.R else s._aprox(n, "pecho", t)
            hz = a.r["upperarm_l"].translation
            R = dict(ojos=Vector((0, h.oy, h.oz)), boca=h.labios, nariz=h.nariz, cara=Vector((0, h.cy - .02, (h.oz + h.bz) / 2)), menton=h.menton, cabeza=Vector((0, h.cy, h.oz)), coronilla=Vector((0, h.cy, h.top)),
                     pecho=Vector((0, hz.y - .11, hz.z - .16)), espalda=Vector((0, hz.y + .12, hz.z - .10)), hombro_l=Vector((hz.x * .88, hz.y, hz.z + .055)), hombro_r=Vector((-hz.x * .88, hz.y, hz.z + .055)))
            if p == "pies":
                return lambda t: Vector((*s.camino(n)(t)[:2], .05))
            if p not in R:
                raise Error(f"TOMA {s.q['i']}: no conozco la parte '{p}' de {n}. Hay: {', '.join(R)}, mano_der, mano_izq, pies, telefono")
            q = R[p]
            return lambda t: s.R[n][s.PARTES[p]][s._f(t)] @ q if n in s.R else s._aprox(n, p, t)
        if n in s.cosas:
            q = Vector(s.sitio(s.cosas[n])[0]) + Vector((0, 0, .07))
            return lambda t: q
        if n in s.amb.lugares:
            x = s.amb.lugares[n]
            q = Vector((x[0], x[1], 1.5))
            return lambda t: q
        if n in ("frente", "arriba", "abajo"):
            return None
        raise Error(f"TOMA {s.q['i']}: no sé qué es '{v}' (persona, objeto, lugar o punto)")

    def _f(s, t):
        return min(s.n - 1, max(0, round((t - s.t0) * FPS)))

    def _aprox(s, n, p, t):
        a = s.esc.gente[n]["actor"]
        x, y, _ = s.camino(n)(t)
        z = a.med["ojos"] if s.PARTES.get(p) == "cabeza" else a.med["hombro"] - .1
        return Vector((x, y, z))

    def sitio(s, o):
        """Dónde va un objeto: en = (x, y, z), un lugar (se apoya en su altura) o un lugar con sobre=altura."""
        e = o.get("en", (0, 0, 0))
        if isinstance(e, str):
            x = s.amb.lugares[e]
            ex = next((k for k in x if isinstance(k, dict)), {})
            e = (x[0], x[1], o.get("sobre", ex.get("alto", 0.)))
        elif len(e) == 2:
            e = (*e, o.get("sobre", 0.))
        return e, o.get("giro", 0.)

    # -------------------------------------------------------------- de lo que dice el guion al papel de cada uno
    def papel(s, n):
        p, a = s.actores[n], s.esc.gente[n]["actor"]
        cam = s.camino(n)
        ex = s.extras[n]
        x, y, g0 = cam(s.t0)
        va = bool(p.get("va"))
        pose = p.get("pose") or ex.get("pose") or ("sentado" if "asiento" in ex and not va else "parado")
        d = dict(ruta=lambda t: cam(t)[:2], giro=lambda t: cam(t)[2], andar=p.get("camina", "rara" if va else "normal"))
        if d["andar"] not in ANDAR:
            raise Error(f"TOMA {s.q['i']}, {n}: camina='{d['andar']}' no existe. Hay: {', '.join(ANDAR)}")
        torso, cabeza, adel = (0., 0., 0.), (0., 0., 0.), 0.
        if pose != "parado":
            if pose not in G.POSES:
                raise Error(f"TOMA {s.q['i']}, {n}: la pose '{pose}' no existe. Hay: parado, {', '.join(G.POSES)}")
            op = {k: v for k, v in ex.items() if k in ("asiento", "alto")}
            op.update(p.get("pose_op", {}))
            q = G.POSES[pose](a, x, y, g0, **op)
            torso, adel = q.pop("torso", torso), q.pop("adel", 0.)
            d.update(q)
            if pose == "acostado" and op.get("alto", 0) > .3:
                cabeza = (0., 0., 12.)                          # la almohada
        elif ex.get("alto"):
            d["sube"] = [(-99., ex["alto"]), (9999., ex["alto"])]
        for k, base_, dur in (("torso", torso, .6), ("cabeza", cabeza, .45)):
            v = p.get(k)
            d[k] = s.linea(base_ if v is None else v, dur, lambda q: tuple(float(z) for z in q))
        d["adel"] = s.linea(p.get("adelante", adel), .7, float)
        if "baja" in p:
            d["baja"] = s.linea(p["baja"], .6, lambda q: None if q is None else float(q))
        s._cabeceo(p, d)
        # manos
        br = p.get("brazos") or ("rara" if va and d["andar"] == "rara" else "entre_piernas" if pose == "sentado" else "muslos" if pose == "en_cama" else "sueltos")
        lados = {}
        for i, (l, k) in enumerate((("r", "der"), ("l", "izq"))):
            v = p.get(k)
            if v is None:
                f = lambda b: G.BRAZOS[b][i] if b in G.BRAZOS else s._mal(n, "brazos", b, G.BRAZOS)
                v = [(t, f(b)) for t, b in br] if s.es_linea(br) else f(br)
            lados[l] = s.linea(v, p.get("mano_dur", .42), lambda q, l=l: s._gesto(n, a, l, q))
        d.update(lados)
        # lo que lleva
        s.lleva[n], d["cierre"] = [], {}
        for k, v in p.get("lleva", {}).items():
            l = {"der": "r", "izq": "l", "dos": "dos"}[k]
            que, op = (v, None) if isinstance(v, str) else (v[0], v[1] if len(v) > 1 else None)
            o = s.esc.cosa(f"{n}_{k}", que, op)
            if o["agarre"] == "dos" or l == "dos":              # con las dos manos, a los costados
                l, o["agarre"] = "dos", "dos"
                for m, lado in (("r", "der"), ("l", "izq")):
                    if p.get(lado) is None:
                        d[m] = [(-99., q := G.GESTOS["lleva_dos"](a, m, o["ancho"])), (9999., q)]
                s.lleva[n].append((l, o, None))
                continue
            if o["agarre"] == "rueda" and p.get(k) is None:
                d[l] = [(-99., None), (9999., None)]
            c = DEDOS_TEL if o["agarre"] in ("telefono", "hoja") else DEDOS_PUNO
            d["cierre"][l] = c
            s.lleva[n].append((l, o, O.en_mano(a, l, o, c)))
        # mirada
        m = p.get("mira", "frente")
        mk = [(-99., s._mira(n, m))] if not s.es_linea(m) else [(-99. if i == 0 else s.seg(t), s._mira(n, v)) for i, (t, v) in enumerate(m)]
        d["mira"] = mk
        # cara
        c = p.get("cara", "seria")
        L = c if s.es_linea(c) else [(0, c)]
        V = [(t, s._cara(n, v)) for t, v in L]
        todos = {k for _, v in V for k in v}
        d["cara"] = {k: s.linea([(t, v.get(k, 0.)) for t, v in V], p.get("cara_dur", .16), float) for k in todos}
        if any((v if isinstance(v, str) else v[0] if isinstance(v, tuple) else "") in FUERZA_PARPADO for _, v in L):
            d["sin_parpadeo"] = True
        b = p.get("ojos_brillan")
        if b:
            d["brillo"] = s.linea(b, .20, float)
            d["sin_parpadeo"] = True
        h = p.get("habla")
        if h is True:
            d["habla"] = [(-99., 1.), (9999., 1.)]
        elif h:                                                 # [("desde", "hasta"), …]
            d["habla"] = [(-99., 0.)]
            for u, w in h if isinstance(h, list) else [h]:
                u, w = s.seg(u), s.seg(w)
                d["habla"] += [(u - .08, 0.), (u, 1.), (w, 1.), (w + .08, 0.)]
        bs = s.beso.get(n)
        if bs:                                                  # la cabeza se ladea para no chocar las narices
            K0 = d["cabeza"]
            from cuerpo import clave
            ts = np.arange(s.t0 - .5, s.t0 + s.dur + .5, 1 / FPS)
            d["cabeza"] = [(float(t), tuple(u + w * bs["k"](t) for u, w in zip(clave(K0, t), bs["cabeza"]))) for t in ts]
            if bs["baja"] > .004:
                d["dobla"] = lambda t: bs["baja"] * bs["k"](t)
        return d

    def _mal(s, n, campo, v, hay):
        raise Error(f"TOMA {s.q['i']}, {n}: {campo}='{v}' no existe. Hay: {', '.join(sorted(hay))}")

    def _gesto(s, n, a, l, v):
        if v is None or isinstance(v, dict):
            return v
        nom, args = (v, ()) if isinstance(v, str) else (v[0], v[1:])
        if nom not in G.GESTOS:
            s._mal(n, "gesto", nom, G.GESTOS)
        op = dict(args[-1]) if args and isinstance(args[-1], dict) else {}
        obj = args[0] if args and not isinstance(args[0], dict) else None
        if nom in ("senala", "extiende", "muestra", "toca", "apoya"):
            if obj is None:
                raise Error(f"TOMA {s.q['i']}, {n}: el gesto '{nom}' necesita a quién o qué: (\"{nom}\", \"hombre\")")
            f = s.punto(obj, dict(muestra="ojos", apoya="hombro_l", toca="hombro_l", senala="pecho").get(nom, "pecho"))
            if nom == "muestra" and isinstance(obj, str) and "." not in obj and obj in s.actores and not op.pop("cara", False):
                f = lambda t, f=f: f(t) - Vector((0, 0, .19))   # a la altura del mentón: se ven la pantalla y la reacción
            return G.GESTOS[nom](a, l, f, **op)
        return G.GESTOS[nom](a, l, **op)

    def _mira(s, n, v):
        a = s.esc.gente[n]["actor"]
        if v in ("frente", "arriba", "abajo", "costado_izq", "costado_der"):
            dx, dz = dict(frente=(0, -.02), arriba=(0, .62), abajo=(0, -.75), costado_izq=(1.1, 0), costado_der=(-1.1, 0))[v]

            def f(t):
                x, y, g = s.camino(n)(t)
                z = s.R[n]["cabeza"][s._f(t)] @ s.punto_ojos(n) if n in s.R else Vector((x, y, a.med["ojos"]))
                return z + gr(Z, g) @ Vector((dx * 4, -4, dz * 4))
            return None if s.actores[n].get("pose") == "acostado" or s.extras[n].get("pose") == "acostado" else f
        if v == "telefono" and s.lleva.get(n):
            return s.punto(n + ".lleva")
        return s.punto(v, "ojos")

    def punto_ojos(s, n):
        h = s.esc.gente[n]["h"]
        return Vector((0, h.cy, h.oz))

    def _cara(s, n, v):
        if isinstance(v, dict):
            return v
        nom, k = (v, 1.) if isinstance(v, str) else (v[0], v[1])
        if nom not in EXPRESIONES:
            s._mal(n, "cara", nom, EXPRESIONES)
        return {q: w * k for q, w in EXPRESIONES[nom].items()}

    def _cabeceo(s, p, d):
        """asiente / niega: True, o [cuándo, …]"""
        J = []
        for k, eje in (("asiente", 2), ("niega", 0)):
            v = p.get(k)
            if v:
                J += [(s.t0 + .25 if v is True else s.seg(t), eje) for t in ([0] if v is True else v if isinstance(v, list) else [v])]
        if not J:
            return
        from cuerpo import clave
        K0, K = d["cabeza"], []
        for t in np.arange(s.t0 - .5, s.t0 + s.dur + .5, 1 / FPS):
            v = list(clave(K0, t))
            for u, eje in J:
                q = (t - u) / 1.25
                if 0 < q < 1:
                    e = math.sin(math.pi * q) ** .6
                    v[eje] += e * (7.5 * (1 - math.cos(2 * math.pi * 2.5 * q)) if eje == 2 else 17 * math.sin(2 * math.pi * 2.5 * q))
            K.append((float(t), tuple(v)))
        d["cabeza"] = K

    # -------------------------------------------------------------- actuar
    def actuar(s):
        import camara
        for vuelta in range(2 + 2 * any("besa" in p for p in s.actores.values())):
            for n in s.actores:
                s._cam_f.pop(n, None)
            for n in s.actores:
                a = s.esc.gente[n]["actor"]
                s.R[n] = a.actuar(s.papel(n), s.t0, s.n, s.esc.vis, s.esc.env)
            s.cam = camara.planear(s)
            for n, p in s.actores.items():
                if "besa" in p:
                    s._acercar(n, p)
        return s

    def _acercar(s, n, p):
        """besa="hombre": se acerca hasta que los labios se tocan. acerca = [(cuándo empieza), (cuándo llega)]"""
        o = p["besa"]
        u, w = p.get("acerca", (0, "fin"))
        u, w = s.seg(u), s.seg(w)
        t = min(w, s.t0 + s.dur - 1 / FPS)
        A, B = s.punto(n + ".boca")(t), s.punto(o + ".boca")(t)
        fr = gr(Z, s.camino(n)(t)[2]) @ Vector((0, -1, 0))
        b = s.beso.setdefault(n, dict(d=Vector(), k=lambda x: paso(u, w, x), cabeza=(0, 15, -3), baja=0.))
        c = s.beso.setdefault(o, dict(d=Vector(), k=b["k"], cabeza=(0, 0, 0), baja=0.))
        v = B - A - fr * .012
        b["d"] = b["d"] + Vector((v.x, v.y, 0))
        if abs(v.z) < .25:                                      # el más alto afloja las rodillas
            (c if v.z > 0 or c["baja"] > 0 else b)["baja"] += v.z if (v.z > 0 or c["baja"] > 0) else -v.z

    def avisos(s):
        """Problemas de actuación, en palabras."""
        L = []
        for n, r in s.R.items():
            for l, (d, t) in r["avisos"]["manos"].items():
                if d > .07:
                    L.append(f"{n}: la mano {'izquierda' if l == 'l' else 'derecha'} no llega por {d * 100:.0f} cm (a los {t} s)")
            if r["avisos"]["resbala"] > .02:
                L.append(f"{n}: un pie resbala {r['avisos']['resbala'] * 100:.0f} cm")
            P = np.array([s.camino(n)(s.t0 + i / FPS)[:2] for i in range(s.n)])
            v = np.linalg.norm(np.diff(P, axis=0), axis=1).max() * FPS if s.n > 1 else 0
            if v > 2.6:
                L.append(f"{n}: va demasiado rápido ({v:.1f} m/s)")
        G_ = list(s.actores)
        for i, a in enumerate(G_):
            for b in G_[i + 1:]:
                if s.extras[a].get("pose") == "acostado" or s.extras[b].get("pose") == "acostado" or "besa" in s.actores[a] or "besa" in s.actores[b]:
                    continue
                d = min(math.dist(s.camino(a)(s.t0 + q)[:2], s.camino(b)(s.t0 + q)[:2]) for q in np.linspace(0, s.dur, 6))
                if d < .34:
                    L.append(f"{a} y {b}: están a {d * 100:.0f} cm, los cuerpos se atraviesan")
        return L
