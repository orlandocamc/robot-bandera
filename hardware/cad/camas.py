"""Arma las camas de impresion (.3mf, 256 x 256 mm) con las piezas ya orientadas.

    python3 camas.py ../camas
"""
import os
import sys

import trimesh

from piezas import a_trimesh, anclaje, compuerta, corral, para_imprimir, tapa

PIEZAS = {"corral": corral, "compuerta": compuerta, "anclaje": anclaje, "tapa": tapa}

# (pieza, x, y, giro en z): x, y = esquina de la caja de la pieza en la cama
CAMAS = {
    "cama1_corral_compuerta_anclaje": [("corral", 23.0, 20.0, 0), ("compuerta", 139.4, 24.0, 0),
                                       ("anclaje", 23.0, 196.4, 90)],
    "cama2_tapa": [("tapa", 35.0, 26.0, 0)],
    "cama3_compuerta": [("compuerta", 81.0, 48.0, 0)],
}


def colocar(nombre, x, y, giro):
    m = para_imprimir(nombre, PIEZAS[nombre]())
    if giro:
        m = m.rotate([0.0, 0.0, giro])
    b = m.bounding_box()
    return m.translate([x - b[0], y - b[1], -b[2]])


def main(out):
    os.makedirs(out, exist_ok=True)
    for cama, lista in CAMAS.items():
        esc = trimesh.Scene()
        for nombre, x, y, giro in lista:
            m = colocar(nombre, x, y, giro)
            b = m.bounding_box()
            assert b[0] >= 0 and b[1] >= 0 and b[3] <= 256 and b[4] <= 256, (cama, nombre, b)
            esc.add_geometry(a_trimesh(m), node_name=nombre, geom_name=nombre)
        ruta = os.path.join(out, cama + ".3mf")
        esc.export(ruta)
        print(ruta, [round(v, 1) for v in esc.bounds.flatten()])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "camas")
