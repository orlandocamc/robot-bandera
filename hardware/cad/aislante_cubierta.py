"""
Robot bandera: lamina aislante para la cubierta de aluminio (23-nov-2026).
Misma geometria que la capa CORTE de placas_aluminio.py (cubierta 240 x 200),
mas huecos para que la base de la torre y el pie del poste S' asienten directo
en el aluminio (asi sus tornillos no cambian de largo).
Los barrenos de placa logica y XL4015 NO van: se taladran a traves del
aluminio y de esta lamina juntos, presentando cada modulo.
Marco del STL igual que el DXF: X = x_robot + 120 (frente hacia +X),
Y = y_robot + 100 (lado izquierdo del robot hacia +Y), vista desde ARRIBA.

Uso: python3 aislante_cubierta.py [espesor_mm]   (por defecto 1.0)
"""
import sys
from shapely.geometry import box, Point
from shapely.ops import unary_union
from shapely import affinity
import trimesh

ESPESOR = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
D3 = 3.4


def rbox(x0, x1, y0, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, resolution=16)


contorno = rbox(-120, 120, -100, 100, 5.0)
huecos = [
    rbox(-25.5, -13.5, -30, 30, 2.0),          # ranura SV4
    rbox(16, 50, 6, 30, 2.0),                  # pasacables de potencia
    Point(21, 86).buffer(6, resolution=32),    # paso S1
    Point(40, -86).buffer(6, resolution=32),   # paso S2
    rbox(-7, 130, -39.1, 5, 2.0),              # base de la torre: muesca abierta al frente
    rbox(55, 97, -70.5, -49, 2.0),             # pie del poste S' (+1 de holgura)
]
m3 = [(0, 12), (0, 44),                                       # PD
      (-110, 30), (-110, -30), (110, 35), (-55, 60), (-55, -60), (55, 60)]  # fijacion
huecos += [Point(x, y).buffer(D3 / 2, resolution=24) for x, y in m3]

pieza = affinity.translate(contorno.difference(unary_union(huecos)), 120, 100)
malla = trimesh.creation.extrude_polygon(pieza, ESPESOR)
assert malla.is_watertight, "la malla no es cerrada"
nombre = f"aislante_cubierta_{ESPESOR:g}mm.stl"
malla.export(nombre)
print(nombre, "bounds", malla.bounds.tolist(), "vol cm3", round(malla.volume / 1000, 1))
