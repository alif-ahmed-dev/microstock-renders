extends Node3D

@onready var knot: MeshInstance3D = $Knot

func _ready() -> void:
	# Tilt so the Y-spin is visible (a flat torus spinning on its own
	# axis looks static). Rotation returns exactly after one full turn.
	knot.rotation.x = 0.6
	$KeyLight.rotation_degrees = Vector3(-40, 35, 0)
	$RimLight.rotation_degrees = Vector3(-25, -140, 0)

func _process(delta: float) -> void:
	# One whole turn per 15 s loop. In Movie Maker mode delta is fixed
	# at 1/60, so after 900 frames rotation.y has advanced exactly TAU.
	knot.rotation.y += TAU * delta / 15.0
