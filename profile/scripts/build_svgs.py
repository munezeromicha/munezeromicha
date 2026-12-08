"""
Generates every branded SVG in /assets from one palette.
Edit PROJECTS / STACK / STEPS below, then run:  python3 scripts/build_svgs.py
All animation is SMIL (works inside GitHub's <img> sandbox; no JS, no web fonts).
"""
import math
from pathlib import Path
from html import escape

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)

# ---- brand -------------------------------------------------------------
INK = "#0E1412"      # panel background
INK_2 = "#151D1A"    # raised surface
LINE = "#24302B"     # hairlines
PAPER = "#F2EEE4"    # primary text
MUTED = "#8A9A92"    # secondary text
GREEN = "#3FB27F"    # hills / primary accent
AMBER = "#E8B04B"    # sun / secondary accent

SERIF = "'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
MONO_W = 0.6  # monospace glyph width in em; lets us size chips exactly


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title>{body}</svg>\n"
    )


def panel(w, h):
    return (
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" '
        f'fill="{INK}" stroke="{LINE}"/>'
    )


def chip(x, y, label, size=13, color=PAPER, border=LINE, fill=INK_2):
    w = len(label) * size * MONO_W + 22
    h = size + 15
    return (
        f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{border}"/>'
        f'<text x="{x + w/2:.1f}" y="{y + h/2 + size*0.35:.1f}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="{size}" fill="{color}">{escape(label)}</text>'
    ), w


def hills(x0, x1, base_y, count, gap, seed=0.0):
    """Topographic ridgelines - a nod to the land of a thousand hills."""
    paths = []
    for i in range(count):
        pts = []
        y0 = base_y + i * gap
        for k in range(0, 61):
            x = x0 + (x1 - x0) * k / 60
            t = k / 60
            y = (y0
                 - 38 * math.sin(t * math.pi * 1.6 + i * 0.55 + seed)
                 - 18 * math.sin(t * math.pi * 4.1 + i * 0.9 + seed)
                 - 10 * i * math.sin(t * math.pi))
            pts.append(f"{x:.1f},{y:.1f}")
        paths.append("M" + " L".join(pts))
    return paths


# ---- 1. hero -----------------------------------------------------------
def hero():
    W, H = 1200, 420
    b = [panel(W, H)]
    b.append(
        '<defs>'
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1" cy="1" r="1" fill="{LINE}"/></pattern>'
        '<linearGradient id="fade" x1="0" x2="1"><stop offset="0.38" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset="0.75" stop-color="#fff" stop-opacity="1"/></linearGradient>'
        f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
        f'<clipPath id="c"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18"/></clipPath>'
        '</defs>'
    )
    b.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="url(#dots)" opacity="0.6"/>')

    # sun
    b.append(
        f'<g clip-path="url(#c)" mask="url(#m)">'
        f'<circle cx="1010" cy="150" r="54" fill="none" stroke="{AMBER}" stroke-width="1.5" opacity="0.9">'
        '<animate attributeName="r" values="54;58;54" dur="6s" repeatCount="indefinite"/></circle>'
        f'<circle cx="1010" cy="150" r="5" fill="{AMBER}"/>'
    )
    ridges = hills(380, 1200, 250, 8, 22)
    for i, d in enumerate(ridges):
        color = AMBER if i == 2 else GREEN
        op = 0.95 - i * 0.09
        L = 1800
        b.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{1.6 if i == 2 else 1.2}" '
            f'opacity="{op:.2f}" stroke-dasharray="{L}" stroke-dashoffset="0">'
            f'<animate attributeName="stroke-dashoffset" from="{L}" to="0" dur="{2.2+0.18*i:.2f}s" '
            f'begin="0s" fill="freeze" calcMode="spline" keySplines="0.2 0.7 0.2 1" keyTimes="0;1"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;-14 3;0 0" '
            f'dur="{9+i}s" repeatCount="indefinite"/>'
            "</path>"
        )
    b.append("</g>")

    # text block
    b.append(
        f'<text x="64" y="78" font-family="{MONO}" font-size="14" letter-spacing="2" fill="{AMBER}">'
        "SOFTWARE ENGINEER  ·  KIGALI, RWANDA</text>"
        f'<text x="62" y="160" font-family="{SERIF}" font-size="60" fill="{PAPER}">Munezero Ntaganira</text>'
        f'<text x="62" y="228" font-family="{SERIF}" font-size="60" font-style="italic" fill="{GREEN}">Michel.</text>'
    )

    # rotating typed line
    phrases = [
        "building websites for growing businesses",
        "shipping web apps, dashboards & APIs",
        "turning messy data into decisions",
    ]
    size, tx, ty = 20, 92, 290
    cycle = 4.0
    total = cycle * len(phrases)
    b.append(f'<text x="64" y="{ty}" font-family="{MONO}" font-size="{size}" fill="{AMBER}">$</text>')
    for i, p in enumerate(phrases):
        w = len(p) * size * MONO_W
        s = i * cycle / total
        type_end = (i * cycle + 1.6) / total
        hold_end = (i * cycle + 3.3) / total
        gone = (i * cycle + 3.7) / total
        kt = sorted(set([0, s, type_end, hold_end, gone, 1]))
        def vals(on):
            m = {0: 0, s: 0, type_end: on, hold_end: on, gone: 0, 1: 0}
            return ";".join(f"{m[k]:.1f}" for k in kt)
        keytimes = ";".join(f"{k:.4f}" for k in kt)
        b.append(
            f'<clipPath id="t{i}"><rect x="{tx}" y="{ty-24}" height="34" width="{w if i == 0 else 0}">'
            f'<animate attributeName="width" values="{vals(w)}" keyTimes="{keytimes}" dur="{total}s" repeatCount="indefinite"/>'
            "</rect></clipPath>"
            f'<text x="{tx}" y="{ty}" font-family="{MONO}" font-size="{size}" fill="{PAPER}" clip-path="url(#t{i})">{escape(p)}</text>'
            f'<rect x="{tx}" y="{ty-18}" width="11" height="22" fill="{GREEN}" opacity="0">'
            f'<animate attributeName="x" values="{";".join(f"{tx+float(v):.1f}" for v in vals(w).split(";"))}" '
            f'keyTimes="{keytimes}" dur="{total}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{";".join("1" if (s <= k < gone) else "0" for k in kt)}" '
            f'keyTimes="{keytimes}" dur="{total}s" repeatCount="indefinite" calcMode="discrete"/>'
            "</rect>"
        )

    # availability pill
    b.append(
        f'<rect x="64" y="336" width="318" height="38" rx="19" fill="{INK_2}" stroke="{LINE}"/>'
        f'<circle cx="88" cy="355" r="9" fill="{GREEN}" opacity="0.25">'
        '<animate attributeName="r" values="5;11;5" dur="2s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.5;0;0.5" dur="2s" repeatCount="indefinite"/></circle>'
        f'<circle cx="88" cy="355" r="5" fill="{GREEN}"/>'
        f'<text x="106" y="360" font-family="{SANS}" font-size="15" fill="{PAPER}">Available for freelance projects</text>'
    )
    b.append(
        f'<text x="{W-40}" y="{H-34}" text-anchor="end" font-family="{MONO}" font-size="12" '
        f'letter-spacing="1" fill="{MUTED}">01°57′S  30°04′E</text>'
    )
    return svg(W, H, "".join(b), "Munezero Ntaganira Michel — software engineer in Kigali, Rwanda")


# ---- 2. process --------------------------------------------------------
STEPS = [
    ("Discover", "Goals, users", "and budget"),
    ("Plan", "Scope, timeline", "and wireframes"),
    ("Build", "Regular demos", "you can click"),
    ("Launch", "Deploy, domain", "and analytics"),
    ("Support", "Fixes, updates", "and growth"),
]


def process():
    W, H = 1200, 300
    b = [panel(W, H)]
    b.append(
        f'<text x="48" y="58" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{AMBER}">HOW A PROJECT RUNS</text>'
        f'<text x="{W-48}" y="58" text-anchor="end" font-family="{SANS}" font-size="14" fill="{MUTED}">'
        "One point of contact, from brief to launch</text>"
    )
    n = len(STEPS)
    xs = [140 + i * (W - 280) / (n - 1) for i in range(n)]
    cy = 128
    b.append(f'<line x1="{xs[0]}" y1="{cy}" x2="{xs[-1]}" y2="{cy}" stroke="{LINE}" stroke-width="2"/>')
    span = xs[-1] - xs[0]
    dur = 7
    b.append(
        f'<line x1="{xs[0]}" y1="{cy}" x2="{xs[-1]}" y2="{cy}" stroke="{GREEN}" stroke-width="2" '
        f'stroke-dasharray="{span}" stroke-dashoffset="{span}">'
        f'<animate attributeName="stroke-dashoffset" values="{span};0;0;{span}" keyTimes="0;0.7;0.92;1" dur="{dur}s" repeatCount="indefinite"/>'
        "</line>"
    )
    for i, (name, l1, l2) in enumerate(STEPS):
        x = xs[i]
        t = 0.7 * i / (n - 1)
        kt = sorted(set([0, t, 0.92, 1]))
        on = {0: INK_2, t: GREEN, 0.92: GREEN, 1: INK_2}
        if t == 0:
            on[0] = GREEN
        b.append(
            f'<circle cx="{x}" cy="{cy}" r="17" fill="{INK_2}" stroke="{LINE}" stroke-width="2">'
            f'<animate attributeName="stroke" values="{";".join(on[k] if on[k]!=INK_2 else LINE for k in kt)}" '
            f'keyTimes="{";".join(f"{k:.3f}" for k in kt)}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/></circle>'
            f'<circle cx="{x}" cy="{cy}" r="6" fill="{INK_2}">'
            f'<animate attributeName="fill" values="{";".join(on[k] for k in kt)}" '
            f'keyTimes="{";".join(f"{k:.3f}" for k in kt)}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/></circle>'
            f'<text x="{x}" y="{cy+52}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{AMBER}">0{i+1}</text>'
            f'<text x="{x}" y="{cy+82}" text-anchor="middle" font-family="{SERIF}" font-size="24" fill="{PAPER}">{name}</text>'
            f'<text x="{x}" y="{cy+110}" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{MUTED}">{escape(l1)}</text>'
            f'<text x="{x}" y="{cy+130}" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{MUTED}">{escape(l2)}</text>'
        )
    return svg(W, H, "".join(b), "Process: discover, plan, build, launch, support")


# ---- 3. project cards --------------------------------------------------
# (slug, title, line1, line2, stack, live?)
PROJECTS = [
    ("wizzy-safaris", "Wizzy Safaris Africa", "Website for a safari and travel", "company in East Africa.", ["TypeScript", "Web"], True),
    ("thrive-tractor", "Thrive Rwanda Tractor", "Web platform for tractor services", "supporting Rwandan farmers.", ["TypeScript", "Web"], True),
    ("water-analyzer", "Smart Water Analyzer", "Analyses water quality and", "detects leakage from sensor data.", ["Python", "ML", "Jupyter"], True),
    ("imotrak", "imoTrak API", "Backend service powering the", "imoTrak tracking platform.", ["TypeScript", "Node", "REST"], True),
    ("academic-records", "Academic Records", "Marks management for deans, heads", "of department, lecturers, students.", ["HTML", "CSS", "JS"], False),
    ("unismart", "UniSmart Attendance", "Class attendance system", "built for universities.", ["TypeScript", "Web"], False),
]


def card(idx, slug, title, l1, l2, stack, live):
    W, H = 600, 230
    b = [panel(W, H)]
    b.append(f'<text x="32" y="48" font-family="{MONO}" font-size="13" fill="{MUTED}">0{idx}</text>')
    if live:
        b.append(
            f'<rect x="{W-112}" y="28" width="80" height="28" rx="14" fill="{INK_2}" stroke="{LINE}"/>'
            f'<circle cx="{W-94}" cy="42" r="4" fill="{GREEN}">'
            '<animate attributeName="opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/></circle>'
            f'<text x="{W-82}" y="46.5" font-family="{MONO}" font-size="12" fill="{PAPER}">LIVE</text>'
        )
    else:
        b.append(
            f'<rect x="{W-112}" y="28" width="80" height="28" rx="14" fill="none" stroke="{LINE}"/>'
            f'<text x="{W-72}" y="46.5" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{MUTED}">CODE</text>'
        )
    b.append(
        f'<text x="30" y="100" font-family="{SERIF}" font-size="31" fill="{PAPER}">{escape(title)}</text>'
        f'<text x="32" y="132" font-family="{SANS}" font-size="15.5" fill="{MUTED}">{escape(l1)}</text>'
        f'<text x="32" y="154" font-family="{SANS}" font-size="15.5" fill="{MUTED}">{escape(l2)}</text>'
    )
    x = 32
    for s in stack:
        c, w = chip(x, 180, s, size=12)
        b.append(c)
        x += w + 8
    # arrow
    b.append(
        f'<g transform="translate({W-58},{H-58})" stroke="{AMBER}" stroke-width="2" fill="none" stroke-linecap="round">'
        '<path d="M6 22 L22 6 M10 6 H22 V18"/>'
        '<animateTransform attributeName="transform" type="translate" '
        f'values="{W-58} {H-58};{W-54} {H-62};{W-58} {H-58}" dur="2.6s" repeatCount="indefinite"/></g>'
    )
    # accent rule that draws in
    b.append(
        f'<line x1="32" y1="{H-1.5}" x2="{W-32}" y2="{H-1.5}" stroke="{GREEN}" stroke-width="2" '
        f'stroke-dasharray="{W}" stroke-dashoffset="0">'
        f'<animate attributeName="stroke-dashoffset" from="{W}" to="0" dur="{1.4+0.2*idx:.1f}s" fill="freeze"/></line>'
    )
    return svg(W, H, "".join(b), f"{title} — {l1} {l2}")


# ---- 4. stack ----------------------------------------------------------
STACK = [
    ("Frontend", ["TypeScript", "JavaScript", "React", "HTML5", "CSS3"]),
    ("Backend", ["NestJS", "Node.js", "Java", "Spring Boot", "REST APIs"]),
    ("Data & AI", ["Python", "Jupyter", "Machine learning", "Classification"]),
    ("Foundations", ["C", "C++", "Git", "Linux", "Sockets"]),
]


def stack():
    W = 1200
    rows = max(len(items) for _, items in STACK)
    H = 96 + rows * 42 + 20
    b = [panel(W, H)]
    col_w = (W - 96) / len(STACK)
    for i, (head, items) in enumerate(STACK):
        x = 48 + i * col_w
        b.append(
            f'<text x="{x}" y="60" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{AMBER}">{escape(head.upper())}</text>'
            f'<line x1="{x}" y1="74" x2="{x + col_w - 28}" y2="74" stroke="{LINE}"/>'
        )
        for j, item in enumerate(items):
            c, _ = chip(x, 92 + j * 42, item, size=13)
            b.append(c)
    return svg(W, H, "".join(b), "Toolkit: " + "; ".join(f"{h}: {', '.join(it)}" for h, it in STACK))


if __name__ == "__main__":
    (OUT / "hero.svg").write_text(hero(), encoding="utf-8")
    (OUT / "process.svg").write_text(process(), encoding="utf-8")
    (OUT / "stack.svg").write_text(stack(), encoding="utf-8")
    for i, p in enumerate(PROJECTS, 1):
        (OUT / f"card-{p[0]}.svg").write_text(card(i, *p), encoding="utf-8")
    print("wrote", sorted(f.name for f in OUT.glob("*.svg")))
