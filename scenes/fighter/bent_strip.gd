class_name BentStrip
extends Node2D

## A picture drawn hanging straight down (an arm, a leg, a tail of cloth), bent along a
## path. Limbs therefore curve as one shape instead of turning as pieces on hinges.

## Rows across the rounded joint of a limb.
const JOINT_ROWS := 12
## Share of the shorter bone the joint's curve takes up on each side.
const JOINT_ROUND := 0.5
## Columns the picture is cut into; the inner ones fold away inside a tight bend.
const COLUMNS := 8
## How much the outside of a fully bent joint swells: an elbow or knee keeps its point.
const JOINT_SWELL := 0.22

var texture: Texture2D
## Pixel of the picture that sits on the path's start; the picture hangs down from it.
var root := Vector2.ZERO

var _points := PackedVector2Array()
var _colors := PackedColorArray()
var _uvs := PackedVector2Array()
var _indices := PackedInt32Array()


func _init(picture: Texture2D, root_pixel: Vector2) -> void:
	texture = picture
	root = root_pixel


## Lays the picture along `path`. `heights[i]` is how far below its root the picture is at
## `path[i]`; `swell[i]` (optional) widens the outside of the bend there.
func bend(path: PackedVector2Array, heights: PackedFloat32Array, swell := PackedFloat32Array()) -> void:
	var rows := path.size()
	var size := texture.get_size()
	_points.resize(rows * (COLUMNS + 1))
	_uvs.resize(_points.size())
	for row in rows:
		var along := (path[mini(row + 1, rows - 1)] - path[maxi(row - 1, 0)]).normalized()
		# To the right of a limb hanging down.
		var side := Vector2(along.y, -along.x)
		# Past the bend's own centre the inside would turn over itself: it folds there.
		var inner := INF
		var inner_sign := 0.0
		if row > 0 and row < rows - 1:
			var turn := (path[row] - path[row - 1]).angle_to(path[row + 1] - path[row])
			if absf(turn) > 0.0001:
				inner = path[row - 1].distance_to(path[row + 1]) / 2.0 / absf(turn)
				# Turning clockwise (positive) leaves the inside on the left of the path.
				inner_sign = -signf(turn)
		var widen := 1.0 + (swell[row] if row < swell.size() else 0.0)
		for column in COLUMNS + 1:
			var x := size.x * column / COLUMNS
			var offset := x - root.x
			if offset * inner_sign > 0.0:
				offset = signf(offset) * minf(absf(offset), inner)
			elif inner_sign != 0.0:
				offset *= widen
			var at := row * (COLUMNS + 1) + column
			_points[at] = path[row] + side * offset
			_uvs[at] = Vector2(x, root.y + heights[row]) / size
	if _colors.size() != _points.size():
		_colors.resize(_points.size())
		_colors.fill(Color.WHITE)
		_indices.clear()
		for row in rows - 1:
			for column in COLUMNS:
				var a := row * (COLUMNS + 1) + column
				var b := a + COLUMNS + 1
				_indices.append_array([a, a + 1, b, a + 1, b + 1, b])
	queue_redraw()


## Bends the picture as a limb through its three joints. The bones' `upper` and `lower` are
## their lengths in the picture, so a limb whose joints move apart stretches.
func bend_limb(start: Vector2, joint: Vector2, tip: Vector2, upper: float, lower: float) -> void:
	var first := joint - start
	var second := tip - joint
	var first_length := maxf(first.length(), 0.01)
	var second_length := maxf(second.length(), 0.01)
	first /= first_length
	second /= second_length
	var reach := minf(first_length, second_length) * JOINT_ROUND
	var above := root.y
	var below := texture.get_height() - root.y - upper - lower
	var path := PackedVector2Array([start - first * above, start])
	var heights := PackedFloat32Array([-above, 0.0])
	var swell := PackedFloat32Array([0.0, 0.0])
	var fold := absf(first.angle_to(second)) / PI
	var enter := joint - first * reach
	var leave := joint + second * reach
	var enter_height := upper * (1.0 - reach / first_length)
	var leave_height := upper + lower * reach / second_length
	for i in JOINT_ROWS + 1:
		var t := float(i) / JOINT_ROWS
		path.append(enter.lerp(joint, t).lerp(joint.lerp(leave, t), t))
		heights.append(lerpf(enter_height, leave_height, t))
		swell.append(JOINT_SWELL * fold * sin(t * PI))
	path.append_array([tip, tip + second * below])
	heights.append_array([upper + lower, upper + lower + below])
	swell.append_array([0.0, 0.0])
	bend(path, heights, swell)


## Where the picture's middle runs, for tests.
func middle(row: int) -> Vector2:
	var at := row * (COLUMNS + 1)
	return (_points[at] + _points[at + COLUMNS]) / 2.0


func corners() -> PackedVector2Array:
	return _points


func _draw() -> void:
	if _indices.is_empty():
		return
	RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), _indices, _points, _colors, _uvs, PackedInt32Array(), PackedFloat32Array(), texture.get_rid())
