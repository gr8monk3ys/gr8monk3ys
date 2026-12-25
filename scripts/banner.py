"""Build assets/banner-light.svg and assets/banner-dark.svg.

The banner is the home page of lscaturchio.xyz: my name in Lorenzo Hand, one
line of Ysabeau, and the letter wheel with one stroke spelling the name. The
colours are that repo's theme/theme.css and the stroke is its src/lib/seal.ts.

Text is drawn as outlines so the SVG needs no web fonts: GitHub shows README
images through <img>, which cannot load fonts from anywhere.

To rebuild, put these TTFs in scripts/fonts/ (gitignored):
  LorenzoHand-Bold.ttf      from lscaturchio.xyz theme/fonts (woff2 to ttf)
  Ysabeau-{400,500}.ttf     from Google Fonts
then: pip install fonttools brotli uharfbuzz && python3 scripts/banner.py assets
"""

import sys
import math
import unicodedata
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONTS = Path(__file__).parent / "fonts"
TAU = math.tau
CONS, VOWELS, VR = "BCDFGHJKLMNPQRSTVWXZ", "AEIOUY", 0.46


class Face:
    def __init__(self, name):
        p = FONTS / name
        self.tt = TTFont(p); self.gs = self.tt.getGlyphSet(); self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(p))))

    def shape(self, text):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
        hb.shape(self.hb, b, {"kern": True, "liga": True})
        return b.glyph_infos, b.glyph_positions

    def width(self, text, size):
        return sum(p.x_advance for p in self.shape(text)[1]) * size / self.upem

    def path(self, text, x, y, size, anchor="start"):
        if anchor != "start":
            x -= self.width(text, size) * (0.5 if anchor == "middle" else 1)
        s = size / self.upem
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for i, p in zip(*self.shape(text)):
            self.gs[self.order[i.codepoint]].draw(
                TransformPen(pen, (s, 0, 0, -s, x + p.x_offset * s, y - p.y_offset * s)))
            x += p.x_advance * s
        return pen.getCommands()


HAND, BODY, BODY_M = Face("LorenzoHand-Bold.ttf"), Face("Ysabeau-400.ttf"), Face("Ysabeau-500.ttf")


def ring(letters, r, off):
    n = len(letters)
    return {l: (math.cos(a) * r, math.sin(a) * r)
            for i, l in enumerate(letters) for a in [(i + off) / n * TAU - TAU / 4]}


WHEEL = {**ring(CONS, 1, 0), **ring(VOWELS, VR, 0.5)}


def letters_of(t):
    t = unicodedata.normalize("NFD", t).upper()
    return [l for l in dict.fromkeys(t) if l in WHEEL]


def seal(text):
    ps = [WHEEL[l] for l in letters_of(text)]
    a, b = ps[0], ps[1]
    out = math.atan2(b[1] - a[1], b[0] - a[0])
    circ = [(a[0] + math.cos(out + TAU * i / 51) * .085, a[1] + math.sin(out + TAU * i / 51) * .085) for i in range(52)]
    l, k = ps[-1], ps[-2]
    ac = math.atan2(l[1] - k[1], l[0] - k[0]) + TAU / 4
    dx, dy = math.cos(ac) * .12, math.sin(ac) * .12
    return circ + ps[1:] + [(l[0] + dx, l[1] + dy), (l[0] - dx, l[1] - dy)]


def d(pts, cx=0, cy=0, r=1):
    return "".join(f"{'L' if i else 'M'}{cx + x * r:.1f} {cy + y * r:.1f}" for i, (x, y) in enumerate(pts))


DAY = dict(paper="#f6f9f5", card="#fcfefc", ink="#10271b", muted="#49614f", green="#184e35", hair="#cad7cf", faint="#9eb3a5", disc="#dfeae1")
NIGHT = dict(paper="#113324", card="#0c291c", ink="#f2f9f3", muted="#b4d1be", green="#d3f1dc", hair="#3c5d4c", faint="#78a189", disc="#1c4331")


def wheel(t, cx, cy, r, word, uid="w", stroke=.026, letter=.13, anim=""):
    lit = set(letters_of(word)); o = []
    pos = {l: (x * (1.26 if l in VOWELS else 1.17), y * (1.26 if l in VOWELS else 1.17)) for l, (x, y) in WHEEL.items()}
    o.append(f'<mask id="{uid}" maskUnits="userSpaceOnUse" x="{cx-1.4*r:.0f}" y="{cy-1.4*r:.0f}" width="{2.8*r:.0f}" height="{2.8*r:.0f}">'
             f'<rect x="{cx-1.4*r:.0f}" y="{cy-1.4*r:.0f}" width="{2.8*r:.0f}" height="{2.8*r:.0f}" fill="#fff"/>'
             + "".join(f'<circle cx="{cx+pos[v][0]*r:.1f}" cy="{cy+pos[v][1]*r:.1f}" r="{.095*r:.1f}"/>' for v in VOWELS) + "</mask>")
    for q in (1, VR):
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{q*r:.1f}" fill="none" stroke="{t["hair"]}" stroke-width="{max(1,.007*r):.1f}"/>')
    for l, (x, y) in pos.items():
        o.append(f'<path fill="{t["ink"] if l in lit else t["faint"]}" d="{HAND.path(l, cx+x*r, cy+y*r+letter*r*.34, letter*r, "middle")}"/>')
    o.append(f'<g mask="url(#{uid})"><path class="pen" pathLength="1" fill="none" stroke="{t["green"]}" stroke-width="{stroke*r:.1f}" '
             f'stroke-linecap="round" stroke-linejoin="round" d="{d(seal(word), cx, cy, r)}"/></g>')
    return "".join(o)


def txt(face, s, x, y, size, fill, anchor="start", cls=""):
    return f'<path{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} fill="{fill}" d="{face.path(s, x, y, size, anchor)}"/>'


def svg(w, h, body, title, bg, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
            f'{f"<style>{style}</style>" if style else ""}<rect width="{w}" height="{h}" fill="{bg}"/>{body}</svg>')


NAME = "Lorenzo Scaturchio"
# The stroke draws itself once. A viewer that ignores CSS, or asks for less
# motion, shows the finished line.
STYLE = (
    ".pen{stroke-dasharray:1;animation:draw 3.2s cubic-bezier(.5,0,.2,1) backwards}"
    "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
    "@media (prefers-reduced-motion:reduce){.pen{animation:none}}"
)


def banner(t):
    b = txt(HAND, "Lorenzo", 72, 160, 124, t["green"])
    b += txt(HAND, "Scaturchio", 72, 284, 124, t["green"])
    b += txt(BODY_M, "I build AI and web tools that show their sources,", 76, 362, 36, t["ink"])
    b += txt(BODY_M, "and I write about technology, attention and work.", 76, 408, 36, t["ink"])
    b += wheel(t, 1312, 234, 180, NAME, stroke=0.032, letter=0.14)
    return svg(1600, 468, b, f"{NAME}. I build AI and web tools that show their sources.", t["paper"], STYLE)


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    for name, theme in {"light": DAY, "dark": NIGHT}.items():
        (dest / f"banner-{name}.svg").write_text(banner(theme) + "\n")
        print(dest / f"banner-{name}.svg")
