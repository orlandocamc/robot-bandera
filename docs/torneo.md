# Versión torneo: corral, compuerta y tapa

Sin brazo. El robot captura el cubo de espuma (≈ 8 cm) con un **corral en U** al frente y una
**compuerta** movida por un servo **DS3225**. Arriba de la cubierta, una **tapa** protege la electrónica.
Todo en PETG.

![Compuerta abierta](img/robot_compuerta_abierta.png)

Generador paramétrico: [`hardware/cad/piezas.py`](../hardware/cad/piezas.py). Revisión por software
([`hardware/cad/checar.py`](../hardware/cad/checar.py)): sin choques entre compuerta, corral, anclaje,
servo y robot de 0 a 170°; las puntas de las paredes son el tope de la compuerta; la tapa no toca los
módulos de la cubierta.

## Geometría

Marco del robot: X adelante, Y izquierda, Z arriba, mm; x = 0 en el travesaño central.

- **Corral:** respaldo de 5 mm contra el frente del marco (x 120–125) y paredes de 5 mm con **130 mm por
  dentro** (alineadas con los largueros), de x 125 a 228, z 10–72 (10 mm al piso). Bocas con chaflán de
  10 × 45°. Margen para atinarle al cubo: ±25 mm.
- **Anclaje (L):** pata horizontal sobre la cubierta con 3 barrenos a tuercas T del travesaño delantero
  y pata vertical por dentro del respaldo, que es la cara que empuja el cubo. Fondo útil: 99 mm.
- **Compuerta:** dos brazos de 8 mm por fuera de las paredes y dos barras (z 12–26 y 48–58). Gira sobre
  el eje (x 234.5, z 95): colgada = cerrada (las barras quedan a 0.5 mm de las puntas de las paredes),
  hacia adelante y arriba = abierta.
- **DS3225:** en un soporte del lado derecho, por fuera, con el eje hacia el corral. El horn de aluminio
  entra en una ranura de 2 mm del brazo derecho y se atornilla en su barreno roscado a 20.69 mm del centro.
- **Tapa:** 181 × 204 mm, 43.5 mm de alto sobre la cubierta, paredes de 2.5 mm, ventilación sobre la
  placa lógica y el regulador, ranura para las antenas del receptor y salida para el cable del servo.
- Largo total del robot ≈ 381 mm; ancho 269 mm (llantas).

## Impresión

PETG, 4 paredes, 5 capas arriba y 4 abajo, 40 % gyroid, sin soportes. Los STL de
[`hardware/stl/`](../hardware/stl) ya vienen orientados.

| STL | Orientación | Masa sólida |
|---|---|---|
| `corral.stl` | parado sobre el respaldo (las pendientes están a 45°) | 192 g |
| `anclaje.stl` | acostado de lado | 65 g |
| `compuerta.stl` | acostada | 73 g |
| `tapa.stl` | con el techo en la cama | 221 g |

Con el relleno quedan en ≈ 60–70 % de esa masa. Corral, compuerta y anclaje caben juntos en una cama de
256 × 256 mm (Bambu Lab A1).

## Armado

1. Quitar brazo, torre y rampa (el soporte del servo de la rampa estorba al respaldo del corral).
2. Dos tuercas T en la ranura delantera del travesaño delantero, a y = ±22 mm.
3. Corral contra el frente del marco y anclaje por dentro: 2 × M3×12 a esas tuercas T, 2 × M3×12 con
   tuerca abajo (y ±40, z 30) y 3 × M3×12 verticales por el anclaje y la cubierta a las tuercas T de
   (110, −31), (110, −4) y (110, 35).
4. DS3225 por la ventana del soporte, desde afuera, con el eje hacia el corral: 4 × M3×10 autorroscantes
   en las orejas.
5. Grabar `robot_torneo.c`, prender con el switch en CERRADA y poner el horn.
6. Compuerta: brazo izquierdo al poste con M3×20–30 y tuerca de nylon (que gire libre); brazo derecho sobre
   el horn, con un M3×10 al barreno de 20.69 mm.
7. Calibrar `COMPUERTA_CERRADA_US` (las barras apenas tocan las puntas, sin que el servo zumbe fuerte) y
   `COMPUERTA_ABIERTA_US` (~150°). Si al abrir gira hacia el corral, intercambiar los dos valores.
8. Tapa: 3 × M3×12 en las orejas y 1 × M3×12 por el pozo de la columna central.

**Tornillería:** M3×12 ×11, M3×10 ×5, M3×20–30 ×1 con tuerca de nylon, tuercas M3 ×2, tuercas T ×2.

## Notas de diagnóstico

- J4 tiene los pines al revés que J1–J3 (señal · + · −). Si el servo no se mueve, lo primero es voltear
  el conector.
- Con radio, entre señal y GND de un conector de servo se miden ≈ 0.1–0.3 V en DC (pulso de 1–2 ms cada
  20 ms). 0 V indica que no llega la señal: revisar continuidad del pin de la Blue Pill al conector.
- `robot_torneo.c` saca el pulso de la compuerta por J1, J2, J3 y J4 a la vez, así el servo funciona en
  cualquier conector que tenga 6 V.
