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
var _last_step: int = -1  # v48: foot-synced dribble step tracking
var _kick_count: int = 0  # v49: MCP-screen diagnostics
var _debug_target: Vector3 = Vector3.ZERO  # where the ball SHOULD be (green ring)
var _debug_kick_flash: float = 0.0  # foot-kick flash timer
var _debug_kick_spot: Vector3 = Vector3.ZERO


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
	# v48 REAL FOOT DRIBBLE (الرجلين تضربان الكرة فعلياً - بحث محترفين):
	# pronane/c_games "dribble touches in sync with the feet - the leg meets
	# the ball" (eFootball 27 / FC 25 standard); koachfootball "touch it
	# almost every step, ALTERNATING LEFT AND RIGHT"; Journal of Sports
	# Sciences "faster players have higher foot-ball cadence (2.3-3.0/s)".
	# The ball is moved by REAL alternating foot kicks synced to the run
	# cycle - no more magical force-gliding, no more bouncing around!
	var ball := get_tree().get_first_node_in_group("ball")
	if not (ball is RigidBody3D):
		return
	var b: RigidBody3D = ball
	var speed: float = Vector2(velocity.x, velocity.z).length()
	var to_ball: Vector3 = b.global_position - global_position
	to_ball.y = 0.0
	var dist: float = to_ball.length()
	var fwd := Vector3(_model_pivot.global_transform.basis.z.x, 0.0,
			_model_pivot.global_transform.basis.z.z).normalized()
	var side := Vector3(-fwd.z, 0.0, fwd.x)
	if speed < 0.4:
		# v50 STANDING = CALM: the ball must SIT STILL at the feet (the diag
		# report proved the old spring force kept it rolling at 0.37 m/s!).
		# PRO REST RULE (minigolf ball research): deadzone - force ONLY if
		# the ball drifted away, and NEVER wake a nearly-resting ball.
		var foot_spot: Vector3 = global_position + fwd * 0.22 + side * 0.10
		foot_spot.y = b.global_position.y
		_debug_target = foot_spot  # green ring shows the REAL target now
		if dist < 1.2:
			var pull_idle: Vector3 = foot_spot - b.global_position
			var gap: float = pull_idle.length()
			var bspeed: float = Vector2(b.linear_velocity.x, b.linear_velocity.z).length()
			# Only correct REAL drift (> 0.18m) and only when slow - then
			# release and let the ball sleep. No spring, no oscillation!
			if gap > 0.18 and bspeed < 0.6:
				b.apply_central_force(pull_idle.normalized() * 3.5)
			# else: hands off - the ball settles by itself (grass damping)
		return
	if dist > 0.95:
		return  # too far to reach - the ball is away (real football!)
	# Sync the touches to the RUN CYCLE - every step = ONE real foot kick!
	if _anim != null and _anim.current_animation_length > 0.01:
		var clip_len: float = _anim.current_animation_length
		var phase: float = fmod(_anim.current_animation_position, clip_len)
		var step: int = int(phase / (clip_len * 0.5))  # two steps per cycle
		if step != _last_step:
			_last_step = step
			_foot_kick(b, fwd, side, step, speed)
	# Tiny safety guidance ONLY (the real KICKS move the ball, not magic):
	var lead: float = clampf(0.22 + speed * 0.05, 0.22, 0.36)
	var target: Vector3 = global_position + fwd * lead + side * 0.05
	target.y = b.global_position.y
	var pull: Vector3 = target - b.global_position
	# v50: deadzone guidance - only correct real drift, gentle (no spring!)
	if pull.length() > 0.12 and dist < 0.95:
		b.apply_central_force(pull.normalized() * 1.8)
	b.sleeping = false
	_debug_target = target  # v49: MCP-screen - remember the ideal ball spot


func _foot_kick(b: RigidBody3D, fwd: Vector3, side: Vector3, step: int,
		speed: float) -> void:
	# ONE real foot kick - alternating RIGHT and LEFT foot (بقدمين!):
	var foot_sign: float = 1.0 if step == 0 else -1.0  # right foot, left foot
	var lead: float = clampf(0.22 + speed * 0.05, 0.22, 0.36)
	var spot: Vector3 = global_position + fwd * lead + side * (0.12 * foot_sign)
	spot.y = b.global_position.y
	var kick_dir: Vector3 = spot - b.global_position
	kick_dir.y = 0.0
	if kick_dir.length() < 0.03:
		kick_dir = fwd + side * (0.12 * foot_sign)
	kick_dir = kick_dir.normalized()
	var power: float = (0.75 + speed * 0.75) * b.mass  # v50: CALMER kicks - roll, don't pop!
	b.apply_central_impulse(kick_dir * power + Vector3(0.0, 0.02 * b.mass, 0.0))
	_kick_count += 1  # v49: MCP-screen diagnostics
	_debug_kick_flash = 0.18  # flash a ring at the kicking spot
	_debug_kick_spot = spot
	# Rolling spin from the kick so it rolls visibly (not slides):
	var roll_dir := Vector3(b.linear_velocity.x, 0.0, b.linear_velocity.z)
	if roll_dir.length() > 0.05:
		roll_dir = roll_dir.normalized()
		b.apply_torque(Vector3(roll_dir.z, 0.0, -roll_dir.x) * 2.0)
	# v50: never let a kick launch the ball faster than the player + 2.5
	var flat := Vector2(b.linear_velocity.x, b.linear_velocity.z)
	var cap: float = maxf(speed + 2.5, 3.0)
	if flat.length() > cap:
		flat = flat.normalized() * cap
		b.linear_velocity.x = flat.x
		b.linear_velocity.z = flat.y
	b.sleeping = false


func write_diag_report() -> void:
	# v49 "MCP screen": live text report to res://diag.txt - open it with
	# MT Manager and paste it in chat = two-way state sharing!
	var ball := get_tree().get_first_node_in_group("ball")
	var bpos := Vector3.ZERO
	var bvel := Vector3.ZERO
	var bdist: float = -1.0
	if ball is RigidBody3D:
		var b: RigidBody3D = ball
		bpos = b.global_position
		bvel = b.linear_velocity
		var d: Vector3 = bpos - global_position
		d.y = 0.0
		bdist = d.length()
	var speed: float = Vector2(velocity.x, velocity.z).length()
	var anim_name: String = ""
	var anim_pos: float = 0.0
	var anim_len: float = 0.0
	if _anim != null:
		anim_name = _anim.current_animation
		anim_pos = _anim.current_animation_position
		anim_len = _anim.current_animation_length
	var lines: PackedStringArray = [
		"=== MBAPPE GAME LIVE REPORT (v51 MCP screen) ===",
		"player pos: (%.2f, %.2f, %.2f)" % [global_position.x, global_position.y, global_position.z],
		"player speed: %.2f m/s | sprint held: %s" % [speed, str(_sprint_held)],
		"ball pos: (%.2f, %.2f, %.2f)" % [bpos.x, bpos.y, bpos.z],
		"ball velocity: (%.2f, %.2f, %.2f) | speed: %.2f m/s" % [bvel.x, bvel.y, bvel.z, bvel.length()],
		"ball distance to player: %.2f m" % bdist,
		"ideal ball target: (%.2f, %.2f, %.2f)" % [_debug_target.x, _debug_target.y, _debug_target.z],
		"foot kicks total: %d" % _kick_count,
		"anim state: %s | clip: %s | pos: %.2f/%.2f" % [_anim_state, anim_name, anim_pos, anim_len],
		"anim clips: %s" % (str(_anim.get_animation_list()) if _anim != null else "none"),
	]
	var f := FileAccess.open(ProjectSettings.globalize_path("res://diag.txt"), FileAccess.WRITE)
	if f != null:
		f.store_string("\n".join(lines))
		f.close()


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
