"""Build assets/banner-light.svg and assets/banner-dark.svg.

The banner is a spread from lscaturchio.xyz (folio, text, margin; see DESIGN.md
in that repo): paper, Forest Ink in Lorenzo Hand, Source Serif 4 for the
statement, Public Sans for the labels, glosses on an ochre rule.

Text is drawn as outlines so the SVG needs no web fonts: GitHub shows README
images through <img>, which cannot load fonts from anywhere.

To rebuild, put these TTFs in scripts/fonts/ (gitignored):
  LorenzoHand-Bold.ttf  from lscaturchio.xyz src/app/fonts (woff2 to ttf)
  source-serif-4-latin-400-normal.ttf and public-sans-latin-{600,700}-normal.ttf
                        from @fontsource (woff2 to ttf)
then: pip install fonttools brotli uharfbuzz && python3 scripts/banner.py assets
"""

import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONTS = Path(__file__).parent / "fonts"


class Face:
    def __init__(self, name):
        path = FONTS / name
        self.tt = TTFont(path)
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        blob = hb.Blob.from_file_path(str(path))
        self.hbfont = hb.Font(hb.Face(blob))

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True, "liga": True})
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text, size, tracking=0.0):
        infos, pos = self.shape(text)
        s = size / self.upem
        return sum(p.x_advance * s + tracking * size for p in pos) - tracking * size

    def path(self, text, x, y, size, tracking=0.0):
        """SVG path data for text with its baseline at (x, y)."""
        infos, pos = self.shape(text)
        s = size / self.upem
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        cx = x
        for info, p in zip(infos, pos):
            name = self.order[info.codepoint]
            gx = cx + p.x_offset * s
            gy = y - p.y_offset * s
            self.gs[name].draw(TransformPen(pen, (s, 0, 0, -s, gx, gy)))
            cx += p.x_advance * s + tracking * size
        return pen.getCommands()


HAND = Face("LorenzoHand-Bold.ttf")
SERIF = Face("source-serif-4-latin-400-normal.ttf")
LABEL = Face("public-sans-latin-600-normal.ttf")
REF = Face("public-sans-latin-700-normal.ttf")

THEMES = {
    "light": dict(
        paper="#f6f4ee", ink="#1a1f23", muted="#4e555f", forest="#184e35",
        ochre="#795a25", grain_opacity="0.05", grain_tone="0",
    ),
    "dark": dict(
        paper="#111317", ink="#fafafa", muted="#abb0ba", forest="#42a979",
        ochre="#d3ac69", grain_opacity="0.035", grain_tone="1",
    ),
}

W, H = 1600, 468
TOP = 84  # the column rules
RULE = 4  # 2px on the site; the banner shows at about half size
LABEL_SIZE = 19
LABEL_TRACK = 0.14

# Columns: folio, text, margin (the site's spread at 84rem, scaled)
FOLIO_X, FOLIO_W = 72, 168
TEXT_X, TEXT_W = 296, 770
MARGIN_X, MARGIN_W = 1122, 406


def label(face, text, x, y, fill):
    return f'<path fill="{fill}" d="{face.path(text.upper(), x, y, LABEL_SIZE, LABEL_TRACK)}"/>'


def banner(t):
    out = []
    a = out.append
    a(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"'
        f' role="img" aria-labelledby="title desc">'
    )
    a("<title id=\"title\">Hey, I'm Lorenzo Scaturchio</title>")
    a(
        '<desc id="desc">I build AI and web tools that show their sources, and I write essays'
        " about technology, attention and work at lscaturchio.xyz.</desc>"
    )
    # The hand writes in from the left, as headings do on the site. The
    # animation only starts from a clipped state (fill-mode backwards), so a
    # viewer that ignores CSS shows the finished banner.
    a(
        "<style>"
        ".ink{animation:write 900ms cubic-bezier(0.22,1,0.36,1) backwards}"
        ".ink.l2{animation-duration:1100ms;animation-delay:350ms}"
        ".gloss{animation:settle 500ms cubic-bezier(0.22,1,0.36,1) backwards}"
        ".g2{animation-delay:150ms}.g3{animation-delay:300ms}"
        "@keyframes write{from{clip-path:inset(-20% 100% -20% 0)}to{clip-path:inset(-20% 0 -20% 0)}}"
        "@keyframes settle{from{opacity:0}to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.ink,.gloss{animation:none}}"
        "</style>"
    )
    a(
        '<defs><filter id="grain" x="0" y="0" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" stitchTiles="stitch"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 {g} 0 0 0 0 {g} 0 0 0 0 {g} 0 0 0 1.2 -0.25"/>'.format(
            g=t["grain_tone"]
        )
        + "</filter></defs>"
    )
    a(f'<rect width="{W}" height="{H}" fill="{t["paper"]}"/>')
    a(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="{t["grain_opacity"]}"/>')

    # Column rules: Forest Ink over the folio and the margin, Ink over the text.
    a(f'<rect x="{FOLIO_X}" y="{TOP}" width="{FOLIO_W}" height="{RULE}" fill="{t["forest"]}"/>')
    a(f'<rect x="{TEXT_X}" y="{TOP}" width="{TEXT_W}" height="{RULE}" fill="{t["ink"]}"/>')
    a(f'<rect x="{MARGIN_X}" y="{TOP}" width="{MARGIN_W}" height="{RULE}" fill="{t["forest"]}"/>')

    # Folio
    fy = TOP + RULE + 34
    a(label(LABEL, "gr8monk3ys", FOLIO_X, fy, t["muted"]))
    a(label(LABEL, "Los Angeles", FOLIO_X, fy + 30, t["muted"]))

    # Text column: the greeting in the hand, then the statement in the serif.
    hand = 92
    l1 = TOP + RULE + 22 + hand * 0.82
    l2 = l1 + hand * 1.04
    a(f'<path class="ink" fill="{t["forest"]}" d="{HAND.path("Hey, I’m", TEXT_X - 2, l1, hand, -0.02)}"/>')
    a(
        f'<path class="ink l2" fill="{t["forest"]}"'
        f' d="{HAND.path("Lorenzo Scaturchio", TEXT_X - 2, l2, hand, -0.02)}"/>'
    )

    serif = 31
    s1 = l2 + 78
    s2 = s1 + serif * 1.55
    ref = 17

    def statement(text, y, note):
        a(f'<path fill="{t["ink"]}" d="{SERIF.path(text, TEXT_X, y, serif)}"/>')
        end = TEXT_X + SERIF.width(text, serif)
        a(f'<path fill="{t["forest"]}" d="{REF.path(note, end + 2, y - serif * 0.42, ref)}"/>')
        return end + 2 + REF.width(note, ref)

    end = statement("I build AI and web tools that show their sources", s1, "1")
    a(f'<path fill="{t["ink"]}" d="{SERIF.path(",", end + 1, s1, serif)}"/>')
    end = statement("and I write about technology, attention and work", s2, "2")
    a(f'<path fill="{t["ink"]}" d="{SERIF.path(".", end + 1, s2, serif)}"/>')

    # Margin: glosses on an ochre rule, label over a line in the hand.
    gloss_hand = 34
    gy = TOP + RULE + 34
    glosses = [
        ("1 · Building", "blog-AI & merge-gate"),
        ("2 · Essays", "lscaturchio.xyz"),
        ("Homelab", "K3s on Arch"),
    ]
    step = 108
    for i, (lab, text) in enumerate(glosses):
        top = gy + i * step
        x = MARGIN_X + 18
        a(f'<g class="gloss g{i + 1}">')
        a(f'<rect x="{MARGIN_X}" y="{top - LABEL_SIZE - 2}" width="2" height="{LABEL_SIZE + 2 + 18 + gloss_hand}" fill="{t["ochre"]}"/>')
        a(label(LABEL, lab, x, top, t["ochre"]))
        a(f'<path fill="{t["forest"]}" d="{HAND.path(text, x, top + 14 + gloss_hand * 0.92, gloss_hand)}"/>')
        a("</g>")

    a("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (dest / f"banner-{name}.svg").write_text(banner(theme))
        print(dest / f"banner-{name}.svg")
