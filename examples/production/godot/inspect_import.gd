extends RefCounted
## Measurements from the imported Godot nodes/resources, not from the glTF JSON.

static func xyz(v: Vector3) -> Array:
	return [v.x, v.y, v.z]


static func xyzw(q: Quaternion) -> Array:
	return [q.x, q.y, q.z, q.w]


static func rotation(node: Node3D) -> Quaternion:
	return node.global_transform.basis.orthonormalized().get_rotation_quaternion()


static func record_material(mat: Material, materials: Dictionary, textures: Dictionary) -> void:
	if mat == null or materials.has(mat.get_instance_id()):
		return
	var entry := {"name": mat.resource_name, "type": mat.get_class(), "unshaded": false}
	if mat is BaseMaterial3D:
		var standard := mat as BaseMaterial3D
		entry.unshaded = standard.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED
		entry.albedo_hex_property = standard.albedo_color.to_html(false)
		for slot in BaseMaterial3D.TEXTURE_MAX:
			var texture := standard.get_texture(slot)
			if texture != null:
				textures[texture.get_instance_id()] = [texture.get_width(), texture.get_height()]
	materials[mat.get_instance_id()] = entry


static func inventory(actor: Node3D, head: Node3D, thin: MeshInstance3D, wide: MeshInstance3D) -> Dictionary:
	var mats := {}
	var textures := {}
	var nodes := actor.find_children("*", "MeshInstance3D", true, false)
	var low := Vector3(INF, INF, INF)
	var high := -low
	var mark_min_z := {}
	var mark_tri := {}
	var triangles := 0
	var surfaces := 0
	var other_surfaces := 0
	for item in nodes:
		var instance := item as MeshInstance3D
		var mesh := instance.mesh as ArrayMesh
		if mesh == null:
			other_surfaces += 1
			continue
		var ntri := 0
		var min_z := INF
		for s in mesh.get_surface_count():
			surfaces += 1
			if mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
				other_surfaces += 1
				continue
			var indexed := mesh.surface_get_array_index_len(s)
			var count := indexed if indexed > 0 else mesh.surface_get_array_len(s)
			ntri += floori(count / 3.0)
			var vertices: PackedVector3Array = mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
			for v in vertices:
				var p := instance.global_transform * v
				low = low.min(p)
				high = high.max(p)
				min_z = minf(min_z, p.z)
			record_material(instance.get_active_material(s), mats, textures)
		triangles += ntri
		if instance == thin or instance == wide:
			mark_min_z[instance.name] = min_z
			mark_tri[instance.name] = ntri
	var config := ConfigFile.new()
	config.load("res://Courier.glb.import")
	return {
		"sha256": FileAccess.get_sha256("res://Courier.glb"),
		"world_min_m": xyz(low), "world_max_m": xyz(high),
		"root_name": str(head.get_parent().name), "root_pivot_m": xyz(head.get_parent_node_3d().global_position),
		"head_pivot_m": xyz(head.global_position), "mark_min_z_m": mark_min_z,
		"mark_parented_to_head": thin.get_parent() == head and wide.get_parent() == head,
		"distinct_mark_meshes": thin.mesh != wide.mesh, "mark_triangles": mark_tri,
		"mesh_instances": nodes.size(), "surfaces": surfaces, "unsupported_surfaces": other_surfaces,
		"base_triangles_both_variants": triangles,
		"generate_mesh_lods": config.get_value("params", "meshes/generate_lods", true),
		"materials": mats.values(), "unique_texture_sizes_px": textures.values(),
	}


static func sample_action(player: AnimationPlayer, action: StringName, head: Node3D, mark: MeshInstance3D) -> Dictionary:
	# Manual mixer: drawing more frames cannot advance the pose between shots.
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.play(action)
	player.advance(0)
	var clip := player.get_animation(action)
	var tracks: Array = []
	for i in clip.get_track_count():
		tracks.append(str(clip.track_get_path(i)))
	var first_q := Quaternion.IDENTITY
	var first_p := Vector3.ZERO
	var first_mark := Vector3.ZERO
	var max_turn := 0.0
	var pivot_travel := 0.0
	var mark_travel := 0.0
	var samples: Array = []
	for i in 9:
		var t := clip.length * i / 8.0
		player.seek(t, true)
		var q := rotation(head)
		var p := head.global_position
		var mark_p := mark.global_transform * mark.get_aabb().get_center()
		if i == 0:
			first_q = q
			first_p = p
			first_mark = mark_p
		max_turn = maxf(max_turn, rad_to_deg(first_q.angle_to(q)))
		pivot_travel = maxf(pivot_travel, p.distance_to(first_p))
		mark_travel = maxf(mark_travel, mark_p.distance_to(first_mark))
		samples.append({"t_s": t, "head_q_xyzw": xyzw(q), "pivot_m": xyz(p), "mark_center_m": xyz(mark_p)})
	player.seek(0.0, true)
	return {
		"name": str(action), "available": Array(player.get_animation_list()), "length_s": clip.length,
		"tracks": tracks, "samples": samples, "max_head_turn_deg": max_turn,
		"max_pivot_travel_m": pivot_travel, "max_mark_travel_m": mark_travel, "capture_time_s": 0.0,
	}
