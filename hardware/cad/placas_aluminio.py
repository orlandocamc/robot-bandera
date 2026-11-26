"""
Robot bandera: cubierta y charola en aluminio (DXF para cortadora), 20-nov-2026.
Sale del acomodo v1 de la electronica.
Marco del robot: X adelante, Y izquierda (vista desde arriba). Unidades: mm.
En el DXF la esquina trasera derecha de cada pieza queda en (0, 0): el FRENTE del
robot queda a la DERECHA del dibujo y el lado IZQUIERDO del robot, arriba.

Capas:
  CORTE           contorno, huecos y barrenos con posicion fija por el marco (verificados)
  MODULOS_ESTIM   barrenos de modulos medidos de foto (placa, BTS7960): NO cortar sin medir
  REFERENCIA      siluetas de modulos y textos: nunca se cortan

Uso: python3 placas_aluminio.py   (escribe 4 DXF en la carpeta actual)
"""
import math
import ezdxf

D3 = 3.4            # barreno libre M3
R_ESQ_CONT = 5.0    # radio de las esquinas del contorno
R_ESQ_HUECO = 2.0   # radio de las esquinas de los huecos

# ---------------------------------------------------------------- cubierta (z = 86.45)
CUB = dict(x=(-120, 120), y=(-100, 100))
CUB_HUECOS = [  # rectangulares (x0, x1, y0, y1, nombre)
    (-25.5, -13.5, -30, 30, "ranura SV4 (servo de la rampa)"),
    (16, 50, 6, 30, "pasacables de potencia (P2 P4 P5 P6; pasa el portafusible)"),
]
CUB_CIRC = [  # (x, y, diametro, nombre)
    (21, 86, 12, "paso S1"), (40, -86, 12, "paso S2"),
]
CUB_M3 = [  # barrenos a tuercas T del marco: su posicion la fija el perfil
    (0, -31, "torre"), (0, -21, "torre"), (110, -31, "torre"), (110, -4, "torre"),
    (64, -60, "poste S'"), (88, -60, "poste S'"),
    (0, 12, "PD"), (0, 44, "PD"),
    # nuevos (20-nov): fijacion de la cubierta al marco, lejos de las uniones en L
    (-110, 30, "fijacion"), (-110, -30, "fijacion"), (110, 35, "fijacion"),
    (-55, 60, "fijacion"), (-55, -60, "fijacion"), (55, 60, "fijacion"),
]
CUB_MOD_ESTIM = [  # placa perforada: barrenos a 3 de las orillas (84.08 x 64.06 entre centros, de foto)
    (-30, 42.04), (-30, -42.04), (-94.06, 42.04), (-94.06, -42.04),
]
CUB_SILUETAS = {  # (x0, x1, y0, y1)
    "PLACA": (-97.06, -27.0, -45.04, 45.04), "XL4015 #1": (-44, 9.92, 72, 98.2),
    "XL4015 #2": (-44, 9.92, -96.2, -70), "RX": (-118, -71, 72, 98.2),
    "HC-05": (-119, -75.8, -92.6, -75.45), "PD": (-11.43, 11.43, 6, 61.9),
    "TORRE": (-6, 118, -38.1, 4), "POSTE": (56, 96, -69.5, -50),
}
CUB_PERFIL = [(-120, 120, 50, 70), (-120, 120, -70, -50), (100, 120, -50, 50), (-10, 10, -50, 50), (-120, -100, -50, 50)]

# ---------------------------------------------------------------- charola (z = 23.45)
TR = dict(x=(-66, 66), y=(-88, 88), tx=(-70, 70), ty=(-24, 24))
CH_M3 = [(-60, 60, "separador"), (-60, -60, "separador"), (-2, 60, "separador"),
         (-2, -60, "separador"), (62, 60, "separador"), (62, -60, "separador")]
CH_HUECOS = [  # ranuras para la correa de velcro de 20 mm de la bateria
    (-46, -24, 25.5, 29.0, "correa"), (-46, -24, -29.0, -25.5, "correa"),
    (24, 46, 25.5, 29.0, "correa"), (24, 46, -29.0, -25.5, "correa"),
]


def bts_holes(x0, y0, s=41.0, w=50.07, h=50.02):
    cx, cy = x0 + w / 2, y0 + h / 2
    return [(cx + a * s / 2, cy + b * s / 2) for a in (-1, 1) for b in (-1, 1)]


CH_MOD_ESTIM = bts_holes(6, 34) + bts_holes(6, -84.02)
CH_SILUETAS = {"BATERIA": (-67.5, 67.51, -22.44, 22.44), "BTS7960 IZQ": (6, 56.07, 34, 84.02),
               "BTS7960 DER": (6, 56.07, -84.02, -34)}


def rounded_rect(x0, x1, y0, y1, r):
    """Puntos (x, y, bulge) de un rectangulo con esquinas redondeadas, sentido antihorario."""
    b = math.tan(math.pi / 8)  # cuarto de circulo
    return [(x0 + r, y0, 0), (x1 - r, y0, b), (x1, y0 + r, 0), (x1, y1 - r, b),
            (x1 - r, y1, 0), (x0 + r, y1, b), (x0, y1 - r, 0), (x0, y0 + r, b)]


def tray_outline(r=R_ESQ_CONT):
    """Charola con lenguetas en +-X (|y| < 24). Esquinas exteriores redondeadas."""
    X0, X1 = TR["x"]; Y0, Y1 = TR["y"]; TX0, TX1 = TR["tx"]; TY0, TY1 = TR["ty"]
    b = math.tan(math.pi / 8); rt = 2.0
    return [
        (X0 + r, Y0, 0), (X1 - r, Y0, b), (X1, Y0 + r, 0),
        (X1, TY0, 0), (TX1 - rt, TY0, b), (TX1, TY0 + rt, 0), (TX1, TY1 - rt, b), (TX1 - rt, TY1, 0),
        (X1, TY1, 0), (X1, Y1 - r, b), (X1 - r, Y1, 0), (X0 + r, Y1, b), (X0, Y1 - r, 0),
        (X0, TY1, 0), (TX0 + rt, TY1, b), (TX0, TY1 - rt, 0), (TX0, TY0 + rt, b), (TX0 + rt, TY0, 0),
        (X0, TY0, 0), (X0, Y0 + r, b),
    ]


def new_doc():
    doc = ezdxf.new("R2000", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    doc.layers.add("CORTE", color=7)
    doc.layers.add("MODULOS_ESTIM", color=1)
    doc.layers.add("REFERENCIA", color=8)
    return doc


def build(nombre, outline, huecos, circ, m3, estim, siluetas, perfil, completo, ox, oy, extra_ref=None):
    doc = new_doc(); msp = doc.modelspace()
    T = lambda x, y: (x - ox, y - oy)

    def poly(pts, layer):
        msp.add_lwpolyline([(*T(x, y), 0, 0, bl) for x, y, bl in pts], format="xyseb", close=True,
                           dxfattribs={"layer": layer})

    poly(outline, "CORTE")
    for x0, x1, y0, y1, _ in huecos:
        poly(rounded_rect(x0, x1, y0, y1, R_ESQ_HUECO), "CORTE")
    for x, y, d, _ in circ:
        msp.add_circle(T(x, y), d / 2, dxfattribs={"layer": "CORTE"})
    for x, y, _ in m3:
        msp.add_circle(T(x, y), D3 / 2, dxfattribs={"layer": "CORTE"})
    if completo:
        for x, y in estim:
            msp.add_circle(T(x, y), D3 / 2, dxfattribs={"layer": "MODULOS_ESTIM"})
        for k, (x0, x1, y0, y1) in siluetas.items():
            msp.add_lwpolyline([T(x0, y0), T(x1, y0), T(x1, y1), T(x0, y1)], close=True,
                               dxfattribs={"layer": "REFERENCIA", "linetype": "CONTINUOUS"})
            msp.add_text(k, height=3.5, dxfattribs={"layer": "REFERENCIA"}).set_placement(
                T((x0 + x1) / 2, (y0 + y1) / 2), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        for x0, x1, y0, y1 in perfil:
            msp.add_lwpolyline([T(x0, y0), T(x1, y0), T(x1, y1), T(x0, y1)], close=True,
                               dxfattribs={"layer": "REFERENCIA"})
        if extra_ref:
            extra_ref(msp, T)
    suf = "completa" if completo else "corte"
    fn = f"{nombre}_aluminio_{suf}.dxf"
    doc.saveas(fn)
    return fn


def cub_text(msp, T):
    msp.add_text("FRENTE ->  (vista desde ARRIBA)", height=5, dxfattribs={"layer": "REFERENCIA"}).set_placement(
        T(40, -112), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)


def ch_text(msp, T):
    msp.add_text("FRENTE ->  (vista desde ARRIBA)", height=5, dxfattribs={"layer": "REFERENCIA"}).set_placement(
        T(0, -98), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)


if __name__ == "__main__":
    cub_out = rounded_rect(*CUB["x"], *CUB["y"], R_ESQ_CONT)
    files = []
    for comp in (False, True):
        files.append(build("cubierta", cub_out, CUB_HUECOS, CUB_CIRC, CUB_M3, CUB_MOD_ESTIM, CUB_SILUETAS,
                           CUB_PERFIL, comp, -120, -100, cub_text))
        files.append(build("charola", tray_outline(), CH_HUECOS, [], CH_M3, CH_MOD_ESTIM, CH_SILUETAS,
                           [], comp, -70, -88, ch_text))
    print(files)
