#!/usr/bin/env python3
"""Scaffold a complete, runnable Godot 4 project: python3 new_project.py <dir> [GameName]"""
import os, sys, textwrap

def write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(content).lstrip("\n"))
    print("  +", path)

def main() -> None:
    if len(sys.argv) < 2:
        print("usage: new_project.py <dir> [GameName]"); sys.exit(1)
    root, name = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "MyGame")
    print(f"🎮 مولّد مشروع Godot: {name} → {root}")

    write(f"{root}/project.godot", f'''
        config_version=5

        [application]

        config/name="{name}"
        run/main_scene="res://scenes/main.tscn"
        config/features=PackedStringArray("4.3")

        [display]

        window/size/viewport_width=1280
        window/size/viewport_height=720

        [rendering]

        renderer/rendering_method="mobile"
    ''')

    write(f"{root}/scenes/main.tscn", '''
        [gd_scene load_steps=3 format=3]

        [ext_resource type="Script" path="res://scripts/player.gd" id="1"]
        [ext_resource type="Script" path="res://scripts/game.gd" id="2"]

        [node name="Main" type="Node2D"]
        script = ExtResource("2")

        [node name="Background" type="ColorRect" parent="."]
        offset_right = 1280.0
        offset_bottom = 720.0
        color = Color(0.07, 0.09, 0.14, 1)

        [node name="Player" type="CharacterBody2D" parent="."]
        position = Vector2(640, 360)
        script = ExtResource("1")

        [node name="Sprite" type="Sprite2D" parent="Player"]

        [node name="Camera" type="Camera2D" parent="Player"]

        [node name="HUD" type="CanvasLayer" parent="."]

        [node name="Score" type="Label" parent="HUD"]
        offset_left = 24.0
        offset_top = 16.0
        offset_right = 400.0
        offset_bottom = 64.0
        text = "Score: 0   (WASD / الأسهم — اجمع الدوائر!)"
    ''')

    write(f"{root}/scripts/player.gd", '''
        extends CharacterBody2D

        @export var speed: float = 280.0

        func _ready() -> void:
            _ensure_action("move_left", [KEY_A, KEY_LEFT])
            _ensure_action("move_right", [KEY_D, KEY_RIGHT])
            _ensure_action("move_up", [KEY_W, KEY_UP])
            _ensure_action("move_down", [KEY_S, KEY_DOWN])
            # مظهر اللاعب: مربع ملوّن مولّد (لا ملفات ناقصة!)
            var img := Image.create(48, 48, false, Image.FORMAT_RGBA8)
            img.fill(Color(0.2, 0.85, 1.0))
            var spr := $Sprite as Sprite2D
            spr.texture = ImageTexture.create_from_image(img)

        func _ensure_action(action: StringName, keys: Array) -> void:
            if not InputMap.has_action(action):
                InputMap.add_action(action)
            for k: int in keys:
                var ev := InputEventKey.new()
                ev.physical_keycode = k
                InputMap.action_add_event(action, ev)

        func _physics_process(_delta: float) -> void:
            var dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
            velocity = dir * speed
            move_and_slide()
    ''')

    write(f"{root}/scripts/game.gd", '''
        extends Node2D
        ## الحلقة الكاملة: توليد أهداف → جمع → نقاط → تكرار

        var score: int = 0

        func _ready() -> void:
            _spawn_coin()
            _spawn_coin()
            _spawn_coin()

        func _spawn_coin() -> void:
            var coin := Area2D.new()
            var shape := CollisionShape2D.new()
            var circle := CircleShape2D.new()
            circle.radius = 18.0
            shape.shape = circle
            coin.add_child(shape)
            var spr := Sprite2D.new()
            var img := Image.create(36, 36, false, Image.FORMAT_RGBA8)
            img.fill(Color(1.0, 0.85, 0.2))
            spr.texture = ImageTexture.create_from_image(img)
            coin.add_child(spr)
            coin.position = Vector2(randf_range(80, 1200), randf_range(80, 640))
            coin.body_entered.connect(_on_coin_collected.bind(coin))
            add_child(coin)

        func _on_coin_collected(body: Node2D, coin: Area2D) -> void:
            if body is CharacterBody2D:
                score += 1
                ($HUD/Score as Label).text = "Score: %d   (WASD / الأسهم — اجمع الدوائر!)" % score
                coin.queue_free()
                _spawn_coin()
                # feedback: وميض قصير على الكاميرا (بداية الإحساس!)
                var cam := $Player/Camera as Camera2D
                var tw := cam.create_tween()
                tw.tween_property(cam, "zoom", Vector2(1.08, 1.08), 0.05)
                tw.tween_property(cam, "zoom", Vector2.ONE, 0.12)
    ''')

    print("✅ المشروع جاهز! افتحه بـ Godot 4 واضغط ▶ — أو: bash scripts/check.sh", root)

if __name__ == "__main__":
    main()
