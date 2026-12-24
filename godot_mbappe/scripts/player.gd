extends CharacterBody3D
## Third-person character controller.
## Reads joystick actions from TouchUI, moves camera-relative,
## plays the "Run" clip of the glTF model.

@export var walk_speed: float = 2.2
@export var sprint_speed: float = 5.0
@export var acceleration: float = 14.0
@export var rotation_speed: float = 12.0
@export var gravity: float = 22.0

var _anim: AnimationPlayer = null
var _kick_cd: float = 0.0
var _model_pivot: Node3D = null
var _input_vec: Vector2 = Vector2.ZERO


func _ready() -> void:
	add_to_group("player")
	_model_pivot = $ModelPivot
	_anim = _find_anim_player(_model_pivot)
	if _anim == null:
		push_warning("[MbappeRunner] No AnimationPlayer found under ModelPivot.")
		return
	if _anim.has_animation("Run"):
		var clip := _anim.get_animation("Run")
		clip.loop_mode = Animation.LOOP_LINEAR  # guarantee a looping run cycle
		_anim.play("Run")
		_anim.speed_scale = 0.15
	else:
		var clips := _anim.get_animation_list()
		push_warning("[MbappeRunner] 'Run' clip missing: %s" % str(clips))
		if clips.size() > 0:
			_anim.play(clips[0])


func _find_anim_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for child in node.get_children():
		var found := _find_anim_player(child)
		if found != null:
			return found
	return null


func _physics_process(delta: float) -> void:
	_input_vec = Input.get_vector("move_left", "move_right", "move_forward", "move_back")

	# Camera-relative movement direction.
	var dir := Vector3.ZERO
	if _input_vec.length() > 0.05:
		var cam := get_tree().get_first_node_in_group("game_camera")
		var basis := Basis.IDENTITY
		if cam is Node3D:
			basis = cam.global_transform.basis
		var forward := -basis.z
		forward.y = 0.0
		forward = forward.normalized()
		var right := basis.x
		right.y = 0.0
		right = right.normalized()
		dir = (forward * (-_input_vec.y) + right * _input_vec.x).normalized()

	# PES-style analog speed: gentle jog at light push, full sprint at full push.
	var push := clampf(_input_vec.length(), 0.0, 1.0)
	var target_speed := lerpf(walk_speed, sprint_speed, push)
	var target_vel := dir * target_speed
	var blend := 1.0 - exp(-acceleration * delta)
	velocity.x = lerpf(velocity.x, target_vel.x, blend)
	velocity.z = lerpf(velocity.z, target_vel.z, blend)
	# Official Godot 4 pattern (bug #75537): never push into the floor.
	# The old "velocity.y = -0.5" caused constant collision resolution
	# = Y oscillation = the visible tremor when running on the pitch.
	if not is_on_floor():
		velocity.y -= gravity * delta
	move_and_slide()

	# Rotate the model toward the movement direction.
	# Model faces +Z natively, so yaw = atan2(dir.x, dir.z) turns it toward dir.
	if dir.length() > 0.05:
		var target_yaw := atan2(dir.x, dir.z)
		var weight := 1.0 - exp(-rotation_speed * delta)
		_model_pivot.rotation.y = lerp_angle(_model_pivot.rotation.y, target_yaw, weight)

	# Pro dribble/kick (researched - FIFA-27 / godot-genre-sports): run
	# into the ball and it is nudged ahead on a cadence - never sticks.
	_kick_cd -= delta
	var ball := get_tree().get_first_node_in_group("ball")
	if ball is RigidBody3D and _kick_cd <= 0.0:
		var b: RigidBody3D = ball
		var to_ball: Vector3 = b.global_position - global_position
		to_ball.y = 0.0
		var dist: float = to_ball.length()
		var run_speed: float = Vector2(velocity.x, velocity.z).length()
		if dist < 0.8 and run_speed > 0.5:
			var kick_dir: Vector3 = to_ball.normalized()
			if dist < 0.05:
				kick_dir = Vector3(velocity.x, 0.0, velocity.z).normalized()
			var power: float = (1.5 + run_speed * 1.4) * b.mass
			b.apply_central_impulse(kick_dir * power + Vector3(0.0, 0.25 * b.mass, 0.0))
			_kick_cd = 0.22
	_update_animation()


func _process(_delta: float) -> void:
	var blob := get_tree().get_root().get_node_or_null("Main/BlobShadow")
	if blob is Node3D:
		# Interpolated transform (documented fix): raw global_position in
		# _process conflicts with physics interpolation = visual jitter.
		var it: Transform3D = get_global_transform_interpolated()
		(blob as Node3D).global_position = Vector3(it.origin.x, 0.035, it.origin.z)


func _update_animation() -> void:
	if _anim == null:
		return
	var speed := Vector2(velocity.x, velocity.z).length()
	if speed > 0.3:
		if not _anim.is_playing():
			_anim.play("Run")
		# Never faster than the original mocap (1.0 = natural pace, no speed-up).
		_anim.speed_scale = clampf(speed / sprint_speed, 0.5, 1.0)
	else:
		# Gentle in-place jog when idle (the model has no idle clip).
		_anim.speed_scale = 0.12
