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
- **DS3225:** en un soporte del lado derecho, por fuera, con el eje hacia el corral. El brazo derecho de
  la compuerta mide 10 mm y trae un bolsillo de 2 mm con la forma del horn de aluminio 25T: el horn entra
  encajado y se atornilla desde adentro con 2 × M3×8 a sus barrenos de 20.69 y 24.37 mm. Las cabezas
  quedan 3.5 mm metidas porque el brazo pasa a 1 mm del poste del corral.
- **Tapa:** 186 × 204 mm, 43.5 mm de alto sobre la cubierta, paredes de 2.5 mm, ventilación sobre la
  placa lógica y el regulador, ranura para las antenas del receptor y salida para el cable del servo.
  Sus 4 tornillos entran desde arriba por pozos de 7.2 mm (llave Allen incluida).
- Largo total del robot ≈ 381 mm; ancho 269 mm (llantas).

## Impresión

PETG, 4 paredes, 5 capas arriba y 4 abajo, 40 % gyroid, sin soportes. Los STL de
[`hardware/stl/`](../hardware/stl) ya vienen orientados.

| STL | Orientación | Masa sólida |
|---|---|---|
| `corral.stl` | parado sobre el respaldo (las pendientes están a 45°) | 192 g |
| `anclaje.stl` | acostado de lado | 65 g |
| `compuerta.stl` | acostada | 76 g |
| `tapa.stl` | con el techo en la cama | 226 g |

Con el relleno quedan en ≈ 60–70 % de esa masa. Las camas ya acomodadas para 256 × 256 mm (Bambu Lab A1)
están en [`hardware/camas/`](../hardware/camas) y salen de [`camas.py`](../hardware/cad/camas.py):
`cama1_corral_compuerta_anclaje`, `cama2_tapa` y `cama3_compuerta` (para reimprimir solo la compuerta).

## Armado

El visor 3D ([`docs/visor/visor.html`](visor/visor.html), botón «Cómo armarlo», o `visor.html#armar`)
anima estos mismos pasos.

1. Quitar brazo, torre y rampa. Dos tuercas T en la ranura del frente del travesaño delantero, a
   y = ±22 mm. Bajo la cubierta, en la ranura de arriba, deben quedar 3 en y = −31, −4 y +35.
2. Corral con el respaldo contra el frente del marco, centrado.
3. Anclaje por dentro: la pata vertical pegada al respaldo, la horizontal sobre la cubierta.
4. 2 × M3×14 al frente (a las tuercas T), 2 × M3×12 con tuerca por detrás del respaldo (y ±40, z 30) y
   3 × M3×12 verticales a las tuercas T de arriba (M3×10 si la cubierta es de 2 mm).
5. En la mesa: horn de aluminio en el bolsillo del brazo derecho de la compuerta, apuntando a lo largo del
   brazo; 2 × M3×8 desde adentro.
6. Compuerta colgada por fuera del corral; lado izquierdo M3×20 por el brazo y el poste con tuerca de
   nylon por dentro, apretada lo justo para que gire sin juego.
7. Grabar `robot_torneo.c`, conectar el DS3225, prender con el switch en CERRADA y apagar. Con la compuerta
   colgada, meter el servo por la ventana del soporte desde afuera hasta que el estriado entre en el horn;
   4 × M3×10 autorroscantes en las orejas. El tornillo central del horn no hace falta: la compuerta no
   deja que el horn se salga del estriado.
8. Calibrar `COMPUERTA_CERRADA_US` (las barras apenas tocan las puntas, sin que el servo zumbe fuerte) y
   `COMPUERTA_ABIERTA_US` (~150°). Si al abrir gira hacia el corral, intercambiar los dos valores.
9. Tapa: quitar los tornillos de la cubierta que quedan bajo sus 4 orejas, en (−110, ±30), (55, 60) y
   (0, −31), y atornillarla desde arriba a esas mismas tuercas T con tornillos 6 mm más largos que los que
   salieron (M3×14 con cubierta de 3 mm).

Largos revisados en el modelo: cada tornillo a tuerca T pasa toda la tuerca sin tocar el fondo de la
ranura (≈ 6 mm bajo la cara del perfil).

**Tornillería:** M3×14 ×6, M3×12 ×5, M3×10 autorroscante ×4, M3×8 ×2, M3×20 ×1, tuercas M3 ×2,
tuerca de nylon M3 ×1, tuercas T M3 ×2 (×5 si faltan las de arriba).

## Notas de diagnóstico

- J4 tiene los pines al revés que J1–J3 (señal · + · −). Si el servo no se mueve, lo primero es voltear
  el conector.
- Con radio, entre señal y GND de un conector de servo se miden ≈ 0.1–0.3 V en DC (pulso de 1–2 ms cada
  20 ms). 0 V indica que no llega la señal: revisar continuidad del pin de la Blue Pill al conector.
- `robot_torneo.c` saca el pulso de la compuerta por J1, J2, J3 y J4 a la vez, así el servo funciona en
  cualquier conector que tenga 6 V.
