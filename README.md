# 3d-humans

Una skill para [Claude Code](https://code.claude.com) que convierte una idea en un video vertical con humanos 3D: guion, voz, animación, subtítulos y MP4 final. Todo se renderiza en tu computadora, con programas gratis.

![Cuadros de un video hecho con la skill](imagenes/muestra.jpg)

![La caminata](imagenes/caminata.gif)

Le decís **"hacé un video sobre qué hacer cuando un vecino sube al ascensor con vos"** y se encarga de:

1. Escribir el guion, que aprobás o cambiás.
2. Hacer la voz (la tuya grabada, ElevenLabs o una gratis) y sacar el tiempo de cada palabra.
3. Armar las tomas: personajes, lugares, caminata rara, miradas, labios, cámara.
4. Revisarse sola y corregir lo que quedó mal encuadrado o atravesado.
5. Entregar el video con subtítulos, otro sin subtítulos y el archivo `.srt`.

## Instalar

En Claude Code, dos comandos:

```
/plugin marketplace add ezevisuals/3d-humans
/plugin install 3d-humans@ezevisuals
```

Después, pedile un video o escribí `/3d-humans:3d-humans`.

**A mano**, sin plugins: copiá la carpeta `skills/3d-humans` adentro de `~/.claude/skills/` (en Windows, `C:\Users\TU_USUARIO\.claude\skills\`). Así queda como `/3d-humans`.

## La primera vez

La skill te pregunta de dónde querés sacar la voz y los tiempos, te dice cuánto hay que descargar (entre 800 MB y 1,4 GB si no tenés nada) y lo instala cuando le das el sí:

| | Gratis, en tu PC | Con tu cuenta |
|---|---|---|
| **Voz** | grabar la tuya, o Piper | ElevenLabs |
| **Tiempos de las palabras** | Whisper | AssemblyAI |

Las claves de esos servicios son tuyas: las escribís vos en tu terminal, quedan solo en tu computadora (`~/.3d-humans/claves.json`) y no pasan por el chat. Este repositorio no trae ninguna.

## Seguridad

- Las claves nunca se guardan en la skill ni en los proyectos, y solo se le mandan al servicio que corresponde.
- Blender, su complemento y los personajes se bajan de sus sitios oficiales, y se instalan solo si son exactamente los archivos esperados (SHA-256).
- **Un proyecto es un programa**: `guion.py` se ejecuta en tu computadora. No corras el de otra persona sin leerlo antes.
- Si le mandás un video a alguien, alcanza con el MP4. La carpeta del proyecto tiene tu voz y tus fotos.

## Qué necesitás

- Una placa de video. Está probado en Windows 11 con una RTX 3060. En Linux y Mac debería andar igual, pero todavía no está probado (en Mac, Blender se instala a mano).
- Python 3.10 o más nuevo.
- Unos 8 GB libres: 3 para los programas y hasta 5 por video mientras se hace. Al terminar se puede borrar su carpeta `salida/`.

Un video de un minuto tarda cerca de una hora en renderizarse en 1080x1920 con esa placa. Las pruebas salen en minutos.

## Qué trae

- **11 personajes** y 9 conjuntos de ropa que se combinan y se tiñen.
- **11 lugares**: colectivo, calle, dormitorio, living, baño, pasillo, ascensor, iglesia, oficina, restaurante y fondo liso.
- **5 maneras de caminar**, con la caminata rara de piernas cruzadas.
- **21 expresiones** y labios que siguen lo que dice la voz.
- **Más de 30 gestos**, 6 poses y 13 objetos, y se agregan nuevos desde el guion de cada video.
- **Cámara** con encuadre automático, planos sobre el hombro, pantallas de teléfono y cámara en mano.

La explicación completa está en [`skills/3d-humans/docs`](skills/3d-humans/docs).

## Sin Claude

Los scripts andan solos:

```
python skills/3d-humans/scripts/configurar.py --voz piper --transcripcion whisper --instalar
python skills/3d-humans/scripts/nuevo.py mi_video
python skills/3d-humans/scripts/hacer.py mi_video voz
python skills/3d-humans/scripts/hacer.py mi_video hoja
python skills/3d-humans/scripts/hacer.py mi_video final
```

## Usarla bien

Los personajes son inventados. No la uses para hacer pasar a alguien real por algo que no hizo, ni para copiar los videos, la marca o los guiones de otras cuentas.

## Licencia y créditos

El código es [GPL-3.0](LICENSE): se puede usar, cambiar y compartir, y las versiones que compartas tienen que seguir siendo libres. Los videos que hagas son tuyos.

- [Blender](https://www.blender.org) (GPL) y [MPFB](https://extensions.blender.org/add-ons/mpfb/) (GPL-3.0) se descargan de sus sitios oficiales.
- Cuerpos, ropa y pelo de [MakeHuman](http://www.makehumancommunity.org) (CC0).
- Letra [Poppins](https://github.com/itfoundry/Poppins) (SIL Open Font License, en `skills/3d-humans/fuentes/OFL.txt`).

---

**In English:** a Claude Code skill that turns an idea into a finished vertical video with animated 3D humans: script, voice, Blender animation, captions and final MP4, all rendered locally. Install with the two commands above and ask Claude for a video in your language. Docs are in Spanish.
