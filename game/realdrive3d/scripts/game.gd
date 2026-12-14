extends Node3D
## 🏙️ RealDrive3D — الحلقة: تقود Ferrari ← تجمع نقود ← 60 ثانية ← أقصى نقاط!

const CarScript := preload("res://scripts/car.gd")

var score: int = 0
var time_left: float = 60.0
var playing: bool = true
var car: Node3D
var coins: Array = []
var hud_speed: Label
var hud_score: Label
var hud_time: Label

func _ready() -> void:
    _build_environment()
    _build_city()
    _build_car()
    _build_hud()
    for i in 12:
        _spawn_coin()
    _run_timer()

func _process(delta: float) -> void:
    for c: Node3D in coins:
        if is_instance_valid(c):
            c.rotate_y(delta * 2.5)
    if is_instance_valid(car) and hud_speed != null:
        hud_speed.text = "%d km/h" % int(car.get("speed") * 3.6)

func _build_environment() -> void:
    var env := Environment.new()
    var sky_mat := ProceduralSkyMaterial.new()
    sky_mat.sky_top_color = Color(0.22, 0.42, 0.72)
    sky_mat.sky_horizon_color = Color(0.72, 0.8, 0.9)
    sky_mat.ground_bottom_color = Color(0.14, 0.16, 0.19)
    sky_mat.ground_horizon_color = Color(0.62, 0.68, 0.76)
    var sky := Sky.new()
    sky.sky_material = sky_mat
    env.background_mode = Environment.BG_SKY
    env.sky = sky
    env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
    env.ambient_light_energy = 0.8
    env.tonemap_mode = Environment.TONE_MAPPER_ACES
    env.glow_enabled = true
    env.fog_enabled = true
    env.fog_light_color = Color(0.7, 0.78, 0.9)
    env.fog_density = 0.0012
    var we := WorldEnvironment.new()
    we.environment = env
    add_child(we)

    var sun := DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-42.0, -32.0, 0.0)
    sun.light_energy = 1.2
    sun.shadow_enabled = true
    add_child(sun)

func _build_city() -> void:
    var ground := StaticBody3D.new()
    var gshape := CollisionShape3D.new()
    var gbox := BoxShape3D.new()
    gbox.size = Vector3(600, 1, 600)
    gshape.shape = gbox
    ground.add_child(gshape)
    var gmesh := MeshInstance3D.new()
    var gboxm := BoxMesh.new()
    gboxm.size = Vector3(600, 1, 600)
    gmesh.mesh = gboxm
    var gmat := StandardMaterial3D.new()
    gmat.albedo_color = Color(0.16, 0.17, 0.19)
    gmat.roughness = 0.95
    gmesh.set_surface_override_material(0, gmat)
    ground.add_child(gmesh)
    ground.position = Vector3(0, -0.5, 0)
    add_child(ground)

    for rot: float in [0.0, PI / 2.0]:
        var road := MeshInstance3D.new()
        var rmesh := BoxMesh.new()
        rmesh.size = Vector3(18, 0.06, 600)
        road.mesh = rmesh
        var rmat := StandardMaterial3D.new()
        rmat.albedo_color = Color(0.1, 0.1, 0.11)
        road.set_surface_override_material(0, rmat)
        road.rotation.y = rot
        road.position = Vector3(0, 0.03, 0)
        add_child(road)

    var rng := RandomNumberGenerator.new()
    rng.seed = 7
    for i in 40:
        var b := StaticBody3D.new()
        var bs := CollisionShape3D.new()
        var bsh := BoxShape3D.new()
        var w := rng.randf_range(8.0, 18.0)
        var h := rng.randf_range(10.0, 60.0)
        var d := rng.randf_range(8.0, 18.0)
        bsh.size = Vector3(w, h, d)
        bs.shape = bsh
        b.add_child(bs)
        var bm := MeshInstance3D.new()
        var boxm := BoxMesh.new()
        boxm.size = Vector3(w, h, d)
        bm.mesh = boxm
        var bmat := StandardMaterial3D.new()
        bmat.albedo_color = Color.from_hsv(rng.randf(), 0.12, rng.randf_range(0.35, 0.6))
        bm.set_surface_override_material(0, bmat)
        b.add_child(bm)
        var ang := rng.randf_range(0.0, TAU)
        var dist := rng.randf_range(35.0, 220.0)
        b.position = Vector3(cos(ang) * dist, h / 2.0, sin(ang) * dist)
        add_child(b)

func _build_car() -> void:
    car = CarScript.new()
    car.position = Vector3(0, 0.9, 0)
    add_child(car)

func _build_hud() -> void:
    var layer := CanvasLayer.new()
    add_child(layer)
    var vs := get_viewport().get_visible_rect().size

    hud_score = _label(layer, "النقاط: 0", Vector2(28, 16), 34)
    hud_time = _label(layer, "⏱ 60", Vector2(vs.x * 0.5 - 70, 16), 40)
    hud_speed = _label(layer, "0 km/h", Vector2(vs.x - 260, 16), 40)

    _btn(layer, "◀", "steer_left", Vector2(30, vs.y - 200), Vector2(140, 140), Color(0.2, 0.5, 1, 0.75))
    _btn(layer, "▶", "steer_right", Vector2(190, vs.y - 200), Vector2(140, 140), Color(0.2, 0.5, 1, 0.75))
    _btn(layer, "🛑", "brake", Vector2(vs.x - 350, vs.y - 200), Vector2(140, 140), Color(1, 0.25, 0.2, 0.75))
    _btn(layer, "⛽", "accelerate", Vector2(vs.x - 190, vs.y - 200), Vector2(140, 140), Color(0.2, 0.9, 0.4, 0.8))

    var hint := _label(layer, "العب: WASD / الأسهم — أو أزرار اللمس — اجمع الدوائر الذهبية!", Vector2(28, vs.y - 46), 22)
    hint.modulate = Color(1, 1, 1, 0.7)

func _label(parent: Node, text: String, pos: Vector2, size: int) -> Label:
    var l := Label.new()
    l.text = text
    l.position = pos
    l.add_theme_font_size_override("font_size", size)
    parent.add_child(l)
    return l

func _btn(parent: Node, text: String, action: String, pos: Vector2, sz: Vector2, color: Color) -> Button:
    var b := Button.new()
    b.text = text
    b.position = pos
    b.size = sz
    b.add_theme_font_size_override("font_size", 52)
    var sb := StyleBoxFlat.new()
    sb.bg_color = color
    sb.set_corner_radius_all(26)
    b.add_theme_stylebox_override("normal", sb)
    b.add_theme_stylebox_override("pressed", sb)
    b.button_down.connect(func() -> void: Input.action_press(action))
    b.button_up.connect(func() -> void: Input.action_release(action))
    parent.add_child(b)
    return b

func _spawn_coin() -> void:
    var coin := Node3D.new()
    var area := Area3D.new()
    var shape := CollisionShape3D.new()
    var sph := SphereShape3D.new()
    sph.radius = 1.1
    shape.shape = sph
    area.add_child(shape)
    coin.add_child(area)
    var mesh := MeshInstance3D.new()
    var tm := TorusMesh.new()
    tm.inner_radius = 0.35
    tm.outer_radius = 0.65
    mesh.mesh = tm
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color(1.0, 0.84, 0.2)
    mat.metallic = 1.0
    mat.roughness = 0.25
    mat.emission_enabled = true
    mat.emission = Color(1.0, 0.8, 0.15)
    mat.emission_energy_multiplier = 0.7
    mesh.set_surface_override_material(0, mat)
    coin.add_child(mesh)
    coin.rotation.x = PI / 2.0
    coin.position = Vector3(randf_range(-200, 200), 1.2, randf_range(-200, 200))
    area.body_entered.connect(_on_coin.bind(coin))
    coins.append(coin)
    add_child(coin)

func _on_coin(body: Node3D, coin: Node3D) -> void:
    if not playing or body != car:
        return
    score += 1
    hud_score.text = "النقاط: %d" % score
    coins.erase(coin)
    coin.queue_free()
    _spawn_coin()

func _run_timer() -> void:
    while playing and time_left > 0.0:
        await get_tree().create_timer(1.0).timeout
        if not is_inside_tree():
            return
        time_left -= 1.0
        if hud_time != null:
            hud_time.text = "⏱ %d" % int(time_left)
    _game_over()

func _game_over() -> void:
    playing = false
    var layer := CanvasLayer.new()
    add_child(layer)
    var dim := ColorRect.new()
    dim.color = Color(0, 0, 0, 0.65)
    dim.size = get_viewport().get_visible_rect().size
    layer.add_child(dim)
    var vs := get_viewport().get_visible_rect().size
    var title := _label(layer, "🏁 انتهى الوقت!", Vector2(vs.x * 0.5 - 220, vs.y * 0.32), 64)
    title.modulate = Color(1, 0.9, 0.3)
    _label(layer, "نقاطك: %d" % score, Vector2(vs.x * 0.5 - 120, vs.y * 0.46), 48)
    var restart := _btn(layer, "🔄 العب مجدداً", "ui_accept", Vector2(vs.x * 0.5 - 170, vs.y * 0.58), Vector2(340, 110), Color(0.2, 0.7, 0.35, 0.9))
    restart.button_down.connect(func() -> void: get_tree().reload_current_scene())
