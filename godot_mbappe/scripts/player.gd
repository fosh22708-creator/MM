extends CharacterBody3D
## Third-person character controller.
## Reads joystick actions from TouchUI, moves camera-relative,
## plays the "Run" clip of the glTF model.

@export var walk_speed: float = 2.2
@export var sprint_speed: float = 5.0
@export var fast_run_speed: float = 5.5  # maximum - only while انطلاق held
@export var acceleration: float = 14.0
@export var rotation_speed: float = 12.0
@export var gravity: float = 22.0

var _anim: AnimationPlayer = null
var _model_pivot: Node3D = null
var _input_vec: Vector2 = Vector2.ZERO
var _sprint_held: bool = false  # hold the انطلاق button = maximum speed
var _anim_state: String = ""
var _dribble_cd: float = 0.0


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
	if _anim.has_animation("Run_Fast"):
		var cf := _anim.get_animation("Run_Fast")
		cf.loop_mode = Animation.LOOP_LINEAR  # fast run loops forever too
	# v43: the game OPENS with the standing animation (تنطيط واقف).
	if _anim.has_animation("Dribble_Stand"):
		var idle_clip := _anim.get_animation("Dribble_Stand")
		idle_clip.loop_mode = Animation.LOOP_LINEAR  # clip name says loop
		_anim.play("Dribble_Stand")
		_anim.speed_scale = 1.0
		_anim_state = "Dribble_Stand"
	elif _anim.has_animation("Run"):
		_anim.play("Run")
		_anim.speed_scale = 0.12
		_anim_state = "RunIdle"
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

	# v43 pro speed model: the stick gives a natural proportional jog
	# (الركض البطيء), the انطلاق button HELD = MAXIMUM speed (PES Mobile
	# Dash pattern). Animations always play at natural 1.0x - never sped up.
	var push := clampf(_input_vec.length(), 0.0, 1.0)
	var max_speed: float = fast_run_speed if _sprint_held else walk_speed
	var target_speed: float = max_speed * push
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

	_dribble_ball(delta)
	_update_animation()


func _process(_delta: float) -> void:
	var blob := get_tree().get_root().get_node_or_null("Main/BlobShadow")
	if blob is Node3D:
		# Interpolated transform (documented fix): raw global_position in
		# _process conflicts with physics interpolation = visual jitter.
		var it: Transform3D = get_global_transform_interpolated()
		(blob as Node3D).global_position = Vector3(it.origin.x, 0.035, it.origin.z)


func _dribble_ball(_delta: float) -> void:
	# v46 PRO DRIBBLE (researched - Godot docs: "an impulse is
	# time-independent... use the _force functions" for continuous control;
	# godot-mcp ball tutorial: apply_torque so the ball ROLLS, not slides):
	# gentle CONTINUOUS force toward the target point ahead of the feet +
	# visible rolling torque + the ball's own damping = smooth PES dribble.
	var ball := get_tree().get_first_node_in_group("ball")
	if not (ball is RigidBody3D):
		return
	var b: RigidBody3D = ball
	var speed: float = Vector2(velocity.x, velocity.z).length()
	var to_ball: Vector3 = b.global_position - global_position
	to_ball.y = 0.0
	var dist: float = to_ball.length()
	if speed < 0.4 or dist > 2.5:
		return  # standing, or the ball got away - it rests (real!)
	var fwd := Vector3(_model_pivot.global_transform.basis.z.x, 0.0,
			_model_pivot.global_transform.basis.z.z).normalized()
	var lead: float = clampf(0.35 + speed * 0.12, 0.35, 0.9)  # ball runs ahead
	# Alternate feet: a slight side-to-side weave while dribbling.
	var side := Vector3(-fwd.z, 0.0, fwd.x)
	var weave: float = sin(Time.get_ticks_msec() / 160.0) * 0.10
	var target: Vector3 = global_position + fwd * lead + side * weave
	target.y = b.global_position.y
	var pull: Vector3 = target - b.global_position
	# CONTINUOUS force (framerate-independent!) - never repeated impulses:
	b.apply_central_force(pull * 8.0 + fwd * speed * 0.8)
	# Visible rolling spin (godot-mcp: "a central force alone mostly slides
	# the ball... apply_torque around the axis perpendicular to the movement"):
	var roll_dir := Vector3(b.linear_velocity.x, 0.0, b.linear_velocity.z)
	if roll_dir.length() > 0.05:
		roll_dir = roll_dir.normalized()
		b.apply_torque(Vector3(roll_dir.z, 0.0, -roll_dir.x) * 2.5)
	b.sleeping = false  # keep it responsive while dribbling


func reload_anim() -> void:
	# v44: re-bind the AnimationPlayer after the model is swapped live.
	_model_pivot = get_node_or_null("ModelPivot")
	if _model_pivot != null:
		_anim = _find_anim_player(_model_pivot)
	else:
		_anim = null
	_anim_state = ""
	if _anim == null:
		return
	if _anim.has_animation("Run"):
		var clip := _anim.get_animation("Run")
		clip.loop_mode = Animation.LOOP_LINEAR
	if _anim.has_animation("Run_Fast"):
		var cf := _anim.get_animation("Run_Fast")
		cf.loop_mode = Animation.LOOP_LINEAR
	if _anim.has_animation("Dribble_Stand"):
		var ci := _anim.get_animation("Dribble_Stand")
		ci.loop_mode = Animation.LOOP_LINEAR
		_anim.play("Dribble_Stand")
		_anim.speed_scale = 1.0
		_anim_state = "Dribble_Stand"
	print("[Player] animation library ready: %d clips" % _anim.get_animation_list().size())


func _set_loop(clip_name: String) -> void:
	var clip := _anim.get_animation(clip_name)
	if clip != null:
		clip.loop_mode = Animation.LOOP_LINEAR


func _update_animation() -> void:
	# Pro animation state machine (researched: playableworkshop.com /
	# mocaponline.com): idle when stationary, slow run on the stick, FAST
	# run while the انطلاق button is held - all transitions blended 0.25s.
	if _anim == null:
		return
	var speed: float = Vector2(velocity.x, velocity.z).length()
	var target_state: String
	if speed < 0.35:
		target_state = "IDLE"
	elif _sprint_held:
		target_state = "FAST"
	else:
		target_state = "SLOW"
	var clip_name: String = ""
	match target_state:
		"IDLE":
			if _anim.has_animation("Dribble_Stand"):
				clip_name = "Dribble_Stand"
		"SLOW":
			# v44: the PES slow-run clip is named "Run" (dribblerun_2_2).
			if _anim.has_animation("Run"):
				clip_name = "Run"
		"FAST":
			if _anim.has_animation("Run_Fast"):
				clip_name = "Run_Fast"
	if clip_name != "":
		# Full PES state machine (clips present): blended, natural pace.
		if _anim_state != target_state or _anim.current_animation != clip_name:
			_set_loop(clip_name)
			_anim.play(clip_name, 0.25)
			_anim.speed_scale = 1.0
			_anim_state = target_state
		return
	_anim_state = target_state
	# Fallback until the PES clips arrive (original natural-pace Run logic).
	if speed > 0.3:
		if not _anim.is_playing():
			_anim.play("Run")
		_anim.speed_scale = clampf(speed / fast_run_speed, 0.5, 1.0)
	elif _anim.has_animation("Dribble_Stand"):
		_set_loop("Dribble_Stand")
		_anim.play("Dribble_Stand", 0.25)
	else:
		_anim.speed_scale = 0.12
