class_name RigSpring
extends RefCounted

## Makes a picture on the rig (hair) turn late after the part it sits on and lean back
## from the body's movement. Visual only.

const MAX_DELTA := 1.0 / 30.0

var _node: Node2D
var _stiffness: float
var _damping: float
## Radians of lean per world px/s of speed ahead.
var _sway: float
var _limit: float
## The picture's own angle and turning speed, in the rig's space.
var _angle := INF
var _speed := 0.0


func _init(node: Node2D, data: Dictionary) -> void:
	_node = node
	_stiffness = data.stiffness
	_damping = data.damping
	_sway = data.sway
	_limit = data.limit


## `ahead` is the body's speed with +x the way it faces.
func follow(delta: float, ahead: Vector2) -> void:
	var carried := _carried()
	if _angle == INF:
		_angle = carried
	# A clip that turns the body over (a roll) carries the hair around with it.
	_angle = carried + clampf(wrapf(_angle - carried, -PI, PI), -_limit, _limit)
	var left := minf(delta, MAX_DELTA * 4.0)
	while left > 0.0:
		var step := minf(left, MAX_DELTA / 4.0)
		left -= step
		var lean := clampf(-ahead.x * _sway, -_limit, _limit)
		_speed += ((carried + lean - _angle) * _stiffness - _speed * _damping) * step
		_angle += _speed * step
	_node.rotation = clampf(_angle - carried, -_limit, _limit)


## The turn of the parts below the picture, in the rig's space.
func _carried() -> float:
	var total := 0.0
	var at := _node.get_parent()
	while at is Node2D and not at is CharacterRig:
		total += at.rotation
		at = at.get_parent()
	return total
