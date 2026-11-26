import os
from svglib import SVG, C

W, H = 1700, 1060
s = SVG(W, H)

s.text(30, 52, "Robot bandera · distribución de potencia", size=32, weight=800)
s.text(30, 86, "De la batería a cada módulo. Rojo = VBAT (14.8 V), negro = GND; cada cable con su nombre del arnés.",
       size=19, color=C["muted"])

def pair(x1, x2, y, label=None, sub=None, gap=7, arrow=True):
    """Cable de dos hilos: + arriba (rojo) y - abajo (negro)."""
    s.path([(x1, y - gap), (x2, y - gap)], C["vbat"], 3.5, arrow=("vbat" if arrow else None))
    s.path([(x1, y + gap), (x2, y + gap)], C["gnd"], 3.5, arrow=("gnd" if arrow else None))
    if label:
        s.text((x1 + x2) / 2, y - gap - 10, label, size=15, anchor="middle", weight=700)
    if sub:
        s.text((x1 + x2) / 2, y + gap + 22, sub, size=12, anchor="middle", color=C["muted"])

def rail(x1, x2, y, col, label=None, sub=None, sw=3.5):
    key = [k for k, v in C.items() if v == col][0]
    s.path([(x1, y), (x2, y)], col, sw, arrow=key)
    if label:
        s.text((x1 + x2) / 2, y - 10, label, size=15, anchor="middle", weight=700, color=col)
    if sub:
        s.text((x1 + x2) / 2, y + 22, sub, size=12, anchor="middle", color=C["muted"])

# ---------------- bateria y cadena de entrada ----------------
s.box(30, 400, 200, 230, "Batería LiPo 4S", color=C["vbat"], title_size=19)
s.lines(130, 470, ["Tattu 5200 mAh", "35C · XT60", "14.8 V nominal", "16.8 V llena"], size=15,
        anchor="middle", color=C["muted"])
s.text(222, 456, "+", size=22, weight=800, anchor="end", color=C["vbat"])
s.text(222, 590, "−", size=22, weight=800, anchor="end", color=C["gnd"])

s.box(290, 410, 150, 80, "Fusible F1", color=C["vbat"], title_size=17)
s.text(365, 470, "ATC 30 A", size=15, anchor="middle", color=C["muted"])
s.box(500, 410, 160, 80, "Llave", color=C["vbat"], title_size=17)
s.text(580, 470, "XT60 + puente K0", size=14, anchor="middle", color=C["muted"])

rail(230, 290, 450, C["vbat"], "P1", "6 cm")
rail(440, 500, 450, C["vbat"], "P3")
rail(660, 820, 450, C["vbat"], "P4", "14 AWG rojo, 30 cm")
s.path([(230, 585), (820, 585)], C["gnd"], 3.5, arrow="gnd")
s.text(525, 575, "P2 · 14 AWG negro, 30 cm (sin fusible ni llave)", size=15, anchor="middle", weight=700)

s.text(365, 395, "5 A en pruebas de banco", size=13, anchor="middle", color=C["muted"], italic=True)
s.text(580, 520, "quitar el puente = apagado", size=13, anchor="middle", color=C["muted"], italic=True)

# ---------------- PD ----------------
s.rect(820, 130, 110, 900, fill="#FFF5F5", stroke=C["vbat"], sw=2.5, rx=12)
s.text(875, 165, "PD", size=22, weight=800, anchor="middle")
s.lines(875, 192, ["placa de", "distribución"], size=13, anchor="middle", color=C["muted"], gap=16)
s.path([(855, 230), (855, 1000)], C["vbat"], 7)
s.path([(895, 230), (895, 1000)], C["gnd"], 7)
s.text(855, 1022, "VBAT", size=12, anchor="middle", color=C["vbat"], weight=700)
s.text(895, 1022, "GND", size=12, anchor="middle", color=C["gnd"], weight=700)
s.text(875, 640, "C1", size=14, anchor="middle", weight=700)

# ---------------- ramas ----------------
BX, BW = 1045, 230        # caja intermedia
LX, LW = 1390, 290        # carga final

rows = {
    "izq": 200, "der": 350, "logica": 540, "brazo": 780, "rampa": 940,
}

# Drivers
for key, nom, cable, sub_c, mot, mot_sub in [
        ("izq", "BTS7960 izquierdo", "P5", "14 AWG, 15 cm", "M1 ∥ M2", "delantero y trasero izq."),
        ("der", "BTS7960 derecho", "P6", "14 AWG, 20 cm", "M3 ∥ M4", "delantero y trasero der.")]:
    y = rows[key]
    pair(930, BX, y, cable, sub_c)
    s.box(BX, y - 55, BW, 110, nom, title_size=18)
    s.lines(BX + BW / 2, y + 2, ["B+ / B− · 100 µF", "M+ / M− · 100 nF"], size=14, anchor="middle",
            color=C["muted"], gap=20)
    pair(BX + BW, LX, y, "M+ / M−", "PWM 20 kHz")
    s.box(LX, y - 45, LW, 90, mot, title_size=18)
    s.lines(LX + LW / 2, y + 12, ["2 motores en paralelo", "Pololu 37D 30:1, 12 V"], size=14,
            anchor="middle", color=C["muted"], gap=19)

# Placa logica (P7)
y = rows["logica"]
s.rect(BX - 40, y - 110, 675, 225, fill="#FFFAF3", stroke=C["v5"], sw=2, rx=14, dash="9 6")
s.text(BX - 26, y - 86, "Placa lógica (perforada)", size=16, weight=800, color=C["v5"])
pair(930, BX - 25, y - 30, "P7", None, arrow=False)
s.path([(BX - 25, y - 37), (BX, y - 37)], C["vbat"], 3.5, arrow="vbat")
s.path([(BX - 25, y - 23), (BX, y - 23)], C["gnd"], 3.5, arrow="gnd")
s.box(BX, y - 72, BW, 92, "Mini560", color=C["v5"], title_size=18)
s.lines(BX + BW / 2, y - 18, ["regulador 5 V (5.13 V)", "C5 220 µF"], size=14, anchor="middle",
        color=C["muted"], gap=19)
rail(BX + BW, LX, y - 40, C["v5"], "+5 V")
s.box(LX, y - 82, LW, 115, "Cargas de 5 V", color=C["v5"], title_size=18)
s.lines(LX + LW / 2, y - 26, ["Blue Pill (5V) → 3.3 V interno", "→ VCC lógico de los BTS7960",
                              "Receptor FS-iA6B · HC-05"], size=14, anchor="middle", gap=20)
# divisor
s.path([(BX - 25, y + 69), (BX, y + 69)], C["vbat"], 3, arrow="vbat")
s.box(BX, y + 38, BW, 62, "Divisor 47 k / 10 k", title_size=15)
s.text(BX + BW / 2, y + 88, "VBAT ÷ 5.7 + 100 nF", size=13, anchor="middle", color=C["muted"])
rail(BX + BW, LX, y + 69, C["sig"], "≤ 2.95 V")
s.box(LX, y + 44, LW, 50, "PA1 (ADC) · sin usar", title_size=15, color=C["unused"], dash="7 5")
s.path([(BX - 25, y - 37), (BX - 25, y + 69)], C["vbat"], 3)
s.circle(BX - 25, y - 37, 5, C["vbat"])

# Servos brazo (P8 -> XL4015 #1 -> P10)
for key, nom, cin, cin_sub, cout, cout_sub, carga, carga_rows in [
        ("brazo", "XL4015 #1", "P8", "20 AWG, 10 cm", "P10", "cinta amarilla",
         "Servos del brazo", ["J1 hombro · 1501MG", "J2 codo · MG996R", "J3 pinza · MG90S"]),
        ("rampa", "XL4015 #2", "P9", "20 AWG, 20 cm", "P11", "cinta morada",
         "Servo de la rampa", ["J4 · DS3225"])]:
    y = rows[key]
    pair(930, BX, y, cin, cin_sub)
    s.box(BX, y - 50, BW, 100, nom, color=C["v6"], title_size=18)
    s.lines(BX + BW / 2, y + 4, ["ajustado a 6.03 V", "1000 µF a la salida"], size=14,
            anchor="middle", color=C["muted"], gap=20)
    rail(BX + BW, LX, y, C["v6"], f"+6 V ({cout})", cout_sub)
    hh = 40 + 24 * len(carga_rows) + 14
    s.box(LX, y - hh / 2, LW, hh, carga, color=C["v6"], title_size=18)
    s.lines(LX + LW / 2, y - hh / 2 + 58, carga_rows, size=14, anchor="middle", gap=22)

# nota
s.rect(30, 700, 740, 330, fill=C["panel"], stroke="#D5DBE1", sw=1.5, rx=12)
s.text(50, 735, "Notas", size=19, weight=800)
notas = [
    (0, "• Tierra común: todos los GND se juntan en la PD y en la placa lógica."),
    (0, "• El fusible va junto al conector de la batería: protege todo el arnés."),
    (0, "• Los drivers toman VBAT directo; el duty máximo (70 %) limita"),
    (1, "el promedio de los motores a ≈ 12 V (batería llena)."),
    (0, "• Servos con fuente propia (XL4015) para que sus picos de corriente"),
    (1, "no tiren el 5 V de la Blue Pill."),
    (0, "• El ST-Link y el CP2102 se conectan sin su pin de 3.3 V / 5 V"),
    (1, "cuando la batería está puesta (solo datos y GND)."),
    (0, "• Cables de potencia en 14 AWG; derivaciones en 20 AWG."),
]
for k, (ind, t) in enumerate(notas):
    s.text(50 + ind * 16, 770 + k * 28, t, size=16)

s.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", "02_potencia.svg"))
