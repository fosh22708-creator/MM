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
var _sprint_held: bool = false
var _shoot_cooldown: float = 0.0
var _shoot_charging: bool = false
var _shot_charge: float = 0.0
var _shot_active: bool = false
var _shot_timer: float = 0.0
var _shot_clip_name: String = ""
var _anim_state: String = ""
var _last_step: int = -1  # v48: foot-synced dribble step tracking
var _kick_count: int = 0  # v49: MCP-screen diagnostics
var _debug_target: Vector3 = Vector3.ZERO  # where the ball SHOULD be (green ring)
var _debug_kick_flash: float = 0.0  # foot-kick flash timer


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
	_update_animation(delta)


func _process(_delta: float) -> void:
	var blob := get_tree().get_root().get_node_or_null("Main/BlobShadow")
	if blob is Node3D:
		# Interpolated transform (documented fix): raw global_position in
		# _process conflicts with physics interpolation = visual jitter.
		var it: Transform3D = get_global_transform_interpolated()
		(blob as Node3D).global_position = Vector3(it.origin.x, 0.035, it.origin.z)


func begin_shot() -> void:
	if _shoot_cooldown > 0.0 or _shot_active:
		return
	_shoot_charging = true
	_shot_charge = 0.0
	_anim_state = "CHARGING"
	if _anim != null:
		var windup := _find_shot_clip("Shot_Place")
		if windup != "":
			var clip := _anim.get_animation(windup)
			clip.loop_mode = Animation.LOOP_NONE
			_anim.play(windup, 0.08)
			_anim.speed_scale = 0.55


func set_shot_power(power: float) -> void:
	_shot_charge = clampf(power, 0.0, 1.0)


func release_shot(power: float = 0.65) -> void:
	if not _shoot_charging:
		return
	_shoot_charging = false
	shoot(power)


func cancel_shot() -> void:
	_shoot_charging = false
	_shot_charge = 0.0
	if not _shot_active:
		_anim_state = ""


func shoot(power: float = 0.65) -> void:
	# Power is 0..1; a short tap still produces a useful controlled shot.
	_shoot_charging = false
	if _shoot_cooldown > 0.0 or _shot_active:
		_anim_state = ""
		return
	var ball := get_tree().get_first_node_in_group("ball") as RigidBody3D
	if ball == null:
		_anim_state = ""
		return
	var b: RigidBody3D = ball
	var to_ball: Vector3 = b.global_position - global_position
	to_ball.y = 0.0
	if to_ball.length() > 1.6:
		_anim_state = ""
		return

	var p := clampf(power, 0.12, 1.0)
	_shot_charge = p
	var aim_dir := _get_shot_aim_direction()
	var goal_side := _get_goal_side(aim_dir)
	var goal_x := 52.5 * goal_side
	# Left/right joystick moves the target across the goal mouth; up/down
	# changes trajectory. With no stick input the shot stays central.
	var target_z := 0.0
	var target_y := 1.1
	if _input_vec.length() > 0.08:
		# Joystick X chooses left/right placement relative to the goal;
		# joystick Y chooses low/mid/high trajectory. No input = center.
		target_z = clampf(_input_vec.x * 3.2 * goal_side, -3.2, 3.2)
		target_y = clampf(1.1 - _input_vec.y * 0.85, 0.35, 1.85)
	var target := Vector3(goal_x, target_y, target_z)
	var aim := (target - b.global_position).normalized()
	aim.y = clampf(aim.y + lerpf(0.03, 0.14, p), -0.05, 0.28)
	aim = aim.normalized()
	var shot_speed := lerpf(11.0, 22.0, p)
	var shot_clip := _choose_shot_clip(p)
	_shot_clip_name = shot_clip
	_shot_active = true
	_shot_timer = 0.45
	_anim_state = "SHOT"
	if _anim != null and shot_clip != "":
		var clip := _anim.get_animation(shot_clip)
		clip.loop_mode = Animation.LOOP_NONE
		_anim.play(shot_clip, 0.08)
		_anim.speed_scale = 1.0
		_shot_timer = maxf(0.45, _anim.current_animation_length)

	# Real ball flight takes over; the dribble controller stays out of the way.
	b.freeze = false
	b.sleeping = false
	b.linear_velocity = Vector3.ZERO
	b.angular_velocity = Vector3.ZERO
	b.apply_central_impulse(aim * shot_speed * b.mass)
	var spin_axis := Vector3(-aim.z, 0.0, aim.x).normalized()
	b.apply_torque(spin_axis * lerpf(1.2, 3.0, p))
	if absf(_input_vec.x) > 0.25:
		b.apply_torque(Vector3.UP * (-_input_vec.x * 1.4))
	_shoot_cooldown = 0.80
	print("[SHOOT] ", shot_clip, " power=", p, " goal_x=", goal_x,
			" joystick=", _input_vec)


func _get_shot_aim_direction() -> Vector3:
	var direction := Vector3.ZERO
	if _input_vec.length() > 0.08:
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
		direction = (forward * (-_input_vec.y) +
				right * _input_vec.x).normalized()
	if direction.length() < 0.01 and _model_pivot != null:
		direction = _model_pivot.global_transform.basis.z
		direction.y = 0.0
		if direction.length() > 0.01:
			direction = direction.normalized()
	return direction


func _get_goal_side(aim_dir: Vector3) -> float:
	if _model_pivot != null:
		var face_x := _model_pivot.global_transform.basis.z.x
		if absf(face_x) > 0.20:
			return 1.0 if face_x >= 0.0 else -1.0
	if absf(aim_dir.x) > 0.20:
		return 1.0 if aim_dir.x >= 0.0 else -1.0
	if absf(velocity.x) > 0.20:
		return 1.0 if velocity.x >= 0.0 else -1.0
	return 1.0


func _choose_shot_clip(power: float) -> String:
	var preferred := "Shot_Place"
	if _input_vec.y > 0.30:
		preferred = "Shot_Low"
	elif absf(_input_vec.x) > 0.30:
		preferred = "Shot_Curve_In" if _input_vec.x > 0.0 else "Shot_Curve_Out"
	elif power >= 0.80:
		preferred = "Shot_LongRange"
	elif power >= 0.55:
		preferred = "Shot_Power"
	return _find_shot_clip(preferred)


func _find_shot_clip(preferred: String) -> String:
	if _anim == null:
		return ""
	if _anim.has_animation(preferred):
		return preferred
	for clip_name: String in _anim.get_animation_list():
		if clip_name.to_lower().contains("shot"):
			return clip_name
	return ""


func _dribble_ball(delta: float) -> void:
	# A shot stays in real physics until its animation/cooldown is complete.
	if _shoot_cooldown > 0.0:
		_shoot_cooldown -= delta
	if _shot_active or _shoot_charging or _shoot_cooldown > 0.0:
		return
	# v54 "PES REAL SYSTEM" (how Konami/eFootball actually do it):
	# WHILE DRIBBLING the ball is KINEMATIC - its position is COMPUTED every
	# frame right at the dribbling foot, moving WITH the run cycle. NO spring
	# forces, NO kick impulses, NO oscillation - the ball GLUES under the feet.
	# Physics (the approved v46 feel) takes over ONLY when the ball is lost.
	var ball := get_tree().get_first_node_in_group("ball") as RigidBody3D
	if ball == null:
		return
	var b: RigidBody3D = ball
	var to_ball: Vector3 = b.global_position - global_position
	to_ball.y = 0.0
	var dist: float = to_ball.length()
	var speed: float = Vector2(velocity.x, velocity.z).length()
	# v56 FIX (proven by user's screenshot!): the body (CharacterBody3D)
	# NEVER ROTATES - only the model pivot turns! transform.basis.z was a
	# CONSTANT world axis = the ball was placed behind-right of the player!
	# Real forward: RUNNING = the movement direction (velocity!),
	# STANDING = where the model actually faces (it faces +Z natively).
	var fwd: Vector3 = Vector3(0.0, 0.0, 1.0)
	if speed > 0.35:
		fwd = Vector3(velocity.x, 0.0, velocity.z).normalized()
	elif _model_pivot != null:
		fwd = _model_pivot.global_transform.basis.z
		fwd.y = 0.0
		if fwd.length() > 0.01:
			fwd = fwd.normalized()
	# right-hand vector of the facing direction (correct for ANY direction!)
	var side: Vector3 = Vector3(fwd.z, 0.0, -fwd.x)

	# LOST BALL -> real physics (v46 approved) until we get close again
	if dist > 1.35:
		if b.freeze:
			b.freeze = false
			b.sleeping = false
		return

	# --- THE PES DRIBBLE PATH (computed position, not forces!) ---
	# Foot cycle: alternate left/right in sync with the run animation.
	var foot_sign: float = 1.0
	var bounce: float = 0.0
	if _anim != null and _anim.is_playing() and speed >= 0.35:
		var clip_len: float = _anim.current_animation_length
		if clip_len > 0.01:
			var phase: float = fmod(_anim.current_animation_position, clip_len)
			var step: float = phase / (clip_len * 0.5)  # 0..2 per run cycle
			foot_sign = 1.0 if int(step) % 2 == 0 else -1.0
			# tiny natural roll-bounce inside each step (PES ball "tap" feel)
			var step_frac: float = fmod(step, 1.0)
			bounce = absf(sin(step_frac * PI)) * 0.035  # max 3.5cm hop - rolls, never flies!
	else:
		foot_sign = 1.0  # standing: ball rests at the RIGHT foot

	# Ball position = right under the dribbling foot + small forward lead
	# v57 PES dribble: ball runs CLEARLY IN FRONT of the running player
	# (user: "من اركض تصير الكره امام الرجل او مثل بيس") - PES leads ~0.4-0.6m!
	var lead: float = clampf(0.38 + speed * 0.10, 0.38, 0.72)  # v59: a little MORE forward!
	# v58 CENTERED (user: "ملتصقه قليلا في الرجل بعدها خليها في النص"):
	# NO more glue to the leg - the ball rolls DEAD CENTER in front!
	var side_off: float = 0.0  # dead center - NOT stuck to the leg!
	var target: Vector3 = global_position + fwd * lead + side * side_off
	# v58 standing: ball rests CENTERED in front (not glued to the leg!)
	if speed < 0.35:
		target = global_position + fwd * 0.34  # v59: a little MORE forward (standing too)!

	# Take control of the ball (kinematic while dribbling!)
	if not b.freeze:
		b.freeze = true

	# Smooth crisp follow (fast lerp = PES glue feel, no lag, no overshoot)
	var flat_cur: Vector3 = b.global_position
	flat_cur.y = 0.0
	var flat_tgt: Vector3 = target
	flat_tgt.y = 0.0
	var follow: float = 14.0 if speed >= 0.35 else 6.0
	var new_pos: Vector3 = flat_cur.lerp(flat_tgt, clampf(delta * follow, 0.0, 1.0))
	var moved: float = (new_pos - flat_cur).length()
	# roll the ball visually as it moves (rotation from travel direction)
	if moved > 0.0005:
		var dir: Vector3 = (new_pos - flat_cur).normalized()
		var axis: Vector3 = Vector3(dir.z, 0.0, -dir.x)
		b.global_rotate(axis, moved / 0.14)  # v57 ball radius 0.14 -> true rolling
	b.global_position = Vector3(new_pos.x, 0.14 + bounce, new_pos.z)
	b.linear_velocity = Vector3.ZERO
	b.angular_velocity = Vector3.ZERO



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
		"foot kicks total: (v54 kinematic)",
		"anim state: %s | clip: %s | pos: %.2f/%.2f" % [_anim_state, anim_name, anim_pos, anim_len],
		"shot charge: %.2f | active: %s" % [_shot_charge, str(_shot_active)],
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


func _update_animation(delta: float) -> void:
	# Never let the run state machine overwrite a shot or its wind-up.
	if _shot_active:
		_shot_timer -= delta
		if _shot_timer > 0.0:
			return
		_shot_active = false
		_shot_clip_name = ""
		_anim_state = ""
	if _shoot_charging:
		return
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
