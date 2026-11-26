# Firmware

Tres programas independientes; cada uno es **un solo archivo `.c` con su propio `main`**. Ninguno usa
HAL ni headers del fabricante: configuran los periféricos escribiendo directo en los registros
(direcciones del manual de referencia RM0008 del STM32F103).

| Archivo | Para qué | Estado |
|---|---|---|
| `robot_torneo/robot_torneo.c` | Versión torneo: manejo + compuerta (CH5) + modos de velocidad (CH6) | Revisado con `gcc -fsyntax-only`; falta compilar en Keil y probar |
| `robot_rc/robot_rc.c` | Versión evaluada: manejo + brazo, pinza y rampa (CH5 cambia entre MANEJAR y BRAZO) | Grabado y probado en el robot |
| `utilidades/centrar_servos.c` | Pulso fijo de 1500 µs en PB6–PB9 para montar los horns | Probado |

## Compilar y grabar (Keil µVision 5)

1. Proyecto nuevo para **STM32F103C8** con el *startup* y `system_stm32f10x.c` del paquete del dispositivo
   (el `SystemInit` de Keil deja el reloj en 72 MHz; el programa lee RCC y se ajusta solo si no).
2. Agregar **uno** de los `.c` (si hay otro con `main`, excluirlo: *Options for File → Include in Target
   Build*).
3. Depurador: ST-Link, interfaz SWD (si no conecta, bajar el reloj SWD a 1 MHz).
4. *Build* y *Download*.

Jumpers de la Blue Pill en operación normal: BOOT0 = 0, BOOT1 = 0. Para destrabar una que no deja grabar:
BOOT0 = 1, reset, grabar y regresar BOOT0 a 0.

## Configurar el radio (FS-i6X)

- *System → RX setup → Output mode → PPM* (sin esto PA8 no recibe la trama).
- *Functions setup → Aux. channels*: **CH5 = SwA** (compuerta), **CH6 = SwC** (velocidad).
- *RX setup → Failsafe*: CH1 y CH2 al centro, CH5 en la posición de CERRADA. De fábrica el receptor se
  queda en *hold* (repite la última orden) al perder la señal.

## Uso

1. Prender con los sticks sueltos: durante ≈ 0.5 s (LED fijo) el programa mide el centro real de los
   sticks. No mover los trims después; si se mueven, resetear.
2. Soltar el stick derecho 0.5 s para armar los motores (LED a 5 Hz).
3. Stick derecho: avance/reversa y giro. SwA: compuerta. SwC: lento / normal / turbo.

Sin trama de radio en 100 ms, PB5 baja y los drivers se apagan; al volver la señal hay que soltar el stick
otra vez para rearmar. La compuerta se queda donde está.

## Calibración (constantes al inicio de `robot_torneo.c`)

| Constante | Valor | Ajuste |
|---|---|---|
| `COMPUERTA_CERRADA_US` | 1000 | Las barras apenas tocan las puntas de las paredes |
| `COMPUERTA_ABIERTA_US` | 2000 | Compuerta casi vertical (~150°); si abre hacia el corral, intercambiar con el anterior |
| `INV_SWITCH_COMPUERTA` | 0 | 1 si SwA abre cuando debería cerrar |
| `DUTY_LENTO`, `DUTY_NORMAL`, `DUTY_TURBO` | 40, 70, 85 | Tope de duty de cada modo |
| `IZQ_CANAL_ADELANTE`, `DER_CANAL_ADELANTE` | 3 (PB1), 0 (PA6) | Qué canal de TIM3 es "adelante" en cada driver |
| `MOTOR_IZQ_INVERTIDO`, `MOTOR_DER_INVERTIDO` | 0 | 1 si ese lado gira al revés |

## Telemetría

USART1 TX (PA9) a 115200 8N1, cada 100 ms: radio OK, armado, modo de velocidad, estado de la compuerta,
tramas buenas y malas, canales 1–6 en µs, centros medidos, duty de cada lado y pulso de la compuerta.
