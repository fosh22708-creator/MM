extends Control
## PES/Konami-style touch UI: ONE fixed joystick zone on the left side.
## No buttons. Analog speed: light push = jog, full push = sprint.
## FLOATING joystick: touch anywhere (left OR right) - the base spawns under
## your thumb. Full-screen control, perfect for right-handed play.

const JOY_RADIUS: float = 135.0
const KNOB_RADIUS: float = 62.0
const DEAD_ZONE: float = 0.08
const VERSION_BADGE := "PES v53 - Freeze Free MCP"
const SPRINT_RADIUS: float = 92.0

var diag_line: String = ""
var dbg_player: Node3D = null
var _diag_path: String = ""  # cached ONCE (was computed every frame - FREEZE!)
var _redraw_acc: float = 0.0  # v51: throttled redraw (was every frame!)
var _ref_timer: float = 0.0  # v53: cached refs refresh timer
var _cam_ref: Camera3D = null  # v53: cached camera (NO lookups in _draw!)
var _ball_ref: RigidBody3D = null  # v53: cached ball
var _frame_ms: float = 0.0  # v53: frame cost shown in the MCP line
var _mcp_on: bool = false  # v52: MCP OFF - clean game! Triple-tap badge brings it back.
var _badge_taps: int = 0
var _badge_tap_t: float = 0.0
var _joy_id: int = -1
var _joy_vec: Vector2 = Vector2.ZERO
var _joy_center: Vector2 = Vector2.ZERO
var _swipe_id: int = -1
var _sprint_id: int = -1
var _sprint_pressed: bool = false
var _sprint_rect: Rect2 = Rect2()
var _tex_sprint: Texture2D

var _ui: float = 1.0
var _tex_base: Texture2D
var _tex_knob: Texture2D


func _ready() -> void:
	_tex_base = _load_png("res://textures/joy_base.png")
	_tex_knob = _load_png("res://textures/joy_knob.png")
	_tex_sprint = _load_png("res://ui/sprint_button.png")
	_diag_path = ProjectSettings.globalize_path("res://diag.txt")  # cache once!
	_update_layout()
	get_viewport().size_changed.connect(_update_layout)


func _process(delta: float) -> void:
	# v51 LIGHT: redraw at ~15Hz instead of every frame (the MCP debug made
	# per-frame redraws heavy = the freeze the user reported).
	# v53: cache refs at 1Hz (group lookups inside _draw were part of the load)
	_ref_timer += delta
	if _ref_timer > 1.0:
		_ref_timer = 0.0
		_cam_ref = get_tree().get_first_node_in_group("game_camera") as Camera3D
		_ball_ref = get_tree().get_first_node_in_group("ball") as RigidBody3D
		if dbg_player == null or not is_instance_valid(dbg_player):
			dbg_player = get_tree().get_first_node_in_group("player")
	# v53 LIGHT: redraw at 5Hz while MCP is on (15Hz still froze the phone!)
	_redraw_acc += delta
	var interval: float = 0.2 if _mcp_on else 0.1
	if _redraw_acc >= interval:
		_redraw_acc = 0.0
		_frame_ms = delta * 1000.0
		queue_redraw()
	# v51: triple-tap timer for the MCP overlay kill switch.
	if _badge_taps > 0:
		_badge_tap_t += delta
		if _badge_tap_t > 0.6:
			_badge_taps = 0
			_badge_tap_t = 0.0


func _load_sprint_tex() -> void:
	# Reload the sprint button texture live (AI Link payloads use this).
	_tex_sprint = _load_png("res://ui/sprint_button.png")
	queue_redraw()


func set_textures(base: Texture2D, knob: Texture2D) -> void:
	_tex_base = base
	_tex_knob = knob
	queue_redraw()


func _load_png(path: String) -> Texture2D:
	var img := Image.new()
	if img.load(ProjectSettings.globalize_path(path)) != OK:
		return null
	return ImageTexture.create_from_image(img)


func _update_layout() -> void:
	_ui = clampf(size.y / 720.0, 0.75, 1.7)
	# Fixed base near the bottom-left corner (PES position).
	_joy_center = Vector2(175.0 * _ui, size.y - 175.0 * _ui)
	# The ONE button: انطلاق (sprint) - bottom-right, the exact PES Dash position.
	var sr: float = SPRINT_RADIUS * _ui
	_sprint_rect = Rect2(Vector2(size.x - sr * 2.0 - 60.0 * _ui,
			size.y - sr * 2.0 - 60.0 * _ui), Vector2(sr, sr) * 2.0)
	queue_redraw()


func _draw() -> void:
	var font := get_theme_default_font()
	draw_string(font, Vector2(18.0, 34.0), VERSION_BADGE, HORIZONTAL_ALIGNMENT_LEFT, -1, 22,
			Color(1.0, 1.0, 1.0, 0.85))
	# Live FPS counter (top-right) - proves the bridge + shows real performance.
	var fps: int = Engine.get_frames_per_second()
	var fps_color := Color(0.5, 1.0, 0.5, 0.95) if fps >= 50 else (
			Color(1.0, 0.9, 0.4, 0.95) if fps >= 30 else Color(1.0, 0.4, 0.4, 0.95))
	draw_string(font, Vector2(size.x - 190.0, 34.0), "FPS: %d" % fps,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 22, fps_color)
	var r := JOY_RADIUS * _ui
	var k := KNOB_RADIUS * _ui
	var knob_pos := _joy_center + _joy_vec * (r - k)
	# --- AI-generated PES-style joystick textures (with fallback) ---
	if _tex_base != null:
		draw_texture_rect(_tex_base,
				Rect2(_joy_center - Vector2(r, r), Vector2(r, r) * 2.0),
				false, Color(1.0, 1.0, 1.0, 0.85))
	else:
		draw_circle(_joy_center, r, Color(0.05, 0.06, 0.09, 0.30))
		draw_arc(_joy_center, r, 0.0, TAU, 72, Color(1.0, 1.0, 1.0, 0.38), 3.0)
		draw_arc(_joy_center, r * 0.62, 0.0, TAU, 64, Color(1.0, 1.0, 1.0, 0.14), 2.0)
	if _tex_knob != null:
		draw_texture_rect(_tex_knob,
				Rect2(knob_pos - Vector2(k, k), Vector2(k, k) * 2.0),
				false, Color(1.0, 1.0, 1.0, 0.62))
	else:
		draw_circle(knob_pos, k, Color(1.0, 1.0, 1.0, 0.50))
		draw_arc(knob_pos, k, 0.0, TAU, 56, Color(1.0, 1.0, 1.0, 0.95), 2.5)
	# --- انطلاق (sprint) button - the ONLY button, PES Dash position ---
	var sp_center: Vector2 = _sprint_rect.get_center()
	var sp_r: float = SPRINT_RADIUS * _ui
	var sp_scale: float = 0.90 if _sprint_pressed else 1.0
	if _tex_sprint != null:
		var sr2: float = sp_r * sp_scale
		draw_texture_rect(_tex_sprint,
				Rect2(sp_center - Vector2(sr2, sr2), Vector2(sr2, sr2) * 2.0),
				false, Color(1.0, 1.0, 1.0, 0.97 if _sprint_pressed else 0.90))
	else:
		draw_circle(sp_center, sp_r * sp_scale, Color(0.22, 0.24, 0.27, 0.85))
		draw_arc(sp_center, sp_r * sp_scale, 0.0, TAU, 64, Color(0.85, 0.87, 0.9, 0.9), 3.0)
	# The word انطلاق is ALWAYS drawn (even if the image is missing).
	draw_string(font, sp_center + Vector2(-sp_r, 8.0), "انطلاق",
			HORIZONTAL_ALIGNMENT_CENTER, sp_r * 2.0, int(30.0 * _ui),
			Color(1.0, 1.0, 1.0, 0.98))
	if _sprint_pressed:
		draw_arc(sp_center, sp_r * sp_scale + 6.0, 0.0, TAU, 64,
				Color(1.0, 1.0, 1.0, 0.35), 2.0)
	# On-screen diagnostics (top-left) - tells us what landed on the phone.
	if diag_line != "":
		draw_string(font, Vector2(18.0, 66.0), diag_line,
				HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(1.0, 0.9, 0.4, 0.95))
	_draw_mcp_debug(font)


func _draw_mcp_debug(font: Font) -> void:
	# v49 "MCP screen": VISUAL physics debug drawn right on the game screen.
	# GREEN ring = where the ball SHOULD be (the dribble target).
	# BLUE line = the ball's real velocity. RED ring = the ball itself.
	# YELLOW ring flash = the moment a foot kicked the ball.
	if not _mcp_on:
		draw_string(font, Vector2(18.0, 96.0), "MCP: OFF (triple-tap badge)",
				HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1.0, 0.7, 0.4, 0.9))
		return
	# v53: use CACHED refs only - zero lookups in _draw (the freeze fix!)
	if dbg_player == null or not is_instance_valid(dbg_player):
		return
	var cam: Camera3D = _cam_ref
	if cam == null or not is_instance_valid(cam):
		return
	var ball: RigidBody3D = _ball_ref
	if ball != null and not is_instance_valid(ball):
		ball = null
	var pl: Node3D = dbg_player
	# live numbers panel (top-left)
	var lines: String = ""
	var speed: float = 0.0
	var ball_speed: float = 0.0
	var bdist: float = -1.0
	var kicks: int = 0
	var target: Vector3 = pl.global_position
	if pl.get("_debug_target") != null:
		target = pl.get("_debug_target")
	if pl.get("_kick_count") != null:
		kicks = pl.get("_kick_count")
	if ball != null:
		ball_speed = ball.linear_velocity.length()
		var d: Vector3 = ball.global_position - pl.global_position
		d.y = 0.0
		bdist = d.length()
	if pl is CharacterBody3D:
		var cb: CharacterBody3D = pl
		speed = Vector2(cb.velocity.x, cb.velocity.z).length()
	lines = "MCP | run:%.1f ballv:%.1f dist:%.2f kicks:%d ms:%.0f" % [speed, ball_speed, bdist, kicks, _frame_ms]
	draw_string(font, Vector2(18.0, 96.0), lines, HORIZONTAL_ALIGNMENT_LEFT, -1, 18,
			Color(0.4, 1.0, 0.9, 0.95))
	# Show the FULL diag.txt path on screen (cached once - cheap!)
	draw_string(font, Vector2(18.0, 122.0), "diag: " + _diag_path,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.8, 0.95, 1.0, 0.9))
	if ball != null:
		var bpos: Vector3 = ball.global_position
		var bscr: Vector2 = cam.unproject_position(bpos)
		if not cam.is_position_behind(bpos):
			# RED ring = where the ball ACTUALLY is
			draw_arc(bscr, 26.0, 0.0, TAU, 32, Color(1.0, 0.3, 0.3, 0.9), 3.0)
			# BLUE line = real velocity direction/length (x0.35s preview)
			var vel: Vector3 = ball.linear_velocity * 0.35
			var vscr: Vector2 = cam.unproject_position(bpos + vel)
			draw_line(bscr, vscr, Color(0.4, 0.6, 1.0, 0.95), 3.0)
	# GREEN ring = where the ball SHOULD be (dribble target)
	if not cam.is_position_behind(target):
		var tscr: Vector2 = cam.unproject_position(target)
		draw_arc(tscr, 20.0, 0.0, TAU, 32, Color(0.3, 1.0, 0.4, 0.9), 3.0)
		draw_line(tscr - Vector2(8, 0), tscr + Vector2(8, 0), Color(0.3, 1.0, 0.4, 0.9), 2.0)
		draw_line(tscr - Vector2(0, 8), tscr + Vector2(0, 8), Color(0.3, 1.0, 0.4, 0.9), 2.0)
	# YELLOW flash = the moment a foot kicked the ball
	if pl.get("_debug_kick_flash") != null and pl.get("_debug_kick_flash") > 0.0:
		var kspot: Vector3 = pl.get("_debug_kick_spot")
		if not cam.is_position_behind(kspot):
			var kscr: Vector2 = cam.unproject_position(kspot)
			var f: float = pl.debug_kick_flash / 0.18
			draw_arc(kscr, 34.0 * f + 10.0, 0.0, TAU, 32, Color(1.0, 0.9, 0.2, f), 4.0)


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			# v51: triple-tap the version badge (top-left) = MCP overlay ON/OFF
			if event.position.y < 44.0 and event.position.x < 420.0:
				_badge_taps += 1
				_badge_tap_t = 0.0
				if _badge_taps >= 3:
					_badge_taps = 0
					_mcp_on = not _mcp_on
					queue_redraw()
			elif _sprint_rect.has_point(event.position) and _sprint_id == -1:
				# The انطلاق button takes priority - HOLD = MAXIMUM speed!
				_sprint_id = event.index
				_sprint_pressed = true
				_set_sprint(true)
				queue_redraw()
			elif event.position.x < size.x * 0.5:
				# LEFT half: FIXED PES joystick (player movement).
				if _joy_id == -1:
					_joy_id = event.index
					_update_joy(event.position)
			else:
				# RIGHT half: drag = CAMERA/screen rotation ONLY
				# (the player does NOT move - it is a look pad).
				if _swipe_id == -1:
					_swipe_id = event.index
		else:
			if event.index == _sprint_id:
				_sprint_id = -1
				_sprint_pressed = false
				_set_sprint(false)
				queue_redraw()
			elif event.index == _joy_id:
				_joy_id = -1
				_joy_vec = Vector2.ZERO
				_set_move_actions(Vector2.ZERO)
				queue_redraw()
			elif event.index == _swipe_id:
				_swipe_id = -1
	elif event is InputEventScreenDrag:
		if event.index == _joy_id:
			_update_joy(event.position)
		elif event.index == _swipe_id:
			# Rotate the camera around the player (screen stays yours).
			var rig := get_tree().get_first_node_in_group("camera_rig")
			if rig != null:
				rig.orbit_yaw -= event.relative.x * 0.006
				rig.camera_pitch = clampf(rig.camera_pitch - event.relative.y * 0.004,
						-0.9, 0.2)


func _update_joy(pos: Vector2) -> void:
	_joy_vec = ((pos - _joy_center) / (JOY_RADIUS * _ui)).limit_length(1.0)
	_set_move_actions(_joy_vec)
	queue_redraw()


func _set_sprint(on: bool) -> void:
	var pl := get_tree().get_first_node_in_group("player")
	if pl != null:
		pl.set("_sprint_held", on)


func _set_move_actions(v: Vector2) -> void:
	if v.length() < DEAD_ZONE:
		v = Vector2.ZERO
	_set_action("move_right", v.x)
	_set_action("move_left", -v.x)
	_set_action("move_back", v.y)
	_set_action("move_forward", -v.y)


func _set_action(action: String, strength: float) -> void:
	if strength > 0.03:
		Input.action_press(action, clampf(strength, 0.0, 1.0))
	else:
		Input.action_release(action)
