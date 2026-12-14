extends VehicleBody3D
## 🏎️ قيادة السيارة — فيزياء مستقرة + موديل Ferrari + كاميرا مطاردة آمنة

@export var engine_power: float = 2500.0
@export var reverse_power: float = 1400.0
@export var brake_power: float = 30.0
@export var max_steer: float = 0.5

var speed: float = 0.0
var camera: Camera3D
var _model: Node3D

func _ready() -> void:
    mass = 1300.0
    linear_damp = 0.05
    angular_damp = 0.4
    _bind_keys()
    _build_chassis()
    _build_wheels()
    _build_visual()
    _build_camera()

func _bind_keys() -> void:
    _ensure_action("accelerate", [KEY_W, KEY_UP])
    _ensure_action("brake", [KEY_S, KEY_DOWN])
    _ensure_action("steer_left", [KEY_A, KEY_LEFT])
    _ensure_action("steer_right", [KEY_D, KEY_RIGHT])
    _ensure_action("handbrake", [KEY_SPACE])

func _ensure_action(action: StringName, keys: Array) -> void:
    if not InputMap.has_action(action):
        InputMap.add_action(action)
    for k: int in keys:
        var ev := InputEventKey.new()
        ev.physical_keycode = k
        InputMap.action_add_event(action, ev)

func _build_chassis() -> void:
    # ⭐ صندوق التصادم — بدونه تختفي السيارة تحت الأرض!
    var shape := CollisionShape3D.new()
    var box := BoxShape3D.new()
    box.size = Vector3(1.9, 0.8, 4.4)
    shape.shape = box
    shape.position = Vector3(0, 0.25, 0)
    add_child(shape)

func _build_wheels() -> void:
    var anchors := {
        "fl": Vector3(-0.84, -0.05, -1.16),
        "fr": Vector3(0.83, -0.05, -1.15),
        "rl": Vector3(-0.82, -0.05, 1.49),
        "rr": Vector3(0.82, -0.05, 1.5),
    }
    for key: String in anchors:
        var w := VehicleWheel3D.new()
        w.name = "wheel_" + key
        w.position = anchors[key]
        w.wheel_radius = 0.36
        w.wheel_rest_length = 0.15
        w.suspension_stiffness = 3.5
        w.suspension_max_travel = 0.25
        w.use_as_traction = true
        w.use_as_steering = (key == "fl" or key == "fr")
        add_child(w)

func _build_visual() -> void:
    if ResourceLoader.exists("res://assets/car.glb"):
        var ps := load("res://assets/car.glb") as PackedScene
        if ps != null:
            _model = ps.instantiate() as Node3D
        if _model != null:
            add_child(_model)
            _model.position = Vector3(0, -0.36, 0)
            _paint_model()
            _move_wheels_to_suspension()
            return
    _fallback_car()

func _paint_model() -> void:
    for mi: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
        var n := String(mi.name)
        var mat := StandardMaterial3D.new()
        if n == "body" or n == "trim":
            mat.albedo_color = Color8(214, 222, 28)
            mat.metallic = 0.85
            mat.roughness = 0.28
            mat.clearcoat_enabled = true
            mat.clearcoat = 0.6
        elif n == "glass":
            mat.albedo_color = Color(0.05, 0.06, 0.09, 0.82)
            mat.roughness = 0.05
            mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
        elif n.begins_with("rim"):
            mat.albedo_color = Color(0.85, 0.87, 0.9)
            mat.metallic = 1.0
            mat.roughness = 0.18
        elif n.begins_with("tire"):
            mat.albedo_color = Color(0.035, 0.035, 0.04)
            mat.roughness = 0.9
        elif n == "lights_red" or n.begins_with("steering_red"):
            mat.albedo_color = Color(1, 0.1, 0.1)
            mat.emission_enabled = true
            mat.emission = Color(1, 0.05, 0.05)
            mat.emission_energy_multiplier = 1.2
        elif n.begins_with("lights") or n == "leds":
            mat.albedo_color = Color(1, 1, 0.95)
            mat.emission_enabled = true
            mat.emission = Color(1, 0.95, 0.8)
            mat.emission_energy_multiplier = 1.4
        elif n.begins_with("chrome") or n == "metal" or n.begins_with("nuts") or n.begins_with("centre") or n.begins_with("brake"):
            mat.albedo_color = Color(0.8, 0.82, 0.85)
            mat.metallic = 1.0
            mat.roughness = 0.25
        elif n.begins_with("carbon"):
            mat.albedo_color = Color(0.08, 0.08, 0.09)
            mat.metallic = 0.4
            mat.roughness = 0.45
        elif n.begins_with("leather") or n.begins_with("interior") or n.begins_with("carpet") or n.begins_with("steering"):
            mat.albedo_color = Color(0.12, 0.1, 0.09)
            mat.roughness = 0.8
        else:
            mat.albedo_color = Color(0.12, 0.12, 0.13)
            mat.roughness = 0.6
        mi.set_surface_override_material(0, mat)

func _move_wheels_to_suspension() -> void:
    for key: String in ["fl", "fr", "rl", "rr"]:
        var node := _model.find_child("wheel_" + key, true, false) as Node3D
        var wheel := get_node_or_null("wheel_" + key) as VehicleWheel3D
        if node == null or wheel == null:
            continue
        var gt := node.global_transform
        node.get_parent().remove_child(node)
        wheel.add_child(node)
        node.global_transform = gt

func _fallback_car() -> void:
    var body_mesh := MeshInstance3D.new()
    var box := BoxMesh.new()
    box.size = Vector3(1.9, 0.7, 4.4)
    body_mesh.mesh = box
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color8(214, 222, 28)
    mat.metallic = 0.85
    mat.roughness = 0.3
    body_mesh.set_surface_override_material(0, mat)
    body_mesh.position = Vector3(0, 0.35, 0)
    add_child(body_mesh)

func _build_camera() -> void:
    camera = Camera3D.new()
    camera.top_level = true
    add_child(camera)
    camera.global_position = global_position + Vector3(0, 2.8, 7.0)
    camera.fov = 68.0
    camera.current = true

func _physics_process(delta: float) -> void:
    var throttle := Input.get_action_strength("accelerate")
    var brake_in := Input.get_action_strength("brake")
    var steer := Input.get_action_strength("steer_left") - Input.get_action_strength("steer_right")
    speed = linear_velocity.length()
    if throttle > 0.0:
        engine_force = throttle * engine_power
    elif brake_in > 0.0 and speed < 1.0:
        engine_force = -reverse_power * brake_in
    else:
        engine_force = 0.0
    brake = brake_in * brake_power
    if Input.is_action_pressed("handbrake"):
        brake = maxf(brake, 25.0)
    var steer_scale: float = clampf(1.0 - speed / 70.0, 0.3, 1.0)
    steering = move_toward(steering, steer * max_steer * steer_scale, delta * 3.0)

func _process(delta: float) -> void:
    if camera == null:
        return
    # كاميرا مستقرة: تتبع اتجاه الطول فقط (لا تنقلب حتى لو انقلبت السيارة!)
    var fwd := -global_transform.basis.z
    fwd.y = 0.0
    if fwd.length_squared() < 0.01:
        fwd = Vector3(0, 0, -1)
    fwd = fwd.normalized()
    var target := global_position - fwd * 7.0 + Vector3(0, 2.8, 0)
    camera.global_position = camera.global_position.lerp(target, clampf(5.0 * delta, 0.0, 1.0))
    var look := global_position + Vector3(0, 1.0, 0) + fwd * 3.0
    if camera.global_position.distance_to(look) > 0.5:
        camera.look_at(look, Vector3.UP)
    var target_fov := 68.0 + clampf(speed / 55.0, 0.0, 1.0) * 16.0
    camera.fov = lerpf(camera.fov, target_fov, 4.0 * delta)
