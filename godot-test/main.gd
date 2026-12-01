extends Node3D

# Beauty-upgraded Godot 3D scene: a real torus KNOT (p=2, q=3 trefoil)
# built procedurally as an ArrayMesh with a parallel-transport tube
# frame (seamless closure via distributed twist correction), bright gold
# metal fed by a warm procedural sky for reflections, plus a glowing
# core sphere as the one bright focal point. One full Y turn in 900
# frames = exact 15 s loop at 60 fps.

@onready var knot: MeshInstance3D = $Knot

func _build_torus_knot(p: int, q: int, scale: float, tube_r: float, tubular: int, radial: int) -> ArrayMesh:
	# Centreline points of the (p, q) torus knot.
	var points := PackedVector3Array()
	points.resize(tubular)
	for i in range(tubular):
		var t := TAU * float(i) / float(tubular)
		var a := 2.0 + cos(q * t)
		points[i] = Vector3(a * cos(p * t), a * sin(p * t), sin(q * t)) * scale
	# Tangents (central difference, closed loop).
	var tangents := PackedVector3Array()
	tangents.resize(tubular)
	for i in range(tubular):
		var prev := points[(i - 1 + tubular) % tubular]
		var nxt := points[(i + 1) % tubular]
		tangents[i] = (nxt - prev).normalized()
	# Parallel-transport normals (twist-free along the curve).
	var normals := PackedVector3Array()
	normals.resize(tubular)
	var ref := Vector3(0, 1, 0)
	if absf(tangents[0].y) > 0.9:
		ref = Vector3(1, 0, 0)
	normals[0] = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
	for i in range(1, tubular):
		normals[i] = (normals[i - 1] - tangents[i] * normals[i - 1].dot(tangents[i])).normalized()
	# Closure: transport the last normal one step further and measure
	# its angle against normals[0] around tangents[0]; distribute that
	# twist evenly over the loop so the tube closes seamlessly.
	var n_end := (normals[tubular - 1] - tangents[0] * normals[tubular - 1].dot(tangents[0])).normalized()
	var twist := atan2(normals[0].cross(n_end).dot(tangents[0]), normals[0].dot(n_end))
	# Tube vertices, normals (radial) and UVs.
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var uvs := PackedVector2Array()
	verts.resize(tubular * radial)
	norms.resize(tubular * radial)
	uvs.resize(tubular * radial)
	for i in range(tubular):
		var n_i := normals[i].rotated(tangents[i], twist * float(i) / float(tubular))
		var b_i := tangents[i].cross(n_i)
		for j in range(radial):
			var ang := TAU * float(j) / float(radial)
			var dir := n_i * cos(ang) + b_i * sin(ang)
			var idx := i * radial + j
			verts[idx] = points[i] + dir * tube_r
			norms[idx] = dir
			uvs[idx] = Vector2(float(i) / float(tubular) * 6.0, float(j) / float(radial))
	# Indices. d/di x d/dtheta = -outward normal, so triangles are
	# ordered (a, d, b) / (b, d, c) to face outward.
	var indices := PackedInt32Array()
	for i in range(tubular):
		var i2 := (i + 1) % tubular
		for j in range(radial):
			var j2 := (j + 1) % radial
			var a := i * radial + j
			var b := i2 * radial + j
			var c := i2 * radial + j2
			var d := i * radial + j2
			indices.append_array([a, d, b, b, d, c])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh

func _ready() -> void:
	# Trefoil knot v4: REVERT to v2 geometry — scale 0.5, tube 0.28.
	# The user rejected v3 (tube 0.40 was too thick; v2 was better).
	# v3's mistake was treating the flaw as a thickness problem; the
	# real flaw is LIGHTING: inner-curvature faces mirror the black
	# background and read as hollow pipe. That is fixed in main.tscn
	# (InnerLight energy up, roughness up, metallic down), NOT here.
	knot.mesh = _build_torus_knot(2, 3, 0.5, 0.28, 360, 20)
	# Tilt so the Y-spin is visible (a flat knot spinning on its own
	# axis looks static). Rotation returns exactly after one full turn.
	knot.rotation.x = 0.6
	$KeyLight.rotation_degrees = Vector3(-40, 35, 0)
	$RimLight.rotation_degrees = Vector3(-25, -140, 0)

func _process(delta: float) -> void:
	# One whole turn per 15 s loop. In Movie Maker mode delta is fixed
	# at 1/60, so after 900 frames rotation.y has advanced exactly TAU.
	knot.rotation.y += TAU * delta / 15.0
