import os
from svglib import SVG, C
from xml.sax.saxutils import escape

W, H = 1720, 1585
s = SVG(W, H)

s.text(30, 52, "Robot bandera · diagrama de flujo de robot_rc.c", size=32, weight=800)
s.text(30, 86, "Lazo principal (cada 20 ms) y las dos interrupciones que lo alimentan", size=19, color=C["muted"])

LINE = C["ink"]

def proc(cx, y, w, rows, title=None, fill="#FFFFFF", stroke=None, size=15):
    stroke = stroke or C["sig"]
    n = len(rows) + (1 if title else 0)
    h = 22 + n * int(size * 1.4)
    s.rect(cx - w / 2, y, w, h, fill=fill, stroke=stroke, sw=2.5, rx=8)
    ty = y + 8 + int(size * 1.15)
    if title:
        s.text(cx, ty, title, size=size + 1, anchor="middle", weight=700)
        ty += int(size * 1.4)
    for r in rows:
        s.text(cx, ty, r, size=size, anchor="middle")
        ty += int(size * 1.4)
    return y + h

def pill(cx, y, w, label, fill="#E8F0FE"):
    s.rect(cx - w / 2, y, w, 48, fill=fill, stroke=C["sig"], sw=2.5, rx=24)
    s.text(cx, y + 31, label, size=16, anchor="middle", weight=700)
    return y + 48

def diamond(cx, cy, hw, hh, rows, size=15):
    pts = [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)]
    d = "M " + " L ".join(f"{x},{y}" for x, y in pts) + " Z"
    s.items.append(f'<path d="{d}" fill="#FFF8E1" stroke="#F59E0B" stroke-width="2.5"/>')
    y0 = cy - (len(rows) - 1) * size * 0.65 + size * 0.35
    for i, r in enumerate(rows):
        s.text(cx, y0 + i * size * 1.3, r, size=size, anchor="middle", weight=600)

def arrow(pts, label=None, lpos=None, col=None):
    s.path(pts, col or LINE, 2.5, arrow="ink")
    if label:
        x, y = lpos
        s.text(x, y, label, size=14, weight=700, color="#B45309")

def seg(pts, col=None):
    s.path(pts, col or LINE, 2.5)

AX = 440   # eje del lazo principal

# ---------------- columna principal ----------------
y = pill(AX, 120, 220, "Inicio (reset)")
arrow([(AX, y), (AX, 150 + 50)])
y = proc(AX, 200, 470, ["Leer relojes (RCC) · SysTick a 1 ms",
                        "PB5 = 0 (drivers apagados desde el arranque)",
                        "TIM3: PWM 20 kHz, los 4 canales en 0",
                        "TIM4: 50 Hz con 1 µs de resolución, servos en 1500 µs",
                        "TIM1 CH1: captura en PA8 con interrupción",
                        "USART1 TX 115200 · LED PC13"], title="Configuración")
seg([(AX, y), (AX, 395)])
# diamante 20 ms
D1 = 450
arrow([(AX, 395), (AX, D1 - 50)])
diamond(AX, D1, 150, 50, ["¿Pasaron 20 ms?"])
# No -> izquierda
s.rect(40, D1 - 32, 170, 64, fill="#FFFFFF", stroke=C["uart"], sw=2.5, rx=8)
s.lines(125, D1 - 6, ["Enviar 1 byte de", "telemetría pendiente"], size=14, anchor="middle", gap=20)
arrow([(AX - 150, D1), (210, D1)], "No", (232, D1 - 8))
seg([(125, D1 - 32), (125, 395), (AX, 395)])
s.circle(AX, 395, 5, LINE)

# copiar trama
arrow([(AX, D1 + 50), (AX, 535)], "Sí", (AX + 8, D1 + 72))
y = proc(AX, 535, 470, ["Copiar la última trama PPM (interrupciones apagadas)",
                        "radio OK = trama de ≤ 100 ms con ≥ 4 canales"])
# diamante centro
D2 = y + 80
arrow([(AX, y), (AX, D2 - 55)])
diamond(AX, D2, 185, 55, ["¿Radio OK y centro", "de sticks sin medir?"])
s.rect(720, D2 - 38, 290, 76, fill="#FFFFFF", stroke=C["sig"], sw=2.5, rx=8)
s.lines(865, D2 - 12, ["Sumar CH1, CH2, CH4; con 25", "tramas (≈ 0.5 s) fijar el centro", "(LED fijo: no tocar los sticks)"],
        size=13, anchor="middle", gap=19)
arrow([(AX + 185, D2), (720, D2)], "Sí", (AX + 200, D2 - 8))
M2 = D2 + 85
seg([(865, D2 + 38), (865, M2), (AX, M2)])
s.circle(AX, M2, 5, LINE)
seg([(AX, D2 + 55), (AX, M2)])
s.text(AX + 8, D2 + 76, "No", size=14, weight=700, color="#B45309")

# diamante listo
D3 = M2 + 75
arrow([(AX, M2), (AX, D3 - 50)])
diamond(AX, D3, 170, 50, ["¿Listo? (radio OK y", "centro ya medido)"])
s.rect(720, D3 - 38, 290, 76, fill="#FFF5F5", stroke=C["vbat"], sw=2.5, rx=8)
s.lines(865, D3 - 12, ["Desarmar: PB5 = 0,", "motores en 0", "(los servos se quedan quietos)"], size=13,
        anchor="middle", gap=19)
arrow([(AX + 170, D3), (720, D3)], "No", (AX + 185, D3 - 8))
BUS = 1050
seg([(1010, D3), (BUS, D3)])

# modo y sticks
arrow([(AX, D3 + 50), (AX, D3 + 85)], "Sí", (AX + 8, D3 + 72))
y = proc(AX, D3 + 85, 470, ["Modo con CH5: < 1400 µs MANEJAR, > 1600 µs BRAZO",
                            "Sticks → −1000…+1000 con zona muerta de ±60 µs"])
arrow([(AX, y), (AX, y + 30)])
y = proc(AX, y + 30, 470, ["codo ← CH4 (siempre)",
                           "en BRAZO: hombro ← CH2, pinza ← CH1",
                           "rampa ← posición del acelerador CH3",
                           "limitar a su rango y escribir TIM4"], title="Servos (por velocidad)")
D4 = y + 75
arrow([(AX, y), (AX, D4 - 45)])
diamond(AX, D4, 150, 45, ["¿Modo MANEJAR?"])
s.rect(720, D4 - 32, 290, 64, fill="#FFF5F5", stroke=C["vbat"], sw=2.5, rx=8)
s.lines(865, D4 - 6, ["Desarmar: PB5 = 0,", "motores en 0"], size=13, anchor="middle", gap=19)
arrow([(AX + 150, D4), (720, D4)], "No (BRAZO)", (AX + 160, D4 - 8))
seg([(1010, D4), (BUS, D4)])

arrow([(AX, D4 + 45), (AX, D4 + 80)], "Sí", (AX + 8, D4 + 66))
y = proc(AX, D4 + 80, 470, ["izq = avance + giro, der = avance − giro",
                            "escalar al tope de 70 % de duty",
                            "armar tras 0.5 s con el stick derecho en neutro",
                            "rampa de 200 %/s · PB5 = armado · escribir TIM3"], title="Motores")
arrow([(AX, y), (AX, y + 35)])
LY = y + 35
y = proc(AX, LY, 470, ["LED según el estado · telemetría por USART1 cada 100 ms"])
# bus de la derecha hacia el LED
seg([(BUS, D3), (BUS, LY + 18)])
arrow([(BUS, LY + 18), (AX + 235, LY + 18)])
# regreso al inicio del lazo
seg([(AX, y), (AX, y + 30), (20, y + 30), (20, 395), (125, 395)])
s.text(30, y + 22, "regresa al lazo", size=13, color=C["muted"], italic=True)

# ---------------- interrupciones ----------------
IX = 1330
s.rect(1090, 110, 610, 1000, fill=C["panel"], stroke="#D5DBE1", sw=1.5, rx=14)
s.text(1110, 145, "Interrupciones", size=20, weight=800)
y = pill(IX, 170, 360, "TIM1 CH1 · flanco de subida en PA8")
arrow([(IX, y), (IX, y + 30)])
y = proc(IX, y + 30, 380, ["Δ = captura actual − captura anterior (µs)"])
E1 = y + 70
arrow([(IX, y), (IX, E1 - 45)])
diamond(IX, E1, 105, 45, ["¿Δ > 3 ms?"])
s.rect(1470, E1 - 46, 215, 92, fill="#FFFFFF", stroke=C["sig"], sw=2.5, rx=8)
s.lines(1577, E1 - 20, ["Sincronía: si hubo ≥ 4", "canales, publicar la", "trama y su hora"], size=13,
        anchor="middle", gap=19)
arrow([(IX + 105, E1), (1470, E1)], "Sí", (IX + 118, E1 - 10))

E2 = E1 + 140
arrow([(IX, E1 + 45), (IX, E2 - 50)], "No", (IX + 8, E1 + 68))
diamond(IX, E2, 140, 50, ["¿850 ≤ Δ ≤ 2150 µs?"])
s.rect(1505, E2 - 40, 180, 80, fill="#FFF5F5", stroke=C["vbat"], sw=2.5, rx=8)
s.lines(1595, E2 - 14, ["Ruido: tirar la", "trama y esperar", "otra sincronía"], size=13,
        anchor="middle", gap=19)
arrow([(IX + 140, E2), (1505, E2)], "No", (IX + 150, E2 - 10))
arrow([(IX, E2 + 50), (IX, E2 + 85)], "Sí", (IX + 8, E2 + 72))
y = proc(IX, E2 + 85, 300, ["Guardar como el siguiente canal"])
END = y + 40
arrow([(IX, y), (IX, END)])
pill(IX, END, 220, "Regresar", fill="#FFFFFF")
seg([(1577, E1 + 46), (1577, E1 + 70), (1690, E1 + 70), (1690, END + 24)])
seg([(1595, E2 + 40), (1595, E2 + 60), (1690, E2 + 60)])
arrow([(1690, END + 24), (IX + 110, END + 24)])

y = pill(IX, END + 110, 360, "SysTick · cada 1 ms")
arrow([(IX, y), (IX, y + 30)])
y = proc(IX, y + 30, 300, ["ms = ms + 1"])

s.rect(1110, y + 40, 570, 110, fill="#FFFFFF", stroke="#D5DBE1", sw=1.5, rx=10)
s.lines(1130, y + 70, ["Las interrupciones solo guardan la trama y el tiempo.",
                       "El lazo principal copia la trama con las interrupciones",
                       "apagadas, así nunca lee una trama a medias.",
                       "Sin trama en 100 ms = sin radio → motores apagados."], size=14, gap=22)

s.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", "04_flujo_programa.svg"))
