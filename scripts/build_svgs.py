"""
Builds every branded SVG in /assets.

TYPOGRAPHY — Kallisto only
  Put your licensed Kallisto files (.otf / .ttf) in  fonts/  next to this
  folder, e.g. fonts/Kallisto-Bold.otf, fonts/Kallisto-BoldItalic.otf ...
  The script then converts every word into vector outlines, so GitHub shows
  real Kallisto and the font file itself is never published.
  fonts/ is git-ignored: never commit the font files (licence).
  Without fonts/ the SVGs fall back to <text font-family="Kallisto">.

CULTURE — Imigongo
  The geometric black / red / white art of Kirehe in eastern Rwanda.
  Used as an animated band in the header, section dividers, card tops,
  diamond timeline nodes and the footer.

Run:  python3 scripts/build_svgs.py
All animation is SMIL (works inside GitHub's <img> sandbox: no JS, no web fonts).
Everything is visible even where animation is switched off.
"""
import math
import os
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT_DIR = Path(os.environ.get("KALLISTO_DIR", ROOT / "fonts"))
OUT.mkdir(exist_ok=True)

# ---- palette: Imigongo black, ochre red, bone white + hill green -------
INK = "#100E0C"
INK_2 = "#1A1714"
LINE = "#2E2924"
BONE = "#EFE7D8"
MUTED = "#A39887"
OCHRE = "#C4502C"
GREEN = "#3FB27F"
SUN = "#E2A63B"

FALLBACK = "Kallisto,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"


# ---- Kallisto typesetting ----------------------------------------------
class Type:
    """Sets text in Kallisto as outlines when the font files are present."""

    WEIGHTS = ["thin", "light", "book", "regular", "medium", "bold", "heavy", "black"]

    def __init__(self, font_dir):
        self.fonts = {}
        files = sorted([*font_dir.glob("*.otf"), *font_dir.glob("*.ttf")]) if font_dir.exists() else []
        if files:
            from fontTools.ttLib import TTFont
            for f in files:
                stem = f.stem.lower().replace(" ", "").replace("_", "-")
                italic = "italic" in stem or "oblique" in stem
                weight = next((w for w in self.WEIGHTS if w in stem.replace("italic", "")), "regular")
                self.fonts[(weight, italic)] = TTFont(f)
        self.outlined = bool(self.fonts)

    def _font(self, weight, italic):
        if (weight, italic) in self.fonts:
            return self.fonts[(weight, italic)]
        order = sorted(self.WEIGHTS, key=lambda w: abs(self.WEIGHTS.index(w) - self.WEIGHTS.index(weight)))
        for pref_italic in (italic, not italic):
            for w in order:
                if (w, pref_italic) in self.fonts:
                    return self.fonts[(w, pref_italic)]
        raise KeyError("no fonts loaded")

    def width(self, s, size, weight="regular", italic=False, ls=0.0):
        if not self.outlined:
            return len(s) * size * (0.6 if weight in ("bold", "heavy", "black") else 0.56) + ls * (len(s) - 1)
        f = self._font(weight, italic)
        upm = f["head"].unitsPerEm
        cmap, hmtx = f.getBestCmap(), f["hmtx"]
        adv = sum(hmtx[cmap.get(ord(c), ".notdef")][0] for c in s)
        return adv * size / upm + ls * (len(s) - 1)

    def text(self, s, x, y, size, fill, weight="regular", italic=False, anchor="start", ls=0.0, extra="", fit=False):
        w = self.width(s, size, weight, italic, ls)
        x0 = x - (w if anchor == "end" else w / 2 if anchor == "middle" else 0)
        if not self.outlined:
            fw = {"thin": 200, "light": 300, "book": 400, "regular": 400, "medium": 500,
                  "bold": 700, "heavy": 800, "black": 900}[weight]
            style = ' font-style="italic"' if italic else ""
            spacing = f' letter-spacing="{ls}"' if ls else ""
            if fit:  # pin width so animated clips/cursors line up with any fallback font
                spacing += f' textLength="{w:.1f}" lengthAdjust="spacingAndGlyphs"'
            return (f'<text x="{x0:.1f}" y="{y:.1f}" font-family="{FALLBACK}" font-size="{size}" '
                    f'font-weight="{fw}"{style}{spacing} fill="{fill}" {extra}>{escape(s)}</text>')
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        f = self._font(weight, italic)
        gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
        k = size / f["head"].unitsPerEm
        pen = SVGPathPen(gs)
        cx = x0
        for c in s:
            g = cmap.get(ord(c), ".notdef")
            gs[g].draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
            cx += hmtx[g][0] * k + ls
        d = pen.getCommands()
        return f'<path d="{d}" fill="{fill}" {extra}><title>{escape(s)}</title></path>' if d else ""


T = Type(FONT_DIR)


# ---- primitives --------------------------------------------------------
def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{body}</svg>\n')


def panel(w, h, r=18):
    return f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="{r}" fill="{INK}" stroke="{LINE}"/>'


def chip(x, y, label, size=13):
    w = T.width(label, size, "medium") + 24
    h = size + 15
    return (f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="5" fill="{INK_2}" stroke="{LINE}"/>'
            + T.text(label, x + w / 2, y + h / 2 + size * 0.36, size, BONE, "medium", anchor="middle")), w


def pts(p):
    return " ".join(f"{a:.1f},{b:.1f}" for a, b in p)


# ---- Imigongo ----------------------------------------------------------
def imigongo_tile(x, h, P, idx):
    """One Imigongo unit: concentric diamond flanked by stepped triangles."""
    cx, cy = x + P / 2, h / 2
    out = []
    # stepped triangles at the tile seams (top pointing down, bottom pointing up)
    for k, col in enumerate([OCHRE, INK, BONE]):
        s = 1 - k * 0.33
        hw, hh = P * 0.22 * s, h * 0.34 * s
        out.append(f'<polygon points="{pts([(x-hw,0),(x+hw,0),(x,hh)])}" fill="{col}"/>')
        out.append(f'<polygon points="{pts([(x-hw,h),(x+hw,h),(x,h-hh)])}" fill="{col}"/>')
    # concentric ridged diamond
    ring = [BONE, OCHRE, INK, BONE, OCHRE]
    for k, col in enumerate(ring):
        s = 1 - k * 0.19
        a, b = (P / 2 - 7) * s, (h / 2 - 5) * s
        out.append(f'<polygon points="{pts([(cx,cy-b),(cx+a,cy),(cx,cy+b),(cx-a,cy)])}" fill="{col}"/>')
    # heart of the diamond breathes ochre <-> bone, staggered along the band
    a, b = (P / 2 - 7) * 0.12, (h / 2 - 5) * 0.12
    out.append(
        f'<polygon points="{pts([(cx,cy-b),(cx+a,cy),(cx,cy+b),(cx-a,cy)])}" fill="{BONE}">'
        f'<animate attributeName="fill" values="{BONE};{OCHRE};{BONE}" dur="4s" '
        f'begin="{(idx % 6) * 0.66:.2f}s" repeatCount="indefinite"/></polygon>')
    return "".join(out)


def imigongo_band(width, h, P=None, speed=18, uid="b"):
    """Seamless band that drifts sideways like woven relief catching light."""
    P = P or h * 1.6
    n = math.ceil(width / P) + 2
    tiles = "".join(imigongo_tile(i * P, h, P, i) for i in range(n))
    sweep = (f'<linearGradient id="{uid}g" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
             f'<stop offset="0.5" stop-color="#fff" stop-opacity="0.16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    return (
        f'<defs>{sweep}<clipPath id="{uid}c"><rect width="{width}" height="{h}"/></clipPath></defs>'
        f'<g clip-path="url(#{uid}c)"><rect width="{width}" height="{h}" fill="{INK}"/>'
        f'<g>{tiles}<animateTransform attributeName="transform" type="translate" from="0 0" to="{-P:.1f} 0" '
        f'dur="{speed}s" repeatCount="indefinite"/></g>'
        f'<rect x="{-width*0.4}" y="0" width="{width*0.4}" height="{h}" fill="url(#{uid}g)">'
        f'<animate attributeName="x" values="{-width*0.4};{width};{width}" keyTimes="0;0.55;1" dur="7s" repeatCount="indefinite"/></rect>'
        f'<line x1="0" y1="0.75" x2="{width}" y2="0.75" stroke="{OCHRE}" stroke-width="1.5"/>'
        f'<line x1="0" y1="{h-0.75}" x2="{width}" y2="{h-0.75}" stroke="{OCHRE}" stroke-width="1.5"/></g>'
    )


def zigzag(width, y, h=10, P=20, colors=(OCHRE, BONE)):
    """Thin Imigongo tooth edge for card tops."""
    out = []
    for i in range(int(width / P) + 1):
        x = i * P
        out.append(f'<polygon points="{pts([(x,y),(x+P,y),(x+P/2,y+h)])}" fill="{colors[i % 2]}"/>')
    return "".join(out)


def hills(x0, x1, base_y, count, gap):
    """Ridgelines: u Rwanda rw'imisozi igihumbi, the land of a thousand hills."""
    paths = []
    for i in range(count):
        y0 = base_y + i * gap
        p = []
        for k in range(61):
            t = k / 60
            x = x0 + (x1 - x0) * t
            y = (y0 - 38 * math.sin(t * math.pi * 1.6 + i * 0.55)
                 - 18 * math.sin(t * math.pi * 4.1 + i * 0.9) - 10 * i * math.sin(t * math.pi))
            p.append(f"{x:.1f},{y:.1f}")
        paths.append("M" + " L".join(p))
    return paths


# ---- 1. hero -----------------------------------------------------------
def hero():
    W, H, BAND = 1200, 470, 70
    b = [f'<defs><clipPath id="pc"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18"/></clipPath>'
         f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{LINE}"/></pattern>'
         '<linearGradient id="fade" x1="0" x2="1"><stop offset="0.38" stop-color="#fff" stop-opacity="0"/>'
         '<stop offset="0.75" stop-color="#fff" stop-opacity="1"/></linearGradient>'
         f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask></defs>',
         panel(W, H),
         f'<g clip-path="url(#pc)"><rect width="{W}" height="{H}" fill="url(#dots)" opacity="0.6"/>']

    # sun + hills
    b.append(f'<g mask="url(#m)"><circle cx="1010" cy="140" r="54" fill="none" stroke="{SUN}" stroke-width="1.5">'
             '<animate attributeName="r" values="54;58;54" dur="6s" repeatCount="indefinite"/></circle>'
             f'<circle cx="1010" cy="140" r="5" fill="{SUN}"/>')
    for i, d in enumerate(hills(380, 1200, 250, 7, 20)):
        col, L = (OCHRE if i == 2 else GREEN), 1800
        b.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{1.6 if i == 2 else 1.2}" opacity="{0.95-i*0.1:.2f}" '
                 f'stroke-dasharray="{L}" stroke-dashoffset="0">'
                 f'<animate attributeName="stroke-dashoffset" from="{L}" to="0" dur="{2.2+0.18*i:.2f}s" fill="freeze" '
                 'calcMode="spline" keySplines="0.2 0.7 0.2 1" keyTimes="0;1"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;-14 3;0 0" dur="{9+i}s" repeatCount="indefinite"/></path>')
    b.append("</g>")

    # Imigongo band along the bottom
    b.append(f'<g transform="translate(0,{H-BAND})">{imigongo_band(W, BAND, uid="hb")}</g></g>')

    # type
    b.append(T.text("MURAHO! — SOFTWARE ENGINEER · KIGALI, RWANDA", 64, 74, 14, OCHRE, "medium", ls=2.2))
    b.append(T.text("Munezero Ntaganira", 62, 150, 58, BONE, "bold"))
    b.append(T.text("Michel.", 62, 216, 58, GREEN, "bold", italic=True))

    phrases = ["building websites for growing businesses",
               "shipping web apps, dashboards & APIs",
               "turning messy data into decisions"]
    size, tx, ty, cycle = 21, 92, 276, 4.0
    total = cycle * len(phrases)
    b.append(T.text("→", 64, ty, size, OCHRE, "bold"))
    for i, p in enumerate(phrases):
        w = T.width(p, size)
        s, te, he, gone = [(i * cycle + o) / total for o in (0, 1.6, 3.3, 3.7)]
        kt = sorted({0, s, te, he, gone, 1})
        m = {0: 0, s: 0, te: w, he: w, gone: 0, 1: 0}
        vals = ";".join(f"{m[k]:.1f}" for k in kt)
        keys = ";".join(f"{k:.4f}" for k in kt)
        b.append(
            f'<clipPath id="t{i}"><rect x="{tx}" y="{ty-26}" height="36" width="{w if i == 0 else 0:.1f}">'
            f'<animate attributeName="width" values="{vals}" keyTimes="{keys}" dur="{total}s" repeatCount="indefinite"/></rect></clipPath>'
            f'<g clip-path="url(#t{i})">{T.text(p, tx, ty, size, BONE, fit=True)}</g>'
            f'<rect x="{tx}" y="{ty-19}" width="3" height="24" fill="{GREEN}" opacity="0">'
            f'<animate attributeName="x" values="{";".join(f"{tx+m[k]+3:.1f}" for k in kt)}" keyTimes="{keys}" dur="{total}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{";".join("1" if s <= k < gone else "0" for k in kt)}" keyTimes="{keys}" '
            f'dur="{total}s" repeatCount="indefinite" calcMode="discrete"/></rect>')

    pill_w = T.width("Available for freelance projects", 15, "medium") + 60
    b.append(f'<rect x="64" y="314" width="{pill_w:.1f}" height="38" rx="6" fill="{INK_2}" stroke="{LINE}"/>'
             f'<circle cx="88" cy="333" r="9" fill="{GREEN}" opacity="0.25">'
             '<animate attributeName="r" values="5;11;5" dur="2s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0.5;0;0.5" dur="2s" repeatCount="indefinite"/></circle>'
             f'<circle cx="88" cy="333" r="5" fill="{GREEN}"/>'
             + T.text("Available for freelance projects", 106, 338, 15, BONE, "medium"))
    b.append(T.text("01°57′S  30°04′E", W - 40, H - BAND - 22, 12, MUTED, "medium", anchor="end", ls=1))
    return svg(W, H, "".join(b), "Munezero Ntaganira Michel — software engineer in Kigali, Rwanda")


# ---- 2. divider --------------------------------------------------------
def divider():
    W, H = 1200, 34
    return svg(W, H, f'<defs><clipPath id="dc"><rect width="{W}" height="{H}" rx="6"/></clipPath></defs>'
               f'<g clip-path="url(#dc)">{imigongo_band(W, H, P=56, speed=14, uid="dv")}</g>',
               "Imigongo pattern divider")


# ---- 3. process --------------------------------------------------------
STEPS = [("Discover", "Goals, users", "and budget"),
         ("Plan", "Scope, timeline", "and wireframes"),
         ("Build", "Regular demos", "you can click"),
         ("Launch", "Deploy, domain", "and analytics"),
         ("Support", "Fixes, updates", "and growth")]


def process():
    W, H, dur = 1200, 300, 7
    b = [panel(W, H),
         T.text("HOW A PROJECT RUNS", 48, 58, 13, OCHRE, "medium", ls=2.2),
         T.text("One point of contact, from brief to launch", W - 48, 58, 14, MUTED, anchor="end")]
    n = len(STEPS)
    xs = [140 + i * (W - 280) / (n - 1) for i in range(n)]
    cy, span = 128, xs[-1] - xs[0]
    b.append(f'<line x1="{xs[0]}" y1="{cy}" x2="{xs[-1]}" y2="{cy}" stroke="{LINE}" stroke-width="2" stroke-dasharray="6 6"/>'
             f'<line x1="{xs[0]}" y1="{cy}" x2="{xs[-1]}" y2="{cy}" stroke="{OCHRE}" stroke-width="2" stroke-dasharray="{span}" stroke-dashoffset="{span}">'
             f'<animate attributeName="stroke-dashoffset" values="{span};0;0;{span}" keyTimes="0;0.7;0.92;1" dur="{dur}s" repeatCount="indefinite"/></line>')
    for i, (name, l1, l2) in enumerate(STEPS):
        x, t = xs[i], 0.7 * i / (n - 1)
        kt = sorted({0, t, 0.92, 1})
        lit = {0: t == 0, t: True, 0.92: True, 1: False}
        keys = ";".join(f"{k:.3f}" for k in kt)
        # Imigongo diamond node: three nested rhombi
        for k, (r, base, on) in enumerate([(22, INK_2, OCHRE), (14, INK, INK), (7, LINE, BONE)]):
            poly = pts([(x, cy - r), (x + r, cy), (x, cy + r), (x - r, cy)])
            anim = ("" if base == on else
                    f'<animate attributeName="fill" values="{";".join(on if lit[q] else base for q in kt)}" keyTimes="{keys}" '
                    f'dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/>')
            stroke = f' stroke="{LINE}" stroke-width="1.5"' if k == 0 else ""
            b.append(f'<polygon points="{poly}" fill="{base}"{stroke}>{anim}</polygon>')
        b.append(T.text(f"0{i+1}", x, cy + 54, 12, OCHRE, "bold", anchor="middle", ls=1)
                 + T.text(name, x, cy + 84, 23, BONE, "bold", anchor="middle")
                 + T.text(l1, x, cy + 111, 14, MUTED, anchor="middle")
                 + T.text(l2, x, cy + 130, 14, MUTED, anchor="middle"))
    return svg(W, H, "".join(b), "Process: discover, plan, build, launch, support")


# ---- 4. project cards --------------------------------------------------
PROJECTS = [
    ("wizzy-safaris", "Wizzy Safaris Africa", "Website for a safari and travel", "company in East Africa.", ["TypeScript", "Web"], True),
    ("thrive-tractor", "Thrive Rwanda Tractor", "Web platform for tractor services", "supporting Rwandan farmers.", ["TypeScript", "Web"], True),
    ("water-analyzer", "Smart Water Analyzer", "Analyses water quality and", "detects leakage from sensor data.", ["Python", "ML", "Jupyter"], True),
    ("imotrak", "imoTrak API", "Backend service powering the", "imoTrak tracking platform.", ["TypeScript", "Node", "REST"], True),
    ("academic-records", "Academic Records", "Marks management for deans, heads", "of department, lecturers, students.", ["HTML", "CSS", "JS"], False),
    ("unismart", "UniSmart Attendance", "Class attendance system", "built for universities.", ["TypeScript", "Web"], False),
]


def card(idx, slug, title, l1, l2, stack, live):
    W, H = 600, 240
    b = [f'<defs><clipPath id="cc"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14"/></clipPath></defs>',
         panel(W, H, 14), f'<g clip-path="url(#cc)">{zigzag(W, 0)}</g>',
         T.text(f"0{idx}", 32, 58, 13, MUTED, "bold", ls=1)]
    if live:
        b.append(f'<rect x="{W-112}" y="38" width="80" height="28" rx="5" fill="{INK_2}" stroke="{LINE}"/>'
                 f'<circle cx="{W-94}" cy="52" r="4" fill="{GREEN}"><animate attributeName="opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/></circle>'
                 + T.text("LIVE", W - 82, 56.5, 12, BONE, "bold", ls=1))
    else:
        b.append(f'<rect x="{W-112}" y="38" width="80" height="28" rx="5" fill="none" stroke="{LINE}"/>'
                 + T.text("CODE", W - 72, 56.5, 12, MUTED, "bold", anchor="middle", ls=1))
    b.append(T.text(title, 30, 110, 29, BONE, "bold") + T.text(l1, 32, 142, 15.5, MUTED) + T.text(l2, 32, 164, 15.5, MUTED))
    x = 32
    for s in stack:
        c, w = chip(x, 190, s, 12)
        b.append(c)
        x += w + 8
    b.append(f'<g transform="translate({W-58},{H-58})" stroke="{OCHRE}" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M6 22 L22 6 M10 6 H22 V18"/><animateTransform attributeName="transform" type="translate" '
             f'values="{W-58} {H-58};{W-54} {H-62};{W-58} {H-58}" dur="2.6s" repeatCount="indefinite"/></g>')
    return svg(W, H, "".join(b), f"{title} — {l1} {l2}")


# ---- 5. stack ----------------------------------------------------------
STACK = [("Frontend", ["TypeScript", "JavaScript", "React", "HTML5", "CSS3"]),
         ("Backend", ["NestJS", "Node.js", "Java", "Spring Boot", "REST APIs"]),
         ("Data & AI", ["Python", "Jupyter", "Machine learning", "Classification"]),
         ("Foundations", ["C", "C++", "Git", "Linux", "Sockets"])]


def stack():
    W = 1200
    H = 96 + max(len(i) for _, i in STACK) * 42 + 20
    b = [panel(W, H)]
    col_w = (W - 96) / len(STACK)
    for i, (head, items) in enumerate(STACK):
        x = 48 + i * col_w
        b.append(T.text(head.upper(), x, 60, 13, OCHRE, "medium", ls=2.2)
                 + f'<line x1="{x}" y1="74" x2="{x+col_w-28}" y2="74" stroke="{LINE}"/>')
        for j, item in enumerate(items):
            b.append(chip(x, 92 + j * 42, item, 13)[0])
    return svg(W, H, "".join(b), "Toolkit: " + "; ".join(f"{h}: {', '.join(it)}" for h, it in STACK))


# ---- 6. footer ---------------------------------------------------------
def footer():
    W, H, BAND = 1200, 250, 44
    b = [f'<defs><clipPath id="fc"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18"/></clipPath></defs>',
         panel(W, H), f'<g clip-path="url(#fc)">{imigongo_band(W, BAND, P=64, speed=16, uid="fb")}</g>',
         T.text("MURAKOZE — THANK YOU FOR VISITING", W / 2, 102, 13, OCHRE, "medium", anchor="middle", ls=2.2),
         T.text("Have a project in mind?", W / 2, 152, 38, BONE, "bold", anchor="middle"),
         T.text("munezerontaganiramichel2000@gmail.com  →", W / 2, 196, 18, GREEN, "medium", anchor="middle")]
    return svg(W, H, "".join(b), "Murakoze. Have a project in mind? Email munezerontaganiramichel2000@gmail.com")


if __name__ == "__main__":
    for old in OUT.glob("*.svg"):
        old.unlink()
    files = {"hero.svg": hero(), "divider.svg": divider(), "process.svg": process(),
             "stack.svg": stack(), "footer.svg": footer()}
    for i, p in enumerate(PROJECTS, 1):
        files[f"card-{p[0]}.svg"] = card(i, *p)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    mode = "Kallisto outlines" if T.outlined else "fallback <text> (add Kallisto files to fonts/ for outlines)"
    print(f"wrote {len(files)} SVGs · typography: {mode}")
