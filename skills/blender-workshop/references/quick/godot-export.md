# Prove a Blender asset from the Godot player camera

**Action:** Export the intended meshes and named clips as a GLB. Keep metres, pivot, contact and authored face marks explicit. In Godot, instance the imported scene next to a scale cue, then play or seek the imported clip from the active game camera at the delivery resolution. Check default imported materials before adding overrides.

**Pass:** Check bounds and facing, one transformed pose, UV/palette or PBR maps, and the near/far silhouette on the actual renderer. glTF carries standard mesh, animation and [supported materials/textures](https://docs.blender.org/manual/en/4.5/addons/import_export/scene_gltf2.html#materials), not a Blender Shader-to-RGB graph, drivers or screen-space ink. Use unlit color/texture for a deliberately fixed palette; for moving face bands export the data mask and rebuild the light/threshold logic in Godot. Compare unmodified import with the override under the same light and angle.

**If it fails:** Isolate transforms, animation and materials in that order. [Automatic mesh LOD](https://docs.godotengine.org/en/4.5/tutorials/3d/mesh_lod.html) simplifies imported geometry; [visibility ranges](https://docs.godotengine.org/en/4.5/tutorials/3d/visibility_ranges.html) switch authored variants. Disable one at a time when testing a disappearing stroke. A Blender render is not an import test.
