class_name ClothTail
extends BentStrip

## A strip of cloth hanging from a point of the rig: a short chain that trails behind the
## body's movement and flutters. It lives in the rig's own space (art px, facing right), so
## turning around mirrors it with the body. Visual only.

const LINKS := 6
## Rows drawn between two links.
const SMOOTH := 3
const STEP := 1.0 / 120.0
const MAX_STEPS := 8
## Art px per second squared, for a rig of 8 art px per world px.
const GRAVITY := 2600.0
## The breeze that keeps the cloth off the legs, and how much it wavers.
const BREEZE := Vector2(-1500.0, 0.0)
const FLUTTER := 900.0
## Share of its speed a link keeps each step.
const KEEP := 0.965

var length := 1.0
var _links := PackedVector2Array()
var _last := PackedVector2Array()
var _time := 0.0
var _left := 0.0


func _init(picture: Texture2D, root_pixel: Vector2, cloth_length: float) -> void:
	super(picture, root_pixel)
	length = cloth_length
	# Two tails never wave in step.
	_time = cloth_length


## Hangs the cloth still from `pin`.
func settle(pin: Vector2) -> void:
	var down := (BREEZE + Vector2(0.0, GRAVITY)).normalized()
	_links.clear()
	for i in LINKS + 1:
		_links.append(pin + down * length * i / LINKS)
	_last = _links.duplicate()
	_lay()


## Moves the cloth on: `pin` is where it is tied now and `moved` how far the body itself
## travelled, both in rig space; the cloth stays behind that travel. `floor_y` stops it.
func trail(delta: float, pin: Vector2, moved: Vector2, floor_y: float) -> void:
	if _links.is_empty():
		settle(pin)
		return
	for i in range(1, LINKS + 1):
		_links[i] -= moved
		_last[i] -= moved
	_left = minf(_left + delta, STEP * MAX_STEPS)
	var pin_from := _links[0]
	var steps := int(_left / STEP)
	for step in steps:
		_time += STEP
		_links[0] = pin_from.lerp(pin, float(step + 1) / steps)
		for i in range(1, LINKS + 1):
			var wave := sin(_time * 7.0 - i * 1.1) + 0.5 * sin(_time * 11.3 - i * 0.7)
			var pull := Vector2(0.0, GRAVITY) + BREEZE + Vector2(0.35, 1.0) * FLUTTER * wave * i / LINKS
			var speed := (_links[i] - _last[i]) * KEEP
			_last[i] = _links[i]
			_links[i] += speed + pull * STEP * STEP
		for pass_index in 4:
			for i in range(1, LINKS + 1):
				var gap := _links[i] - _links[i - 1]
				var fix := gap * (1.0 - length / LINKS / maxf(gap.length(), 0.01))
				if i == 1:
					_links[i] -= fix
				else:
					_links[i - 1] += fix * 0.5
					_links[i] -= fix * 0.5
		for i in range(1, LINKS + 1):
			_links[i].y = minf(_links[i].y, floor_y)
	_left -= steps * STEP
	_links[0] = pin
	_lay()


func end() -> Vector2:
	return _links[LINKS]


func _lay() -> void:
	var first := (_links[1] - _links[0]).normalized()
	var path := PackedVector2Array([_links[0] - first * root.y])
	var heights := PackedFloat32Array([-root.y])
	for i in LINKS:
		var before := _links[maxi(i - 1, 0)]
		var after := _links[mini(i + 2, LINKS)]
		for s in SMOOTH:
			path.append(_links[i].cubic_interpolate(_links[i + 1], before, after, float(s) / SMOOTH))
			heights.append(length * (i + float(s) / SMOOTH) / LINKS)
	var below := texture.get_height() - root.y - length
	var last := (_links[LINKS] - _links[LINKS - 1]).normalized()
	path.append_array([_links[LINKS], _links[LINKS] + last * below])
	heights.append_array([length, length + below])
	bend(path, heights)
