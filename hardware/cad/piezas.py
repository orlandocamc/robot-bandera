"""
Piezas del robot bandera para el torneo (26-nov-2026; v5 del 27-nov), en PETG.
Marco del robot: X adelante, Y izquierda, Z arriba, mm. x = 0 en el travesano central,
z = 0 en el piso. Datos de robot-bandera/medidas_reales.md y electronica_v05.md.

Piezas:
  corral     U al frente + soporte del DS3225 (lado derecho) + poste del pivote (izquierdo)
  anclaje    L que amarra el corral a la cubierta y al travesano delantero
  compuerta  marco que gira en (X_PIV, Z_PIV): colgado = cerrada, hacia arriba = abierta
  tapa       cubre la electronica de la cubierta
"""
import math
import numpy as np
import manifold3d as m3
import trimesh

# ---------------------------------------------------------------- robot (referencia)
Z_PERFIL0, Z_PERFIL1 = 63.45, 83.45
Z_CUB = 86.45                 # cara superior de la cubierta (peor caso, 3 mm)
X_FRENTE = 120.0              # cara delantera del marco (travesano y largueros)
RUEDA_R, RUEDA_X, RUEDA_Y0, RUEDA_Y1 = 33.95, 86.0, 107.5, 134.5

# ---------------------------------------------------------------- parametros del corral
T = 5.0                       # espesor de paredes y respaldo
YI = 65.0                     # cara interior de las paredes (|y|): 130 por dentro
YO = YI + T                   # 70: cara exterior (alineada con los largueros)
Z0 = 10.0                     # despeje al piso
Z_PARED = 72.0                # alto de las paredes
X_BOCA = 228.0                # punta de las paredes (tope de la compuerta)
X_PIV, Z_PIV = 234.5, 95.0    # eje de la compuerta (paralelo a Y); barras a 0.5 de la boca
X_RESP0, X_RESP1 = X_FRENTE, X_FRENTE + T     # respaldo 120..125

# anclaje
T_ANC = 4.0
X_ANC1 = X_RESP1 + T_ANC      # 129: cara que empuja el cubo
Y_ANC = YI - 1.0              # 64
X_ANC0 = 96.0
ANC_TOP = Z_CUB + T_ANC       # 90.45
TORN_CUB = [(110.0, -31.0), (110.0, -4.0), (110.0, 35.0)]   # tuercas T del travesano delantero (arriba)
TORN_FRENTE = [(-22.0, 73.45), (22.0, 73.45)]               # (y, z) tuercas T en la ranura delantera
TORN_ABAJO = [(-40.0, 30.0), (40.0, 30.0)]                  # (y, z) M3 + tuerca, anclaje-respaldo

# compuerta
Y_BRAZO0, Y_BRAZO1 = YO + 1.0, YO + 9.0    # 71..79 brazos de 8 mm, por fuera de las paredes
X_COMP0, X_COMP1 = X_PIV - 6.0, X_PIV + 6.0  # 226..238 (brazos y barras, 12 de grueso)
Z_BARRA_BAJA = (12.0, 26.0)
Z_BARRA_MEDIA = (48.0, 58.0)

# DS3225 (medidas_reales.md)
SV_A, SV_B, SV_C = 40.20, 20.18, 40.48     # largo, ancho, alto
SV_D = 54.28                               # largo con orejas
SV_OREJA = (27.75, 31.12)                  # base -> caras de la oreja
SV_G, SV_H = 48.5, 9.74                    # barrenos de orejas
SV_EJE_EXT = 9.4                           # eje -> extremo del cuerpo
SV_HORN_TOP = 48.55                        # base -> cara superior del horn
Y_HORN = -Y_BRAZO1                         # -79: cara del horn = fondo del bolsillo del brazo derecho
Y_BOLSILLO = Y_HORN - 2.0                  # -81: cara exterior del brazo derecho (bolsillo de 2 mm)
Y_SV_BASE = Y_HORN - SV_HORN_TOP           # -125.55
Y_OREJA0, Y_OREJA1 = Y_SV_BASE + SV_OREJA[0], Y_SV_BASE + SV_OREJA[1]  # -97.8, -94.43
Z_SV1 = Z_PIV + SV_EJE_EXT                 # 104.4 extremo de arriba del cuerpo
Z_SV0 = Z_SV1 - SV_A                       # 64.2
Z_SV_C = (Z_SV0 + Z_SV1) / 2.0
T_PLACA = 6.0
Y_PLACA0, Y_PLACA1 = Y_OREJA1, Y_OREJA1 + T_PLACA   # -94.43 .. -88.43

SEG = 48


# ---------------------------------------------------------------- utilidades
def caja(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cil_y(xc, zc, r, y0, y1, seg=SEG):
    """Cilindro con eje paralelo a Y."""
    c = m3.Manifold.cylinder(y1 - y0, r, r, seg)          # eje Z, z de 0 a h
    c = c.rotate([-90.0, 0.0, 0.0])                        # Z -> +Y
    return c.translate([xc, y0, zc])


def cil_x(yc, zc, r, x0, x1, seg=SEG):
    c = m3.Manifold.cylinder(x1 - x0, r, r, seg)
    c = c.rotate([0.0, 90.0, 0.0])                         # Z -> +X
    return c.translate([x0, yc, zc])


def cil_z(xc, yc, r, z0, z1, seg=SEG):
    return m3.Manifold.cylinder(z1 - z0, r, r, seg).translate([xc, yc, z0])


def prisma_xz(pts, y0, y1):
    """Poligono en el plano XZ (lista de (x, z)) extruido de y0 a y1."""
    cs = m3.CrossSection([[(float(x), float(z)) for x, z in pts]])
    p = m3.Manifold.extrude(cs, y1 - y0)                    # (x, z, t)
    p = p.rotate([90.0, 0.0, 0.0])                          # -> (x, -t, z)
    return p.translate([0.0, y1, 0.0])


def prisma_xy(pts, z0, z1):
    cs = m3.CrossSection([[(float(x), float(y)) for x, y in pts]])
    return m3.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def a_trimesh(man):
    mesh = man.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    f = np.asarray(mesh.tri_verts)
    return trimesh.Trimesh(vertices=v, faces=f, process=True)


def caja_bb(man):
    b = man.bounding_box()
    return [round(x, 2) for x in b]


# ---------------------------------------------------------------- corral
def corral():
    # respaldo
    s = caja(X_RESP0, X_RESP1, -YO, YO, Z0, Z_CUB)
    # paredes
    for sg in (+1, -1):
        y0, y1 = (YI, YO) if sg > 0 else (-YO, -YI)
        s += caja(X_RESP1, X_BOCA, y0, y1, Z0, Z_PARED)
    # chaflan de 10 x 45 grados en la arista interior de cada boca (embudo)
    for sg in (+1, -1):
        yi = sg * YI
        pts = [(X_BOCA - 10.0, yi), (X_BOCA + 1.0, yi - sg * 11.0), (X_BOCA + 1.0, yi + sg * 1.0),
               (X_BOCA - 10.0, yi + sg * 1.0)]
        if sg < 0:
            pts = pts[::-1]
        s -= prisma_xy(pts, Z0 - 1.0, Z_PARED + 1.0)
    # postes: suben la pared hasta el eje, con el borde de atras a 45 grados (se imprime parado
    # sobre el respaldo, con +X hacia arriba)
    z_top_izq = Z_PIV + 10.0
    z_top_der = Z_SV0 + SV_A + 14.0      # el soporte del servo llega mas alto
    for sg, ztop in ((+1, z_top_izq), (-1, z_top_der)):
        y0, y1 = (YI, YO) if sg > 0 else (-YO, -YI)
        xa = X_BOCA + 16.0               # 244
        x_inicio = xa - (ztop - Z_PARED) - 16.0
        pts = [(x_inicio, Z_PARED - 0.01), (xa, Z_PARED - 0.01), (xa, ztop), (x_inicio + (ztop - Z_PARED), ztop)]
        s += prisma_xz(pts, y0, y1)
    # barreno del pivote izquierdo (M3 pasado)
    s -= cil_y(X_PIV, Z_PIV, 1.7, YI - 1.0, YO + 1.0)

    # ---- soporte del DS3225 (lado derecho, por fuera) ----
    xw0, xw1 = X_PIV - SV_B / 2 - 0.3, X_PIV + SV_B / 2 + 0.3
    zw0, zw1 = Z_SV0 - 0.3, Z_SV1 + 0.3
    z_p0, z_p1 = Z_SV_C - SV_G / 2 - 8.0, Z_SV_C + SV_G / 2 + 8.0
    placa = caja(214.0, X_PIV + 18.0, Y_PLACA0, Y_PLACA1, z_p0, z_p1)
    puente = caja(196.0, 221.0, Y_PLACA0, -YO + 0.01, z_p0, z_p1)   # 221: traslapa la placa (antes quedaba suelta)
    sop = placa + puente
    # chaflan de impresion: nada por debajo de la recta x = 196 + (-YO - y) (45 grados)
    corte = prisma_xy([(150.0, -YO - 60.0), (196.0 + 60.0, -YO - 60.0), (196.0, -YO), (150.0, -YO)],
                      z_p0 - 1.0, z_p1 + 1.0)
    sop -= corte
    # el puente empieza donde ya hay poste detras (borde a 45 grados x = z + 109.6): asi no arranca
    # en el aire al imprimir el corral parado sobre el respaldo
    sop -= prisma_xz([(150.0, 40.4), (259.6, 150.0), (150.0, 150.0)], Y_PLACA0 - 1.0, -YO + 0.01)
    # ventana del cuerpo y barrenos de las orejas (piloto 2.8 para autorroscante M3)
    # ventana abierta hacia arriba (+X): sin puente de 41 mm que imprimir en el aire
    sop -= caja(xw0, X_PIV + 18.0 + 1.0, Y_PLACA0 - 1.0, Y_PLACA1 + 1.0, zw0, zw1)
    for dz in (-SV_G / 2, SV_G / 2):
        for dx in (-SV_H / 2, SV_H / 2):
            sop -= cil_y(X_PIV + dx, Z_SV_C + dz, 1.4, Y_PLACA0 - 1.0, Y_PLACA1 + 1.0)
    s += sop

    # barrenos al travesano (M3 a tuercas T) y abajo (M3 + tuerca)
    for y, z in TORN_FRENTE + TORN_ABAJO:
        s -= cil_x(y, z, 1.7, X_RESP0 - 1.0, X_RESP1 + 1.0)
    return s


# ---------------------------------------------------------------- anclaje (L)
def anclaje():
    h = caja(X_ANC0, X_ANC1, -Y_ANC, Y_ANC, Z_CUB, ANC_TOP)        # pata sobre la cubierta
    v = caja(X_RESP1, X_ANC1, -Y_ANC, Y_ANC, Z0, ANC_TOP)         # pata que empuja el cubo
    s = h + v
    for x, y in TORN_CUB:
        s -= cil_z(x, y, 1.7, Z_CUB - 1.0, ANC_TOP + 1.0)
    for y, z in TORN_FRENTE + TORN_ABAJO:
        s -= cil_x(y, z, 1.7, X_RESP1 - 1.0, X_ANC1 + 1.0)
    # ventanas para aligerar la pata vertical (entre barrenos)
    for yc in (-46.0, 0.0, 46.0):
        s -= caja(X_RESP1 - 1.0, X_ANC1 + 1.0, yc - 10.0, yc + 10.0, 40.0, 60.0)
    return s


# ---------------------------------------------------------------- compuerta
def compuerta(theta_deg=0.0):
    """theta = 0: colgada (cerrada). theta > 0 gira hacia adelante y arriba."""
    r_boss = 11.0
    s = None
    for sg in (+1, -1):
        # el brazo derecho (lado del servo) es 2 mm mas grueso hacia afuera: ahi va el bolsillo del horn
        y0, y1 = (Y_BRAZO0, Y_BRAZO1) if sg > 0 else (Y_BOLSILLO, -Y_BRAZO0)
        brazo = caja(X_COMP0, X_COMP1, y0, y1, Z_BARRA_BAJA[0], Z_PIV)
        brazo += cil_y(X_PIV, Z_PIV, r_boss, y0, y1)
        s = brazo if s is None else s + brazo
    for z0, z1 in (Z_BARRA_BAJA, Z_BARRA_MEDIA):
        s += caja(X_COMP0, X_COMP1, -Y_BRAZO1, Y_BRAZO1, z0, z1)
    # pivote izquierdo: barreno M3 pasado
    s -= cil_y(X_PIV, Z_PIV, 1.7, Y_BRAZO0 - 1.0, Y_BRAZO1 + 1.0)
    # lado del servo: bolsillo de 2 mm con la forma del horn de aluminio 25T (cubo de 14, brazo de
    # 7.8 hasta 24.37 mm): el horn entra encajado y su cara apoya plana en el fondo (y = Y_HORN).
    # Barreno central de 7 para la cabeza del tornillo del horn.
    bols = cil_y(X_PIV, Z_PIV, 7.25, Y_BOLSILLO - 1.0, Y_HORN)
    bols += caja(X_PIV - 4.15, X_PIV + 4.15, Y_BOLSILLO - 1.0, Y_HORN, Z_PIV - 24.37, Z_PIV)
    bols += cil_y(X_PIV, Z_PIV - 24.37, 4.15, Y_BOLSILLO - 1.0, Y_HORN)
    s -= bols
    s -= cil_y(X_PIV, Z_PIV, 3.5, Y_BOLSILLO - 1.0, -Y_BRAZO0 + 1.0)
    # dos M3x8 al horn (sus barrenos roscados a 20.69 y 24.37 mm) con la cabeza metida 3.5 mm en la
    # cara de adentro: el brazo queda a 1 mm del poste, una cabeza saliente chocaria al cerrar
    for r in (20.69, 24.37):
        s -= cil_y(X_PIV, Z_PIV - r, 1.7, Y_BOLSILLO - 1.0, -Y_BRAZO0 + 1.0)
        s -= cil_y(X_PIV, Z_PIV - r, 3.25, -Y_BRAZO0 - 3.5, -Y_BRAZO0 + 1.0)
    # todo plano entre X_COMP0 y X_COMP1 para imprimirla acostada
    s = s ^ caja(X_COMP0, X_COMP1, Y_BOLSILLO - 1.0, Y_BRAZO1 + 1.0, 0.0, Z_PIV + 20.0)
    if theta_deg:
        # giro alrededor del eje paralelo a Y por (X_PIV, Z_PIV): de -Z hacia +X
        s = s.translate([-X_PIV, 0.0, -Z_PIV]).rotate([0.0, -theta_deg, 0.0]).translate([X_PIV, 0.0, Z_PIV])
    return s


# ---------------------------------------------------------------- tapa de la electronica
TAPA_X0, TAPA_X1 = -124.0, 62.0   # 62: la pared delantera libra el avellanado de la oreja (55, 60)
TAPA_Y = 102.0
TAPA_PARED = 2.5
TAPA_TOP = 130.0


def tapa():
    s = caja(TAPA_X0, TAPA_X1, -TAPA_Y, TAPA_Y, Z_CUB, TAPA_TOP)
    s -= caja(TAPA_X0 + TAPA_PARED, TAPA_X1 - TAPA_PARED, -TAPA_Y + TAPA_PARED, TAPA_Y - TAPA_PARED,
              Z_CUB - 1.0, TAPA_TOP - TAPA_PARED)
    zt = Z_CUB + 4.0
    # orejas atras (-110, +-30): pegadas a la pared trasera, con chaflan de 45 por arriba
    for y in (-30.0, 30.0):
        s += prisma_xz([(TAPA_X0 + 0.1, Z_CUB), (-104.0, Z_CUB), (-104.0, zt), (TAPA_X0 + 0.1, zt + 19.9)],
                       y - 7.0, y + 7.0)
        s -= cil_z(-110.0, y, 1.7, Z_CUB - 1.0, zt + 30.0)
        # avellanado y paso por el techo: el tornillo y la llave Allen entran desde arriba (M3x14)
        s -= cil_z(-110.0, y, 3.6, Z_CUB + 6.0, TAPA_TOP + 1.0)
    # oreja adelante (55, 60), pegada a la pared delantera
    s += prisma_xz([(49.0, Z_CUB), (TAPA_X1 - 0.1, Z_CUB), (TAPA_X1 - 0.1, zt + 8.0), (49.0, zt)], 53.0, 67.0)
    s -= cil_z(55.0, 60.0, 1.7, Z_CUB - 1.0, zt + 30.0)
    s -= cil_z(55.0, 60.0, 3.6, Z_CUB + 6.0, TAPA_TOP + 1.0)
    # columna en (0, -31): tornillo desde arriba por un pozo de 7
    s += cil_z(0.0, -31.0, 6.0, Z_CUB, TAPA_TOP - 0.5)
    s -= cil_z(0.0, -31.0, 3.6, Z_CUB + 6.0, TAPA_TOP + 1.0)
    s -= cil_z(0.0, -31.0, 1.7, Z_CUB - 1.0, Z_CUB + 7.0)
    # salida del cable del servo de la compuerta (pared delantera, abajo)
    s -= caja(TAPA_X1 - 5.0, TAPA_X1 + 1.0, -48.0, -26.0, Z_CUB - 1.0, Z_CUB + 14.0)
    # ranura para las antenas del receptor
    s -= caja(-112.0, -80.0, 80.0, 90.0, TAPA_TOP - 5.0, TAPA_TOP + 1.0)
    # ventilacion: ranuras de 4 x 30 sobre el XL4015 y sobre la placa logica
    for i in range(6):
        x = -40.0 + i * 8.0
        s -= caja(x, x + 4.0, -96.0, -72.0, TAPA_TOP - 5.0, TAPA_TOP + 1.0)
    for i in range(8):
        x = -92.0 + i * 8.0
        s -= caja(x, x + 4.0, -15.0, 15.0, TAPA_TOP - 5.0, TAPA_TOP + 1.0)
    return s


# ---------------------------------------------------------------- referencias del robot
def robot_ref():
    r = caja(-120, 120, 50, 70, Z_PERFIL0, Z_PERFIL1) + caja(-120, 120, -70, -50, Z_PERFIL0, Z_PERFIL1)
    for xc in (-110.0, 0.0, 110.0):
        r += caja(xc - 10, xc + 10, -50, 50, Z_PERFIL0, Z_PERFIL1)
    r += caja(-120, 120, -100, 100, Z_PERFIL1, Z_CUB)
    for xs in (-RUEDA_X, RUEDA_X):
        for sg in (+1, -1):
            y0, y1 = (RUEDA_Y0, RUEDA_Y1) if sg > 0 else (-RUEDA_Y1, -RUEDA_Y0)
            r += cil_y(xs, RUEDA_R, RUEDA_R, y0, y1)
    return r


def electronica_ref():
    """Modulos sobre la cubierta (acomodo v1), alturas aproximadas."""
    e = caja(-97, -27, -45, 45, Z_CUB, Z_CUB + 32)        # placa logica + Blue Pill + conectores
    e += caja(-11, 11, 6, 62, Z_CUB, Z_CUB + 20)          # PD
    e += caja(-44, 10, -96, -70, Z_CUB, Z_CUB + 21)       # XL4015 #2
    e += caja(-118, -71, 72, 98, Z_CUB, Z_CUB + 15)       # receptor
    e += caja(-119, -76, -93, -75, Z_CUB, Z_CUB + 8)      # HC-05
    return e


def servo_ref():
    cuerpo = caja(X_PIV - SV_B / 2, X_PIV + SV_B / 2, Y_SV_BASE, Y_SV_BASE + SV_C, Z_SV0, Z_SV1)
    orejas = caja(X_PIV - SV_B / 2, X_PIV + SV_B / 2, Y_OREJA0, Y_OREJA1,
                  Z_SV_C - SV_D / 2, Z_SV_C + SV_D / 2)
    horn = cil_y(X_PIV, Z_PIV, 7.0, Y_SV_BASE + SV_C, Y_HORN)
    return cuerpo + orejas + horn


def cubo_ref(x_atras=X_ANC1 + 1.0):
    return caja(x_atras, x_atras + 80.0, -40.0, 40.0, 0.0, 80.0)


def para_imprimir(nombre, man):
    """Gira cada pieza a su orientacion de impresion y la pone en la cama (z = 0)."""
    if nombre in ("corral", "compuerta"):
        man = man.rotate([0.0, -90.0, 0.0])       # +X hacia arriba: respaldo / cara trasera en la cama
    elif nombre == "anclaje":
        man = man.rotate([90.0, 0.0, 0.0])        # acostada sobre su costado
    elif nombre == "tapa":
        man = man.rotate([180.0, 0.0, 0.0])       # boca arriba: el techo en la cama
    b = man.bounding_box()
    return man.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


def exportar_stl(man, path):
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts),
                         process=False)
    tm.export(path)
    return tm


if __name__ == "__main__":
    import json, os, sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    piezas = {"corral": corral(), "anclaje": anclaje(), "compuerta": compuerta(), "tapa": tapa()}
    info = {}
    for nombre, man in piezas.items():
        imp = para_imprimir(nombre, man)
        tm = exportar_stl(imp, os.path.join(out, f"{nombre}.stl"))
        b = imp.bounding_box()
        info[nombre] = {"volumen_cm3": round(man.volume() / 1000.0, 1),
                        "tam_impresion_mm": [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)],
                        "estanca": bool(tm.is_watertight), "masa_solida_PETG_g": round(man.volume() / 1000.0 * 1.27)}
    print(json.dumps(info, indent=1))
