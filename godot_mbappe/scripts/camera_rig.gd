extends Node3D
## Third-person camera: spring-arm follow with swipe orbit,
## auto-align behind the player when the user stops touching the camera.

@export var follow_height: float = 1.3
@export var follow_speed: float = 8.0
@export var min_pitch: float = -0.55
@export var max_pitch: float = 0.35
@export var auto_align_speed: float = 1.2

var orbit_yaw: float = PI      # start behind the player (player faces -Z)
var orbit_pitch: float = -0.18

var _manual_time: float = 99.0

@onready var spring: SpringArm3D = $SpringArm


func _ready() -> void:
	add_to_group("camera_rig")
	$SpringArm/Camera.add_to_group("game_camera")
	spring.spring_length = 4.2
	spring.margin = 0.25


func _process(delta: float) -> void:
	_manual_time += delta
	var player := get_tree().get_first_node_in_group("player")
	if player is Node3D:
		var target_pos: Vector3 = player.global_position + Vector3(0.0, follow_height, 0.0)
		global_position = global_position.lerp(target_pos, 1.0 - exp(-follow_speed * delta))
		# Auto-align behind the player after 2s without manual camera input.
		if _manual_time > 2.0 and player is CharacterBody3D:
			var speed := Vector2(player.velocity.x, player.velocity.z).length()
			if speed > 1.0:
				var model_pivot: Node3D = player.get_node_or_null("ModelPivot")
				if model_pivot != null:
					var behind: float = model_pivot.rotation.y + PI
					orbit_yaw = lerp_angle(orbit_yaw, behind, 1.0 - exp(-auto_align_speed * delta))
	rotation.y = orbit_yaw
	spring.rotation = Vector3(orbit_pitch, PI, 0.0)


## Called by TouchUI on right-side screen drags.
func orbit(delta_x: float, delta_y: float) -> void:
	_manual_time = 0.0
	orbit_yaw -= delta_x * 0.006
	orbit_pitch = clampf(orbit_pitch - delta_y * 0.004, min_pitch, max_pitch)


## Called by the CAM button.
func zoom_toggle() -> void:
	if spring.spring_length < 5.0:
		spring.spring_length = 6.8
	else:
		spring.spring_length = 4.2
