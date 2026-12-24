# MM v11: preview of the Godot game scene (field + Mbappe run) as a concept render.
# Usage: LD_LIBRARY_PATH=/home/user/MM/.xlibs python3 blender_ai/preview_field.py
import bpy
import math
import os
from mathutils import Vector

ROOT = os.environ.get("MM_ROOT", "/home/user/MM")
OUT = os.path.join(ROOT, "godot_mbappe", "preview_field.png")

# ---- clean scene ----
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- import Mbappe GLB (has Run animation) ----
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "google_drive", "player_110718_mbappe.glb"))
# set a mid-run pose
if scene.animation_data is not None and scene.animation_data.action is not None:
    pass
# imported actions on objects:
for act in bpy.data.actions:
    if "run" in act.name.lower():
        for ob in bpy.data.objects:
            if ob.animation_data is None:
                ob.animation_data_create()
            ob.animation_data.action = act
        scene.frame_set(6)
        break

# collect model root to place at origin
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in meshes:
    o.select_set(False)


def mat(name, color, rough=0.9, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return m


grass = mat("grass", (0.07, 0.32, 0.09))
white = mat("white", (0.85, 0.85, 0.85))
grey = mat("grey", (0.42, 0.45, 0.48))


def box(name, size, loc, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(material)
    return o


# ground
box("Ground", (160, 160, 0.4), (0, 0, -0.2), grass)
# lines
box("Halfway", (0.35, 90, 0.05), (0, 0, 0.02), white)
for seg in range(48):
    a0 = seg / 48 * 2 * math.pi
    a1 = (seg + 1) / 48 * 2 * math.pi
    mid = ((a0 + a1) / 2)
    x, y = math.cos(mid) * 9, math.sin(mid) * 9
    ln = math.hypot(math.cos(a1) * 9 - math.cos(a0) * 9, math.sin(a1) * 9 - math.sin(a0) * 9)
    o = box(f"ring{seg}", (ln + 0.15, 0.4, 0.05), (x, y, 0.02), white)
    o.rotation_euler = (0, 0, math.atan2(math.sin(a1) - math.sin(a0), math.cos(a1) - math.cos(a0)))
# goals
for gy in (-45, 45):
    for gx in (-3.66, 3.66):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=2.4, location=(gx, gy, 1.2))
        bpy.context.object.data.materials.append(white)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=7.32, location=(0, gy, 2.34))
    bar = bpy.context.object
    bar.rotation_euler = (0, math.pi / 2, 0)
    bar.data.materials.append(white)
# stands
box("StandN", (120, 12, 14), (0, -62, 7), grey)
box("StandS", (120, 12, 14), (0, 62, 7), grey)
box("StandW", (12, 120, 14), (-62, 0, 7), grey)
box("StandE", (12, 120, 14), (62, 0, 7), grey)

# ---- sky + sun ----
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.55, 0.9, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene.world = world
bpy.ops.object.light_add(type="SUN", location=(20, -30, 40))
sun = bpy.context.object
sun.data.energy = 4.0
sun.rotation_euler = (math.radians(48), 0, math.radians(30))

# ---- camera 3/4 like the game ----
bpy.ops.object.camera_add(location=(4.2, -6.2, 2.4))
cam = bpy.context.object
cam.data.lens = 32
target = Vector((0, 0, 1.0))
d = target - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# ---- render ----
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("MM_PREVIEW|", OUT)
