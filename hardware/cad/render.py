import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from piezas import *

LUZ = np.array([0.4, -0.5, 0.8]); LUZ /= np.linalg.norm(LUZ)


def mesh_arrays(man):
    m = man.to_mesh()
    return np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)


_ESCENA = []


def poner(ax, man, color, alpha=1.0, edge=False):
    _ESCENA.append((man, color, alpha, edge))


def dibujar(ax):
    tris, cols, eds = [], [], []
    for man, color, alpha, edge in _ESCENA:
        t, c = _caras(man, color, alpha)
        tris.append(t); cols.append(c)
        eds += [(0, 0, 0, 0.12) if edge else (0, 0, 0, 0)] * len(t)
    _ESCENA.clear()
    pc = Poly3DCollection(np.concatenate(tris), facecolors=np.concatenate(cols), edgecolors=eds, linewidths=0.2)
    ax.add_collection3d(pc)


def _caras(man, color, alpha):
    v, f = mesh_arrays(man)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nn = np.linalg.norm(n, axis=1, keepdims=True); nn[nn == 0] = 1
    n = n / nn
    k = 0.45 + 0.55 * np.clip(n @ LUZ, 0, 1)
    base = np.array(matplotlib.colors.to_rgb(color))
    cols = np.clip(base[None, :] * k[:, None], 0, 1)
    return tri, np.c_[cols, np.full(len(cols), alpha)]


def vista(ax, elev, azim, xl, yl, zl):
    dibujar(ax)
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_zlim(*zl)
    ax.set_box_aspect((xl[1] - xl[0], yl[1] - yl[0], zl[1] - zl[0]))
    ax.set_axis_off()


def ensamble(path, abierta=150):
    fig = plt.figure(figsize=(14, 7.2), dpi=130)
    for i, (titulo, th, elev, azim) in enumerate([("Compuerta cerrada (con el cubo adentro)", 0, 22, -58),
                                                   ("Compuerta abierta (%d grados)" % abierta, abierta, 22, -58)]):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        poner(ax, robot_ref(), "#9AA5B1")
        poner(ax, tapa(), "#B39DDB", 0.9)
        poner(ax, corral(), "#F28C28")
        poner(ax, anclaje(), "#F2C14E")
        poner(ax, servo_ref(), "#37474F")
        poner(ax, compuerta(th), "#1E88E5")
        if th == 0:
            poner(ax, cubo_ref(140.0), "#26A69A", 0.95)
        vista(ax, elev, azim, (-130, 300), (-140, 140), (0, 190))
        ax.set_title(titulo, fontsize=13)
    plt.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def lateral(path):
    fig = plt.figure(figsize=(11, 6.5), dpi=130)
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    poner(ax, robot_ref(), "#9AA5B1")
    poner(ax, tapa(), "#B39DDB", 0.9)
    poner(ax, corral(), "#F28C28")
    poner(ax, anclaje(), "#F2C14E")
    poner(ax, servo_ref(), "#37474F")
    for th, a in ((0, 1.0), (60, 0.35), (120, 0.35), (150, 0.6)):
        poner(ax, compuerta(th), "#1E88E5", a)
    poner(ax, cubo_ref(140.0), "#26A69A", 0.95)
    vista(ax, 2, -90, (-130, 300), (-140, 140), (0, 190))
    ax.set_title("Vista lateral (lado derecho): la compuerta gira hacia adelante y arriba, 0 a 150 grados", fontsize=12)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def pieza(path, man, color, titulo, elev=24, azim=-55):
    b = man.bounding_box()
    c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2]
    r = max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2 + 4
    fig = plt.figure(figsize=(6, 5.4), dpi=120)
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    poner(ax, man, color, edge=True)
    vista(ax, elev, azim, (c[0] - r, c[0] + r), (c[1] - r, c[1] + r), (c[2] - r, c[2] + r))
    ax.set_title(titulo, fontsize=12)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    ensamble(f"{out}/ensamble_corral_compuerta.png")
    lateral(f"{out}/vista_lateral_compuerta.png")
    pieza(f"{out}/pieza_corral.png", corral(), "#F28C28", "Corral + soporte del DS3225", azim=-40)
    pieza(f"{out}/pieza_anclaje.png", anclaje(), "#F2C14E", "Anclaje (L)", azim=-130)
    pieza(f"{out}/pieza_compuerta.png", compuerta(), "#1E88E5", "Compuerta", azim=-30)
    pieza(f"{out}/pieza_tapa.png", tapa(), "#B39DDB", "Tapa de la electrónica", elev=35, azim=-60)
