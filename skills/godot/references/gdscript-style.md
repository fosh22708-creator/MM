# GDScript 4 style & pitfalls (quick reference)

## Typed everything
```gdscript
extends CharacterBody2D
signal damaged(amount: int)

@export var speed: float = 280.0
@onready var sprite: Sprite2D = $Sprite2D

func _physics_process(delta: float) -> void:
    var dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
    velocity = dir * speed
    move_and_slide()
```

## Godot 3 → 4 traps (always use the 4.x column)
| Godot 3 ❌ | Godot 4 ✅ |
|---|---|
| `export var x = 1` | `@export var x: int = 1` |
| `onready var s = $S` | `@onready var s: Sprite2D = $S` |
| `yield(t, "timeout")` | `await t.timeout` |
| `move_and_slide(vel)` | `velocity = vel` then `move_and_slide()` |
| `KinematicBody2D` | `CharacterBody2D` |
| `instance()` | `instantiate()` |
| `rand_range(a,b)` | `randf_range(a,b)` |
| `OS.window_fullscreen` | `DisplayServer.window_set_mode(...)` |

## Signals (prefer over direct calls)
```gdscript
signal hit(damage: int)
# emitter:
hit.emit(10)
# receiver (in _ready):
player.hit.connect(_on_player_hit)
func _on_player_hit(damage: int) -> void: ...
```

## Self-binding input (zero-config projects)
```gdscript
func _ensure_action(action: StringName, keys: Array) -> void:
    if not InputMap.has_action(action):
        InputMap.add_action(action)
    for k: int in keys:
        var ev := InputEventKey.new()
        ev.physical_keycode = k
        InputMap.action_add_event(action, ev)
```

## Juice: trauma shake (Camera2D)
```gdscript
var trauma: float = 0.0
func add_trauma(amount: float) -> void:
    trauma = min(trauma + amount, 1.0)
func _process(delta: float) -> void:
    trauma = max(trauma - delta * 1.5, 0.0)
    var shake := trauma * trauma
    offset = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * 40.0 * shake
```

## Hit-stop (game feel)
```gdscript
func hit_stop(ms: int) -> void:
    get_tree().paused = true
    await get_tree().create_timer(ms / 1000.0, true, false, true).timeout
    get_tree().paused = false
```
(Use `PROCESS_MODE_ALWAYS` on nodes that must animate while paused.)

## Common crashes to avoid
- `queue_free()` during signal emission of the freed node → defer with `call_deferred`.
- `await` in `_ready` of a node freed early → guard with `is_instance_valid`.
- Integer division: `5 / 2 == 2` → write `5.0 / 2.0`.
- Reading `Input` in `_process` for movement → use `_physics_process`.
