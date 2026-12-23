"""Draws the standing concept of the redrawn Bruno as one SVG, for the look review.

Run from the project root: python tools/bruno_concept.py <out.svg>
Limbs are tubes along a smooth curve through their joints, the way the game will bend them,
so this drawing also tests the limb shapes. Light comes from the upper right.
"""

import math
import sys
from pathlib import Path

W, H = 1000, 1300
INK = "#17131f"
OUTER = 13.0
INNER = 6.0

SKIN, SKIN_S, SKIN_D, SKIN_H = "#f0ae7c", "#c9764f", "#9c4f3c", "#ffd9ae"
HAIR, HAIR_S, HAIR_M, HAIR_H = "#3d2a5c", "#22163a", "#5d3f8c", "#9a74d6"
RED, RED_S, RED_D, RED_H = "#d42f3c", "#971c36", "#5f1230", "#ff7266"
TANK, TANK_S, TANK_D = "#f3eee6", "#bfb3cd", "#8f82a8"
JEAN, JEAN_S, JEAN_D, JEAN_H = "#3a4b96", "#263067", "#181d47", "#6d86dc"
LEATHER, LEATHER_S, LEATHER_H = "#38324f", "#1f1a30", "#746c9c"
GOLD, GOLD_S, GOLD_H = "#ffb92e", "#c9701b", "#fff0a6"
WHITE, WHITE_S = "#f7f3ee", "#b6abc4"


# Curves ---------------------------------------------------------------------------------

def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def curve(points, steps=12):
    """A smooth open curve through points (any number of values per point)."""
    out = []
    for i in range(len(points) - 1):
        p1, p2 = points[i], points[i + 1]
        p0 = points[i - 1] if i else tuple(2 * a - b for a, b in zip(p1, p2))
        p3 = points[i + 2] if i + 2 < len(points) else tuple(2 * b - a for a, b in zip(p1, p2))
        out += [_catmull(p0, p1, p2, p3, s / steps) for s in range(steps)]
    return out + [tuple(points[-1])]


def blob(points):
    """A closed smooth outline; a point written (x, y, 1) is a sharp corner."""
    corners = [i for i, p in enumerate(points) if len(p) > 2]
    flat = [p[:2] for p in points]
    if not corners:
        n = len(flat)
        out = []
        for i in range(n):
            out += [_catmull(flat[i - 1], flat[i], flat[(i + 1) % n], flat[(i + 2) % n], s / 12) for s in range(12)]
        return out
    out = []
    for a, b in zip(corners, corners[1:] + [corners[0] + len(flat)]):
        out += curve([flat[i % len(flat)] for i in range(a, b + 1)])[:-1]
    return out


def path(points, closed=True):
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in points) + ("Z" if closed else "")


class Tube:
    """A limb: stations (x, y, ra, rb) along its bones. Side a is to the right of a limb
    pointing down the screen, side b to the left."""

    def __init__(self, stations):
        self.s = curve(stations, 16)
        self.n = []
        for i in range(len(self.s)):
            a, b = self.s[max(i - 1, 0)], self.s[min(i + 1, len(self.s) - 1)]
            d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            self.n.append(((b[1] - a[1]) / d, -(b[0] - a[0]) / d))

    def at(self, i, side):
        x, y, ra, rb = self.s[i]
        r = ra if side >= 0 else rb
        return x + self.n[i][0] * r * side, y + self.n[i][1] * r * side

    def _cap(self, i, forward):
        nx, ny = self.n[i]
        dx, dy = (-ny, nx) if forward else (ny, -nx)
        x, y, ra, rb = self.s[i]
        out = []
        for k in range(1, 10):
            ang = math.pi * k / 10
            c, s = math.cos(ang), math.sin(ang)
            side = c if forward else -c
            r = ra if side >= 0 else rb
            out.append((x + nx * r * side + dx * (ra + rb) / 2 * s, y + ny * r * side + dy * (ra + rb) / 2 * s))
        return out

    def outline(self, open_end=False):
        k = len(self.s)
        return ([self.at(i, 1) for i in range(k)] + ([] if open_end else self._cap(k - 1, True))
                + [self.at(i, -1) for i in reversed(range(k))] + self._cap(0, False))

    def band(self, near, far, t0=0.0, t1=1.0, taper=0.0):
        """The strip between two side fractions, narrowing to `near` at its ends."""
        k = len(self.s) - 1
        a, b = round(t0 * k), round(t1 * k)
        edge, inner = [], []
        for i in range(a, b + 1):
            t = (i - a) / max(b - a, 1)
            w = min(1.0, min(t, 1 - t) / taper) if taper else 1.0
            w = math.sin(w * math.pi / 2)
            edge.append(self.at(i, near))
            inner.append(self.at(i, near + (far - near) * w))
        if not taper:
            for i, at_end in ((a, a == 0), (b, b == k)):
                if at_end:
                    nx, ny = self.n[i]
                    push = 90 if i else -90
                    for line, j in ((edge, -1 if i else 0), (inner, -1 if i else 0)):
                        x, y = line[j]
                        line.insert(len(line) if i else 0, (x - ny * push, y + nx * push))
        return edge + inner[::-1]

    def cloth(self, t0, t1, bulge, span):
        """A wrap or cuff around the limb, its open ends bowed like the limb is round."""
        k = len(self.s) - 1
        a, b = round(t0 * k), round(t1 * k)
        side_a = [self.at(i, span) for i in range(a, b + 1)]
        side_b = [self.at(i, -span) for i in range(a, b + 1)]
        return side_a + self.ring(t1, bulge, span)[1:-1] + side_b[::-1] + self.ring(t0, bulge, span)[::-1][1:-1]

    def ring(self, t, bulge=8, span=1.0):
        """A line across the limb, bowed along it."""
        k = len(self.s) - 1
        i = round(t * k)
        nx, ny = self.n[i]
        out = []
        for j in range(11):
            side = span * (1 - j / 5)
            x, y = self.at(i, side)
            w = bulge * (1 - side * side)
            out.append((x - ny * w, y + nx * w))
        return out


# Painting -------------------------------------------------------------------------------

class Art:
    def __init__(self):
        self.defs, self.body, self.k = [], [], 0

    def gradient(self, stops, x1=0.7, y1=0, x2=0.3, y2=1):
        self.k += 1
        inside = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        self.defs.append(f'<linearGradient id="g{self.k}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{inside}</linearGradient>')
        return f"url(#g{self.k})"

    def back(self, *shapes, width=OUTER):
        """The thick outer line of a group, drawn under all its shapes."""
        for s in shapes:
            self.body.append(f'<path d="{path(s)}" fill="{INK}" stroke="{INK}" stroke-width="{width * 2}" stroke-linejoin="round"/>')

    def fill(self, shape, colour, shades=(), edge=INNER):
        """A shape with shades (points, colour[, opacity]) clipped inside it."""
        self.k += 1
        cid = f"c{self.k}"
        d = path(shape)
        self.defs.append(f'<clipPath id="{cid}"><path d="{d}"/></clipPath>')
        self.body.append(f'<path d="{d}" fill="{colour}"/>')
        if shades:
            self.body.append(f'<g clip-path="url(#{cid})">')
            for s in shades:
                self.body.append(f'<path d="{path(s[0])}" fill="{s[1]}" opacity="{s[2] if len(s) > 2 else 1}"/>')
            self.body.append("</g>")
        if edge:
            self.body.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{edge}" stroke-linejoin="round"/>')

    def stroke(self, points, width=INNER, colour=INK, smooth=True):
        """An ink line that swells in the middle and tapers at both ends."""
        pts = curve(points, 10) if smooth and len(points) > 2 else (curve(points, 14) if smooth else points)
        n = len(pts) - 1
        left, right = [], []
        for i, (x, y) in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, n)]
            d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            w = width / 2 * (0.25 + 0.75 * math.sin(math.pi * i / n))
            nx, ny = (b[1] - a[1]) / d * w, -(b[0] - a[0]) / d * w
            left.append((x + nx, y + ny))
            right.append((x - nx, y - ny))
        self.body.append(f'<path d="{path(left + right[::-1])}" fill="{colour}"/>')

    def glow(self, x, y, r, colour=GOLD, strength=0.55):
        self.k += 1
        self.defs.append(f'<radialGradient id="g{self.k}"><stop offset="0" stop-color="{colour}" stop-opacity="{strength}"/>'
                         f'<stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>')
        self.body.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#g{self.k})"/>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
                f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')


def place(points, x, y, angle=0.0, scale=1.0, flip=False):
    c, s = math.cos(angle), math.sin(angle)
    out = []
    for p in points:
        px, py = p[0] * scale, p[1] * scale * (-1 if flip else 1)
        out.append((x + px * c - py * s, y + px * s + py * c, *p[2:]))
    return out


# Body parts -----------------------------------------------------------------------------

def fist(a, x, y, angle, scale=1.0, flip=False):
    """A fingerless glove with a glowing knuckle guard, punching towards +x."""
    def p(points):
        return place(points, x, y, angle, scale, flip)
    palm = blob(p([(-62, -34), (-20, -56), (26, -58), (44, -30), (44, 34), (18, 56), (-28, 50), (-62, 32)]))
    fingers = [blob(p([(8, top), (48, top - 4), (72, top + 5), (74, top + 24), (50, top + 32), (8, top + 30)]))
               for top in (-60, -32, -4, 23)]
    thumb = blob(p([(-34, 14), (-8, -2), (28, -8), (54, -2), (58, 16), (40, 27), (6, 30), (-24, 42)]))
    a.back(palm, *fingers, thumb)
    a.fill(palm, LEATHER, [(blob(p([(-80, 4), (0, 8), (60, 30), (40, 80), (-80, 70)])), LEATHER_S),
                           (blob(p([(-48, -36), (-18, -48), (16, -50), (12, -42), (-16, -38), (-42, -26)])), LEATHER_H)])
    for f, top in zip(fingers, (-60, -32, -4, 23)):
        a.fill(f, SKIN, [(blob(p([(0, top + 16), (40, top + 18), (80, top + 12), (80, top + 40), (0, top + 40)])), SKIN_S),
                         (blob(p([(48, top + 1), (62, top + 5), (66, top + 11), (52, top + 8)])), SKIN_H)], edge=5)
    guard = blob(p([(6, -62, 1), (30, -64, 1), (36, -30), (36, 20), (28, 54, 1), (4, 52, 1), (12, 10), (12, -28)]))
    a.fill(guard, GOLD, [(blob(p([(-4, -70), (12, -66), (18, -20), (18, 20), (10, 60), (-6, 60)])), GOLD_S),
                         (blob(p([(27, -56), (33, -30), (33, 0), (28, 0), (26, -28)])), GOLD_H)], edge=5)
    a.fill(thumb, SKIN, [(blob(p([(-40, 26), (0, 14), (40, 12), (70, 8), (60, 40), (-30, 60)])), SKIN_S),
                         (blob(p([(10, -3), (34, -4), (48, 2), (30, 3), (12, 4)])), SKIN_H)], edge=5)


def arm(a, stations, far=False, flip=False):
    """Bare upper arm, wrapped forearm. `flip` when the limb's lit side is b."""
    t = Tube(stations)
    lit = -1 if flip else 1
    body = t.outline()
    a.back(body)
    a.fill(body, a.gradient([(0, SKIN if not far else "#dd9668"), (1, "#e2996b" if not far else "#c67f58")]), [
        (t.band(-lit, -lit * 0.05, 0, 1), SKIN_S),
        (t.band(-lit, -lit * 0.62, 0.05, 1), SKIN_D, 0.75),
        (t.band(lit * 0.82, lit * 0.5, 0.08, 0.42, 0.5), SKIN_H),
    ], edge=0)
    a.stroke([t.at(round(q * (len(t.s) - 1)), lit * s) for q, s in ((0.17, -0.55), (0.25, -0.2), (0.30, 0.3))], 5, SKIN_D)
    a.stroke([t.at(round(q * (len(t.s) - 1)), lit * s) for q, s in ((0.44, 0.75), (0.47, 0.4), (0.53, 0.25))], 5, SKIN_D)
    # The wrap.
    k0, k1 = 0.60, 1.0
    wrap = t.cloth(k0, k1, 11, 1.06)
    a.back(wrap, width=OUTER * 0.72)
    shade = RED_S if not far else RED_D
    a.fill(wrap, RED if not far else "#b02438", [
        (t.band(-lit * 1.2, -lit * 0.1, k0 - 0.05, k1), shade),
        (t.band(lit * 0.95, lit * 0.62, k0 + 0.03, k1 - 0.06, 0.4), RED_H),
    ])
    for q in (0.69, 0.78, 0.87):
        a.stroke(t.ring(q, 9, 1.08), 6)
    return t


def leg(a, stations, far=False, torn=False):
    t = Tube(stations)
    body = t.outline(open_end=True)
    a.back(body)
    top, low = (JEAN, "#31408a") if not far else ("#2d3a7c", "#243069")
    a.fill(body, a.gradient([(0, top), (1, low)]), [
        (t.band(-1, -0.02, 0, 1), JEAN_S if not far else JEAN_D),
        (t.band(-1, -0.6, 0.05, 1), JEAN_D, 0.8),
        (t.band(0.86, 0.6, 0.12, 0.46, 0.45), JEAN_H, 1 if not far else 0.5),
        (t.band(0.86, 0.62, 0.58, 0.88, 0.45), JEAN_H, 1 if not far else 0.5),
    ], edge=0)
    # Folds behind the knee and over the shoe.
    for q, bulge, span in ((0.47, -10, 0.55), (0.53, 6, 0.5), (0.80, 10, 0.6)):
        r = t.ring(q, bulge, 1.0)
        a.stroke(r[5:] if span < 0.58 else r[:7], 6)
    if torn:
        x, y = t.at(round(0.50 * (len(t.s) - 1)), 0.32)
        tear = blob(place([(-34, -10, 1), (-14, -16), (2, -26, 1), (12, -14), (34, -12, 1), (26, 2), (36, 14, 1),
                           (8, 16), (-6, 27, 1), (-14, 14), (-36, 12, 1), (-26, 2)], x, y, 0.35, 1.05))
        a.fill(tear, SKIN, [(blob(place([(-50, -40), (50, -40), (40, -8), (0, -8), (-16, 40), (-50, 40)], x, y, 0.35)), SKIN_S)], edge=6)
        a.stroke(place([(-24, 0), (0, 3), (26, 0)], x, y, 0.35), 6, "#a9b9f2")
    # The rolled cuff.
    cuff = t.cloth(0.87, 1.0, 12, 1.16)
    a.back(cuff, width=OUTER * 0.72)
    a.fill(cuff, "#8ea2ea" if not far else "#6275c2", [(t.band(-1.3, 0.0, 0.8, 1.0), "#5d70c0" if not far else "#44549b")])
    return t


def shoe(a, x, y, angle=0.0, scale=1.0, far=False):
    """A high-top; (x, y) is the ankle, the sole lies 78 below it."""
    def p(points):
        return place(points, x, y, angle, scale)
    upper = blob(p([(-48, -44, 1), (-4, -36), (42, -48, 1), (54, -14), (92, 8), (134, 22), (152, 52), (146, 66, 1), (-60, 66, 1), (-60, 20)]))
    sole = blob(p([(-68, 46, 1), (0, 50), (90, 46), (156, 40, 1), (164, 62), (150, 80, 1), (-62, 80, 1), (-74, 64)]))
    a.back(upper, sole)
    red, shade = (RED, RED_S) if not far else ("#ab2338", RED_D)
    a.fill(upper, a.gradient([(0, red), (1, red)]), [
        (blob(p([(-80, -60), (-24, -50), (-22, 0), (10, 24), (90, 34), (160, 44), (160, 90), (-80, 90)])), shade),
        (blob(p([(62, -4), (98, 14), (126, 24), (120, 28), (88, 20), (60, 8)])), RED_H),
    ])
    toe = blob(p([(100, 6, 1), (134, 18), (156, 50), (150, 70, 1), (94, 70, 1), (90, 36)]))
    a.fill(toe, WHITE if not far else "#cfc6d8", [(blob(p([(80, 40), (120, 36), (170, 50), (160, 80), (80, 80)])), WHITE_S)], edge=5)
    patch = blob(p([(-30, -8), (0, -14), (12, 10), (-4, 32), (-30, 28), (-40, 8)]))
    a.fill(patch, GOLD, [(blob(p([(-50, 10), (0, 12), (20, 30), (-10, 50), (-50, 40)])), GOLD_S)], edge=5)
    for i in range(3):
        a.stroke(p([(30 + i * 19, -24 + i * 13), (46 + i * 17, -8 + i * 12), (52 + i * 16, 8 + i * 9)]), 12)
        a.stroke(p([(31 + i * 19, -23 + i * 13), (46 + i * 17, -8 + i * 12), (51 + i * 16, 6 + i * 9)]), 7, WHITE)
    a.fill(sole, WHITE if not far else "#cfc6d8", [(blob(p([(-90, 64), (0, 66), (100, 62), (180, 58), (180, 100), (-90, 100)])), WHITE_S)], edge=0)
    a.stroke(p([(-72, 47), (0, 51), (90, 47), (158, 41)]), 7)


def torso(a):
    body = blob([(452, 462, 1), (396, 476), (338, 506), (344, 570), (384, 650), (404, 730), (398, 786, 1),
                 (566, 786, 1), (566, 716), (606, 640), (646, 560), (642, 502), (596, 474), (560, 462, 1)])
    a.back(body)
    a.fill(body, a.gradient([(0, TANK), (1, "#ded5e2")]), [
        (blob([(330, 440), (470, 480), (486, 560), (476, 640), (486, 800), (330, 800)]), TANK_S),
        # Under the chest, down the middle, and the abs.
        (blob([(480, 604), (536, 622), (596, 598), (590, 612), (538, 642), (488, 632)]), TANK_S),
        (blob([(440, 740), (520, 752), (600, 730), (600, 800), (430, 800)]), TANK_S),
        # The head's shadow.
        (blob([(430, 440), (600, 440), (612, 496), (570, 530), (500, 536), (446, 520)]), TANK_D, 0.85),
    ])
    # Bare skin in the tank's neckline.
    neck_hole = blob([(470, 455, 1), (570, 455, 1), (578, 484), (548, 522), (508, 526), (474, 500)])
    a.fill(neck_hole, SKIN_S, [(blob([(500, 540), (520, 506), (560, 486), (600, 480), (600, 540)]), SKIN),
                               (blob([(450, 440), (590, 440), (584, 478), (530, 498), (470, 500)]), SKIN_D)], edge=6)
    a.stroke([(541, 540), (545, 580), (540, 618)], 5, TANK_D)
    a.stroke([(486, 612), (536, 630), (590, 604)], 5, TANK_D)
    a.stroke([(532, 650), (524, 700), (520, 740)], 5, TANK_D)
    a.stroke([(500, 684), (524, 690), (552, 680)], 4, TANK_D)


def jacket(a):
    """The open sleeveless leather jacket over the torso."""
    far = blob([(566, 462, 1), (610, 474), (654, 498), (660, 556), (622, 640), (588, 716), (588, 758, 1),
                (552, 752, 1), (570, 690), (586, 610), (584, 530)])
    near = blob([(462, 456, 1), (400, 470), (332, 500), (322, 540), (342, 600), (366, 676), (356, 742, 1),
                 (454, 752, 1), (466, 690), (480, 620), (478, 540)])
    a.back(far, near)
    a.fill(far, a.gradient([(0, RED), (1, "#b52639")]), [
        (blob([(540, 640), (600, 610), (640, 560), (680, 540), (680, 780), (530, 780)]), RED_S),
        (blob([(630, 500), (650, 512), (651, 548), (640, 566), (638, 530)]), RED_H),
        (blob([(540, 440), (580, 470), (598, 540), (596, 620), (570, 760), (540, 760)]), RED_D),
    ])
    a.fill(near, a.gradient([(0, RED), (1, "#bb273a")]), [
        (blob([(300, 480), (352, 520), (372, 600), (404, 680), (410, 800), (300, 800)]), RED_S),
        (blob([(300, 540), (338, 570), (360, 650), (378, 720), (380, 800), (300, 800)]), RED_D, 0.9),
        (blob([(452, 500), (470, 540), (470, 620), (456, 700), (452, 790), (500, 790), (500, 480)]), RED_D, 0.65),
        (blob([(396, 484), (430, 476), (438, 484), (404, 496), (372, 512), (374, 500)]), RED_H),
    ])
    # Seams, a pocket and studs.
    a.stroke([(362, 716), (408, 726), (456, 726)], 5, RED_D)
    a.stroke([(560, 726), (576, 730), (590, 726)], 5, RED_D)
    for x, y in ((456, 560), (455, 622), (446, 688)):
        a.body.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{GOLD}" stroke="{INK}" stroke-width="4"/>'
                      f'<circle cx="{x + 2}" cy="{y - 2}" r="2.6" fill="{GOLD_H}"/>')


def collar(a):
    far = blob([(566, 530, 1), (584, 506), (612, 486), (650, 470, 1), (664, 500), (650, 534), (604, 560, 1)])
    near = blob([(492, 566, 1), (442, 540), (394, 500), (378, 456), (384, 420, 1), (424, 454), (468, 482), (504, 510)])
    a.back(far, near)
    a.fill(far, RED_S, [(blob([(620, 470), (680, 470), (670, 530), (626, 556), (628, 510)]), RED)])
    a.fill(near, RED, [(blob([(370, 460), (412, 500), (464, 540), (496, 580), (370, 580)]), RED_S),
                       (blob([(392, 436), (420, 464), (460, 490), (450, 492), (414, 472), (392, 448)]), RED_H)])


def chain(a):
    pts = curve([(486, 516), (502, 560), (536, 582), (566, 560), (576, 520)], 12)
    a.stroke([(486, 516), (502, 560), (536, 582), (566, 560), (576, 520)], 13)
    d = path(pts, False)
    a.body.append(f'<path d="{d}" fill="none" stroke="{GOLD}" stroke-width="5" stroke-dasharray="8 4"/>')
    tag = blob([(522, 578, 1), (552, 576, 1), (556, 606), (540, 624, 1), (522, 608)])
    a.glow(538, 598, 46)
    a.fill(tag, GOLD, [(blob([(510, 596), (560, 590), (560, 630), (510, 630)]), GOLD_S),
                       (blob([(528, 583), (536, 582), (534, 596), (528, 598)]), GOLD_H)], edge=6)


def sash_tails(a):
    """The cloth tied at the hip, streaming back; the rig will let it trail."""
    long = blob([(420, 770, 1), (360, 790), (290, 850), (210, 876), (128, 862, 1), (150, 896), (138, 930, 1),
                 (232, 936), (322, 904), (392, 850), (440, 812, 1)])
    short = blob([(430, 780, 1), (384, 830), (340, 910), (276, 970), (236, 990, 1), (268, 1006), (276, 1034, 1),
                  (350, 984), (404, 900), (452, 820, 1)])
    a.back(short, long)
    a.fill(short, GOLD_S, [(blob([(420, 790), (376, 880), (310, 960), (250, 1000), (300, 1040), (460, 900), (460, 800)]), "#9a4c16")])
    a.fill(long, GOLD, [(blob([(440, 800), (360, 846), (280, 896), (190, 912), (120, 900), (120, 960), (330, 940), (460, 860)]), GOLD_S),
                        (blob([(380, 792), (310, 850), (230, 880), (240, 872), (300, 838), (360, 794)]), GOLD_H)])
    a.stroke([(410, 796), (340, 846), (262, 894)], 6)


def hips(a):
    pelvis = blob([(396, 740, 1), (566, 740, 1), (582, 786), (566, 812), (530, 832), (490, 872, 1), (420, 884), (366, 850), (378, 790)])
    a.fill(pelvis, JEAN, [(blob([(350, 730), (430, 750), (440, 830), (470, 900), (350, 900)]), JEAN_S),
                          (blob([(498, 720), (620, 720), (620, 900), (490, 900), (504, 850)]), "#2d3a7c"),
                          (blob([(380, 730), (600, 730), (600, 806), (500, 830), (380, 816)]), JEAN_D, 0.9)], edge=0)
    a.stroke([(512, 806), (508, 850), (486, 890)], 9)
    a.stroke([(396, 822), (430, 852), (470, 856)], 5, JEAN_D)


def sash(a):
    wrap = blob([(388, 736, 1), (470, 756), (574, 738, 1), (588, 772), (584, 800, 1), (490, 820), (384, 802, 1), (380, 768)])
    knot = blob([(396, 748), (436, 740), (462, 768), (452, 806), (414, 818), (386, 790)])
    a.back(wrap, knot)
    a.fill(wrap, GOLD, [(blob([(370, 780), (480, 796), (600, 772), (600, 830), (370, 830)]), GOLD_S),
                        (blob([(490, 764), (560, 752), (566, 758), (500, 774)]), GOLD_H)])
    a.stroke([(470, 772), (530, 778), (586, 766)], 5)
    a.stroke([(466, 794), (520, 800), (572, 790)], 5)
    a.fill(knot, GOLD, [(blob([(370, 780), (420, 780), (470, 790), (450, 830), (370, 830)]), GOLD_S),
                        (blob([(410, 752), (434, 750), (446, 764), (424, 762)]), GOLD_H)])
    a.stroke([(404, 768), (424, 782), (446, 784)], 5)


def head(a):
    neck = Tube([(500, 512, 40, 42), (520, 450, 40, 42), (532, 410, 42, 44)])
    n = neck.outline()
    a.back(n)
    a.fill(n, SKIN_S, [(blob([(440, 380), (620, 380), (610, 470), (540, 492), (450, 476)]), SKIN_D)], edge=0)

    face = blob([(452, 210), (560, 176), (660, 214), (684, 280), (678, 322), (686, 362), (676, 408), (650, 446),
                 (610, 470), (572, 468), (520, 440), (474, 398), (446, 330)])
    ear = blob([(470, 316), (444, 300), (420, 318), (424, 360), (448, 392), (474, 384)])
    skull = blob([(676, 236), (640, 160), (540, 126), (440, 150), (390, 230), (396, 320), (436, 390), (476, 372),
                  (486, 300), (520, 250)])
    quiff_back = blob([(400, 300, 1), (356, 262), (332, 206, 1), (374, 216), (362, 160), (372, 112, 1), (412, 150),
                       (424, 96), (462, 52, 1), (478, 100), (520, 60), (584, 26, 1), (580, 76), (640, 52), (716, 60, 1),
                       (696, 92), (742, 110), (770, 158, 1), (724, 156), (724, 200), (694, 246, 1), (670, 220), (600, 236),
                       (540, 262), (500, 306), (486, 352, 1), (456, 330), (430, 352, 1)])
    a.back(skull, face, ear, quiff_back)
    a.fill(skull, HAIR_S, edge=0)
    a.fill(face, a.gradient([(0, "#f8bd8b"), (1, SKIN)]), [
        # The cheek and jaw turn away from the light.
        (blob([(430, 200), (520, 240), (512, 320), (530, 384), (580, 430), (640, 452), (600, 500), (430, 460)]), SKIN_S),
        (blob([(430, 300), (470, 340), (500, 410), (560, 456), (600, 480), (430, 480)]), SKIN_D, 0.85),
        # The hair's shadow on the forehead.
        (blob([(480, 200), (690, 200), (690, 256), (640, 252), (570, 268), (520, 300), (496, 350), (470, 340)]), SKIN_S),
        (blob([(662, 344), (678, 360), (672, 392), (656, 404), (660, 376)]), SKIN_H),
        (blob([(604, 446), (632, 440), (640, 446), (612, 458)]), SKIN_H, 0.8),
    ], edge=0)
    a.fill(ear, SKIN, [(blob([(410, 300), (446, 330), (450, 370), (480, 390), (410, 410)]), SKIN_S)], edge=6)
    a.stroke([(462, 330), (440, 324), (438, 348), (454, 364)], 6, SKIN_D)
    a.body.append(f'<circle cx="438" cy="384" r="9" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>')

    eye(a, 572, 340, 1.0)
    eye(a, 656, 338, 0.72, far=True)
    # Brows: heavy, driving down to the nose.
    a.fill(blob([(522, 292, 1), (560, 280), (606, 300), (618, 324, 1), (590, 318), (556, 306), (526, 310)]), HAIR_S, edge=4)
    a.fill(blob([(636, 322, 1), (652, 298), (686, 284, 1), (686, 302), (664, 312)]), HAIR_S, edge=4)
    # Nose.
    a.stroke([(632, 344), (642, 372), (640, 386), (618, 388)], 7)
    a.fill(blob([(618, 392), (636, 390), (632, 400), (616, 400)]), SKIN_D, edge=0)
    # A cocky, one-sided grin with teeth.
    mouth = blob([(576, 418, 1), (612, 424), (654, 410, 1), (646, 432), (616, 442), (592, 434)])
    a.fill(mouth, WHITE, [(blob([(570, 432), (616, 434), (660, 424), (650, 450), (570, 450)]), WHITE_S)], edge=6)
    a.stroke([(566, 408), (572, 420), (582, 424)], 7)
    a.stroke([(604, 456), (618, 459), (630, 455)], 5, SKIN_D)
    # Band-aid on the cheek, a nick through the brow.
    a.fill(blob([(506, 384, 1), (546, 366, 1), (554, 384, 1), (514, 402, 1)]), "#fbe3bd",
           [(blob([(500, 398), (560, 374), (560, 410), (500, 420)]), "#d3ab84")], edge=5)
    a.stroke([(524, 377), (532, 395)], 4, "#b98a63")
    a.stroke([(537, 371), (545, 388)], 4, "#b98a63")
    a.body.append(f'<path d="M548,270L564,318" stroke="{SKIN}" stroke-width="7"/>')

    a.fill(quiff_back, a.gradient([(0, HAIR_M), (0.55, HAIR), (1, HAIR_S)], 0.8, 0, 0.3, 1), [
        (blob([(330, 200), (400, 240), (440, 210), (470, 260), (560, 220), (640, 210), (700, 230), (690, 260), (500, 370), (330, 340)]), HAIR_S),
        (blob([(486, 170), (540, 118), (620, 92), (700, 84), (640, 112), (580, 140), (530, 176), (500, 214)]), HAIR_H),
        (blob([(610, 164), (670, 134), (744, 136), (690, 156), (644, 182), (600, 196)]), HAIR_H),
        (blob([(410, 210), (424, 160), (456, 108), (450, 150), (440, 196), (430, 236)]), HAIR_H, 0.7),
    ])
    for line in ([(480, 104), (468, 160), (474, 220)], [(580, 80), (520, 130), (494, 200), (490, 262)],
                 [(692, 94), (610, 130), (556, 180), (530, 232)], [(724, 158), (660, 172), (612, 206)],
                 [(376, 218), (410, 262), (430, 312)]):
        a.stroke(line, 7)


def eye(a, x, y, squeeze, far=False):
    def p(points):
        return [(x + q[0] * squeeze, y + q[1], *q[2:]) for q in points]
    white = blob(p([(-34, -8, 1), (-6, -20), (28, -8), (36, 10, 1), (20, 24), (-10, 24), (-30, 10)]))
    a.fill(white, WHITE, [(blob(p([(-50, -30), (50, -30), (50, 0), (0, -8), (-50, 2)])), WHITE_S)], edge=0)
    self_clip = f"c{a.k}"
    ix = x + (10 if not far else 6) * squeeze
    a.body.append(f'<g clip-path="url(#{self_clip})">'
                  f'<ellipse cx="{ix}" cy="{y + 4}" rx="{17 * squeeze:.1f}" ry="21" fill="{GOLD_S}" stroke="{INK}" stroke-width="4"/>'
                  f'<ellipse cx="{ix}" cy="{y + 12}" rx="{12 * squeeze:.1f}" ry="11" fill="{GOLD}"/>'
                  f'<ellipse cx="{ix + 1}" cy="{y + 3}" rx="{7.5 * squeeze:.1f}" ry="10" fill="{INK}"/>'
                  f'<circle cx="{ix + 6 * squeeze:.1f}" cy="{y - 5}" r="{5.5 * squeeze:.1f}" fill="#fff"/></g>')
    a.fill(blob(p([(-42, -4, 1), (-24, -20), (0, -27), (28, -16), (40, 12, 1), (24, -4), (-2, -14), (-24, -8)])), INK, edge=0)
    a.stroke(p([(-26, 16), (-6, 27), (20, 26)]), 5)


def draw():
    a = Art()
    a.body.append('<ellipse cx="500" cy="1214" rx="330" ry="26" fill="#17131f" opacity="0.28"/>')
    # Far side first.
    arm(a, [(622, 522, 48, 48), (684, 584, 46, 44), (752, 636, 35, 36), (794, 572, 43, 41), (818, 500, 33, 33)], far=True, flip=True)
    fist(a, 836, 442, -0.75, 0.98)
    sash_tails(a)
    shoe(a, 640, 1130, 0.0, 0.98, far=True)
    leg(a, [(532, 800, 66, 62), (606, 884, 60, 58), (672, 962, 50, 52), (664, 1040, 46, 51), (644, 1096, 43, 45)], far=True)
    shoe(a, 262, 1134)
    near_leg = [(434, 806, 74, 72), (398, 900, 68, 70), (362, 980, 55, 54), (306, 1046, 51, 56), (270, 1096, 46, 46)]
    a.back(Tube(near_leg).outline(open_end=True))
    hips(a)
    leg(a, near_leg, torn=True)
    a.fill(blob([(388, 770), (480, 780), (502, 812), (496, 846), (440, 830), (376, 832)]), JEAN_S, edge=0)
    torso(a)
    sash(a)
    chain(a)
    jacket(a)
    head(a)
    collar(a)
    arm(a, [(352, 536, 56, 56), (302, 606, 52, 52), (262, 684, 36, 40), (328, 694, 45, 44), (398, 654, 35, 35)])
    fist(a, 454, 624, -0.42, 1.05)
    return a.svg()


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.write_text(draw(), encoding="utf-8")
    print(f"wrote {out}")
