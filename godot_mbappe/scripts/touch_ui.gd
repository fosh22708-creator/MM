extends Control
## PES/Konami-style touch UI: fixed joystick on the left and PES buttons on
## the right. Analog speed: light push = jog, full push = sprint.
## Shoot is hold-to-charge; release to kick. Dash remains bottom-right.

const JOY_RADIUS: float = 135.0
const KNOB_RADIUS: float = 62.0
const DEAD_ZONE: float = 0.08
const VERSION_BADGE := "PES v64 - Matching Buttons"
const SPRINT_RADIUS: float = 92.0
const SHOT_CHARGE_SEC: float = 1.15
const SHOOT_RADIUS: float = 76.0
const SHOOT_X_RATIO: float = 0.884
const SHOOT_Y_RATIO: float = 0.528
const MIN_SHOT_POWER: float = 0.16

var _joy_id: int = -1
var _joy_vec: Vector2 = Vector2.ZERO
var _joy_center: Vector2 = Vector2.ZERO
var _swipe_id: int = -1
var _sprint_id: int = -1
var _sprint_pressed: bool = false
var _snap_msg: String = ""  # v55: snapshot status message
var _shoot_rect: Rect2 = Rect2()
var _shoot_pressed: bool = false
var _shoot_id: int = -1
var _shoot_power: float = 0.0
var _shoot_center: Vector2 = Vector2.ZERO
var _shoot_radius: float = SHOOT_RADIUS
var _tex_shoot: Texture2D
var _tex_shoot_label: Texture2D
var _snap_timer: float = 0.0  # v55: message timer
var _sprint_rect: Rect2 = Rect2()
var _tex_sprint: Texture2D
var _tex_sprint_label: Texture2D

var _ui: float = 1.0
var _tex_base: Texture2D
var _tex_knob: Texture2D


func _ready() -> void:
	_tex_base = _load_png("res://textures/joy_base.png")
	_tex_knob = _load_png("res://textures/joy_knob.png")
	_tex_sprint = _load_png("res://ui/sprint_button.png")
	_tex_shoot = _load_png("res://ui/shoot_button.png")
	_tex_shoot_label = _load_png("res://ui/shoot_label.png")
	_tex_sprint_label = _load_png("res://ui/sprint_label.png")
	_update_layout()
	get_viewport().size_changed.connect(_update_layout)


func _process(delta: float) -> void:
	# The power gauge charges only while the Shoot finger is held.
	if _snap_timer > 0.0:
		_snap_timer = maxf(0.0, _snap_timer - delta)
	if _shoot_pressed and _shoot_id >= 0:
		_shoot_power = minf(1.0, _shoot_power + delta / SHOT_CHARGE_SEC)
		if _shoot_power >= 1.0:
			_finish_shoot()
	queue_redraw()


func _load_sprint_tex() -> void:
	# Reload both button textures live (AI Link payloads use this).
	_tex_sprint = _load_png("res://ui/sprint_button.png")
	_tex_shoot = _load_png("res://ui/shoot_button.png")
	_tex_shoot_label = _load_png("res://ui/shoot_label.png")
	_tex_sprint_label = _load_png("res://ui/sprint_label.png")
	queue_redraw()


func set_textures(base: Texture2D, knob: Texture2D) -> void:
	_tex_base = base
	_tex_knob = knob
	queue_redraw()


func _load_png(path: String) -> Texture2D:
	# Read the current PNG first so a live update cannot reuse a stale import.
	var img := Image.new()
	if img.load(ProjectSettings.globalize_path(path)) == OK:
		return ImageTexture.create_from_image(img)
	# Exported projects can use the imported resource instead of a loose file.
	var loaded := ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE)
	if loaded is Texture2D:
		return loaded
	return null


func _draw_centered_label(tex: Texture2D, center: Vector2, width: float) -> void:
	if tex == null:
		return
	var tex_size := tex.get_size()
	if tex_size.x <= 0.0:
		return
	var scale := width / tex_size.x
	var draw_size := tex_size * scale
	draw_texture_rect(tex, Rect2(center - draw_size * 0.5, draw_size), false,
			Color(1.0, 1.0, 1.0, 0.98))


func _take_snapshot() -> void:
	# v55 "EYES" (solution for "you cannot see"): ONE TAP saves a real
	# screenshot + a full state report - send both in chat and I SEE the game!
	var dir: String = ProjectSettings.globalize_path("res://")
	var img_path: String = dir + "shot.png"
	var txt_path: String = dir + "shot.txt"
	var img: Image = get_viewport().get_texture().get_image()
	var ok_png: bool = false
	if img != null:
		ok_png = img.save_png(img_path) == OK
	var pl: Node = get_tree().get_first_node_in_group("player")
	if pl != null and pl.has_method("write_diag_report"):
		pl.call("write_diag_report")
	# v56 FIX: the report was written as diag.txt - ALSO copy it to shot.txt
	# (user: "ما انتج txt" - he expected shot.txt next to shot.png!)
	var src_txt: String = dir + "diag.txt"
	if FileAccess.file_exists(src_txt):
		var rf := FileAccess.open(src_txt, FileAccess.READ)
		var txt := rf.get_as_text() if rf != null else ""
		if rf != null:
			rf.close()
		var wf := FileAccess.open(txt_path, FileAccess.WRITE)
		if wf != null:
			wf.store_string(txt)
			wf.close()
	var msg: String = "SAVED: " + img_path + " + shot.txt - send both in chat!"
	if not ok_png:
		msg = "PNG failed - shot.txt saved: " + txt_path
	_snap_msg = msg
	_snap_timer = 12.0
	print("[AI Link] SNAPSHOT: " + msg)


func _update_layout() -> void:
	_ui = clampf(size.y / 720.0, 0.75, 1.7)
	# Fixed base near the bottom-left corner (PES position).
	_joy_center = Vector2(175.0 * _ui, size.y - 175.0 * _ui)
	# Dash stays bottom-right, matching the reference layout.
	var sr: float = SPRINT_RADIUS * _ui
	var dash_center := Vector2(size.x * SHOOT_X_RATIO, size.y * 0.806)
	_sprint_rect = Rect2(dash_center - Vector2(sr, sr), Vector2(sr, sr) * 2.0)
	# Shoot is the upper-right PES button, above Dash and clear of it.
	_shoot_radius = SHOOT_RADIUS * _ui
	_shoot_center = Vector2(size.x * SHOOT_X_RATIO, size.y * SHOOT_Y_RATIO)
	_shoot_rect = Rect2(_shoot_center - Vector2(_shoot_radius, _shoot_radius),
			Vector2(_shoot_radius, _shoot_radius) * 2.0)
	queue_redraw()


func _draw() -> void:
	if _shoot_rect.size == Vector2.ZERO or _sprint_rect.size == Vector2.ZERO:
		_update_layout()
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
	# --- انطلاق (sprint/Dash) button - PES Dash position ---
	var sp_center: Vector2 = _sprint_rect.get_center()
	var sp_r: float = SPRINT_RADIUS * _ui
	var sp_scale: float = 0.90 if _sprint_pressed else 1.0
	if _tex_sprint != null:
		var sr2: float = sp_r * sp_scale
		draw_texture_rect(_tex_sprint,
				Rect2(sp_center - Vector2(sr2, sr2), Vector2(sr2, sr2) * 2.0),
				false, Color(1.0, 1.0, 1.0, 0.90 if _sprint_pressed else 0.98))
	else:
		draw_circle(sp_center, sp_r * sp_scale, Color(0.35, 0.35, 0.35, 0.96))
		draw_arc(sp_center, sp_r * sp_scale, 0.0, TAU, 64,
				Color(0.49, 0.49, 0.49, 0.95), 3.0)
	# Draw the Arabic label exactly once, even when the button texture exists.
	if _tex_sprint_label != null:
		_draw_centered_label(_tex_sprint_label, sp_center,
				minf(128.0 * _ui * sp_scale, sp_r * sp_scale * 1.65))
	else:
		draw_string(font, sp_center + Vector2(-sp_r, 8.0), "انطلاق",
				HORIZONTAL_ALIGNMENT_CENTER, sp_r * 2.0, int(30.0 * _ui),
				Color(1.0, 1.0, 1.0, 0.98))
	if _sprint_pressed:
		draw_arc(sp_center, sp_r * sp_scale + 6.0, 0.0, TAU, 64,
				Color(1.0, 1.0, 1.0, 0.35), 2.0)
	# Matching gray Shoot button; its Arabic label is drawn once on top.
	var sh_scale: float = 0.94 if _shoot_pressed else 1.0
	var sh_r: float = _shoot_radius * sh_scale
	if _tex_shoot != null:
		draw_texture_rect(_tex_shoot,
				Rect2(_shoot_center - Vector2(sh_r, sh_r),
						Vector2(sh_r, sh_r) * 2.0),
				false, Color(1.0, 1.0, 1.0, 0.90 if _shoot_pressed else 0.98))
	else:
		draw_circle(_shoot_center, sh_r, Color(0.35, 0.35, 0.35, 0.96))
		draw_arc(_shoot_center, sh_r, 0.0, TAU, 64,
				Color(0.49, 0.49, 0.49, 0.95), 3.0)
	if _tex_shoot_label != null:
		_draw_centered_label(_tex_shoot_label, _shoot_center,
				minf(128.0 * _ui * sh_scale, sh_r * 1.65))
	else:
		draw_string(font, _shoot_center + Vector2(-sh_r, 10.0), "التسديد",
				HORIZONTAL_ALIGNMENT_CENTER, sh_r * 2.0, int(26.0 * _ui),
				Color(1.0, 1.0, 1.0, 1.0))
	if _shoot_pressed:
		var gauge_color := Color(1.0, 0.85, 0.25, 1.0).lerp(
				Color(1.0, 0.25, 0.12, 1.0), _shoot_power)
		draw_arc(_shoot_center, _shoot_radius + 9.0, -PI * 0.5,
				-PI * 0.5 + TAU * _shoot_power, 64, gauge_color, 5.0, true)
		draw_string(font,
				_shoot_center + Vector2(-_shoot_radius, -_shoot_radius - 12.0),
				"%d%%" % int(round(_shoot_power * 100.0)),
				HORIZONTAL_ALIGNMENT_CENTER, _shoot_radius * 2.0,
				int(18.0 * _ui), gauge_color)

	# v55 "EYES": snapshot button (top-right) - ONE TAP = screenshot + report!
	var snap_center: Vector2 = Vector2(size.x - 78.0, 78.0)
	var snap_r: float = 46.0 * _ui
	draw_circle(snap_center, snap_r, Color(0.1, 0.12, 0.16, 0.72))
	draw_arc(snap_center, snap_r, 0.0, TAU, 48, Color(1.0, 1.0, 1.0, 0.85), 2.5)
	draw_string(font, snap_center + Vector2(-snap_r, 10.0), "SHOT",
			HORIZONTAL_ALIGNMENT_CENTER, snap_r * 2.0, int(22.0 * _ui),
			Color(1.0, 1.0, 1.0, 0.95))
	# snapshot status message (shows the exact file paths!)
	if _snap_timer > 0.0 and _snap_msg != "":
		draw_string(font, Vector2(18.0, size.y - 40.0), _snap_msg,
				HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(0.5, 1.0, 0.6, 0.98))


func _finish_shoot() -> void:
	if not _shoot_pressed:
		return
	var power := maxf(_shoot_power, MIN_SHOT_POWER)
	_shoot_pressed = false
	_shoot_id = -1
	_shoot_power = 0.0
	var pl: Node = get_tree().get_first_node_in_group("player")
	if pl != null and pl.has_method("release_shot"):
		pl.call("release_shot", power)
	queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			# Hold Shoot to charge; release in _finish_shoot() to kick.
			if _shoot_rect.has_point(event.position) and _shoot_id == -1:
				_shoot_id = event.index
				_shoot_pressed = true
				_shoot_power = 0.0
				var pl_sh: Node = get_tree().get_first_node_in_group("player")
				if pl_sh != null and pl_sh.has_method("begin_shot"):
					pl_sh.call("begin_shot")
				queue_redraw()
			# v55: SHOT button (top-right) = screenshot + full state report!
			var snap_c: Vector2 = Vector2(size.x - 78.0, 78.0)
			if event.position.distance_to(snap_c) < 60.0:
				_take_snapshot()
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
			elif _shoot_id != event.index:
				# RIGHT half: drag = CAMERA/screen rotation ONLY.
				# A Shoot finger must never also rotate the camera.
				if _swipe_id == -1:
					_swipe_id = event.index
		else:
			if event.index == _shoot_id:
				_finish_shoot()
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
