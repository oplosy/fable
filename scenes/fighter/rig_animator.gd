class_name RigAnimator
extends AnimationPlayer

## Plays the shared keyframe clips on a fighter's cutout rig and picks the clip from
## the fighter's state. Cosmetic only: hits, shapes and timings never read it.

const CLIPS_DIR := "res://assets/animations"
## Hip-to-floor length (art px) of the reference rig.
const REFERENCE_LEG_LENGTH := 39.0
## Art pixels per world pixel of the reference rig: its legs are 13 world px long.
const REFERENCE_PIXELS_PER_UNIT := 3.0
## Seconds two clips cross-fade when the clip changes.
const BLEND := 0.1
const SNAP := 0.03
const STILL_SPEED := 5.0
const LANDING_ROLL_STATES: Array[Fighter.State] = [Fighter.State.IDLE, Fighter.State.WALK, Fighter.State.RUN, Fighter.State.CROUCH, Fighter.State.AIM]
## Fall or rise speed (world px/s) of the full stretch.
const FULL_STRETCH_SPEED := 450.0
const MAX_STRETCH := 0.1
const MAX_SQUASH := 0.08
## Below this vertical speed (world px/s) the jump shows its top.
const APEX_SPEED := 130.0
## Limb joints a clip may move: a key's "stretch" lengthens the bone above a joint, its
## "shift" (reference art px, like "root") slides a shoulder or hip on the body.
## Joint -> the bone that ends there, "" for a shoulder or hip.
const MOVING_JOINTS := {
	"arm_front_upper": "", "arm_front_lower": "arm_front_upper", "hand_front": "arm_front_lower",
	"arm_back_upper": "", "arm_back_lower": "arm_back_upper", "hand_back": "arm_back_lower",
	"leg_front_upper": "", "leg_front_lower": "leg_front_upper", "foot_front": "leg_front_lower",
	"leg_back_upper": "", "leg_back_lower": "leg_back_upper", "foot_back": "leg_back_lower",
}
## Clips drawn to fit a bare-handed attack's whole length.
const STRIKE_CLIPS: Array[String] = ["jab_1", "jab_2", "jab_3", "hook", "jump_kick"]

var fighter: Fighter
var _rig: CharacterRig
var _leg_scale := 1.0
## World leg length against the reference rig's: a shorter leg steps faster for one speed.
var _stride_scale := 1.0
var _rest_scale := Vector2.ONE
var _trail: StrikeTrail
var _reference_speeds := {}
## Clip name -> [time, part -> variant] entries in time order: hands and faces it shows.
var _shows := {}
var _last_state := -1
## Seconds left of the roll a dive lands into.
var _landing_roll := 0.0
var _current_clip := ""
var _last_combo_index := -1
var _last_attack_active := false
## Where the fighter was on the last two physics ticks: it is drawn between them.
var _body_from := Vector2.INF
var _body_to := Vector2.INF


func setup(target: Fighter, rig: CharacterRig) -> void:
	fighter = target
	_rig = rig
	_rest_scale = rig.scale
	_leg_scale = rig.leg_length() / REFERENCE_LEG_LENGTH
	_stride_scale = rig.leg_length() * rig.scale.y / (REFERENCE_LEG_LENGTH / REFERENCE_PIXELS_PER_UNIT)
	root_node = get_path_to(rig)
	_trail = StrikeTrail.new()
	target.add_child(_trail)
	# Behind the body, so the limb stays in front of its own wind.
	target.move_child(_trail, 0)
	callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var library := AnimationLibrary.new()
	if DirAccess.dir_exists_absolute(CLIPS_DIR):
		for file in DirAccess.get_files_at(CLIPS_DIR):
			if file.get_extension() == "json":
				var clip := _load_clip(CLIPS_DIR.path_join(file))
				if clip:
					library.add_animation(file.get_basename(), clip)
	add_animation_library("", library)


## Runs after the fighter's own tick, which moves it.
func _physics_process(_delta: float) -> void:
	if is_instance_valid(fighter):
		_body_from = _body_to if _body_to != Vector2.INF else fighter.global_position
		_body_to = fighter.global_position


## Where the fighter is drawn now. Cloth trails this, not the ticks, or it would jerk
## between them on a fast screen.
func _drawn_at() -> Vector2:
	if _body_to == Vector2.INF:
		return fighter.global_position
	return _body_from.lerp(_body_to, Engine.get_physics_interpolation_fraction())


## Every drawn frame, not every physics tick: the pose moves as smoothly as the screen can show.
func _process(delta: float) -> void:
	_choose_clip(delta)
	advance(delta)
	if not is_instance_valid(fighter):
		return
	_rig.show_only(shown_at(current_animation, current_animation_position) if current_animation else {})
	_stretch()
	fighter.pose_held_items(_rig, fighter.state() == Fighter.State.AIM)
	_extend_trail()
	_rig.bend_limbs()
	_rig.follow_through(delta, _drawn_at(), fighter.velocity, fighter.facing)


## The hands and face a clip shows at `time`: part -> variant.
func shown_at(clip: String, time: float) -> Dictionary:
	var shown := {}
	for entry: Array in _shows.get(clip, []):
		if entry[0] > time:
			break
		shown.merge(entry[1], true)
	return shown


## Stretches the body with its speed in the air and squashes it into the floor on landing.
func _stretch() -> void:
	var amount := 0.0
	if fighter.state() == Fighter.State.AIR:
		amount = minf(absf(fighter.velocity.y) / FULL_STRETCH_SPEED, 1.0) * MAX_STRETCH
	elif fighter._landing_time > 0.0:
		amount = -MAX_SQUASH * fighter._landing_time / Fighter.LANDING_TIME
	_rig.scale = _rest_scale * Vector2(1.0 - amount, 1.0 + amount)


## Wind fills what the striking arm or leg sweeps.
func _extend_trail() -> void:
	if not fighter.melee.is_striking():
		return
	var tip: Node2D = _rig.hand_anchor
	var root: Node2D = _rig.joints.arm_front_upper
	if _current_clip == "jump_kick":
		tip = _rig.joints.foot_front
		root = _rig.joints.leg_front_upper
	elif _current_clip == "jab_2":
		tip = _rig.joints.hand_back
		root = _rig.joints.arm_back_upper
	# A fist still behind the body is winding up: wind there would hang loose at the back.
	if tip and (tip.global_position.x - fighter.global_position.x) * fighter.facing > 0.0:
		var from := root.global_position
		if (from.x - fighter.global_position.x) * fighter.facing < 0.0:
			from.x = fighter.global_position.x
		_trail.add(tip.global_position, from)


## An item is aimed standing still, so the legs under it idle or crouch.
func _state_of_legs(state: Fighter.State) -> Fighter.State:
	if state != Fighter.State.AIM:
		return state
	return Fighter.State.CROUCH if fighter.is_crouching() else Fighter.State.IDLE


func _choose_clip(delta: float) -> void:
	if not is_instance_valid(fighter) or _rig == null:
		return
	var state := _state_of_legs(fighter.state())
	var clip := ""
	var blend := BLEND
	var speed := 1.0
	var is_attack := state == Fighter.State.ATTACK
	# A dive lands into a forward roll; only the picture rolls, the fighter is free to act.
	_landing_roll = maxf(_landing_roll - delta, 0.0)
	if _last_state == Fighter.State.DIVE and state in LANDING_ROLL_STATES:
		_landing_roll = get_animation("roll").length
	_last_state = state

	# 1. High priority states: Down / Dead / Stun / Invulnerable Getup
	if state == Fighter.State.DEAD or state == Fighter.State.DOWN:
		clip = "down"
		blend = BLEND
	elif fighter.is_on_floor() and fighter._getup_invulnerable > 0.0:
		clip = "getup"
		blend = SNAP
	elif state == Fighter.State.STUN:
		clip = "hit_back" if fighter.hit_from_behind else "hit_front"
		blend = SNAP
	elif state == Fighter.State.ROLL:
		clip = "roll"
		# The turn ends at 0 for the next clip, so it starts a full turn away: never blended.
		blend = 0.0
	elif _landing_roll > 0.0 and state in LANDING_ROLL_STATES:
		clip = "roll"
		blend = 0.0
	elif state == Fighter.State.DIVE:
		clip = "dive"
		blend = SNAP
	elif is_attack:
		blend = SNAP
		if fighter.melee.is_air_attacking():
			clip = "jump_kick"
		elif fighter.melee.item != null:
			var idx := fighter.melee.combo_index()
			var item_name: String = fighter.melee.item.display_name.to_lower()
			if "bat" in item_name or "sopa" in item_name:
				clip = "bat_homerun" if idx == 2 else "bat_swing"
			else:
				clip = "knife_slash" if idx == 2 else "knife_stab"
		else:
			var idx := fighter.melee.combo_index()
			match idx:
				0: clip = "jab_1"
				1: clip = "jab_2"
				2: clip = "jab_3"
				3: clip = "hook"
				_: clip = "jab_1"
	elif fighter._throw_time > 0.0:
		clip = "throw"
		blend = SNAP
	elif state == Fighter.State.COOK:
		clip = "cook"
		blend = SNAP
	elif state == Fighter.State.CLIMB:
		clip = "climb"
		blend = BLEND
		var ref_speed: float = _reference_speeds.get("climb", 75.0)
		speed = absf(fighter.controller.aim) * (fighter.fighter_class.climb_speed / ref_speed) if ref_speed > 0.0 else 1.0
	elif state == Fighter.State.AIR:
		if fighter.melee.is_air_attacking():
			clip = "jump_kick"
			blend = SNAP
		elif fighter.velocity.y < -APEX_SPEED:
			clip = "jump_rise"
			blend = SNAP
		elif fighter.velocity.y > APEX_SPEED:
			clip = "fall"
			blend = BLEND
		else:
			clip = "jump_apex"
			blend = BLEND
	elif fighter._landing_time > 0.0 and fighter.is_on_floor() and fighter.controller.move == 0.0:
		clip = "land"
		blend = SNAP
	elif state == Fighter.State.CROUCH:
		blend = BLEND
		if fighter.controller.move != 0.0:
			clip = "crouch_walk"
			var ref_speed: float = _reference_speeds.get("crouch_walk", 60.0)
			speed = absf(fighter.velocity.x) / (ref_speed * _stride_scale) if ref_speed > 0.0 else 1.0
		else:
			clip = "crouch_idle"
	elif state == Fighter.State.WALK:
		clip = "walk"
		blend = BLEND
		var ref_speed: float = _reference_speeds.get("walk", 120.0)
		speed = absf(fighter.velocity.x) / (ref_speed * _stride_scale) if ref_speed > 0.0 else 1.0
	elif state == Fighter.State.RUN:
		clip = "run"
		blend = BLEND
		var ref_speed: float = _reference_speeds.get("run", 200.0)
		speed = absf(fighter.velocity.x) / (ref_speed * _stride_scale) if ref_speed > 0.0 else 1.0
	elif state == Fighter.State.IDLE:
		clip = "aim_idle" if fighter.state() == Fighter.State.AIM else "idle"
		blend = BLEND

	if clip in STRIKE_CLIPS and has_animation(clip):
		speed = get_animation(clip).length / fighter.melee.current_attack().duration()
	if clip == "dive":
		speed = get_animation(clip).length / fighter.fighter_class.air_time(fighter.fighter_class.dive_velocity.y)

	if clip != "":
		if has_animation(clip):
			speed_scale = speed
			var combo_idx := fighter.melee.combo_index() if is_attack else -1
			var action_changed := clip != _current_clip or (is_attack and (combo_idx != _last_combo_index or not _last_attack_active))
			
			if action_changed:
				play(clip, blend)
				_current_clip = clip
				_last_combo_index = combo_idx
			elif not is_playing():
				var anim := get_animation(clip)
				if anim and anim.loop_mode != Animation.LOOP_NONE:
					play(clip, blend)
			_last_attack_active = is_attack
		return

	_last_attack_active = false
	_last_combo_index = -1
	_current_clip = ""
	if is_playing():
		stop()
		_rig.reset_pose()


func _load_clip(path: String) -> Animation:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path).trim_prefix(char(0xFEFF)))
	if not data is Dictionary or not data.get("keys") is Array or data.keys.is_empty():
		return null
	var clip := Animation.new()
	clip.length = data.get("length", 0.0)
	clip.loop_mode = Animation.LOOP_LINEAR if data.get("loop", false) else Animation.LOOP_NONE
	_reference_speeds[path.get_file().get_basename()] = float(data.get("reference_speed", 0.0))
	
	var root_track := _add_track(clip, "pelvis", "position")
	var angle_tracks := {}
	for part: String in _rig.joints:
		angle_tracks[part] = _add_track(clip, part, "rotation")
	var joint_tracks := {}
	for part: String in MOVING_JOINTS:
		if _rig.joints.has(part):
			joint_tracks[part] = _add_track(clip, part, "position")
	var stretches := {}
	var shifts := {}
	var shows: Array = []

	# Strikes snap between far-apart keys, where a cubic curve would overshoot wildly.
	if data.get("linear", false):
		for track in clip.get_track_count():
			clip.track_set_interpolation_type(track, Animation.INTERPOLATION_LINEAR)
	# Turns go the short way around, also while two clips cross-fade.
	for track: int in angle_tracks.values():
		clip.track_set_interpolation_type(track, Animation.INTERPOLATION_LINEAR_ANGLE if data.get("linear", false) else Animation.INTERPOLATION_CUBIC_ANGLE)

	var rest_root: Vector2 = _rig.joints.pelvis.position
	var root := Vector2.ZERO
	var angles := {}
	
	for key: Dictionary in data.keys:
		var t := float(key.get("t", 0.0))
		if key.has("root"):
			root = CharacterRig._vec(key.root)
		clip.track_insert_key(root_track, t, rest_root + root * _leg_scale)
		for part: String in angle_tracks:
			angles[part] = float(key.get("angles", {}).get(part, angles.get(part, 0.0)))
			clip.track_insert_key(angle_tracks[part], t, deg_to_rad(angles[part]))
		stretches.merge(key.get("stretch", {}), true)
		shifts.merge(key.get("shift", {}), true)
		for part: String in joint_tracks:
			var bone: String = MOVING_JOINTS[part]
			var at := _rig.rest_position(part) * float(stretches.get(bone, 1.0))
			if shifts.has(part):
				at += CharacterRig._vec(shifts[part]) * _leg_scale
			clip.track_insert_key(joint_tracks[part], t, at)
		if key.has("show"):
			shows.append([t, key.show])
	_shows[path.get_file().get_basename()] = shows
	return clip


func _add_track(clip: Animation, part: String, property: String) -> int:
	var track := clip.add_track(Animation.TYPE_VALUE)
	clip.track_set_path(track, "%s:%s" % [_rig.get_path_to(_rig.joints[part]), property])
	clip.track_set_interpolation_type(track, Animation.INTERPOLATION_CUBIC)
	return track
