"""Drawing kit for the vector characters: smooth shapes, limbs as tubes, cel shading and ink.

Used by the character scripts (tools/draw_bruno.py). Shapes are lists of points in design
units; light comes from the upper right.
"""

import math

INK = "#17131f"
OUTER = 13.0
INNER = 6.0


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
    """One SVG picture."""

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

    def glow(self, x, y, r, colour, strength=0.55):
        self.k += 1
        self.defs.append(f'<radialGradient id="g{self.k}"><stop offset="0" stop-color="{colour}" stop-opacity="{strength}"/>'
                         f'<stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>')
        self.body.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#g{self.k})"/>')

    def svg(self, x, y, width, height, scale):
        """The picture's area from (x, y), drawn at `scale`."""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width * scale:g}" height="{height * scale:g}" '
                f'viewBox="{x:g} {y:g} {width:g} {height:g}">'
                f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n')


def place(points, x, y, angle=0.0, scale=1.0, flip=False):
    c, s = math.cos(angle), math.sin(angle)
    out = []
    for p in points:
        px, py = p[0] * scale, p[1] * scale * (-1 if flip else 1)
        out.append((x + px * c - py * s, y + px * s + py * c, *p[2:]))
    return out
