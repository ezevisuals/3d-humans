"""Los lugares donde pasan las historias.

    A = armar("mi_calle", "calle", noche=True)   ->  Ambiente con .lugares, .luz, .ver(si)

Cada función arma un ambiente y devuelve sus lugares:  nombre: (x, y, giro[, extras])
    extras: asiento = altura para sentarse · alto = altura donde se acuesta o se para · pose = la pose de siempre en ese lugar
Las cámaras pueden quedar afuera del cuarto: las paredes se ven solo desde adentro.
Para un ambiente nuevo (en el guion.py del proyecto): @ambiente_nuevo  def mi_lugar(): …  con las piezas de kit.py."""
import math

import bpy
import numpy as np
from mathutils import Vector

import kit as K
from kit import area, baldosas, brilla, caja, cielo, en, madera, mat, piso, plano, punto, sol, tubo, velo

TIPOS = {}


def ambiente_nuevo(f):
    TIPOS[f.__name__] = f
    return f


class Ambiente:
    def __init__(s, nombre, tipo, **op):
        with K.ambiente(nombre) as s.col:
            r = TIPOS[tipo](**op)
        s.nombre, s.tipo, s.op = nombre, tipo, op
        s.lugares, s.mundo = r["lugares"], r["mundo"]
        s.gama, s.expo = r.get("gama", 1.05), r.get("expo", 0.)   # claridad final de la imagen
        s.partes = r.get("partes", {})                          # lo que se mueve (puertas del ascensor, frazada)
        s.ver(False)

    def ver(s, si):
        s.col.hide_render = s.col.hide_viewport = not si
        if si:
            e = bpy.context.scene
            e.world = s.mundo
            e.view_settings.exposure, e.view_settings.gamma = s.expo, s.gama


def armar(nombre, tipo, **op):
    if tipo not in TIPOS:
        raise SystemExit(f"No existe el ambiente '{tipo}'. Hay: {', '.join(sorted(TIPOS))}")
    return Ambiente(nombre, tipo, **op)


# ------------------------------------------------------------------ colectivo
@ambiente_nuevo
def colectivo(noche=False):
    """Butacas dobles mirando a -y. ventana1…6 y pasillo1…6 (de adelante hacia atrás), enfrente1…5 (del otro lado del pasillo), parado."""
    OJO, der, izq, gr, fondo_y = 1.41, .45, -2.337, .111, 8.411
    TE, par, para, cada = OJO + 1.061, 2.601, .159, 1.482
    v0, v1, bz, by, fila, y0 = OJO - .455, OJO + .743, OJO - .267, 2.555, .977, -2.2
    pa = mat("pared", "#cfd3db", .75, grano=.022, escala=60, relieve=.10)
    pt, te = mat("parante", "#d3d7de", .7, grano=.02, escala=45, relieve=.08), mat("techo", "#868fa4", .8, grano=.015)
    az, pl = mat("azul", "#334e94", .50, brillo=.45, grano=.05, escala=420, relieve=.12), mat("plata", "#d5d8dd", .38, .35, .5)
    ma, am = mat("marco", "#8e99ad", .5, .2), mat("amarillo", "#e8c14c", .55, grano=.03, escala=30)
    caja(izq - .1, der + gr, y0, fondo_y + .1, -.05, 0, mat("piso", "#7d8086", .85, grano=.10, escala=300))
    caja(izq - .1, der + gr, y0, fondo_y + .1, TE, TE + .1, te)
    K.pared((der + gr, fondo_y), (izq, fondo_y), TE, pa)
    K.pared((izq, fondo_y), (izq, y0), TE, pa)
    K.pared((izq, y0), (der, y0), TE, pa)
    caja(der + .008, der + gr, y0, fondo_y, v1, TE, pa)
    caja(der, der + gr, y0, fondo_y, 0, v0, mat("zocalo", "#f4f4f4", .8, grano=.05, escala=380, relieve=.12), .004)
    for k in range(math.floor((y0 - par) / cada), 5):
        y = par + k * cada
        caja(der, der + gr, y, y + para, v0, TE - .035, pt, .004)
        caja(der - .004, der + .01, y + para - .012, y + para, v0, TE - .02, ma)
    caja(der - .028, der + .012, y0, 2.17, OJO - .462, OJO - .397, mat("baranda", "#5d646e", .55, grano=.03, escala=300, relieve=.1), .006)
    lam = brilla("lampara", "#fdfdf6", 4.6)
    for a, b in ((-.384, -.088), (-1.797, -1.501)):
        caja(a, b, y0, fondo_y - .012, TE - .012, TE + .01, lam)
    c = .024
    for x in (-.589, -1.260):
        caja(x - c, x + c, y0, 8.071, OJO + .771, OJO + .771 + 2 * c, am, .004)
        for y in (3.766, 5.632):
            if x > -1 or y > 4:
                caja(x - c, x + c, y, y + 2 * c, 0, OJO + .771, am, .004)

    def butaca(a, b, m, y):
        for u, v in ((a, m), (m, b)):
            tubo((u + .004, y + .018, bz), (v - .004, y + .018, bz), .0225, pl, 10)
            caja(u + .006, v - .006, y + .002, y + .062, .50, OJO - .311, az, .014)
            caja(u + .004, v - .004, y - .755, y + .03, .367, .459, az, .012)
            for q in (.18, .82):
                x = u + (v - u) * q
                caja(x - .012, x + .012, y + .02, y + .045, OJO - .36, OJO - .27, pl)
        for q, w in ((-.755, -.72), (-.02, .02)):
            caja(a, b, y + q, y + w, .337, .366, ma, .003)
            for x in (a + .19, b - .27):
                caja(x - .022, x + .022, y + q, y + w, 0, .34, ma, .003)
    L = dict(parado=(-.95, 1.6, 0), pasillo=(-.95, 3.2, 0), fondo=(-.95, 6.5, 0))
    for i in range(6):
        y = by + i * fila
        butaca(-.582, .431, -.076, y)
        L[f"ventana{i + 1}"], L[f"pasillo{i + 1}"] = (.170, y - .485, 0, dict(asiento=.459)), (-.300, y - .435, 0, dict(asiento=.459))
        if i:
            butaca(izq + .01, -1.324, (izq - 1.314) / 2, y)
            L[f"enfrente{i}"], L[f"enfrente_v{i}"] = (-1.575, y - .47, 0, dict(asiento=.459)), (-2.075, y - .47, 0, dict(asiento=.459))
    # la calle, por la ventana
    S, X = OJO - 1.9, 8.
    f = .22 if noche else 1.
    fa1, fa2, vi = brilla("edif1", "#d6c4b6", .92 * f), brilla("edif2", "#e0b89c", .98 * f), brilla("vidrios", "#ffd98c" if noche else "#7f8896", .80)
    plano([(4.8, -60, S + .02), (60, -60, S + .02), (60, 160, S + .02), (4.8, 160, S + .02)], brilla("vereda", "#d3cac6", .98 * f), False)
    plano([(.6, -60, S), (4.8, -60, S), (4.8, 160, S), (.6, 160, S)], brilla("asfalto", "#b2aeb4", .80 * f), False)
    caja(X, X + 9, 31.6, 40, S, OJO + 17, fa1, 0, False)
    caja(X, X + 9, -12, 31.4, S, OJO + 9.2, fa2, 0, False)
    for ys, zs, an, al in (([32. + 1.48 * i for i in range(5)], [OJO - .98 + 2.86 * j for j in range(7)], .92, 1.36), ([-10 + 2.3 * i for i in range(18)], [OJO - .75 + 2.7 * j for j in range(4)], 1.05, 1.45)):
        for y in ys:
            for z in zs:
                plano([(X - .02, y, z), (X - .02, y + an, z), (X - .02, y + an, z + al), (X - .02, y, z + al)], vi, False)
    plano([(der + .06, y0, v0), (der + .06, 8.4, v0), (der + .06, 8.4, v1), (der + .06, y0, v1)], velo("vidrio_bus", "#d9dde4", .16, .30 if noche else .85), False)
    if not noche:
        sol((-1., 4.1, -2.4), 3., "#fff9f0", .3)
    for x in (-.236, -1.649):
        for y in (.6, 3.2, 5.8, 7.6):
            area((x, y, TE - .03), (x, y, 0), 17 if y < 7 else 8, .28, "#f8fcff", 2.3)
    area((-.5, -.6, OJO + .5), (0, 2.2, 1.), 9, 1.6, "#f9fcff", sombra=False)
    if not noche:
        area((der + .9, 1.6, 1.9), (0, 2.1, 1.), 8, 1.6, "#f3f9ff", sombra=False)
    return dict(lugares=L, mundo=cielo("#0b1226" if noche else "#8593ab", "#0b1226" if noche else "#a9b4c6", .5 if noche else .85, None if noche else "#d5d6d8"), expo=.6 if noche else 0.)


# ------------------------------------------------------------------ calle
def _local(ancho, color, tipo, toldo, noche, pisos=3, pared="#cfc9c2", postigo=None, semilla=1):
    """Un frente: local abajo y departamentos arriba. Mira a -y, con x de 0 a ancho."""
    rg = np.random.default_rng(semilla)
    co, bl, pd = mat("frente", color, .6, grano=.02, escala=40), mat("moldura", "#e7e4de", .7), mat("revoque", pared, .9, grano=.025, escala=30, relieve=.06)
    Z, z0, z1 = 3.05, .55, 2.45
    caja(0, ancho, .0, .10, 0, z0, co, .008)                    # zócalo, columnas y cartel
    for a, b in ((0, .16), (ancho - .16, ancho)):
        caja(a, b, -.05, .12, 0, Z, co, .008)
    caja(0, ancho, -.05, .12, z1, Z, co, .008)
    caja(-.02, ancho + .02, -.12, .1, Z, Z + .12, co, .01)
    puerta = ancho > 3.6
    xv = ancho - .16 - (1.15 if puerta else 0)
    vi = velo("vidriera", "#dfe6ee", .10 if noche else .13, .5)
    if tipo == "vidriera":                                      # interior claro con estantes y cajas
        inte = brilla("interior_n", "#ffe3b0", 1.7) if noche else mat("interior", "#d9d2c8", .9)
        plano([(.16, 1.1, 0), (xv, 1.1, 0), (xv, 1.1, z1 + .1), (.16, 1.1, z1 + .1)], inte)
        plano([(.16, .1, z0), (xv, .1, z0), (xv, 1.1, z0), (.16, 1.1, z0)], mat("tarima", "#cdc6bb", .9))
        plano([(.16, .1, z1 + .1), (.16, 1.1, z1 + .1), (xv, 1.1, z1 + .1), (xv, .1, z1 + .1)], mat("cielorraso", "#c9c4bb", .9))
        cj = [mat("caja1", "#b08e63", .85, grano=.05), mat("caja2", "#a58258", .85, grano=.05), mat("caja3", "#c0a27a", .85, grano=.05)]
        for z in (z0, 1.12, 1.68):
            if z > z0:
                caja(.16, xv, .72, 1.08, z - .03, z, mat("estante", "#c4bcae", .8))
            x = .30
            while x < xv - .45:
                w, h = rg.uniform(.22, .42), rg.uniform(.12, .24)
                if rg.random() < .82:
                    caja(x, x + w, .78, 1.02, z, z + h, cj[rg.integers(3)], .004)
                x += w + rg.uniform(.05, .22)
        if noche:
            K.area((ancho / 2, -.15, 1.9), (ancho / 2, -3, .3), 26, 2.2, "#ffd9a0", 1.2)
        plano([(.16, .06, z0), (xv, .06, z0), (xv, .06, z1), (.16, .06, z1)], vi, False)
    else:                                                       # vidrio oscuro
        plano([(.16, .06, z0), (xv, .06, z0), (xv, .06, z1), (.16, .06, z1)], mat("vidrio_oscuro", "#3b3a3e", .25, brillo=.5))
        for q in (.5,):
            x = .16 + (xv - .16) * q
            caja(x - .04, x + .04, .0, .08, z0, z1, co, .004)
    if puerta:
        caja(xv, xv + .08, -.02, .1, 0, z1, co, .005)
        plano([(xv + .08, .08, .0), (ancho - .16, .08, .0), (ancho - .16, .08, z1), (xv + .08, .08, z1)], brilla("interior_n", "#ffe3b0", 1.7) if noche and tipo == "vidriera" else mat("vidrio_oscuro", "#3b3a3e", .25, brillo=.5))
        caja(xv + .08, ancho - .16, .03, .09, 0, .28, co, .004)
        tubo((xv + .17, -.01, .95), (xv + .17, -.01, 1.25), .012, mat("tirador", "#c9b26a", .3, .8), 8)
    if toldo:
        n = max(6, round(ancho / .34))
        A, B = mat("toldo_a", toldo, .85), mat("toldo_b", "#e8e6e1", .85)
        for i in range(n):
            a, b, m = ancho * i / n, ancho * (i + 1) / n, A if i % 2 else B
            plano([(a, -.05, 3.0), (a, -1.25, 2.55), (b, -1.25, 2.55), (b, -.05, 3.0)], m)
            plano([(a, -1.25, 2.55), (a, -1.25, 2.33), (b, -1.25, 2.33), (b, -1.25, 2.55)], m)
    # departamentos
    ZT = Z + .12 + 2.9 * pisos
    caja(0, ancho, 0, .3, Z + .12, ZT, pd)
    n = max(2, round(ancho / 1.55))
    luz_v = brilla("ventana_luz", "#ffe2ae", 1.5)
    for k in range(pisos):
        z = Z + .12 + 2.9 * k
        caja(-.01, ancho + .01, -.06, .02, z + 2.72, z + 2.86, bl, .006)
        for i in range(n):
            x = ancho * (i + .5) / n
            pr = noche and rg.random() < .45
            m = luz_v if pr else mat("vidrio_alto", "#2a3346" if noche else "#5e7796", .2, brillo=.6)
            caja(x - .47, x + .47, -.05, .02, z + .72, z + 2.42, bl, .006)
            plano([(x - .40, -.055, z + .80), (x + .40, -.055, z + .80), (x + .40, -.055, z + 2.34), (x - .40, -.055, z + 2.34)], m)
            caja(x - .02, x + .02, -.075, -.05, z + .8, z + 2.34, bl)
            caja(x - .4, x + .4, -.075, -.05, z + 1.55, z + 1.59, bl)
            if postigo and i % 2 == 0:
                for s in (-1, 1):
                    a, b = sorted((x + s * .49, x + s * .86))
                    caja(a, b, -.05, .0, z + .74, z + 2.40, mat("postigo", postigo, .7), .006)
    caja(-.05, ancho + .05, -.22, .3, ZT, ZT + .22, bl, .02)


def _farol(noche):
    h = mat("hierro", "#24272c", .5, .4)
    K.torno([(.11, 0), (.11, .10), (.06, .16), (.045, .5), (.035, .55), (.035, 2.95), (.06, 3.0), (.06, 3.05)], h, lados=16)
    K.esfera(0, 0, 3.22, .19, brilla("globo", "#fff3d6", 5. if noche else 1.05)).visible_shadow = False
    if noche:
        punto((0, 0, 3.22), 210, "#ffd6a0", .19)


FRENTES_DER = ((5.0, "#c79a2e", "oscuro", "#d3a02c", "#d8b9ab", "#3d6b8c"), (5.4, "#3f7468", "vidriera", None, "#d6d2cb", None), (4.6, "#7a3140", "vidriera", "#b5342f", "#c9b7a4", "#7a3b34"), (5.2, "#365a8c", "oscuro", "#e8e6e1", "#dcc9a8", None))
FRENTES_IZQ = ((5.2, "#8a3f36", "vidriera", "#b5342f", "#dcc4a6", "#8e3b30"), (4.8, "#2f6a78", "oscuro", "#2f6a78", "#cdd0d3", None), (5.4, "#c79a2e", "vidriera", "#d3a02c", "#d9a98f", "#4c6f57"), (4.6, "#51455f", "oscuro", None, "#d5cdbf", None))


@ambiente_nuevo
def calle(noche=False, ancho=8.4):
    """Peatonal con vidrieras y toldos, a lo largo de y. fila1…8 (cola frente a la vidriera, fila1 adelante), centro, vereda_izq, vereda_der, lejos, cerca, esquina, farol, vidriera."""
    m = ancho / 2
    piso(-m, m, -24, 46, baldosas("#c4b8a8" if not noche else "#8f8577", "#8b857c" if not noche else "#5e564b", .42, .42, .5, .8, .07, .008))
    for s, G in ((1, FRENTES_DER), (-1, FRENTES_IZQ)):
        y, i = -22., 0
        while y < 40:
            an, co, ti, to, pa, po = G[(i + (0 if s > 0 else 1)) % len(G)]
            if s > 0:                                           # mira a -x; su x local corre hacia -y
                with en(m, y + an, 270):
                    _local(an, co, ti, to, noche, 3, pa, po, i + 3)
            else:
                with en(-m, y, 90):
                    _local(an, co, ti, to, noche, 3, pa, po, i + 40)
            y, i = y + an + .02, i + 1
    for y, g in ((44, 0), (-22.5, 180)):                        # edificios que cierran la calle
        for k, x in enumerate((-m - 4, -1.5, m)):
            with en(x if g == 0 else -x, y, g):
                _local(5.4, ("#8a3f36", "#3f7468", "#c79a2e")[k], "vidriera", ("#b5342f", None, "#d3a02c")[k], noche, 3, ("#dcc4a6", "#d9a98f", "#cdd0d3")[k], None, 70 + k)
    for x, y in ((-m + .9, 6.), (m - .9, 15.), (-m + .9, -7.), (m - .9, -13.)):
        with en(x, y):
            _farol(noche)
    L = {f"fila{i + 1}": (m - 1.55, -.6 + .98 * i, 0) for i in range(8)}
    L.update(centro=(0, 0, 0), vereda_izq=(-m + 1.4, 0, 0), vereda_der=(m - 1.4, 0, 0), lejos=(0, 12, 0), cerca=(0, -6, 0), esquina=(-1.5, 20, 0), farol=(-m + 1.5, 6., 0), vidriera=(m - 1.2, -1.2, 90), centro_atras=(0, 3, 0))
    if noche:
        sol((.4, .8, -1.2), .10, "#8fa8ff", 3)
        area((0, -6, 7), (0, 0, 0), 60, 5, "#8ea6e8", sombra=False)
        return dict(lugares=L, mundo=cielo("#0a1330", "#081027", .75), expo=1.1, gama=1.18)
    sol((.42, .50, -1.25), 3.5, "#fff0dc", .5)
    return dict(lugares=L, mundo=cielo("#cfd0d2", "#86a3cc", .95, "#ecebe8"), gama=1.04)


# ------------------------------------------------------------------ casa
@ambiente_nuevo
def dormitorio(noche=True, pared="#8f8e98", cama="#8c7f7a", matrimonial=True):
    """Cama contra la pared del fondo. cama (acostado), cama_der, sentado_cama (piernas estiradas), borde_cama (sentado), junto_cama, junto_cama_der, sobre_cama (parado), pies_cama, centro, puerta."""
    x0, x1, y0, y1, H = -2.6, 2.6, -2.7, 2.1, 2.75
    pa = mat("pared_d", pared, .9, grano=.02, escala=40, relieve=.05)
    K.cuarto(x0, x1, y0, y1, H, pa, [("izq", -1.6, -.72, 0, 2.05)], mat("zocalo_d", "#d9d6d0", .6), mat("techo_d", "#c9c7c4", .9))
    piso(x0, x1, y0, y1, madera("#8a6245", .5, "y"))
    K.piso(-1.5, 1.5, -2.1, .2, mat("alfombra", "#a9a39a", .95, grano=.08, relieve=.2), .012)
    an = 1.6 if matrimonial else 1.0
    cx = .35
    with en(cx, y1 - .02):
        K.cama(an, 2.20, .54, cama)
    with en(cx, 0):
        fr = K.frazada(an, y1 - 2.36, y1 - .86, .54, -.36 if matrimonial else 0.)
        fr2 = K.frazada(an, y1 - 2.36, y1 - .72, .54, 99, nombre="frazada_lisa")
    for s in (-1, 1):
        x = cx + s * (an / 2 + .36)
        caja(x - .24, x + .24, y1 - .46, y1 - .02, .08, .50, madera("#5f432f", .45, "x"), .006)
        for z in (.20, .38):
            K.esfera(x, y1 - .47, z, .014, mat("tacha", "#b48a4c", .3, .9))
        K.lampara_mesa(x, y1 - .24, .50, 17 if noche else 5, "#ffcf96", noche)
    with en(0, y1):
        K.cuadro(cx - .45, 1.72, .56, .72, "#5d7f86", "#8a5f36")
        K.cuadro(cx + .45, 1.78, .60, .46, "#a9a25c", "#8a5f36")
    with en(x0, -1.16, 270):                                    # puerta y pared izquierda
        pass
    with en(x0, -1.16, 90):
        K.marco_puerta(0, .88, 2.05, mat("marco_p", "#dedbd4", .6))
        K.hoja(0, .88, 2.05, madera("#a9835c", .5, "z"), 0)
    with en(x1, -.4, 270):
        K.ventana(0, .95, 2.15, 1.3, brilla("noche_v", "#1b2a55", .6) if noche else brilla("dia_v", "#dfeaf6", 1.5))
        for s in (-1, 1):
            for i in range(7):
                x = s * (.62 + i * .055)
                tubo((x, -.09 - .02 * (i % 2), .25), (x, -.09 - .02 * (i % 2), 2.38), .036, mat("cortina", "#7d879c", .95, grano=.04), 10)
        tubo((-1.15, -.10, 2.40), (1.15, -.10, 2.40), .014, mat("hierro", "#24272c", .5, .4), 10)
    with en(x0 + .35, 1.0, 90):                                  # cómoda
        caja(-.55, .55, -.02, .33, .06, .86, madera("#6f4f37", .45, "x"), .008)
        for z in (.14, .40, .66):
            caja(-.52, .52, -.04, -.01, z - .02, z + .20, madera("#7b5a40", .45, "x"), .006)
    if noche:
        area((x1 - .3, -.4, 1.6), (0, 0, .6), 16, 1.2, "#86a4ff")
        area((0, -2.3, 2.5), (.3, 1., .6), 11, 2., "#9fb4ff", sombra=False)
    else:
        area((x1 - .25, -.4, 1.6), (-.6, .2, .8), 85, 1.2, "#eaf3ff")
        area((0, -.6, H - .05), (0, -.6, 0), 42, 2.6, "#fff1df")
    ec = cx - .36 if matrimonial else cx
    L = dict(cama=(ec, y1 - .22, 0, dict(alto=.54, pose="acostado")), cama_der=(cx + .38, y1 - .22, 0, dict(alto=.54, pose="acostado")), sentado_cama=(ec, y1 - .62, 0, dict(asiento=.54, pose="en_cama")),
             borde_cama=(cx - an / 2 + .12, y1 - 1.25, 270, dict(asiento=.54)), junto_cama=(cx - an / 2 - .26, y1 - .86, 90), junto_cama_der=(cx + an / 2 + .26, y1 - .95, 270),
             pies_cama=(cx, y1 - 2.85, 180), centro=(-.7, -1.2, 0), puerta=(x0 + .55, -1.16, 90), sobre_cama=(cx, y1 - 1.3, 0, dict(alto=.54)))
    return dict(lugares=L, mundo=cielo("#1a2545" if noche else "#cfd6df", None, .30 if noche else .42), expo=1.15 if noche else .55, gama=1.20 if noche else 1.04, partes=dict(frazada=fr, frazada_lisa=fr2))


@ambiente_nuevo
def living(noche=False, pared="#d9cfc0", sofa="#5b7a74"):
    """sofa, sofa_izq, sofa_der (sentados), centro, tele (de espaldas a la cámara), puerta, entrada, detras."""
    x0, x1, y0, y1, H = -3., 3., -2.8, 2., 2.8
    K.cuarto(x0, x1, y0, y1, H, mat("pared_l", pared, .9, grano=.02, escala=40, relieve=.05), [("izq", -1.6, -.7, 0, 2.05)], mat("zocalo_d", "#d9d6d0", .6), mat("techo_d", "#e2dfda", .9))
    piso(x0, x1, y0, y1, madera("#a57c56", .45, "x"))
    piso(-1.7, 1.7, -1.7, .9, mat("alfombra_l", "#9b5a4a", .95, grano=.08, relieve=.2), .012)
    with en(0, y1 - .62):
        K.sofa(2.15, sofa)
    with en(0, -.35):
        K.mesa(.95, .50, .34, "#8a6242")
    with en(0, y1):
        K.cuadro(-.62, 1.72, .60, .80, "#c98f4e", "#4a3526")
        K.cuadro(.12, 1.78, .60, .60, "#4f7a84", "#4a3526")
        K.cuadro(.80, 1.70, .50, .70, "#a94f45", "#4a3526")
    with en(x1, -.3, 270):
        K.ventana(0, .7, 2.3, 1.7, brilla("noche_v", "#1b2a55", .6) if noche else brilla("dia_v", "#dfeaf6", 1.5), hojas=3)
    with en(x0, -1.15, 90):
        K.marco_puerta(0, .9, 2.05, mat("marco_p", "#dedbd4", .6))
        K.hoja(0, .9, 2.05, madera("#a9835c", .5, "z"))
    K.planta(x1 - .45, y1 - .4, 1.4)
    with en(-1.62, y1 - .45):
        caja(-.24, .24, -.24, .24, .02, .52, madera("#5f432f", .45, "x"), .006)
    K.lampara_mesa(-1.62, y1 - .45, .52, 26 if noche else 9)
    if noche:
        area((0, 0, H - .05), (0, 0, 0), 14, 2., "#ffd7a3")
    else:
        area((x1 - .25, -.3, 1.6), (0, .2, .8), 95, 1.6, "#eef5ff")
        area((0, -.4, H - .05), (0, -.4, 0), 55, 3., "#fff1df")
    s = dict(asiento=.45)
    return dict(lugares=dict(sofa=(0, y1 - .72, 0, s), sofa_izq=(-.52, y1 - .72, 0, s), sofa_der=(.52, y1 - .72, 0, s), centro=(0, -1.3, 0), tele=(0, -2.1, 180), puerta=(x0 + .55, -1.15, 90), entrada=(x0 + 1.1, -1.15, 90), detras=(1.7, .2, 270)),
                mundo=cielo("#1a2545" if noche else "#d6dbe2", None, .30 if noche else .45), expo=.7, gama=1.15 if noche else 1.04)


@ambiente_nuevo
def bano(noche=False, pared="#cfe0dd"):
    """inodoro (sentado), lavatorio (de perfil, mirando al espejo), centro, puerta, atras."""
    x0, x1, y0, y1, H = -1.5, 1.5, -1.9, 1.5, 2.6
    az = lambda e: baldosas(pared, "#eef3f2", .20, .20, 0., .25, .04, .004, e)
    K.cuarto(x0, x1, y0, y1, H, dict(fondo=az("y"), frente=az("y"), izq=az("x"), der=az("x")), [("fondo", .30, 1.14, 0, 2.05)], None, mat("techo_d", "#e2dfda", .9))
    piso(x0, x1, y0, y1, baldosas("#7f8f96", "#5f6d73", .33, .33, 0., .4, .05, .006))
    lo = mat("loza", "#eeeeec", .12, brillo=.6)
    with en(-.85, y1 - .42):                                    # inodoro, mira a -y
        K.torno([(.13, 0), (.12, .12), (.17, .28), (.205, .38), (.205, .40), (.13, .40)], lo, 0, -.08).scale.y = 1.
        K.blando(-.20, .20, .17, .38, .38, .80, lo, .03)
        K.torno([(.215, .40), (.215, .425), (.11, .425)], lo, 0, -.08)
        tubo((.12, .16, .72), (.17, .16, .72), .012, mat("cromo", "#d9dce0", .15, .9), 10)
    with en(x1 - .27, -.45, 270):                               # lavatorio y espejo en la pared derecha
        K.blando(-.42, .42, -.24, .25, .72, .88, lo, .04)
        caja(-.36, .36, -.14, .24, .02, .72, mat("mueble_b", "#8a6a4d", .5), .008)
        tubo((0, .16, .88), (0, .16, 1.02), .014, mat("cromo", "#d9dce0", .15, .9), 10)
        tubo((0, .16, 1.02), (0, .02, 1.00), .012, mat("cromo", "#d9dce0", .15, .9), 10)
        caja(-.40, .40, .245, .262, 1.15, 2.0, mat("espejo", "#dfe4ea", .03, 1., 1.), 0)
        caja(-.42, .42, .20, .262, 2.05, 2.12, brilla("tubo_b", "#ffffff", 3.5), .004)
    with en(.72, y1):
        K.marco_puerta(0, .84, 2.05, mat("marco_p", "#dedbd4", .6))
        K.hoja(0, .84, 2.05, mat("puerta_b", "#e6e4df", .5), 0)
    area((0, -.1, H - .05), (0, -.1, 0), 46 if not noche else 30, 1.2, "#fbfdff")
    area((x1 - .5, -.45, 1.9), (-.6, .2, 1.), 16, .8, "#f5fbff", sombra=False)
    return dict(lugares=dict(inodoro=(-.85, y1 - .52, 0, dict(asiento=.42)), lavatorio=(x1 - .78, -.45, 90), centro=(0, -.3, 0), puerta=(.72, y1 - .35, 0), atras=(0, -1.3, 180)), mundo=cielo("#d6dee2", None, .35), expo=.9, gama=1.04)


@ambiente_nuevo
def pasillo(noche=False, pared="#3f8f86", pared2="#c9b9a6", puertas=3, abierta=None):
    """Corredor de departamentos a lo largo de y. centro, lejos, cerca, puerta1…n (parado en la puerta, mirando al pasillo), frente1…n (afuera, mirando la puerta)."""
    an, y0, y1, H = 1.9, -8.5, 6., 2.7                         # largo hacia la cámara, para que no se vea el borde
    m = an / 2
    H1, H2, L = [], [], dict(centro=(0, 0, 0), lejos=(0, 5.5, 0), cerca=(0, -2.2, 0), medio=(0, 2.4, 0))
    ys = [-.2 + 2.5 * i for i in range(puertas)]
    for i, y in enumerate(ys):
        (H1 if i % 2 == 0 else H2).append(y)
    pa = mat("pared_p", pared, .8, grano=.02, escala=40, relieve=.05)
    K.cuarto(-m, m, y0, y1, H, pa, [("der", y - .46, y + .46, 0, 2.08) for y in H1] + [("izq", y - .46, y + .46, 0, 2.08) for y in H2], mat("zocalo_d", "#d9d6d0", .6), mat("techo_d", "#d9d6d0", .9))
    piso(-m, m, y0, y1, madera("#8c5f40", .35, "y"))
    piso(-.5, .5, y0, y1, mat("camino", "#9c4030", .95, grano=.08, relieve=.2), .01)
    ma, ho = mat("marco_p", "#e6e3dc", .6), madera("#a06a3c", .45, "z")
    for i, y in enumerate(ys):
        s = 1 if i % 2 == 0 else -1
        with en(s * m, y, 270 if s > 0 else 90):
            K.marco_puerta(0, .92, 2.08, ma)
            K.hoja(0, .92, 2.08, ho, 82 if abierta == i + 1 else 0)
            caja(-.06, .06, -.006, .05, 1.55, 1.67, mat("chapa", "#d4b560", .3, .8), .003)
            piso(-.40, .40, -.62, -.12, mat("felpudo", "#6d5640", .95, grano=.1, relieve=.3), .014)
        if abierta == i + 1:                                    # el cuarto que se ve detrás
            with en(s * m, y, 270 if s > 0 else 90):
                b = mat("adentro", "#2f86a8", .9)
                plano([(-1.6, 2.6, 0), (1.6, 2.6, 0), (1.6, 2.6, 2.7), (-1.6, 2.6, 2.7)], b)
                plano([(-1.6, .05, .0), (1.6, .05, .0), (1.6, 2.6, .0), (-1.6, 2.6, .0)], madera("#8c5f40", .35, "x"))
                area((0, 1.4, 2.5), (0, 1.4, 0), 25, 1.2, "#ffe6c4")
        L[f"puerta{i + 1}"], L[f"frente{i + 1}"] = (s * (m - .12), y, 270 if s > 0 else 90), (-s * (m - .62), y, 90 if s > 0 else 270)
    for y in (-7.2, -4.4, -1.6, 1.2, 4.):
        K.torno([(.13, 0), (.16, .05), (.16, .07)], brilla("plafon", "#fff2dc", 3.2), 0, y, H - .07).visible_shadow = False
        area((0, y, H - .10), (0, y, 0), 26 if not noche else 10, .5, "#ffe9cc")
    area((0, -2.6, 1.9), (0, 2, 1.), 12, 1.2, "#eef4ff", sombra=False)
    return dict(lugares=L, mundo=cielo("#cfd3da", None, .32), expo=.95, gama=1.06)


@ambiente_nuevo
def ascensor(abierto=1., pared="#6f7178"):
    """adentro, adentro_izq, adentro_der (mirando a la puerta), puerta, afuera, afuera_izq. Las puertas miran a -y."""
    H, an, h = 2.35, 1.66, .62                                  # h = medio ancho de la puerta: entran dos personas
    ac, pn = mat("acero", "#b9bdc4", .35, .6, grano=.02, escala=200), madera("#b98d5e", .45, "z")
    pa = mat("pared_h", pared, .9, grano=.03, escala=35, relieve=.06)
    m = an / 2
    K.pared((-3, 0), (3, 0), 3., pa, [(3 - h, 3 + h, 0, 2.12)])              # hall: se ve mirando a +y… la pared mira hacia -y
    K.pared((3, 0), (-3, 0), 3., pa, [(3 - h, 3 + h, 0, 2.12)])
    piso(-3, 3, -4, .1, baldosas("#8f9299", "#6f7278", .6, .6, 0., .3, .04, .005))
    for a, b, z0, z1 in ((-h - .12, -h, 0, 2.24), (h, h + .12, 0, 2.24), (-h, h, 2.12, 2.24)):
        caja(a, b, -.05, .16, z0, z1, ac, .006)
    caja(-.16, .16, -.03, 0, 2.40, 2.56, mat("visor", "#1b1c20", .3), .005)
    caja(-.03, .03, -.034, -.028, 2.45, 2.51, brilla("visor_l", "#ff9a6a", 3.))
    caja(.88, .98, -.02, 0, 1.0, 1.2, ac, .004)
    caja(.915, .945, -.026, -.018, 1.08, 1.12, brilla("boton", "#ffe9a8", 3.), .002)
    y0, y1 = .16, 1.55                                          # cabina
    piso(-m, m, .1, y1, mat("piso_a", "#5b5f66", .5, grano=.08))
    K.techo(-m, m, .1, y1, H, mat("techo_a", "#c9ccd1", .5))
    K.pared((m, y0), (m, y1), H, ac)
    K.pared((m, y1), (-m, y1), H, ac)
    K.pared((-m, y1), (-m, y0), H, ac)
    for i in range(3):
        a = -m + .05 + i * (an - .06) / 3
        caja(a, a + (an - .06) / 3 - .04, y1 - .02, y1, .12, 2.12, pn, .004)
    for s in (-1, 1):
        for i in range(2):
            y = y0 + .08 + i * .64
            q, w = sorted((s * m, s * (m - .02)))
            caja(q, w, y, y + .58, .12, 2.12, pn, .004)
    tubo((-m + .05, y1 - .06, .92), (m - .05, y1 - .06, .92), .018, ac, 12)
    caja(-.5, .5, .55, 1.2, H - .012, H - .002, brilla("plafon_a", "#ffffff", 3.4))
    pu = []
    for s in (-1, 1):
        x = s * h * (.5 + abierto)
        o = K.objeto("puerta_ascensor", [(u, v, w) for u in (-h / 2 - .002, h / 2 + .002) for v in (.05, .08) for w in (0, 2.13)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], ac, False)
        o.location.x = x
        pu.append(o)
    area((0, .85, H - .05), (0, .85, 0), 26, .8, "#fbfdff")
    area((0, -2., 2.9), (0, -1.2, 0), 60, 2., "#f3f7ff")
    area((0, -3.2, 1.8), (0, 0, 1.2), 10, 1.4, "#f3f7ff", sombra=False)
    return dict(lugares=dict(adentro=(0, .92, 0), adentro_izq=(-.31, .90, 0), adentro_der=(.31, .98, 0), puerta=(0, -.14, 0), afuera=(0, -1.1, 180), afuera_izq=(-.55, -.9, 180), afuera_der=(.6, -1., 180), hall=(0, -2.4, 180)), mundo=cielo("#c9ced6", None, .32), expo=.72, gama=1.06, partes=dict(puertas=pu))


# ------------------------------------------------------------------ iglesia (casamiento o funeral)
@ambiente_nuevo
def iglesia(ataud=True, flores=True):
    """Alfombra roja a lo largo de y; el altar al fondo (+y). ataud (acostado), junto_ataud, alfombra, entrada, altar, banco1…10 (sentado mirando al altar; impares a la izquierda)."""
    x0, x1, y0, y1, H = -4.4, 4.4, -9., 6.4, 6.2
    pa, ma = mat("pared_i", "#a59a8b", .95, grano=.025, escala=30, relieve=.05), madera("#54331f", .4, "x")
    K.cuarto(x0, x1, y0, y1, H, pa, [("frente", -1., 1., 0, 3.3)], None, mat("techo_i", "#8b8176", .95))
    piso(x0, x1, y0, y1, baldosas("#cfc7b9", "#b3aa9b", .8, .8, 0., .5, .03, .006))
    ro = mat("alfombra_r", "#980c0d", .95, grano=.05, escala=150, relieve=.15)
    piso(-.95, .95, y0, 3.55, ro, .012)
    for i in range(6):                                          # escalones del altar
        y = 3.6 + i * .32
        caja(-3.6, 3.6, y, y1, .16 * i, .16 * (i + 1), mat("piedra", "#8f877b", .9, grano=.03), .006)
        caja(-.95, .95, y - .006, y + .33, .16 * i + .01, .16 * (i + 1) + .008, ro)
    af = brilla("afuera", "#fbfaf6", 3.)                        # puerta abierta al día: brilla hacia adentro y no se ve desde afuera
    af.use_backface_culling = af.use_backface_culling_shadow = True
    plano([(1., y0 - .02, 0), (-1., y0 - .02, 0), (-1., y0 - .02, 3.3), (1., y0 - .02, 3.3)], af)
    piso(-6, 6, y0 - 9, y0 - .02, baldosas("#b9b4aa", "#a39d92", .6, .6))
    for s in (-1, 1):
        a, b = sorted((s * 1., s * 1.14))
        caja(a, b, y0 - .05, y0 + .1, 0, 3.4, ma, .008)
        with en(s * 1., y0 + .05, 0):
            q, w = sorted((0, s * .06))
            caja(q, w, 0, .95, .02, 3.28, ma, .006)
    caja(-1.14, 1.14, y0 - .05, y0 + .1, 3.3, 3.44, ma, .008)
    # vitrales
    co = ["#c94f4a", "#4f7fc4", "#58a86c", "#d9b54a", "#8c63b8", "#cf7ea3"]
    rg = np.random.default_rng(4)
    for s in (-1, 1):
        for y in (-6.4, -3.6, -.8, 2.0):
            with en(s * x1, y, 270 if s > 0 else 90):
                caja(-.62, .62, -.05, .02, 1.7, 4.3, mat("plomo", "#3a3029", .6), .006)
                for i in range(3):
                    for j in range(6):
                        a, z = -.55 + i * .375, 1.77 + j * .42
                        plano([(a, -.056, z), (a + .35, -.056, z), (a + .35, -.056, z + .39), (a, -.056, z + .39)], brilla("vitral_" + co[rg.integers(6)], co[rg.integers(6)], 1.25))
    # bancos
    L = {}
    fl, ve = [mat("flor1", "#e6b8c0", .8), mat("flor2", "#f1eee6", .8)], mat("hojas", "#5d7a4e", .8)
    k = 0
    for i in range(5):
        y = 1.0 - 1.5 * i
        for s in (-1, 1):
            k += 1
            a, b = sorted((s * 1.35, s * 3.95))
            caja(a, b, y - .22, y + .22, .41, .46, ma, .006)
            caja(a, b, y - .30, y - .24, .40, .98, ma, .008)    # respaldo atrás (miran a +y)
            for x in (a, b):
                caja(x - .03, x + .03, y - .32, y + .26, 0, .98 if abs(x) < 2 else .9, ma, .008)
            if flores and i < 4:
                x = s * 1.29
                for q in range(9):
                    K.caja(x - .05 + .04 * rg.uniform(-1, 1), x + .03 + .04 * rg.uniform(-1, 1), y - .32 + .05 * rg.uniform(-1, 1), y - .25 + .05 * rg.uniform(-1, 1), .72 + .012 * q, .79 + .014 * q, fl[q % 2], .01)
            L[f"banco{k}"] = (s * (1.95 + .5 * (i % 2)), y - .02, 180, dict(asiento=.46))
    # candelabros
    do = mat("dorado", "#b98f45", .3, .85)
    for x, y in ((-1.5, 2.0), (1.5, 2.0), (-1.5, 3.2), (1.5, 3.2)):
        K.torno([(.15, 0), (.13, .03), (.025, .07), (.02, 1.15), (.08, 1.2), (.08, 1.22)], do, x, y, 0, 20)
        K.torno([(.045, 1.22), (.045, 1.62)], mat("vela", "#efe9da", .6), x, y, 0, 20)
        K.esfera(x, y, 1.66, .02, brilla("llama", "#ffd27a", 14.), 2.).visible_shadow = False
        punto((x, y, 1.72), 9, "#ffc27a", .03, False)
    for s in (-1, 1):                                           # cordón
        K.torno([(.13, 0), (.12, .03), (.022, .05), (.022, .88), (.045, .92), (.001, .96)], do, s * 1.05, .2, 0, 20)
    pts = [(-1.05 + 2.1 * t, .2, .82 - .30 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)]
    if ataud:
        yc, z0 = 2.55, .62                                      # la cabeza queda en +x, como se ve desde los bancos
        md, bl = madera("#7a4421", .25, "x"), mat("satin", "#ece6da", .7, grano=.02)
        for a in (-.72, .42):
            caja(a, a + .30, yc - .26, yc + .26, 0, z0, ro, .01)
        for q, w in ((yc - .37, yc - .33), (yc + .33, yc + .37)):
            caja(-1.08, 1.08, q, w, z0, z0 + .46, md, .008)
        for q, w in ((-1.10, -1.06), (1.06, 1.10)):
            caja(q, w, yc - .37, yc + .37, z0, z0 + .46, md, .008)
        caja(-1.06, 1.06, yc - .33, yc + .33, z0, z0 + .12, bl, .02)
        for q, w in ((yc - .33, yc - .30), (yc + .30, yc + .33)):
            caja(-1.06, 1.06, q, w, z0 + .1, z0 + .45, bl, .008)
        for q, w in ((yc - .39, yc - .32), (yc + .32, yc + .39)):
            caja(-1.12, 1.12, q, w, z0 + .45, z0 + .48, do, .006)
        for q, w in ((-1.12, -1.05), (1.05, 1.12)):
            caja(q, w, yc - .39, yc + .39, z0 + .45, z0 + .48, do, .006)
        caja(-1.10, 1.10, yc + .37, yc + .42, z0 + .48, z0 + 1.12, md, .01)      # tapa abierta
        caja(-1.03, 1.03, yc + .355, yc + .375, z0 + .53, z0 + 1.07, bl, .01)
        for x in (-.7, 0, .7):
            tubo((x - .16, yc - .405, z0 + .24), (x + .16, yc - .405, z0 + .24), .012, do, 10)
        K.blando(.62, .98, yc - .26, yc + .26, z0 + .11, z0 + .20, bl, .04)
        L["ataud"] = (.80, yc, 270, dict(alto=z0 + .12, pose="acostado"))
        L["junto_ataud"], L["junto_ataud_izq"] = (.35, yc - .85, 180), (-.45, yc - .85, 180)
    else:
        with en(0, 4.2, 0, .32):
            K.mesa(1.8, .7, .95, "#e8e2d4", "#e8e2d4")
        L["pareja_izq"], L["pareja_der"] = (-.42, 2.9, 90), (.42, 2.9, 270)
    L.update(alfombra=(0, -3.2, 180), entrada=(0, -8., 180), centro=(0, -1., 180), altar=(0, 4.0, 0, dict(alto=.32)), saliendo=(0, -2., 0), pasillo=(0, -5.5, 180))
    area((0, y0 + .5, 2.4), (0, 0, .8), 190, 2., "#fff6e6", 3.)
    area((0, -1.5, H - .1), (0, -1.5, 0), 230, 5., "#ffe7c8", 8.)
    area((0, 2.2, 5.6), (0, 2.6, .8), 90, 1.6, "#ffe9cc")
    for s in (-1, 1):
        area((s * 4.2, -1., 3.), (0, 0, .8), 30, 2., "#f0e4ff", 5., False)
    return dict(lugares=L, mundo=cielo("#d8cfc2", None, .30), expo=.45, gama=1.05)


# ------------------------------------------------------------------ trabajo y salidas
@ambiente_nuevo
def oficina(noche=False, pared="#c9cfd6"):
    """escritorio (sentado detrás), visita, visita_der (sentados enfrente), companero, companero_der (parados atrás), centro, puerta, junto_escritorio."""
    x0, x1, y0, y1, H = -3., 3., -3.4, 2.2, 2.8
    K.cuarto(x0, x1, y0, y1, H, mat("pared_o", pared, .9, grano=.02, escala=40, relieve=.05), [("izq", -2.4, -1.5, 0, 2.08)], mat("zocalo_o", "#5f6670", .6), mat("techo_o", "#dfe2e5", .9))
    piso(x0 - 1, x1 + 1, y0 - 5, y1, mat("alfombra_o", "#5a6472", .95, grano=.08, escala=260, relieve=.2))
    with en(0, .55):
        K.mesa(1.75, .80, .74, "#b98d5e", "#3a3d44")
        caja(-.85, .85, -.34, -.32, .15, .70, madera("#b98d5e", .45, "x"), .004)
        ne = mat("plastico", "#1f2126", .4, brillo=.4)
        with en(.60, .10, 222):                                 # monitor mirando al que está sentado, corrido para no taparlo
            caja(-.29, .29, -.02, .01, .90, 1.25, ne, .006)
            caja(-.27, .27, -.024, -.018, .92, 1.23, brilla("pantalla_o", "#8fc1ee", 1.6))
            tubo((0, .01, .74), (0, .01, .95), .018, ne, 10)
            caja(-.12, .12, -.08, .08, .74, .752, ne, .004)
        caja(-.02, .36, .12, .25, .74, .765, ne, .004)
        for i in range(4):
            caja(-.72 + .004 * i, -.50 + .004 * i, -.16, .14, .74 + .012 * i, .752 + .012 * i, mat("papel", "#ece9e2", .9))
        K.torno([(.038, 0), (.042, .09), (.036, .09), (.034, .02)], mat("taza", "#c0453a", .4), -.34, .06, .74, 24)
    with en(0, 1.32):
        K.silla("#23262d", "#3a3d44", .47)
    for x in (-.48, .48):
        with en(x, -.62, 180):
            K.silla("#3f5f8a", "#3a3d44", .46)
    with en(0, y1):
        K.ventana(.9, .9, 2.3, 2.3, brilla("noche_v", "#1b2a55", .6) if noche else brilla("dia_o", "#dbe8f5", 1.35), "#d9dce0", 3)
        for i in range(12):                                     # persiana
            caja(-.22, 2.02, -.06, -.045, 1.72 + i * .05, 1.725 + i * .05 + .022, mat("persiana", "#e4e6e8", .7))
        K.cuadro(-1.5, 1.7, .55, .42, "#d9d2bf", "#2b2b2e")
        K.cuadro(-.85, 1.7, .42, .42, "#46688f", "#2b2b2e")
    with en(-2.35, y1 - .22):
        for i in range(4):
            caja(-.5, .5, -.20, .2, .02 + i * .33, .33 + i * .33, mat("archivo", "#8b929c", .5, .3), .006)
            tubo((-.09, -.22, .2 + i * .33), (.09, -.22, .2 + i * .33), .009, mat("cromo", "#d9dce0", .15, .9), 8)
    K.planta(x1 - .45, y1 - .5, 1.5, "#e2ded6")
    with en(x0, -1.95, 90):
        K.marco_puerta(0, .9, 2.08, mat("marco_o", "#8b929c", .5))
        K.hoja(0, .9, 2.08, madera("#a9835c", .5, "z"))
    for x in (-1.4, 1.4):
        for y in (-2., .4):
            caja(x - .3, x + .3, y - .6, y + .6, H - .012, H - .002, brilla("plafon_a", "#ffffff", 3.4))
            area((x, y, H - .04), (x, y, 0), 34 if not noche else 16, .6, "#f6fbff", 1.2)
    area((.9, y1 - .3, 1.8), (0, -1, .8), 45 if not noche else 4, 2., "#eaf3ff")
    s = dict(asiento=.46)
    return dict(lugares=dict(escritorio=(0, 1.24, 0, s), visita=(-.48, -.56, 180, s), visita_der=(.48, -.56, 180, s), centro=(0, -1.9, 0), companero=(-1.5, 1.3, 0), companero_der=(1.6, 1.0, 330), puerta=(x0 + .6, -1.95, 90), junto_escritorio=(-1.25, .5, 90), frente_escritorio=(0, -.35, 180)),
                mundo=cielo("#cfd6df", None, .38), expo=.7, gama=1.05)


@ambiente_nuevo
def restaurante(noche=True, pared="#7a3b34"):
    """mesa_izq y mesa_der (enfrentados, de perfil a la cámara), mozo, centro, entrada, mesa2_izq, mesa2_der, mesa3_izq, mesa3_der (para extras)."""
    x0, x1, y0, y1, H = -3.8, 3.8, -3., 3.2, 3.
    K.cuarto(x0, x1, y0, y1, H, mat("pared_r", pared, .9, grano=.03, escala=30, relieve=.06), (), None, mat("techo_r", "#4a3b34", .9))
    piso(x0 - 1, x1 + 1, y0 - 5, y1, madera("#6e4a30", .4, "x"))
    for a, b, c, d in ((x0, x1, y1 - .03, y1),):
        caja(a, b, c, d, 0, 1.05, madera("#54331f", .45, "z"), .006)
    L = dict(centro=(0, -1.6, 0), mozo=(0, .75, 0), entrada=(-3., -1.6, 90), de_pie=(1.5, .3, 270))
    lo, vi = mat("loza", "#eeeeec", .12, brillo=.6), velo("copa", "#eaf1f8", .35, .9)
    s = dict(asiento=.46)
    for i, (x, y) in enumerate(((0, 0), (-2.2, 1.9), (1.9, 2.0))):
        with en(x, y):
            K.mesa(.80, .80, .74)
            c = mat("mantel", "#ece7de", .9, grano=.02)
            caja(-.43, .43, -.43, .43, .738, .748, c, .004)
            for a, b, p, q in ((-.43, .43, -.435, -.43), (-.43, .43, .43, .435), (-.435, -.43, -.43, .43), (.43, .435, -.43, .43)):
                caja(a, b, p, q, .50, .748, c)
            for g in (90, 270):
                with en(-.70 if g == 90 else .70, 0, g):
                    K.silla("#8a2f2a", "#3a2519")
                k = -1 if g == 90 else 1
                K.torno([(.12, 0), (.125, .012), (.08, .006)], lo, k * .24, 0, .748, 28)
                K.torno([(.032, 0), (.006, .006), (.006, .08), (.036, .11), (.034, .17)], vi, k * .14, .22, .748, 20).visible_shadow = False
            K.torno([(.035, 0), (.035, .07)], mat("vela", "#efe9da", .6), 0, .05, .748, 20)
            K.esfera(0, .05, .84, .012, brilla("llama", "#ffd27a", 14.), 2.).visible_shadow = False
            punto((0, .05, .95), 9, "#ffb869", .04, False)
        n = "" if i == 0 else str(i + 1)
        L[f"mesa{n}_izq"], L[f"mesa{n}_der"] = (x - .70, y, 90, s), (x + .70, y, 270, s)
    with en(0, y1 - .03):
        K.cuadro(-1.2, 1.85, .8, .6, "#c98f4e", "#c7a24a")
        K.cuadro(1.2, 1.85, .8, .6, "#4f7a84", "#c7a24a")
        K.ventana(0, 1.2, 2.5, 1.2, brilla("noche_v", "#1b2a55", .6) if noche else brilla("dia_v", "#dfeaf6", 1.5), "#54331f")
    for x, y in ((0, 0), (-2.2, 1.9), (1.9, 2.)):
        tubo((x, y, 2.05), (x, y, H), .006, mat("hierro", "#24272c", .5, .4), 6)
        K.torno([(.20, 0), (.06, .19), (.02, .2)], brilla("tulipa", "#ffcf8a", 2.6), x, y, 1.90, 28).visible_shadow = False
        punto((x, y, 1.86), 42 if noche else 26, "#ffcb8c", .10)
    area((0, -2.6, 2.6), (0, .5, .9), 30 if noche else 80, 2.4, "#ffe6c8" if noche else "#fff8ee", sombra=False)
    K.planta(x1 - .5, y1 - .5, 1.6)
    return dict(lugares=L, mundo=cielo("#6d5140" if noche else "#d6cfc6", None, .32), expo=.8, gama=1.12 if noche else 1.05)


@ambiente_nuevo
def fondo(color="#9fb4c8", noche=False):
    """Fondo liso sin fin: para pruebas, listas y remates. centro, izq, der, atras."""
    m = mat("sinfin", color, .95)
    V, F = [], []
    for i, (y, z) in enumerate([(-14., 0.), (4., 0.)] + [(4 + 3 * math.sin(a), 3 - 3 * math.cos(a)) for a in np.linspace(.1, math.pi / 2, 12)] + [(7., 14.)]):
        V += [(-22, y, z), (22, y, z)]
        if i:
            F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    K.objeto("sinfin", V, F, m)
    area((-3., -4., 4.), (0, 0, 1.), 330, 2.5, "#fff4e6")
    area((3.5, -3., 2.5), (0, 0, 1.), 80, 3., "#e6f0ff")
    area((0, 3., 4.5), (0, 0, 1.), 120, 2., "#ffffff")
    return dict(lugares=dict(centro=(0, 0, 0), izq=(-.8, 0, 0), der=(.8, 0, 0), atras=(0, 1.8, 0), cerca=(0, -2, 0)), mundo=cielo(color, None, 1.1), expo=.35, gama=1.04)
