extends Node3D
# v45 ball size: 1.64x real size-5 (researched: EA and Konami deliberately
# enlarge the in-game ball for visibility - soccergaming.com "the ball looks
# big relative to the player's body model is because EA wants it that way",
# reddit FIFA "it looks tiny compared to TV")
const BALL_RADIUS: float = 0.18
var _diag_timer: float = 0.0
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
	_add_goal_nets()
	_add_net_colliders()
	_add_goal_colliders()
	_add_ball()
	_place_kickoff()
	_upgrade_player_model()
	set_process(true)  # v49: MCP screen - periodic diag.txt writer
	print("[Visuals] v44 ALL 46 MOVES: idle Dribble_Stand + slow Run + fast Run_Fast + 43 more")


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


func _process(delta: float) -> void:
	_update_net_ripples()
	# v52: MCP report writer DISABLED - clean light game (set true to debug).
	var mcp_report_on: bool = false
	_diag_timer += delta
	if mcp_report_on and _diag_timer > 5.0:
		_diag_timer = 0.0
		var pl := get_tree().get_first_node_in_group("player")
		if pl != null and pl.has_method("write_diag_report"):
			pl.call("write_diag_report")
		var pl2 := get_tree().get_first_node_in_group("player")
		if pl2 != null:
			var cur: float = pl2.get("debug_kick_flash")
			if cur != null and cur > 0.0:
				pl2.set("debug_kick_flash", maxf(cur - delta, 0.0))


func _update_net_ripples() -> void:
	# Traveling damped waves through the net panels (netstrike-style).
	var nets := get_node_or_null("GoalNets")
	if nets == null:
		return
	var now: float = Time.get_ticks_msec() / 1000.0
	for child: Node in nets.get_children():
		if not (child is MeshInstance3D) or not child.has_meta("base_arrays"):
			continue
		var mi: MeshInstance3D = child
		var t0: float = mi.get_meta("ripple_t")
		var was_active: bool = mi.get_meta("ripple_active")
		if t0 < 0.0:
			continue
		var age: float = now - t0
		if age < 0.0 or age > 2.5:
			if was_active:
				var restore := ArrayMesh.new()
				restore.add_surface_from_arrays(
					Mesh.PRIMITIVE_TRIANGLES, mi.get_meta("base_arrays"))
				mi.mesh = restore
				mi.set_meta("ripple_t", -10.0)
				mi.set_meta("ripple_active", false)
			continue
		var impact: Vector3 = mi.get_meta("ripple_p")
		var strength: float = mi.get_meta("ripple_s")
		var pnormal: Vector3 = mi.get_meta("panel_normal")
		var base: Array = mi.get_meta("base_arrays")
		var verts: PackedVector3Array = base[Mesh.ARRAY_VERTEX]
		var new_verts := PackedVector3Array()
		for v: Vector3 in verts:
			var d: float = v.distance_to(impact)
			var wave: float = sin(d * 7.0 - age * 11.0) * exp(-age * 2.4) * exp(-d * 1.1)
			new_verts.append(v + pnormal * (wave * 0.22 * strength))
		var arrays: Array = base.duplicate(true)
		arrays[Mesh.ARRAY_VERTEX] = new_verts
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mi.mesh = am
		mi.set_meta("ripple_active", true)


func _net_hit(world_point: Vector3, strength: float) -> void:
	# Trigger a ripple on every net panel near the impact point.
	var nets := get_node_or_null("GoalNets")
	if nets == null:
		return
	var now: float = Time.get_ticks_msec() / 1000.0
	for child: Node in nets.get_children():
		if not (child is MeshInstance3D) or not child.has_meta("base_arrays"):
			continue
		var mi: MeshInstance3D = child
		var aabb: AABB = mi.mesh.get_aabb()
		var closest := Vector3(
			clampf(world_point.x, aabb.position.x, aabb.end.x),
			clampf(world_point.y, aabb.position.y, aabb.end.y),
			clampf(world_point.z, aabb.position.z, aabb.end.z))
		if world_point.distance_to(closest) < 1.4:
			mi.set_meta("ripple_t", now)
			mi.set_meta("ripple_p", closest)
			mi.set_meta("ripple_s", strength)


func _add_net_colliders() -> void:
	# Solid net panels (player and ball CANNOT pass through) + detection
	# areas that trigger the ripple animation on every contact.
	var nets := get_node_or_null("GoalNets")
	if nets == null or nets.get_node_or_null("NetColliders") != null:
		return
	var root := Node3D.new()
	root.name = "NetColliders"
	nets.add_child(root)
	for side: float in [-1.0, 1.0]:
		var hw: float = 3.62
		# Back net barrier (covers the slanted back panel).
		_add_net_barrier(root, Vector3(side * 54.12, 1.05, 0.0),
			Vector3(0.14, 2.1, hw * 2.0))
		# Side net barriers.
		for zs: float in [-1.0, 1.0]:
			_add_net_barrier(root, Vector3(side * 53.5, 1.05, zs * hw),
				Vector3(2.2, 2.1, 0.14))
		# Top net barrier.
		_add_net_barrier(root, Vector3(side * 53.15, 2.30, 0.0),
			Vector3(1.5, 0.14, hw * 2.0))
	print("[Visuals] net barriers solid + reactive (ripple on contact)")


func _add_net_barrier(parent: Node3D, pos: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	cs.shape = box
	body.add_child(cs)
	body.position = pos
	parent.add_child(body)
	var area := Area3D.new()
	var acs := CollisionShape3D.new()
	var abox := BoxShape3D.new()
	abox.size = size + Vector3(0.3, 0.3, 0.3)
	acs.shape = abox
	area.add_child(acs)
	area.position = pos
	area.collision_layer = 1
	area.collision_mask = 0xFFFFFFFF
	parent.add_child(area)
	area.body_entered.connect(_on_net_contact)


func _on_net_contact(body: Node3D) -> void:
	# Ball or player touched the net -> ripple animation + the net
	# catches the ball (strong damping, like a real goal net).
	var strength: float = 0.6
	if body is RigidBody3D:
		var ball: RigidBody3D = body
		var speed: float = ball.linear_velocity.length()
		strength = clampf(speed / 6.0, 0.5, 1.6)
		ball.linear_velocity *= 0.25
		ball.angular_velocity *= 0.3
	elif body is CharacterBody3D:
		strength = 0.9  # the player ran into the net - big ripple!
	_net_hit(body.global_position, strength)


func _add_goal_colliders() -> void:
	# Iron posts and crossbar are SOLID - ball and player cannot clip in.
	if get_node_or_null("GoalColliders") != null:
		return
	var root := Node3D.new()
	root.name = "GoalColliders"
	add_child(root)
	for side: float in [-1.0, 1.0]:
		var body := StaticBody3D.new()
		body.name = "GoalFrameL" if side < 0.0 else "GoalFrameR"
		for zs: float in [-1.0, 1.0]:
			var cs := CollisionShape3D.new()
			var box := BoxShape3D.new()
			box.size = Vector3(0.16, 2.44, 0.16)
			cs.shape = box
			cs.position = Vector3(side * 52.5, 1.22, zs * 3.66)
			body.add_child(cs)
		var cb := CollisionShape3D.new()
		var cbox := BoxShape3D.new()
		cbox.size = Vector3(0.16, 0.16, 7.48)
		cb.shape = cbox
		cb.position = Vector3(side * 52.5, 2.44, 0.0)
		body.add_child(cb)
		for zs: float in [-1.0, 1.0]:
			var rs := CollisionShape3D.new()
			var rbox := BoxShape3D.new()
			rbox.size = Vector3(0.16, 2.9, 0.16)
			rs.shape = rbox
			rs.position = Vector3(side * 55.42, 1.45, zs * 4.3)
			body.add_child(rs)
		root.add_child(body)
	print("[Visuals] iron posts + crossbar solid (no clipping)")


func _find_anim_in(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for child: Node in node.get_children():
		var found := _find_anim_in(child)
		if found != null:
			return found
	return null


func _upgrade_player_model() -> void:
	# v44: install the all-46-moves Mbappe GLB live (same model + every PES clip).
	var pl := get_tree().get_first_node_in_group("player")
	if pl == null:
		return
	var pivot := pl.get_node_or_null("ModelPivot") as Node3D
	if pivot == null:
		return
	var anim := _find_anim_in(pivot)
	if anim != null and anim.has_animation("Dribble_Stand") and anim.has_animation("Run_Fast"):
		return  # the new model is already installed
	var model := _load_glb("res://models/player_110718_mbappe.glb")
	if model == null:
		return
	for child: Node in pivot.get_children():
		pivot.remove_child(child)
		child.queue_free()
	pivot.add_child(model)
	pl.call("reload_anim")
	print("[Visuals] all-46-moves Mbappe model installed live")


func _add_ball() -> void:
	# v45: PES 2021 official ball model (user's ball017.glb) - REBUILDS the
	# ball if a plain placeholder exists (the old guard skipped the upgrade).
	var old_ball := get_node_or_null("Ball")
	if old_ball != null:
		if old_ball.has_meta("pes_ball"):
			return  # already the real PES2021 ball - keep it
		remove_child(old_ball)
		old_ball.queue_free()
	var ball := RigidBody3D.new()
	ball.name = "Ball"
	ball.mass = 0.43
	ball.collision_layer = 2  # the player is not blocked by it (pro trick)
	ball.collision_mask = 5   # ground(1) + walls(4) + goal colliders(1)
	ball.continuous_cd = true  # pro rule: never tunnels through posts/net
	# v46 PRO BALL PHYSICS (researched - godot-mcp ball tutorial + Godot docs):
	ball.can_sleep = true  # rest rule - the ball SETTLES (was false = jitter!)
	ball.linear_damp = 1.2  # grass rolling resistance - coasts to a stop!
	ball.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	ball.angular_damp = 1.5  # spin decays (godot-mcp: "doesn't spin forever")
	ball.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	var pm := PhysicsMaterial.new()
	pm.bounce = 0.35  # real GRASS bounce (godot-mcp: 0.25-0.35, was 0.55!)
	pm.friction = 0.7  # grass grip (was 0.5)
	ball.physics_material_override = pm
	var cs := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = BALL_RADIUS
	cs.shape = sph
	ball.add_child(cs)
	var model := _load_ball_model()
	if model != null:
		# The user's own PES2021 ball (ball017.glb, native r=0.1096m) scaled
		# uniformly up to the researched visible game size.
		var visual_scale: float = BALL_RADIUS / 0.1096
		model.scale = Vector3(visual_scale, visual_scale, visual_scale)
		_polish_ball_material(model)
		ball.add_child(model)
		ball.set_meta("pes_ball", true)
		print("[Visuals] PES2021 ball017 installed (scaled %.2fx for visibility)" % visual_scale)
	else:
		# Fallback that STILL looks like a real football: classic white with
		# black pentagon panels + proper PBR material (never a plain sphere).
		var mi := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = BALL_RADIUS
		sm.height = BALL_RADIUS * 2.0
		mi.mesh = sm
		mi.material_override = _make_ball_material()
		ball.add_child(mi)
		ball.set_meta("pes_ball", false)
		print("[Visuals] classic pentagon-textured ball installed (GLB missing)")
	ball.position = Vector3(0.0, BALL_RADIUS, 0.0)  # center spot (kickoff)
	ball.add_to_group("ball")
	add_child(ball)


func _load_ball_model() -> Node3D:
	# Loader chain: imported resource first, then runtime GLB parse.
	if ResourceLoader.exists("res://models/ball017.glb"):
		var res := ResourceLoader.load("res://models/ball017.glb")
		if res is PackedScene:
			return (res as PackedScene).instantiate()
	return _load_glb("res://models/ball017.glb")


func _polish_ball_material(model: Node) -> void:
	# Professional match-ball finish on the user's model: keep the PES2021
	# textures, add a slight realistic sheen (roughness 0.45).
	var stack: Array = [model]
	while stack.size() > 0:
		var n: Node = stack.pop_back()
		if n is MeshInstance3D:
			var mi: MeshInstance3D = n
			var mat := mi.get_active_material(0)
			if mat is StandardMaterial3D:
				var polished: StandardMaterial3D = mat.duplicate()
				polished.roughness = 0.45
				polished.metallic_specular = 0.5
				polished.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
				mi.material_override = polished
		for c: Node in n.get_children():
			stack.append(c)


func _make_ball_material() -> Material:
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = _make_ball_texture()
	mat.roughness = 0.55
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	return mat


func _make_ball_texture() -> ImageTexture:
	# Classic football: white with black pentagon patches (procedural).
	var size: int = 256
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.96, 0.96, 0.96, 1.0))
	var centers: Array[Vector2] = [
		Vector2(64, 64), Vector2(192, 64), Vector2(128, 128),
		Vector2(64, 192), Vector2(192, 192), Vector2(2, 128), Vector2(253, 128),
	]
	for c: Vector2 in centers:
		_draw_pentagon(img, c, 30.0)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _draw_pentagon(img: Image, c: Vector2, r: float) -> void:
	var pts: Array[Vector2] = []
	for k: int in range(5):
		var ang: float = deg_to_rad(-90.0 + 72.0 * float(k))
		pts.append(Vector2(c.x + cos(ang) * r, c.y + sin(ang) * r))
	for y: int in range(int(c.y - r), int(c.y + r) + 1):
		if y < 0 or y >= img.get_height():
			continue
		var xs: Array[float] = []
		for k: int in range(5):
			var a: Vector2 = pts[k]
			var b: Vector2 = pts[(k + 1) % 5]
			if (a.y <= float(y) and b.y > float(y)) or (b.y <= float(y) and a.y > float(y)):
				var t: float = (float(y) - a.y) / (b.y - a.y)
				xs.append(a.x + t * (b.x - a.x))
		xs.sort()
		for i: int in range(0, xs.size() - 1, 2):
			for x: int in range(int(xs[i]), int(xs[i + 1]) + 1):
				if x >= 0 and x < img.get_width():
					img.set_pixel(x, y, Color(0.08, 0.08, 0.1, 1.0))


func _load_glb(path: String) -> Node3D:
	# Runtime GLB load (works without editor import - AI Link safe).
	var abs_path := ProjectSettings.globalize_path(path)
	if not FileAccess.file_exists(abs_path):
		return null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(abs_path, state)
	if err != OK:
		return null
	return doc.generate_scene(state)


func _place_kickoff() -> void:
	# PES kickoff: Mbappe stands at the center spot, ball right at his feet.
	var pl := get_tree().get_first_node_in_group("player")
	if pl is Node3D:
		(pl as Node3D).global_position = Vector3(0.0, 0.0, -0.55)


func _add_goal_nets() -> void:
	# Realistic PES-style goal nets (researched): normal-mapped 3D cords,
	# knot ambient occlusion, depth shading inside the goal, dirt gradient.
	var old_nets := get_node_or_null("GoalNets")
	if old_nets != null:
		remove_child(old_nets)
		old_nets.queue_free()
	var nets := Node3D.new()
	nets.name = "GoalNets"
	add_child(nets)
	var texs: Array = _make_net_textures()  # [albedo, normal]
	for side: float in [-1.0, 1.0]:
		_add_net_for_goal(nets, texs[0], texs[1], side)
	print("[Visuals] PRO nets v39: slanted profile (EN 748: 1.2m top / 2.0m bottom) + tension ropes")


func _make_net_textures() -> Array:
	# Organic hand-tied net texture: BIG clearly-hexagonal cells (~11cm),
	# thicker visible cords, per-hex irregularity and tone variation -
	# real nets are never a perfect synthetic grid.
	var size: int = 256
	var alb := Image.create(size, size, false, Image.FORMAT_RGBA8)
	alb.fill(Color(1.0, 1.0, 1.0, 0.0))
	var nrm := Image.create(size, size, false, Image.FORMAT_RGBA8)
	nrm.fill(Color(0.5, 0.5, 1.0, 1.0))  # flat normal
	var r: float = 16.0  # BIG hexes ~11cm - clearly hexagonal at any distance
	var w: float = sqrt(3.0) * r
	var h: float = 1.5 * r
	var cord: int = 1  # thin elegant cords (World Cup spec: 3.5mm on 120mm)
	var cols: int = int(ceil(float(size) / w)) + 2
	var rows: int = int(ceil(float(size) / h)) + 2
	var knots: Array[Vector2] = []
	for ri: int in range(-1, rows):
		for ci: int in range(-1, cols):
			var cx: float = float(ci) * w
			var cy: float = float(ri) * h
			if posmod(ri, 2) == 1:
				cx += w * 0.5  # odd ROWS shift half a cell (correct hex tiling)
			# Organic irregularity: every hex slightly off-center (hand-tied!)
			var jx: float = randf_range(-1.4, 1.4)
			var jy: float = randf_range(-1.4, 1.4)
			# Slight per-cord tone variation (real nets are never uniform)
			var tone: float = randf_range(0.90, 1.0)
			var pts: Array[Vector2] = []
			for k: int in range(6):
				var ang: float = deg_to_rad(30.0 + 60.0 * float(k))
				pts.append(Vector2(cx + jx + cos(ang) * r, cy + jy + sin(ang) * r))
			for k: int in range(6):
				_draw_cord3(alb, nrm, pts[k], pts[(k + 1) % 6], cord, tone)
				knots.append(pts[k])
	# Knot ambient occlusion: darker points where cords cross.
	for knot: Vector2 in knots:
		_darken_knot(alb, knot)
	# Soft dirt gradient toward the bottom (real used nets).
	var y0: int = int(float(size) * 0.55)
	for y: int in range(y0, size):
		var t: float = float(y - y0) / (float(size - y0))
		for x: int in range(size):
			var c: Color = alb.get_pixel(x, y)
			if c.a > 0.5:
				var f: float = 1.0 - 0.22 * t
				alb.set_pixel(x, y, Color(c.r * f, c.g * f, c.b * f, 1.0))
	alb.generate_mipmaps()
	nrm.generate_mipmaps()
	return [ImageTexture.create_from_image(alb), ImageTexture.create_from_image(nrm)]


func _draw_cord3(alb: Image, nrm: Image, a: Vector2, b: Vector2, thick: int,
		tone: float) -> void:
	# Robust cord drawing: verified square brush for the albedo (never
	# dotted) + cylindrical normal-map profile for the 3D rope look.
	var d: Vector2 = b - a
	var length: float = d.length()
	if length < 0.001:
		return
	var dir: Vector2 = d / length
	var perp: Vector2 = Vector2(-dir.y, dir.x)
	var steps: int = int(length * 2.0) + 1
	for i: int in range(steps + 1):
		var p: Vector2 = a.lerp(b, float(i) / float(steps))
		# Albedo: solid square brush (visually verified pattern)
		for dy: int in range(-thick, thick + 1):
			for dx: int in range(-thick, thick + 1):
				var x: int = int(p.x) + dx
				var y: int = int(p.y) + dy
				if x >= 0 and y >= 0 and x < alb.get_width() and y < alb.get_height():
					alb.set_pixel(x, y, Color(tone, tone, tone, 1.0))
		# Normal: cylindrical profile across the cord (3D shading!)
		for off: int in range(-thick, thick + 1):
			var x2: int = int(p.x + perp.x * float(off))
			var y2: int = int(p.y + perp.y * float(off))
			if x2 >= 0 and y2 >= 0 and x2 < nrm.get_width() and y2 < nrm.get_height():
				var sv: float = float(off) / float(thick + 1)
				var nx: float = perp.x * sv
				var ny: float = perp.y * sv
				var nz: float = sqrt(maxf(0.0, 1.0 - nx * nx - ny * ny))
				nrm.set_pixel(x2, y2,
					Color(nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5, 1.0))


func _darken_knot(img: Image, p: Vector2) -> void:
	for dy: int in range(-1, 2):
		for dx: int in range(-1, 2):
			var x: int = int(p.x) + dx
			var y: int = int(p.y) + dy
			if x >= 0 and y >= 0 and x < img.get_width() and y < img.get_height():
				var c: Color = img.get_pixel(x, y)
				if c.a > 0.5:
					img.set_pixel(x, y, Color(0.72, 0.72, 0.72, 1.0))


func _make_net_material(tex: Texture2D, nrm: Texture2D, tint: float) -> Material:
	# Normal-mapped alpha-scissor net material - cords catch the light
	# like real 3D rope (the PES realism secret).
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = tex
	mat.albedo_color = Color(tint, tint, tint, 1.0)
	mat.normal_enabled = true
	mat.normal_texture = nrm
	mat.normal_scale = 1.8
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.35
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 0.85
	mat.metallic_specular = 0.25  # subtle nylon sheen
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	return mat


func _add_net_for_goal(parent: Node3D, tex: Texture2D, nrm: Texture2D,
		side: float) -> void:
	# PROFESSIONAL SLANTED NET (research: EN 748 / Bison official nets):
	# top depth ~1.2m, bottom depth ~2.0m - the classic slopes (ميلان)!
	# NOT a flat box: the top slopes DOWN to the back and the back net
	# slants OUT toward the ground - exactly like real stadium goals.
	var xf: float = side * 52.52   # just inside the front goal posts
	var hw: float = 3.62           # half width - parallel sides
	var h_front: float = 2.42      # under the crossbar
	var xt: float = side * 53.75   # top-back corner: top depth 1.23m (4ft std)
	var h_back: float = 2.02       # top-back corner: net slopes DOWN (ميلان)
	var xg: float = side * 54.50   # ground back: bottom depth 1.98m (ground bar)
	var out: float = side
	var mat_back: Material = _make_net_material(tex, nrm, 0.80)  # deepest shade
	var mat_side: Material = _make_net_material(tex, nrm, 0.90)
	var mat_top: Material = _make_net_material(tex, nrm, 0.97)

	# Back net: SLANTED plane from the top-back corner down-AND-back to
	# the ground bar - the classic professional slope (wider at bottom).
	_add_sagged_panel(parent, mat_back,
		Vector3(xg, 0.02, -hw), Vector3(xg, 0.02, hw),
		Vector3(xt, h_back, hw), Vector3(xt, h_back, -hw),
		Vector3(out * 0.07, 0.0, 0.0))
	# Top net: SLOPES DOWN from the crossbar to the top-back corner -
	# the professional top slope (depth ~1.2m at the top, per EN 748).
	_add_sagged_panel(parent, mat_top,
		Vector3(xf, h_front, -hw), Vector3(xf, h_front, hw),
		Vector3(xt, h_back, hw), Vector3(xt, h_back, -hw),
		Vector3(0.0, -0.04, 0.0))
	# Side nets: the classic professional trapezoid following the slopes.
	for zs: float in [-1.0, 1.0]:
		_add_sagged_panel(parent, mat_side,
			Vector3(xf, 0.02, zs * hw), Vector3(xg, 0.02, zs * hw),
			Vector3(xt, h_back, zs * hw), Vector3(xf, h_front, zs * hw),
			Vector3(0.0, 0.0, zs * 0.03))
	# Tension ropes: from the net's top-back corners to the support frame
	# behind - exactly like real professional goals (researched: laced
	# braided cords supporting the upper corners).
	var rope_mat := StandardMaterial3D.new()
	rope_mat.albedo_color = Color(0.95, 0.95, 0.95, 1.0)
	rope_mat.roughness = 1.0
	rope_mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	for zs: float in [-1.0, 1.0]:
		_add_rope(parent, rope_mat,
			Vector3(xt, h_back, zs * hw),
			Vector3(side * 55.38, 2.82, zs * 4.26))
	# Soft shadow patch on the grass INSIDE the goal (depth/AO look).
	var patch := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 2.0
	disc.bottom_radius = 2.0
	disc.height = 0.015
	var pmat := StandardMaterial3D.new()
	pmat.albedo_color = Color(0.0, 0.0, 0.0, 0.22)
	pmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	patch.mesh = disc
	patch.material_override = pmat
	patch.scale = Vector3(0.6, 1.0, 1.75)
	patch.position = Vector3(side * 53.5, 0.03, 0.0)
	patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(patch)


func _add_rope(parent: Node3D, mat: Material, a: Vector3, b: Vector3) -> void:
	# Thin tension cord stretched between two points (pro goal detail).
	var rope := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.010, 0.010, a.distance_to(b))  # ~6mm pro cord look
	rope.mesh = box
	rope.material_override = mat
	rope.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rope.position = (a + b) * 0.5
	var z_axis: Vector3 = (b - a).normalized()
	var up: Vector3 = Vector3.UP
	if absf(z_axis.dot(up)) > 0.99:
		up = Vector3.RIGHT
	var x_axis: Vector3 = up.cross(z_axis).normalized()
	var y_axis: Vector3 = z_axis.cross(x_axis).normalized()
	rope.basis = Basis(x_axis, y_axis, z_axis)
	parent.add_child(rope)


func _add_sagged_panel(parent: Node3D, mat: Material, bl: Vector3, br: Vector3,
		tr: Vector3, tl: Vector3, sag: Vector3) -> void:
	# Subdivided quad with a parabolic sag in the middle - professional
	# draped-net look. UVs are in meters so the net texture tiles at 1m.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var nx: int = 16
	var ny: int = 11
	var sag_len: float = sag.length()
	var sag_dir: Vector3 = Vector3.ZERO
	if sag_len > 0.0:
		sag_dir = sag / sag_len
	var w_m: float = bl.distance_to(br)
	var h_m: float = bl.distance_to(tl)
	for j: int in range(ny):
		for i: int in range(nx):
			var u0: float = float(i) / float(nx)
			var u1: float = float(i + 1) / float(nx)
			var v0: float = float(j) / float(ny)
			var v1: float = float(j + 1) / float(ny)
			var p00: Vector3 = _net_point(bl, br, tr, tl, u0, v0, sag_dir, sag_len)
			var p10: Vector3 = _net_point(bl, br, tr, tl, u1, v0, sag_dir, sag_len)
			var p11: Vector3 = _net_point(bl, br, tr, tl, u1, v1, sag_dir, sag_len)
			var p01: Vector3 = _net_point(bl, br, tr, tl, u0, v1, sag_dir, sag_len)
			st.set_uv(Vector2(u0 * w_m, v0 * h_m))
			st.add_vertex(p00)
			st.set_uv(Vector2(u1 * w_m, v0 * h_m))
			st.add_vertex(p10)
			st.set_uv(Vector2(u1 * w_m, v1 * h_m))
			st.add_vertex(p11)
			st.set_uv(Vector2(u0 * w_m, v0 * h_m))
			st.add_vertex(p00)
			st.set_uv(Vector2(u1 * w_m, v1 * h_m))
			st.add_vertex(p11)
			st.set_uv(Vector2(u0 * w_m, v1 * h_m))
			st.add_vertex(p01)
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Net ripple metadata (traveling damped waves on impact - netstrike style)
	mi.set_meta("base_arrays", mi.mesh.surface_get_arrays(0))
	mi.set_meta("panel_normal", (br - bl).cross(tl - bl).normalized())
	mi.set_meta("ripple_t", -10.0)
	mi.set_meta("ripple_p", Vector3.ZERO)
	mi.set_meta("ripple_s", 0.0)
	mi.set_meta("ripple_active", false)
	parent.add_child(mi)


func _net_point(bl: Vector3, br: Vector3, tr: Vector3, tl: Vector3,
		u: float, v: float, sag_dir: Vector3, sag_len: float) -> Vector3:
	var top: Vector3 = tl.lerp(tr, u)
	var bot: Vector3 = bl.lerp(br, u)
	var p: Vector3 = bot.lerp(top, v)
	p += sag_dir * (sag_len * sin(PI * u) * sin(PI * v))
	# Subtle organic folds - real nets are never perfectly flat sheets.
	var n: Vector3 = (br - bl).cross(tl - bl).normalized()
	var fold: float = 0.018 * sin(u * 11.0 + 1.7) * sin(v * 8.0 + 0.6)
	p += n * fold
	return p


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
	# Pitch perimeter barrier: the player (and ball) can never cross the
	# barrier between the pitch and the stands (z=+-37.5, x=+-57.5).
	var wn := walls.get_node_or_null("WallN/Shape") as CollisionShape3D
	if wn != null and wn.shape is BoxShape3D:
		wn.position = Vector3(0, 2, -37.5)
		(wn.shape as BoxShape3D).size = Vector3(120, 4, 1)
	var ws := walls.get_node_or_null("WallS/Shape") as CollisionShape3D
	if ws != null and ws.shape is BoxShape3D:
		ws.position = Vector3(0, 2, 37.5)
		(ws.shape as BoxShape3D).size = Vector3(120, 4, 1)
	var ww := walls.get_node_or_null("WallW/Shape") as CollisionShape3D
	if ww != null and ww.shape is BoxShape3D:
		ww.position = Vector3(-57.5, 2, 0)
		(ww.shape as BoxShape3D).size = Vector3(1, 4, 76)
	var we := walls.get_node_or_null("WallE/Shape") as CollisionShape3D
	if we != null and we.shape is BoxShape3D:
		we.position = Vector3(57.5, 2, 0)
		(we.shape as BoxShape3D).size = Vector3(1, 4, 76)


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
