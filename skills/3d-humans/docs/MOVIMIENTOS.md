# Cómo se mueven

Nada está capturado ni descargado: cada movimiento se calcula, por eso se puede ajustar.

## La caminata (`motor/cuerpo.py`, `ANDAR`)

Los pies se clavan en el piso y no se despegan hasta el paso siguiente, así no patinan. Entre pisada y pisada, cada andar cambia estas perillas:

| Perilla | Qué hace | normal → rara |
|---|---|---|
| `pies` | separación entre pisadas (negativo = se cruzan) | + → −0,125 |
| `barre` | cuánto se abre hacia afuera la pierna que avanza | 0 → 0,46 |
| `tarda` | cuánto se demora en el aire | → 0,24 |
| `cad` | vaivén, giro y caída de la cadera | → 0,105 m, 13°, 6° |
| `lado` | hamaca del cuerpo | → 11° |
| `alza`, `rebote`, `zancada`, `incl`, `espalda`, `braz`, `agacha` | altura del pie, rebote, largo del paso, inclinación, curva de la espalda, brazos, rodillas | |

La versión `rara` da un ciclo completo cada segundo y medio. La cabeza compensa todo el vaivén y queda quieta, mirando fijo: eso es lo que la hace inquietante.

## Las manos (`motor/gestos.py`)

Un gesto dice dónde va la muñeca, hacia dónde apuntan los dedos y hacia dónde mira la palma, siempre para la mano izquierda (la derecha se espeja sola). Brazo, codo y hombro se resuelven solos. Los números son metros en una persona de 1,78 m parada en el origen y mirando a −y; se adaptan a cada altura.

```python
g(a, l, muñeca, dedos, palma, cierre, codo, hueso_al_que_queda_pegada)
```

`cierre`: `"plana"`, `"abierta"`, `"puño"`, un número (grados que se doblan los dedos) o un dict por dedo.

## La cara (`motor/cara.py`)

La cara son músculos sueltos que se suman. En `cara=` se puede usar una expresión o mezclar a mano:

```python
cara=dict(trompa=.7, junta=1, ceja_l=.6, ceja_r=.6)
```

- **Labios**: `abre` `junta` `trompa` (hacia adelante) `vuelca` (se dan vuelta) `ancha` `sonrie` `triste` `mueca` `sube_labio` `aprieta` `separa` (muestra los dientes)
- **Ojos**: `cierra_l/r` `ojo_l/r` (bien abiertos) `entre_l/r`
- **Cejas**: `ceja_l/r` (suben) `interior_l/r` (pena) `baja_l/r` (enojo)
- **Otros**: `arruga_l/r` (nariz) `cuello`

La trompa del beso sale de tres cosas a la vez: `junta` al máximo, `trompa` alta y `abre` en negativo para que los labios se toquen.

Cuando alguien habla (`habla`), la boca sale de las letras de cada palabra y se abre según la fuerza de la voz en ese instante.

## La mirada

Primero saltan los ojos y la cabeza los sigue un poco después, como en la vida real. Al cambiar de mirada parpadean, salvo con los ojos desorbitados, brillando o cerrados.

## El beso y tocar a otro

`besa` calcula cuánto le falta a la boca de uno para llegar a la del otro, acerca el cuerpo, ladea la cabeza para que no choquen las narices y hace que el más alto afloje las rodillas. `toca` y `apoya` siguen al otro si se mueve. Si no llega, la revisión avisa por cuántos centímetros.
