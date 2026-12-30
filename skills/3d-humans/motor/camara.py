"""La cámara de cada toma. En el guion: camara=dict(plano="primer", a="chico", lado=25, mueve="entra").

    plano   detalle · primerisimo · primer · medio · americano · entero · general · panorama
            dos (dos personas de perfil) · sobre_hombro (de="hombre", a="chico") · ojos_de (lo que ve `de`) · pantalla (el teléfono que lleva `a`)
    a       a quién o qué se mira: "chico", "chico.mano_der", ["chico", "hombre"], un objeto, un lugar o (x, y, z)
    lado    grados alrededor: 0 = de frente a la persona, 90 = desde su izquierda, 180 = de atrás · rumbo = lo mismo pero fijo al ambiente
    alto    grados: 0 = a la altura de los ojos, 35 = picado, 80 = desde el techo, -25 = desde abajo
    mueve   entra · entra_fuerte · sale · sube · baja · izquierda · derecha · orbita · quieta
    tam     metros de alto que entran en el cuadro (pisa al plano) · ojos_en = altura de los ojos en el cuadro (0 arriba, 1 abajo)
    corre   (derecha, arriba) en fracción del cuadro · rueda = grados de inclinación · lente mm · desenfoque f/ (0 = todo nítido) · foco = quién está nítido
    tiembla 0 a 1 (cámara en mano) · sigue = False para que la cámara no acompañe al que camina
O a mano: camara=dict(desde=(x, y, z), hacia=(x, y, z) o "chico", lente=39)"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from base import FPS, Z, giro as gr

#              alto  ojos  lente  f/
PLANOS = {"detalle": (.20, .50, 50, 7.), "primerisimo": (.31, .43, 50, 6.), "primer": (.54, .39, 50, 5.), "medio": (.90, .30, 45, 4.), "americano": (1.30, .24, 40, 0), "entero": (2.30, .16, 36, 0), "general": (3.6, .30, 32, 0), "panorama": (6.5, .42, 28, 0)}
MUEVE = {"quieta": (1, 1, 0, 0), "entra": (1.09, .93, 0, 0), "entra_fuerte": (1.40, .80, 0, 0), "sale": (.93, 1.12, 0, 0), "sale_fuerte": (.80, 1.5, 0, 0), "izquierda": (1, 1, -7, 0), "derecha": (1, 1, 7, 0), "orbita": (1, .97, 22, 0), "sube": (1, 1, 0, 9), "baja": (1, 1, 0, -9)}
SENSOR = 36.


def seguido(v, s):
    """Suaviza un recorrido sin atrasarse en las puntas."""
    v = np.asarray(v, float)
    r = min(int(s * 3) + 1, len(v) - 1)
    if r < 1:
        return v
    k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    return np.convolve(np.pad(v, r, "reflect", reflect_type="odd"), k / k.sum(), "valid")


def _ruido(t, i):
    return .5 * math.sin(t * 1.9 + i * 2.3) + .3 * math.sin(t * 3.3 + i * 4.7) + .2 * math.sin(t * 5.6 + i)


def planear(T):
    """Toma -> dict(pos, giro (cuaternión), lente, foco, f) por cuadro."""
    c = dict(T.q.get("camara") or dict(plano="medio", a=next(iter(T.actores), (0, 0, 1.4))))
    ts = [T.t0 + i / FPS for i in range(T.n)]
    N = len(ts)
    mitad = ts[N // 2]
    k = np.linspace(0, 1, N) if N > 1 else np.zeros(1)
    a = c.get("a", next(iter(T.actores), (0, 0, 1.4)))
    L = a if isinstance(a, list) else [a]
    pl = c.get("plano", "medio")
    alto0, ojos, lente, f = PLANOS.get(pl if pl in PLANOS else "medio")
    lente, ojos = c.get("lente", lente), c.get("ojos_en", ojos)
    tiembla = c.get("tiembla", .45)

    def serie(v, parte="ojos"):
        q = T.punto(v, parte)
        P = np.array([q(t) for t in ts])
        return np.stack([seguido(x, 5) for x in P.T], 1)
    gente = [x.split(".")[0] for x in L if isinstance(x, str) and x.split(".")[0] in T.actores]

    if "desde" in c:                                            # a mano
        d = c["desde"]
        A = np.array(d if isinstance(d, list) else [d, d], float)
        pos = np.stack([np.interp(k, np.linspace(0, 1, len(A)), A[:, i]) for i in range(3)], 1)
        h = c.get("hacia", a)
        aim = serie(h) if isinstance(h, str) else np.array([h] * N, float)
        size, up, foco = None, None, aim
    elif pl == "pantalla":
        n = L[0].split(".")[0]
        l, _, H = T.lleva[n][0]
        M = [Matrix(T.R[n][l][i]) @ H for i in range(N)]
        size = c.get("tam", .185)
        D = size / 2 / math.tan(math.atan(SENSOR / 2 / lente))
        C = np.stack([seguido(x, 4) for x in np.array([m.translation for m in M]).T], 1)
        z = np.stack([seguido(x, 4) for x in np.array([m.to_3x3() @ Vector((0, 0, 1)) for m in M]).T], 1)
        y = np.stack([seguido(x, 4) for x in np.array([m.to_3x3() @ Vector((0, 1, 0)) for m in M]).T], 1)
        s0, s1 = MUEVE[c.get("mueve", "entra")][:2]
        aim, up = C, y
        pos = C + z * (D * (s0 + (s1 - s0) * k))[:, None]
        foco, f = C, 0
        c.setdefault("rueda", -11)
    elif pl in ("sobre_hombro", "ojos_de"):
        de = c.get("de") or next(n for n in T.actores if n not in gente)
        H, C = serie(de + ".cabeza"), serie(L[0], "cara")
        d = H - C
        d[:, 2] = 0
        d /= np.linalg.norm(d, axis=1)[:, None]
        lado = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1) * (-1 if c.get("lado", 1) < 0 else 1)
        lente = c.get("lente", 42)
        s0, s1 = MUEVE[c.get("mueve", "entra")][:2]
        if pl == "sobre_hombro":                                # corrido lo justo para que la nuca quede en el borde del cuadro
            D = float(np.linalg.norm((H - C)[N // 2]))
            co = min(np.linspace(.08, .40, 65), key=lambda x: abs(math.atan(x / .58) - math.atan(x / (.58 + D)) - math.radians(15.2)))
            pos = H + d * (.58 * (s0 + (s1 - s0) * k))[:, None] + lado * co + np.array([0, 0, .06])
            aim = C + lado * .05 + np.array([0, 0, -.07])
        else:
            pos = H - d * .13 + np.array([0, 0, .01])
            aim = C + np.array([0, 0, -.06])
        size, up, foco, f = None, None, C, c.get("desenfoque", 4.)
    else:
        P = [serie(x) for x in L]
        C = sum(P) / len(P)
        x0, y0, g0 = T.camino(gente[0])(mitad) if gente else (0, 0, 0)
        # alrededor de quién se para la cámara
        if "rumbo" in c:
            az = c["rumbo"]
        elif len(P) == 2 and (pl == "dos" or "lado" not in c):  # de perfil: la línea entre los dos, cruzada en el cuadro
            d = (P[1] - P[0])[N // 2]
            az = math.degrees(math.atan2(d[0], -d[1])) - 90 * (1 if c.get("lado", 1) >= 0 else -1)
        else:
            az = g0 + c.get("lado", 0)
        el = c.get("alto", 2.)
        size = c.get("tam", alto0)
        if len(P) > 1 and "tam" not in c:                       # que entren todos
            r = gr(Z, az) @ Vector((1, 0, 0))
            q = np.array([p @ np.array(r) for p in P])
            size = max(alto0 if pl != "dos" else .55, (q.max(0) - q.min(0)).max() * 1.12 / .5625 + .34 / .5625 * (alto0 / .9 if alto0 < .9 else 1))
            ojos = c.get("ojos_en", max(ojos, .27))             # el que está más cerca queda más alto
            if pl == "dos":
                ojos, f = c.get("ojos_en", .38), 5.
        s0, s1, orb, sub = MUEVE[c.get("mueve", "entra")]
        mueve = np.linalg.norm(C[-1] - C[0]) if N > 1 else 0
        if not c.get("sigue", True) or mueve < .06:
            C0 = np.repeat(C[N // 2][None], N, 0)
        else:
            C0 = np.stack([seguido(x, 7) for x in C.T], 1)
        pos, aim = np.zeros((N, 3)), np.zeros((N, 3))
        cor = list(c.get("corre", (0, 0)))

        def armar(size):
            oj, q = ojos, size * min(s0, s1)
            if gente and "ojos_en" not in c and el < 40:        # que el subtítulo no caiga sobre la boca (y si se puede, tampoco sobre el mentón)
                oj = min(ojos, .555 - .115 / q if q > .40 else max(.18, .52 - .075 / q))
            for i in range(N):
                u = gr(Z, az + orb * (k[i] - .5)) @ Vector((0, -1, 0))
                e = math.radians(min(88, max(-80, el + sub * (k[i] - .5))))
                u = Vector((u.x * math.cos(e), u.y * math.cos(e), math.sin(e)))
                de = (Z.cross(u)).normalized()                  # derecha del cuadro
                ar = u.cross(de)
                q = size * (s0 + (s1 - s0) * k[i])
                aim[i] = Vector(C0[i]) - ar * ((.5 - oj + cor[1]) * q) - de * (cor[0] * q * .5625)
                pos[i] = Vector(aim[i]) + u * (q / 2 / math.tan(math.atan(SENSOR / 2 / lente)))

        def entran():
            """Todas las cabezas adentro del cuadro, del primer cuadro al último."""
            for i in {0, N // 4, N // 2, 3 * N // 4, N - 1}:
                d = (Vector(aim[i]) - Vector(pos[i])).normalized()
                v = Z if abs(d.z) < .985 else gr(Z, az) @ Vector((0, 1, 0))
                x = d.cross(v).normalized()
                q = dict(pos={0: pos[i]}, giro={0: Matrix((x, x.cross(d), -d)).transposed().to_quaternion()}, lente=lente)
                for g_ in gente:
                    a, b = T.punto(g_ + ".cara")(ts[i]), T.punto(g_ + ".coronilla")(ts[i])
                    for p in (a + x * .11, a - x * .11, b):
                        w = ver_punto(q, 0, p)
                        if w is None or not (.01 < w[0] < .99 and .015 < w[1] < .99):
                            return False
            return True
        armar(size)
        if len(gente) > 1 and "tam" not in c:
            for _ in range(14):
                if entran():
                    break
                size *= 1.09
                armar(size)
        if gente and "corre" not in c and "tam" not in c:       # y la mano que cuenta o saluda, entera: primero se corre la cámara, después se aleja
            for v in range(14):
                afuera = 0.
                for i in {0, N // 4, N // 2, 3 * N // 4, N - 1}:
                    d = (Vector(aim[i]) - Vector(pos[i])).normalized()
                    if abs(d.z) > .9:
                        break
                    x = d.cross(Z).normalized()
                    q = dict(pos={0: pos[i]}, giro={0: Matrix((x, x.cross(d), -d)).transposed().to_quaternion()}, lente=lente)
                    for m in (m for g_ in gente for m in senas(T, g_, ts[i])):
                        a, b = ver_punto(q, 0, m - x * .085), ver_punto(q, 0, m + x * .085)
                        if a and b and a[0] < .03:
                            afuera = max(afuera, .03 - a[0], key=abs)
                        elif a and b and b[0] > .97:
                            afuera = max(afuera, .97 - b[0], key=abs)
                if abs(afuera) < .004:
                    break
                nu = min(.19, max(-.19, cor[0] + afuera)) if len(gente) == 1 else 0.
                if abs(nu - cor[0]) > .004:
                    cor[0] = nu
                else:                                           # (y el acercamiento, más corto: si no, el primer cuadro queda lejísimos)
                    s0, s1 = min(s0, s1 * 1.2), min(s1, s0 * 1.2)
                    size *= 1.06
                armar(size)
        up = None
        foco = serie(c["foco"]) if c.get("foco") else C
    f = c.get("desenfoque", f)
    Qs, F = [], []
    esc = (np.linalg.norm(aim - pos, axis=1)).mean() * .0045 * tiembla
    for i, t in enumerate(ts):
        p, h = Vector(pos[i]), Vector(aim[i])
        h = h + Vector((_ruido(t, 1), _ruido(t, 2), _ruido(t, 3))) * esc
        p = p + Vector((_ruido(t, 4), _ruido(t, 5), _ruido(t, 6))) * esc * .6
        pos[i] = p
        d = (h - p).normalized()
        v = Vector(up[i]) if up is not None else Z if abs(d.z) < .985 else gr(Z, az) @ Vector((0, 1, 0))
        x = d.cross(v).normalized()
        q = Matrix((x, x.cross(d), -d)).transposed().to_quaternion()
        Qs.append(q @ Quaternion((0, 0, 1), math.radians(c.get("rueda", 0) + .25 * tiembla * _ruido(t, 7))))
        F.append(max(.05, (Vector(foco[i]) - p).dot(d)))
    return dict(pos=pos, giro=Qs, lente=lente, foco=F, f=f, gente=gente, spec=c, luz=c.get("luz", .22 if gente else .9), D=float(np.mean(F)), corta=.02, sin=set())


def poner(o, luz, cam, i):
    """Objeto cámara (y su luz de relleno) en el cuadro i de la toma."""
    o.location = cam["pos"][i]
    o.rotation_mode, o.rotation_quaternion = "QUATERNION", cam["giro"][i]
    o.data.lens = cam["lente"]
    o.data.clip_start = cam["corta"]
    d = o.data.dof
    d.use_dof = bool(cam["f"])
    if d.use_dof:
        d.focus_distance, d.aperture_fstop = cam["foco"][i], cam["f"]
    D = min(4., max(.5, cam["foco"][i]))
    luz.data.energy = 5. * D * D * cam["luz"]
    luz.hide_render = cam["luz"] <= 0
    q = Quaternion(cam["giro"][i])
    luz.location = Vector(cam["pos"][i]) + q @ Vector((-.45 * D, .40 * D, .05 * D))
    luz.rotation_mode = "QUATERNION"
    luz.rotation_quaternion = (Vector(cam["pos"][i]) + q @ Vector((0, 0, -D)) - luz.location).to_track_quat("-Z", "Y")
    luz.data.size = .5 * D


SENAS = ("uno", "dos", "tres", "cuatro", "cinco", "saluda", "pulgar", "para", "puno")


def senas(T, n, t):
    """Manos que en ese instante hacen un gesto que tiene que verse entero (contar, saludar…)."""
    R = []
    for l in ("der", "izq"):
        v = T.actores[n].get(l)
        if isinstance(v, list):
            v = next((q for c, q in reversed(v) if T.seg(c) + .12 <= t), None)
        if (v[0] if isinstance(v, tuple) else v) in SENAS:
            R.append(T.punto(f"{n}.mano_{l}")(t))
    return R


def ver_punto(cam, i, p):
    """Punto del mundo -> (x, y) en fracción del cuadro (0, 0 arriba a la izquierda) y distancia."""
    v = Quaternion(cam["giro"][i]).inverted() @ (Vector(p) - Vector(cam["pos"][i]))
    if v.z > -1e-3:
        return None
    k = cam["lente"] / SENSOR / -v.z
    return .5 + v.x * k / .5625, .5 - v.y * k, -v.z
