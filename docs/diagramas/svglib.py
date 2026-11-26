"""Mini libreria para dibujar los diagramas del robot bandera en SVG."""
from xml.sax.saxutils import escape

FONT = "Inter, 'DejaVu Sans', Arial, sans-serif"
MONO = "'DejaVu Sans Mono', monospace"

C = {
    "vbat": "#C62828",     # potencia de bateria
    "gnd": "#37474F",      # tierra
    "v5": "#E65100",       # 5 V
    "v6": "#6A1B9A",       # 6 V servos
    "v33": "#00897B",      # 3.3 V
    "sig": "#1565C0",      # senales de control
    "uart": "#2E7D32",     # comunicacion serie
    "rf": "#757575",       # inalambrico
    "ink": "#1F2933",
    "muted": "#5F6B7A",
    "box": "#FFFFFF",
    "panel": "#F4F6F8",
    "mcu": "#E8F0FE",
    "unused": "#9AA5B1",
}


class SVG:
    def __init__(self, w, h, bg="#FFFFFF"):
        self.w, self.h = w, h
        self.items = []
        self.items.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bg}"/>')

    # ---------- primitivas ----------
    def rect(self, x, y, w, h, fill="#FFF", stroke="#1F2933", sw=2, rx=10, dash=None, opacity=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d} opacity="{opacity}"/>')

    def text(self, x, y, s, size=18, weight=400, color=None, anchor="start", font=FONT, italic=False):
        color = color or C["ink"]
        st = ' font-style="italic"' if italic else ""
        self.items.append(
            f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}"{st}>{escape(s)}</text>')

    def lines(self, x, y, rows, size=17, gap=None, color=None, anchor="start", weight=400, font=FONT):
        gap = gap or int(size * 1.35)
        for i, r in enumerate(rows):
            self.text(x, y + i * gap, r, size=size, color=color, anchor=anchor, weight=weight, font=font)

    def path(self, pts, color, sw=3, dash=None, arrow=None, arrow_start=False, rounded=True):
        d = "M " + " L ".join(f"{px},{py}" for px, py in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        me = f' marker-end="url(#ar_{arrow})"' if arrow else ""
        ms = f' marker-start="url(#as_{arrow})"' if (arrow and arrow_start) else ""
        lj = ' stroke-linejoin="round" stroke-linecap="round"' if rounded else ""
        self.items.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da}{me}{ms}{lj}/>')

    def circle(self, x, y, r, fill, stroke=None, sw=2):
        s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.items.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"{s}/>')

    def gnd(self, x, y, color=None):
        """Simbolo de tierra con la punta en (x, y)."""
        color = color or C["gnd"]
        self.path([(x, y), (x, y + 10)], color, 2.5)
        self.path([(x - 12, y + 10), (x + 12, y + 10)], color, 2.5)
        self.path([(x - 7, y + 16), (x + 7, y + 16)], color, 2.5)
        self.path([(x - 3, y + 22), (x + 3, y + 22)], color, 2.5)

    def flag(self, x, y, s, color, side="right", size=16):
        """Etiqueta de red (net label) en forma de bandera, anclada en (x, y)."""
        w = int(len(s) * size * 0.6) + 18
        h = size + 10
        if side == "right":
            x0 = x
            pts = [(x0, y), (x0 + 8, y - h / 2), (x0 + w, y - h / 2), (x0 + w, y + h / 2), (x0 + 8, y + h / 2)]
            tx = x0 + 8 + (w - 8) / 2
        else:
            x0 = x - w
            pts = [(x, y), (x - 8, y - h / 2), (x0, y - h / 2), (x0, y + h / 2), (x - 8, y + h / 2)]
            tx = x0 + (w - 8) / 2
        d = "M " + " L ".join(f"{px},{py}" for px, py in pts) + " Z"
        self.items.append(f'<path d="{d}" fill="#FFFFFF" stroke="{color}" stroke-width="2"/>')
        self.text(tx, y + size * 0.36, s, size=size, color=color, anchor="middle", weight=600)
        return w

    def box(self, x, y, w, h, title, rows=(), color=None, fill="#FFFFFF", size=17, title_size=20,
            dash=None, sub=None, rx=12):
        color = color or C["ink"]
        self.rect(x, y, w, h, fill=fill, stroke=color, sw=2.5, rx=rx, dash=dash)
        ty = y + 30
        self.text(x + w / 2, ty, title, size=title_size, weight=700, anchor="middle", color=C["ink"])
        if sub:
            ty += int(size * 1.3)
            self.text(x + w / 2, ty, sub, size=size - 1, anchor="middle", color=C["muted"])
        for i, r in enumerate(rows):
            self.text(x + w / 2, ty + (i + 1) * int(size * 1.35), r, size=size, anchor="middle")

    def save(self, path):
        markers = []
        cols = dict(C)
        for name, col in cols.items():
            markers.append(
                f'<marker id="ar_{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>')
            markers.append(
                f'<marker id="as_{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>')
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}"><defs>{"".join(markers)}</defs>')
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + "\n".join(self.items) + "</svg>")
