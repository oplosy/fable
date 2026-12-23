"""Makes the fluid animation clips (assets/animations/*.json) from poses.

Run from the project root: python tools/animate.py [clip ...]
A pose says where the body, the fists and the feet are; the arms and legs are solved to reach
them on every frame, so a planted foot stays planted and a fist lands where it is sent. The
frames are baked into the angle clips that RigAnimator plays.

Units are design units of the reference rig (assets/characters/bruno, see draw_bruno.py):
x ahead of the fighter's origin, heights above the floor. 35 units are about 1 world px.
Angles are degrees, clockwise positive while facing right.
"""

import json
import math
import sys
from pathlib import Path

from draw_bruno import FEET, FIST, FOREARM, PIVOTS, SCALE, SHIN, THIGH, UPPER_ARM

OUT = Path("assets/animations")
# Same as RigAnimator.REFERENCE_LEG_LENGTH: "root" and "shift" are written for a leg this long.
REFERENCE_LEG_LENGTH = 39.0
TO_CLIP = SCALE / ((FEET[1] - PIVOTS["leg_front_upper"][1]) * SCALE / REFERENCE_LEG_LENGTH)
WORLD = SCALE / 8.0
FPS = 60
SOLE = 78
# Where a tilted sneaker touches the floor, from the ankle.
BALL, HEEL = (138, SOLE), (-62, SOLE)
MAX_STRETCH = 1.45

# The guard every grounded clip starts from and returns to.
GUARD = {
    "root": (0, 43), "pelvis": 0, "torso": 2, "head": -1,
    "fist_front": (-34, 588, -24), "fist_back": (344, 768, -46),
    "foot_front": (-228, 0, 0), "foot_back": (152, 0, 0),
    "shoulder_front": (0, 0), "shoulder_back": (0, 0), "hip_front": (0, 0), "hip_back": (0, 0),
}


def rotate(p, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return p[0] * c - p[1] * s, p[0] * s + p[1] * c


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def reach(start, target, upper, lower, side):
    """Screen angles (degrees) of two bones from `start` to `target`, and their stretch.
    `side` 1 bends the joint clockwise of the straight line, -1 the other way."""
    d = sub(target, start)
    distance = max(math.hypot(*d), abs(upper - lower) + 1)
    stretch = min(max(1.0, distance / (upper + lower - 0.5)), MAX_STRETCH)
    upper, lower = upper * stretch, lower * stretch
    distance = min(distance, upper + lower - 0.4)
    cosine = (upper ** 2 + distance ** 2 - lower ** 2) / (2 * upper * distance)
    first = math.atan2(d[1], d[0]) + side * math.acos(max(-1, min(1, cosine)))
    joint = (upper * math.cos(first), upper * math.sin(first))
    tip = (distance * math.cos(math.atan2(d[1], d[0])), distance * math.sin(math.atan2(d[1], d[0])))
    second = math.atan2(tip[1] - joint[1], tip[0] - joint[0])
    return math.degrees(first), math.degrees(second), stretch


def solve(pose):
    """The clip key (angles, root, shift, stretch) of a pose."""
    pelvis_at = add(PIVOTS["pelvis"], pose["root"])
    pelvis = pose["pelvis"]
    torso = pelvis + pose["torso"]
    torso_at = add(pelvis_at, rotate(sub(PIVOTS["torso"], PIVOTS["pelvis"]), pelvis))
    angles = {"pelvis": pelvis, "torso": pose["torso"], "head": pose["head"]}
    shift, stretch = {}, {}
    for side in ("front", "back"):
        slide = pose[f"shoulder_{side}"]
        shoulder = add(torso_at, rotate(add(sub(PIVOTS[f"arm_{side}_upper"], PIVOTS["torso"]), slide), torso))
        shift[f"arm_{side}_upper"] = [round(v * TO_CLIP, 3) for v in slide]
        if f"swing_{side}" in pose:
            # A swinging arm: the upper arm's and the elbow's angles, on the body.
            upper, elbow = pose[f"swing_{side}"]
            angles |= {f"arm_{side}_upper": upper, f"arm_{side}_lower": elbow, f"hand_{side}": 6}
            stretch |= {f"arm_{side}_upper": 1, f"arm_{side}_lower": 1}
        else:
            x, height, turn = pose[f"fist_{side}"]
            wrist = sub((FEET[0] + x, FEET[1] - height), rotate((FIST, 0), turn))
            first, second, long = reach(shoulder, wrist, UPPER_ARM, FOREARM, 1)
            # Bones hang down (90 degrees on screen) at rest.
            angles |= {f"arm_{side}_upper": first - 90 - torso, f"arm_{side}_lower": second - first, f"hand_{side}": turn - second}
            stretch |= {f"arm_{side}_upper": round(long, 3), f"arm_{side}_lower": round(long, 3)}
        slide = pose[f"hip_{side}"]
        hip = add(pelvis_at, rotate(add(sub(PIVOTS[f"leg_{side}_upper"], PIVOTS["pelvis"]), slide), pelvis))
        shift[f"leg_{side}_upper"] = [round(v * TO_CLIP, 3) for v in slide]
        ankle, pitch = ankle_of(pose[f"foot_{side}"])
        first, second, long = reach(hip, ankle, THIGH, SHIN, -1)
        angles |= {f"leg_{side}_upper": first - 90 - pelvis, f"leg_{side}_lower": second - first, f"foot_{side}": pitch - second + 90}
        stretch |= {f"leg_{side}_upper": round(long, 3), f"leg_{side}_lower": round(long, 3)}
    return {"root": [round(v * TO_CLIP, 3) for v in pose["root"]], "angles": angles, "shift": shift, "stretch": stretch}


def ankle_of(foot):
    """The ankle of a foot (x, lift, pitch) that tilts over its ball or heel; x and lift are
    where the ankle of the same foot lying flat would be."""
    x, lift, pitch = foot
    touch = BALL if pitch > 0 else HEEL
    flat = (FEET[0] + x, FEET[1] - SOLE - lift)
    return sub(add(flat, touch), rotate(touch, pitch)), pitch


# Moving between poses -------------------------------------------------------------------

def mix(a, b, w):
    if isinstance(a, tuple):
        return tuple(p + (q - p) * w for p, q in zip(a, b))
    return a + (b - a) * w


EASES = {
    "linear": lambda t: t,
    "in": lambda t: t ** 2.2,
    "swing": lambda t: t ** 1.6,
    "out": lambda t: 1 - (1 - t) ** 2.4,
    "inout": lambda t: t * t * t * (t * (6 * t - 15) + 10),
    # Shoots past the pose and settles back.
    "over": lambda t: 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2,
}


def pose(base=GUARD, **changes):
    return {**base, **changes}


def between(keys, t):
    """The pose at `t` from (time, pose, ease into it) keys. A key's `late` parts (part ->
    seconds) arrive after the rest of the body."""
    out = {}
    for part in keys[0][1]:
        late = LATE.get(part, 0.0) if 0 < t < keys[-1][0] else 0.0
        # Everything still ends on the last pose together.
        at = t - late * min(1.0, (keys[-1][0] - t) / 0.08)
        out[part] = keys[-1][1][part]
        for (t0, a, _), (t1, b, ease) in zip(keys, keys[1:]):
            if at <= t1:
                out[part] = mix(a[part], b[part], EASES[ease](max(0.0, min(1.0, (at - t0) / (t1 - t0)))))
                break
    return out


# The head turns after the body in every action.
LATE = {"head": 0.025}


def cycle(keys, phase):
    """A smooth closed curve through (phase, value...) keys, `phase` in 0..1."""
    phase %= 1.0
    n = len(keys)
    for i in range(n):
        p0, p1 = keys[i][0], keys[(i + 1) % n][0] + (1 if i == n - 1 else 0)
        at = phase if phase >= p0 or i < n - 1 else phase + 1
        if i == n - 1 and phase < keys[0][0]:
            at = phase + 1
        if p0 <= at <= p1:
            before, after = keys[i - 1], keys[(i + 2) % n]
            pb = before[0] - (1 if i == 0 else 0)
            pa = after[0] + (1 if i + 2 >= n else 0)
            w, span = (at - p0) / (p1 - p0), p1 - p0
            out = []
            for vb, v0, v1, va in zip(before[1:], keys[i][1:], keys[(i + 1) % n][1:], after[1:]):
                m0, m1 = (v1 - vb) / (p1 - pb) * span, (va - v0) / (pa - p0) * span
                out.append((2 * w ** 3 - 3 * w ** 2 + 1) * v0 + (w ** 3 - 2 * w ** 2 + w) * m0
                           + (3 * w ** 2 - 2 * w ** 3) * v1 + (w ** 3 - w ** 2) * m1)
            return tuple(out)
    raise ValueError(phase)


def wave(phase, shift=0.0):
    return math.sin(math.tau * (phase + shift))


# Clips ----------------------------------------------------------------------------------

def bake(name, length, at, loop=False, shows=(), reference_speed=0.0, fps=FPS):
    """Writes a clip from `at(t)`, a pose for every time."""
    count = round(length * fps)
    keys, last = [], {}
    for i in range(count + 1):
        t = length * i / count
        key = solve(at(0.0 if loop and i == count else t))
        for part, angle in key["angles"].items():
            near = last.get(part, 0.0)
            # The same turn as the frame before, never the long way around.
            last[part] = angle - 360 * round((angle - near) / 360)
            key["angles"][part] = round(last[part], 2)
        keys.append({"t": round(t, 4), **key})
    for time, shown in shows:
        min(keys, key=lambda k: abs(k["t"] - time))["show"] = shown
    clip = {"name": name, "loop": loop, "length": length, "linear": True}
    if reference_speed:
        clip["reference_speed"] = reference_speed
    lines = ",\n".join("    " + json.dumps(k, separators=(",", ":")) for k in keys)
    text = json.dumps(clip, indent=2)[:-2] + ',\n  "keys": [\n' + lines + "\n  ]\n}\n"
    (OUT / f"{name}.json").write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(keys)} frames")


def idle(calm=1.0, name="idle", low=43):
    """A boxer's light bounce, the fists circling a little behind it. `low` is how far the hips sink."""
    length = 3.2

    def at(t):
        bob, breath = t / 0.8, t / 1.6
        dip = 7 * calm * (1 - math.cos(math.tau * bob)) + 4 * calm * wave(breath)
        sway = 7 * calm * wave(breath, 0.1)
        p = pose(root=(sway, low + dip), torso=2 + 1.6 * calm * wave(breath, -0.08), head=-1 - 1.8 * calm * wave(breath, -0.16))
        x, y, turn = GUARD["fist_front"]
        p["fist_front"] = (x + sway + 7 * calm * wave(bob, -0.2), y - dip * 0.9 + 6 * calm * wave(bob, -0.3), turn + 2 * calm * wave(bob, -0.2))
        x, y, turn = GUARD["fist_back"]
        p["fist_back"] = (x + sway + 9 * calm * wave(bob, -0.3), y - dip * 0.9 + 8 * calm * wave(bob, -0.4), turn + 3 * calm * wave(bob, -0.3))
        return p

    bake(name, length, at, loop=True, shows=[(0, {}), (2.35, {"face": "blink"}), (2.47, {"face": ""})], fps=30)


def stride(name, speed, length, plant, stance, swing, body):
    """A running cycle. The planted foot goes back exactly as fast as the body goes ahead
    (`speed`, world px/s) for the share `stance` of the cycle, from `plant` ahead of the body."""
    travel = speed / WORLD * length * stance
    off = plant - travel

    ground = [(stance * w, plant - travel * w, 0, pitch) for w, pitch in ((0, -14), (0.2, 0), (0.45, 0), (0.7, 14), (1.0, 46))]

    def foot(phase):
        phase %= 1.0
        x, lift, pitch = cycle(ground + [(stance + (1 - stance) * p, dx, up, turn) for p, dx, up, turn in swing(off, plant)], phase)
        if phase <= stance:
            x, lift = plant - travel * phase / stance, 0.0
        return x, max(lift, 0.0), pitch

    def at(t):
        phase = t / length
        # The near foot lands at phase 0, the far one half a cycle later; the hips are low in
        # the middle of a step and fly between two.
        return {**pose(), "foot_front": foot(phase), "foot_back": foot(phase + 0.5), **body(phase, (phase * 2 - stance) % 1.0)}

    bake(name, length, at, loop=True, reference_speed=speed)


def run():
    def swing(off, plant):
        return [(0.16, off - 40, 90, 78), (0.36, off + 130, 215, 84), (0.58, 60, 205, 36), (0.8, plant + 30, 110, -8), (0.93, plant + 38, 34, -20)]

    def body(phase, step):
        turn = math.cos(math.tau * phase)
        drop = math.cos(math.tau * step)
        return {
            "root": (10, 34 + 24 * drop), "pelvis": 9 + 2 * drop, "torso": 13 + 3 * math.cos(math.tau * (step - 0.12)),
            "head": -14 - 3 * math.cos(math.tau * (step - 0.22)),
            # Shoulders and hips turn against each other.
            "shoulder_front": (30 - 62 * turn, 0), "shoulder_back": (-24 + 48 * turn, 4), "hip_front": (26 * turn, 0), "hip_back": (-26 * turn, 0),
            "swing_front": (4 + 66 * math.cos(math.tau * (phase - 0.03)), -98 + 22 * math.cos(math.tau * (phase - 0.09))),
            "swing_back": (4 - 66 * math.cos(math.tau * (phase - 0.03)), -98 - 22 * math.cos(math.tau * (phase - 0.09))),
        }

    stride("run", 123.0, 0.44, 215, 0.28, swing, body)


def walk():
    def swing(off, plant):
        return [(0.18, off - 10, 50, 56), (0.42, off + 170, 105, 44), (0.68, 80, 88, 8), (0.88, plant + 24, 34, -16)]

    def body(phase, step):
        turn = math.cos(math.tau * phase)
        drop = math.cos(math.tau * step)
        return {
            "root": (4, 34 + 13 * drop), "pelvis": 4 + drop, "torso": 6 + 1.6 * math.cos(math.tau * (step - 0.12)),
            "head": -7 - 1.8 * math.cos(math.tau * (step - 0.22)),
            "shoulder_front": (14 - 34 * turn, 0), "shoulder_back": (-10 + 26 * turn, 2), "hip_front": (16 * turn, 0), "hip_back": (-16 * turn, 0),
            "swing_front": (0 + 38 * math.cos(math.tau * (phase - 0.03)), -82 + 14 * math.cos(math.tau * (phase - 0.09))),
            "swing_back": (0 - 38 * math.cos(math.tau * (phase - 0.03)), -82 - 14 * math.cos(math.tau * (phase - 0.09))),
        }

    stride("walk", 88.0, 0.42, 190, 0.36, swing, body)


# A low squat: the shoulders stay near the 14 px a crouching fighter is tall.
SQUAT = pose(root=(-46, 212), pelvis=8, torso=20, head=-24, fist_front=(150, 420, -24), fist_back=(420, 520, -40),
             foot_front=(-236, 0, 34), foot_back=(176, 0, 0))


def crouch_idle():
    def at(t):
        breath = t / 1.6
        dip = 5 * (1 - math.cos(math.tau * breath))
        p = pose(SQUAT, root=(-46, 212 + dip), torso=20 + 1.4 * wave(breath, -0.1), head=-24 - 1.4 * wave(breath, -0.2))
        for side, late in (("front", 0.2), ("back", 0.3)):
            x, y, turn = SQUAT[f"fist_{side}"]
            p[f"fist_{side}"] = (x + 4 * wave(breath, -late), y - dip + 5 * wave(breath, -late), turn)
        return p

    bake("crouch_idle", 1.6, at, loop=True, fps=30)


def crouch_walk():
    def swing(off, plant):
        return [(0.2, off + 20, 46, 50), (0.5, off + 150, 70, 26), (0.85, plant + 14, 28, -10)]

    def body(phase, step):
        drop, turn = math.cos(math.tau * step), math.cos(math.tau * phase)
        p = {"root": (-40, 204 + 7 * drop), "pelvis": 9, "torso": 21 + 1.4 * math.cos(math.tau * (step - 0.12)), "head": -26,
             "hip_front": (12 * turn, 0), "hip_back": (-12 * turn, 0)}
        for side, way in (("front", -1), ("back", 1)):
            x, y, tilt = SQUAT[f"fist_{side}"]
            p[f"fist_{side}"] = (x + 26 * way * turn, y - 5 * drop, tilt)
        return p

    stride("crouch_walk", 50.0, 0.56, 190, 0.5, swing, body)


def strike(name, length, keys, face=(0.05, 0.62)):
    """A blow: `keys` are (time, pose, ease); it starts and ends in the guard."""
    keys = [(0.0, GUARD, "linear"), *keys, (length, GUARD, "inout")]
    # 100 frames a second, so a frame falls on the moment the hit window opens.
    bake(name, length, lambda t: between(keys, t), fps=100,
         shows=[(0, {}), (face[0], {"face": "strike"}), (length * face[1], {"face": ""})])


def jab_1():
    """The near fist, straight from the back foot with the whole body behind it."""
    strike("jab_1", 0.4, [
        (0.065, pose(root=(-34, 58), pelvis=-3, torso=-9, head=8, fist_front=(-214, 596, -6), fist_back=(270, 742, -58),
                     shoulder_front=(-26, 0), shoulder_back=(14, 0), foot_back=(176, 26, -8)), "out"),
        (0.12, pose(root=(104, 74), pelvis=7, torso=10, head=-13, fist_front=(590, 628, 0), fist_back=(196, 690, -70),
                    shoulder_front=(150, -8), shoulder_back=(-84, 10), hip_front=(26, 0), hip_back=(-14, 0),
                    foot_front=(-226, 0, 38), foot_back=(236, 0, 0)), "in"),
        (0.155, pose(root=(118, 78), pelvis=8, torso=12, head=-15, fist_front=(622, 622, 2), fist_back=(170, 676, -74),
                     shoulder_front=(162, -8), shoulder_back=(-92, 10), hip_front=(30, 0), hip_back=(-16, 0),
                     foot_front=(-222, 0, 44), foot_back=(236, 0, 0)), "out"),
        (0.215, pose(root=(110, 74), pelvis=7, torso=10, head=-13, fist_front=(588, 624, 0), fist_back=(180, 684, -72),
                     shoulder_front=(146, -8), shoulder_back=(-84, 10), hip_front=(26, 0), hip_back=(-14, 0),
                     foot_front=(-222, 0, 40), foot_back=(236, 0, 0)), "inout"),
    ])


def jab_2():
    """The far fist snaps out from the shoulder while the near one goes back to the chin."""
    strike("jab_2", 0.4, [
        (0.06, pose(root=(-14, 56), pelvis=-2, torso=-5, head=5, fist_front=(20, 604, -30), fist_back=(236, 712, -30),
                    shoulder_front=(20, 0), shoulder_back=(-34, 0), foot_back=(170, 22, -6)), "out"),
        (0.12, pose(root=(82, 62), pelvis=3, torso=9, head=-11, fist_front=(40, 640, -52), fist_back=(676, 648, -2),
                    shoulder_front=(-34, 2), shoulder_back=(62, 0), foot_front=(-226, 0, 20), foot_back=(230, 0, 0)), "in"),
        (0.15, pose(root=(92, 64), pelvis=3, torso=10, head=-12, fist_front=(44, 644, -54), fist_back=(712, 644, -1),
                    shoulder_front=(-40, 2), shoulder_back=(72, 0), foot_front=(-224, 0, 24), foot_back=(230, 0, 0)), "out"),
        (0.205, pose(root=(84, 62), pelvis=3, torso=8, head=-10, fist_front=(40, 640, -52), fist_back=(666, 650, -3),
                     shoulder_front=(-34, 2), shoulder_back=(60, 0), foot_front=(-224, 0, 20), foot_back=(230, 0, 0)), "inout"),
    ])


def jab_3():
    """A rising blow: the body drops, then drives the near fist up through the chin."""
    strike("jab_3", 0.4, [
        (0.07, pose(root=(16, 112), pelvis=6, torso=17, head=-14, fist_front=(-40, 356, 18), fist_back=(290, 700, -60),
                    shoulder_front=(-20, 10), shoulder_back=(10, 6), foot_front=(-228, 0, 12)), "out"),
        (0.12, pose(root=(98, 56), pelvis=4, torso=4, head=-6, fist_front=(552, 604, -34), fist_back=(196, 640, -70),
                    shoulder_front=(140, -6), shoulder_back=(-76, 12), hip_front=(26, 0), hip_back=(-14, 0),
                    foot_front=(-196, 0, 42), foot_back=(206, 0, 0)), "in"),
        (0.18, pose(root=(104, 12), pelvis=-2, torso=-9, head=4, fist_front=(456, 880, -78), fist_back=(150, 600, -66),
                    shoulder_front=(118, -34), shoulder_back=(-84, 18), hip_front=(30, 0), hip_back=(-16, 0),
                    foot_front=(-160, 0, 60), foot_back=(206, 0, 14)), "out"),
        (0.24, pose(root=(92, 22), pelvis=-1, torso=-7, head=3, fist_front=(420, 868, -80), fist_back=(170, 620, -64),
                    shoulder_front=(100, -28), shoulder_back=(-70, 14), hip_front=(24, 0), hip_back=(-12, 0),
                    foot_front=(-170, 0, 50), foot_back=(206, 0, 6)), "inout"),
    ])


def hook():
    """The finisher: a deep coil, then a lunge that swings through the target."""
    strike("hook", 0.56, [
        (0.11, pose(root=(-86, 84), pelvis=-7, torso=-17, head=20, fist_front=(-290, 650, 172), fist_back=(330, 700, -30),
                    shoulder_front=(-46, 6), shoulder_back=(46, 0), foot_front=(-228, 0, 0), foot_back=(168, 46, -14)), "out"),
        (0.18, pose(root=(140, 92), pelvis=9, torso=10, head=-15, fist_front=(742, 626, 2), fist_back=(150, 640, -96),
                    shoulder_front=(176, -6), shoulder_back=(-104, 14), hip_front=(34, 0), hip_back=(-20, 0),
                    foot_front=(-216, 0, 48), foot_back=(330, 0, 0)), "swing"),
        (0.225, pose(root=(166, 102), pelvis=12, torso=18, head=-24, fist_front=(770, 520, 18), fist_back=(90, 590, -110),
                     shoulder_front=(186, 0), shoulder_back=(-116, 18), hip_front=(38, 0), hip_back=(-22, 0),
                     foot_front=(-200, 0, 58), foot_back=(330, 0, 0)), "out"),
        (0.32, pose(root=(160, 102), pelvis=12, torso=19, head=-24, fist_front=(620, 372, 52), fist_back=(100, 600, -104),
                    shoulder_front=(160, 6), shoulder_back=(-104, 18), hip_front=(34, 0), hip_back=(-20, 0),
                    foot_front=(-196, 0, 54), foot_back=(330, 0, 0)), "out"),
        (0.44, pose(root=(70, 66), pelvis=4, torso=8, head=-9, fist_front=(180, 480, 10), fist_back=(250, 700, -70),
                    shoulder_front=(50, 2), shoulder_back=(-36, 6), hip_front=(10, 0), hip_back=(-6, 0),
                    foot_front=(-226, 10, 20), foot_back=(236, 14, 0)), "inout"),
    ], face=(0.1, 0.66))


CLIPS = {
    "idle": idle, "aim_idle": lambda: idle(0.4, "aim_idle", low=112), "walk": walk, "run": run,
    "crouch_idle": crouch_idle, "crouch_walk": crouch_walk,
    "jab_1": jab_1, "jab_2": jab_2, "jab_3": jab_3, "hook": hook,
}


if __name__ == "__main__":
    for clip in sys.argv[1:] or CLIPS:
        CLIPS[clip]()
