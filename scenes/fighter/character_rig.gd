class_name CharacterRig
extends Node2D

## A character's cutout rig: one node per body part, parented joint to joint,
## so rotating a part carries everything attached to it.
## Built from a rig.json and the part SVGs (or PNGs) next to it. Shapes and hits never use it.
## A rig.json may also have "limbs" (one picture bent along two parts and the hand or foot
## below them), "extras" (pictures riding on a part, on a spring if they have one), "cloth"
## (tails that trail the body), "variants" (other pictures of a part) and a "draw_order".

## Every part in draw order (back to front) with its parent; "" is the rig root at the feet.
const PARTS := [
	["arm_back_upper", "torso"],
	["arm_back_lower", "arm_back_upper"],
	["hand_back", "arm_back_lower"],
	["coat_back", "pelvis"],
	["leg_back_upper", "pelvis"],
	["leg_back_lower", "leg_back_upper"],
	["foot_back", "leg_back_lower"],
	["pelvis", ""],
	["scabbard", "pelvis"],
	["leg_front_upper", "pelvis"],
	["leg_front_lower", "leg_front_upper"],
	["foot_front", "leg_front_lower"],
	["torso", "pelvis"],
	["coat_tail", "pelvis"],
	["head", "torso"],
	["arm_front_upper", "torso"],
	["arm_front_lower", "arm_front_upper"],
	["hand_front", "arm_front_lower"],
]

## Parts a character may leave out of its rig.json.
const OPTIONAL := ["coat_back", "coat_tail", "foot_back", "foot_front", "hand_back", "hand_front", "scabbard"]

## How much of the aim's angle the torso and the head turn with.
const AIM_TORSO_SHARE := 0.18
const AIM_HEAD_SHARE := 0.42
## Radians the torso bows forward while crouching and aiming.
const CROUCH_LEAN := 0.28
## How far ahead of the fist the back hand holds an aimed item, art px.
const BACK_HAND_LEAD := 6.0
## The body moving further than this (world px) in one frame was placed, not moving.
const TELEPORT := 48.0

## Part name -> the node it rotates around its joint.
var joints := {}
## rig.json "points" (hand_front, hand_back, head_top) in art pixels on the canvas.
var points := {}
## rig.json "pivots" and "feet", in art pixels on the canvas.
var pivots := {}
var feet := Vector2.ZERO
## On the front fist, turned along the forearm and at world scale, so a held item's art
## follows the hand. Visual only: hits and projectiles never use it.
var hand_anchor: Node2D
## Extra pictures by name (hair, face, collar), and the bent limbs and cloth.
var extras := {}
var limbs := {}
var cloth := {}

var _springs: Array[RigSpring] = []
## Part or extra name -> its Sprite2D, its textures by variant name, and the variant shown.
var _sprites := {}
var _variants := {}
var _shown := {}
var _limb_joints := {}
var _cloth_parents := {}
var _draw_order: Array = []
var _aiming := false
var _body_at := Vector2.INF


## Reads `rig_path` and builds the parts, drawn at 1/`pixels_per_unit` scale with the
## rig's feet pixel on this node's origin. Returns false (and builds nothing) when the
## rig file is broken or a part is missing.
func build(rig_path: String, pixels_per_unit: float) -> bool:
	var rig: Variant = JSON.parse_string(FileAccess.get_file_as_string(rig_path).trim_prefix(char(0xFEFF)))
	if not rig is Dictionary or not rig.get("pivots") is Dictionary or not rig.get("feet") is Array:
		push_error("%s: not a valid rig file" % rig_path)
		return false
	var rig_pivots: Dictionary = rig.pivots
	var dir := rig_path.get_base_dir()
	var textures := {}
	# Parts a bent limb draws have no picture of their own.
	var bent := {}
	for limb: Dictionary in rig.get("limbs", {}).values():
		bent[limb.joints[0]] = true
		bent[limb.joints[1]] = true
	_draw_order = rig.get("draw_order", []) if rig.has("limbs") else PARTS.map(func(entry: Array) -> String: return entry[0])
	for entry in PARTS:
		var part: String = entry[0]
		if not rig_pivots.has(part):
			if part in OPTIONAL:
				continue
			push_error("%s: no pivot for %s" % [rig_path, part])
			return false
		textures[part] = null if bent.has(part) else _picture(dir, part)
		if textures[part] == null and not bent.has(part):
			push_error("%s: missing part %s.svg" % [rig_path, part])
			return false
	feet = _vec(rig.feet)
	scale = Vector2.ONE / pixels_per_unit
	
	# Parents first; the draw order comes from each part's place in PARTS instead.
	while joints.size() < textures.size():
		for z in PARTS.size():
			var part: String = PARTS[z][0]
			var parent_name: String = PARTS[z][1]
			if not textures.has(part) or joints.has(part) or (parent_name != "" and not joints.has(parent_name)):
				continue
			var pivot := _vec(rig_pivots[part])
			var joint := Node2D.new()
			joint.name = part
			joint.position = pivot - (feet if parent_name == "" else _vec(rig_pivots[parent_name]))
			(self if parent_name == "" else joints[parent_name]).add_child(joint)
			if textures[part]:
				_add_sprite(joint, part, textures[part], pivot)
			joints[part] = joint

	for key: String in rig.get("points", {}):
		points[key] = _vec(rig.points[key])
	for part: String in textures:
		pivots[part] = _vec(rig_pivots[part])
	if not _build_additions(rig, dir):
		return false

	# Setup hand anchor on the front hand/fist
	if points.has("hand_front"):
		hand_anchor = Node2D.new()
		hand_anchor.name = "HandFront"
		if joints.has("hand_front"):
			hand_anchor.position = points.hand_front - pivots.hand_front
			hand_anchor.scale = Vector2.ONE * pixels_per_unit
			joints.hand_front.add_child(hand_anchor)
		elif joints.has("arm_front_lower"):
			hand_anchor.position = points.hand_front - pivots.arm_front_lower
			hand_anchor.rotation = hand_anchor.position.angle()
			hand_anchor.scale = Vector2.ONE * pixels_per_unit
			joints.arm_front_lower.add_child(hand_anchor)

	return true


## The pictures that are not jointed parts. Returns false when one is missing.
func _build_additions(rig: Dictionary, dir: String) -> bool:
	var additions: Dictionary = rig.get("extras", {}).merged(rig.get("limbs", {})).merged(rig.get("cloth", {}))
	var pictures := {}
	for name_of: String in additions:
		pictures[name_of] = _picture(dir, name_of)
		if pictures[name_of] == null:
			push_error("%s: missing picture %s.svg" % [dir, name_of])
			return false
	for extra: String in rig.get("extras", {}):
		var data: Dictionary = rig.extras[extra]
		var parent_pivot: Vector2 = pivots[data.parent]
		var pivot := _vec(data.pivot) if data.has("pivot") else parent_pivot
		var holder := Node2D.new()
		holder.name = extra
		holder.position = pivot - parent_pivot
		joints[data.parent].add_child(holder)
		_add_sprite(holder, extra, pictures[extra], pivot)
		extras[extra] = holder
		if data.has("spring"):
			_springs.append(RigSpring.new(holder, data.spring))
	for limb: String in rig.get("limbs", {}):
		var strip := BentStrip.new(pictures[limb], _vec(rig.limbs[limb].root))
		_add_strip(strip, limb)
		limbs[limb] = strip
		_limb_joints[limb] = rig.limbs[limb].joints
	for tail: String in rig.get("cloth", {}):
		var data: Dictionary = rig.cloth[tail]
		var strip := ClothTail.new(pictures[tail], _vec(data.root), data.length)
		_add_strip(strip, tail)
		cloth[tail] = strip
		var pin := Node2D.new()
		pin.name = tail + "_pin"
		pin.position = _vec(data.pivot) - pivots[data.parent]
		joints[data.parent].add_child(pin)
		_cloth_parents[tail] = pin
	for part: String in rig.get("variants", {}):
		_variants[part] = {"": _sprites[part].texture}
		for variant: String in rig.variants[part]:
			_variants[part][variant] = _picture(dir, "%s_%s" % [part, variant])
			if _variants[part][variant] == null:
				push_error("%s: missing picture %s_%s.svg" % [dir, part, variant])
				return false
	return true


func _picture(dir: String, picture: String) -> Texture2D:
	for extension: String in ["svg", "png"]:
		var file := "%s/%s.%s" % [dir, picture, extension]
		if ResourceLoader.exists(file):
			return load(file) as Texture2D
	return null


func _add_sprite(holder: Node2D, part: String, texture: Texture2D, pivot: Vector2) -> void:
	var art := Sprite2D.new()
	art.name = "Art"
	art.texture = texture
	art.centered = false
	art.offset = -pivot
	art.z_index = _layer(part)
	holder.add_child(art)
	_sprites[part] = art


func _add_strip(strip: BentStrip, strip_name: String) -> void:
	strip.name = strip_name
	strip.z_index = _layer(strip_name)
	add_child(strip)


## Below zero, so held items and effects on the fighter draw over the body.
func _layer(part: String) -> int:
	return _draw_order.find(part) - _draw_order.size()


## How many layers the rig draws on, from -layer_count() to -1.
func layer_count() -> int:
	return _draw_order.size()


## Shows another picture of a part ("" is its own); a name it does not have shows its own.
func show_variant(part: String, variant: String) -> void:
	if not _variants.has(part) or _shown.get(part, "") == variant:
		return
	_shown[part] = variant
	_sprites[part].texture = _variants[part].get(variant, _variants[part][""])


## Every part back to its own picture, except the ones in `shown` (part -> variant).
func show_only(shown: Dictionary) -> void:
	for part: String in _variants:
		show_variant(part, shown.get(part, ""))


## Bends the limbs through their joints. Call it once the joints are posed.
func bend_limbs() -> void:
	var to_rig := global_transform.affine_inverse()
	for limb: String in limbs:
		var names: Array = _limb_joints[limb]
		limbs[limb].bend_limb(
			to_rig * joints[names[0]].global_position,
			to_rig * joints[names[1]].global_position,
			to_rig * joints[names[2]].global_position,
			(pivots[names[1]] - pivots[names[0]]).length(),
			(pivots[names[2]] - pivots[names[1]]).length())


## Hangs the cloth still from where it is tied now.
func settle_cloth() -> void:
	var to_rig := global_transform.affine_inverse()
	for tail: String in cloth:
		cloth[tail].settle(to_rig * _cloth_parents[tail].global_position)


## Lets hair and cloth follow the body late. `body_at` is the fighter's place in the world,
## `velocity` its speed (world px/s) and `facing` its side.
func follow_through(delta: float, body_at: Vector2, velocity: Vector2, facing: int) -> void:
	var ahead := Vector2(velocity.x * facing, velocity.y)
	for spring in _springs:
		spring.follow(delta, ahead)
	var moved := body_at - _body_at if _body_at != Vector2.INF else Vector2.ZERO
	_body_at = body_at
	if moved.length() > TELEPORT:
		moved = Vector2.ZERO
	moved = Vector2(moved.x * facing, moved.y) / scale.abs()
	var to_rig := global_transform.affine_inverse()
	for tail: String in cloth:
		cloth[tail].trail(delta, to_rig * _cloth_parents[tail].global_position, moved, 0.0)


## Lays the aim over the current clip: both arms reach for the gun, the front fist on
## `fist` (rig space, art px) and the back hand `back_hand_lead` art px from it along the item.
## The legs keep playing the clip.
func apply_aim(aim_angle: float, fist: Vector2, is_crouching := false, back_hand_lead := Vector2(BACK_HAND_LEAD, 0.0)) -> void:
	var lean := CROUCH_LEAN if is_crouching else 0.0
	_aiming = true
	_place_shoulders(true)
	joints.torso.rotation = aim_angle * AIM_TORSO_SHARE + lean
	joints.head.rotation = aim_angle * AIM_HEAD_SHARE - lean
	_reach("front", fist)
	_reach("back", fist + back_hand_lead.rotated(aim_angle))


## Turns the chest side-on for an aim: both shoulders meet over the torso, so both arms can
## stretch out ahead. The art's resting shoulders sit too far apart for that.
func _place_shoulders(aiming: bool) -> void:
	for side in ["front", "back"]:
		var part := "arm_%s_upper" % side
		var shoulder: Vector2 = pivots[part]
		if aiming:
			shoulder.x = pivots.torso.x
		joints[part].position = shoulder - pivots.torso


## Back to the resting shoulders, for the clips. Only after an aim: clips move the shoulders too.
func release_aim() -> void:
	if _aiming:
		_aiming = false
		_place_shoulders(false)


## Bends one arm so its hand point lands on `target` (rig space, art px), or as near as the
## arm reaches. The elbow bends towards the floor when aiming ahead.
func _reach(side: String, target: Vector2) -> void:
	var upper_name := "arm_%s_upper" % side
	var lower_name := "arm_%s_lower" % side
	var hand_name := "hand_%s" % side
	var upper: Node2D = joints[upper_name]
	var lower: Node2D = joints[lower_name]
	if joints.has(hand_name):
		joints[hand_name].rotation = 0.0
	var elbow_rest: Vector2 = pivots[lower_name] - pivots[upper_name]
	var hand_rest: Vector2 = points[hand_name] - pivots[lower_name]
	var upper_length := elbow_rest.length()
	var lower_length := hand_rest.length()
	var to_target: Vector2 = (upper.get_parent() as Node2D).to_local(to_global(target)) - upper.position
	var distance := clampf(to_target.length(), absf(upper_length - lower_length) + 0.01, upper_length + lower_length - 0.01)
	var bend := acos(clampf((upper_length * upper_length + distance * distance - lower_length * lower_length) / (2.0 * upper_length * distance), -1.0, 1.0))
	var upper_angle := to_target.angle() + bend
	var elbow := Vector2.from_angle(upper_angle) * upper_length
	var hand := Vector2.from_angle(to_target.angle()) * distance
	upper.rotation = wrapf(upper_angle - elbow_rest.angle(), -PI, PI)
	lower.rotation = wrapf((hand - elbow).angle() - hand_rest.angle() - upper.rotation, -PI, PI)


## Resets all joints to their standing rest pose angles.
func reset_pose() -> void:
	release_aim()
	for part: String in joints:
		joints[part].rotation = 0.0
		joints[part].position = rest_position(part)


## Where a part's joint sits on its parent when the rig stands at rest.
func rest_position(part: String) -> Vector2:
	for entry: Array in PARTS:
		if entry[0] == part:
			return pivots[part] - (feet if entry[1] == "" else pivots[entry[1]])
	return Vector2.ZERO


## Hip to floor in art pixels: animations scale their body offsets by it, so the same
## clip fits a short and a tall character.
func leg_length() -> float:
	return feet.y - pivots.leg_front_upper.y


static func _vec(value: Array) -> Vector2:
	return Vector2(value[0], value[1])
