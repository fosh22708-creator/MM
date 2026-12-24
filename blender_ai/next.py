# -*- coding: utf-8 -*-
# ===== MM v9: عظام + ركض نيمار (Neymar-style Run Rig) =====
# يحمّل نسخة نيمار (neymar_model.glb) + يبني لها هيكلاً عظمياً كاملاً
# + توزيع اوزان تلقائي + دورة ركض بأسلوب نيمار (ركبة عالية + مرفقان90 + تمايل غينغا)
# + فيديو استديو + تصدير النموذج المرقّم (GLB مع الحركة)
# المخرجات: /content/mm_ai_out/neymar_run.mp4 + neymar_rigged_run.glb
import bpy
import math
import os
from mathutils import Vector

OUT = os.environ.get("MM_OUT", "/content/mm_ai_out")
os.makedirs(OUT, exist_ok=True)
VIDEO = os.path.join(OUT, "neymar_run.mp4")
GLB_OUT = os.path.join(OUT, "neymar_rigged_run.glb")

# ---------- ايجاد ملف النموذج ----------
CANDS = [
    os.environ.get("MM_GLB", ""),
    "/content/neymar_model.glb",
    "/content/mm-ai-watch/neymar_model.glb",
    "/tmp/mm/neymar_model.glb",
    os.path.join(os.getcwd(), "neymar_model.glb"),
]
GLB = next((p for p in CANDS if p and os.path.exists(p)), None)
if not GLB:
    print("MM_ERR|neymar_model.glb not found")
    raise SystemExit("neymar_model.glb not found")
print("📦 النموذج:", GLB)

print("🦴 MM v9: بناء الهيكل العظمي + ركض نيمار...")

# ---------- تنظيف ----------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
             bpy.data.cameras, bpy.data.actions, bpy.data.armatures):
    for d in list(coll):
        if d.users == 0:
            coll.remove(d)

scene = bpy.context.scene
scene.render.fps = 30

bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("🧩 اجزاء النموذج:", [o.name for o in meshes])

# ---------- ابعاد النموذج ----------
mn = Vector((1e9, 1e9, 1e9))
mx = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i])
            mx[i] = max(mx[i], w[i])
H = mx.z - mn.z
W = mx.x - mn.x
print("📏 الارتفاع:", round(H, 3), "العرض:", round(W, 3))


# ---------- الهيكل العظمي ----------
def pt(x, z, y=0.0):
    return Vector((x, y, z))


arm_data = bpy.data.armatures.new("NeymarRig")
arm = bpy.data.objects.new("NeymarRig", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones

B = {}
def bone(name, head, tail, parent=None, connect=False):
    b = eb.new(name)
    b.head = head
    b.tail = tail
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    B[name] = (Vector(head), Vector(tail))
    return b


hx = 0.055 * W
bone("hips",  pt(0, 0.530 * H), pt(0, 0.585 * H))
bone("spine", pt(0, 0.585 * H), pt(0, 0.720 * H), "hips", True)
bone("chest", pt(0, 0.720 * H), pt(0, 0.820 * H), "spine", True)
bone("neck",  pt(0, 0.820 * H), pt(0, 0.880 * H), "chest", True)
bone("head",  pt(0, 0.880 * H), pt(0, 1.000 * H), "neck", True)
for s, sx in (("L", 1), ("R", -1)):
    bone("shoulder." + s, pt(sx * 0.06 * W, 0.805 * H), pt(sx * 0.105 * W, 0.815 * H), "chest")
    bone("upperarm." + s, pt(sx * 0.105 * W, 0.815 * H), pt(sx * 0.27 * W, 0.680 * H), "shoulder." + s, True)
    bone("forearm." + s,  pt(sx * 0.27 * W, 0.680 * H), pt(sx * 0.42 * W, 0.545 * H), "upperarm." + s, True)
    bone("hand." + s,     pt(sx * 0.42 * W, 0.545 * H), pt(sx * 0.49 * W, 0.490 * H), "forearm." + s, True)
    bone("thigh." + s, pt(sx * hx, 0.530 * H), pt(sx * 0.05 * W, 0.280 * H), "hips")
    bone("shin." + s,  pt(sx * 0.05 * W, 0.280 * H), pt(sx * 0.05 * W, 0.055 * H), "thigh." + s, True)
    bone("foot." + s,  pt(sx * 0.05 * W, 0.055 * H), pt(sx * 0.05 * W, 0.015 * H, -0.10 * H), "shin." + s, True)

bpy.ops.object.mode_set(mode="OBJECT")
print("✅ الهيكل:", len(B), "عظمة")


# ---------- توزيع الاوزان (قرب + اجزاء ثابتة) ----------
def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length


for o in meshes:
    n = o.name.lower()
    for bname in B:
        o.vertex_groups.new(name=bname)
    for v in o.data.vertices:
        wp = o.matrix_world @ v.co
        # راس: وجه + شعر → العظمة head فقط
        if ("face" in n or "hair" in n or "head" in n):
            o.vertex_groups["head"].add([v.index], 1.0, "REPLACE")
            continue
        # احذية → foot
        if ("boot" in n or "shoe" in n):
            bn = "foot.L" if wp.x > 0 else "foot.R"
            o.vertex_groups[bn].add([v.index], 1.0, "REPLACE")
            continue
        # الجسم: اقرب3 اعظام بوزن1/d²
        ds = []
        for bname, (a, b) in B.items():
            if bname == "head":
                continue
            d = seg_dist(wp, a, b)
            ds.append((1.0 / (d + 0.012) ** 2, bname))
        ds.sort(reverse=True)
        tot = sum(w for w, _ in ds[:3])
        for w, bname in ds[:3]:
            o.vertex_groups[bname].add([v.index], w / tot, "REPLACE")
    mod = o.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
print("✅ الاوزان جاهزة")


# ---------- حركة الركض (أسلوب نيمار) ----------
def rad(d):
    return d * math.pi / 180.0


CYCLE = 40
def pose(frame):
    th = 2 * math.pi * ((frame - 1) % CYCLE) / CYCLE
    pb = arm.pose.bones
    def st(name, rx, ry=0.0, rz=0.0):
        pb[name].rotation_mode = "XYZ"
        pb[name].rotation_euler = (rx, ry, rz)
        pb[name].keyframe_insert("rotation_euler", frame=frame)
    # الساقان (تناوب) — ركبة عالية!
    st("thigh.L", rad(50 * math.sin(th) - 12), 0, rad(3))
    st("thigh.R", rad(50 * math.sin(th + math.pi) - 12), 0, rad(-3))
    st("shin.L", rad(55 + 62 * max(0.0, math.sin(th + 0.55 * math.pi)) ** 1.4))
    st("shin.R", rad(55 + 62 * max(0.0, math.sin(th + math.pi + 0.55 * math.pi)) ** 1.4))
    st("foot.L", rad(-12 + 22 * math.sin(th + 0.85 * math.pi)))
    st("foot.R", rad(-12 + 22 * math.sin(th + math.pi + 0.85 * math.pi)))
    # الذراعان معاكسان للساقين — مرفقان مثنيان90 (توقيع نيمار!)
    st("upperarm.L", rad(42 * math.sin(th + math.pi)), 0, rad(6))
    st("upperarm.R", rad(42 * math.sin(th)), 0, rad(-6))
    st("forearm.L", rad(90 + 12 * math.sin(th + math.pi + 0.35 * math.pi)))
    st("forearm.R", rad(90 + 12 * math.sin(th + 0.35 * math.pi)))
    st("hand.L", rad(10 * math.sin(th + math.pi + 1.2)))
    st("hand.R", rad(10 * math.sin(th + 1.2)))
    # الجذع: ميلان + تواء + تمايل غينغا
    st("hips", rad(9), rad(7 * math.sin(th)), rad(4.5 * math.sin(th)))
    st("spine", rad(4), rad(5 * math.sin(th)), rad(3 * math.sin(th)))
    st("chest", rad(3), rad(4 * math.sin(th + 0.5)), 0)
    st("neck", rad(-3), 0, 0)
    st("head", rad(-4), rad(-5 * math.sin(th)), 0)
    # الجذر: ارتداد خطوتين + اهتزازة خفيفة
    arm.location = (0.010 * W * math.sin(th), 0, 0.022 * H * (0.5 - 0.5 * math.cos(2 * th)))
    arm.keyframe_insert("location", frame=frame)


for f in range(1, 121):
    pose(f)
print("✅ الحركة:120 اطار (3 دورات ركض)")


# ---------- الاستوديو ----------
bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, mn.z))
floor = bpy.context.object
fm = bpy.data.materials.new("FloorM")
fm.use_nodes = True
fb = fm.node_tree.nodes.get("Principled BSDF")
if fb:
    try:
        fb.inputs["Base Color"].default_value = (0.09, 0.10, 0.11, 1)
        fb.inputs["Roughness"].default_value = 0.75
    except Exception:
        pass
floor.data.materials.append(fm)

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
wbg = world.node_tree.nodes.get("Background")
wbg.inputs[0].default_value = (0.045, 0.05, 0.06, 1)
wbg.inputs[1].default_value = 1.0


def area(name, loc, energy, size):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = size
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    scene.collection.objects.link(ob)
    ob.rotation_euler = (Vector((0, 0, 0.9 * H)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area("Key",  (2.2 * H, -2.4 * H, 2.6 * H), 900 * H, 1.6)
area("Fill", (-2.6 * H, -1.8 * H, 1.2 * H), 320 * H, 2.2)
area("Rim",  (0.5 * H, 2.8 * H, 2.4 * H), 520 * H, 1.5)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 55
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (1.9 * H, -2.6 * H, 1.15 * H)
cam.rotation_euler = (Vector((0, 0, 0.52 * H)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# ---------- الرسم ----------
scene.frame_start = 1
scene.frame_end = 120
scene.render.engine = "CYCLES"
scene.cycles.samples = 28
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720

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

if os.environ.get("MM_PREVIEW"):
    # وضع المعاينة: صور ثابتة سريعة بدل الفيديو
    scene.cycles.samples = 16
    scene.render.image_settings.file_format = "PNG"
    for f in (1, 18, 28, 38):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, "preview_%02d.png" % f)
        bpy.ops.render.render(write_still=True)
        print("MM_PREVIEW|", scene.render.filepath)
else:
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = VIDEO
    print("🎬 ارسم120 اطار...")
    bpy.ops.render.render(animation=True)

# ---------- تصدير النموذج المرقّم ----------
try:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB",
                              export_animations=True, export_yup=True)
    print("MM_GLB|/content/mm_ai_out/neymar_rigged_run.glb")
except Exception as e:
    print("export warn:", e)

print("MM_DONE neymar_run")
print("MM_VIDEO|/content/mm_ai_out/neymar_run.mp4")
