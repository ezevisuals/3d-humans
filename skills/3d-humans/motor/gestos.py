"""Qué hacen las manos y el cuerpo. Se usan por nombre en el guion:  der="telefono", izq="cadera", brazos="cruzados", pose="sentado".

Los puntos están medidos sobre un adulto de hombros a 1,486 m y se escalan a cada persona. +x = su izquierda (para la derecha se espeja), -y = adelante.
Un gesto nuevo (en guion.py):  @gesto  def mi_gesto(a, l, **op): return g(a, l, muñeca, dedos hacia, palma hacia, cierre, codo hacia)"""
import math

from mathutils import Matrix, Vector

from base import giro as gr, Z

GESTOS, BRAZOS = {}, {}
RESTO = dict(ind="puño", mid="puño", rin="puño", pin="puño", thu="puño")
SOSTIENE = dict(ind="abierta", mid="abierta", rin="abierta", pin="abierta", thu="agarra")      # un teléfono apoyado en los dedos
NUM = {1: {**RESTO, "ind": 4}, 2: {**RESTO, "ind": 4, "mid": 4}, 3: {**RESTO, "ind": 4, "mid": 4, "rin": 4}, 4: dict(ind=4, mid=4, rin=4, pin=4, thu="puño"), 5: "abierta"}


def gesto(f):
    GESTOS[f.__name__] = f
    return f


def g(a, l, m, d, p, c=13, o=None, pega="spine_03", **k):
    """Gesto pegado a un hueso, espejado si es la mano derecha."""
    s = 1 if l == "l" else -1
    e = a.med["hombro"] / 1.486
    e = lambda v, u=e: (lambda t: Vector((v(t)[0] * s, v(t)[1], v(t)[2])) * u) if callable(v) else Vector((v[0] * s, v[1], v[2])) * u
    if pega and pega[-2:] == "_x":
        pega = pega[:-1] + l
    return dict(m=e(m), d=e(d, 1), p=e(p, 1), c=c, o=(o[0] * s, o[1], o[2]) if o else None, pega=pega, **k)


# ------------------------------------------------------------------ sueltos y del estilo
@gesto
def suelto(a, l): return None


@gesto
def cadera(a, l):
    """Mano en la cintura, codo afuera."""
    return g(a, l, (.232, -.005, 1.075), (-.25, -.72, -.62), (-.92, .10, .22), 22, (.95, .50, -.10), "spine_01")


@gesto
def cruzado(a, l):
    """LA mano de la caminata rara: antebrazo cruzado a la altura del hombro y la mano que cuelga muerta."""
    def v(t):
        return .5 + .5 * math.sin(getattr(a, "fase", 0.) - .6)
    return g(a, l, lambda t: (.03 - .05 * v(t), -.285 - .03 * v(t), 1.445 - .085 * v(t)), lambda t: (-.28, -.20 - .25 * v(t), -.92), (.10, .95, -.18), dict(ind=20, mid=9, rin=16, pin=24, thu="abierta"), (.92, -.25, .10))


@gesto
def espalda(a, l): return g(a, l, (.05, .185, 1.03), (-.80, .10, -.35), (0, 1, .1), 22, (.75, .75, -.4), "spine_01")


@gesto
def juntas(a, l):
    """Manos juntas adelante, como quien espera."""
    return g(a, l, (.075 if l == "l" else .085, -.215 if l == "l" else -.185, .985), (-.62, -.20, -.75), (.05, .95, .1), 18, (.75, .35, -.7), "pelvis")


@gesto
def cruzados(a, l):
    """Brazos cruzados sobre el pecho (usar en los dos: brazos="cruzados")."""
    if l == "l":
        return g(a, l, (-.070, -.235, 1.245), (-.93, .22, .18), (.10, .97, .1), 20, (.75, -.10, -.75))
    return g(a, l, (-.060, -.200, 1.205), (-.90, .30, .05), (.15, .95, .1), 20, (.75, -.10, -.8))


@gesto
def equis(a, l):
    """Antebrazos en cruz sobre el pecho, como en un ataúd."""
    return g(a, l, (-.095, -.215 if l == "l" else -.185, 1.33), (-.90, .06, .36), (0, 1, .05), "plana", (.72, -.10, -.7))


@gesto
def te(a, l): return g(a, l, (.735, -.02, 1.455), (1, 0, 0), (0, 0, -1), "abierta", (0, .5, -.6))


@gesto
def arriba(a, l):
    """Manos levantadas a los costados de la cara: «yo no fui»."""
    return g(a, l, (.335, -.20, 1.545), (.16, -.02, 1), (-.10, -1, 0), "abierta", (.75, .05, -.75))


@gesto
def al_cielo(a, l): return g(a, l, (.36, -.10, 1.94), (.25, -.05, 1), (-.4, -.8, 0), "abierta", (.8, .2, -.3))


# ------------------------------------------------------------------ hablar con las manos
def _cuenta(n):
    def f(a, l): return g(a, l, (.235, -.285, 1.445), (.05, -.05, 1), (-.10, -1, .0), NUM[n], (.70, .10, -.75))
    return f


for _n, _k in enumerate(("uno", "dos", "tres", "cuatro", "cinco"), 1):
    GESTOS[_k] = _cuenta(_n)


@gesto
def explica(a, l):
    """Palma hacia arriba que acompaña lo que dice."""
    s = 0 if l == "l" else 1.3
    f = lambda t: .5 * math.sin(t * 3.1 + s) + .5 * math.sin(t * 1.7 + 2 * s)
    return g(a, l, lambda t: (.235 + .03 * f(t), -.335 - .03 * f(t + .3), 1.135 + .045 * f(t)), lambda t: (-.10 + .2 * f(t), -.93, .22), (-.25, .15, 1), "abierta", (.55, .35, -.85))


@gesto
def encoge(a, l): return g(a, l, (.365, -.25, 1.19), (.74, -.60, .22), (-.12, -.10, 1), "abierta", (.35, .45, -.85))


@gesto
def para(a, l):
    """Alto: brazo estirado y palma al frente."""
    return g(a, l, (.13, -.52, 1.415), (0, -.12, 1), (0, -1, -.1), "plana", (.55, .1, -.85))


@gesto
def saluda(a, l): return g(a, l, lambda t: (.37 + .03 * math.sin(t * 9), -.17, 1.60), lambda t: (.32 * math.sin(t * 9), -.02, 1), (-.05, -1, 0), "abierta", (.8, .1, -.7))


@gesto
def puno(a, l): return g(a, l, (.23, -.33, 1.33), (-.1, -.25, 1), (-.95, .2, 0), "puño", (.65, .2, -.8))


@gesto
def reza(a, l): return g(a, l, (.030, -.245, 1.235), (-.02, -.22, 1), (-1, 0, 0), "plana", (.75, .15, -.7))


@gesto
def pulgar(a, l): return g(a, l, (.225, -.38, 1.27), (-.35, -.92, .05), (-.90, .32, 0), {**RESTO, "thu": "abierta"}, (.6, .3, -.8))


# ------------------------------------------------------------------ en la cara (van con la cabeza)
def _cara(a, p):
    """Punto respecto de la boca, en medidas de la cabeza."""
    e = a.med["hombro"] / 1.486
    return Vector((p[0], (a.h.labios.y + p[1]) / e, (a.h.labios.z + p[2]) / e))


@gesto
def menton(a, l):
    """Pensando: índice y pulgar en el mentón."""
    return g(a, l, _cara(a, (.045, -.105, -.135)), (-.28, .42, .86), (-.45, .80, -.35), dict(ind=32, mid=52, rin=62, pin=68, thu="abierta"), (.45, -.1, -.95), "head")


@gesto
def tapa_boca(a, l): return g(a, l, _cara(a, (.115, -.060, -.045)), (-.93, .05, .30), (-.05, 1, .05), 9, (.75, -.10, -.7), "head")


@gesto
def cachete(a, l): return g(a, l, _cara(a, (.105, -.005, -.115)), (-.02, .30, .95), (-1, .15, .05), "plana", (.75, -.2, -.75), "head")


@gesto
def cabeza(a, l):
    """Agarrarse la cabeza."""
    return g(a, l, _cara(a, (.165, .045, .125)), (-.50, .20, .84), (-.92, .1, -.4), 12, (.95, -.10, .10), "head")


@gesto
def frente(a, l): return g(a, l, _cara(a, (.120, -.075, .085)), (-.90, .20, .38), (-.15, .98, -.1), 12, (.85, -.10, -.5), "head")


@gesto
def oido(a, l):
    """Hablando por teléfono (con lleva="telefono")."""
    return g(a, l, _cara(a, (.140, .020, -.055)), (-.10, .42, .90), (-.96, .02, -.10), SOSTIENE, (.70, -.25, -.75), "head")


@gesto
def olfatea(a, l): return g(a, l, _cara(a, (.02, -.13, -.09)), (0, .55, .83), (0, .83, -.55), NUM[1], (.5, -.1, -.9), "head")


# ------------------------------------------------------------------ sentado
@gesto
def muslo(a, l):
    """Mano apoyada en el muslo."""
    return g(a, l, (.125, -.128, .735), (-.16, -.06, -1), (.0, 1, -.05), "abierta", (.8, -.45, .2), "thigh_x")


@gesto
def entre_piernas(a, l):
    """Manos que cuelgan entre las rodillas, como en el colectivo."""
    return g(a, l, (.075, -.150, .690), (-.62, .10, -.75), (-.1, 1, .2), "abierta", (.7, -.5, .3), "thigh_x")


# ------------------------------------------------------------------ con teléfono u objetos
@gesto
def telefono(a, l):
    """Mirando el teléfono en la mano (con lleva="telefono")."""
    return g(a, l, (.030, -.335, 1.185), (-.12, -.80, .58), (.0, .56, .82), SOSTIENE, (.55, .10, -.82))


@gesto
def lleva(a, l):
    """Sostiene algo delante del pecho, con el puño (taza, ramo, papel)."""
    return g(a, l, (.115, -.315, 1.17), (-.45, -.86, .12), (-.85, .45, .1), 55, (.65, .25, -.8))


@gesto
def lleva_dos(a, l, ancho=.3):
    """Algo entre las dos manos, delante del pecho (caja, cartel, regalo). Se pone solo con lleva=dict(dos="cartel")."""
    return g(a, l, (ancho / 2 + .022, -.27, 1.17), (-.06, -.98, .12), (-1, -.05, 0), "plana", (.7, .35, -.7))


@gesto
def bebe(a, l): return g(a, l, _cara(a, (.085, -.135, -.055)), (-.75, .35, .30), (-.40, .90, .05), 55, (.80, -.25, -.45), "head")


# ------------------------------------------------------------------ hacia otra persona o un punto: der=("senala", "hombre")
def _hacia(a, l, obj, largo, sube=0.):
    """Muñeca sobre la línea hombro -> objetivo (espacio del cuerpo). obj(t) = punto del mundo."""
    hm = lambda: a.cab("upperarm_" + l)
    inv = lambda: a.MMi

    def m(t):
        o, h = inv() @ Vector(obj(t)), hm()
        d = o - h
        return h + d.normalized() * min(largo * a.med["brazo"], max(.12, d.length - .10)) + Vector((0, 0, sube))
    return m, lambda t: (inv() @ Vector(obj(t)) - hm()).normalized()


@gesto
def senala(a, l, obj=None, largo=.93):
    """Señala con el índice."""
    m, d = _hacia(a, l, obj, largo)
    s = 1 if l == "l" else -1
    return dict(m=m, d=d, p=(-.35 * s, .0, -.95), c=NUM[1], o=(.45 * s, .3, -.85))


@gesto
def extiende(a, l, obj=None, largo=.96):
    """Brazo estirado con la mano abierta hacia alguien."""
    m, d = _hacia(a, l, obj, largo)
    s = 1 if l == "l" else -1
    return dict(m=m, d=d, p=(-s, 0, .15), c="abierta", o=(.45 * s, .3, -.85))


@gesto
def muestra(a, l, obj=None, largo=.92, dist=None):
    """Le pone la pantalla en la cara: palma y teléfono hacia el otro. dist = a cuánto queda de sus ojos."""
    m, d = _hacia(a, l, obj, largo, -.10)
    if dist is not None:
        def m(t):
            o, h = a.MMi @ Vector(obj(t)), a.cab("upperarm_" + l)
            q = o - (o - h).normalized() * dist + Vector((0, 0, -.115))
            v = q - h
            return h + v.normalized() * min(v.length, .985 * a.med["brazo"])
    s = 1 if l == "l" else -1
    return dict(m=m, d=lambda t: Vector((0, 0, 1)) - Vector(d(t)) * .12, p=d, c=SOSTIENE, o=(.6 * s, .2, -.8))


@gesto
def toca(a, l, obj=None):
    """Llega con la yema del índice a un punto."""
    s = 1 if l == "l" else -1
    hm = lambda: a.cab("upperarm_" + l)
    y = a.punta(l, "index", 4)
    return dict(m=lambda t: a.MMi @ Vector(obj(t)), d=lambda t: (a.MMi @ Vector(obj(t)) - hm()).normalized(), p=(-.3 * s, .1, -.95), c=NUM[1], o=(.5 * s, .3, -.8), toca=tuple(y))


@gesto
def apoya(a, l, obj=None):
    """Apoya la palma (en un hombro, en una mesa)."""
    s = 1 if l == "l" else -1
    hm = lambda: a.cab("upperarm_" + l)

    def d(t):
        v = a.MMi @ Vector(obj(t)) - hm()
        return Vector((v.x, v.y, 0)).normalized() + Vector((0, 0, -.12))
    return dict(m=lambda t: a.MMi @ Vector(obj(t)), d=d, p=(0, 0, -1), c=9, o=(.6 * s, .2, -.6), toca=(a.lm * .8, a.gp, 0.))


BRAZOS.update(sueltos=("suelto", "suelto"), rara=("cruzado", "cadera"), cruzados=("cruzados", "cruzados"), cadera=("cadera", "cadera"), T=("te", "te"), arriba=("arriba", "arriba"), espalda=("espalda", "espalda"),
              juntas=("juntas", "juntas"), equis=("equis", "equis"), explica=("explica", "explica"), encoge=("encoge", "encoge"), reza=("reza", "reza"), cachetes=("cachete", "cachete"), cabeza=("cabeza", "cabeza"),
              muslos=("muslo", "muslo"), entre_piernas=("entre_piernas", "entre_piernas"), al_cielo=("al_cielo", "al_cielo"), para=("para", "para"))      # (derecha, izquierda)


# ------------------------------------------------------------------ el cuerpo entero
def sentado(a, x, y, giro, asiento=.46, abre=.13, adelante=.50):
    """Cadera en (x, y), pies en el piso."""
    ho, to, R = a.r["thigh_l"].translation, a.r["foot_l"].translation.z + a.suela, gr(Z, giro)
    P = {}
    for l, s in (("l", 1), ("r", -1)):
        P[l] = (Vector((x, y, to)) + R @ Vector((s * abre * 1.1, ho.y - adelante * a.esc, 0)), giro + s * 12, 0., 0.)
    b = ho.z + a.suela - (asiento + .118 * a.esc)
    return dict(baja=[(-2, b), (999, b)], pies=lambda t: P)


def en_cama(a, x, y, giro, asiento=.54):
    """Sentado en la cama con las piernas estiradas."""
    ho, R = a.r["thigh_l"].translation, gr(Z, giro)
    P = {l: (Vector((x, y, asiento + .10)) + R @ Vector((s * .11, ho.y - .955 * (a.l1 + a.l2), 0)), giro + s * 10, -62., 0.) for l, s in (("l", 1), ("r", -1))}
    b = ho.z + a.suela - (asiento + .118 * a.esc)
    return dict(baja=[(-2, b), (999, b)], pies=lambda t: P)


def acostado(a, x, y, giro, alto=0.):
    """Boca arriba: la coronilla en (x, y) y los pies hacia donde apunta el giro."""
    R = Matrix.Rotation(math.radians(giro), 4, "Z")
    M = Matrix.Translation((x, y, alto + .118 * a.esc)) @ R @ Matrix.Rotation(-math.pi / 2, 4, "X") @ Matrix.Translation((0, 0, -a.med["alto"]))
    return dict(acostado=M, firme=True)


def cuclillas(a, x, y, giro, **_):
    return dict(baja=[(-2, .46 * a.esc), (999, .46 * a.esc)], torso=(0, 0, 24))


def agachado(a, x, y, giro, **_):
    """Doblado por la cintura, para llegar a algo bajo."""
    return dict(baja=[(-2, .10 * a.esc), (999, .10 * a.esc)], torso=(0, 0, 46), adel=-.12)


POSES = dict(sentado=sentado, en_cama=en_cama, acostado=acostado, cuclillas=cuclillas, agachado=agachado)
