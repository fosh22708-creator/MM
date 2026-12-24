extends Node3D
## Professional PES/Konami chase camera: always behind the player.
## Placement is spring-arm based; AIM is forced with look_at() at the
## player's chest every frame — so the player is ALWAYS in frame.
## The spring arm collides with walls (layer 4) only, never the ground.

@export var follow_height: float = 1.25
@export var follow_speed: float = 6.0
@export var camera_distance: float = 2.8
@export var camera_pitch: float = -0.30
@export var align_speed: float = 0.0
@export var aim_height: float = 1.0

var orbit_yaw: float = 0.0

@onready var spring: SpringArm3D = $SpringArm
@onready var cam: Camera3D = $SpringArm/Camera


func apply_live() -> void:
	# Called by the AI Link runtime client after changing exports.
	spring.spring_length = camera_distance
	spring.collision_mask = 4


func _ready() -> void:
	add_to_group("camera_rig")
	cam.add_to_group("game_camera")
	# Camera computes its own position each frame (documented fix):
	# turn OFF interpolation on the rig and read the player's
	# INTERPOLATED transform instead of the raw one = no tremor.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	spring.spring_length = camera_distance
	spring.margin = 0.3
	spring.collision_mask = 0  # never collide = never snag/squash the camera
	cam.near = 0.3  # depth precision - no z-fighting ever
	cam.far = 50000.0  # the stadium sky dome reaches ~16 km


func _process(delta: float) -> void:
	var player := get_tree().get_first_node_in_group("player")
	if not (player is Node3D):
		return
	# get_global_transform_interpolated() = the player's TRUE drawn position
	# (documented anti-jitter fix when physics interpolation is enabled).
	var it: Transform3D = (player as Node3D).get_global_transform_interpolated()
	var target_pos: Vector3 = it.origin + Vector3(0.0, follow_height, 0.0)
	global_position = global_position.lerp(target_pos, 1.0 - exp(-follow_speed * delta))
	# Settle behind the player's facing (PES chase behaviour).
	var model_pivot: Node3D = player.get_node_or_null("ModelPivot")
	if model_pivot != null:
		# Camera sits on the -Z side of the model; matching the model yaw
		# puts it exactly behind. (+PI here reverses it — the orbit bug!)
		orbit_yaw = lerp_angle(orbit_yaw, model_pivot.rotation.y, 1.0 - exp(-align_speed * delta))
	rotation.y = orbit_yaw
	spring.rotation = Vector3(camera_pitch, PI, 0.0)
	# Deterministic aim: the player is ALWAYS in the middle of the frame.
	cam.look_at(it.origin + Vector3(0.0, aim_height, 0.0), Vector3.UP)
