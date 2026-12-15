# -*- coding: utf-8 -*-
# ===== أمر MM — ينفّذ داخل بلندر مباشرة (يحدّثه MM وتشوفه امامك) =====
# المشهد الترحيبي: يثبت ان الذكاء الاصطناعي يتحكم ببلندر امامك مباشرة
import bpy
import math

# مسح المشهد
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# ---------- الأرضية ----------
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "AI_Floor"
m = bpy.data.materials.new("FloorMat")
m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.07, 0.08, 0.11, 1)
b.inputs["Roughness"].default_value = 0.2
floor.data.materials.append(m)

# ---------- سوزان (القرد الشهير) — معدني أحمر + تفاصيل عالية ----------
bpy.ops.mesh.primitive_monkey_add(size=2.2, location=(0, 0, 1.6))
suz = bpy.context.object
suz.name = "AI_Suzanne"
suz.rotation_euler = (math.radians(8), 0, math.radians(-18))
sub = suz.modifiers.new("Subsurf", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
m = bpy.data.materials.new("RedMetal")
m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.85, 0.06, 0.07, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.18
suz.data.materials.append(m)

# ---------- حلقة ذهبية ----------
bpy.ops.mesh.primitive_torus_add(major_radius=1.6, minor_radius=0.28,
                                 location=(0, 3.2, 1.7),
                                 rotation=(math.radians(90), 0, 0))
tor = bpy.context.object
tor.name = "AI_GoldRing"
m = bpy.data.materials.new("Gold")
m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (1.0, 0.72, 0.18, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.12
tor.data.materials.append(m)

# ---------- نص متوهج ----------
bpy.ops.object.text_add(location=(-4.2, -2.2, 0.05))
txt = bpy.context.object
txt.name = "AI_Text"
txt.data.body = "MM AI LIVE"
txt.data.extrude = 0.08
txt.data.size = 1.15
m = bpy.data.materials.new("Neon")
m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.0, 0.85, 1.0, 1)
b.inputs["Emission Color"].default_value = (0.0, 0.85, 1.0, 1)
b.inputs["Emission Strength"].default_value = 4.0
txt.data.materials.append(m)

# ---------- الإضاءة ----------
bpy.ops.object.light_add(type="SUN", location=(6, -6, 10))
sun = bpy.context.object
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(35))

bpy.ops.object.light_add(type="AREA", location=(-5, -4, 6))
area = bpy.context.object
area.data.energy = 900
area.data.size = 6
area.rotation_euler = (math.radians(45), 0, math.radians(-40))

# ---------- الكاميرا ----------
bpy.ops.object.camera_add(location=(7.2, -9.5, 5.2),
                          rotation=(math.radians(66), 0, math.radians(37)))
cam = bpy.context.object
bpy.context.scene.camera = cam

# خلفية داكنة
world = bpy.context.scene.world
if world is None:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.02, 0.025, 0.05, 1)
    bg.inputs[1].default_value = 0.6

# عرض المشهد: وضع MATERIAL + منظور الكاميرا
for area2 in bpy.context.screen.areas:
    if area2.type == "VIEW_3D":
        area2.spaces[0].shading.type = "MATERIAL"
        area2.spaces[0].region_3d.view_perspective = "CAMERA"

print("🎬 المشهد الترحيبي جاهز — الذكاء الاصطناعي يعمل امامك!")
