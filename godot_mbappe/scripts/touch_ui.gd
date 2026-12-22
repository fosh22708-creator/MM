extends Control
## Mobile touch UI: virtual joystick (left), SPRINT + CAM buttons (right),
## swipe anywhere else on the right half to orbit the camera.
## On PC the mouse emulates touch (project setting), so it works with a mouse too.

const JOY_RADIUS: float = 130.0
const KNOB_RADIUS: float = 52.0

var _joy_id: int = -1
var _joy_center: Vector2 = Vector2.ZERO
var _joy_vec: Vector2 = Vector2.ZERO

var _drag_id: int = -1
var _drag_last: Vector2 = Vector2.ZERO

var _sprint_id: int = -1
var _cam_id: int = -1

var _sprint_rect: Rect2 = Rect2()
var _cam_rect: Rect2 = Rect2()

var _ui: float = 1.0


func _ready() -> void:
	_update_layout()
	get_viewport().size_changed.connect(_update_layout)


func _update_layout() -> void:
	_ui = clampf(size.y / 720.0, 0.7, 1.6)
	_joy_center = Vector2(size.x * 0.16, size.y - size.y * 0.24)
	var btn := 132.0 * _ui
	_sprint_rect = Rect2(Vector2(size.x - 165.0 * _ui, size.y - 300.0 * _ui), Vector2(btn, btn))
	_cam_rect = Rect2(Vector2(size.x - 165.0 * _ui, size.y - 460.0 * _ui), Vector2(btn, btn))
	queue_redraw()


func _draw() -> void:
	var font := get_theme_default_font()
	# Joystick base + ring.
	draw_circle(_joy_center, JOY_RADIUS * _ui, Color(1.0, 1.0, 1.0, 0.14))
	draw_arc(_joy_center, JOY_RADIUS * _ui, 0.0, TAU, 48, Color(1.0, 1.0, 1.0, 0.45), 3.0)
	# Knob.
	var knob_pos := _joy_center + _joy_vec * (JOY_RADIUS - KNOB_RADIUS) * _ui
	draw_circle(knob_pos, KNOB_RADIUS * _ui, Color(1.0, 1.0, 1.0, 0.38))
	draw_arc(knob_pos, KNOB_RADIUS * _ui, 0.0, TAU, 40, Color(1.0, 1.0, 1.0, 0.7), 2.5)
	# Buttons.
	_draw_button(_sprint_rect, "SPRINT", _sprint_id != -1, font)
	_draw_button(_cam_rect, "CAM", _cam_id != -1, font)


func _draw_button(rect: Rect2, label: String, pressed: bool, font: Font) -> void:
	var alpha := 0.42 if pressed else 0.22
	draw_circle(rect.get_center(), rect.size.x * 0.5, Color(1.0, 1.0, 1.0, alpha))
	draw_arc(rect.get_center(), rect.size.x * 0.5, 0.0, TAU, 48, Color(1.0, 1.0, 1.0, 0.75), 3.0)
	var fs := int(22.0 * _ui)
	var text_size := font.get_string_size(label, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
	draw_string(font, rect.get_center() + Vector2(-text_size.x * 0.5, text_size.y * 0.32), label,
			HORIZONTAL_ALIGNMENT_CENTER, -1, fs, Color(1.0, 1.0, 1.0, 0.92))


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			_touch_press(event.index, event.position)
		else:
			_touch_release(event.index, event.position)
	elif event is InputEventScreenDrag:
		_touch_drag(event.index, event.position)


func _touch_press(index: int, pos: Vector2) -> void:
	if pos.x < size.x * 0.5:
		if _joy_id == -1:
			_joy_id = index
			_joy_center = pos
			_joy_vec = Vector2.ZERO
			queue_redraw()
		return
	if _sprint_rect.has_point(pos):
		_sprint_id = index
		Input.action_press("sprint")
	elif _cam_rect.has_point(pos):
		_cam_id = index
	elif _drag_id == -1:
		_drag_id = index
		_drag_last = pos
	queue_redraw()


func _touch_release(index: int, _pos: Vector2) -> void:
	if index == _joy_id:
		_joy_id = -1
		_joy_vec = Vector2.ZERO
		_set_move_actions(Vector2.ZERO)
	elif index == _sprint_id:
		_sprint_id = -1
		Input.action_release("sprint")
	elif index == _cam_id:
		_cam_id = -1
		var cam_rig := get_tree().get_first_node_in_group("camera_rig")
		if cam_rig != null:
			cam_rig.zoom_toggle()
	elif index == _drag_id:
		_drag_id = -1
	queue_redraw()


func _touch_drag(index: int, pos: Vector2) -> void:
	if index == _joy_id:
		_joy_vec = ((pos - _joy_center) / (JOY_RADIUS * _ui)).limit_length(1.0)
		_set_move_actions(_joy_vec)
		queue_redraw()
	elif index == _drag_id:
		var cam_rig := get_tree().get_first_node_in_group("camera_rig")
		if cam_rig != null:
			cam_rig.orbit(pos.x - _drag_last.x, pos.y - _drag_last.y)
		_drag_last = pos


func _set_move_actions(v: Vector2) -> void:
	_set_action("move_right", v.x)
	_set_action("move_left", -v.x)
	_set_action("move_back", v.y)
	_set_action("move_forward", -v.y)


func _set_action(action: String, strength: float) -> void:
	if strength > 0.05:
		Input.action_press(action, clampf(strength, 0.0, 1.0))
	else:
		Input.action_release(action)
