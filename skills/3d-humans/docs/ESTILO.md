# El estilo

Medido cuadro por cuadro sobre los videos de referencia. El motor ya trae todo esto: acá está para tomar buenas decisiones.

## Formato

- Vertical 9:16, 30 fps, 45 a 65 segundos.
- **Solo voz**, sin música ni efectos, a −14 LUFS. Agregar sonidos solo si la persona los pide.
- Entre 30 y 36 planos por video: 2 segundos cada uno en promedio, los más cortos de 0,6 y los más largos de 4 a 6. Corte seco, nunca fundido, 2 cuadros antes de la palabra.

## Los personajes

Humanos 3D de aspecto genérico, piel lisa, ropa común. Lo gracioso es que **no actúan**: se quedan quietos, serios y con la mirada fija, y de golpe hacen algo rarísimo sin cambiar la cara.

- `chico` (remera blanca y jean): hace la locura. Cara `seria` o `fija` casi siempre.
- `hombre` (camisa azul): la sufre. Pasa de normal a `duda`, `miedo` y `horror`.
- Los demás son extras: parados, serios, mirando al frente.

## La caminata rara

Es la marca del estilo. De frente, cuerpo entero, acercándose a cámara: las piernas se cruzan y barren hacia afuera, el cuerpo se hamaca, una mano en la cintura y el otro brazo cruzado a la altura del pecho con la mano colgando muerta. La cabeza no se mueve y la mirada queda clavada.

Se pide con `camina="rara", brazos="rara"` (con `rara` los brazos ya van solos). Al que va adelante le queda bien `camina="suelta"` o `"apurada"`.

## Las caras

- **Labios**: la trompa del beso (`beso`) son labios juntos, hacia adelante y dados vuelta. Primer plano o de perfil.
- **Ojos desorbitados** con los dientes apretados: `horror`. Es el remate de casi todas las locuras.
- **Ojos que brillan** como linternas: `ojos_brillan=True`. Para el momento sobrenatural, de noche o acercándose.
- El cambio de cara es rápido, en un sexto de segundo, y después se congela.

## La cámara

Alternar sin parar:

| Para | Plano |
|---|---|
| Presentar el lugar y a los dos | `entero`, `general` |
| Lo que hace una persona | `medio`, `americano` |
| Una reacción | `primer` con `mueve="entra_fuerte"` |
| La mirada fija o los ojos que brillan | `primerisimo` |
| Dos cara a cara | `dos` (de perfil) |
| Lo que ve el otro | `sobre_hombro`, `ojos_de` |
| Lo que hay en un teléfono | `pantalla` |
| Acostados, ataúd, cama | `alto=60` (desde arriba) |

- Casi siempre se acerca apenas (`entra`), con un temblor leve de mano. Los planos cortos desenfocan el fondo.
- La cara va arriba de la mitad: el subtítulo ocupa la franja del 60 % de la altura.

## Los lugares

Decorados limpios, colores planos y vivos, luz pareja: colectivo, calle con vidrieras, dormitorio de noche con velador, iglesia con alfombra roja, pasillo, ascensor, oficina, restaurante, baño, living. De noche tiene que verse todo igual de bien.

## Los subtítulos

- Poppins ExtraBold blanca, borde negro grueso, centrada, al 60 % de la altura.
- Una a tres palabras por vez (unas 15 letras), con su puntuación. Cambio seco, sin animación.
- Quedan en pantalla durante las pausas.

## Lo que se dice, se ve

- "Mira el piso" → primer plano y baja la cabeza.
- "A las tres de la mañana" → despertador en `3:00`.
- "Muéstrale una foto" → la mano extiende el teléfono, corte a la pantalla, corte a la reacción.
- "La mayoría de la gente" → la reacción normal, con extras alrededor.
- Lo desagradable se muestra pixelado (`caca_pixel`), nunca realista.

## Errores que arruinan el efecto

- Que sonrían o gesticulen todo el tiempo.
- Dos tomas seguidas iguales, o una toma de más de 3 segundos en la que no pasa nada nuevo.
- La gente flotando sola, sin nadie que reaccione.
- Copiar una marca, un logo o un texto de las referencias. Para una firma propia, `MARCA = "texto"` (ver ESCENA.md).
