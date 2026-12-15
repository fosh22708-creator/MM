# -*- coding: utf-8 -*-
# ===== أمر MM: فيراري حقيقية عالية المضلعات (358,788 مضلع) في مشهد استوديو =====
# ينفّذ داخل بلندر كولاب مباشرة — العين تسحبه من المستودع
import bpy
import math
import os
import glob

# ---------- 1) مسح المشهد ----------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# ---------- 2) ايجاد الموديل الحقيقي (ليس مربعات!) ----------
paths = [
    "/content/mm-ai-watch/game/realdrive3d/assets/car.glb",
    "/content/MM-arena-675f5065-mm/game/realdrive3d/assets/car.glb",
]
paths += glob.glob("/content/**/car.glb", recursive=True)
glb = next((p for p in paths if os.path.exists(p)), None)
if not glb:
    raise FileNotFoundError("car.glb غير موجود — تأكد أن خلية 2 (العين) شغالة ومسحوبة للمستودع")

print("⏬ استيراد الفيراري الحقيقية من:", glb)
bpy.ops.import_scene.gltf(filepath=glb)
car_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
print("✅ تم استيراد %d قطعة" % len(car_objs))


# ---------- 3) دوال مساعدة للخامات (آمنة مع كل اصدارات بلندر) ----------
def setin(b, key, val):
    inp = b.inputs.get(key)
    if inp is not None:
        try:
            inp.default_value = val
        except Exception:
            pass


def principled(mat):
    if not mat.use_nodes:
        mat.use_nodes = True
    b = mat.node_tree.nodes.get("Principled BSDF")
    if b is None:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                b = n
                break
    return b


# قواعد التلوين (بالترتيب — الاولى تفوز): لون فراري احمر + كروم + زجاج + اضاءة
RULES = [
    ("taillight",   dict(color=(0.75, 0.01, 0.01, 1), rough=0.15, emit=(1, 0.02, 0.02, 1), emit_str=2.5)),
    ("projector",   dict(color=(0.9, 0.9, 0.95, 1), rough=0.08, emit=(0.9, 0.95, 1, 1), emit_str=1.2)),
    ("turn_signal", dict(color=(1, 0.35, 0.02, 1), rough=0.2, emit=(1, 0.35, 0.02, 1), emit_str=3.0)),
    ("interior_light", dict(color=(1, 0.85, 0.6, 1), rough=0.5, emit=(1, 0.85, 0.6, 1), emit_str=1.5)),
    ("body_color",  dict(color=(0.62, 0.012, 0.018, 1), metallic=1.0, rough=0.22, coat=1.0)),
    ("ferrari_yellow", dict(color=(1.0, 0.72, 0.02, 1), metallic=1.0, rough=0.25, coat=1.0)),
    ("dodgerblue",  dict(color=(0.02, 0.12, 0.7, 1), metallic=1.0, rough=0.25, coat=1.0)),
    ("leather_red", dict(color=(0.35, 0.02, 0.02, 1), rough=0.55)),
    ("leather",     dict(color=(0.06, 0.05, 0.045, 1), rough=0.6)),
    ("tires",       dict(color=(0.018, 0.018, 0.02, 1), rough=0.85)),
    ("glass_gray",  dict(color=(0.6, 0.65, 0.7, 1), rough=0.05, alpha=0.16, trans=1.0)),
    ("metal_chrome", dict(color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.1)),
    ("metal_gray",  dict(color=(0.45, 0.46, 0.48, 1), metallic=1.0, rough=0.32)),
    ("plastic_gray", dict(color=(0.12, 0.12, 0.13, 1), rough=0.55)),
    ("carbon",      dict(color=(0.03, 0.03, 0.035, 1), metallic=0.4, rough=0.28)),
    ("carpet",      dict(color=(0.045, 0.04, 0.038, 1), rough=0.9)),
    ("interior_dark", dict(color=(0.035, 0.035, 0.04, 1), rough=0.65)),
]

for mat in bpy.data.materials:
    name = mat.name.lower()
    spec = None
    for key, sp in RULES:
        if key in name:
            spec = sp
            break
    if spec is None:
        continue
    b = principled(mat)
    if b is None:
        continue
    setin(b, "Base Color", spec.get("color", (0.8, 0.8, 0.8, 1)))
    setin(b, "Metallic", spec.get("metallic", 0.0))
    setin(b, "Roughness", spec.get("rough", 0.5))
    setin(b, "Coat Weight", spec.get("coat", 0.0))
    setin(b, "Coat Roughness", 0.03)
    if "emit" in spec:
        setin(b, "Emission Color", spec["emit"])
        setin(b, "Emission Strength", spec.get("emit_str", 1.0))
    if "alpha" in spec:
        setin(b, "Alpha", spec["alpha"])
        setin(b, "Transmission Weight", spec.get("trans", 0.0))
        for attr, val in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
            try:
                setattr(mat, attr, val)
            except Exception:
                pass

print("🎨 تم تلوين الخامات: احمر فراري معدني + كروم + زجاج + اضاءات")

# ---------- 4) تنعيم الانحناءات (Subdivision-quality look) ----------
bpy.ops.object.select_all(action="DESELECT")
for o in car_objs:
    o.select_set(True)
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
except Exception:
    try:
        bpy.ops.object.shade_smooth()
    except Exception:
        pass
bpy.ops.object.select_all(action="DESELECT")

# ---------- 5) تحديد اتجاه السيارة (الامام = جهة المقود) ----------
front = 1.0
for o in bpy.context.scene.objects:
    if "steering" in o.name.lower():
        front = 1.0 if o.matrix_world.translation.y >= 0 else -1.0
        break
print("🧭 اتجاه السيارة: الامام نحو %s" % ("+Y" if front > 0 else "-Y"))

# ---------- 6) مشهد الاستوديو: ارضية لامعة + عالم داكن ----------
bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Showroom_Floor"
m = bpy.data.materials.new("FloorPolish")
m.use_nodes = True
b = principled(m)
setin(b, "Base Color", (0.011, 0.012, 0.016, 1))
setin(b, "Metallic", 0.6)
setin(b, "Roughness", 0.08)
floor.data.materials.append(m)

world = bpy.context.scene.world
if world is None:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.015, 0.017, 0.025, 1)
    bg.inputs[1].default_value = 0.4

# ---------- 7) هدف + كاميرا + اضاءة استوديو (كلها تتبع السيارة) ----------
bpy.ops.object.empty_add(location=(0, 0.1, 0.62))
target = bpy.context.object
target.name = "AI_Target"


def track(obj, t):
    c = obj.constraints.new("TRACK_TO")
    c.target = t
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


bpy.ops.object.camera_add(location=(-5.4, 5.8 * front, 2.25))
cam = bpy.context.object
cam.name = "AI_Camera"
cam.data.lens = 42
track(cam, target)
bpy.context.scene.camera = cam

bpy.ops.object.light_add(type="AREA", location=(6, 3 * front, 6))
key = bpy.context.object
key.data.energy = 3000
key.data.size = 8
track(key, target)

bpy.ops.object.light_add(type="AREA", location=(-7, 2 * front, 4.5))
fill = bpy.context.object
fill.data.energy = 1300
fill.data.size = 11
track(fill, target)

bpy.ops.object.light_add(type="AREA", location=(5, -7 * front, 5))
rim = bpy.context.object
rim.data.energy = 2600
rim.data.size = 6
track(rim, target)

# ---------- 8) العرض: MATERIAL + منظور الكاميرا ----------
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces[0].shading.type = "MATERIAL"
        area.spaces[0].region_3d.view_perspective = "CAMERA"

total_polys = sum(len(o.data.polygons) for o in car_objs)
print("🏁 الفيراري جاهزة! القطع: %d | المضلعات: %s" % (len(car_objs), format(total_polys, ",")))
print("🎬 انظر إلى الشاشة — إذا كانت الصورة من الخلف قل لي 'عدّل الكاميرا' وأصلحها فوراً!")
