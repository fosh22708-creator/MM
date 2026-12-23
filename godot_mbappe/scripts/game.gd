extends Node3D
## Bootstrap: registers PC keyboard bindings (the game itself is touch-first),
## sets stadium lighting/graphics, hides the crowd for performance,
## and runs a smoke test when launched with `-- --smoke`.


func _ready() -> void:
	_register_pc_keys()
	setup_visuals()
	print("[MbappeRunner] Ready. Stadium edition: fixed joystick, screen-drag camera, day stadium.")
	if "--smoke" in OS.get_cmdline_user_args():
		_run_smoke_test()


func setup_visuals() -> void:
	_hide_audience()
	_light_up()


func _hide_audience() -> void:
	# The crowd meshes are heavy on phones - hide them (stands stay).
	var stadium := get_node_or_null("Stadium")
	if stadium == null:
		return
	var hidden: int = 0
	for child: Node in stadium.find_children("st029_audi*", "Node3D", true, false):
		var n3: Node3D = child as Node3D
		if n3 != null:
			n3.visible = false
			hidden += 1
	print("[Visuals] audience hidden: %d meshes (performance!)" % hidden)


func _light_up() -> void:
	# Sun: stronger, warmer, soft shadows.
	var sun := get_node_or_null("Sun") as DirectionalLight3D
	if sun != null:
		sun.rotation_degrees = Vector3(-42.0, 38.0, 0.0)
		sun.light_energy = 2.2  # FULL BRIGHT - no darkness anywhere
		sun.light_color = Color(1.0, 0.97, 0.9)
		sun.shadow_enabled = true
		sun.shadow_blur = 2.0
	# Environment graphics: ACES tone mapping + glow/bloom + cool fill light.
	var we := get_node_or_null("WorldEnvironment") as WorldEnvironment
	if we != null and we.environment != null:
		var env: Environment = we.environment
		env.tonemap_mode = Environment.TONE_MAPPER_ACES
		env.tonemap_exposure = 1.35  # vivid
		env.glow_enabled = true
		env.glow_intensity = 1.0
		env.glow_bloom = 0.08
		env.ambient_light_energy = 1.4  # bright everywhere, no dark corners
		env.ambient_light_color = Color(0.75, 0.82, 0.95)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	# Four stadium floodlights (no shadows = cheap on mobile).
	# Always UPDATE existing ones too (live commands may re-run).
	var corners: Array = [
		Vector3(-48.0, 36.0, -40.0),
		Vector3(48.0, 36.0, -40.0),
		Vector3(-48.0, 36.0, 40.0),
		Vector3(48.0, 36.0, 40.0),
	]
	var fl := get_node_or_null("Floodlights")
	if fl == null:
		fl = Node3D.new()
		fl.name = "Floodlights"
		add_child(fl)
	for i: int in range(4):
		var spot := fl.get_node_or_null("Flood%d" % i) as SpotLight3D
		if spot == null:
			spot = SpotLight3D.new()
			spot.name = "Flood%d" % i
			fl.add_child(spot)
		spot.position = corners[i]
		spot.look_at_from_position(corners[i], Vector3.ZERO, Vector3.UP)
		spot.light_energy = 6.0  # blazing bright
		spot.light_color = Color(1.0, 0.98, 0.92)
		spot.spot_range = 220.0
		spot.spot_angle = 75.0  # wide flood - lights the WHOLE stadium
		spot.spot_attenuation = 0.5
		spot.shadow_enabled = false
	# The stadium roof shadows the stands and its materials may be unlit
	# (baked). Fix ALL of it so every corner gets bright.
	var stadium := get_node_or_null("Stadium")
	if stadium != null:
		for m: Node in stadium.find_children("*", "MeshInstance3D", true, false):
			var mi: MeshInstance3D = m as MeshInstance3D
			if mi == null:
				continue
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if mi.mesh != null:
				for s: int in range(mi.mesh.get_surface_count()):
					var bm: BaseMaterial3D = mi.get_active_material(s) as BaseMaterial3D
					if bm != null:
						bm.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
						bm.emission_enabled = true
						bm.emission = Color(0.22, 0.22, 0.22)
						bm.emission_energy_multiplier = 1.0
	print("[Visuals] stadium lighting + graphics applied")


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
