# Fluid Vector Character: Bruno Redrawn and Re-rigged

Date: 2026-12-23. Status: approach and design approved by the user ("A ile başla").

## Intent

The user finds the character art and the animations very poor and wants very fluid animation and
Brawlhalla-like character art. Claude's reading: hits and movement should feel strong and smooth.

## What is wrong today

- Bruno's legs are so short that strides do not open; the run reads as a shuffle.
- The torso stays upright in the run and hardly twists in a punch.
- Limbs are rigid pieces on hinges, so he moves like a paper doll. Hair, vest and face never react.
- Idle holds a guard, but the jab starts and ends with the hands down, so poses pop between hits.
- Clips advance on the 60 Hz physics tick without interpolation, and
  `snap_2d_transforms_to_pixel` snaps parts to whole pixels.

## Goals

- Redraw Bruno: longer legs, broad shoulders, narrow waist, big hands and feet, a clear silhouette.
- Arms and legs bend as one continuous shape.
- Hands (fist, open, grip) and face (calm, strike, hurt, blink) change with the action.
- Strikes wind up, snap out and settle softly; hair and cloth follow the body late.
- All grounded clips start from and return to one guard pose.
- Motion is drawn at the monitor's refresh rate.

## Non-goals

- Weapons, items, props and maps: next piece of work.
- Gameplay numbers: hitbox 12x28, damage, speeds, reach and hit windows do not change.

## Anti-goals

- Copying a Brawlhalla character, costume or look. The style is a genre, Bruno is original.
- Damage or hit detection that depends on art.

## Approaches

- **A. Bending vector character (picked).** SVG art on a 2D skeleton; limb art is bent along a smooth
  curve through its joints. Fluid, aims at any angle, closest to the target look. Cost: the rig
  and the clips are rebuilt.
- B. Blender 3D model with toon render to frames. Natural body turns, but fixed frames, hard
  aiming and a 3D feel.

## Order and review gates

1. Standing drawing of the new Bruno. The user approves the look.
2. Idle, run and the punch combo, moving in the game. The user approves the motion.
3. The remaining clips, aim pose, held items and tests.

The implementation plan for steps 2 and 3 is written after gate 1, because the joints and limb
proportions come from the approved drawing.

## Left to the builder

- How limb art is bent (mesh along a curve) and how trailing parts are simulated.
- Joint positions, clip format changes and which tests need new measured values.
- No new dependencies without asking the user.
