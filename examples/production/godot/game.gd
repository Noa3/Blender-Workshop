extends Node3D

const Inspect := preload("res://inspect_import.gd")
const Pixels := preload("res://native_pixels.gd")
const ASSET := "res://Courier.glb"
const NEAR_Z := 1.23
const FAR_Z := 8.0
const MARK_SWITCH_M := 6.0

@onready var camera: Camera3D = $GameCamera
var action: StringName = &"HeadTurn"
var actor: Node3D
var player: AnimationPlayer
var head: Node3D
var thin: MeshInstance3D
var wide: MeshInstance3D
var out := ""
var report := {"shots": {}, "pixels": {}}
var frames := {}


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--action="):
			action = StringName(arg.trim_prefix("--action="))
		elif arg.begins_with("--capture="):
			out = arg.trim_prefix("--capture=")
	var scene := load(ASSET) as PackedScene
	if scene == null:
		fail("not an imported PackedScene: " + ASSET)
		return
	actor = scene.instantiate() as Node3D
	add_child(actor)
	var available: Array = []
	for node in actor.find_children("*", "AnimationPlayer", true, false):
		var candidate := node as AnimationPlayer
		available.append_array(candidate.get_animation_list())
		if candidate.has_animation(action):
			if player != null:
				fail("multiple players own action '%s'" % action)
				return
			player = candidate
	if player == null:
		fail("missing action '%s'; imported actions: %s" % [action, available])
		return
	if "--probe" in OS.get_cmdline_user_args():
		print("Imported action: ", action)
		get_tree().quit()
		return
	if DisplayServer.get_name().to_lower() == "headless":
		fail("dummy/headless is not a visual renderer")
		return
	head = actor.find_child("Head", true, false) as Node3D
	thin = actor.find_child("FaceContour", true, false) as MeshInstance3D
	wide = actor.find_child("FaceContourFar", true, false) as MeshInstance3D
	if head == null or thin == null or wide == null or thin.mesh == null or wide.mesh == null:
		fail("need the imported Head pivot and both FaceContour / FaceContourFar meshes")
		return
	report.animation = Inspect.sample_action(player, action, head, thin)
	report.asset = Inspect.inventory(actor, head, thin, wide)
	report.engine = {
		"version": Engine.get_version_info().string, "display": DisplayServer.get_name(),
		"renderer": RenderingServer.get_current_rendering_method(),
		"driver": RenderingServer.get_current_rendering_driver_name(), "adapter": RenderingServer.get_video_adapter_name(),
		"msaa_3d_enum": get_viewport().msaa_3d,
	}
	if out.is_empty():
		place_camera("far")
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE
		player.play(action)
		return
	await capture_series()


func place_camera(setting: String) -> void:
	var top: float = report.asset.world_max_m[1]
	var foot: float = report.asset.world_min_m[1]
	var aim_y := (foot + top) * 0.5 if setting == "far" else (head.global_position.y + top) * 0.5 - 0.055
	camera.position = Vector3(0, aim_y, FAR_Z if setting == "far" else NEAR_Z)
	camera.look_at(Vector3(0, aim_y, 0), Vector3.UP)
	camera.make_current()
	set_marks("auto")


func set_marks(mode: String) -> void:
	if mode == "auto":
		mode = "wide" if camera.global_position.z >= MARK_SWITCH_M else "thin"
	thin.visible = mode == "thin"
	wide.visible = mode == "wide"


func _unhandled_key_input(event: InputEvent) -> void:
	if not out.is_empty() or thin == null or not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.physical_keycode:
		KEY_N: place_camera("near")
		KEY_F: place_camera("far")
		KEY_T: set_marks("thin")
		KEY_R:
			player.play(action)
			player.seek(0, true)


func camera_state() -> Dictionary:
	var size: Vector2 = get_viewport().get_visible_rect().size
	return {
		"active": camera.is_current() and get_viewport().get_camera_3d() == camera,
		"camera_path": str(camera.get_path()), "camera_m": Inspect.xyz(camera.global_position),
		"camera_q_xyzw": Inspect.xyzw(Inspect.rotation(camera)), "vertical_fov_deg": camera.fov,
		"clip_m": [camera.near, camera.far], "keep_height": camera.keep_aspect == Camera3D.KEEP_HEIGHT,
		"viewport_px": [int(size.x), int(size.y)], "pose_s": player.current_animation_position,
		"head_q_xyzw": Inspect.xyzw(Inspect.rotation(head)), "head_pivot_m": Inspect.xyz(head.global_position),
	}


func mark_roi() -> Array:
	# Independent spatial control: both authored AABBs projected by this camera, plus 2 AA pixels.
	var low := Vector2(INF, INF)
	var high := -low
	for mark: MeshInstance3D in [thin, wide]:
		for i in 8:
			var p := camera.unproject_position(mark.global_transform * mark.get_aabb().get_endpoint(i))
			low = low.min(p)
			high = high.max(p)
	var lo := Vector2i(low.floor()) - Vector2i(2, 2)
	var hi := Vector2i(high.ceil()) + Vector2i(2, 2)
	return [lo.x, lo.y, hi.x-lo.x+1, hi.y-lo.y+1]


func take(key: String, filename: String) -> bool:
	for i in 2:
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty() or image.get_size() != Vector2i(640, 360):
		fail("no 640x360 native game frame: " + key)
		return false
	image.convert(Image.FORMAT_RGB8)
	if image.save_webp(out.path_join(filename), false) != OK:
		fail("could not save lossless image: " + filename)
		return false
	frames[key] = image
	report.shots[key] = {
		"image": filename, "state": camera_state(), "thin": thin.is_visible_in_tree(), "wide": wide.is_visible_in_tree(),
		"projected_mark_roi_xywh": mark_roi(), "subject_box_xywh": Pixels.measure(image).box_xywh_at_24,
	}
	return true


func capture_series() -> void:
	place_camera("near")
	if not await take("near_thin", "godot-near-thin.webp"): return
	set_marks("none")
	if not await take("near_none", "control-near-none.webp"): return
	set_marks("thin")
	var imported := thin.get_active_material(0) as BaseMaterial3D
	if imported == null:
		fail("thin mark has no imported BaseMaterial3D")
		return
	var original_override := thin.get_surface_override_material(0)
	var probe := imported.duplicate() as BaseMaterial3D
	probe.albedo_color = Color.MAGENTA
	thin.set_surface_override_material(0, probe)
	report.material_probe = {"surface": str(thin.get_path()) + ":0", "property": "albedo_color",
		"imported_hex": imported.albedo_color.to_html(false), "override_hex": probe.albedo_color.to_html(false)}
	if not await take("near_material", "control-near-material.webp"): return
	thin.set_surface_override_material(0, original_override)
	# Add a front-facing key after the palette override has been removed. The
	# Blender head-local face driver is deliberately absent in this flat export.
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = Vector3(-25, -35, 0)
	lamp.light_energy = 2.0
	add_child(lamp)
	if not await take("near_light", "control-near-light.webp"): return
	var has_property := false
	for property in head.get_property_list():
		if property.name == &"EdgeSoftness":
			has_property = true
	report.relight = {"key_energy": lamp.light_energy, "key_ray_direction": Inspect.xyz(-lamp.global_basis.z),
		"same_rgb8": frames.near_light.get_data() == frames.near_thin.get_data(),
		"head_has_EdgeSoftness_property": has_property, "head_has_EdgeSoftness_metadata": head.has_meta("EdgeSoftness")}
	remove_child(lamp)
	lamp.queue_free()
	place_camera("far")
	if not await take("far_wide", "godot-far-wide.webp"): return
	set_marks("thin")
	if not await take("far_thin", "godot-far-thin.webp"): return
	set_marks("none")
	if not await take("far_none", "control-far-none.webp"): return
	for pair in [["near_thin_vs_none", "near_thin", "near_none"], ["far_thin_vs_none", "far_thin", "far_none"],
			["far_wide_vs_none", "far_wide", "far_none"], ["far_wide_vs_thin", "far_wide", "far_thin"],
			["near_material_vs_import", "near_material", "near_thin"]]:
		report.pixels[pair[0]] = Pixels.measure(frames[pair[1]], frames[pair[2]])
	report.mark_switch_distance_m = MARK_SWITCH_M
	var file := FileAccess.open(out.path_join("native.json"), FileAccess.WRITE)
	if file == null:
		fail("could not write native.json")
		return
	file.store_string(JSON.stringify(report, "  ", true, true) + "\n")
	file.close()
	print("Native camera capture complete")
	get_tree().quit()


func fail(message: String) -> void:
	printerr("Courier check: ", message)
	get_tree().quit(1)
