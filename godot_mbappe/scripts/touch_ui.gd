extends Control
## PES/Konami-style touch UI: ONE fixed joystick zone on the left side.
## No buttons. Analog speed: light push = jog, full push = sprint.
## Touching anywhere on the left half controls the stick (PES behaviour).
## The mouse emulates touch on PC (project setting).

const JOY_RADIUS: float = 135.0
const KNOB_RADIUS: float = 56.0
const DEAD_ZONE: float = 0.08
const VERSION_BADGE := "PES v9 - AI Link live"

var _joy_id: int = -1
var _joy_vec: Vector2 = Vector2.ZERO
var _joy_center: Vector2 = Vector2.ZERO

var _ui: float = 1.0


func _ready() -> void:
	_update_layout()
	get_viewport().size_changed.connect(_update_layout)


func _update_layout() -> void:
	_ui = clampf(size.y / 720.0, 0.75, 1.7)
	# Fixed base near the bottom-left corner (PES position).
	_joy_center = Vector2(175.0 * _ui, size.y - 175.0 * _ui)
	queue_redraw()


func _draw() -> void:
	var font := get_theme_default_font()
	draw_string(font, Vector2(18.0, 34.0), VERSION_BADGE, HORIZONTAL_ALIGNMENT_LEFT, -1, 22,
			Color(1.0, 1.0, 1.0, 0.85))
	# Fixed base ring (PES style).
	draw_circle(_joy_center, JOY_RADIUS * _ui, Color(0.05, 0.05, 0.08, 0.32))
	draw_arc(_joy_center, JOY_RADIUS * _ui, 0.0, TAU, 56, Color(1.0, 1.0, 1.0, 0.5), 4.0)
	# Knob.
	var knob_pos := _joy_center + _joy_vec * (JOY_RADIUS - KNOB_RADIUS) * _ui
	draw_circle(knob_pos, KNOB_RADIUS * _ui, Color(1.0, 1.0, 1.0, 0.42))
	draw_arc(knob_pos, KNOB_RADIUS * _ui, 0.0, TAU, 44, Color(1.0, 1.0, 1.0, 0.85), 3.0)


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			if _joy_id == -1 and event.position.x < size.x * 0.5:
				_joy_id = event.index
				_update_joy(event.position)
		elif event.index == _joy_id:
			_joy_id = -1
			_joy_vec = Vector2.ZERO
			_set_move_actions(Vector2.ZERO)
			queue_redraw()
	elif event is InputEventScreenDrag and event.index == _joy_id:
		_update_joy(event.position)


func _update_joy(pos: Vector2) -> void:
	_joy_vec = ((pos - _joy_center) / (JOY_RADIUS * _ui)).limit_length(1.0)
	_set_move_actions(_joy_vec)
	queue_redraw()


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
