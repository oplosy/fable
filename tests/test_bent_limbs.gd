# Run: tests/run_all.sh test_bent_limbs
extends "res://tests/test_case.gd"

## Limbs bend as one smooth shape through their joints, and hair and cloth trail the body
## without whipping when it is placed, turned or paused.

const SIZE := Vector2i(40, 220)
const ROOT := Vector2(20, 20)


func run() -> void:
	await physics_frames(2)
	_bends()
	await _spring()
	await _cloth()
	await _in_play()


func _bends() -> void:
	var strip := BentStrip.new(ImageTexture.create_from_image(Image.create(SIZE.x, SIZE.y, false, Image.FORMAT_RGBA8)), ROOT)
	root.add_child(strip)
	strip.bend_limb(Vector2.ZERO, Vector2(0, 90), Vector2(0, 170), 90.0, 80.0)
	var corners := strip.corners()
	check(corners[0].is_equal_approx(Vector2(-20, -20)), "a straight limb keeps its picture's corner (%s)" % corners[0])
	check(corners[-1].is_equal_approx(Vector2(20, 200)), "a straight limb keeps its picture's length (%s)" % corners[-1])

	for degrees in [-140, -90, 90, 140]:
		var tip := Vector2(0, 90) + Vector2(0, 80).rotated(deg_to_rad(degrees))
		strip.bend_limb(Vector2.ZERO, Vector2(0, 90), tip, 90.0, 80.0)
		var worst := 0.0
		var rows := strip.corners().size() / (BentStrip.COLUMNS + 1)
		for row in range(1, rows - 1):
			var before := strip.middle(row) - strip.middle(row - 1)
			var after := strip.middle(row + 1) - strip.middle(row)
			if before.length() > 0.01 and after.length() > 0.01:
				worst = maxf(worst, absf(rad_to_deg(before.angle_to(after))))
		check(worst < 45.0, "bent %d degrees, the limb has no hinge (sharpest turn %.0f)" % [degrees, worst])
		for corner in strip.corners():
			if not corner.is_finite():
				check(false, "bent %d degrees, every corner is a real point" % degrees)
				break
	strip.free()


func _spring() -> void:
	var holder := Node2D.new()
	var hair := Node2D.new()
	holder.add_child(hair)
	root.add_child(holder)
	var spring := RigSpring.new(hair, {"stiffness": 260.0, "damping": 13.0, "sway": 0.0011, "limit": 0.16})
	spring.follow(0.016, Vector2.ZERO)
	check(is_zero_approx(hair.rotation), "hair starts at rest")
	holder.rotation = 0.1
	spring.follow(0.016, Vector2.ZERO)
	check(hair.rotation < -0.05, "hair stays behind when the head turns (%.2f)" % hair.rotation)
	for i in 120:
		spring.follow(0.016, Vector2.ZERO)
	check(absf(hair.rotation) < 0.01, "hair settles (%.3f)" % hair.rotation)
	holder.rotation = 3.0
	spring.follow(0.5, Vector2(5000, 0))
	check(absf(hair.rotation) <= 0.161, "hair never leaves its limit (%.2f)" % hair.rotation)
	holder.free()
	await physics_frames(1)


func _cloth() -> void:
	var tail := ClothTail.new(ImageTexture.create_from_image(Image.create(SIZE.x, SIZE.y, false, Image.FORMAT_RGBA8)), ROOT, 180.0)
	root.add_child(tail)
	tail.trail(0.016, Vector2(0, -300), Vector2.ZERO, 0.0)
	for i in 60:
		tail.trail(0.016, Vector2(0, -300), Vector2.ZERO, 0.0)
	var still := tail.end()
	for i in 60:
		tail.trail(0.016, Vector2(0, -300), Vector2(16, 0), 0.0)
	check(tail.end().x < still.x - 30.0, "a sash trails behind a run (%.0f, still %.0f)" % [tail.end().x, still.x])
	for i in 60:
		tail.trail(0.016, Vector2(0, -60), Vector2.ZERO, 0.0)
	check(tail.end().y <= 0.0, "a sash lies on the floor, not in it (%.1f)" % tail.end().y)
	tail.free()
	await physics_frames(1)


func _in_play() -> void:
	var arena: Node2D = load("res://scenes/arenas/test_arena.tscn").instantiate()
	root.add_child(arena)
	var fighter: Fighter = load("res://scenes/fighter/fighter.tscn").instantiate()
	fighter.character = load("res://data/characters/bruno.tres")
	arena.add_child(fighter)
	fighter.global_position = Vector2(200, 328)
	await physics_frames(30)
	var rig: CharacterRig = fighter.get_node("Visuals/Rig")
	var tail: ClothTail = rig.cloth.sash_long
	var before := tail.end()
	fighter.global_position = Vector2(420, 328)
	await physics_frames(2)
	check(tail.end().distance_to(before) < 25.0, "a respawn does not whip the sash (%.0f art px)" % tail.end().distance_to(before))

	fighter.controller.move = -1.0
	await physics_frames(3)
	check(fighter.facing == -1 and fighter.get_node("Visuals").scale.x == -1.0, "turning mirrors the body at once")
	check(fighter.get_node("Visuals").physics_interpolation_mode == Node.PHYSICS_INTERPOLATION_MODE_OFF, "a turn is never drawn halfway")
	fighter.controller.move = 0.0
	await physics_frames(20)

	# An aim moves the shoulders onto the chest; the clips get them back.
	fighter.inventory.equip_firearm(load("res://data/weapons/pistol.tres"))
	await physics_frames(20)
	check(is_equal_approx(rig.joints.arm_front_upper.position.x, 0.0), "aiming brings the shoulder over the chest")
	fighter.inventory.select_slot(Inventory.Slot.MELEE)
	await physics_frames(20)
	check(rig.joints.arm_front_upper.position.distance_to(rig.rest_position("arm_front_upper")) < 1.0, "the shoulder goes back after an aim")

	paused = true
	var at_pause := tail.end()
	for i in 5:
		await process_frame
	check(tail.end() == at_pause, "a pause stops the cloth")
	paused = false
	arena.free()
