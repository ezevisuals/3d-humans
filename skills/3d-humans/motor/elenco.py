"""El elenco: los personajes de siempre y cómo vestirlos distinto. Todos salen de MakeHuman (recursos CC0).

En guion.py:   ELENCO = {"chico": "chico", "jefe": vestir("hombre", "traje")}"""
import copy


def _r(asian=0., caucasian=0., african=0.):
    return dict(asian=asian, caucasian=caucasian, african=african)


ELENCO = {
    # ---- los dos protagonistas
    "chico": dict(                                              # remera blanca y jean: el que hace la locura
        iris=.96, macro=dict(gender=1., age=.50, muscle=.56, weight=.50, proportions=.60, height=.58, race=_r(caucasian=1.)),
        piel="young_caucasian_male", tono="#fff0ee", ojos="brown", pelo="short02", ropa=["male_casualsuit06", "shoes01"], cejas_forma="tupida", cejas_c="#6a4836", cuero_c="#3d2e22", parpado=.04,
        cara={"head/head-rectangular": .35, "expression/units/caucasian/mouth-compression": .15, "mouth/mouth-scale-horiz-incr": .35, "mouth/mouth-lowerlip-volume-decr": .35}),
    "hombre": dict(                                             # camisa azul: el que la sufre
        iris=1.12, oscuro=.55, macro=dict(gender=1., age=.52, muscle=.60, weight=.50, proportions=.62, height=.60, race=_r(african=1.)),
        piel="young_african_male", tono="#f6b2bc", sat=.88, val=1.34, ojos="brown", pelo="short04", pelo_c="#303236", ropa=["male_casualsuit01", "shoes04"], cejas_c="#24140f", cejas_g=.72, cuero_c="#15100e", cuero=.62, parpado=.28,
        cara={"head/head-rectangular": .45, "head/head-scale-vert-incr": .25, "nose/nose-scale-horiz-decr": .85, "nose/nose-flaring-decr": .4, "nose/nose-scale-vert-incr": .3, "nose/nose-width3-decr": .3, "mouth/mouth-lowerlip-volume-decr": .45, "mouth/mouth-upperlip-volume-decr": .45,
              "mouth/mouth-lowerlip-height-decr": .4, "mouth/mouth-upperlip-height-decr": .4, "mouth/mouth-scale-horiz-incr": .25, "chin/chin-width-incr": .35, "chin/chin-height-incr": .2, "mouth/mouth-lowerlip-middle-up": .2}),
    # ---- secundarios (también son los extras de las filas)
    "deportista": dict(iris=1.1, oscuro=.35, macro=dict(gender=0., age=.50, muscle=.62, weight=.46, proportions=.60, height=.50, cupsize=.40, firmness=.6, race=_r(african=1.)),
                       piel="young_african_female", tono="#ffd9cf", val=1.15, ojos="brown", pelo="bob01", ropa=["female_sportsuit01", "shoes05"], cejas_forma="arco", cejas_c="#1a100d", cejas_g=.7, cara={}),
    "rosa": dict(iris=1.1, macro=dict(gender=0., age=.50, muscle=.46, weight=.48, proportions=.58, height=.50, cupsize=.45, firmness=.55, race=_r(caucasian=1.)),
                 piel="young_caucasian_female", tono="#fff2ee", ojos="brown", pelo="ponytail01", ropa=["female_casualsuit01", "shoes06"], colores={"female_casualsuit01": [("arriba", "#e58fb4")]}, cejas_forma="arco", cejas_c="#5a3822", cejas_g=.7, cara={"head/head-oval": .4}),
    "bordo": dict(iris=1.15, oscuro=.35, macro=dict(gender=0., age=.50, muscle=.50, weight=.50, proportions=.5, height=.50, cupsize=.4, firmness=.5, race=_r(african=1.)),
                  piel="young_african_female", tono="#e6bdb6", ojos="brown", pelo="long01", pelo_c="#3a2218", ropa=["female_casualsuit01", "shoes01"], colores={"female_casualsuit01": [("arriba", "#6d1f2c")]}, cejas_forma="arco", cejas_c="#1a100d", cejas_g=.6, cara={}),
    "rayas": dict(iris=1.05, macro=dict(gender=1., age=.52, muscle=.50, weight=.52, proportions=.5, height=.48, race=_r(caucasian=.7, asian=.3)),
                  piel="young_caucasian_male2", tono="#ffeae0", ojos="brown", pelo="short03", ropa=["male_casualsuit03", "shoes06"], cejas_c="#5a3020", cejas_g=.9, cara={"head/head-round": .3}),
    "overol": dict(iris=1.05, macro=dict(gender=1., age=.50, muscle=.60, weight=.56, proportions=.5, height=.56, race=_r(asian=1.)),
                   piel="young_asian_male", tono="#fff0e4", ojos="brown", pelo="short01", ropa=["male_worksuit01", "shoes06"], cejas_c="#1c1512", cejas_g=.9, cara={}),
    "rubia": dict(iris=1.1, macro=dict(gender=0., age=.52, muscle=.46, weight=.50, proportions=.55, height=.52, cupsize=.42, firmness=.5, race=_r(caucasian=1.)),
                  piel="young_caucasian_female2", tono="#fff4ee", ojos="bluegreen", pelo="bob02", ropa=["female_elegantsuit01", "shoes03"], cejas_forma="arco", cejas_c="#8a6a44", cejas_g=.7, cara={"head/head-oval": .3}),
    "jefe": dict(iris=1.05, macro=dict(gender=1., age=.66, muscle=.52, weight=.62, proportions=.5, height=.58, race=_r(caucasian=1.)),
                 piel="middleage_caucasian_male", tono="#fff0e8", ojos="brown", pelo="short04", pelo_c="#5b5550", ropa=["male_elegantsuit01", "shoes03"], cejas_forma="tupida", cejas_c="#4a4038", cara={"head/head-square": .4}),
    "abuelo": dict(iris=1.05, macro=dict(gender=1., age=.86, muscle=.44, weight=.52, proportions=.45, height=.46, race=_r(caucasian=1.)),
                   piel="old_caucasian_male", tono="#fff0e8", ojos="blue", pelo="short04", pelo_c="#a9a6a2", ropa=["male_casualsuit05", "shoes02"], cejas_forma="tupida", cejas_c="#9a948c", cara={"nose/nose-scale-vert-incr": .3}),
    "abuela": dict(iris=1.05, macro=dict(gender=0., age=.86, muscle=.40, weight=.56, proportions=.45, height=.42, cupsize=.45, firmness=.3, race=_r(caucasian=1.)),
                   piel="old_caucasian_female", tono="#fff0e8", ojos="brown", pelo="bob02", pelo_c="#b5b1ad", ropa=["female_elegantsuit01", "shoes03"], cejas_forma="arco", cejas_c="#9a948c", cara={}),
}

# conjuntos para cambiar a cualquiera: vestir("hombre", "pijama")
CONJUNTOS = {
    "pijama": dict(ropa=["male_casualsuit03"], colores={"male_casualsuit03": [("arriba", ("#6f93c4", "#e6ebf2")), ("abajo", "#6f8fbd")]}),
    "traje": dict(ropa=["male_elegantsuit01", "shoes03"]),
    "remera": dict(ropa=["male_casualsuit06", "shoes01"]),
    "camisa": dict(ropa=["male_casualsuit01", "shoes04"]),
    "overol": dict(ropa=["male_worksuit01", "shoes06"]),
    "chaleco": dict(ropa=["male_casualsuit05", "shoes02"]),
    "lunares": dict(ropa=["male_casualsuit06", "shoes01"], colores={"male_casualsuit06": [("abajo", ("lunares", "#e8418f", "#ffffff", "#36c6d3", "#f2d21f"))]}),
    "deportiva": dict(ropa=["female_sportsuit01", "shoes05"]),
    "elegante": dict(ropa=["female_elegantsuit01", "shoes03"]),
}


def vestir(quien, conjunto=None, color=None, **cambios):
    """Copia de un personaje con otra ropa o color. color="#c0392b" tiñe la parte de arriba.
    vestir("hombre", "pijama") · vestir("chico", color="#2f8f6b") · vestir("rosa", pelo="long01")"""
    r = copy.deepcopy(ELENCO[quien])
    r["_de"] = quien
    if conjunto:
        r["colores"] = {}
        r.update(copy.deepcopy(CONJUNTOS[conjunto]))
    r.update(cambios)
    if color:
        p = r["ropa"][0]
        zona = "todo" if p == "male_elegantsuit01" else "arriba"
        r.setdefault("colores", {})[p] = [z for z in r.get("colores", {}).get(p, []) if z[0] != zona] + [(zona, color)]
    return r
