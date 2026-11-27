"""
Modelo final del robot bandera (versión torneo, 26-nov-2026) para mostrar cómo se ve.

Junta las piezas reales del torneo (corral, anclaje, compuerta y tapa, de piezas.py) con el
resto del robot modelado a partir de las medidas reales (medidas_reales.md, electronica_v05.md):
marco de perfil 2020, cubierta y charola de aluminio, batería, 2 BTS7960, 4 motores Pololu 37D
con sus soportes, llantas de 67.89 mm, DS3225, electrónica de la cubierta y el cubo de 80 mm.

Salidas (en la carpeta que se pase como argumento):
  robot_bandera_torneo.glb   escena con colores, Y hacia arriba, en mm; la compuerta es el nodo
                             "compuerta" con su origen en el eje de giro (gira sobre su eje Z local)
  robot_bandera_torneo.stl   todo el ensamble en una sola malla (GitHub lo muestra en 3D)

Marco del robot: X adelante, Y izquierda, Z arriba, mm; x = 0 en el travesaño central.
Los motores, soportes, llantas y módulos son aproximados (para verse, no para fabricar).
"""
import os
import sys
import numpy as np
import manifold3d as m3
import trimesh
from trimesh.visual.material import PBRMaterial

from piezas import (caja, cil_x, cil_y, cil_z, corral, anclaje, compuerta, tapa,
                    Z_PERFIL0, Z_PERFIL1, Z_CUB, RUEDA_R, RUEDA_X, RUEDA_Y0, RUEDA_Y1,
                    X_PIV, Z_PIV, SV_B, SV_C, SV_D, Y_SV_BASE, Y_OREJA0, Y_OREJA1, Z_SV0, Z_SV1,
                    Z_SV_C, Y_HORN, Y_BRAZO1, TORN_CUB, ANC_TOP, X_ANC1,
                    TORN_FRENTE, TORN_ABAJO, X_RESP0, SV_H, SV_G, YI, Y_BRAZO0)

Z_CUB0 = Z_PERFIL1                     # cara de abajo de la cubierta
Z_CHAROLA1 = Z_PERFIL0 - 40.0          # 23.45: cara de arriba de la charola (separadores de 40)
Z_CHAROLA0 = Z_CHAROLA1 - 2.0
Z_MOTOR = RUEDA_R + 7.0                # eje del motor, 7 mm arriba del eje de la rueda


# ---------------------------------------------------------------- materiales
def mat(nombre, color, metal=0.0, rugos=0.6, alpha=1.0):
    # glTF guarda el color base en espacio lineal: se convierte desde sRGB
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [lin(int(color[i:i + 2], 16) / 255.0) for i in (1, 3, 5)]
    return PBRMaterial(name=nombre, baseColorFactor=[r, g, b, alpha], metallicFactor=metal,
                       roughnessFactor=rugos, alphaMode="BLEND" if alpha < 1 else "OPAQUE",
                       doubleSided=False)


MAT = {
    "aluminio_perfil": mat("aluminio_perfil", "#C9CED4", 0.85, 0.38),
    "aluminio_placa": mat("aluminio_placa", "#B7BDC4", 0.8, 0.45),
    "petg_grafito": mat("petg_grafito", "#2B2F36", 0.0, 0.55),
    "petg_naranja": mat("petg_naranja", "#FF6A13", 0.0, 0.45),
    "llanta": mat("llanta", "#1A1A1A", 0.0, 0.9),
    "rin": mat("rin", "#5A6068", 0.3, 0.5),
    "laton": mat("laton", "#C8A24A", 0.9, 0.35),
    "motor": mat("motor", "#9EA4AB", 0.9, 0.3),
    "encoder": mat("encoder", "#111111", 0.0, 0.6),
    "servo": mat("servo", "#15171A", 0.0, 0.5),
    "horn": mat("horn", "#D0D4D8", 0.9, 0.3),
    "bateria": mat("bateria", "#1E2A44", 0.0, 0.5),
    "bateria_etiqueta": mat("bateria_etiqueta", "#E8E8E8", 0.0, 0.6),
    "disipador": mat("disipador", "#2E3238", 0.6, 0.45),
    "pcb_roja": mat("pcb_roja", "#A3201C", 0.0, 0.55),
    "pcb_verde": mat("pcb_verde", "#1D5E3A", 0.0, 0.55),
    "pcb_azul": mat("pcb_azul", "#1B3F8F", 0.0, 0.55),
    "pcb_cafe": mat("pcb_cafe", "#C08A3E", 0.0, 0.6),
    "bornera": mat("bornera", "#2C5FD1", 0.0, 0.5),
    "capacitor": mat("capacitor", "#20242A", 0.2, 0.4),
    "tornillo": mat("tornillo", "#3A3D42", 0.7, 0.4),
    "cubo": mat("cubo", "#F2B705", 0.0, 0.95),
    "antena": mat("antena", "#111111", 0.0, 0.6),
}


# ---------------------------------------------------------------- utilidades
def caja_r(x0, x1, y0, y1, z0, z1, r):
    """Caja con las 4 aristas verticales redondeadas (radio r)."""
    cs = m3.CrossSection.square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]).translate([x0 + r, y0 + r])
    cs = cs.offset(r, m3.JoinType.Round, 2.0, 24)
    return m3.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def anillo_y(xc, zc, r_ext, r_int, y0, y1, seg=64):
    return cil_y(xc, zc, r_ext, y0, y1, seg) - cil_y(xc, zc, r_int, y0 - 1.0, y1 + 1.0, seg)


def espejo_y(man):
    return man.mirror([0.0, 1.0, 0.0])


# ---------------------------------------------------------------- marco 2020
def seccion_2020():
    cs = m3.CrossSection.square([20.0, 20.0], True)
    for ang in (0, 90, 180, 270):
        boca = m3.CrossSection.square([6.2, 2.2], True).translate([0.0, 10.0 - 1.0])
        cavidad = m3.CrossSection.square([7.6, 4.4], True).translate([0.0, 10.0 - 1.8 - 2.2])
        cs = cs - (boca + cavidad).rotate(ang)
    cs = cs - m3.CrossSection.circle(2.1, 24)
    return cs


def perfil_x(x0, x1, yc, zc):
    p = m3.Manifold.extrude(seccion_2020(), x1 - x0)          # eje Z
    return p.rotate([0.0, 90.0, 0.0]).translate([x0, yc, zc])


def perfil_y(xc, y0, y1, zc):
    p = m3.Manifold.extrude(seccion_2020(), y1 - y0)
    return p.rotate([-90.0, 0.0, 0.0]).translate([xc, y0, zc])


def marco():
    zc = (Z_PERFIL0 + Z_PERFIL1) / 2.0
    m = perfil_x(-120.0, 120.0, 60.0, zc) + perfil_x(-120.0, 120.0, -60.0, zc)
    for xc in (-110.0, 0.0, 110.0):
        m += perfil_y(xc, -50.0, 50.0, zc)
    return m


# ---------------------------------------------------------------- placas de aluminio
def cubierta():
    c = caja_r(-120.0, 120.0, -100.0, 100.0, Z_CUB0, Z_CUB, 5.0)
    # huecos que quedan fuera de la tapa: ninguno grande; barrenos de fijación de la cubierta
    for x, y in [(110, 35), (-110, 30), (-110, -30), (-55, 60), (-55, -60), (55, 60),
                 (0, -31), (0, -21), (110, -31), (110, -4), (64, -60), (88, -60), (0, 12), (0, 44)]:
        c -= cil_z(x, y, 1.7, Z_CUB0 - 1, Z_CUB + 1, 20)
    return c


def charola():
    c = caja_r(-66.0, 66.0, -88.0, 88.0, Z_CHAROLA0, Z_CHAROLA1, 5.0)
    c += caja_r(-70.0, 70.0, -24.0, 24.0, Z_CHAROLA0, Z_CHAROLA1, 2.0)
    for x0, x1 in ((24.0, 46.0), (-46.0, -24.0)):          # ranuras del velcro de la batería
        for y0, y1 in ((25.5, 29.0), (-29.0, -25.5)):
            c -= caja(x0, x1, y0, y1, Z_CHAROLA0 - 1.0, Z_CHAROLA1 + 1.0)
    return c


def separadores():
    s = None
    for x in (-60.0, -2.0, 62.0):            # placas_aluminio.py: CH_M3
        for y in (60.0, -60.0):
            p = cil_z(x, y, 2.5, Z_CHAROLA1, Z_PERFIL0, 6)      # latón hexagonal de 5
            s = p if s is None else s + p
    return s


# ---------------------------------------------------------------- batería y drivers
def bateria():
    cuerpo = caja_r(-67.5, 67.5, -22.4, 22.4, Z_CHAROLA1, Z_CHAROLA1 + 32.7, 3.0)
    etiqueta = caja(-40.0, 40.0, -22.6, 22.6, Z_CHAROLA1 + 8.0, Z_CHAROLA1 + 24.0) - caja(-41, 41, -22.3, 22.3, 0, 200)
    correa = caja(-10.0, 10.0, -23.0, 23.0, Z_CHAROLA1, Z_CHAROLA1 + 33.4) - caja(-11, 11, -22.4, 22.4, Z_CHAROLA1 - 1, Z_CHAROLA1 + 32.7)
    return cuerpo, etiqueta, correa


def bts7960(lado):
    """lado = +1 izquierda, -1 derecha. Bornera hacia la batería, header hacia afuera."""
    x0, x1 = 6.0, 56.0
    yb0, yb1 = 34.0, 84.0
    zd0, zd1 = Z_CHAROLA1, Z_CHAROLA1 + 23.3
    dis = caja(x0, x1, yb0, yb1, zd0, zd0 + 3.0)
    for i in range(9):                       # aletas
        x = x0 + 1.0 + i * 6.0
        dis += caja(x, x + 2.2, yb0, yb1, zd0 + 3.0, zd1)
    pcb = caja_r(x0, x1, yb0, yb1, zd1, zd1 + 1.6, 1.5)
    for xx in (x0 + 4.5, x1 - 4.5):
        for yy in (yb0 + 4.5, yb1 - 4.5):
            pcb -= cil_z(xx, yy, 1.6, zd1 - 1, zd1 + 3, 16)
    z_pcb = zd1 + 1.6
    born = caja(x0 + 9.0, x0 + 31.0, yb0 + 1.0, yb0 + 9.0, z_pcb, z_pcb + 10.4)
    cap = cil_z(x0 + 36.5, yb0 + 7.0, 5.0, z_pcb, 63.2 - 0.3, 32)
    header = caja(x0 + 11.0, x0 + 20.0, yb1 - 6.0, yb1 - 1.0, z_pcb, z_pcb + 8.5)
    chips = caja(x0 + 8.0, x0 + 18.0, yb0 + 18.0, yb0 + 28.0, z_pcb, z_pcb + 2.5) + \
        caja(x0 + 30.0, x0 + 40.0, yb0 + 18.0, yb0 + 28.0, z_pcb, z_pcb + 2.5)
    partes = [dis, pcb, born, cap, header, chips]
    if lado < 0:
        partes = [espejo_y(p) for p in partes]
    return partes


# ---------------------------------------------------------------- motores, soportes y llantas
def motor(xs, sg):
    """Pololu 37D 30:1 con encoder. Cara de la caja de engranes en |y| = 93."""
    def ry(a, b):
        return (a, b) if sg > 0 else (-b, -a)
    caja_eng = cil_y(xs, Z_MOTOR, 18.5, *ry(70.7, 93.0), 64)
    lata = cil_y(xs, Z_MOTOR, 17.0, *ry(40.0, 70.7), 64)
    enc = cil_y(xs, Z_MOTOR, 18.0, *ry(25.18, 40.0), 64)
    buje = cil_y(xs, RUEDA_R, 6.0, *ry(93.0, 99.0), 32)
    eje = cil_y(xs, RUEDA_R, 3.0, *ry(99.0, 104.0), 24)
    acople = cil_y(xs, RUEDA_R, 6.96, *ry(104.0, 122.0), 6)   # hexágono de 12 entre caras
    return [caja_eng + lata + buje + eje, enc, acople]


def soporte_motor(xs, sg):
    x0, x1 = xs - 21.0, xs + 21.0
    placa = caja(x0, x1, 50.0, 92.0, Z_PERFIL0 - 4.0, Z_PERFIL0)
    anillo = anillo_y(xs, Z_MOTOR, 24.0, 18.6, 74.0, 90.0, 64)
    mejillas = caja(x0, x1, 74.0, 90.0, Z_MOTOR, Z_PERFIL0 - 4.0) - cil_y(xs, Z_MOTOR, 18.6, 73.0, 91.0, 64)
    s = placa + anillo + mejillas
    tornillos = None
    for xx in (x0 + 5.0, x1 - 5.0):
        t = cil_z(xx, 60.0, 2.8, Z_PERFIL0 - 6.0, Z_PERFIL0 - 4.0, 16)   # no se ven: bajo el perfil
        tornillos = t if tornillos is None else tornillos + t
    if sg < 0:
        s, tornillos = espejo_y(s), espejo_y(tornillos)
    return s, tornillos


def llanta(xs, sg):
    def ry(a, b):
        return (a, b) if sg > 0 else (-b, -a)
    y0, y1 = RUEDA_Y0, RUEDA_Y1
    goma = anillo_y(xs, RUEDA_R, RUEDA_R, 24.0, *ry(y0, y1), 96)
    for yy in (y0 + 6.0, y0 + 13.5 - 1.0, y1 - 8.0):          # surcos
        a, b = ry(yy, yy + 2.0)
        goma -= anillo_y(xs, RUEDA_R, RUEDA_R + 1.0, RUEDA_R - 1.6, a, b, 96)
    # tacos laterales: chaflán en las orillas
    rin = cil_y(xs, RUEDA_R, 24.0, *ry(y0 + 1.0, y1 - 1.0), 64)
    rin -= cil_y(xs, RUEDA_R, 19.0, *ry(y1 - 7.0, y1), 64) if sg > 0 else cil_y(xs, RUEDA_R, 19.0, -y1, -y1 + 7.0, 64)
    rayos = None
    for k in range(5):
        ang = k * 72.0
        r = caja(-1.8, 1.8, 0.0, 6.0, 0.0, 18.0)               # rayo radial (en plano XZ tras girar)
        r = r.rotate([0.0, ang, 0.0])
        yy0 = (y1 - 7.0) if sg > 0 else (-y1 + 1.0)
        r = r.translate([xs, yy0, RUEDA_R])
        rayos = r if rayos is None else rayos + r
    cubo = cil_y(xs, RUEDA_R, 8.5, *ry(y1 - 7.0, y1 - 1.0), 48) - cil_y(xs, RUEDA_R, 6.96, *ry(y1 - 8.0, y1), 6)
    return goma, rin + rayos + cubo


# ---------------------------------------------------------------- servo, electrónica y cubo
def ds3225():
    cuerpo = caja(X_PIV - SV_B / 2, X_PIV + SV_B / 2, Y_SV_BASE, Y_SV_BASE + SV_C, Z_SV0, Z_SV1)
    orejas = caja(X_PIV - SV_B / 2, X_PIV + SV_B / 2, Y_OREJA0, Y_OREJA1, Z_SV_C - SV_D / 2, Z_SV_C + SV_D / 2)
    for dx in (-SV_H / 2, SV_H / 2):
        for dz in (-SV_G / 2, SV_G / 2):
            orejas -= cil_y(X_PIV + dx, Z_SV_C + dz, 2.2, Y_OREJA0 - 1.0, Y_OREJA1 + 1.0, 16)
    eje = cil_y(X_PIV, Z_PIV, 3.0, Y_SV_BASE + SV_C, Y_HORN - 6.0, 24)
    return cuerpo + orejas + eje


def horn_local():
    """Horn de aluminio 25T, en coordenadas con el eje de la compuerta en el origen (x, z) = 0.
    Cara de arriba en Y_HORN; brazo de 3.92 y cubo de 6.05 hacia el servo; apunta hacia -Z."""
    hub = cil_y(0.0, 0.0, 7.0, Y_HORN - 6.05, Y_HORN, 48)
    brazo = caja(-3.9, 3.9, Y_HORN - 3.92, Y_HORN, -24.37, 0.0) + cil_y(0.0, -24.37, 3.9, Y_HORN - 3.92, Y_HORN, 32)
    for r in (20.69, 24.37):
        brazo -= cil_y(0.0, -r, 1.25, Y_HORN - 5.0, Y_HORN + 1.0, 16)
    return hub + brazo


def tornillo(p, eje, largo, r_cab=2.75, h_cab=3.0, seg=20):
    """M3 de cabeza cilindrica: la cabeza apoya en p y el cuerpo sale hacia 'eje' (+-x, +-y, +-z)."""
    x, y, z = p
    k = int(np.argmax(np.abs(eje))); sg = 1.0 if eje[k] > 0 else -1.0
    a0, a1 = sorted([p[k] - sg * h_cab, p[k]])
    b0, b1 = sorted([p[k], p[k] + sg * largo])
    if k == 0:
        return cil_x(y, z, r_cab, a0, a1, seg) + cil_x(y, z, 1.45, b0, b1, 12)
    if k == 1:
        return cil_y(x, z, r_cab, a0, a1, seg) + cil_y(x, z, 1.45, b0, b1, 12)
    return cil_z(x, y, r_cab, a0, a1, seg) + cil_z(x, y, 1.45, b0, b1, 12)


def tuerca(p, eje, alto=2.4):
    """Tuerca hexagonal M3 (5.5 entre caras) con su cara de apoyo en p, creciendo hacia 'eje'."""
    x, y, z = p
    k = int(np.argmax(np.abs(eje))); sg = 1.0 if eje[k] > 0 else -1.0
    a0, a1 = sorted([p[k], p[k] + sg * alto])
    r = 5.5 / np.sqrt(3.0)
    if k == 0:
        t = cil_x(y, z, r, a0, a1, 6) - cil_x(y, z, 1.5, a0 - 1, a1 + 1, 12)
    elif k == 1:
        t = cil_y(x, z, r, a0, a1, 6) - cil_y(x, z, 1.5, a0 - 1, a1 + 1, 12)
    else:
        t = cil_z(x, y, r, a0, a1, 6) - cil_z(x, y, 1.5, a0 - 1, a1 + 1, 12)
    return t


def tuerca_t_arriba(x, y, a_lo_largo):
    """Tuerca T en la ranura de arriba de un perfil (bajo los labios, z 78.4 a 81.6)."""
    if a_lo_largo == "y":
        return caja(x - 2.9, x + 2.9, y - 5.0, y + 5.0, 78.4, 81.6) - cil_z(x, y, 1.5, 77, 83, 12)
    return caja(x - 5.0, x + 5.0, y - 2.9, y + 2.9, 78.4, 81.6) - cil_z(x, y, 1.5, 77, 83, 12)


def montaje():
    """Tornilleria y tuercas del montaje de la version torneo (marco del robot)."""
    m = {}
    zf = 73.45
    m["tuercas_t_frente"] = sum_m([caja(114.6, 118.2, y - 5.0, y + 5.0, zf - 2.9, zf + 2.9) - cil_x(y, zf, 1.5, 113, 119, 12)
                                  for y, _ in TORN_FRENTE])
    m["tornillos_frente"] = sum_m([tornillo((X_ANC1, y, z), (-1, 0, 0), 14.0) for y, z in TORN_FRENTE])
    m["tornillos_abajo"] = sum_m([tornillo((X_ANC1, y, z), (-1, 0, 0), 12.0) for y, z in TORN_ABAJO])
    m["tuercas_abajo"] = sum_m([tuerca((X_RESP0, y, z), (-1, 0, 0)) for y, z in TORN_ABAJO])
    m["tornillos_arriba"] = sum_m([tornillo((x, y, ANC_TOP), (0, 0, -1), 10.0) for x, y in TORN_CUB])
    m["tuercas_t_arriba"] = sum_m([tuerca_t_arriba(x, y, "y") for x, y in TORN_CUB])
    m["tornillos_orejas"] = sum_m([tornillo((X_PIV + dx, Y_OREJA0, Z_SV_C + dz), (0, 1, 0), 10.0)
                                   for dx in (-SV_H / 2, SV_H / 2) for dz in (-SV_G / 2, SV_G / 2)])
    m["tornillo_pivote"] = tornillo((X_PIV, Y_BRAZO1, Z_PIV), (0, -1, 0), 20.0)
    m["tuerca_pivote"] = tuerca((X_PIV, YI, Z_PIV), (0, -1, 0), alto=4.0)
    z_ab = Z_CUB + 6.0
    tapa_xy = [(-110.0, 30.0), (-110.0, -30.0), (55.0, 60.0), (0.0, -31.0)]
    m["tornillos_tapa"] = sum_m([tornillo((x, y, z_ab), (0, 0, -1), 14.0) for x, y in tapa_xy])
    m["tuercas_t_tapa"] = sum_m([tuerca_t_arriba(-110.0, 30.0, "y"), tuerca_t_arriba(-110.0, -30.0, "y"),
                                 tuerca_t_arriba(55.0, 60.0, "x"), tuerca_t_arriba(0.0, -31.0, "y")])
    return m


def sum_m(lista):
    t = None
    for k in lista:
        t = k if t is None else t + k
    return t


def electronica():
    z = Z_CUB
    partes = {}
    # placa principal (perforada) sobre separadores de 5 mm + Blue Pill
    placa = caja_r(-97.0, -27.0, -45.0, 45.0, z + 5.0, z + 6.5, 1.5)
    partes["placa_principal"] = (placa, "pcb_cafe")
    partes["blue_pill"] = (caja(-75.0, -52.0, -26.0, 27.0, z + 15.0, z + 16.6), "pcb_azul")
    partes["tiras"] = (caja(-75.0, -72.5, -26.0, 27.0, z + 6.5, z + 15.0) + caja(-54.5, -52.0, -26.0, 27.0, z + 6.5, z + 15.0)
                       + caja(-95.0, -92.5, -40.0, 40.0, z + 6.5, z + 15.0), "encoder")
    partes["mini560"] = (caja(-46.0, -28.0, 10.0, 40.0, z + 9.0, z + 14.5), "pcb_verde")
    # PD
    partes["pd"] = (caja(-11.5, 11.5, 6.0, 62.0, z + 5.0, z + 6.5) + caja(-9.0, -6.0, 8.0, 60.0, z + 6.5, z + 9.0)
                    + caja(6.0, 9.0, 8.0, 60.0, z + 6.5, z + 9.0), "pcb_cafe")
    # XL4015 x2
    xl = None
    for sg in (+1, -1):
        y0, y1 = (72.0, 96.0) if sg > 0 else (-96.0, -72.0)
        p = caja(-44.0, 10.0, y0, y1, z + 5.0, z + 6.1)
        p += caja(-27.0, -18.0, y0 + 3.0, y1 - 3.0, z + 6.1, z + 15.6)      # disipador
        p += cil_z(0.0, (y0 + y1) / 2, 4.0, z + 6.1, z + 16.0, 24)          # capacitor
        xl = p if xl is None else xl + p
    partes["xl4015"] = (xl, "pcb_azul")
    partes["receptor"] = (caja_r(-118.0, -71.0, 72.0, 98.0, z, z + 15.0, 2.0), "encoder")
    partes["hc05"] = (caja(-119.0, -76.0, -93.0, -75.0, z, z + 4.0), "pcb_azul")
    ant = cil_z(-100.0, 85.0, 0.8, z + 15.0, 172.0, 12)                         # vertical
    ant2 = cil_z(0.0, 0.0, 0.8, 0.0, 42.0, 12).rotate([0.0, -60.0, 0.0]).translate([-92.0, 85.0, 129.0])
    partes["antenas"] = (ant + ant2, "antena")
    return partes


# ---------------------------------------------------------------- escena
def a_tm(man):
    mesh = man.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    f = np.asarray(mesh.tri_verts).astype(np.int64)
    return trimesh.Trimesh(vertices=v, faces=f, process=False)


# robot (X adelante, Y izquierda, Z arriba) -> glTF (Y arriba): (x, y, z) -> (x, z, -y)
R_GLTF = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], dtype=float)


def construir():
    piezas = []          # (nombre, manifold, material, grupo)

    def pon(nombre, man, material, grupo):
        piezas.append((nombre, man, material, grupo))

    pon("marco_2020", marco(), "aluminio_perfil", "chasis")
    pon("cubierta", cubierta(), "aluminio_placa", "chasis")
    pon("charola", charola(), "aluminio_placa", "chasis")
    pon("separadores", separadores(), "laton", "chasis")
    cu, et, co = bateria()
    pon("bateria", cu, "bateria", "electronica")
    pon("bateria_etiqueta", et, "bateria_etiqueta", "electronica")
    pon("bateria_correa", co, "encoder", "electronica")
    for lado, nom in ((+1, "izq"), (-1, "der")):
        dis, pcb, born, cap, header, chips = bts7960(lado)
        pon(f"bts7960_{nom}_disipador", dis, "disipador", "electronica")
        pon(f"bts7960_{nom}_pcb", pcb, "pcb_roja", "electronica")
        pon(f"bts7960_{nom}_bornera", born, "bornera", "electronica")
        pon(f"bts7960_{nom}_capacitor", cap + chips, "capacitor", "electronica")
        pon(f"bts7960_{nom}_header", header, "encoder", "electronica")
    for xs, nx in ((RUEDA_X, "del"), (-RUEDA_X, "tras")):
        for sg, ny in ((+1, "izq"), (-1, "der")):
            cuerpo, enc, acople = motor(xs, sg)
            pon(f"motor_{nx}_{ny}", cuerpo, "motor", "traccion")
            pon(f"motor_{nx}_{ny}_encoder", enc, "encoder", "traccion")
            pon(f"acople_{nx}_{ny}", acople, "laton", "traccion")
            sop, tor = soporte_motor(xs, sg)
            pon(f"soporte_motor_{nx}_{ny}", sop, "petg_grafito", "traccion")
            pon(f"tornillos_soporte_{nx}_{ny}", tor, "tornillo", "traccion")
            goma, rin = llanta(xs, sg)
            pon(f"llanta_{nx}_{ny}", goma, "llanta", "traccion")
            pon(f"rin_{nx}_{ny}", rin, "rin", "traccion")
    for nombre, (man, material) in electronica().items():
        pon(nombre, man, material, "electronica")
    pon("tapa", tapa(), "petg_grafito", "torneo")
    pon("corral", corral(), "petg_grafito", "torneo")
    pon("anclaje", anclaje(), "petg_grafito", "torneo")
    pon("ds3225", ds3225(), "servo", "torneo")
    for nombre, man in montaje().items():
        pon(nombre, man, "laton" if nombre.startswith("tuerca") else "tornillo", "montaje")
    pon("cubo_bandera", caja_r(140.0, 220.0, -40.0, 40.0, 0.0, 80.0, 1.0), "cubo", "cubo")
    return piezas


def compuerta_local():
    """Compuerta cerrada y horn, con el eje de giro en el origen (x = 0, z = 0)."""
    c = compuerta(0.0).translate([-X_PIV, 0.0, -Z_PIV])
    h = horn_local()
    t = sum_m([tornillo((0.0, -Y_BRAZO0 - 3.5, -r), (0, -1, 0), 8.0) for r in (20.69, 24.37)])  # M3x8 con la cabeza metida
    return c, h, t


def exportar(out):
    os.makedirs(out, exist_ok=True)
    escena = trimesh.Scene()
    todo = []
    for nombre, man, material, grupo in construir():
        tm = a_tm(man)
        todo.append(tm.copy())
        tm.apply_transform(R_GLTF)
        tm.visual = trimesh.visual.TextureVisuals(material=MAT[material])
        escena.add_geometry(tm, node_name=nombre, geom_name=nombre)
    # compuerta: nodo con origen en el eje (en glTF el eje de giro es Z)
    c, h, t = compuerta_local()
    piv = np.eye(4); piv[:3, 3] = [X_PIV, Z_PIV, 0.0]          # (x, z, -y) del eje: y = 0
    for nombre, man, material in (("compuerta", c, "petg_naranja"), ("horn", h, "horn"), ("tornillos_horn", t, "tornillo")):
        tm = a_tm(man)
        mundo = tm.copy(); mundo.apply_translation([X_PIV, 0.0, Z_PIV]); todo.append(mundo)
        tm.apply_transform(R_GLTF)
        tm.visual = trimesh.visual.TextureVisuals(material=MAT[material])
        escena.add_geometry(tm, node_name=nombre, geom_name=nombre, transform=piv)
    glb = os.path.join(out, "robot_bandera_torneo.glb")
    escena.export(glb)
    junto = trimesh.util.concatenate(todo)
    junto.export(os.path.join(out, "robot_bandera_torneo.stl"))
    b = junto.bounds
    print("glb", os.path.getsize(glb) // 1024, "kB; stl", os.path.getsize(os.path.join(out, "robot_bandera_torneo.stl")) // 1024, "kB")
    print("bbox robot (mm):", np.round(b, 1).tolist(), "tamaño:", np.round(b[1] - b[0], 1).tolist())


if __name__ == "__main__":
    exportar(sys.argv[1] if len(sys.argv) > 1 else "out")
