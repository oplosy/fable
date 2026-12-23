# Game Design Requirements

Living list of agreed gameplay requirements. Add new items as they are decided; record open questions instead of guessing.

## Vision

- A desktop 2D action game inspired by the original Superfighters Flash game: its simple retro pixel-art look, with more polished combat mechanics and animation.
- The game is meant to be detailed: every interaction (who can hit whom, when a weapon drops, what a kick does to a jumping fighter) is thought through and written down here, not left to chance.

## Visual Direction

- Vector cutout look (user, session 12): pixel art is dropped for good, because the pixel designs could not be made. Characters take the stylized 2D vector look of games like Brawlhalla (bold outlines, flat or cel shading, chibi proportions with big heads and short readable limbs) and are animated as cutout rigs, not frame by frame. The art is original: no character, art or look is copied from an existing game. Claude draws and rigs all of it with the tools on the user's PC (Godot, Blender, others on request). All pixel art (characters, maps, items, props) was deleted; the rules below about pixel art are history.
- Vector pipeline (session 12, design `docs/superpowers/specs/2026-11-24-vector-cutout-art-design.md`): each body part is an SVG on one shared canvas, drawn by a generator script (`tools/draw_bruno.py`) that also writes `rig.json` (canvas, feet, pivots, points). Godot imports the SVGs at 5 texture px per world px (`CharacterData.pixels_per_unit` 5), the size they are shown at the closest zoom; the existing `CharacterRig` and the shared JSON clips animate them, and the head, torso and arms still turn toward the aim. Bold dark outline of one width, flat colours with one darker cel tone, light from the upper front.
- Art quality bar (user, session 13): Bruno's flat look was rejected. Every character must match the style and quality of the user's reference (a chibi armored winged warrior, Brawlhalla-like): thick dark outline with thinner inner lines, 2-3 cel tones per colour plus rim highlights, colour gradients in hair, glowing accents, layered detailed costume, big expressive face, head about a third of the height. The reference sets the bar only; its character is not used. Before any new art, Claude shows a sample against a reference and waits for approval.
- Bruno (user approved, session 13): the first character, an original street brawler, redrawn at the art quality bar in a three-quarter view facing the way he moves (user picked 3/4 over profile): big head with a purple-black swept quiff, amber eyes, a band-aid on the cheek and stubble; a red leather vest with a popped collar over an off-white tank, a gold-buckled belt, indigo jeans torn at the knee, red forearm wraps, dark fingerless gloves and red high-tops. The near arm and leg are the rig's front limbs and draw over the body; the far ones sit behind it, dimmed. About 32 world px tall on the 12x28 hitbox (the head reaches above it). The clips were refitted to him (`tools/plant_feet.py` for the feet; near-arm punches reach straight past his face with a cartoon stretch and less torso lean); aim values are measured in game (`test_aim_pose`). Standing still he holds a boxing guard.
- Fluid character redo (user, session 14): the user finds Bruno and the clips very poor and wants very fluid, Brawlhalla-like character art and animation. Bruno is redrawn (long legs, broad shoulders, big hands and feet, yellow waist sash) and gets a rig whose limbs bend as one shape, with changing hands and faces, trailing hair and cloth, and one guard pose every clip shares. Gameplay numbers stay. Review gates: standing drawing (approved), then idle, run and punch combo in the game (`docs/superpowers/samples/bruno_v2_motion.mp4`, waiting for the user), then the other clips. The new body is taller, so an aimed gun is held at his shoulder: standing shots leave at 17.4 px (was 14.3; still under a barrel's 18 and over a crouching fighter's 14), crouched ones at 13.6 px (was 11.8), and the hand is 10.9 px ahead of the shoulder (was 7.4). Design: `docs/superpowers/specs/2026-12-23-fluid-vector-character-design.md`.
- Closer camera (user, session 12): the shot zooms are 5, 2.5 and 1.25 (views of 384x216, 768x432 and 1536x864 world px at 1920x1080), so a fighter is about 140, 70 and 35 screen px tall, near Brawlhalla's size. These replace the zoom 3 / 1.5 / 0.75 rules below.
- Fresh start (user, session 9): all asset work was dropped and starts over. The game is flat placeholder boxes on the Range; the art rules below are history until the user sets a new direction.

- Mucho Pixels characters (user, session 7): the players use the free Mucho Pixels pack (about 31 px tall, three male and three female characters with three outfits each). It replaces the stick figures in the game; the two rules below for stick figures and poses describe the look the pack's clips stand in for. The pack has no kick, crouch, roll, dive or aim art, so these are built from its frames and sit one level below its own animation.
- Temporary characters (user, session 8): the Mucho clips are frozen as temporary art. Whether final characters use a 2D skeletal rig is decided with their style at the real-assets step.
- Hit timing (session 8): a melee hit lands while the strike is at full reach, within 1/24 s of the hit window opening, and the target reacts at once (`test_combat_sync`).
- Weapon art (user, session 7): items use free pixel packs. Firearms follow the characters' pixel size and black outline, so they are larger than the sizes listed below. The arm and the gun turn together from the shoulder.
- Stick figures (user, session 4): the players are stick figures for now; the drawn characters are set aside. Animations are frame by frame and dense (24 fps, every frame its own picture). Standing still is a three-quarter stance showing both legs and both arms; moving (walk, run) is in profile. Running is a cartoon sprint: arms swing, legs kick back, the body bobs and rocks. A dive looks head-first and lands into a forward roll; the roll (S while running) is a tucked forward roll.
- Cartoon poses (user, session 5): poses follow the reference video's pixel mannequin (ZeggyGames style): a low, wide fighting stance with fists up, lunging punches, a strongly leaning run, and the gun arm held out along the aim.
- Roll and idle (user, session 10): a roll is a lunge forward and then over the shoulder, never a tucked ball; standing still breathes visibly (`idle`, steadier `aim_idle` with a gun).
- Strike pace (user, session 10): bare-handed strikes are readable, not instant: Fast jab 0.12 s wind-up, 0.08 s hit, 0.2 s recovery; hook and kicks in proportion. Limbs stretch past human length at full reach (cartoon, not anatomy) and `StrikeTrail` draws the wind.
- Strike effects (user, session 4): a punch reaches out at full stretch; a fast strike leaves white wind behind the fist or foot (a trail plus speed lines, white whatever the character colour), and a landed melee hit bursts a small white spark (flash, rays leaning along the hit, a ring) where it lands, bigger for a knockdown hit.
- 2D Cutout Rig & Character Animation (user, session 10): Characters use a 17-part articulated 2D skeletal cutout rig (`CharacterRig`, 64x96 canvas, 3x render scale with `feet` at `[32, 93]` on the fighter origin). Limbs feature discrete ankle joints (`foot_front`, `foot_back`) and wrist joints (`hand_front`, `hand_back`), with rounded pivot caps and sockets for seamless rotation. Katana scabbard (`scabbard`) is separated from cloth tails (`coat_tail`, `coat_back`).
- Dynamic Crosshair Aim: While aiming (firearm drawn or throwable ready), the skeleton dynamically articulates toward the crosshair/mouse angle: head tilts 42% toward aim angle, torso arches/leans 18%, both shoulders meet over the torso (side-on chest) so the arms stretch straight out (user), the front fist reaches the hand on the aim's circle around the shoulder (`CharacterData.aim_shoulder`, `aim_reach`) and the back hand holds further along the barrel, while the legs keep playing idle or crouch.
- Weapon Hand Anchoring: Held weapons (firearms, knives, bats, throwables) anchor to `CharacterRig.hand_anchor` on the front fist, moving with the hand during punches, swings, aims and movement.
- Animation Principles (session 10, Katana ZERO & Animator's Survival Kit):
  - *Weight & Cushioning*: Every fall/jump landing absorbs impact with a compression squash (`land`).
  - *Kinetic Chain*: Strikes originate from hips/pelvis rotation and drive through torso before fist/foot impact.
  - *Hard Accent Recoil*: Jabs and stabs pop rapidly and snap back slightly on impact.
  - *One-Shot Action Discipline*: Attack, roll, dive, flinch and throw animations play once per action trigger and do not loop or retrigger.
  - *Secondary Motion*: Haori coat tails and scabbards follow with 2-frame delay and airflow reaction.

- Cartoon map art (user, session 6): maps leave pixel art for the cartoon platformer look of the user's reference images: flat colours, thick dark outlines, rounded stones in dirt, moss caps dripping over platform edges, wooden ladders, crates and barrels, torches with soft glow, layered silhouette backgrounds. Vector art (SVG) rendered at 3x. The Isles is the first map in it (the user approved the sample, session 6). Characters and items are not decided yet.
- Readable pixel art; side-view camera. Characters do not have to be drawn in strict profile: a 3/4 standing pose is fine (user decision, session 3).
- Stylized characters with clear silhouettes; limited palettes; simple industrial arenas.
- The user's detailed 64x96 character designs (`characters/`, 1 px outline, cel shading, 5 body-part layers) set the character look. No 3D models or photorealistic textures. Animation readability beats visual complexity.
- Characters must stay small relative to the map: maps are large and characters never look huge in them (user requirement, session 3).
- Pixels stay crisp: nearest filtering, integer scaling whenever the window holds the full render. Built today: world units unchanged (12x28 fighter hitbox, 16 px tiles); the game renders at 1920x1080 and the camera's art zoom is 3, so one screen shows 640x360 world pixels.
- Item art in the game (session 3): the user's "ideal" sizes from `weapons/` (redrawn set, session 3: pistol 22x16, shotgun 50x13, SMG 38x17, sniper 74x22, knife 22x7, bat 46x12, grenade 14x20, molotov 18x22; the rest of the catalog waits for its items to be built), drawn at 1/3 scale. Grip and muzzle pixels are read off the art; melee hit boxes and bullet ranges stay as tuned.
- First proposed item sprite sizes (3x the old placeholders, so reach, muzzle and melee hit boxes stay as tuned), facing right on a transparent background, with the grip pixel (and the muzzle pixel for firearms) reported for the data files: pistol 27x15, revolver 30x15, SMG 33x18, shotgun 45x15, machine gun 54x18, sniper 60x15, bazooka 60x18, flamethrower 48x21; knife 30x9, machete 42x9, pipe 45x9, bat 51x12, sledgehammer 54x18; grenade 18x18, molotov 12x24, mine 21x9, C4 18x12.
- 3x render (session 3): character art is drawn at 1/3 scale (`CharacterData.pixels_per_unit` 3, `feet` pixel on the fighter's origin), so at the art zoom it is shown pixel for pixel (86 px art ≈ 29 world px ≈ the hitbox). Weapons, items and tiles follow at the same 3x detail when their art arrives.
- Camera shots (session 4, user requirement, replaces the session 3 free follow camera: maps stay large and every fighter stays on screen, but the view always shows a composed picture so maps can be made with care): each map has camera shots placed by the map maker, plus one shot of the whole map. The camera holds the closest shot that contains every living fighter, keeps it while they stay inside it, and glides to another only when one leaves it or all fit a closer shot (they must be inside its inner margin, 12% per side). Shots use only zoom 3 (1:1 art pixels, a 640x360 view), 1.5 (1280x720) or 0.75 (2560x1440); the zoom passes between them only while moving to a new shot.
- Zoomed-out art: arenas draw with linear filtering and mipmaps. The shot zooms shrink the 3x art by exactly 1, 2 or 4 times, so every shot is crisp; map art must read at every zoom it is shown at.
- `images/` holds Superfighters screenshots (`main-image.png` shows nearly everything) as a reference for look and feel only. All characters, animations and art are drawn from scratch in Aseprite.
- AI-generated art, if any, must match the style and be reviewed by the user before it goes in.

## Inventory Slots

Every fighter has four slots:

| # | Slot | Contents |
|---|------|----------|
| 1 | Melee | Bare hands (punch) by default; picked-up melee weapons such as knives and swords replace the punch. |
| 2 | Firearm | All firearm types. |
| 3 | Throwable | Grenades, molotovs and other throwables. |
| 4 | Power-up | Pickups found on the map: slow motion, speed boost, health regeneration, etc. |

## Firearm Handling and Aiming

- Two aim mechanics (user, session 9; was keyboard only): keyboard (W/S turn the aim gradually) or mouse, chosen in the Esc menu per install, keyboard by default. No separate aim mode or aim key.
- Mouse aim is for player 1 only (there is one mouse). While a firearm or throwable is ready, the aim goes straight at the mouse and the fighter turns to the mouse's side of its body. Left click attacks as well as the attack key. W and S keep their other jobs (ladders, roll, swap) but do not aim. The system cursor is hidden and only the crosshair square shows the aim (user: no ring). The crosshair follows the mouse, distance too, out to the weapon's range and stops there (user); keyboard aim keeps it at the range. While moving, A/D set the facing as usual.
- With the firearm slot active and the fighter standing still, the firearm is drawn in hand; pressing attack fires it.
- Left/right (A/D) always move the fighter. While moving, the firearm is put away and the run/walk animation plays; when the fighter stops, the firearm is drawn again because the firearm slot is still active. No firing while moving.
- A faces the fighter left, D faces it right.
- A vertical line through the fighter splits the space into a left and a right half-circle (180° each). The fighter aims within the half on the side it faces, from straight down to straight up.
- Up (W) rotates the aim upward gradually, down (S) rotates it downward gradually.

Example: the fighter walks, stops, the firearm appears in hand and attack fires it. Pressing A or D again puts the firearm away and the fighter runs; on stopping, the firearm is drawn again.

- With the firearm slot active, attack in the air does nothing: no shot and no jump kick (user decision). The jump kick needs the melee slot.

Ammo (built):
- Every firearm has limited ammo, the starting pistol included (amounts in Content List). Built so far: pistol 12, shotgun 6, SMG 30, sniper rifle 3.
- An empty firearm is dropped automatically (it cannot be picked up) and the fighter falls back to bare hands.
- There are no ammo pickups (user decision); a weapon has only the ammo it came with.

Spread, bullet speed and crouching (built):
- Bullets do not all fly in a perfect line. Each weapon has a spread angle (each shot deviates randomly within it) and its own bullet speed.
- The sniper rifle fires dead straight with the fastest bullets; the SMG has the slowest bullets and the widest spread; the machine gun sits between them. Other weapons follow the same idea (the shotgun's pellets spread by design).
- Holding the trigger on automatic weapons widens the spread shot by shot; it narrows again when firing stops.
- Crouching narrows the spread (like crouching in Counter-Strike). Crouch has its own key (not S, which keeps aiming down): the fighter can walk slowly while crouched, and the body gets lower so level shots from a standing shooter pass over it. Walking while crouched still puts the firearm away, so crouched firing means crouching still.
- Prototype values: pistol 2° spread, 600 px/s bullets, no bloom. Crouching multiplies the spread by 0.4, lowers the body from 28 to 14 px (the hand moves down with it) and walks at 50 px/s. Each weapon sets `spread_degrees`, `spread_per_shot`, `max_bloom_degrees`, `bloom_recovery` and `projectile_speed` in its `WeaponData`.

Built firearm values (prototype, easy to change):

| Weapon | Ammo | Damage | Fire interval | Bullet speed | Spread | Other |
|---|---|---|---|---|---|---|
| Pistol | 12 | 10 | 0.3 s | 600 px/s | 2° | |
| Shotgun | 6 | 8 per pellet | 0.8 s | 700 px/s | 12° | 5 pellets, 180 px range, knocks down within 40 px of the muzzle |
| SMG | 30 | 5 | 0.08 s, automatic | 450 px/s | 4° + 1° per shot, up to +6° | |
| Sniper rifle | 3 | 80 | 1.2 s | 1500 px/s | 0° | Passes through 2 fighters and stops in the third |

- Bullets trace a ray along their path every frame, so even the sniper bullet never skips through a fighter or a thin wall.
- A point-blank shotgun blast lands every pellet before the knockdown makes the target invulnerable.

Current defaults (not yet confirmed by the user, easy to change):
- The aim angle is kept when turning around (mirrored into the new facing half).
- The firearm is also put away while airborne.

## Movement: Walk, Run, Jump, Dive, Roll

Built:
- Fighters walk by default. They run (speed up) by double-tapping a direction (A A / D D) and holding the second tap. There is no run key (user, session 4: Shift run removed).
- A jump keeps the speed the fighter had at takeoff, so a walking jump arcs forward like a thrown ball (user decision, session 3; it went straight up before). A running jump is a forward dive, like diving head-first into a pool.
- Pressing down (S) while running rolls forward; the next roll comes 0.8 s after one ends (`roll_cooldown`), so rolls cannot be chained into constant invulnerability. S is free while running because the firearm is put away.

Current movement rules (prototype, easy to change):
- Speeds are per class (see Character Classes). A double tap counts when the second press comes within 0.25 s of the first; the run lasts while that direction is held.
- A/D steer and turn in the air during a normal jump (user decision, session 3): they accelerate at 500 px/s² (`FighterClass.air_acceleration`) up to walk speed and never brake faster momentum in the held direction. Without input the jump keeps its momentum. Dives and jump kicks still cannot be steered.
- The dive launches forward (Fast 260, Heavy 220 px/s), lower than a normal jump. No attacking during a dive; it ends on landing and the fighter slides to a stop. A hit cancels the dive.
- The roll lasts 0.4 s in the facing direction (Fast 235, Heavy 190 px/s). The fighter cannot be hit, act or draw the firearm while rolling.
- Dive and roll poses are placeholders (head-first rectangle, squashed rectangle) until animations exist.

Open question (session 4): walk speed against the walk animation. The walk clip is a real walk: 1.1 s per two steps at about 17 px/s for a 32 px tall body. At the current walk speed (Fast 130, Heavy 120 px/s, about 4 body heights per second, a sprint for a real person) the feet only stay planted if the steps play 7-8 times faster, which looks frantic. Crouch walk is the same at 50 px/s (about 5 times). Either the speeds come down, or the walk becomes a jog/run and the run a sprint.

## Controls

Player 1 (defaults): A/D move (double tap runs), C crouch, W/S aim in keyboard mode (S rolls while running), mouse and left click in mouse mode, Space jump (user decision, session 3; was K), J attack (J + Space together breaks a combo), 1-4 select slot (empty slots cannot be selected). Each local player gets its own `pN_` action set.

Player 2 (defaults): Left/Right arrows move (double tap runs), Right Ctrl crouch, Up/Down arrows aim, / jump, . (Period) attack, 7-0 select slot.

- Jump always uses the jump key, in every state; aim up never jumps.
- Built: Esc opens a Controls menu (the game pauses) where every player rebinds their own keys: click a binding, press the new key (Esc cancels). Taking a key that another action uses swaps the two, so no action is left unbound. Bindings are saved to `user://keybindings.cfg`; "Reset to defaults" restores the list above. Escape cannot be bound.

## Weapon Pickups

Built:
- Only weapons spawned by the game can be picked up. Weapons dropped by fighters (disarmed or swapped out) can never be picked up; they disappear after a few seconds (5 s).
- Each arena defines fixed weapon spawn points. An empty spawn point spawns a weapon at an interval (about 10 s).
- With an empty firearm slot, walking over a spawned firearm picks it up automatically.
- With a full firearm slot, the fighter stands on the weapon and presses S once to swap: the new weapon is equipped and the old one drops (and cannot be picked up).
- Melee items work the same way with the melee slot (bare hands count as empty). Picking up an item selects its slot.
- Fighters start the match with a pistol (user decision) and 3 grenades (both built).
- Spawn points pick weighted at random by each weapon's `spawn_weight` (built): pistol, SMG and knife 3; shotgun, baseball bat, grenade and molotov 2; sniper rifle 1.
- Melee items and throwables come only from spawn points and the starting loadout (built). Throwables follow the same pickup rules with the throwable slot (empty = none left); a swap gives the full count of the new type and drops the old ones.
- A fighter that dies drops its firearm and its melee item. Like every fighter-dropped weapon, they cannot be picked up.

Current pickup rules (prototype, easy to change):
- Spawn points are `ItemSpawner` nodes under the arena's `ItemSpawns`; each lists the weapons it can spawn (one picked at random) and its interval. The test arena has one pistol spawn point near the left wall.
- The interval starts counting once the point is empty, so the first weapon appears 10 s into the match.
- Pickup and swap need a fighter that can act (not stunned, downed, attacking, rolling or diving); the swap also needs the floor and not running (S while running rolls). Pickup range is the fighter's body overlapping the weapon.

## Character Classes and Melee

- Characters belong to classes that change how they fight; a character's look and its class are separate data.
- Each class has its own melee combo, a fixed chain of attacks. After the last attack of the chain there is a pause before the fighter can attack again, so melee is never unlimited.
- Examples: fast classes chain 4 punches; big classes chain punch, punch, kick.
- Classes also differ in stats: walk and run speed, jump height, dive and roll, health (built; all in `FighterClass`).
- Every movement, aim and hit-stun setting lives in `FighterClass` (acceleration, friction, aim speed, crouch spread, default hit stun); the body size lives in `CharacterData.body_size` (default 12x28, crouching halves the height) so each character's hit box matches its art.
  Prototype values (not yet tuned): Fast 90 health, walk 130, run 215 px/s, normal jump; Heavy 130 health, walk 100, run 170 px/s, lower jump and shorter dive and roll.

Built:
- **Knockdown**: a knocked-down fighter lies on the ground for 1-1.5 s (1.25 s by default, per class), then gets up.
- **Air attacks**: no punching in the air; attack while airborne is the class's jump kick, once per jump (landing restores it). A jump kick that lands knocks the target down. The kick hits forward at foot level and keeps the jump's momentum.
- **Combo finishers**: the last attack of every class combo (Fast's hook, Heavy's kick) knocks the target down. Single punches do not.
- **Disarming**: a single punch never disarms. A knocked-down fighter drops its firearm (full combo or jump kick) into the arena.
- **Defence**: no blocking; rolling (see Movement) is the only defence.
- **Combo breaker**: while being hit in a combo, pressing attack + jump together breaks free and pushes the attacker back slightly. It then has a long cooldown (around 10 s).

Current combo breaker rules (prototype, easy to change):
- It works only while stunned by a melee hit; bullet stuns and knockdowns (combo finishers, jump kicks) cannot be broken.
- "Together" means one key goes down while the other is held, in either order. The press is used up: the fighter neither jumps nor attacks on that frame.
- The attacker takes no damage: its combo is cancelled, it is pushed back at 160 px/s (about 12 px) and stunned for 0.3 s.
- Cooldown 10 s, push and stun are per-class settings in `FighterClass`.

Current melee rules (prototype, easy to change):
- Attack in the melee slot starts the class combo; pressing attack again during an attack queues the next one.
- The pause after a combo scales with how far it got (full combo = full pause), so short chains cannot be spammed.
- No stunlock: after a combo cut short, the pause is long enough that the target is free for at least 0.2 s (per-class `combo_escape_time`) before the next combo can hit it.
- Trades: when two fighters' attacks connect on the same frame, both hits land.
- Prototype classes: Fast (jab, jab, jab, hook; 0.6 s pause) and Heavy (punch, punch, kick; 0.8 s pause). Player 1 is Fast, player 2 is Heavy.
- Each attack has wind-up, active and recovery time; it hits each target at most once, only during its active time.
- Movement input is ignored on the ground while attacking; the fighter keeps facing the same way.
- Getting hit cancels the current attack and the combo.
- A melee hit stuns long enough for the next attack in the combo to connect.

- **Downed fighters**: cannot be hit while lying down, and are briefly invulnerable while getting up; projectiles pass over them. This is a per-class setting so it can be revisited; allowing hits on the ground would also need a rule against re-knocking-down (endless knockdown loops).

## Damage and Hit Reactions

- Fighters have health (per class: Fast 90, Heavy 130); weapons define damage and knockback.
- A hit flashes the fighter, pushes it along the hit direction and stuns it briefly (0.25 s): no moving, jumping, aiming or firing.
- Stuns never shorten each other: a new hit only replaces the stun if it is at least as long, and a shorter bullet stun keeps a melee stun's combo breaker. Hits that neither stun nor knock down (fire) hurt and flash without interrupting the fighter's attack or dive.
- Each firearm sets its own stun per hit (`WeaponData.hit_stun`, default 0.25 s). Automatic weapons keep it below their fire interval so the target can still act under fire (SMG 0.03 s at 0.08 s per shot).
- Walls and floors block every hit: melee, blasts and fire only reach fighters with a clear line from the hit's origin to the body centre (`HitQuery`), and a shot whose muzzle pokes past a thin wall stops at that wall.
- Knockback sets the fighter's speed along the push instead of adding to it, so repeated hits never stack into huge speeds (there is no air friction).
- At zero health the fighter dies: the body stays on the map lying down, ignores input, and projectiles pass through it.
- A fighter's own projectiles never hit it.
- Fighters pass through each other; they do not block or push one another (user decision).

Prototype values (not yet tuned or confirmed): pistol 10 damage and 100 px/s knockback, 0.25 s stun.

## Players and Modes

- Multiplayer is a core requirement.
- A versus-computer mode (bots) is also required.
- Bots (built, session 8; values not yet confirmed by the user): a bot hunts the nearest living fighter across the map (jumps, drops, ladders), shoots when it has a clear line within 90% of the weapon's range and at least 32 px away, and punches up close. It waits 0.3 s after getting a target in reach, then 0.12-0.32 s between punches and 0.35-0.8 s between shots, and sometimes breaks a combo. Bots do not throw grenades, use melee items on purpose, seek out spawned weapons, roll or dodge yet. There is one strength, set by the constants in `BotController`. Player 2 is a bot in the game; choosing this in a menu waits for a menu.
- Multiplayer is both local (several players on one machine) and online.
- Implication: fighters must not read `Input` directly; a controller (local player, bot, remote player) drives each fighter, and local players need separate key bindings.

Game modes (the first five, decided in session 3, none built yet; more modes come later):
1. **Capture the flag** (3v3): each team has a base. An object is taken from the enemy side and carried to your own base; the first team to do this 3 times wins.
2. **Deathmatch**: the first to 20 kills wins. A dead player respawns right away.
3. **Zone control** (team): three zones, one in the middle and one near each team's base. Every zone a team holds adds +5 points to that team every 1-2 s; the first team to 1000 points wins.
4. **Hostage rescue** (team): one team rescues hostages, the other guards them ("2D Counter-Strike" feel).
5. **Bomb** (team): one team plants C4 at target zones, the other defends ("2D Counter-Strike" feel).
- Kill credit (built, session 3): every hit carries its attacker (melee, bullets, blasts and fire credit whoever threw them). A death, including a fall out of the map, is credited to the last fighter that hit the victim within 5 s (prototype value, `Fighter.KILL_CREDIT_TIME`); a self-kill credits the fighter itself; otherwise nobody. Modes read it from `Fighter.died(killer)`. Open: whether a self-kill or a fall with no credit costs a point.
- Lives mode (every player has 3 lives, out of the match when none are left) was agreed earlier but is not among the first five; it comes later with the other modes.
- Open, capture the flag: what the object is, whether the enemy object must sit in their base or your own object must be home to score, what happens when the carrier dies (drop, return timer), and whether the carrier can use firearms.
- Deathmatch (built, session 8; the defaults here are not yet confirmed by the user): free-for-all, no time limit. A self-kill or a fall with no credit changes no score. A dead player respawns after 1.5 s at their own spawn point, so the death plays out. At 20 kills the fighters stop, the arena freezes 0.8 s later, and 1 s after that any player's attack key starts a rematch. A kill by a fighter that has already respawned earns nothing (a grenade thrown just before dying), because its old body is gone. Team play is still open.
- HUD (built, session 8): each player's name, kills and health bar in the top corners, the kill goal in the middle, a winner panel at the end. No time, ammo or inventory display yet.
- Open, zone control: how a zone is taken (standing in it for some seconds, contested when both teams are inside), the exact tick (1 s or 2 s), respawns.
- Open, hostage rescue and bomb: rounds or one continuous match, respawns, the win and round-end rules (time, all rescued, bomb defused or exploded, team wiped).
- Open: maximum players per match outside 3v3.

## Maps

- Maps are classified as small, medium or large. Example designs will be discussed later.
- Maps are large: bigger than one screen, so the camera follows the fighters. Even small maps are not tiny rooms.
- Map size (hard rule, session 4): a map's `camera_limits` are exactly the view at one shot zoom: 384x216, 768x432 or 1536x864 world pixels since session 12 (the largest is 96x54 tiles of 16 px). The whole-map shot then fills the screen exactly, so every fighter always fits on screen. Every shot lies inside `camera_limits`. Everywhere a fighter can stand or jump must lie inside `camera_limits`. A map of another size logs an error when it loads and fails `test_arenas`.
- Every arena's root is an `Arena` with a `bounds` rectangle. A fighter that leaves it (falls into a pit) dies; items and thrown objects that leave it are removed, so a lost spawned item frees its spawn point.
- Map elements (session 4, user requirement: a test map with all of them): one-way platforms (steel catwalks: jump up through them, land on top), ladders, barrels, explosive barrels, and gaps in the floor that drop into a deadly pit (the sea) but are narrow enough to jump over.
- Jump feel settings (session 4, per class; coyote time and jump buffer are on at 0.1 s since session 10, the rest off until the user tunes them): rise and fall gravity scales, jump cut (releasing jump while rising shortens the jump), coyote time (jump just after walking off a ledge) and jump buffer (a press just before landing jumps on landing). The user tunes all movement values live with the F1 panel.
- Ladders (session 4): W next to a ladder takes hold anywhere below its top, S on top of one climbs down; W/S climb, A/D let go, jump jumps off. No attacking, aiming or throwing on a ladder; a hit knocks the fighter off. Ladders lead up through one-way platforms only, never through solid ground. W next to a ladder climbs instead of aiming.
- Barrels (session 4): plain barrels are solid cover that stops bullets and can be stood on. Explosive barrels take 20 damage from any hit (bullets, punches, blasts, fire), then blow up (radius 56, 45 damage, knockdown), set off explosive barrels next to them, and credit whoever hit them last.
- Narrow gaps are 3 tiles (48 px); a wide gap is 4 tiles (64 px), crossed only by a running dive or a bridge.
- Gaps are jumped edge to edge (user, session 4): a Fast jump from the very edge makes it across and one taken well before it falls in; a walking jump for the narrow gaps (12 px early falls), a running dive for the wide one (8 px early falls; `test_docks`). At walk 74 the user fell from the edge in play, so walking got some slack: Fast 88 (was 130) and Heavy 67 (was 100) px/s; Fast's dive is 192 px/s forward (was 260). Heavy keeps its dive; its walking jump does not clear a narrow gap, it has to run. Running was still too fast (user), so run speed is 80% again: Fast 120, Heavy 95 px/s. Dive rule (user, session 4): a running dive reaches 15-20% further than a walking jump (`FighterClass.DIVE_REACH`, checked by `test_movement`, shown in the F1 panel). The dive stays a little faster than running, so its height sets the distance: Fast (125, -212), Heavy (100, -175), both 20% further. The Docks' wide gap is 4 tiles so the Fast dive clears it from the edge. Dive height rule (user, session 4): a dive peaking right over a barrel (later a table) just skims it, 0-3 px clear (`FighterClass.DIVE_OVER` 12x18 is the size of props meant to be dived over, `DIVE_SKIM` the margin; `dive_clearance`, `test_movement`, `test_props`). Fast's (125, -212) skims a barrel by 0.4 px. To meet both rules Heavy walks faster (user decision): Heavy walk 83, dive (96, -226), roll 99; its dive skims a barrel by 0.4 px and reaches 20% further than its walking jump. Run rule (user, session 4): running is 40% faster than walking (`FighterClass.RUN_OVER_WALK`, `test_movement`; 20% felt the same as walking): Fast 123, Heavy 116. Heavy's dive (96) is then slower than its run; skimming a barrel and the reach rule leave no room for a faster one. Air tempo (user, session 4: jumps felt too fast): `FighterClass.air_tempo` 1.05 (user, session 10; was 0.8, too floaty) plays every jump, dive and fall slower along the same arc (gravity times its square, air speeds times it), so the gap, barrel and reach rules are unchanged. Roll rule (user, session 4): a roll (S while running) goes as far as the dive (`FighterClass.roll_reach`: roll speed for the roll time, then sliding to a stop; `test_movement`). Roll time stays 0.4 s, so roll speed sets it: Fast 119 (was 235), Heavy 82 (was 190).
- Movement tuning (session 4, user): running sped up too much and jumps went too high, so run speed and jump height are 70% of before for both classes (Fast run 150, jump velocity -251, about 32 px high; Heavy run 119, jump velocity -218, about 24 px). A jump no longer clears 2 tiles: anything 2 tiles high needs a 1-tile step (crate) or a ladder.
- Docks (session 4): the first real map and the test map for map elements. A harbour at sunset, 1280x720 (80x45 tiles, medium): concrete quay with three gaps into the sea, shipping containers, crates, three levels of catwalks with eight ladders, a sniper perch on top, plain and explosive barrels, lamp posts, a city and crane skyline with parallax. The main scene loads it.
- Shipyard (user, session 11, deleted in session 12 with all pixel art): built from the user's reference picture of a ship in a dry dock at night, the picture itself as the map's art; Claude sets sizes and adds routes the picture lacks. The main scene loads it. Sizes follow the game's fighters and props (user: the first, larger scale was wrong): the art's barrels are the game's barrels and its doors fit a fighter. Barrels in the art are real props (user), painted out of the picture. The ship must be easy to get onto (user). The map art is pixel art drawn in Aseprite pixel by pixel; the picture is only a reference and is never scaled into the game (user: scaling made it blurry).
- Players will be able to import their own maps from outside the game. Format and tooling to be discussed later.
- Implication: imported maps must not run arbitrary code; a data-only map format (no scripts) is required for user content.

## Content List

Agreed with the user (session 2). Numbers are starting values to tune in play.

Firearms (slot 2):

| Weapon | Ammo | Fire | Role |
|--------|------|------|------|
| Pistol | 12 | Semi-auto | Starting weapon; weak but reliable. |
| Revolver | 6 | Semi-auto, slow | High damage and knockback. |
| Shotgun | 6 | 5 pellets in a cone | Deadly up close, weak far away; knocks down at point blank. |
| SMG | 30 | Automatic | Fast fire, low damage per bullet, slow bullets, widest spread. |
| Machine gun | 40 | Automatic | Medium damage, long range; spread and bullet speed between SMG and sniper. |
| Sniper rifle | 3 | Semi-auto, very slow | Nearly one-shot kill; fastest bullet, no spread; pierces through several fighters. |
| Bazooka | 2 | Rocket | Explosion hurts and knocks down everyone in range. |
| Flamethrower | 50 (fuel) | Hold | Short range; sets the target on fire (burn damage over time). |

Melee items (slot 1, replace the punch; each has its own combo and breaks after 10-15 hits). Knife and baseball bat are built:

- Durability counts hits that land on fighters; the jump kick is a kick and does not wear the item. An item that runs out finishes its current combo, then breaks and vanishes (nothing drops) and the fighter punches again.
- Built values (prototype): knife = stab, stab, slash (5/5/8 damage, very fast, reach about 22 px), 0.5 s combo pause, 15 hits. Bat = swing, swing, home run (8/8/14, the home run knocks down, reach about 29 px), 0.8 s combo pause, 10 hits.
- A knockdown drops the firearm but keeps the melee item (user decision); death drops both.


| Item | Speed | Reach | Role |
|------|-------|-------|------|
| Knife | Very fast | Short | Fast, low-damage combo. |
| Baseball bat | Medium | Medium | Strong knockback; the combo finisher knocks down. |
| Pipe / crowbar | Slow | Medium | Heavy hit; stuns in one blow. |
| Machete | Medium | Long | High damage. |
| Sledgehammer | Very slow | Long | Knocks down in one hit; a miss leaves a big opening. |

Bombs and throwables (slot 3, counted):

| Type | Count | Behaviour |
|------|-------|-----------|
| Grenade | 3 | Thrown, bounces, explodes 3 s after the pin is pulled; area damage and knockdown. Every fighter starts with 3. |
| Molotov | 2 | Breaks on impact and leaves a burning area for a few seconds. |
| Mine | 2 | Placed on the ground; explodes when someone steps on it. |
| Remote explosive (C4) | 1 | Stuck to a surface; detonated with the attack key. |

Rules for throwables and explosions:
- Throwing aims like a firearm (the facing half-circle, W/S), with a fixed throw strength.
- Explosions and fire hurt the thrower too; position and timing matter. A molotov thrown at your own feet burns you. A grenade's fuse starts when the pin is pulled, so holding it too long makes it explode in your hand.
- Grenade controls: holding the attack key pulls the pin and starts the fuse; releasing it throws. Held past the fuse time, it explodes in the hand.

Grenade and molotov (built; prototype values, easy to change):
- Like the firearm, the throwable is in hand and aimed (W/S) only while standing still on the floor in slot 3. Pressing attack pulls the pin; the fighter then cannot move, jump or change slots until it throws. Releasing attack throws along the aim lifted 30° upwards at 300 px/s, so a level aim still lobs.
- Grenade: 3 s fuse counted from the pin, bounces off the world (passes through fighters). The blast hits every hittable fighter within 40 px once: 35 damage, pushed away and knocked down.
- Molotov: no fuse; it breaks on its first contact with the world or a fighter and leaves a 48 px fire on the floor below for 4 s. Fire burns 4 damage every 0.5 s to everyone standing in it, without stunning.
- The thrower is never hit by its own throw in flight, but the blast and fire hurt it like anyone else.
- Current defaults (not yet confirmed by the user): a stunned fighter keeps holding a live grenade and throws when the stun ends; a knockdown or death drops a live item at the fighter's feet. A dead fighter's unused throwables drop as one item that cannot be picked up.

Build order is open; shotgun, SMG, sniper rifle, knife, baseball bat, grenade and molotov are built.

## Current Prototype Deviations

- Only the knife and baseball bat exist as melee items, and only the grenade and molotov as throwables; power-ups are not implemented yet. Blasts and fire are placeholder shapes. Melee items are held level in the hand like a firearm until swing animations exist.
- The punch is shown as a placeholder box over the hit area until attack animations exist.
- The main scene spawns player 1 (Fast, keys) and a bot (Heavy), both with a pistol and 3 grenades, and goes straight into a deathmatch; there is no mode or map menu yet.
- Death and knockdown are placeholders (the rectangle rotates); the real animations come with sprites.
- Animations will be driven by `Fighter.state()` / `state_changed` (IDLE, WALK, RUN, CROUCH, AIR, AIM, COOK, ATTACK, STUN, DIVE, ROLL, DOWN, DEAD, highest priority first); stance details such as crouching, aim angle, held item and combo index are read separately.
- Gun size (user, session 10): guns are drawn at `pixels_per_unit` 4.6 to match the Ronin (pistol about 14 art px long, sniper 48); the fist holds `grip`, the back hand `fore_grip`.
- Weapon range (user, session 10, replaces session 4): bullets fly on until they hit something; only the crosshair stops at `WeaponData.projectile_range` when nothing is in the way. Past that range a fighter is hit with chance range/distance (half at twice the range). Pistol, shotgun and SMG 150 px, rifle (not built) 250 px, sniper 500 px (user; 970 was far too long, then 220 from their sketch). The shotgun was 180.
