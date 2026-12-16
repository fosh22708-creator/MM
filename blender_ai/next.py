# -*- coding: utf-8 -*-
# ===== أمر MM v4: انتاج فيديو اعلاني احترافي لسيارة MM GT =====
# دوران 360° + كاميرا سينمائية + رسم GPU (CUDA) + ترميز MP4 للهاتف
# ينفّذ داخل بلندر كولاب مباشرة — الاطارات ترسم امامك!
import bpy
import math
import os
import shutil
import subprocess

OUT_DIR = "/content/mm_ai_out"
FR_DIR = os.path.join(OUT_DIR, "frames")
os.makedirs(OUT_DIR, exist_ok=True)

scene = bpy.context.scene

# ---------- 1) التحقق: هل مشهد MM GT موجود؟ ----------
has_car = any(("body" in o.name.lower()) or ("gtwing" in o.name.lower())
              or ("wheel" in o.name.lower()) for o in scene.objects)
if not has_car:
    raise RuntimeError("مشهد MM GT غير موجود! اطلب من MM تصميم MM GT اولاً ثم اعد هذا الامر")

print("🎬 1) تحضير مشهد الفيديو…")

# ---------- 2) محور الدوران: كل السيارة تدور بسلاسة ----------
bpy.ops.object.empty_add(location=(0, 0, 0))
pivot = bpy.context.object
pivot.name = "MM_Turntable"

for o in list(scene.objects):
    if o is pivot:
        continue
    if o.type == "CAMERA":
        continue
    if o.type == "EMPTY" and o.name != "AI_Target":
        o.parent = pivot
        o.matrix_parent_inverse = pivot.matrix_world.inverted()
        continue
    if o.type == "LIGHT" and o.location.z > 0.2:
        continue                     # اضاءات الاستوديو تبقى ثابتة
    if o.type in ("MESH", "CURVE", "FONT", "LIGHT"):
        if o.type == "MESH" and max(o.dimensions) > 50:
            continue                 # الارضية تبقى ثابتة
        o.parent = pivot
        o.matrix_parent_inverse = pivot.matrix_world.inverted()

# ---------- 3) كشف سرعة المعالج (GPU T4 او CPU) ----------
use_gpu = False
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        if d.type == "CUDA":
            d.use = True
            use_gpu = True
except Exception:
    pass

N = 96 if use_gpu else 36
print("🖥️ 2) المعالج:", "GPU T4 (CUDA) — سريع!" if use_gpu else "CPU — وضع اقتصادي")

# ---------- 4) الحركة: دوران 360° + كاميرا تتقدم ----------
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

cam = scene.camera
cam.keyframe_insert("location", frame=1)
cam.location = (-5.35, 4.75, 1.78)
cam.keyframe_insert("location", frame=N)

# ---------- 5) اعدادات الرسم الاحترافية ----------
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.engine = "CYCLES"
try:
    scene.cycles.device = "GPU" if use_gpu else "CPU"
    scene.cycles.samples = 48 if use_gpu else 12
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass

# ---------- 6) رسم الاطارات امامك واحداً تلو الاخر ----------
if os.path.isdir(FR_DIR):
    shutil.rmtree(FR_DIR)
os.makedirs(FR_DIR, exist_ok=True)

print("🎥 3) بدء الرسم — %d اطار (شاهد بلندر وهو يعمل!)" % N)
t0 = __import__("time").time()
for f in range(1, N + 1):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(FR_DIR, "f%04d.png" % f)
    bpy.ops.render.render(write_still=True)
    print("   🎞️ اطار %d/%d" % (f, N), flush=True)

# ---------- 7) ترميز الفيديو MP4 (جاهز للهاتف) ----------
print("📦 4) ترميز الفيديو MP4…")
mp4 = os.path.join(OUT_DIR, "MM_GT_video.mp4")
subprocess.run([
    "ffmpeg", "-y", "-framerate", "24",
    "-i", os.path.join(FR_DIR, "f%04d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
    "-movflags", "+faststart", mp4,
], check=True)
shutil.rmtree(FR_DIR, ignore_errors=True)

mins = (__import__("time").time() - t0) / 60.0
print("🏁 الفيديو جاهز خلال %.1f دقائق! ✅" % mins)
print("📲 سيظهر في كولاب تلقائياً ويتحمل للهاتف — شغّل خلية 2 (النسخة الجديدة)!")
