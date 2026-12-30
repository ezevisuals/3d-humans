# guion.py, campo por campo

El guion es un archivo de Python sin importar nada: `vestir`, `gesto`, `g`, `objeto_nuevo`, `ambiente_nuevo`, `K` y `CARPETA` ya están disponibles.

```python
TITULO = "Nombre del archivo final"
TEXTO = """Lo que dice la voz."""
VOZ = dict(modo="archivo", archivo="mi_voz.mp3")
ELENCO = {"chico": "chico", "vecino": vestir("hombre", "pijama")}
AMBIENTES = {"noche": dict(tipo="calle", noche=True)}
FOTOS, PANTALLAS = {}, {}
TOMAS = [dict(desde="palabras", ambiente="noche", camara=dict(...), actores={...}, objetos=[...])]
```

Medidas en metros, ángulos en grados. En los ambientes, x va a la derecha, y hacia el fondo, z hacia arriba. **Giro 0 = mirando a la cámara de frente (hacia −y)**, 90 = mirando hacia +x, 180 = de espaldas.

## Voz

| VOZ | |
|---|---|
| `dict(modo="archivo", archivo="voz.mp3")` | audio propio; no se le tocan las pausas |
| `dict(modo="elevenlabs", voz="ID")` | sin `voz`, lista las que tiene la cuenta |
| `dict(modo="piper", voz="es_MX-claude-high")` | gratis; `python voz.py --voces` lista las de español |

Además: `velocidad=1.0`, `pausa=.30` (acorta los silencios más largos; `None` no los toca), `idioma="es"`.

## Elenco

`chico`, `hombre`, `deportista`, `rosa`, `bordo`, `rayas`, `overol`, `rubia`, `jefe`, `abuelo`, `abuela`.

`vestir(quien, conjunto, color, **cambios)`: conjuntos `pijama`, `traje`, `remera`, `camisa`, `overol`, `chaleco`, `lunares`, `deportiva`, `elegante`. `color="#c0392b"` tiñe la parte de arriba. Ejemplo: `vestir("rosa", color="#2f8f6b", pelo="long01")`.

El que hace de la misma persona con otra ropa es otra entrada del elenco. Cada persona tarda unos 10 segundos en crearse, así que conviene no pasar de 8. Para un extra alcanza con otra entrada: `"extra1": "rayas"`.

`MARCA = "mi canal"` escribe ese texto en la espalda de la remera de quien lleve `vestir("chico", estampa=str(CARPETA / "salida/marca.png"))`.

## Ambientes y lugares

Todos aceptan `noche=True/False`. `(s)` = sentado, `(a)` = acostado: la pose sale sola.

| Tipo | Opciones | Lugares |
|---|---|---|
| `colectivo` | | `ventana1…6 (s)`, `pasillo1…6 (s)` al lado, `enfrente1…5 (s)`, `enfrente_v1…5 (s)`, `parado`, `pasillo`, `fondo` |
| `calle` | `ancho` | `fila1…8` (cola, 1 adelante), `centro`, `centro_atras`, `vereda_izq`, `vereda_der`, `cerca`, `lejos`, `farol`, `vidriera`, `esquina` |
| `dormitorio` | `pared`, `cama`, `matrimonial` | `cama (a)`, `cama_der (a)`, `sentado_cama (s)`, `borde_cama (s)`, `junto_cama`, `junto_cama_der`, `pies_cama`, `sobre_cama`, `centro`, `puerta` |
| `living` | `pared`, `sofa` | `sofa (s)`, `sofa_izq (s)`, `sofa_der (s)`, `centro`, `tele`, `puerta`, `entrada`, `detras` |
| `bano` | `pared` | `inodoro (s)`, `lavatorio`, `centro`, `puerta`, `atras` |
| `pasillo` | `pared`, `puertas=3`, `abierta=1` | `centro`, `medio`, `lejos`, `cerca`, `puerta1…3` (en la puerta), `frente1…3` (delante de ella) |
| `ascensor` | `abierto=0 a 1`, `pared` | `adentro`, `adentro_izq`, `adentro_der`, `puerta`, `afuera`, `afuera_izq`, `afuera_der`, `hall` |
| `iglesia` | `ataud`, `flores` | `entrada`, `pasillo`, `alfombra`, `centro`, `saliendo` (camina hacia cámara), `altar`, `banco1…10 (s)`, y con ataúd: `ataud (a)`, `junto_ataud`, `junto_ataud_izq`; sin ataúd: `pareja_izq`, `pareja_der` |
| `oficina` | `pared` | `escritorio (s)`, `visita (s)`, `visita_der (s)`, `frente_escritorio`, `junto_escritorio`, `companero`, `companero_der`, `centro`, `puerta` |
| `restaurante` | `pared` | `mesa_izq (s)`, `mesa_der (s)` cara a cara, `mesa2_…`, `mesa3_…`, `mozo`, `de_pie`, `centro`, `entrada` |
| `fondo` | `color` | `centro`, `izq`, `der`, `atras`, `cerca` |

En `dormitorio`, la manta tapa sola a quien está acostado; `frazada=False` en la toma la saca.

## Tomas

`desde`: palabras del TEXTO con las que empieza (se buscan en orden, así que se pueden repetir) o segundos. La primera arranca en 0. Cada toma termina donde empieza la siguiente.

### Tiempos adentro de una toma

Casi cualquier valor puede ser uno fijo o una **línea de tiempo**: `[(cuándo, valor), …]`. `cuándo` es segundos desde el comienzo de la toma, palabras de la voz o `"fin"`.

```python
cara=[(0, "duda"), (.4, "horror")]
der=[(0, "telefono"), ("muéstrale", ("muestra", "hombre"))]
```

### Actores

| Campo | Qué es |
|---|---|
| `en` | un lugar, `(x, y)`, `(x, y, giro)` o una relación: `("frente", "hombre", .8)`, `("detras", "hombre", 1.2, .4)`, `("izquierda"…)`, `("derecha"…)` = de quién, a cuántos metros y cuánto al costado. Si el otro camina, lo sigue. |
| `giro` | grados, el nombre de otra persona o `"camara"` |
| `va` | camina hasta un lugar (o una lista de lugares). Ya viene caminando desde antes del corte. |
| `camina` | `rara`, `suelta`, `normal`, `sigilosa`, `apurada` |
| `sale`, `llega`, `velocidad` | cuándo arranca, cuándo llega, metros por segundo. Sin esto va a su paso natural (1,2 m/s). |
| `de_espaldas` | `True`: camina hacia atrás |
| `pose` | `parado`, `sentado`, `en_cama`, `acostado`, `cuclillas`, `agachado` (por defecto, la del lugar) |
| `brazos` | los dos a la vez: `sueltos`, `rara`, `cruzados`, `cadera`, `T`, `arriba`, `al_cielo`, `espalda`, `juntas`, `equis`, `explica`, `encoge`, `reza`, `cachetes`, `cabeza`, `muslos`, `entre_piernas`, `para` |
| `der`, `izq` | una mano sola (ver gestos) |
| `cara` | una expresión, `("horror", .6)` para la mitad de intensidad, o un dict de músculos |
| `mira` | otra persona, `"hombre.boca"`, `"camara"`, `"frente"`, `"arriba"`, `"abajo"`, `"costado_izq"`, `"costado_der"`, `"telefono"`, un objeto o `(x, y, z)`. Van primero los ojos y después la cabeza. |
| `habla` | `True` (dice toda la voz de la toma) o `("desde", "hasta")` con palabras |
| `ojos_brillan` | `True` o `[(0, 0), (.5, 1)]` para que se enciendan |
| `asiente`, `niega` | `True` o los momentos: `[.2, 1.1]` |
| `cabeza`, `torso` | `(giro, ladeo, agacha)` en grados |
| `adelante` | metros que se inclina hacia adelante |
| `baja` | metros que baja el cuerpo doblando las rodillas |
| `lleva` | `dict(der="taza")`, `dict(der=("telefono", "nombre_de_pantalla"))`, `dict(dos=("cartel", dict(texto="PASO 1")))` |
| `besa` | `"hombre"`: se acerca hasta tocarle los labios. `acerca=(.3, "fin")` = cuándo empieza y cuándo llega. Empezar a 0,8 a 1 m, `cara="beso"`. |

### Expresiones

`neutra` `seria` `fija` `concentrada` `enojada` `interesada` `sonrisa` `sonrisa_mala` `carcajada` `sorpresa` `horror` `grito` `asco` `miedo` `triste` `duda` `beso` `silbido` `dormida` `muerta` `desmayo`

### Gestos de una mano

- Solos: `suelto` `cadera` `cruzado` (la mano muerta) `espalda` `juntas` `explica` `encoge` `para` `saluda` `puno` `pulgar` `uno` `dos` `tres` `cuatro` `cinco` `menton` `tapa_boca` `cachete` `cabeza` `frente` `olfatea` `muslo` `arriba` `al_cielo` `te`
- Con algo en la mano: `telefono` (lo mira) `oido` (habla por teléfono) `lleva` `bebe`
- Hacia alguien o algo: `("senala", "hombre")` `("extiende", "hombre")` `("toca", "hombre.hombro_der")` `("apoya", "hombre.hombro_izq")` `("muestra", "hombre")` (pantalla o papel hacia el otro)

Partes de una persona: `ojos` `boca` `nariz` `cara` `menton` `cabeza` `coronilla` `pecho` `espalda` `hombro_der` `hombro_izq` `mano_der` `mano_izq` `pies` `telefono`. Para tocar a alguien hay que estar a 0,5 a 0,8 m.

### Objetos

`telefono(pantalla)` `despertador(hora)` `taza(color)` `copa` `papel(texto)` `ramo(color)` `caja_carton` `regalo(color)` `valija(color)` `libro(color)` `dinero` `caca_pixel(lado)` `cartel(texto, color)`

Sueltos en la escena:

```python
objetos=[dict(que="despertador", op=dict(hora="3:00"), en=(-.70, 1.72), sobre=.50, giro=20, nombre="reloj")]      # en la mesa de luz
```

`en` es `(x, y, z)`, `(x, y)` con `sobre=` altura, o un lugar. También `escala`, `inclina`, `nombre` (para mirarlo o enfocarlo).

### Cámara

```python
camara=dict(plano="primer", a="chico", lado=25, mueve="entra")
```

| Campo | |
|---|---|
| `plano` | `detalle` `primerisimo` `primer` `medio` `americano` `entero` `general` `panorama` · `dos` (perfil) · `sobre_hombro` (con `de="chico"`) · `ojos_de` (con `de=`) · `pantalla` (el teléfono que lleva `a`) |
| `a` | a quién: `"chico"`, `"chico.mano_der"`, `["chico", "hombre"]`, un objeto, un lugar o `(x, y, z)` |
| `lado` | vuelta alrededor de la persona: 0 de frente, 90 desde su izquierda, −90 desde su derecha, 180 de atrás |
| `rumbo` | lo mismo, pero fijo respecto del ambiente: 0 = desde el frente del decorado. Mejor que `lado` cuando hay varios. |
| `alto` | 0 a la altura de los ojos, 35 picado, 80 desde el techo, −25 desde abajo |
| `mueve` | `entra` (por defecto) `entra_fuerte` `sale` `sale_fuerte` `izquierda` `derecha` `orbita` `sube` `baja` `quieta` |
| `tam` | metros de alto que entran en el cuadro (pisa al plano) |
| `ojos_en`, `corre` | altura de los ojos en el cuadro (0 arriba, 1 abajo); corrimiento `(derecha, arriba)` |
| `sigue=False` | la cámara no acompaña al que camina |
| `rueda`, `lente`, `desenfoque`, `foco`, `tiembla`, `luz` | inclinación, mm, f/ (0 = todo nítido), quién está nítido, temblor 0 a 1, luz de relleno (0,22 con gente, 0,9 para objetos solos) |
| `tapado=True` | hay algo delante a propósito: no despejar ni avisar |

A mano: `camara=dict(desde=(x, y, z), hacia="chico", lente=39)`; `desde` puede ser una lista de puntos por los que pasa.

Con varias personas el encuadre se abre solo hasta que entran todas las cabezas, y se corre para que se vea entera la mano que cuenta, saluda o frena (salvo que se fije `tam` o `corre`). Si una pared o un extra tapa la cara, la cámara lo atraviesa.

## Fotos y pantallas

`FOTOS` son tomas que se renderizan como imagen (mismos campos, sin `desde`). `PANTALLAS` es lo que muestra un teléfono:

```python
FOTOS = {"durmiendo": dict(ambiente="pieza", camara=dict(plano="medio", a="vecino", alto=60), actores=dict(vecino=dict(en="cama", cara="dormida")))}
PANTALLAS = {
    "foto1": dict(app="foto", foto="durmiendo"),
    "todas": dict(app="galeria", fotos=["durmiendo", "imagen_propia.jpg"]),
    "busca": dict(app="buscador", busca="cómo…", lineas=["…"]),
    "chat": dict(app="chat", nombre="Jefe", mensajes=[("el", "¿Dónde estás?"), ("yo", "Atrás tuyo")]),
    "llama": dict(app="llamada", nombre="Mamá"),
    "blanca": dict(app="color", color="#ffffff"),
}
```

Se muestran con `lleva=dict(der=("telefono", "foto1"))` y `plano="pantalla"`.

## Subtítulos y sonido

```python
SUBTITULOS = dict(tam=36.5, y=.5996, color="#fcfcfc", borde="#000000", letras=15, cambios={"texto": "t*xto"}, ver=True)
SONIDOS = [("Al final", "golpe", .5), (3.2, "mi_sonido.mp3", .4)]      # opcional: golpe zumbido brillo campana alarma tictac pop beso latido grillos
MUSICA = dict(archivo="tema.mp3", vol=.08)                              # opcional, con música que la persona pueda usar
FORMATO = (1080, 1920)
```

## Agregar lo que falta, dentro del mismo guion

```python
@objeto_nuevo
def paraguas(color="#b3202a"):
    K.tubo((0, 0, 0), (0, 0, .9), .008, K.mat("cana", "#2b2b2e", .5))
    K.torno([(.5, .62), (.35, .82), (0, .92)], K.mat("tela_" + color, color, .8))
    return dict(corre=(0, 0, -.05))          # agarre="puño" por defecto

@gesto
def llama(a, l):                             # muñeca, hacia dónde van los dedos, hacia dónde mira la palma
    return g(a, l, (.30, -.42, 1.35), (.1, -.5, .9), (0, .9, .3), "abierta", (.7, .3, -.8))

@ambiente_nuevo
def consultorio():
    K.cuarto(-2, 2, -3, 2, 2.7, K.mat("pared", "#dfe6e4", .9))
    K.piso(-2, 2, -7, 2, K.baldosas("#e8e8e6", "#cfd2d4", .4, .4))
    K.area((0, 0, 2.6), (0, 0, 0), 60, 1.5, "#ffffff")
    return dict(lugares=dict(centro=(0, 0, 0), silla=(0, 1.2, 0, dict(asiento=.46))), mundo=K.cielo("#d6dee2", None, .4), expo=.6)
```

Las piezas disponibles están en `motor/kit.py`; los ambientes de `motor/ambientes.py` y los gestos de `motor/gestos.py` sirven de modelo.
