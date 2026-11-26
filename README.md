# Robot bandera

**Robot 4×4 de "captura la bandera" con chasis de aluminio, controlado por radio desde una Blue Pill
(STM32F103C8) programada en C directo sobre registros.**

Proyecto final del Laboratorio de Sistemas Embebidos, Universidad Iberoamericana Ciudad de México,
otoño 2026.

> **English summary.** A radio-controlled 4WD robot for a capture-the-flag tournament: the goal is to
> grab an 8 cm foam cube and keep it. Aluminum 2020-extrusion frame with aluminum deck and tray,
> four Pololu 37D gearmotors driven by two BTS7960 H-bridges, and an STM32F103C8 ("Blue Pill")
> programmed bare-metal (register-level C, no HAL) in Keil µVision. The FlySky receiver's PPM stream
> is decoded with timer input capture; motors run on 20 kHz PWM with arcade mixing, arming and
> failsafe logic. The tournament version replaces the original two-link arm with a PETG corral and a
> servo-driven gate. Parametric CAD (Python + manifold3d), DXF for the laser/CNC-cut plates, and
> firmware are all in this repository.

![Robot bandera, versión torneo: corral al frente con la compuerta cerrada y el cubo adentro](docs/img/robot_tres_cuartos.png)

*Modelo 3D de la versión torneo (colores ilustrativos). El modelo completo está en
[`hardware/modelo/robot_bandera_torneo.stl`](hardware/modelo/robot_bandera_torneo.stl) (GitHub lo
muestra en 3D) y en un visor interactivo de un solo archivo:
[`docs/visor/visor.html`](docs/visor/visor.html) (descárgalo y ábrelo en el navegador).*

---

## Estado

| Parte | Estado |
|---|---|
| Chasis, tracción y electrónica | Armado y soldado. Maneja con el radio desde el 22-nov-2026. |
| Firmware de manejo (`robot_rc.c`) | Grabado y probado en el robot (chasis + brazo). |
| Brazo de 2 eslabones con pinza y rampa (diseño v0.5) | Construido y **descartado** el 26-nov: no fue confiable. |
| Versión torneo: corral, compuerta y tapa | Diseñada y revisada por software (sin interferencias de 0 a 170°). Pendiente de imprimir y probar. |
| Firmware de torneo (`robot_torneo.c`) | Escrito y revisado con `gcc -fsyntax-only`. Pendiente de compilar en Keil y probar. |
| Torneo | 1 de diciembre de 2026, al aire libre. |

## Cómo funciona

| | |
|---|---|
| ![Compuerta abierta](docs/img/robot_compuerta_abierta.png) | ![Vista lateral](docs/img/robot_lateral.png) |
| **Captura.** El robot llega con la compuerta abierta y se mete al cubo; el corral de 130 mm por dentro deja ±25 mm para atinarle a un cubo de 80 mm. | **Encierra.** La compuerta cae y queda colgando frente a las puntas de las paredes. Si le pegan, el golpe se va a la estructura, no al servo. |

- **Chasis:** marco de perfil de aluminio 2020 (2 × 240 mm y 3 × 100 mm, conectores internos en L),
  cubierta de 240 × 200 mm y charola de aluminio cortadas desde DXF. Huella con el corral:
  ≈ 381 × 269 mm.
- **Tracción:** 4 motores Pololu 37D 30:1 de 12 V (dos por lado), llantas de 68 mm, un puente H
  BTS7960 por lado. Gira como tanque (mezcla *arcade*: izquierda = avance + giro, derecha =
  avance − giro).
- **Captura:** corral en U de PETG atornillado al frente del marco y compuerta que gira 150° sobre un
  eje transversal, movida por un servo DS3225 (25 kg·cm). Las paredes son el tope de la compuerta
  cerrada; el cubo no se levanta, se arrastra encerrado.
- **Control:** radio FlySky FS-i6X y receptor FS-iA6B. El receptor manda todos los canales en una sola
  señal PPM; la Blue Pill la decodifica con la captura de entrada de TIM1.
- **Potencia:** LiPo 4S (14.8 V, 5200 mAh) → fusible ATC de 30 A → llave XT60 → placa de distribución.
  Los drivers toman la batería directo, un Mini560 da 5 V a la lógica y un XL4015 da 6 V al servo.
- **Seguridad:** los motores se arman solo con radio válido y el stick 0.5 s en neutro; sin trama de
  radio en 100 ms, PB5 baja y los drivers se apagan por hardware (pull-down de 10 kΩ en el reset).
  La compuerta se queda donde está si se pierde el radio, así no suelta el cubo.

## Arquitectura

![Arquitectura del sistema, versión torneo](docs/img/01_arquitectura_torneo.png)

Más diagramas en [`docs/img/`](docs/img): distribución de potencia, conexiones pin a pin de la Blue Pill
y diagrama de flujo del programa, cada uno en versión torneo (`*_torneo`) y en la versión con brazo
que se evaluó. El detalle (tabla de pines, configuración de cada periférico y pseudocódigo) está en
[`docs/arquitectura.md`](docs/arquitectura.md).

| Periférico | Uso |
|---|---|
| TIM1 CH1 (PA8) | Captura de flanco de subida, 1 µs por cuenta: decodifica el tren PPM (sincronía > 3 ms, pulsos de 850 a 2150 µs) |
| TIM3 CH1–CH4 (PA6, PA7, PB0, PB1) | PWM de 20 kHz para los dos BTS7960 |
| GPIO PB5 | Habilitación de los dos drivers |
| TIM4 CH1–CH4 (PB6–PB9) | PWM de 50 Hz para el servo de la compuerta |
| SysTick | Base de 1 ms; lazo de control cada 20 ms |
| USART1 TX (PA9) | Telemetría a 115200 baud por un CP2102 |
| PC13 | LED de estado |

## Manejo (versión torneo)

| Control del FS-i6X | Canal | Función |
|---|---|---|
| Stick derecho ↕ | CH2 | Avance y reversa |
| Stick derecho ↔ | CH1 | Giro |
| Switch SwA | CH5 | Compuerta abierta / cerrada |
| Switch SwC (3 posiciones) | CH6 | Velocidad: lento 40 %, normal 70 %, turbo 85 % de duty |

Al prender, el programa promedia 25 tramas (≈ 0.5 s) para encontrar el centro real de cada stick, así
un trim desajustado no mueve el robot. Detalle de configuración del radio, LED y calibración en
[`firmware/README.md`](firmware/README.md).

## De dónde salió el diseño

La primera versión (v0.5) llevaba un brazo plano de dos eslabones con doble paralelogramo (la pinza
siempre vertical), una pinza paralela de piñón y cremallera y una rampa frontal abatible: 4 servos y
dos reguladores de 6 V. Se armó, se soldó y se movió con el radio, pero en la evaluación del 26-nov no
fue confiable y uno de los reguladores de 6 V se dañó. Con tres días para el torneo, se cambió por
algo con una sola pieza móvil: corral fijo y compuerta con el servo más fuerte que ya tenían.

Algunos problemas reales que salieron en el camino:

- **Reversa que no funcionaba en ningún lado.** Eran falsos contactos en los Dupont del header de los
  BTS7960 y una soldadura fría del zócalo de la Blue Pill en PA6. Se cambiaron los Dupont por cables
  soldados y se resoldó el zócalo.
- **Servos que se movían solos con el stick suelto.** El centro real de los sticks no estaba en
  1500 µs; el programa ahora lo mide al arrancar y usa una zona muerta de ±60 µs.
- **Un lado del robot giraba al revés.** RPWM y LPWM quedaron cruzados al soldar; se corrigió en el
  código (`IZQ_CANAL_ADELANTE`, `DER_CANAL_ADELANTE`) sin recablear.
- **Cubierta de aluminio.** Al ser conductora, todo módulo va sobre una lámina aislante impresa
  ([`hardware/cad/aislante_cubierta.py`](hardware/cad/aislante_cubierta.py)).

## Repositorio

```
firmware/
  robot_torneo/robot_torneo.c   versión torneo: chasis + compuerta (CH5) + modos de velocidad (CH6)
  robot_rc/robot_rc.c           versión evaluada: chasis + brazo, pinza y rampa
  utilidades/centrar_servos.c   pulso fijo de 1500 µs para montar los horns
hardware/
  cad/        generadores en Python: piezas del torneo, ensamble completo, placas de aluminio, aislante
  stl/        corral, anclaje, compuerta, tapa (orientados para imprimir) y lámina aislante
  dxf/        cubierta y charola de aluminio (capa CORTE y versión completa con referencias)
  modelo/     ensamble completo en GLB (con colores) y STL
docs/
  arquitectura.md   pines, potencia, periféricos y pseudocódigo
  torneo.md         guía de impresión y armado de la versión torneo
  img/              renders y diagramas (PNG y SVG)
  diagramas/        scripts que generan los diagramas
  visor/            visor 3D en three.js (fuente y versión lista para abrir)
```

### Compilar y grabar

Keil µVision 5 (MDK, ArmClang 6) con un proyecto vacío para STM32F103C8 y su `startup`/`system`; se
agrega **un solo** `.c` de `firmware/` (cada uno trae su propio `main`). Se graba por SWD con un
ST-Link V2. No usa HAL ni headers del fabricante: solo direcciones de registros del manual RM0008.

### Regenerar piezas y modelo

```bash
pip install manifold3d trimesh numpy ezdxf shapely matplotlib
cd hardware/cad
python3 piezas.py ../stl                   # corral, anclaje, compuerta y tapa
python3 ensamble_final.py ../modelo        # ensamble GLB + STL
python3 checar.py                          # revisión de interferencias de la compuerta
cd ../dxf && python3 ../cad/placas_aluminio.py
```

## Materiales

Blue Pill STM32F103C8T6 · 2 × BTS7960 (IBT-2) · 4 × Pololu 37D 30:1 12 V · servo DS3225 · radio
FlySky FS-i6X + receptor FS-iA6B · Mini560 (5 V) · XL4015 (6 V) · LiPo Tattu 4S 5200 mAh · fusible ATC
30 A · CP2102 · ST-Link V2 · perfil 2020 · lámina de aluminio · PETG (Bambu Lab A1). Lista completa en
[`docs/arquitectura.md`](docs/arquitectura.md#materiales).

## Equipo

Equipo 3 del Laboratorio de Sistemas Embebidos (IBERO), con el Mtro. Ubaldo García Medina.

| Integrante | Aporte |
|---|---|
| **Orlando Camacho** | Diseño mecánico y electrónico, armado, soldadura, firmware e integración. |
| **Iker** | Reporte final del proyecto. |

Herramientas: Keil µVision, SolidCraft, Bambu Studio y Python (manifold3d, trimesh, ezdxf).

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
