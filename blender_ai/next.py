# -*- coding: utf-8 -*-
# ===== أمر MM v5: بناء مشهد MM GT كامل + انتاج الفيديو الاعلاني دفعة واحدة =====
# متكامل تماماً: يبني كل شيء من الصفر ثم يرسم الفيديو — مهما كان حالة بلندر
# ينفّذ داخل بلندر كولاب مباشرة — الاطارات ترسم امامك!
import bpy
import math
import os
import shutil
import subprocess
import glob
import time

# ---------- أدوات مساعدة ----------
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


def make_mat(name, color=(0.8, 0.8, 0.8, 1), metallic=0.0, rough=0.5, coat=0.0,
             emit=None, emit_str=0.0, alpha=1.0, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = principled(m)
    setin(b, "Base Color", color)
    setin(b, "Metallic", metallic)
    setin(b, "Roughness", rough)
    setin(b, "Coat Weight", coat)
    setin(b, "Coat Roughness", 0.03)
    if emit is not None:
        setin(b, "Emission Color", emit)
        setin(b, "Emission Strength", emit_str)
    setin(b, "Alpha", alpha)
    if bump > 0:
        try:
            tex = m.node_tree.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = 220.0
            bmp = m.node_tree.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump
            m.node_tree.links.new(tex.outputs["Fac"], bmp.inputs["Height"])
            m.node_tree.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
        except Exception:
            pass
    return m


def ellipsoid(loc, scale, mat, rot=(0, 0, 0), seg=24, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=seg, ring_count=ring, location=loc)
    o = bpy.context.object
    o.scale = scale
    o.rotation_euler = rot
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


# ---------- 1) مسح + بناء مشهد MM GT كامل ----------
print("🏗️ 1) بناء مشهد MM GT كامل…")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

paths = [
    "/content/mm-ai-watch/game/realdrive3d/assets/car.glb",
    "/content/MM-arena-675f5065-mm/game/realdrive3d/assets/car.glb",
]
paths += glob.glob("/content/**/car.glb", recursive=True)
glb = next((p for p in paths if os.path.exists(p)), None)
if not glb:
    raise FileNotFoundError("car.glb غير موجود — تأكد أن خلية 2 (العين) شغالة")

bpy.ops.import_scene.gltf(filepath=glb)
car_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]

print("🎨 2) طلاء تصميم MM: احمر كابري + كربون مزدوج…")
RULES = [
    ("taillight", dict(color=(0.75, 0.01, 0.01, 1), rough=0.15, emit=(1, 0.02, 0.02, 1), emit_str=2.5)),
    ("projector", dict(color=(0.9, 0.9, 0.95, 1), rough=0.08, emit=(0.9, 0.95, 1, 1), emit_str=1.4)),
    ("turn_signal", dict(color=(1, 0.35, 0.02, 1), rough=0.2, emit=(1, 0.35, 0.02, 1), emit_str=3.0)),
    ("interior_light", dict(color=(1, 0.85, 0.6, 1), rough=0.5, emit=(1, 0.85, 0.6, 1), emit_str=1.2)),
    ("body_color", dict(color=(0.55, 0.008, 0.012, 1), metallic=1.0, rough=0.18, coat=1.0)),
    ("ferrari_yellow", dict(color=(1.0, 0.72, 0.02, 1), metallic=0.9, rough=0.25, coat=1.0)),
    ("dodgerblue", dict(color=(0.03, 0.03, 0.035, 1), metallic=0.4, rough=0.3)),
    ("leather_red", dict(color=(0.30, 0.02, 0.02, 1), rough=0.55)),
    ("leather", dict(color=(0.06, 0.05, 0.045, 1), rough=0.6)),
    ("tires", dict(color=(0.018, 0.018, 0.02, 1), rough=0.85, bump=0.25)),
    ("glass_gray", dict(color=(0.08, 0.10, 0.12, 1), rough=0.05, alpha=0.22)),
    ("metal_chrome", dict(color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.1)),
    ("metal_gray", dict(color=(0.42, 0.43, 0.45, 1), metallic=1.0, rough=0.3)),
    ("plastic_gray", dict(color=(0.09, 0.09, 0.10, 1), rough=0.55)),
    ("carbon", dict(color=(0.03, 0.03, 0.035, 1), metallic=0.35, rough=0.3, bump=0.12)),
    ("brake", dict(color=(0.7, 0.02, 0.02, 1), rough=0.3, coat=0.6)),
    ("carpet", dict(color=(0.045, 0.04, 0.038, 1), rough=0.9)),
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

mat_carbon = make_mat("MM_CarbonHood", color=(0.03, 0.03, 0.035, 1),
                      metallic=0.35, rough=0.3, bump=0.12)
for o in car_objs:
    if o.name.lower().startswith("body"):
        o.data.materials.append(mat_carbon)
        idx = len(o.data.materials) - 1
        for poly in o.data.polygons:
            c = poly.center
            hood = (c.z > 0.62 and c.y > 0.75 and abs(c.x) < 0.58)
            roof = (c.z > 1.00 and -0.55 < c.y < 0.15)
            if hood or roof:
                poly.material_index = idx

print("🖌️ 3) بودي كيت MM GT…")
mat_kit = make_mat("MM_KitCarbon", color=(0.028, 0.028, 0.032, 1),
                   metallic=0.35, rough=0.32, bump=0.12)
mat_chrome = make_mat("MM_Chrome", color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.1)
mat_white = make_mat("MM_Decal", color=(0.95, 0.95, 0.97, 1), rough=0.35,
                     emit=(1, 1, 1, 1), emit_str=0.4)
mat_neon = make_mat("MM_Neon", color=(0.15, 0.35, 1, 1), rough=0.3,
                    emit=(0.15, 0.35, 1, 1), emit_str=6.0)

ellipsoid((0, 2.18, 0.10), (0.72, 0.32, 0.022), mat_kit)
for sx in (-1, 1):
    ellipsoid((sx * 0.80, 2.02, 0.30), (0.16, 0.10, 0.015), mat_kit,
              rot=(0, sx * math.radians(-14), sx * math.radians(22)))
    ellipsoid((sx * 0.94, -0.05, 0.155), (0.05, 0.75, 0.065), mat_kit)

ellipsoid((0, -2.18, 0.20), (0.62, 0.17, 0.11), mat_kit)
for dx in (-0.30, 0.0, 0.30):
    ellipsoid((dx, -2.22, 0.21), (0.013, 0.13, 0.08), mat_kit)

cd = bpy.data.curves.new("MM_GTWing", "CURVE")
cd.dimensions = "3D"
sp = cd.splines.new("BEZIER")
sp.bezier_points.add(2)
for p, (px, pz) in zip(sp.bezier_points, [(-0.90, 1.30), (0, 1.385), (0.90, 1.30)]):
    p.co = (px, -1.97, pz)
    p.handle_left_type = p.handle_right_type = "AUTO"
cd.extrude = 0.13
cd.bevel_depth = 0.024
cd.fill_mode = "FULL"
wing = bpy.data.objects.new("MM_GTWing", cd)
bpy.context.collection.objects.link(wing)
wing.data.materials.append(mat_kit)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.032, depth=0.30,
                                        location=(sx * 0.52, -1.90, 1.14),
                                        rotation=(math.radians(28), 0, 0))
    bpy.context.object.data.materials.append(mat_kit)
    ellipsoid((sx * 0.90, -1.97, 1.30), (0.013, 0.15, 0.115), mat_kit)

for sx in (-1, 1):
    for dx in (0.16, 0.33):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.14,
                                            location=(sx * dx, -2.30, 0.33),
                                            rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(mat_chrome)
        bpy.ops.object.shade_smooth()

bpy.ops.object.text_add(location=(0, 0.98, 0.80))
txt = bpy.context.object
txt.data.body = "MM GT"
txt.data.size = 0.13
txt.data.extrude = 0.002
txt.rotation_euler = (math.radians(28), 0, 0)
txt.data.materials.append(mat_white)

bpy.ops.object.text_add(location=(0, 1.42, 0.735))
txt = bpy.context.object
txt.data.body = "01"
txt.data.size = 0.30
txt.data.extrude = 0.003
txt.rotation_euler = (math.radians(24), 0, 0)
txt.data.materials.append(mat_white)

for sx in (-1, 1):
    bpy.ops.object.light_add(type="AREA", location=(sx * 0.75, 0, 0.055))
    L = bpy.context.object
    L.data.energy = 350
    L.data.size = 3.5
    L.data.color = (0.15, 0.35, 1.0)
    ellipsoid((sx * 0.92, -0.05, 0.085), (0.018, 0.70, 0.014), mat_neon)

print("💡 4) استوديو الاضاءة + الكاميرا…")
bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, 0))
floor = bpy.context.object
floor.data.materials.append(make_mat("MM_Floor", color=(0.011, 0.012, 0.016, 1),
                                     metallic=0.75, rough=0.12))

world = bpy.context.scene.world
if world is None:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.015, 0.017, 0.025, 1)
    bg.inputs[1].default_value = 0.4

bpy.ops.object.empty_add(location=(0, 0.15, 0.62))
target = bpy.context.object
target.name = "AI_Target"


def track(obj, t):
    c = obj.constraints.new("TRACK_TO")
    c.target = t
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


bpy.ops.object.camera_add(location=(-4.9, 5.3, 1.55))
cam = bpy.context.object
cam.data.lens = 50
track(cam, target)
try:
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 4.0
except Exception:
    pass
bpy.context.scene.camera = cam

for loc, energy, size in (((6, 3, 6), 3200, 8), ((-7, 2.5, 4.5), 1400, 11),
                          ((5, -7, 5.5), 2800, 6), ((0, -0.5, 8), 1500, 12)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    L = bpy.context.object
    L.data.energy = energy
    L.data.size = size
    track(L, target)

scene = bpy.context.scene
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces[0].shading.type = "MATERIAL"
        area.spaces[0].region_3d.view_perspective = "CAMERA"

# ---------- 2) تحضير مشهد الفيديو (نسخة السرعة القصوى) ----------
print("🎬 5) تحضير حركة الدوران + الكاميرا…")
bpy.ops.object.empty_add(location=(0, 0, 0))
pivot = bpy.context.object
pivot.name = "MM_Turntable"

# ربط آمن: نحافظ على الاماكن العالمية تماماً + لا نكسر التسلسل الهرمي للاستيراد
def attach_to_pivot(o):
    mw = o.matrix_world.copy()
    o.parent = pivot
    o.matrix_parent_inverse = pivot.matrix_world.inverted()
    o.matrix_world = mw


for o in list(scene.objects):
    if o is pivot:
        continue
    if o.parent is not None:
        continue          # اترك التسلسل الهرمي للاستيراد كما هو (مهم جداً!)
    if o.type == "CAMERA":
        continue
    if o.type == "EMPTY" and o.name != "AI_Target":
        attach_to_pivot(o)
        continue
    if o.type == "LIGHT" and o.location.z > 0.2:
        continue
    if o.type in ("MESH", "CURVE", "FONT", "LIGHT"):
        if o.type == "MESH" and max(o.dimensions) > 50:
            continue
        attach_to_pivot(o)

# فحص الوضعية: السيارة يجب ان تلامس الارض تقريباً
zmin = 999.0
for o in scene.objects:
    if o.type == "MESH" and max(o.dimensions) < 50:
        for corner in o.bound_box:
            wz = (o.matrix_world @ __import__("mathutils").Vector(corner)).z
            zmin = min(zmin, wz)
print("📐 اقل ارتفاع للسيارة عن الارض: %.3f (يجب ان يكون قريب من الصفر)" % zmin)

# فحص GPU متقدم: OptiX ثم CUDA ثم CPU
use_gpu = False
gpu_name = "CPU (بطيء)"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            found = [d for d in prefs.devices if d.type == dt]
            if found:
                for d in prefs.devices:
                    d.use = (d.type != "CPU")
                use_gpu = True
                gpu_name = dt + " " + found[0].name
                break
        except Exception as e:
            print("   ⚠️ %s غير متاح: %s" % (dt, e))
except Exception as e:
    print("   ⚠️ اعدادات Cycles:", e)
print("🖥️ المعالج:", gpu_name)

N = 72 if use_gpu else 30
RES_X, RES_Y = (1280, 720) if use_gpu else (960, 540)
SAMPLES = 64 if use_gpu else 20

scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = N

pivot.rotation_euler = (0, 0, 0)
pivot.keyframe_insert("rotation_euler", frame=1)
pivot.rotation_euler = (0, 0, 2 * math.pi)
pivot.keyframe_insert("rotation_euler", frame=N + 1)
try:
    for fc in pivot.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
except Exception:
    pass

cam.keyframe_insert("location", frame=1)
cam.location = (-5.35, 4.75, 1.78)
cam.keyframe_insert("location", frame=N)

# ⚡ اعدادات السرعة القصوى
scene.render.use_persistent_data = True      # لا يعيد بناء المشهد كل اطار!
scene.render.resolution_x = RES_X
scene.render.resolution_y = RES_Y
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.engine = "CYCLES"
try:
    scene.cycles.device = "GPU" if use_gpu else "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass

# ---------- 3) رسم الاطارات امامك ----------
OUT_DIR = "/content/mm_ai_out"
FR_DIR = os.path.join(OUT_DIR, "frames")
os.makedirs(OUT_DIR, exist_ok=True)
if os.path.isdir(FR_DIR):
    shutil.rmtree(FR_DIR)
os.makedirs(FR_DIR, exist_ok=True)

print("🎥 6) بدء الرسم السريع — %d اطار…" % N)
t0 = time.time()
for f in range(1, N + 1):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(FR_DIR, "f%04d.png" % f)
    bpy.ops.render.render(write_still=True)
    el = time.time() - t0
    eta = el / f * (N - f)
    print("   🎞️ اطار %d/%d | مضى %.0f ثانية | متبقٍ ~%.0f ثانية" % (f, N, el, eta), flush=True)

# ---------- 4) ترميز MP4 ----------
print("📦 7) ترميز الفيديو MP4…")
mp4 = os.path.join(OUT_DIR, "MM_GT_video.mp4")
if os.path.exists(mp4):
    os.remove(mp4)
subprocess.run([
    "ffmpeg", "-y", "-framerate", "24",
    "-i", os.path.join(FR_DIR, "f%04d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
    "-movflags", "+faststart", mp4,
], check=True)
shutil.rmtree(FR_DIR, ignore_errors=True)

mins = (time.time() - t0) / 60.0
print("🏁 الفيديو جاهز خلال %.1f دقائق! ✅" % mins)
print("📲 سيظهر في كولاب تلقائياً ويتحمل للهاتف!")
