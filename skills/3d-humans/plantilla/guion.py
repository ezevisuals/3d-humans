"""Guion de ejemplo (unos 30 s): sirve para probar que todo anda y como modelo. Reemplazarlo por la historia propia.
Todos los campos están explicados en docs/ESCENA.md."""

TITULO = "Ascensor con el vecino"

# De dónde sale la voz: dict(modo="archivo", archivo="mi_voz.mp3") · dict(modo="elevenlabs", voz="ID") · dict(modo="piper")
VOZ = dict(modo="piper", velocidad=1.08)

# Lo que dice la voz, palabra por palabra (de acá salen los subtítulos)
TEXTO = """
Si un vecino sube contigo al ascensor, la mayoría de la gente mira el piso.
Pero eso es un error. Verás, el silencio lo pone nervioso.
Así que sigue estos tres pasos.
Primero, párate justo frente a él y míralo fijo.
Segundo, muéstrale una foto suya, durmiendo.
Tercero, acompáñalo hasta su casa, caminando con elegancia.
Al final, nunca más volverá a usar el ascensor.
"""

ELENCO = {
    "chico": "chico",                       # el que hace la locura
    "hombre": "hombre",                     # el que la sufre
    "dormido": vestir("hombre", "pijama"),  # el mismo, en pijama, para la foto
}

AMBIENTES = {
    "asc": dict(tipo="ascensor"),
    "pasillo": dict(tipo="pasillo"),
    "pieza": dict(tipo="dormitorio"),
}

# Fotos que se ven en los teléfonos: se escriben como una toma y se renderizan solas
FOTOS = {
    "durmiendo": dict(ambiente="pieza", camara=dict(plano="medio", a="dormido", alto=62, tam=1.15, luz=.7), actores=dict(dormido=dict(en="cama", cara="dormida"))),
}
PANTALLAS = {
    "la_foto": dict(app="foto", foto="durmiendo"),
}

TOMAS = [
    dict(ambiente="asc",
         camara=dict(plano="entero", a=["chico", "hombre"], rumbo=0),
         actores=dict(chico=dict(en="adentro_izq", cara="neutra"), hombre=dict(en="adentro_der", cara="neutra", brazos="juntas"))),
    dict(desde="la mayoría de la gente", ambiente="asc",
         camara=dict(plano="primer", a="hombre", rumbo=10),
         actores=dict(chico=dict(en="adentro_izq"), hombre=dict(en="adentro_der", brazos="juntas", mira=[(0, "frente"), (.5, "abajo")], cabeza=[(0, (0, 0, 0)), (.5, (0, 0, 14))]))),
    dict(desde="Pero eso es", ambiente="asc",
         camara=dict(plano="medio", a="chico", rumbo=-8),
         actores=dict(chico=dict(en="adentro_izq", mira="camara", niega=[.2], cara="fija", der="uno"), hombre=dict(en="adentro_der", brazos="juntas"))),
    dict(desde="Verás", ambiente="asc",
         camara=dict(plano="medio", a=["chico", "hombre"], rumbo=0),
         actores=dict(chico=dict(en="adentro_izq", cara="neutra"), hombre=dict(en="adentro_der", brazos="juntas", cara="miedo", mira=[(0, "frente"), (.6, "chico"), (1.4, "arriba")]))),
    dict(desde="Así que sigue", ambiente="asc",
         camara=dict(plano="medio", a="chico", rumbo=0),
         actores=dict(chico=dict(en="adentro_izq", giro=20, mira="camara", cara="sonrisa_mala", der=[(0, "uno"), (.45, "dos"), (.9, "tres")]), hombre=dict(en="adentro_der", brazos="juntas", mira="chico"))),
    dict(desde="Primero", ambiente="asc",
         camara=dict(plano="dos", a=["chico", "hombre"]),
         actores=dict(hombre=dict(en=(.42, .95, 270), brazos="sueltos", cara="miedo", mira="chico"), chico=dict(en=("frente", "hombre", .62), cara="seria", mira="hombre", brazos="sueltos"))),
    dict(desde="y míralo fijo", ambiente="asc",
         camara=dict(plano="primerisimo", a="chico", lado=8, mueve="entra_fuerte"),
         actores=dict(hombre=dict(en=(.42, .95, 270)), chico=dict(en=("frente", "hombre", .62), cara="fija", mira="camara", ojos_brillan=[(0, 0), (.45, 1)]))),
    dict(desde="Segundo", ambiente="asc",
         camara=dict(plano="sobre_hombro", a="hombre", de="chico"),
         actores=dict(hombre=dict(en=(.42, .95, 270), cara="duda", mira="chico"), chico=dict(en=("frente", "hombre", .80), der=[(0, "telefono"), (.5, ("muestra", "hombre"))], lleva=dict(der=("telefono", "la_foto")), mira="hombre"))),
    dict(desde="una foto suya", ambiente="asc",
         camara=dict(plano="pantalla", a="chico"),
         actores=dict(hombre=dict(en=(.42, .95, 270)), chico=dict(en=("frente", "hombre", .80), der="telefono", lleva=dict(der=("telefono", "la_foto"))))),
    dict(desde="durmiendo", ambiente="asc",
         camara=dict(plano="primer", a="hombre", lado=-12, mueve="entra_fuerte"),
         actores=dict(hombre=dict(en=(.42, .95, 270), cara=[(0, "duda"), (.15, "horror")], mira="chico"), chico=dict(en=("frente", "hombre", 1.1)))),
    dict(desde="Tercero", ambiente="pasillo",
         camara=dict(plano="entero", a=["hombre", "chico"], rumbo=8),
         actores=dict(hombre=dict(en="medio", va="cerca", camina="apurada", cara="miedo"), chico=dict(en=("detras", "hombre", 1.25, .35), camina="rara", brazos="rara", ojos_brillan=True, mira="hombre", cara="seria"))),
    dict(desde="caminando con elegancia", ambiente="pasillo",
         camara=dict(plano="entero", a="chico", lado=0),
         actores=dict(chico=dict(en="medio", va="cerca", camina="rara", ojos_brillan=True, mira="camara", cara="seria"))),
    dict(desde="Al final", ambiente="asc",
         camara=dict(plano="entero", a="chico", rumbo=0),
         actores=dict(chico=dict(en="adentro", brazos="cruzados", cara="seria", mira="camara"))),
    dict(desde="volverá a usar", ambiente="asc",
         camara=dict(plano="primer", a="chico", rumbo=0, mueve="entra_fuerte"),
         actores=dict(chico=dict(en="adentro", brazos="cruzados", cara=[(0, "seria"), (.5, "sonrisa_mala")], mira="camara", ojos_brillan=[(0, 0), (.9, 1)]))),
]
