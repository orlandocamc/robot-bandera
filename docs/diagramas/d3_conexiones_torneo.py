import os
from svglib import SVG, C

W, H = 1800, 1240
s = SVG(W, H)

s.text(30, 52, "Robot bandera · conexiones de la Blue Pill (pin a pin)", size=32, weight=800)
s.text(30, 86, "Cableado real del 25-nov. Vista superior de la Blue Pill, USB a la izquierda. "
               "Las banderas con el mismo nombre están unidas.", size=19, color=C["muted"])

# ---------------- Blue Pill ----------------
BX0, BX1, BY0, BY1 = 285, 1565, 590, 730
PCB = "#1F4E9C"
TOP = ["B12", "B13", "B14", "B15", "A8", "A9", "A10", "A11", "A12", "A15",
       "B3", "B4", "B5", "B6", "B7", "B8", "B9", "5V", "G", "3.3"]
BOT = ["G", "G", "3.3", "R", "B11", "B10", "B1", "B0", "A7", "A6",
       "A5", "A4", "A3", "A2", "A1", "A0", "C15", "C14", "C13", "VB"]
USED_TOP = {"A8", "A9", "A10", "B5", "B6", "B7", "B8", "B9", "5V", "G"}
USED_BOT_IDX = {0, 2, 5, 6, 7, 8, 9, 12, 13, 14, 18}

def px(i):
    return 330 + 60 * i

s.rect(BX0, BY0, BX1 - BX0, BY1 - BY0, fill=PCB, stroke="#0D2B5C", sw=3, rx=10)
s.rect(BX0 - 42, 625, 46, 70, fill="#B0BEC5", stroke="#607D8B", sw=2, rx=6)     # USB
s.text(BX0 - 19, 715, "USB", size=13, anchor="middle", color=C["muted"])
for i, n in enumerate(TOP):
    used = n in USED_TOP
    s.rect(px(i) - 9, BY0 + 8, 18, 18, fill=("#F2C14E" if used else "#8FA4C4"), stroke="none", sw=0, rx=3)
    s.text(px(i), BY0 + 50, n, size=15, anchor="middle", weight=(700 if used else 400),
           color=("#FFFFFF" if used else "#9FB4D6"))
for i, n in enumerate(BOT):
    used = i in USED_BOT_IDX
    s.rect(px(i) - 9, BY1 - 26, 18, 18, fill=("#F2C14E" if used else "#8FA4C4"), stroke="none", sw=0, rx=3)
    s.text(px(i), BY1 - 36, n, size=15, anchor="middle", weight=(700 if used else 400),
           color=("#FFFFFF" if used else "#9FB4D6"))
s.text(915, 667, "Blue Pill · STM32F103C8T6", size=22, weight=800, anchor="middle", color="#FFFFFF")
# LED PC13
s.circle(px(18), 662, 8, "#66BB6A", stroke="#FFFFFF", sw=2)
s.text(px(18) - 16, 668, "LED", size=13, anchor="end", color="#FFFFFF", weight=700)
# SWD
for k, n in enumerate(["3.3", "DIO", "CLK", "GND"]):
    y = 612 + 30 * k
    s.rect(BX1 - 26, y - 8, 16, 16, fill=("#8FA4C4" if n == "3.3" else "#F2C14E"), stroke="none", sw=0, rx=3)
    s.text(BX1 - 32, y + 5, n, size=13, anchor="end", color="#FFFFFF", weight=700)

TOPY, BOTY = BY0, BY1

def tp(n):
    return px(TOP.index(n))

def bp(idx):
    return px(idx)

# ---------------- arriba: receptor ----------------
s.box(110, 150, 220, 74, "Radio FS-i6X", title_size=18)
s.text(220, 208, "PPM · CH5 SwA · CH6 SwC", size=13, anchor="middle", color=C["muted"])
s.box(380, 290, 210, 110, "Receptor FS-iA6B", title_size=18)
s.text(485, 342, "puerto PPM/CH1 · J9", size=13, anchor="middle", color=C["muted"])
for x, lab in [(405, "−"), (470, "+5V"), (570, "PPM")]:
    s.text(x, 390, lab, size=13, anchor="middle", weight=700)
s.path([(330, 187), (420, 187), (420, 290)], C["rf"], 3, dash="8 6", arrow="rf")
s.text(372, 178, "2.4 GHz", size=13, anchor="middle", color=C["rf"])
s.path([(570, 400), (570, TOPY)], C["sig"], 3.5, arrow="sig")
s.text(578, 520, "PA8", size=14, color=C["sig"], weight=700)
s.path([(405, 400), (405, 425)], C["gnd"], 2.5); s.gnd(405, 425)
s.path([(470, 400), (470, 440)], C["v5"], 2.5); s.flag(470, 452, "+5V", C["v5"], side="right", size=14)

# ---------------- arriba: CP2102 ----------------
s.box(610, 290, 200, 110, "CP2102 · J10", title_size=18)
s.text(710, 342, "USB → PC, 115200", size=13, anchor="middle", color=C["muted"])
for x, lab in [(630, "RXD"), (690, "TXD"), (765, "GND")]:
    s.text(x, 390, lab, size=13, anchor="middle", weight=700)
s.path([(tp("A9"), TOPY), (tp("A9"), 400)], C["uart"], 3.5, arrow="uart")
s.path([(tp("A10"), 400), (tp("A10"), TOPY)], C["uart"], 3.5, arrow="uart")
s.text(tp("A9") + 6, 520, "TX", size=13, color=C["uart"], weight=700)
s.text(tp("A10") + 6, 520, "RX", size=13, color=C["uart"], weight=700)
s.path([(765, 400), (765, 425)], C["gnd"], 2.5); s.gnd(765, 425)

# ---------------- arriba: servos ----------------
servos = [("B6", "J1", "misma señal", "sin 6 V", 470),
          ("B7", "J2", "misma señal", "sin 6 V", 440),
          ("B8", "J3", "misma señal", "sin 6 V", 410),
          ("B9", "J4 · Compuerta", "DS3225", "+6V (XL4015 #2)", 410)]
for k, (pin, t, mod, rail, lvl) in enumerate(servos):
    x0 = 850 + k * 164
    cx = x0 + 75
    s.box(x0, 150, 150, 150, t, title_size=17)
    s.text(cx, 202, mod, size=13, anchor="middle", color=C["muted"])
    s.text(cx, 236, rail, size=13, anchor="middle", color=C["v6"], weight=700)
    s.text(cx, 256, "y GND", size=13, anchor="middle", color=C["gnd"])
    s.text(cx, 290, "señal", size=12, anchor="middle", color=C["sig"])
    s.path([(tp(pin), TOPY), (tp(pin), lvl), (cx, lvl), (cx, 300)], C["sig"], 3.5, arrow="sig")
    s.text(tp(pin) + 6, 560, pin, size=13, color=C["sig"], weight=700)
s.text(850, 136, "PWM 50 Hz: compuerta 1000 µs cerrada, 2000 µs abierta (se calibra) · J4 va S + −", size=14, color=C["muted"])

# PB5 -> DRV_EN
s.path([(tp("B5"), TOPY), (tp("B5"), 545)], C["sig"], 3.5)
s.circle(tp("B5"), 545, 5, C["sig"])
s.flag(tp("B5") - 6, 545, "DRV_EN", C["sig"], side="left", size=14)
s.text(tp("B5") - 8, 520, "R3 10 kΩ a GND", size=12, anchor="end", color=C["muted"])

# 5V <- Mini560
s.box(1570, 330, 200, 110, "Mini560 · 5 V", color=C["v5"], title_size=18)
s.lines(1670, 382, ["IN ← VBAT (P7)", "C5 220 µF"], size=13, anchor="middle", color=C["muted"], gap=18)
s.path([(1670, 440), (1670, 500), (tp("5V"), 500), (tp("5V"), TOPY)], C["v5"], 3.5, arrow="v5")
s.flag(1670, 470, "+5V", C["v5"], side="right", size=14)
s.path([(tp("G"), TOPY), (tp("G"), 560)], C["gnd"], 2.5)
s.flag(tp("G"), 552, "GND", C["gnd"], side="right", size=14)

# ---------------- abajo: GND y 3.3 ----------------
s.path([(bp(0), BOTY), (bp(0), 752)], C["gnd"], 2.5); s.gnd(bp(0), 752)
s.path([(bp(2), BOTY), (bp(2), 760)], C["v33"], 2.5)
s.flag(bp(2), 772, "+3V3", C["v33"], side="left", size=14)

# microswitch (B10 -> idx 5)
MSX = 300
s.box(MSX, 900, 200, 110, "Microswitch · J11", title_size=16, dash="7 5", color=C["unused"])
s.lines(MSX + 100, 950, ["KW10 (sin montar)", "NO → PB10, COM → GND", "sin usar en robot_torneo.c"], size=12,
        anchor="middle", color=C["muted"], gap=17)
s.path([(480, 900), (480, 760), (bp(5), 760), (bp(5), BOTY)], C["sig"], 3, dash="8 6", arrow="sig")

# drivers
def driver(x0, title, sub, ent, motors, cable):
    s.box(x0, 900, 220, 170, title, title_size=17)
    s.text(x0 + 110, 948, sub, size=12, anchor="middle", color=C["muted"])
    for ex, lab in ent:
        s.text(ex, 922 if False else 968, lab, size=12, anchor="middle", color=C["sig"], weight=700)
    s.lines(x0 + 110, 992, ["R_EN + L_EN ← DRV_EN", "VCC ← +3V3 · GND", "R_IS, L_IS libres"], size=12,
            anchor="middle", gap=17)
    s.text(x0 + 110, 1058, f"B+ / B− ← VBAT ({cable})", size=12, anchor="middle", color=C["vbat"], weight=700)
    # motores
    s.path([(x0 + 80, 1070), (x0 + 80, 1130)], C["vbat"], 3.5, arrow="vbat")
    s.path([(x0 + 140, 1070), (x0 + 140, 1130)], C["gnd"], 3.5, arrow="gnd")
    s.text(x0 + 150, 1104, "M+ / M−", size=12, color=C["muted"])
    s.box(x0, 1130, 220, 64, motors[0], title_size=17)
    s.text(x0 + 110, 1182, motors[1], size=12, anchor="middle", color=C["muted"])

driver(520, "BTS7960 izq. · J7", "header 2 × 4 (IBT-2)", [(560, "adelante"), (620, "atrás")],
       ("M1 ∥ M2", "delantero y trasero izq."), "P5")
driver(760, "BTS7960 der. · J6", "header 2 × 4 (IBT-2)", [(800, "atrás"), (860, "adelante")],
       ("M3 ∥ M4", "delantero y trasero der."), "P6")
# PB1 -> adelante izq, PB0 -> atras izq
s.path([(bp(6), BOTY), (bp(6), 780), (560, 780), (560, 900)], C["sig"], 3.5, arrow="sig")
s.path([(bp(7), BOTY), (bp(7), 800), (620, 800), (620, 900)], C["sig"], 3.5, arrow="sig")
# A7 -> atras der, A6 -> adelante der
s.path([(bp(8), BOTY), (bp(8), 820), (800, 820), (800, 900)], C["sig"], 3.5, arrow="sig")
s.path([(bp(9), BOTY), (bp(9), 840), (860, 840), (860, 900)], C["sig"], 3.5, arrow="sig")
for idx, lab in [(6, "PB1"), (7, "PB0"), (8, "PA7"), (9, "PA6")]:
    pass
s.text(700, 880, "PWM 20 kHz (TIM3)", size=13, anchor="middle", color=C["sig"], weight=700)

# HC-05 (A3 idx 12, A2 idx 13)
s.box(1000, 900, 190, 120, "HC-05 · J8", title_size=17, dash="7 5", color=C["unused"])
s.text(1030, 968, "TXD", size=12, anchor="middle", color=C["uart"], weight=700)
s.text(1090, 968, "RXD", size=12, anchor="middle", color=C["uart"], weight=700)
s.lines(1095, 990, ["VCC ← +5V · GND", "sin usar en robot_torneo.c"], size=12, anchor="middle",
        color=C["muted"], gap=17)
s.path([(1030, 900), (1030, 760), (bp(12), 760), (bp(12), BOTY)], C["uart"], 3, dash="8 6", arrow="uart")
s.path([(bp(13), BOTY), (bp(13), 780), (1090, 780), (1090, 900)], C["uart"], 3, dash="8 6", arrow="uart")
s.text(bp(12) + 4, 752, "", size=12)

# divisor (A1 idx 14)
s.box(1220, 900, 210, 120, "Divisor de batería", title_size=16, dash="7 5", color=C["unused"])
s.lines(1325, 950, ["VBAT — 47 kΩ — PA1", "PA1 — 10 kΩ ∥ 100 nF — GND", "sin usar en robot_torneo.c"],
        size=12, anchor="middle", color=C["muted"], gap=17)
s.path([(1260, 900), (1260, 770), (bp(14), 770), (bp(14), BOTY)], C["sig"], 3, dash="8 6", arrow="sig")

# ST-Link
s.box(1615, 590, 175, 140, "ST-Link V2", title_size=18)
s.lines(1702, 640, ["SWD → Keil", "DIO, CLK, GND", "(3.3 V sin conectar", "con batería)"], size=12,
        anchor="middle", color=C["muted"], gap=17)
for k in range(1, 4):
    y = 612 + 30 * k
    s.path([(1615, y), (BX1 - 8, y)], C["uart"], 3, arrow="uart")

# ---------------- leyenda / notas ----------------
NX, NY = 1460, 1050
s.rect(NX, NY, 320, 160, fill=C["panel"], stroke="#D5DBE1", sw=1.5, rx=10)
s.text(NX + 16, NY + 28, "Notas", size=16, weight=800)
s.lines(NX + 16, NY + 52, ["Pin amarillo = usado.",
                           "Línea punteada = cableado que el",
                           "programa actual todavía no usa.",
                           "RPWM/LPWM de cada driver quedaron",
                           "cruzados al soldar: el sentido lo",
                           "define robot_torneo.c (adelante/atrás)."], size=13, gap=18)

s.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", "03_conexiones_torneo.svg"))
