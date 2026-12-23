# Run: tests/run_all.sh test_strike_clips
extends "res://tests/test_case.gd"

## Every bare-handed strike of Bruno starts and ends in the shared guard, reaches out when
## its hit window opens, moves without jumps, and leaves no face, hand or long arm behind.

const STRIKES := {"jab_1": "hand_front", "jab_2": "hand_back", "jab_3": "hand_front", "hook": "hand_front"}
## World px a fist may move in one 60th of a second. A strike is fast, never a jump cut.
const MAX_STEP := 13.0


func run() -> void:
	await physics_frames(2)
	var arena: Node2D = load("res://scenes/arenas/test_arena.tscn").instantiate()
	root.add_child(arena)
	var fighter: Fighter = load("res://scenes/fighter/fighter.tscn").instantiate()
	fighter.character = load("res://data/characters/bruno.tres")
	arena.add_child(fighter)
	fighter.global_position = Vector2(200, 328)
	await physics_frames(20)
	var rig: CharacterRig = fighter.get_node("Visuals/Rig")
	var animator: RigAnimator = fighter.get_node("Animator")
	animator.set_process(false)
	var attacks: Array = fighter.fighter_class.melee_combo
	var clips := STRIKES.keys()
	for i in clips.size():
		_strike(animator, rig, clips[i], STRIKES[clips[i]], attacks[i])
	for clip in ["idle", "run", "walk", "crouch_idle", "crouch_walk"]:
		_loops(animator, rig, clip)
	animator.set_process(true)

	# A blow cut off by a hit gives the face and the arms back.
	fighter.controller.attack = true
	await physics_frames(1)
	fighter.controller.attack = false
	await physics_frames(8)
	fighter.take_hit(1.0, Vector2(-50, 0), 0.25)
	await physics_frames(60)
	check(rig._shown.get("face", "") in ["", "blink"], "a cancelled strike drops its face (%s)" % rig._shown.get("face", ""))
	var forearm: float = rig.joints.hand_front.position.length() / rig.rest_position("hand_front").length()
	check(forearm < 1.05, "a cancelled strike leaves no long arm (%.2f)" % forearm)
	arena.free()


func _strike(animator: RigAnimator, rig: CharacterRig, clip: String, hand: String, attack: MeleeAttack) -> void:
	var length := animator.get_animation(clip).length
	check(is_equal_approx(length, attack.duration()), "%s lasts as long as its attack (%.2f s)" % [clip, length])
	var guard := _pose(animator, rig, "idle", 0.0)
	check(_apart(guard, _pose(animator, rig, clip, 0.0)) < 1.0, "%s starts in the guard (%.1f px)" % [clip, _apart(guard, _pose(animator, rig, clip, 0.0))])
	check(_apart(guard, _pose(animator, rig, clip, length)) < 1.0, "%s ends in the guard (%.1f px)" % [clip, _apart(guard, _pose(animator, rig, clip, length))])
	var reach := _pose(animator, rig, clip, attack.windup)
	var furthest := 0.0
	var fastest := 0.0
	var last := _pose(animator, rig, clip, 0.0)
	for frame in range(1, roundi(length * 60.0) + 1):
		var now := _pose(animator, rig, clip, frame / 60.0)
		furthest = maxf(furthest, now[hand].x)
		for part: String in now:
			fastest = maxf(fastest, now[part].distance_to(last[part]))
		last = now
	check(reach[hand].x > furthest - 2.5, "%s is at full reach when its hit window opens (%.1f of %.1f px)" % [clip, reach[hand].x, furthest])
	check(reach[hand].x > 14.0, "%s reaches into its hit area (%.1f px)" % [clip, reach[hand].x])
	check(fastest < MAX_STEP, "%s has no jump cut (%.1f px in a frame)" % [clip, fastest])


func _loops(animator: RigAnimator, rig: CharacterRig, clip: String) -> void:
	var length := animator.get_animation(clip).length
	var gap := _apart(_pose(animator, rig, clip, 0.0), _pose(animator, rig, clip, length))
	check(gap < 0.1, "%s closes its loop (%.2f px)" % [clip, gap])
	var lowest := -INF
	for i in 24:
		_pose(animator, rig, clip, length * i / 24.0)
		for side in ["front", "back"]:
			for end in ["heel", "toe"]:
				var part: String = "foot_" + side
				var sole: Vector2 = rig.points["%s_%s" % [end, side]] - rig.pivots[part]
				lowest = maxf(lowest, rig.to_local(rig.joints[part].to_global(sole)).y * rig.scale.y)
	check(lowest < 0.8, "%s keeps the soles out of the floor (%.2f px deep)" % [clip, lowest])


## Where the hands, feet and head are at `time` of a clip, world px from the fighter.
func _pose(animator: RigAnimator, rig: CharacterRig, clip: String, time: float) -> Dictionary:
	animator.play(clip, 0.0)
	animator.seek(time, true)
	var at := {}
	for part in ["hand_front", "hand_back", "foot_front", "foot_back", "head"]:
		at[part] = rig.to_local(rig.joints[part].global_position) * rig.scale
	return at


func _apart(a: Dictionary, b: Dictionary) -> float:
	var worst := 0.0
	for part: String in a:
		worst = maxf(worst, a[part].distance_to(b[part]))
	return worst
