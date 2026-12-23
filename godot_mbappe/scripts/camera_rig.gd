extends Node3D
## Professional PES-style chase camera: always behind the player,
## fixed height and distance, smooth auto-follow. No manual controls.
## The spring arm only collides with walls (layer 4) so the ground
## can never squash the camera into the player (the "first person" bug).

@export var follow_height: float = 1.3
@export var follow_speed: float = 6.0
@export var camera_distance: float = 6.2
@export var camera_pitch: float = -0.30
@export var align_speed: float = 3.2

var orbit_yaw: float = PI

@onready var spring: SpringArm3D = $SpringArm


func _ready() -> void:
	add_to_group("camera_rig")
	$SpringArm/Camera.add_to_group("game_camera")
	spring.spring_length = camera_distance
	spring.margin = 0.3
	spring.collision_mask = 4  # walls only — never the ground


func _process(delta: float) -> void:
	var player := get_tree().get_first_node_in_group("player")
	if player is Node3D:
		var target_pos: Vector3 = player.global_position + Vector3(0.0, follow_height, 0.0)
		global_position = global_position.lerp(target_pos, 1.0 - exp(-follow_speed * delta))
		# Always settle behind the player's facing direction (PES chase cam).
		var model_pivot: Node3D = player.get_node_or_null("ModelPivot")
		if model_pivot != null:
			var behind: float = model_pivot.rotation.y + PI
			orbit_yaw = lerp_angle(orbit_yaw, behind, 1.0 - exp(-align_speed * delta))
	rotation.y = orbit_yaw
	spring.rotation = Vector3(camera_pitch, PI, 0.0)
