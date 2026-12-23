"""Draws Bruno, the street brawler, as the parts of his bending rig and writes his rig.json.

Run from the project root: python tools/draw_bruno.py
He stands three-quarter view facing right: the near arm and leg (left on screen) are the
rig's "front" limbs, the far ones the "back" limbs. Body parts share one canvas, so pivots
are canvas points. An arm or leg is one picture, drawn hanging straight down, that the game
bends along its joints; so are the sash tails. Shapes are in design units; files and
rig.json are in art pixels, 8 per world pixel (CharacterData.pixels_per_unit).
"""

import json
import math
from pathlib import Path

from vector_art import INK, OUTER, Art, Tube, blob, curve, path, place

OUT = Path("assets/characters/bruno")
CANVAS = (1000, 1300)
# 34 world px from the soles to the top of the hair in the fighting stance.
SCALE = 0.23
FEET = (490, 1257)

SKIN, SKIN_S, SKIN_D, SKIN_H = "#f0ae7c", "#c9764f", "#9c4f3c", "#ffd9ae"
HAIR, HAIR_S, HAIR_M, HAIR_H = "#3d2a5c", "#22163a", "#5d3f8c", "#9a74d6"
RED, RED_S, RED_D, RED_H = "#d42f3c", "#971c36", "#5f1230", "#ff7266"
TANK, TANK_S, TANK_D = "#f3eee6", "#bfb3cd", "#8f82a8"
JEAN, JEAN_S, JEAN_D, JEAN_H = "#3a4b96", "#263067", "#181d47", "#6d86dc"
LEATHER, LEATHER_S, LEATHER_H = "#38324f", "#1f1a30", "#746c9c"
GOLD, GOLD_S, GOLD_H = "#ffb92e", "#c9701b", "#fff0a6"
WHITE, WHITE_S = "#f7f3ee", "#b6abc4"

# Joints with the limbs hanging straight down, and how long each bone is.
UPPER_ARM, FOREARM, THIGH, SHIN = 173, 148, 195, 178
SHOULDER = {"front": (352, 536), "back": (622, 522)}
HIP = {"front": (434, 806), "back": (536, 802)}
FIST = 58
PIVOTS = {"pelvis": (486, 790), "torso": (484, 772), "head": (518, 468)}
for side in ("front", "back"):
    (sx, sy), (hx, hy) = SHOULDER[side], HIP[side]
    PIVOTS |= {
        f"arm_{side}_upper": (sx, sy), f"arm_{side}_lower": (sx, sy + UPPER_ARM),
        f"hand_{side}": (sx, sy + UPPER_ARM + FOREARM),
        f"leg_{side}_upper": (hx, hy), f"leg_{side}_lower": (hx, hy + THIGH), f"foot_{side}": (hx, hy + THIGH + SHIN),
    }
POINTS = {"head_top": (520, 40)}
for side in ("front", "back"):
    (wx, wy), (ax, ay) = PIVOTS[f"hand_{side}"], PIVOTS[f"foot_{side}"]
    POINTS |= {f"hand_{side}": (wx, wy + FIST), f"heel_{side}": (ax - 66, ay + 78), f"toe_{side}": (ax + 152, ay + 78)}

# Back to front.
DRAW_ORDER = [
    "sash_short", "sash_long", "arm_back", "hand_back", "pelvis_ink", "foot_back", "leg_back", "foot_front", "leg_front",
    "pelvis", "torso", "hair_ink", "head", "face", "hair", "collar", "arm_front", "hand_front",
]
HAIR_PIVOT = (560, 250)
HAIR_SPRING = {"stiffness": 260, "damping": 13, "sway": 0.0011, "limit": 0.16}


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
        (t.band(-lit, -lit * 0.62, 0, 1), SKIN_D, 0.75),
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
        (t.band(-1, -0.6, 0, 1), JEAN_D, 0.8),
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
    a.glow(538, 598, 46, GOLD)
    a.fill(tag, GOLD, [(blob([(510, 596), (560, 590), (560, 630), (510, 630)]), GOLD_S),
                       (blob([(528, 583), (536, 582), (534, 596), (528, 598)]), GOLD_H)], edge=6)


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


def hips(a):
    """The seat of the jeans, over the tops of both legs; its ink is a part of its own."""
    a.fill(HIPS, JEAN, [
        (blob([(330, 720), (428, 740), (436, 800), (440, 900), (330, 900)]), JEAN_S),
        (blob([(330, 720), (384, 750), (384, 800), (376, 900), (330, 900)]), JEAN_D, 0.8),
        (blob([(500, 720), (640, 720), (640, 900), (496, 900), (506, 850)]), "#2d3a7c"),
        (blob([(330, 730), (620, 730), (620, 806), (500, 834), (330, 822)]), JEAN_D, 0.85),
    ], edge=0)
    a.stroke([(512, 806), (508, 840), (494, 868)], 8)


HIPS = blob([(392, 740, 1), (566, 740, 1), (590, 790), (594, 826), (560, 850), (512, 868), (470, 862), (420, 858), (374, 838), (372, 790)])
FACE = blob([(452, 210), (560, 176), (660, 214), (684, 280), (678, 322), (686, 362), (676, 408), (650, 446),
             (610, 470), (572, 468), (520, 440), (474, 398), (446, 330)])
EAR = blob([(470, 316), (444, 300), (420, 318), (424, 360), (448, 392), (474, 384)])
SKULL = blob([(676, 236), (640, 160), (540, 126), (440, 150), (390, 230), (396, 320), (436, 390), (476, 372),
              (486, 300), (520, 250)])
HAIR_SHAPE = blob([
    (400, 300, 1), (356, 262), (332, 206, 1), (374, 216), (362, 160), (372, 112, 1), (412, 150), (424, 96), (462, 52, 1),
    (478, 100), (520, 60), (584, 26, 1), (580, 76), (640, 52), (716, 60, 1), (696, 92), (742, 110), (770, 158, 1),
    (724, 156), (724, 200), (694, 246, 1), (670, 220), (600, 236), (540, 262), (500, 306), (486, 352, 1), (456, 330),
    (430, 352, 1)])


def head(a):
    """Neck, skull and the bare face; its expression and the hair are parts of their own."""
    neck = Tube([(500, 512, 40, 42), (520, 450, 40, 42), (532, 410, 42, 44)]).outline()
    a.back(neck)
    a.fill(neck, SKIN_S, [(blob([(440, 380), (620, 380), (610, 470), (540, 492), (450, 476)]), SKIN_D)], edge=0)
    a.back(SKULL, FACE, EAR)
    a.fill(SKULL, HAIR_S, edge=0)
    a.fill(FACE, a.gradient([(0, "#f8bd8b"), (1, SKIN)]), [
        # The cheek and jaw turn away from the light.
        (blob([(430, 200), (520, 240), (512, 320), (530, 384), (580, 430), (640, 452), (600, 500), (430, 460)]), SKIN_S),
        (blob([(430, 300), (470, 340), (500, 410), (560, 456), (600, 480), (430, 480)]), SKIN_D, 0.85),
        # The hair's shadow on the forehead.
        (blob([(480, 200), (690, 200), (690, 256), (640, 252), (570, 268), (520, 300), (496, 350), (470, 340)]), SKIN_S),
        (blob([(662, 344), (678, 360), (672, 392), (656, 404), (660, 376)]), SKIN_H),
        (blob([(604, 446), (632, 440), (640, 446), (612, 458)]), SKIN_H, 0.8),
    ], edge=0)
    a.fill(EAR, SKIN, [(blob([(410, 300), (446, 330), (450, 370), (480, 390), (410, 410)]), SKIN_S)], edge=6)
    a.stroke([(462, 330), (440, 324), (438, 348), (454, 364)], 6, SKIN_D)
    a.body.append(f'<circle cx="438" cy="384" r="9" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>')
    # Nose.
    a.stroke([(632, 344), (642, 372), (640, 386), (618, 388)], 7)
    a.fill(blob([(618, 392), (636, 390), (632, 400), (616, 400)]), SKIN_D, edge=0)
    # Band-aid on the cheek.
    a.fill(blob([(506, 384, 1), (546, 366, 1), (554, 384, 1), (514, 402, 1)]), "#fbe3bd",
           [(blob([(500, 398), (560, 374), (560, 410), (500, 420)]), "#d3ab84")], edge=5)
    a.stroke([(524, 377), (532, 395)], 4, "#b98a63")
    a.stroke([(537, 371), (545, 388)], 4, "#b98a63")


def face(a, mood="calm"):
    """The expression: eyes, brows and mouth. Moods: calm, strike, hurt, blink."""
    if mood in ("calm", "strike"):
        eye(a, 572, 340, 1.0)
        eye(a, 656, 338, 0.72, far=True)
    elif mood == "blink":
        a.stroke([(534, 340), (558, 354), (590, 354), (612, 344)], 11)
        a.stroke([(634, 344), (654, 354), (680, 342)], 10)
    else:
        a.stroke([(536, 326), (570, 342), (604, 346)], 11)
        a.stroke([(538, 366), (570, 354), (604, 346)], 10)
        a.stroke([(678, 324), (658, 338), (638, 344)], 10)
        a.stroke([(678, 360), (660, 352), (638, 344)], 9)
    lift = {"calm": 0, "strike": 7, "hurt": -10, "blink": 5}[mood]
    near = [(522, 292, 1), (560, 280), (606, 300), (618, 324, 1), (590, 318), (556, 306), (526, 310)]
    far = [(636, 322, 1), (652, 298), (686, 284, 1), (686, 302), (664, 312)]
    a.fill(blob([(q[0], q[1] + lift, *q[2:]) for q in near]), HAIR_S, edge=4)
    a.fill(blob([(q[0], q[1] + lift, *q[2:]) for q in far]), HAIR_S, edge=4)
    a.body.append(f'<path d="M548,{270 + lift}L564,{318 + lift}" stroke="{SKIN}" stroke-width="7"/>')
    if mood == "strike":
        # A shout, teeth bared.
        mouth = blob([(576, 412, 1), (612, 414), (656, 404, 1), (654, 436), (628, 456), (596, 450), (580, 432)])
        a.fill(mouth, "#6d1428", [
            (blob([(570, 400), (612, 412), (664, 398), (662, 418), (612, 427), (574, 424)]), WHITE),
            (blob([(590, 462), (606, 440), (640, 438), (650, 462)]), "#e0606a")], edge=7)
    elif mood == "hurt":
        mouth = blob([(584, 430, 1), (606, 414), (636, 410), (652, 420, 1), (644, 440), (612, 446)])
        a.fill(mouth, WHITE, [(blob([(570, 432), (616, 430), (660, 426), (650, 460), (570, 460)]), WHITE_S)], edge=7)
        a.stroke([(600, 420), (606, 442)], 5)
        a.stroke([(624, 414), (628, 440)], 5)
    else:
        # A cocky, one-sided grin.
        mouth = blob([(576, 418, 1), (612, 424), (654, 410, 1), (646, 432), (616, 442), (592, 434)])
        a.fill(mouth, WHITE, [(blob([(570, 432), (616, 434), (660, 424), (650, 450), (570, 450)]), WHITE_S)], edge=6)
        a.stroke([(566, 408), (572, 420), (582, 424)], 7)
        a.stroke([(604, 456), (618, 459), (630, 455)], 5, SKIN_D)


def eye(a, x, y, squeeze, far=False):
    def p(points):
        return [(x + q[0] * squeeze, y + q[1], *q[2:]) for q in points]
    white = blob(p([(-34, -8, 1), (-6, -20), (28, -8), (36, 10, 1), (20, 24), (-10, 24), (-30, 10)]))
    a.fill(white, WHITE, [(blob(p([(-50, -30), (50, -30), (50, 0), (0, -8), (-50, 2)])), WHITE_S)], edge=0)
    clip = f"c{a.k}"
    ix = x + (10 if not far else 6) * squeeze
    a.body.append(f'<g clip-path="url(#{clip})">'
                  f'<ellipse cx="{ix}" cy="{y + 4}" rx="{17 * squeeze:.1f}" ry="21" fill="{GOLD_S}" stroke="{INK}" stroke-width="4"/>'
                  f'<ellipse cx="{ix}" cy="{y + 12}" rx="{12 * squeeze:.1f}" ry="11" fill="{GOLD}"/>'
                  f'<ellipse cx="{ix + 1}" cy="{y + 3}" rx="{7.5 * squeeze:.1f}" ry="10" fill="{INK}"/>'
                  f'<circle cx="{ix + 6 * squeeze:.1f}" cy="{y - 5}" r="{5.5 * squeeze:.1f}" fill="#fff"/></g>')
    a.fill(blob(p([(-42, -4, 1), (-24, -20), (0, -27), (28, -16), (40, 12, 1), (24, -4), (-2, -14), (-24, -8)])), INK, edge=0)
    a.stroke(p([(-26, 16), (-6, 27), (20, 26)]), 5)


def hair(a):
    a.fill(HAIR_SHAPE, a.gradient([(0, HAIR_M), (0.55, HAIR), (1, HAIR_S)], 0.8, 0, 0.3, 1), [
        (blob([(330, 200), (400, 240), (440, 210), (470, 260), (560, 220), (640, 210), (700, 230), (690, 260), (500, 370), (330, 340)]), HAIR_S),
        (blob([(486, 170), (540, 118), (620, 92), (700, 84), (640, 112), (580, 140), (530, 176), (500, 214)]), HAIR_H),
        (blob([(610, 164), (670, 134), (744, 136), (690, 156), (644, 182), (600, 196)]), HAIR_H),
        (blob([(410, 210), (424, 160), (456, 108), (450, 150), (440, 196), (430, 236)]), HAIR_H, 0.7),
    ])
    for line in ([(480, 104), (468, 160), (474, 220)], [(580, 80), (520, 130), (494, 200), (490, 262)],
                 [(692, 94), (610, 130), (556, 180), (530, 232)], [(724, 158), (660, 172), (612, 206)],
                 [(376, 218), (410, 262), (430, 312)]):
        a.stroke(line, 7)


def open_hand(a, x, y, angle, scale=1.0):
    """Spread fingers, for falls, flinches and balance."""
    def p(points):
        return place(points, x, y, angle, scale)
    palm = blob(p([(-62, -32), (-20, -50), (22, -46), (36, -10), (26, 36), (-22, 46), (-62, 30)]))
    fingers = []
    for base, turn, length in (((8, -38), -0.42, 66), ((22, -16), -0.12, 74), ((22, 8), 0.16, 70), ((10, 28), 0.46, 58)):
        fingers.append(blob(p(place([(0, -13), (length * 0.6, -14), (length, -8), (length + 6, 3), (length - 6, 13), (0, 14)], *base, turn))))
    thumb = blob(p([(-34, -34), (-20, -62), (4, -86), (20, -84), (18, -66), (4, -40), (-8, -26)]))
    a.back(palm, thumb, *fingers)
    for f in (thumb, *fingers):
        a.fill(f, SKIN, edge=5)
    a.fill(palm, LEATHER, [(blob(p([(-80, 4), (0, 8), (50, 10), (40, 80), (-80, 70)])), LEATHER_S),
                           (blob(p([(-48, -32), (-18, -42), (14, -40), (8, -34), (-16, -31), (-42, -22)])), LEATHER_H)])


def sash_tail(a, length, near):
    """A tail of the waist sash hanging straight down from (0, 0), its end cut to a V."""
    shape = blob([(-20, -14, 1), (20, -14, 1), (30, length * 0.4), (42, length * 0.75), (46, length, 1), (4, length - 34, 1),
                  (-36, length + 4, 1), (-34, length * 0.7), (-28, length * 0.35)])
    a.back(shape)
    if near:
        a.fill(shape, GOLD, [
            (blob([(-60, -20), (-2, -20), (0, length * 0.5), (-8, length), (-60, length + 20)]), GOLD_S),
            (blob([(14, 10), (20, length * 0.4), (32, length * 0.8), (24, length * 0.6), (12, length * 0.3)]), GOLD_H)])
        a.stroke([(2, 20), (4, length * 0.4), (6, length * 0.7)], 6)
    else:
        a.fill(shape, GOLD_S, [(blob([(-60, -20), (0, -20), (4, length * 0.5), (0, length), (-60, length + 20)]), "#9a4c16")])


# The rig --------------------------------------------------------------------------------

def group(*draws):
    a = Art()
    for draw in draws:
        draw(a)
    return a


def hand(side, draw):
    """A hand hanging from its wrist, its knuckles towards the floor."""
    x, y = PIVOTS[f"hand_{side}"]
    return group(lambda a: draw(a, x, y + FIST, math.pi / 2, 1.05 if side == "front" else 0.98))


def ink(shape):
    return group(lambda a: a.back(shape))


PARTS = {
    "pelvis_ink": ink(HIPS), "pelvis": group(hips), "torso": group(torso, sash, chain, jacket), "collar": group(collar),
    "head": group(head), "hair_ink": ink(HAIR_SHAPE), "hair": group(hair),
    "face": group(face), **{f"face_{mood}": group(lambda a, m=mood: face(a, m)) for mood in ("strike", "hurt", "blink")},
    **{f"hand_{s}": hand(s, fist) for s in ("front", "back")},
    **{f"hand_{s}_open": hand(s, open_hand) for s in ("front", "back")},
    **{f"foot_{s}": group(lambda a, s=s: shoe(a, *PIVOTS[f"foot_{s}"], 0.0, 1.0, s == "back")) for s in ("front", "back")},
}
# Bent pictures: how to draw one hanging from (0, 0), and the joints or length it follows.
LIMBS = {
    "arm_front": (group(lambda a: arm(a, [(0, 0, 56, 56), (0, 76, 52, 53), (0, 173, 40, 42), (0, 232, 47, 45), (0, 321, 35, 35)])), "arm"),
    "arm_back": (group(lambda a: arm(a, [(0, 0, 48, 48), (0, 76, 46, 45), (0, 173, 37, 38), (0, 232, 43, 41), (0, 321, 33, 33)], far=True)), "arm"),
    "leg_front": (group(lambda a: leg(a, [(0, 0, 74, 72), (0, 98, 68, 70), (0, 195, 55, 55), (0, 278, 51, 56), (0, 340, 46, 46)], torn=True)), "leg"),
    "leg_back": (group(lambda a: leg(a, [(0, 0, 66, 62), (0, 98, 60, 58), (0, 195, 50, 52), (0, 278, 46, 51), (0, 340, 43, 45)], far=True)), "leg"),
}
CLOTH = {
    "sash_long": (group(lambda a: sash_tail(a, 320, True)), (420, 786), 320),
    "sash_short": (group(lambda a: sash_tail(a, 236, False)), (432, 792), 236),
}
# A bent picture's area around its root: half its width, above the root, and past its end.
HALF, ABOVE, BELOW = 100, 95, 60


def art(point):
    return [round(v * SCALE, 2) for v in point]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    rig = {
        "character": "bruno", "canvas": art(CANVAS), "feet": art(FEET), "draw_order": DRAW_ORDER,
        "pivots": {k: art(v) for k, v in PIVOTS.items()}, "points": {k: art(v) for k, v in POINTS.items()},
        "extras": {
            "pelvis_ink": {"parent": "pelvis"}, "collar": {"parent": "torso"}, "face": {"parent": "head"},
            "hair_ink": {"parent": "head", "pivot": art(HAIR_PIVOT), "spring": HAIR_SPRING},
            "hair": {"parent": "head", "pivot": art(HAIR_PIVOT), "spring": HAIR_SPRING},
        },
        "variants": {"face": ["strike", "hurt", "blink"], "hand_front": ["open"], "hand_back": ["open"]},
        "limbs": {}, "cloth": {},
    }
    for name, picture in PARTS.items():
        (OUT / f"{name}.svg").write_text(picture.svg(0, 0, *CANVAS, SCALE), encoding="utf-8", newline="\n")
    for name, (picture, kind) in LIMBS.items():
        side = name.split("_")[1]
        length = UPPER_ARM + FOREARM if kind == "arm" else THIGH + SHIN
        (OUT / f"{name}.svg").write_text(picture.svg(-HALF, -ABOVE, HALF * 2, ABOVE + length + BELOW, SCALE), encoding="utf-8", newline="\n")
        joints = [f"{name}_upper", f"{name}_lower", f"{'hand' if kind == 'arm' else 'foot'}_{side}"]
        rig["limbs"][name] = {"joints": joints, "root": art((HALF, ABOVE))}
    for name, (picture, pivot, length) in CLOTH.items():
        (OUT / f"{name}.svg").write_text(picture.svg(-HALF, -ABOVE, HALF * 2, ABOVE + length + BELOW, SCALE), encoding="utf-8", newline="\n")
        rig["cloth"][name] = {"parent": "pelvis", "pivot": art(pivot), "root": art((HALF, ABOVE)), "length": art((length,))[0]}
    (OUT / "rig.json").write_text(json.dumps(rig, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {len(PARTS) + len(LIMBS) + len(CLOTH)} pictures to {OUT}")


if __name__ == "__main__":
    main()
