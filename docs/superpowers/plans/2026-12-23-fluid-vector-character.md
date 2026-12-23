# Fluid Vector Character Implementation Plan (gate 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** The approved Bruno moves in the game with bending limbs: idle, walk, run and the punch combo.

**Architecture:** The 15 named joints stay, so the fighter, aim and old clips keep working. An arm or
leg is one texture bent by a mesh along its joints (`BentStrip`); hair, collar and sash are extra parts,
hair and sash moved by springs. Clips stay JSON but are baked by a Python tool that solves the
limbs from hand and foot targets.

**Tech Stack:** Godot 4.7 GDScript, Python standard library. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-23-fluid-vector-character-design.md`

## Global Constraints

- Hitbox 12x28, damage, speeds, reach and hit windows do not change; art never decides a hit.
- Jab 0.12 / 0.08 / 0.2 s and hook 0.18 / 0.08 / 0.3 s: full reach lands on the hit window's opening.
- All grounded clips start from and return to the guard pose.
- A rig without the new `rig.json` fields still builds (`tests/fixtures/svg_rig`).

## Review Focus

- A fighter turning around: limbs and sash mirror at once, no stretched frame.
- Respawn or spawn at a new place: no streak from the old position, the sash does not whip.
- An attack cancelled by a hit: hands, face and limb lengths go back to normal.
- Drawing a gun mid-combo or after one: shoulders return to rest once the aim ends.
- A paused game (Esc) or a freeze at match end: springs stop with the body.

## Tasks

### 1. Art: `tools/vector_art.py`, `tools/draw_bruno.py`
Shared drawing code moves out of `tools/bruno_concept.py` (deleted). `draw_bruno.py` writes the part
SVGs and `rig.json`. Limbs are drawn hanging straight down. New `rig.json` fields:
`draw_order` (back to front), `limbs` (`joints` upper/lower/end, `size`, `root`), `extras`
(`parent`, `pivot`, optional `spring`), `cloth` (`parent`, `pivot`, `size`, `length`, `rest`) and
`variants` (part to list of names, files `<part>_<name>.svg`).

### 2. Bending limbs: `scenes/fighter/bent_strip.gd`, `character_rig.gd`
- `BentStrip.bend(points: PackedVector2Array)`: draws its texture along a smooth path.
- `BentStrip.limb_path(root, joint, tip) -> PackedVector2Array` (static): rounded corner at the joint.
- `CharacterRig.update_strips()`; `CharacterRig.show_variant(part, name)`.
- Test `tests/test_bent_limbs.gd`: a strip's ends stay on the joints in straight, 90 and 150 degree
  bends; its width stays within 25% outside the bend; unknown variant falls back to the base.

### 3. Trailing parts: `scenes/fighter/rig_spring.gd`
Hair lags the head's turn and the body's speed; the sash is a chain of points. Test in
`tests/test_bent_limbs.gd`: trails backwards while running, settles at rest, does not jump on a teleport.

### 4. Clips: `tools/animate.py`, `rig_animator.gd`
`animate.py` bakes `idle`, `aim_idle`, `walk`, `run`, `jab_1`, `jab_2`, `jab_3`, `hook`. Clip keys gain
`shift` (joint offset) and `show` (variant); `stretch` lengthens the bone without scaling the hand.
The animator advances in `_process`. Test `tests/test_strike_clips.gd`: strikes begin and end in
the guard, the fist is at full reach within 1/24 s of the window opening, planted run feet do not slide.

### 5. Display rate
Physics interpolation on, pixel snapping off, `reset_physics_interpolation()` wherever a node is
placed after it enters the tree.

### 6. Fit and verify
Measure Bruno's aim values, run `tools/plant_feet.py` for the clips of gate 3, all suites pass, check
in the running game, render a preview video.
