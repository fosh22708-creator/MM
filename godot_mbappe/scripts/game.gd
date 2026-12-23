extends Node3D
## Bootstrap: registers PC keyboard bindings (the game itself is touch-first),
## sets the sun, and runs a smoke test when launched with `-- --smoke`.


func _ready() -> void:
	_register_pc_keys()
	var sun := get_node_or_null("Sun") as DirectionalLight3D
	if sun != null:
		sun.rotation_degrees = Vector3(-48.0, 32.0, 0.0)
		sun.light_energy = 1.25
		sun.shadow_enabled = true
	print("[MbappeRunner] Ready. PES-style: fixed joystick bottom-left, analog speed, chase camera.")
	if "--smoke" in OS.get_cmdline_user_args():
		_run_smoke_test()


func _register_pc_keys() -> void:
	_bind_key("move_forward", KEY_W)
	_bind_key("move_forward", KEY_UP)
	_bind_key("move_back", KEY_S)
	_bind_key("move_back", KEY_DOWN)
	_bind_key("move_left", KEY_A)
	_bind_key("move_left", KEY_LEFT)
	_bind_key("move_right", KEY_D)
	_bind_key("move_right", KEY_RIGHT)
	_bind_key("sprint", KEY_SHIFT)
	_bind_key("cam_toggle", KEY_C)


func _bind_key(action: String, keycode: Key) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = keycode
	InputMap.action_add_event(action, ev)


func _run_smoke_test() -> void:
	# Headless/CI sanity: press forward, verify the player moves and the clip plays.
	await get_tree().create_timer(0.4).timeout
	var player := get_tree().get_first_node_in_group("player")
	if player == null:
		print("[SMOKE] FAIL: no player node")
		get_tree().quit(1)
		return
	var start: Vector3 = player.global_position
	Input.action_press("move_forward", 1.0)
	await get_tree().create_timer(2.0).timeout
	var moved: float = player.global_position.distance_to(start)
	print("[SMOKE] moved %.2f m in 2s (expect > 2) | vel=%s | on_floor=%s" % [
			moved, str(player.velocity), str(player.is_on_floor())])
	var cam := get_tree().get_first_node_in_group("game_camera")
	if cam is Node3D:
		var dist: float = cam.global_position.distance_to(player.global_position)
		var h: float = cam.global_position.y - player.global_position.y
		var look: Vector3 = -cam.global_transform.basis.z
		var chest: Vector3 = player.global_position + Vector3(0, 1.35, 0)
		var aim_deg: float = rad_to_deg(look.angle_to(chest - cam.global_position))
		print("[SMOKE] cam dist=%.2f h=%.2f aim-off=%.1f deg (expect <10)" % [dist, h, aim_deg])
	var anim := player.get_node_or_null("ModelPivot")
	if anim != null and player.has_method("_find_anim_player"):
		var ap: AnimationPlayer = player._find_anim_player(anim)
		if ap != null:
			print("[SMOKE] anim playing: %s speed_scale %.2f" % [ap.current_animation, ap.speed_scale])
	Input.action_release("move_forward")
	if moved > 2.0:
		print("[SMOKE] PASS")
		get_tree().quit(0)
	else:
		print("[SMOKE] FAIL: player did not move")
		get_tree().quit(1)
