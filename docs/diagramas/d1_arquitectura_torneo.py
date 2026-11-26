import os
from svglib import SVG, C

W, H = 1700, 1230
s = SVG(W, H)

s.text(30, 52, "Robot bandera · arquitectura del sistema", size=32, weight=800)
s.text(30, 86, "Bloques principales y periféricos del STM32 que usa cada uno", size=19, color=C["muted"])

# ---- leyenda ----
lx, ly = 1000, 34
s.rect(lx, ly, 685, 108, fill="#FAFBFC", stroke="#D5DBE1", sw=1.5, rx=10)
s.path([(lx + 20, ly + 30), (lx + 80, ly + 30)], C["sig"], 3.5, arrow="sig")
s.text(lx + 92, ly + 36, "señal de control", size=16)
s.path([(lx + 300, ly + 30), (lx + 360, ly + 30)], C["uart"], 3.5, arrow="uart")
s.text(lx + 372, ly + 36, "comunicación serie (UART / SWD)", size=16)
s.path([(lx + 20, ly + 70), (lx + 80, ly + 70)], C["rf"], 3, dash="8 6")
s.text(lx + 92, ly + 76, "inalámbrico", size=16)
s.rect(lx + 300, ly + 56, 60, 30, fill="#FFF", stroke=C["unused"], sw=2, rx=6, dash="7 5")
s.text(lx + 372, ly + 70, "conectado, pero robot_torneo.c", size=16)
s.text(lx + 372, ly + 90, "todavía no lo usa", size=16)

# ---- microcontrolador ----
MX, MY, MW, MH = 560, 140, 520, 868
s.rect(MX, MY, MW, MH, fill=C["mcu"], stroke=C["sig"], sw=3, rx=16)
s.text(MX + MW / 2, MY + 40, "Blue Pill · STM32F103C8T6", size=24, weight=800, anchor="middle")
s.text(MX + MW / 2, MY + 68, "ARM Cortex-M3 · 72 MHz · programa robot_torneo.c", size=17,
       anchor="middle", color=C["muted"])

rows = [
    ("TIM1 CH1 · captura de PPM", "PA8", "L", False),
    ("TIM3 · PWM 20 kHz de motores", "PA6 PA7 PB0 PB1", "R", False),
    ("GPIO · habilitación de drivers", "PB5", "R", False),
    ("USART2 · Bluetooth", "PA2 / PA3", "L", True),
    ("TIM4 · PWM 50 Hz de la compuerta", "PB6 – PB9", "R", False),
    ("GPIO · sensor de bandera", "PB10", "L", True),
    ("ADC1 · voltaje de batería", "PA1", "L", True),
    ("USART1 · telemetría 115200", "PA9 / PA10", "R", False),
    ("SWD · programación", "PA13 / PA14", "L", False),
    ("GPIO · LED de estado (integrado)", "PC13", "-", False),
]
RY0, RS, RH = 228, 72, 52
row_y = []
for i, (lab, pins, side, unused) in enumerate(rows):
    y = RY0 + RS * i
    cy = y + RH / 2
    row_y.append(cy)
    s.rect(MX + 24, y, MW - 48, RH, fill="#FFFFFF",
           stroke=(C["unused"] if unused else "#9DB7E5"), sw=2, rx=8, dash=("7 5" if unused else None))
    s.text(MX + 40, cy + 6, lab, size=17, weight=600, color=(C["muted"] if unused else C["ink"]))
    s.text(MX + MW - 40, cy + 6, pins, size=16, anchor="end", color=C["sig"], weight=700)
s.text(MX + MW / 2, MY + MH - 16, "Lazo de control cada 20 ms (SysTick a 1 ms)", size=17,
       anchor="middle", color=C["muted"], italic=True)

LX = MX + 24          # borde izq de las filas
RX = MX + MW - 24     # borde der de las filas

def left_mod(i, title, sub, unused=False, far=None, link=None, link_col=None, link_label=None,
             line_col=None, line_label=None, arrow_in=True):
    cy = row_y[i]
    col = C["unused"] if unused else C["ink"]
    s.box(230, cy - 32, 240, 64, title, color=col, sub=None, title_size=18,
          dash=("7 5" if unused else None))
    s.text(350, cy + 22, sub, size=15, anchor="middle", color=C["muted"])
    lc = line_col or C["sig"]
    if arrow_in:
        s.path([(470, cy), (LX, cy)], lc, 3.5, arrow=[k for k, v in C.items() if v == lc][0],
               dash=("8 6" if unused else None))
    else:
        s.path([(LX, cy), (470, cy)], lc, 3.5, arrow=[k for k, v in C.items() if v == lc][0],
               dash=("8 6" if unused else None))
    if line_label:
        s.text((470 + LX) / 2, cy - 10, line_label, size=15, anchor="middle", color=lc, weight=700)
    if far:
        s.box(20, cy - 32, 170, 64, far[0], color=(C["unused"] if unused else C["ink"]), title_size=17,
              dash=("7 5" if unused else None))
        s.text(105, cy + 22, far[1], size=14, anchor="middle", color=C["muted"])
        s.path([(190, cy), (230, cy)], link_col or C["rf"], 3, dash=("8 6" if link_col is None else None),
               arrow=("rf" if link_col is None else "uart"))
        if link_label:
            s.text(210, cy - 40, link_label, size=14, anchor="middle", color=C["rf"])

left_mod(0, "Receptor FS-iA6B", "salida PPM, 6 canales", far=("Radio FS-i6X", "operador"),
         link_label="2.4 GHz", line_label="PPM")
left_mod(3, "Módulo HC-05", "Bluetooth SPP", unused=True, far=("Celular", "app serie"),
         link_label="Bluetooth", line_col=C["uart"], line_label="UART")
left_mod(5, "Microswitch KW10", "sin montar", unused=True, line_label="entrada")
left_mod(6, "Divisor 47 k / 10 k", "VBAT ÷ 5.7", unused=True, line_label="analógica")
left_mod(8, "ST-Link V2", "depurador", far=("PC · Keil", "µVision 5"), link_col=C["uart"],
         line_col=C["uart"], line_label="SWD")
# el enlace USB de PC -> ST-Link en verde, sin etiqueta de radio

# ---- salidas a la derecha ----
# drivers (filas 1 y 2)
y1, y2 = row_y[1], row_y[2]
DX = 1170
s.rect(DX, y1 - 46, 250, (y2 - y1) + 92, fill="#FFFFFF", stroke=C["ink"], sw=2.5, rx=12)
s.text(DX + 125, y1 - 14, "2 × BTS7960", size=19, weight=700, anchor="middle")
s.text(DX + 125, y1 + 12, "puente H (IBT-2)", size=15, anchor="middle", color=C["muted"])
s.text(DX + 125, y1 + 40, "izq.: PB1 adelante, PB0 atrás", size=14, anchor="middle")
s.text(DX + 125, y1 + 60, "der.: PA6 adelante, PA7 atrás", size=14, anchor="middle")
s.text(DX + 125, y1 + 80, "EN de los dos: PB5", size=14, anchor="middle")
s.path([(RX, y1), (DX, y1)], C["sig"], 3.5, arrow="sig")
s.text((RX + DX) / 2, y1 - 10, "PWM ×4", size=15, anchor="middle", color=C["sig"], weight=700)
s.path([(RX, y2), (DX, y2)], C["sig"], 3.5, arrow="sig")
s.text((RX + DX) / 2, y2 - 10, "EN", size=15, anchor="middle", color=C["sig"], weight=700)
# motores
s.box(1470, y1 - 46, 210, 64, "M1 + M2", color=C["ink"], title_size=18)
s.text(1575, y1 + 8, "lado izquierdo", size=14, anchor="middle", color=C["muted"])
s.box(1470, y2 - 18, 210, 64, "M3 + M4", color=C["ink"], title_size=18)
s.text(1575, y2 + 36, "lado derecho", size=14, anchor="middle", color=C["muted"])
s.path([(DX + 250, y1 - 14), (1470, y1 - 14)], C["vbat"], 3.5, arrow="vbat")
s.path([(DX + 250, y2 + 14), (1470, y2 + 14)], C["vbat"], 3.5, arrow="vbat")
s.text(1575, y2 + 70, "Pololu 37D 30:1, 12 V (×4)", size=14, anchor="middle", color=C["muted"])

# servos (fila 4)
y4 = row_y[4]
s.rect(DX, y4 - 46, 510, 92, fill="#FFFFFF", stroke=C["ink"], sw=2.5, rx=12)
s.text(DX + 255, y4 - 16, "Servo DS3225 · 6.0 V", size=19, weight=700, anchor="middle")
s.text(DX + 255, y4 + 10, "compuerta del corral · misma señal en PB6 – PB9", size=15, anchor="middle")
s.text(DX + 255, y4 + 32, "Power HD 1501MG · MG996R · MG90S · DS3225", size=14, anchor="middle",
       color=C["muted"])
s.path([(RX, y4), (DX, y4)], C["sig"], 3.5, arrow="sig")
s.text((RX + DX) / 2, y4 - 10, "PWM ×4", size=15, anchor="middle", color=C["sig"], weight=700)

# telemetria (fila 7)
y7 = row_y[7]
s.box(DX, y7 - 32, 250, 64, "CP2102", title_size=18)
s.text(DX + 125, y7 + 22, "USB ↔ serie", size=15, anchor="middle", color=C["muted"])
s.path([(RX, y7), (DX, y7)], C["uart"], 3.5, arrow="uart")
s.text((RX + DX) / 2, y7 - 10, "UART", size=15, anchor="middle", color=C["uart"], weight=700)
s.box(1470, y7 - 32, 210, 64, "PC", title_size=18)
s.text(1575, y7 + 22, "terminal serie", size=15, anchor="middle", color=C["muted"])
s.path([(DX + 250, y7), (1470, y7)], C["uart"], 3, arrow="uart")

# ---- franja de alimentacion ----
PY = 1035
s.rect(20, PY, 1660, 180, fill=C["panel"], stroke="#D5DBE1", sw=1.5, rx=14)
s.text(40, PY + 32, "Alimentación", size=20, weight=800)
s.text(186, PY + 32, "(detalle en el diagrama de potencia)", size=16, color=C["muted"])
cy = PY + 110
chain = [(40, 200, "LiPo 4S", "14.8 V · 5200 mAh"), (285, 150, "Fusible", "ATC 30 A"),
         (480, 150, "Llave", "XT60 + puente"), (675, 150, "PD", "barras VBAT / GND")]
for x, w, t, sub in chain:
    s.box(x, cy - 40, w, 80, t, color=C["vbat"], title_size=18)
    s.text(x + w / 2, cy + 26, sub, size=14, anchor="middle", color=C["muted"])
for (x, w, *_), (x2, *_r) in zip(chain[:-1], chain[1:]):
    s.path([(x + w, cy), (x2, cy)], C["vbat"], 4, arrow="vbat")
outs = [("BTS7960 ×2", "14.8 V directo", C["vbat"]),
        ("Mini560 → 5 V", "Blue Pill, receptor, HC-05", C["v5"]),
        ("XL4015 #1 → J1–J3", "dañado (26-nov)", C["v6"]),
        ("XL4015 #2 → 6.0 V", "J4 · DS3225", C["v6"])]
bus_y = PY + 52
s.path([(825, cy), (855, cy), (855, bus_y), (1590, bus_y)], C["vbat"], 4)
s.text(1240, bus_y - 10, "VBAT", size=14, anchor="middle", color=C["vbat"], weight=700)
for k, (t, sub, col) in enumerate(outs):
    x = 880 + k * 200
    s.rect(x, PY + 92, 188, 72, fill="#FFF", stroke=col, sw=2.5, rx=8)
    s.text(x + 94, PY + 122, t, size=16, anchor="middle", weight=700)
    s.text(x + 94, PY + 148, sub, size=14, anchor="middle", color=C["muted"])
    s.path([(x + 94, bus_y), (x + 94, PY + 92)], C["vbat"], 3.5, arrow="vbat")

s.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", "01_arquitectura_torneo.svg"))
