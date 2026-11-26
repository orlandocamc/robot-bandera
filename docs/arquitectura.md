# Arquitectura del robot bandera

Este documento describe la **versión torneo** (`firmware/robot_torneo/robot_torneo.c`). Donde la versión
evaluada con brazo (`firmware/robot_rc/robot_rc.c`) es distinta, se indica.

## Bloques

![Arquitectura, versión torneo](img/01_arquitectura_torneo.png)

| Bloque | Componente | Conexión |
|---|---|---|
| Control | Blue Pill STM32F103C8T6 (Cortex-M3, 72 MHz) | Placa perforada de 7 × 9 cm con conectores J1 a J11 |
| Radio | FlySky FS-i6X + receptor FS-iA6B | PPM en un solo cable a PA8 (J9) |
| Tracción | 2 × BTS7960 (IBT-2), uno por lado | PWM de TIM3, habilitación en PB5 (J6, J7) |
| Motores | 4 × Pololu 37D 30:1, 12 V | Dos en paralelo por driver |
| Compuerta | Servo DS3225 | PWM de TIM4, 6 V del XL4015 #2 (J4) |
| Depuración | CP2102 (USB-serie) | USART1, 115200 baud (J10) |
| Programación | ST-Link V2 | SWD (PA13, PA14) |
| Sin usar en el programa | HC-05 (USART2, J8), microswitch KW10 (PB10, J11), divisor de batería (PA1) | Soldados pero sin código |

## Potencia

![Distribución de potencia, versión torneo](img/02_potencia_torneo.png)

LiPo Tattu 4S (14.8 V nominal, 16.8 V llena, 5200 mAh, 35C) → fusible ATC de 30 A junto al conector →
llave (XT60 con puente) → placa de distribución (PD) con barras de 14 AWG y 1000 µF.

- **BTS7960:** VBAT directo, 100 µF en B+/B− de cada driver y 100 nF en M+/M−. El duty máximo limita
  el voltaje promedio en los motores de 12 V (70 % de 16.8 V ≈ 12 V).
- **Mini560:** 5 V para la Blue Pill, el receptor y el HC-05.
- **XL4015 #2:** 6.0 V para el servo de la compuerta. El XL4015 #1 (servos J1–J3 del brazo) se dañó
  el 26-nov y ya no se usa.
- Tierra común en la PD y en la placa lógica.

## Conexiones de la Blue Pill

![Conexiones pin a pin, versión torneo](img/03_conexiones_torneo.png)

| Pin | Periférico | Va a | Función |
|---|---|---|---|
| PA8 | TIM1 CH1, captura | Receptor, salida PPM (J9) | Todos los canales del radio |
| PB1 | TIM3 CH4, PWM | BTS7960 izquierdo (J7) | Adelante, M1 y M2 |
| PB0 | TIM3 CH3, PWM | BTS7960 izquierdo (J7) | Atrás, M1 y M2 |
| PA6 | TIM3 CH1, PWM | BTS7960 derecho (J6) | Adelante, M3 y M4 |
| PA7 | TIM3 CH2, PWM | BTS7960 derecho (J6) | Atrás, M3 y M4 |
| PB5 | GPIO salida | R_EN y L_EN de los dos drivers, 10 kΩ a GND | Habilitación |
| PB6–PB9 | TIM4 CH1–CH4, PWM | J1–J4 | Pulso de la compuerta (el mismo en los cuatro) |
| PA9 | USART1 TX | CP2102 (J10) | Telemetría |
| PC13 | GPIO salida | LED integrado | Estado |
| PA13, PA14 | SWD | ST-Link V2 | Programación |

RPWM y LPWM quedaron cruzados al soldar en los dos drivers respecto al plan original; el programa define
qué canal es "adelante" con `IZQ_CANAL_ADELANTE` y `DER_CANAL_ADELANTE`. R_IS y L_IS no se conectaron.

**J4 tiene el orden de pines al revés** que J1–J3: señal · + · − (J1–J3 son − · + · señal).

En la versión evaluada, TIM4 movía cuatro servos: hombro (PB6, Power HD 1501MG), codo (MG996R), pinza
(MG90S) y rampa (DS3225), y el XL4015 #1 alimentaba J1–J3.

## Configuración de periféricos

| Periférico | Configuración | Para qué |
|---|---|---|
| Reloj | 72 MHz (SystemInit de Keil); el programa lee RCC para calcular los timers | Base de todo |
| SysTick | Interrupción cada 1 ms | Contador de milisegundos; lazo cada 20 ms |
| TIM1 CH1 | Captura en flanco de subida, 1 µs por cuenta, filtro de 8 muestras, interrupción CC1 | Medir el tren PPM |
| TIM3 CH1–CH4 | PWM modo 1 a 20 kHz (ARR = 3599 a 72 MHz), con precarga | Velocidad y sentido de los motores |
| TIM4 CH1–CH4 | 1 µs por cuenta, periodo de 20 ms | Pulso de 500 a 2500 µs del servo |
| USART1 | 115200 baud, solo TX, un byte por vuelta del lazo (no bloquea) | Telemetría |
| GPIO | PB5 y PC13 como salidas | Drivers y LED |

Todo se configura escribiendo directo en los registros (direcciones del manual de referencia RM0008);
no hay HAL ni headers del fabricante.

## Programa

![Diagrama de flujo, versión torneo](img/04_flujo_programa_torneo.png)

Dos interrupciones que solo guardan datos y un lazo principal que hace todo el control cada 20 ms.

```
// TIM1 CH1: flanco de subida en PA8
Δ ← captura − captura_anterior                (µs; si pasaron > 50 ms, Δ ← "hueco largo")
SI Δ ≥ 3000 µs                                // sincronía
    SI se juntaron ≥ 4 canales: publicar la trama y su hora
    canales ← 0
SI NO, SI 850 ≤ Δ ≤ 2150 µs: guardar Δ como el siguiente canal
SI NO: descartar la trama y esperar otra sincronía

// SysTick: ms ← ms + 1

// Inicio
leer relojes; SysTick a 1 ms; PB5 ← 0
TIM3 a 20 kHz con los 4 canales en 0
TIM4 a 50 Hz con la compuerta en CERRADA
TIM1 en captura con interrupción; USART1 TX; LED

// Lazo
REPETIR
    enviar 1 byte pendiente de telemetría
    SI no han pasado 20 ms: seguir
    copiar la última trama con las interrupciones apagadas
    radio_ok ← trama de ≤ 100 ms con ≥ 4 canales
    SI radio_ok y el centro no está medido: promediar CH1 y CH2 durante 25 tramas
    SI NO listo (sin radio o centro sin medir)
        desarmar: PB5 ← 0, duty ← 0; la compuerta se queda donde está
    SI NO
        velocidad ← CH6: < 1300 µs LENTO (40 %), > 1700 µs TURBO (85 %), en medio NORMAL (70 %)
        compuerta ← CH5: > 1600 µs CERRADA, < 1400 µs ABIERTA, en medio no cambia
                    (INV_SWITCH_COMPUERTA invierte el sentido del switch)
        mover la compuerta hacia su objetivo a máx. 2500 µs/s; mismo pulso en TIM4 CH1–CH4
        giro, avance ← sticks a −1000…+1000 con zona muerta de ±60 µs
        izq ← avance + giro·0.8; der ← avance − giro·0.8; normalizar; escalar al duty del modo
        armar si los sticks pasaron 0.5 s en neutro
        acercar el duty al objetivo a máx. 200 %/s; PB5 ← armado; escribir TIM3
    LED según el estado; telemetría cada 100 ms
```

### Ajustes principales (`robot_torneo.c`)

| Constante | Valor | Qué hace |
|---|---|---|
| `DUTY_LENTO`, `DUTY_NORMAL`, `DUTY_TURBO` | 40, 70, 85 % | Tope de duty de cada modo (CH6) |
| `ESCALA_GIRO` | 80 % | Peso del giro en la mezcla |
| `RAMPA_PCT_S` | 200 %/s | Aceleración máxima (0 a 100 % en 0.5 s) |
| `NEUTRO_MS` | 500 ms | Tiempo en neutro para armar |
| `ZONA_MUERTA` | 60 µs | Alrededor del centro de cada stick |
| `RC_TIMEOUT_MS` | 100 ms | Sin trama en este tiempo = sin radio |
| `COMPUERTA_CERRADA_US`, `COMPUERTA_ABIERTA_US` | 1000, 2000 µs | Se calibran con la compuerta montada |
| `COMPUERTA_VEL_US_S` | 2500 µs/s | Velocidad de la compuerta (1000 µs en 0.4 s) |

### LED PC13

| Patrón | Significa |
|---|---|
| Encendido fijo | Midiendo el centro de los sticks (no tocarlos) |
| 1 destello por segundo | No llega señal a PA8 |
| 2 destellos por segundo | Llega señal, pero no es PPM |
| 1 Hz, mitad encendido | Radio OK, esperando el stick en neutro |
| 5 Hz | Armado: los motores responden |

## Materiales

| Componente | Cant. | Uso |
|---|---|---|
| Blue Pill STM32F103C8T6 | 1 | Microcontrolador |
| BTS7960 (IBT-2 / HW-039) | 2 | Puente H de cada lado |
| Pololu 37D 30:1, 12 V, con encoder | 4 | Tracción (encoders sin conectar) |
| Servo DS3225 | 1 | Compuerta |
| FlySky FS-i6X + FS-iA6B | 1 | Radio (PPM) |
| Mini560 (5 V) | 1 | Lógica |
| XL4015 (HW-064), ajustado a 6.0 V | 1 | Servo |
| LiPo Tattu 4S 14.8 V 5200 mAh 35C | 1 | Batería |
| Portafusible ATC + fusible de 30 A | 1 | Protección del arnés (5 A en pruebas de banco) |
| XT60 con puente | 1 | Llave de encendido |
| CP2102 | 1 | Telemetría |
| ST-Link V2 | 1 | Programación |
| Placa perforada 7 × 9 cm | 1 | Placa lógica |
| Capacitores | — | 100 µF por BTS7960, 100 nF en M+/M−, 220 µF en el Mini560, 1000 µF en el XL4015 y la PD |
| Resistencia de 10 kΩ | 1 | Pull-down de PB5 |
| Cable 14 AWG y 20 AWG | — | Potencia y derivaciones |
| Perfil de aluminio 2020 | 780 mm | Marco (2 × 240, 3 × 100) con conectores internos en L y tuercas T M3 |
| Lámina de aluminio | — | Cubierta 240 × 200 mm y charola |
| Llantas de 68 mm con acople hexagonal de 12 mm | 4 | |
| PETG | ≈ 0.7 kg | Corral, compuerta, anclaje, tapa y soportes de motor |
