"""Draws the PKBS pictures (original illustrations, no photos) as SVG files in app/static/img/art/.

    python scripts/make_art.py

Every picture sits in the same arch frame with the theme colours (maroon, green, teal, orange-red,
gold, cream), so the site looks like one family of pictures. SVG stays sharp at any size.
Change a colour or a scene here and run the script again; the site uses the new files at once.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "static" / "img" / "art"

# ---------- theme colours ----------
MAROON, GREEN, TEAL, ORANGE = "#7d1f2c", "#2f5a2a", "#173f3f", "#b8441f"
GOLD, GOLD_L, CREAM, CREAM_D = "#c9a15a", "#e9cf9a", "#fbf5ea", "#f1e2c6"
INK, HAIR, GREY_HAIR, WHITE = "#3a2520", "#24160f", "#a8a29e", "#fffaf0"
SKIN = ["#c68a5e", "#a8714a", "#d9a27a", "#8d5a3b", "#b97f55"]
W, H = 600, 600


# ---------- small helpers ----------
def arch_frame(inner: str, sky: str = CREAM) -> str:
    """Arch-shaped picture: rounded top, gold border, soft sun behind the scene."""
    arch = "M40 590 V250 A260 260 0 0 1 560 250 V590 Z"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">
<defs><clipPath id="a"><path d="{arch}"/></clipPath>
<radialGradient id="sun" cx="50%" cy="38%" r="55%"><stop offset="0" stop-color="#fff4dc"/><stop offset="1" stop-color="{sky}"/></radialGradient></defs>
<g clip-path="url(#a)"><rect width="{W}" height="{H}" fill="url(#sun)"/>{inner}</g>
<path d="{arch}" fill="none" stroke="{GOLD}" stroke-width="8"/>
<path d="M56 590 V252 A244 244 0 0 1 544 252 V590" fill="none" stroke="{GOLD_L}" stroke-width="2"/>
</svg>"""


def toran(y=70, n=13) -> str:
    """Mango-leaf garland across the top, with marigolds."""
    out = [f'<path d="M40 {y} Q300 {y + 40} 560 {y}" fill="none" stroke="{GOLD}" stroke-width="3"/>']
    for i in range(n):
        x = 60 + i * (480 / (n - 1))
        yy = y + 40 * (1 - ((x - 300) / 260) ** 2) * 0.5 + 2
        out.append(f'<path d="M{x} {yy} q-10 22 0 44 q10 -22 0 -44z" fill="{GREEN}"/>')
        out.append(f'<circle cx="{x}" cy="{yy}" r="6" fill="{ORANGE if i % 2 else "#e0a020"}"/>')
    return "".join(out)


def leaves(x, y, s=1.0, flip=False) -> str:
    """Banana-leaf cluster for the corners."""
    k = -1 if flip else 1
    return (f'<g transform="translate({x} {y}) scale({k * s} {s})">'
            f'<path d="M0 0 C40 -80 120 -120 170 -110 C120 -70 60 -30 0 0z" fill="{GREEN}"/>'
            f'<path d="M0 0 C30 -100 60 -170 110 -200 C90 -130 50 -60 0 0z" fill="#3f7334"/>'
            f'<path d="M0 0 C60 -40 140 -50 190 -30 C130 -10 60 0 0 0z" fill="#264a22"/></g>')


def person(x, y, s=1.0, woman=True, skin=SKIN[0], top=MAROON, border=GOLD, hair=HAIR,
           seated=False, smile=True, older=False, cap=False, look=0) -> str:
    """One person, facing us. (x, y) = centre of the head. s = size."""
    hr = 26 * s                                      # head radius
    g = [f'<g transform="translate({x} {y})">']
    hair_c = GREY_HAIR if older else hair
    # hair behind the head
    if woman:
        g.append(f'<ellipse cx="0" cy="{2 * s}" rx="{hr * 1.12}" ry="{hr * 1.18}" fill="{hair_c}"/>')
        g.append(f'<circle cx="{hr * 0.95}" cy="{hr * 0.2}" r="{hr * 0.5}" fill="{hair_c}"/>')      # bun
        for i in range(5):                                                                     # jasmine
            g.append(f'<circle cx="{hr * 1.2}" cy="{hr * (-0.2 + i * 0.22)}" r="{4 * s}" fill="{WHITE}" stroke="#e8e2d0"/>')
    # neck
    g.append(f'<rect x="{-8 * s}" y="{hr * 0.7}" width="{16 * s}" height="{20 * s}" fill="{skin}"/>')
    # body
    by = hr * 0.95
    if woman:
        g.append(f'<path d="M{-44 * s} {by + 22 * s} Q{-40 * s} {by} 0 {by} Q{40 * s} {by} {44 * s} {by + 22 * s} '
                 f'L{48 * s} {by + 120 * s} L{-48 * s} {by + 120 * s} Z" fill="{top}"/>')
        g.append(f'<path d="M{-30 * s} {by + 2 * s} L{34 * s} {by + 120 * s} L{50 * s} {by + 120 * s} L{-12 * s} {by}" '
                 f'fill="{border}" opacity=".9"/>')                                             # pallu
        g.append(f'<path d="M{-16 * s} {by + 6 * s} Q0 {by + 30 * s} {16 * s} {by + 6 * s}" fill="none" '
                 f'stroke="{GOLD}" stroke-width="{4 * s}"/>')                                  # necklace
        g.append(f'<circle cx="0" cy="{by + 22 * s}" r="{5 * s}" fill="{GOLD}"/>')
    else:
        g.append(f'<path d="M{-46 * s} {by + 24 * s} Q{-44 * s} {by} 0 {by} Q{44 * s} {by} {46 * s} {by + 24 * s} '
                 f'L{44 * s} {by + 120 * s} L{-44 * s} {by + 120 * s} Z" fill="{top}"/>')
        g.append(f'<rect x="{-3 * s}" y="{by + 4 * s}" width="{6 * s}" height="{60 * s}" fill="{border}"/>')  # placket
        g.append(f'<path d="M{-40 * s} {by + 12 * s} L{-22 * s} {by + 120 * s} L{-10 * s} {by + 120 * s} L{-26 * s} {by + 6 * s}z" '
                 f'fill="{GOLD}" opacity=".85"/>')                                             # angavastram
    # arms
    for side in (-1, 1):
        ax = side * (46 if woman else 48) * s
        g.append(f'<rect x="{ax - 10 * s}" y="{by + 20 * s}" width="{20 * s}" height="{80 * s}" rx="{10 * s}" '
                 f'fill="{top}" transform="rotate({side * -8} {ax} {by + 20 * s})"/>')
        g.append(f'<circle cx="{ax + side * 8 * s}" cy="{by + 100 * s}" r="{9 * s}" fill="{skin}"/>')
    # legs / lap
    if seated:
        g.append(f'<rect x="{-56 * s}" y="{by + 110 * s}" width="{112 * s}" height="{34 * s}" rx="{16 * s}" '
                 f'fill="{top if woman else WHITE}" stroke="{border}" stroke-width="{2 * s}"/>')
    else:
        lower = top if woman else WHITE
        g.append(f'<path d="M{-48 * s} {by + 118 * s} L{48 * s} {by + 118 * s} L{56 * s} {by + 230 * s} '
                 f'L{-56 * s} {by + 230 * s}Z" fill="{lower}"/>')
        g.append(f'<rect x="{-56 * s}" y="{by + 220 * s}" width="{112 * s}" height="{10 * s}" fill="{border}"/>')
    # head
    g.append(f'<circle cx="0" cy="0" r="{hr}" fill="{skin}"/>')
    g.append(f'<ellipse cx="{-hr * 0.98}" cy="{4 * s}" rx="{5 * s}" ry="{8 * s}" fill="{skin}"/>')
    g.append(f'<ellipse cx="{hr * 0.98}" cy="{4 * s}" rx="{5 * s}" ry="{8 * s}" fill="{skin}"/>')
    # hair front
    if woman:
        g.append(f'<path d="M{-hr} {2 * s} Q{-hr} {-hr * 1.1} 0 {-hr} Q{hr} {-hr * 1.1} {hr} {2 * s} '
                 f'Q{hr * 0.6} {-hr * 0.5} {2 * s} {-hr * 0.62} Q{-hr * 0.6} {-hr * 0.5} {-hr} {2 * s}z" fill="{hair_c}"/>')
        g.append(f'<circle cx="{-hr * 0.98}" cy="{12 * s}" r="{3.5 * s}" fill="{GOLD}"/>')
        g.append(f'<circle cx="{hr * 0.98}" cy="{12 * s}" r="{3.5 * s}" fill="{GOLD}"/>')
        g.append(f'<circle cx="0" cy="{-hr * 0.38}" r="{3 * s}" fill="#b3261e"/>')             # bindi
    else:
        g.append(f'<path d="M{-hr * 1.02} {-2 * s} Q{-hr * 1.05} {-hr * 1.25} {hr * 0.1} {-hr * 1.1} '
                 f'Q{hr * 1.1} {-hr * 1.05} {hr * 1.02} {-2 * s} Q{hr * 0.7} {-hr * 0.6} 0 {-hr * 0.65} '
                 f'Q{-hr * 0.7} {-hr * 0.6} {-hr * 1.02} {-2 * s}z" fill="{hair_c}"/>')
        if older:
            g.append(f'<path d="M{-10 * s} {hr * 0.42} Q0 {hr * 0.32} {10 * s} {hr * 0.42}" stroke="{GREY_HAIR}" '
                     f'stroke-width="{4 * s}" fill="none" stroke-linecap="round"/>')            # moustache
    # face
    ex = 9 * s
    for side in (-1, 1):
        g.append(f'<ellipse cx="{side * ex + look * s}" cy="{2 * s}" rx="{2.6 * s}" ry="{3.2 * s}" fill="{INK}"/>')
        g.append(f'<path d="M{side * ex - 5 * s} {-6 * s} q5 -3 10 0" stroke="{INK}" stroke-width="{1.6 * s}" '
                 f'fill="none" stroke-linecap="round"/>')
    if older:
        g.append(f'<rect x="{-17 * s}" y="{-3 * s}" width="{13 * s}" height="{10 * s}" rx="{3 * s}" fill="none" '
                 f'stroke="{INK}" stroke-width="{1.4 * s}"/><rect x="{4 * s}" y="{-3 * s}" width="{13 * s}" '
                 f'height="{10 * s}" rx="{3 * s}" fill="none" stroke="{INK}" stroke-width="{1.4 * s}"/>')
    mouth = f"M{-7 * s} {12 * s} Q0 {19 * s} {7 * s} {12 * s}" if smile else f"M{-6 * s} {14 * s} L{6 * s} {14 * s}"
    g.append(f'<path d="{mouth}" stroke="#7a2e22" stroke-width="{2.2 * s}" fill="none" stroke-linecap="round"/>')
    g.append(f'<circle cx="{-15 * s}" cy="{10 * s}" r="{4 * s}" fill="#e07a6a" opacity=".25"/>'
             f'<circle cx="{15 * s}" cy="{10 * s}" r="{4 * s}" fill="#e07a6a" opacity=".25"/>')
    if cap:                                                                                      # graduation cap
        g.append(f'<path d="M{-40 * s} {-hr * 0.95} L0 {-hr * 1.45} L{40 * s} {-hr * 0.95} L0 {-hr * 0.5}z" fill="{TEAL}"/>'
                 f'<rect x="{-20 * s}" y="{-hr * 0.95}" width="{40 * s}" height="{12 * s}" fill="{TEAL}"/>'
                 f'<path d="M{30 * s} {-hr * 1.05} v{26 * s}" stroke="{GOLD}" stroke-width="{3 * s}"/>'
                 f'<circle cx="{30 * s}" cy="{-hr * 1.05 + 28 * s}" r="{4 * s}" fill="{GOLD}"/>')
    g.append("</g>")
    return "".join(g)


def ground(color=CREAM_D, y=500) -> str:
    return f'<path d="M0 {y} Q300 {y - 30} 600 {y} V600 H0z" fill="{color}"/>'


def kolam(cx, cy, r=46) -> str:
    dots = "".join(f'<circle cx="{cx + dx * r / 3}" cy="{cy + dy * r / 5}" r="2.5" fill="{MAROON}"/>'
                   for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2) if abs(dx) + abs(dy) <= 3)
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{r * .42}" fill="none" stroke="{WHITE}" stroke-width="3"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{r * .6}" ry="{r * .25}" fill="none" stroke="{ORANGE}" stroke-width="2"/>{dots}')


# ---------- the scenes ----------
def scene_bride():           # About the person: one young woman
    return arch_frame(toran() + leaves(40, 600, 1.1) + leaves(560, 600, 1.1, True)
                      + f'<circle cx="300" cy="250" r="150" fill="none" stroke="{GOLD_L}" stroke-width="2"/>'
                      + person(300, 230, 1.75, True, SKIN[2], MAROON, GOLD))


def scene_groom():           # About me: one young man
    return arch_frame(toran() + leaves(40, 600, 1.1) + leaves(560, 600, 1.1, True)
                      + f'<circle cx="300" cy="250" r="150" fill="none" stroke="{GOLD_L}" stroke-width="2"/>'
                      + person(300, 230, 1.75, False, SKIN[1], WHITE, GOLD))


def scene_house():           # Where they live: a traditional house with pillars, kolam and tulasi
    roof = (f'<path d="M110 300 L300 200 L490 300z" fill="#a8462a"/>'
            + "".join(f'<path d="M{130 + i * 24} {300 - (i if i < 8 else 16 - i) * 10.5} l0 0" />' for i in range(16))
            + "".join(f'<line x1="{120 + i * 20}" y1="300" x2="300" y2="200" stroke="#8e3a22" stroke-width="2"/>' for i in range(19))
            + f'<rect x="96" y="296" width="408" height="16" fill="#7a2e1c"/>')
    walls = (f'<rect x="130" y="312" width="340" height="170" fill="{WHITE}"/>'
             f'<rect x="130" y="312" width="340" height="14" fill="{GOLD_L}"/>'
             f'<rect x="268" y="360" width="64" height="122" rx="6" fill="#7a4a2a"/>'
             f'<rect x="274" y="366" width="24" height="110" fill="#8d5a34"/><rect x="302" y="366" width="24" height="110" fill="#8d5a34"/>'
             f'<circle cx="300" cy="420" r="3" fill="{GOLD}"/>'
             f'<path d="M262 356 Q300 336 338 356" fill="none" stroke="{ORANGE}" stroke-width="6"/>'
             f'<rect x="170" y="360" width="60" height="56" fill="{TEAL}"/><rect x="370" y="360" width="60" height="56" fill="{TEAL}"/>'
             + "".join(f'<line x1="{170 + i * 15}" y1="360" x2="{170 + i * 15}" y2="416" stroke="{GOLD_L}" stroke-width="2"/>' for i in range(1, 4))
             + "".join(f'<line x1="{370 + i * 15}" y1="360" x2="{370 + i * 15}" y2="416" stroke="{GOLD_L}" stroke-width="2"/>' for i in range(1, 4))
             + "".join(f'<rect x="{x}" y="312" width="14" height="170" fill="{CREAM_D}" stroke="{GOLD}" stroke-width="1.5"/>' for x in (136, 246, 340, 450))
             + f'<rect x="118" y="478" width="364" height="22" fill="#d9c3a0"/>')       # thinnai (veranda step)
    tulasi = (f'<rect x="490" y="440" width="46" height="60" fill="#c96f3b"/><rect x="484" y="432" width="58" height="12" fill="{GOLD}"/>'
              f'<path d="M513 432 q-14 -30 0 -54 q14 24 0 54z" fill="{GREEN}"/><path d="M513 432 q-28 -18 -24 -40 q18 14 24 40z" fill="#3f7334"/>'
              f'<path d="M513 432 q28 -18 24 -40 q-18 14 -24 40z" fill="#3f7334"/>')
    coconut = (f'<path d="M82 500 Q70 360 96 250" stroke="#8a6a44" stroke-width="12" fill="none"/>'
               + "".join(f'<path d="M96 250 q{dx} {dy} {dx * 2} {dy * 1.6}" stroke="{GREEN}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                         for dx, dy in ((40, 10), (-40, 12), (30, -20), (-30, -18), (8, 30)))
               + f'<circle cx="92" cy="262" r="8" fill="#7a5a30"/><circle cx="104" cy="264" r="8" fill="#7a5a30"/>')
    return arch_frame(f'<circle cx="300" cy="170" r="60" fill="#fde3b0"/>' + ground("#e7d3ae", 500)
                      + roof + walls + tulasi + coconut + kolam(300, 540, 70), "#f7ecd8")


def scene_study():           # Education and career: a graduate with books and a laptop
    shelf = "".join(f'<rect x="{80 + i * 22}" y="{150 + (i % 3) * 4}" width="18" height="{70 - (i % 3) * 4}" '
                    f'fill="{[MAROON, GREEN, TEAL, ORANGE, GOLD][i % 5]}"/>' for i in range(8))
    shelf += f'<rect x="70" y="220" width="190" height="10" fill="#8d5a34"/>'
    desk = (f'<rect x="60" y="470" width="480" height="20" rx="4" fill="#8d5a34"/>'
            f'<rect x="340" y="400" width="130" height="72" rx="6" fill="{TEAL}"/><rect x="348" y="408" width="114" height="56" fill="#cfe3df"/>'
            f'<path d="M354 450 l20 -16 l16 10 l22 -20 l22 14" fill="none" stroke="{ORANGE}" stroke-width="3"/>'
            f'<rect x="326" y="470" width="158" height="6" fill="#5a3a20"/>'
            f'<rect x="110" y="436" width="110" height="14" fill="{MAROON}"/><rect x="116" y="422" width="100" height="14" fill="{GREEN}"/>'
            f'<rect x="106" y="408" width="104" height="14" fill="{GOLD}"/>'
            f'<rect x="490" y="430" width="22" height="40" rx="4" fill="{WHITE}" stroke="{GOLD}"/>')
    diploma = (f'<rect x="196" y="350" width="90" height="22" rx="11" fill="{WHITE}" stroke="{GOLD}" stroke-width="2" transform="rotate(-18 240 360)"/>'
               f'<rect x="232" y="346" width="10" height="30" fill="#b3261e" transform="rotate(-18 240 360)"/>')
    return arch_frame(toran(60, 11) + shelf + ground("#ecdcbc", 470)
                      + person(300, 220, 1.35, False, SKIN[4], TEAL, GOLD, seated=True, cap=True)
                      + desk + diploma, "#f7eedb")


def scene_family():          # Family: grandparents, parents and the young one, sitting together and talking
    swing = (f'<line x1="120" y1="0" x2="120" y2="430" stroke="{GOLD}" stroke-width="5"/>'
             f'<line x1="480" y1="0" x2="480" y2="430" stroke="{GOLD}" stroke-width="5"/>'
             f'<rect x="90" y="428" width="420" height="22" rx="6" fill="#8d5a34"/>')
    mat = f'<rect x="40" y="520" width="520" height="80" fill="{MAROON}" opacity=".85"/>' + "".join(
        f'<rect x="{40 + i * 40}" y="520" width="20" height="80" fill="{GOLD}" opacity=".35"/>' for i in range(13))
    tea = "".join(f'<path d="M{x} 498 h22 l-3 20 h-16z" fill="{WHITE}" stroke="{GOLD}"/>' for x in (240, 300, 360))
    people = (person(160, 300, .95, False, SKIN[3], WHITE, GOLD, seated=True, older=True, look=2)
              + person(250, 290, .95, True, SKIN[0], GREEN, GOLD, seated=True, older=True, look=2)
              + person(350, 292, .95, True, SKIN[2], MAROON, GOLD, seated=True, look=-2)
              + person(440, 288, .95, False, SKIN[1], WHITE, ORANGE, seated=True, look=-2))
    return arch_frame(toran(64, 13) + swing + ground("#ecdcbc", 470) + people + mat + tea, "#f7eedb")


def scene_trek():            # Lifestyle: trekking in the hills, with a backpack
    hills = (f'<path d="M40 420 L170 250 L260 360 L360 210 L560 430 V600 H40z" fill="{TEAL}" opacity=".85"/>'
             f'<path d="M330 250 L360 210 L392 250 L372 244 L360 256 L346 244z" fill="{WHITE}"/>'
             f'<path d="M40 470 Q200 400 330 450 T560 440 V600 H40z" fill="{GREEN}"/>'
             f'<path d="M60 600 C160 540 260 560 300 520 S420 470 520 480" stroke="#e9d4a6" stroke-width="16" fill="none"/>')
    pines = "".join(f'<path d="M{x} {y} l-18 40 h12 l-16 32 h44 l-16 -32 h12z" fill="#21451f"/>'
                    f'<rect x="{x - 3}" y="{y + 72}" width="6" height="10" fill="#5a3a20"/>' for x, y in ((90, 420), (130, 436), (500, 400), (530, 420)))
    sun = f'<circle cx="440" cy="150" r="46" fill="#f4b860"/>' + "".join(
        f'<path d="M{440 + 60 * c} {150 + 60 * s} l{12 * c} {12 * s}" stroke="#f4b860" stroke-width="5"/>'
        for c, s in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)))
    hiker = (f'<rect x="318" y="384" width="34" height="60" rx="10" fill="{ORANGE}"/>'
             + person(300, 360, .9, False, SKIN[1], MAROON, GOLD, look=3)
             + f'<line x1="352" y1="440" x2="372" y2="560" stroke="#8d5a34" stroke-width="5" stroke-linecap="round"/>')
    birds = "".join(f'<path d="M{x} {y} q8 -8 16 0 q8 -8 16 0" stroke="{INK}" stroke-width="2.5" fill="none"/>' for x, y in ((150, 150), (190, 128), (230, 160)))
    return arch_frame(sun + birds + hills + pines + hiker, "#f8e8cc")


def scene_stars():  # noqa: C901           # Horoscope: the twelve rasi wheel with a lit diya
    ring = "".join(f'<line x1="300" y1="260" x2="{300 + 170 * c:.1f}" y2="{260 + 170 * s:.1f}" stroke="{GOLD}" stroke-width="2"/>'
                   for c, s in [(__import__("math").cos(i * 0.5236), __import__("math").sin(i * 0.5236)) for i in range(12)])
    stars = "".join(f'<circle cx="{300 + 130 * __import__("math").cos(i * 0.5236 + .26):.1f}" '
                    f'cy="{260 + 130 * __import__("math").sin(i * 0.5236 + .26):.1f}" r="7" fill="{[MAROON, GREEN, TEAL, ORANGE][i % 4]}"/>'
                    for i in range(12))
    diya = (f'<path d="M240 520 Q300 590 360 520z" fill="{ORANGE}"/><path d="M240 520 h120" stroke="{GOLD}" stroke-width="5"/>'
            f'<path d="M300 516 q-16 -26 0 -56 q16 30 0 56z" fill="#f4b860"/><path d="M300 512 q-7 -14 0 -30 q7 16 0 30z" fill="#fff1c9"/>')
    return arch_frame(toran(60, 11)
                      + f'<circle cx="300" cy="260" r="180" fill="{TEAL}"/><circle cx="300" cy="260" r="172" fill="none" stroke="{GOLD}" stroke-width="3"/>'
                      + ring + f'<circle cx="300" cy="260" r="80" fill="{MAROON}" stroke="{GOLD}" stroke-width="4"/>'
                      + stars + f'<circle cx="300" cy="260" r="34" fill="#f4b860"/>'
                      + "".join(f'<circle cx="{120 + i * 40}" cy="{460 + (i % 2) * 14}" r="3" fill="{GOLD}"/>' for i in range(10))
                      + diya, "#f5ead2")


def scene_couple():          # Partner wishes: the couple exchanging garlands under a mandapam
    mandap = (f'<rect x="90" y="140" width="18" height="380" fill="{GOLD}"/><rect x="492" y="140" width="18" height="380" fill="{GOLD}"/>'
              f'<path d="M70 150 Q300 40 530 150z" fill="{MAROON}"/><path d="M70 150 h460" stroke="{GOLD}" stroke-width="6"/>'
              + "".join(f'<path d="M{110 + i * 38} 150 q8 20 0 40 q-8 -20 0 -40z" fill="{GREEN}"/>' for i in range(11)))
    g1 = "".join(f'<circle cx="{246 + 10 * __import__("math").cos(t / 4):.1f}" cy="{330 + 34 * __import__("math").sin(t / 4):.1f}" r="5" '
                 f'fill="{ORANGE if t % 2 else "#e0a020"}"/>' for t in range(0, 26))
    g2 = "".join(f'<circle cx="{356 + 10 * __import__("math").cos(t / 4):.1f}" cy="{334 + 34 * __import__("math").sin(t / 4):.1f}" r="5" '
                 f'fill="{WHITE if t % 2 else "#e0a020"}"/>' for t in range(0, 26))
    return arch_frame(mandap + ground("#ecdcbc", 520)
                      + person(240, 250, 1.05, False, SKIN[1], WHITE, GOLD, look=4)
                      + person(360, 256, 1.0, True, SKIN[2], MAROON, GOLD, look=-4)
                      + g1 + g2 + kolam(300, 560, 60), "#f8ead2")


def scene_photos():          # Photos: framed pictures on a string, and a camera
    frames = ""
    for i, (x, rot, c) in enumerate(((150, -8, MAROON), (300, 4, GREEN), (450, -5, TEAL))):
        frames += (f'<g transform="rotate({rot} {x} 260)"><rect x="{x - 70}" y="190" width="140" height="170" fill="{WHITE}" stroke="{GOLD}" stroke-width="3"/>'
                   f'<rect x="{x - 58}" y="202" width="116" height="120" fill="{c}" opacity=".85"/>'
                   f'<circle cx="{x}" cy="248" r="22" fill="{SKIN[i]}"/><path d="M{x - 34} 322 q34 -50 68 0z" fill="{SKIN[i]}"/>'
                   f'<rect x="{x - 6}" y="180" width="12" height="18" fill="{GOLD}"/></g>')
    cam = (f'<rect x="220" y="420" width="160" height="104" rx="16" fill="{INK}"/><rect x="250" y="404" width="50" height="22" rx="6" fill="{INK}"/>'
           f'<circle cx="300" cy="472" r="36" fill="{GOLD}"/><circle cx="300" cy="472" r="24" fill="{TEAL}"/><circle cx="292" cy="464" r="7" fill="{WHITE}" opacity=".6"/>'
           f'<circle cx="358" cy="436" r="6" fill="{ORANGE}"/>')
    return arch_frame(f'<path d="M40 180 Q300 230 560 180" stroke="{GOLD}" stroke-width="3" fill="none"/>' + frames
                      + ground("#ecdcbc", 540) + cam, "#f8ecd6")


def soft_frame(inner: str, w=600, h=520) -> str:
    """No arch: the picture fades softly into the page, like the theme picture's photos."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">
<defs><radialGradient id="f" cx="50%" cy="48%" r="52%"><stop offset=".55" stop-color="#fff"/><stop offset=".98" stop-color="#000"/></radialGradient>
<mask id="m"><rect width="{w}" height="{h}" fill="url(#f)"/></mask>
<radialGradient id="bg" cx="50%" cy="45%" r="50%"><stop offset="0" stop-color="#fff8e8"/><stop offset="1" stop-color="#fff8e8" stop-opacity="0"/></radialGradient></defs>
<g mask="url(#m)"><circle cx="{w / 2}" cy="{h * .45}" r="{w * .48}" fill="url(#bg)"/>{inner}</g></svg>"""


def hero_couple():           # home page, top left: the couple, like the theme picture
    import math
    g1 = "".join(f'<circle cx="{262 + 12 * math.cos(t / 4):.1f}" cy="{330 + 40 * math.sin(t / 4):.1f}" r="5.5" '
                 f'fill="{ORANGE if t % 2 else "#e0a020"}"/>' for t in range(26))
    return soft_frame(toran(30, 13) + leaves(10, 520, 1.0)
                      + f'<rect x="60" y="80" width="480" height="20" fill="{GOLD_L}" opacity=".6"/>'
                      + person(250, 240, 1.2, False, SKIN[1], WHITE, GOLD, look=4)
                      + person(370, 248, 1.15, True, SKIN[2], MAROON, GOLD, look=-4) + g1)


def hero_family():           # home page, top right: the family together
    return soft_frame(toran(30, 13) + leaves(590, 520, 1.0, True)
                      + person(150, 250, .95, False, SKIN[3], WHITE, GOLD, seated=True, older=True, look=3)
                      + person(250, 236, .95, True, SKIN[0], GREEN, GOLD, seated=True, older=True, look=3)
                      + person(352, 196, .95, False, SKIN[1], WHITE, ORANGE, look=-2)
                      + person(450, 230, .95, True, SKIN[2], MAROON, GOLD, seated=True, look=-3)
                      + f'<rect x="60" y="440" width="480" height="60" fill="{MAROON}" opacity=".8"/>')


def corner_plate():          # home page, bottom left: brass plate with jasmine, betel leaves and mangalsutra
    jas = "".join(f'<circle cx="{170 + (i % 9) * 22 + (i // 9) * 11}" cy="{150 - (i // 9) * 16}" r="9" fill="{WHITE}" stroke="#e6dcc6"/>' for i in range(24))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 260" role="img">
<path d="M10 260 C40 150 140 110 220 120 C150 150 90 200 70 260z" fill="{GREEN}"/>
<path d="M0 260 C10 170 60 90 120 60 C100 140 70 200 50 260z" fill="#3f7334"/>
<ellipse cx="300" cy="190" rx="190" ry="48" fill="#b8863a"/><ellipse cx="300" cy="180" rx="180" ry="40" fill="{GOLD}"/>
<ellipse cx="300" cy="176" rx="150" ry="28" fill="#d8b46a"/>
<path d="M190 170 q40 -50 90 -10 q-50 30 -90 10z" fill="{GREEN}"/><path d="M330 172 q50 -46 100 -6 q-56 26 -100 6z" fill="#3f7334"/>
{jas}<path d="M240 186 q60 30 120 0" fill="none" stroke="{INK}" stroke-width="4" stroke-dasharray="2 5" stroke-linecap="round"/>
<circle cx="300" cy="202" r="9" fill="{GOLD}" stroke="#8a6a2a" stroke-width="2"/>
<circle cx="380" cy="150" r="10" fill="{ORANGE}"/><circle cx="400" cy="160" r="9" fill="#e0a020"/></svg>"""


def corner_leaves():         # home page, bottom right: banana leaves and a lamp
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 260" role="img">
<path d="M520 260 C470 140 360 90 270 100 C350 140 420 200 450 260z" fill="{GREEN}"/>
<path d="M520 240 C500 140 450 60 380 20 C400 110 430 190 470 260z" fill="#3f7334"/>
<path d="M520 200 C480 160 420 150 360 160 C420 180 470 220 500 260z" fill="#264a22"/>
<path d="M160 230 Q220 280 280 230z" fill="{ORANGE}"/><path d="M160 230 h120" stroke="{GOLD}" stroke-width="5"/>
<path d="M220 226 q-14 -24 0 -50 q14 26 0 50z" fill="#f4b860"/><path d="M220 222 q-6 -12 0 -26 q6 14 0 26z" fill="#fff1c9"/>
<rect x="60" y="226" width="60" height="10" rx="5" fill="{GOLD}"/><circle cx="90" cy="214" r="14" fill="{ORANGE}"/></svg>"""


SCENES = {
    "basics": scene_bride, "about": scene_groom, "location": scene_house, "career": scene_study,
    "family": scene_family, "lifestyle": scene_trek, "horoscope": scene_stars, "partner": scene_couple,
    "photos": scene_photos,
    "hero_couple": hero_couple, "hero_family": hero_family,
    "corner_plate": corner_plate, "corner_leaves": corner_leaves,
    "bandhutvalu": hero_family, "sambaralu": scene_couple,     # drawn stand-ins for the home page corners
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in SCENES.items():
        (OUT / f"{name}.svg").write_text(fn(), encoding="utf-8")
    print(f"Wrote {len(SCENES)} pictures to {OUT}")
