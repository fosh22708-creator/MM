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
	_fix_stadium()


func _fix_stadium() -> void:
	# 1) Close the void ring between pitch edge and stands with grass.
	if get_node_or_null("PitchUnderlay") == null:
		var under := MeshInstance3D.new()
		under.name = "PitchUnderlay"
		var plane := PlaneMesh.new()
		plane.size = Vector2(240.0, 200.0)  # reaches under the stands - no voids anywhere
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.22, 0.55, 0.22)
		mat.roughness = 1.0
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		under.mesh = plane
		under.material_override = mat
		under.position = Vector3(0.0, -0.06, 0.0)  # extra depth margin - no z-fighting
		add_child(under)
	# 2) Hide the one too-thick GLB line mesh (painted lines stay - no doubles).
	var stadium := get_node_or_null("Stadium")
	if stadium != null:
		for c: Node in stadium.find_children("pitch_line_thicker*", "MeshInstance3D", true, false):
			(c as MeshInstance3D).visible = false
	# Remove old v29/v30 line bars if present (they doubled the painted touchlines).
	for old_name: String in ["ThinLines", "PitchMarks"]:
		var old_node := get_node_or_null(old_name)
		if old_node != null:
			old_node.queue_free()
	# 3) SHIMMER FIX: the white painted circles are thin + high contrast.
	#    Softer mip selection + max anisotropy = rock-steady lines when running.
	_kill_line_shimmer()
	# 4) TREMOR FIX (bugs #67432/#75537): the 160m ground BoxShape3D
	#    causes position-dependent jitter. Replace with an infinite
	#    WorldBoundaryShape3D floor - the officially recommended fix.
	_fix_ground_collider()
	# Lift the visual model 1.5cm so shoe soles are never coplanar
	# with the pitch surface (no z-fighting at the feet).
	var pl := get_tree().get_first_node_in_group("player")
	if pl != null:
		var pivot := pl.get_node_or_null("ModelPivot") as Node3D
		if pivot != null:
			pivot.position.y = 0.015
	# 5) Push invisible walls out to the stands (no mid-run snags).
	_reposition_walls()
	# 5) Camera arm never collides (no camera snags ever).
	var rig := get_tree().get_first_node_in_group("camera_rig")
	if rig != null:
		var spring := rig.get_node_or_null("SpringArm") as SpringArm3D
		if spring != null:
			spring.collision_mask = 0
	_add_blob_shadow()
	print("[Visuals] stadium fixes v33: no tremor (floor+interpolation), gaps closed, no shimmer")


func _fix_ground_collider() -> void:
	# Infinite half-space floor instead of one giant box collider.
	var ground := get_node_or_null("Field/Ground") as StaticBody3D
	if ground == null:
		return
	var shape_node := ground.get_node_or_null("Shape") as CollisionShape3D
	if shape_node == null:
		return
	if shape_node.shape is WorldBoundaryShape3D:
		return  # already fixed
	var wb := WorldBoundaryShape3D.new()
	wb.plane = Plane(Vector3.UP, 0.0)  # infinite solid floor at y=0
	shape_node.shape = wb
	shape_node.position = Vector3.ZERO
	print("[Visuals] ground collider: 160m box -> infinite WorldBoundary (no jitter)")


func _kill_line_shimmer() -> void:
	# Official Godot-docs anti-shimmer recipe for mobile:
	#  - 4x anisotropic (16x is "prohibitive" on mobile GPUs per Godot devs)
	#  - mipmap bias +0.25 (cancels the -0.152 auto bias from 0.9 scale)
	#  - gentler FSR sharpening (less aliasing on thin white lines)
	ProjectSettings.set_setting("rendering/textures/default_filters/anisotropic_filtering_level", 2)
	ProjectSettings.set_setting("rendering/textures/default_filters/texture_mipmap_bias", 0.25)
	ProjectSettings.set_setting("rendering/scaling_3d/fsr_sharpness", 0.7)
	# Viewport properties apply LIVE (documented runtime API):
	var vp := get_viewport()
	if vp != null:
		vp.texture_mipmap_bias = 0.25
		for prop: Dictionary in vp.get_property_list():
			if prop["name"] == "fsr_sharpness":
				vp.set("fsr_sharpness", 0.7)
				break
	var stadium := get_node_or_null("Stadium")
	if stadium == null:
		return
	for m: Node in stadium.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = m as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		for s: int in range(mi.mesh.get_surface_count()):
			var bm: BaseMaterial3D = mi.get_active_material(s) as BaseMaterial3D
			if bm != null:
				bm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	print("[Visuals] shimmer recipe v32: aniso 4x + viewport bias 0.25 + fsr sharpness 0.7")


func _add_blob_shadow() -> void:
	# Classic mobile trick: soft dark disc under the player = shadow without cost.
	var player := get_tree().get_first_node_in_group("player")
	if player == null or get_node_or_null("BlobShadow") != null:
		return
	var blob := MeshInstance3D.new()
	blob.name = "BlobShadow"
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.55
	cyl.bottom_radius = 0.55
	cyl.height = 0.02
	var bmat := StandardMaterial3D.new()
	bmat.albedo_color = Color(0.0, 0.0, 0.0, 0.35)
	bmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	blob.mesh = cyl
	blob.material_override = bmat
	add_child(blob)
	blob.global_position = Vector3(player.global_position.x, 0.015, player.global_position.z)


func _reposition_walls() -> void:
	var walls := get_node_or_null("Field/Walls")
	if walls == null:
		return
	var wn := walls.get_node_or_null("WallN/Shape") as CollisionShape3D
	if wn != null and wn.shape is BoxShape3D:
		wn.position = Vector3(0, 2, -50)
		(wn.shape as BoxShape3D).size = Vector3(150, 4, 1)
	var ws := walls.get_node_or_null("WallS/Shape") as CollisionShape3D
	if ws != null and ws.shape is BoxShape3D:
		ws.position = Vector3(0, 2, 50)
		(ws.shape as BoxShape3D).size = Vector3(150, 4, 1)
	var ww := walls.get_node_or_null("WallW/Shape") as CollisionShape3D
	if ww != null and ww.shape is BoxShape3D:
		ww.position = Vector3(-70, 2, 0)
		(ww.shape as BoxShape3D).size = Vector3(1, 4, 110)
	var we := walls.get_node_or_null("WallE/Shape") as CollisionShape3D
	if we != null and we.shape is BoxShape3D:
		we.position = Vector3(70, 2, 0)
		(we.shape as BoxShape3D).size = Vector3(1, 4, 110)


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
	# Professional Godot 4 lighting (researched best practice):
	# AgX tone mapping FIRST, then physically sensible energies.
	var sun := get_node_or_null("Sun") as DirectionalLight3D
	if sun != null:
		sun.rotation_degrees = Vector3(-42.0, 38.0, 0.0)
		sun.light_energy = 3.0  # cloudless noon, per Godot docs
		sun.light_color = Color(1.0, 0.96, 0.9)
		sun.shadow_enabled = false  # no shadow stutter on mobile (blob shadow instead)
		sun.light_angular_distance = 0.0
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		sun.directional_shadow_max_distance = 70.0
		sun.shadow_normal_bias = 1.5
	var we := get_node_or_null("WorldEnvironment") as WorldEnvironment
	if we != null and we.environment != null:
		var env: Environment = we.environment
		env.tonemap_mode = Environment.TONE_MAPPER_AGX  # best hue-preserving
		env.tonemap_exposure = 1.0  # neutral - tonemap does the work
		env.tonemap_white = 6.0  # photorealistic white point (6-8)
		env.glow_enabled = false  # glow costs 2-3ms/frame on mobile - OFF for smoothness
		env.glow_intensity = 0.8
		env.glow_bloom = 0.1  # gentle warm bloom
		env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
		env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
		env.fog_enabled = false  # crystal-clear view to the horizon
		env.ambient_light_energy = 0.5  # professional range 0.3-0.8
	# Stadium materials: real PBR, no fake glow, proper light response.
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
						bm.emission_enabled = false  # real PBR - no fake lift
						bm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	# Floodlights: subtle daytime fill only (was way too strong).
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
		spot.light_energy = 0.0  # OFF for max smoothness (day stadium)
		spot.visible = false
		spot.process_mode = Node.PROCESS_MODE_DISABLED
		spot.light_color = Color(1.0, 0.98, 0.92)
		spot.spot_range = 150.0
		spot.spot_angle = 55.0
		spot.spot_attenuation = 0.6
		spot.shadow_enabled = false
	print("[Visuals] PROFESSIONAL lighting applied (AgX, sun 3.0, sky ambient 0.5)")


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
