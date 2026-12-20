# -*- coding: utf-8 -*-
# ===== MM v8: حركة لمس الاصابع + طقطقة (Finger Touch & Snap) =====
# يبني يداً مفصليه + يحرّكها بدقه: كل اصبع يلمس الابهام واحد واحد
# ثم طقطقة (snap) سريعه — ينفّذ داخل بلندر كولاب
# الفيديو يخرج تلقائياً الى /content/mm_ai_out/finger_touch.mp4
import bpy
import math
import os
from mathutils import Vector, Quaternion

OUT = "/content/mm_ai_out"
os.makedirs(OUT, exist_ok=True)
VIDEO = os.path.join(OUT, "finger_touch.mp4")

print("🤲 MM v8: بناء اليد + حركة لمس الاصابع...")

# ---------- تنظيف المشهد ----------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
             bpy.data.cameras, bpy.data.actions, bpy.data.curves):
    for d in list(coll):
        if d.users == 0:
            coll.remove(d)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 165
scene.render.fps = 30


# ---------- مواد ----------
def setin(b, key, val):
    inp = b.inputs.get(key)
    if inp is not None:
        try:
            inp.default_value = val
        except Exception:
            pass


mat = bpy.data.materials.new("Skin")
mat.use_nodes = True
b = mat.node_tree.nodes.get("Principled BSDF")
setin(b, "Base Color", (0.82, 0.58, 0.47, 1))
setin(b, "Roughness", 0.55)
setin(b, "Subsurface Weight", 0.08)
setin(b, "Subsurface", 0.08)


# ---------- مساعدات هندسية ----------
def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


def sphere(loc, r, name):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=12)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def cyl(p0, p1, r, name):
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    mid = (p0 + p1) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=mid, vertices=16)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.data.materials.append(mat)
    smooth(o)
    return o


def parent_keep(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


# ---------- اليد ----------
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.005))
palm = bpy.context.object
palm.name = "Palm"
palm.scale = (0.045, 0.017, 0.055)
bpy.ops.object.transform_apply(scale=True)
bev = palm.modifiers.new("bev", "BEVEL")
bev.width = 0.012
bev.segments = 3
palm.data.materials.append(mat)
smooth(palm)

root = bpy.data.objects.new("Root", None)
scene.collection.objects.link(root)
parent_keep(palm, root)


def finger(name, base, lengths, radii, base_dir=Vector((0, 0, 1))):
    """سلسلة مفاصل + قطع — كل مفصل يدور حول محور X المحلي (=دوران نحو الكف)"""
    joints = []
    pos = Vector(base)
    parent_obj = root
    d = Vector(base_dir).normalized()
    for i, L in enumerate(lengths):
        e = bpy.data.objects.new(name + "_J" + str(i), None)
        scene.collection.objects.link(e)
        e.location = pos
        parent_keep(e, parent_obj)
        e.rotation_mode = "QUATERNION"
        e.rotation_quaternion = Quaternion((1, 0, 0, 0))
        p1 = pos + d * L
        seg = cyl(pos, p1, radii[i], name + "_S" + str(i))
        parent_keep(seg, e)
        tip = sphere(p1, radii[i] * 1.08, name + "_K" + str(i))
        parent_keep(tip, e)
        joints.append(e)
        parent_obj = e
        pos = p1
    return joints


F = {}
F["index"] = finger("Index", (-0.032, 0, 0.055), (0.042, 0.027, 0.020), (0.0105, 0.0095, 0.0085))
F["middle"] = finger("Middle", (-0.010, 0, 0.057), (0.046, 0.029, 0.021), (0.011, 0.010, 0.009))
F["ring"] = finger("Ring", (0.012, 0, 0.055), (0.043, 0.027, 0.020), (0.0105, 0.0095, 0.0085))
F["pinky"] = finger("Pinky", (0.033, 0, 0.048), (0.033, 0.021, 0.018), (0.009, 0.0085, 0.0075))
TH = finger("Thumb", (-0.050, -0.004, -0.016), (0.038, 0.030), (0.012, 0.010),
            base_dir=Vector((-0.5, -0.28, 0.82)))


# ---------- حركات المفاصل ----------
def key_joints(joints, angles, frame):
    for e, ang in zip(joints, angles):
        e.rotation_quaternion = Quaternion((1, 0, 0), ang)
        e.keyframe_insert("rotation_quaternion", frame=frame)


OPEN = (0.0, 0.0, 0.0)
TOUCH = (0.85, 1.15, 0.85)          # قوس الاصبع عند اللمس
TH_TOUCH = (0.55, 0.75)             # الابهام يقابل الاصبع
TH_OPEN = (0.10, 0.05)

for name in F:
    key_joints(F[name], OPEN, 1)
key_joints(TH, TH_OPEN, 1)

# لمس متتابع: سبابة ← وسطى ← بنصر ← خنصر
seq = [("index", 25, 35, 48, 56), ("middle", 56, 62, 75, 82),
       ("ring", 82, 88, 101, 108), ("pinky", 108, 114, 127, 133)]
for name, f_open, f_touch, f_hold, f_out in seq:
    key_joints(F[name], OPEN, f_open)
    key_joints(F[name], TOUCH, f_touch)
    key_joints(F[name], TOUCH, f_hold)
    key_joints(F[name], OPEN, f_out)
    key_joints(TH, TH_TOUCH, f_touch)
    key_joints(TH, TH_TOUCH, f_hold)
    key_joints(TH, TH_OPEN, f_out)

# ---------- الطقطقة (Snap) ----------
# تجميع (133-140) ← اطلاق سريع (144) ← استقرار (150-165)
key_joints(F["middle"], (0.0, 0.0, 0.0), 133)
key_joints(F["middle"], (-0.45, -0.25, 0.0), 140)     # سحب للخلف
key_joints(TH, (0.15, 0.05), 133)
key_joints(TH, (-0.20, -0.10), 140)
key_joints(F["middle"], (1.25, 1.50, 1.10), 144)      # SNAP! يمرّ بجانب الابهام
key_joints(TH, (0.85, 1.00), 144)                     # الابهام يصفّق
key_joints(F["middle"], (0.35, 0.45, 0.35), 151)
key_joints(TH, (0.30, 0.40), 151)
key_joints(F["middle"], (0.10, 0.12, 0.10), 165)
key_joints(TH, (0.15, 0.15), 165)

# دوران خفيف لليد كلها (استعراض 3D) + اهتزازة الطقطقة
root.rotation_mode = "XYZ"
root.rotation_euler = (0, 0, -0.30)
root.keyframe_insert("rotation_euler", frame=1)
root.rotation_euler = (0, 0, 0.30)
root.keyframe_insert("rotation_euler", frame=85)
root.rotation_euler = (0, 0, -0.12)
root.keyframe_insert("rotation_euler", frame=140)
root.rotation_euler = (0, 0, 0.05)      # اهتزازة خفيفة مع الطقطقة
root.keyframe_insert("rotation_euler", frame=144)
root.rotation_euler = (0, 0, -0.10)
root.keyframe_insert("rotation_euler", frame=165)

# خطية (سريعة) لاطارات الطقطقة = حركة حاده!
for ob in bpy.data.objects:
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                if 138 <= kp.co[0] <= 152:
                    kp.interpolation = "LINEAR"

# ---------- الاستوديو ----------
bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -0.09))
floor = bpy.context.object
floor.name = "Floor"
fm = bpy.data.materials.new("FloorM")
fm.use_nodes = True
fb = fm.node_tree.nodes.get("Principled BSDF")
setin(fb, "Base Color", (0.10, 0.10, 0.11, 1))
setin(fb, "Roughness", 0.8)
floor.data.materials.append(fm)

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
wbg = world.node_tree.nodes.get("Background")
wbg.inputs[0].default_value = (0.03, 0.03, 0.035, 1)
wbg.inputs[1].default_value = 1.0


def area(name, loc, energy, size):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = size
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    scene.collection.objects.link(ob)
    ob.rotation_euler = (Vector((0, 0, 0.04)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area("Key", (0.22, -0.28, 0.30), 45, 0.35)
area("Fill", (-0.30, -0.20, 0.12), 16, 0.45)
area("Rim", (0.0, 0.30, 0.32), 28, 0.30)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 60
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0.015, -0.42, 0.085)
cam.rotation_euler = (Vector((-0.012, 0, 0.045)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# ---------- الرسم ----------
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.filepath = VIDEO

# GPU ان وجد
try:
    scene.cycles.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("CUDA", "OPTIX", "HIP", "METAL"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                print("🎮 GPU:", dev_type)
                break
        except Exception:
            pass
except Exception:
    print("🖥️ CPU mode")

print("🎬 ارسم 165 اطار (قد ياخذ دقائق)...")
bpy.ops.render.render(animation=True)
print("MM_DONE finger_touch")
print("MM_VIDEO|/content/mm_ai_out/finger_touch.mp4")
