# -*- coding: utf-8 -*-
# ===== MM v10: موكاب حقيقي — تحليل BVH + إعادة استهداف (Retarget) + ركض واقعي =====
# يقرأ run_mocap.bvh (CMU 09_01 — سباق حقيقي!) + يبني هيكل نموذج نيمار
# + ينقل الحركة الحقيقية عليه (World-space retarget) + يرسم معاينة + فيديو + GLB
import bpy
import math
import os
from mathutils import Vector, Matrix, Quaternion, Euler

MM = os.environ.get("MM_ROOT", os.getcwd())
GLB = os.path.join(MM, "neymar_model.glb")
BVH = os.path.join(MM, "run_mocap.bvh")
OUT = os.environ.get("MM_OUT", os.path.join(MM, "neymar_mocap"))
os.makedirs(OUT, exist_ok=True)

print("🎬 MM v10: موكاب حقيقي (CMU run) → نموذج نيمار...")

# ================= تحليل BVH =================
def parse_bvh(path):
    lines = [l.strip() for l in open(path, "r", errors="ignore").read().splitlines() if l.strip()]
    joints = {}   # name -> dict(parent, offset, channels, children)
    order = []    # depth order
    stack = []
    i = 0
    cur = None
    mode = "H"
    frames = []
    frame_time = 1.0 / 120.0
    n_frames = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("HIERARCHY"):
            i += 1; continue
        if l.startswith("ROOT") or l.startswith("JOINT"):
            name = l.split(None, 1)[1].strip()
            cur = {"name": name, "parent": stack[-1] if stack else None,
                   "offset": (0.0, 0.0, 0.0), "channels": []}
            joints[name] = cur
            order.append(name)
            i += 1; continue
        if l.startswith("End Site"):
            cur = {"name": "EndSite_" + (stack[-1] if stack else "x"), "parent": stack[-1],
                   "offset": (0.0, 0.0, 0.0), "channels": []}
            i += 1; continue
        if l == "{":
            stack.append(cur["name"]); i += 1; continue
        if l == "}":
            if stack: stack.pop()
            i += 1; continue
        if l.startswith("OFFSET"):
            v = [float(x) for x in l.split()[1:4]]
            cur["offset"] = v; i += 1; continue
        if l.startswith("CHANNELS"):
            parts = l.split()
            cur["channels"] = parts[2:]; i += 1; continue
        if l.startswith("MOTION"):
            i += 1; continue
        if l.startswith("Frames:"):
            n_frames = int(l.split(":")[1]); i += 1; continue
        if l.startswith("Frame Time"):
            frame_time = float(l.split(":")[1]); i += 1
            mode = "M"; continue
        if mode == "M":
            vals = [float(x) for x in l.split()]
            frames.append(vals)
        i += 1
    return joints, order, frames, frame_time, n_frames


joints, order, frames, frame_time, n_frames = parse_bvh(BVH)
print("📊 الموكاب:", len(joints), "مفصل،", len(frames), "اطار، frame_time=", frame_time)

# ---- FK: دورانات ومواضع عالمية لكل مفصل لكل اطار ----
def chan_rot(channels, values):
    """R = Rz@Ry@Rx حسب ترتيب القنوات المعلن"""
    rot = Matrix.Identity(3)
    it = iter(values)
    for ch in channels:
        v = next(it)
        if ch.endswith("rotation"):
            a = math.radians(v)
            if ch[0] == "X":
                rot = rot @ Matrix.Rotation(a, 3, "X")
            elif ch[0] == "Y":
                rot = rot @ Matrix.Rotation(a, 3, "Y")
            else:
                rot = rot @ Matrix.Rotation(a, 3, "Z")
    return rot


def chan_split(channels, values):
    rot = []
    pos = []
    ri = 0
    for ch in channels:
        v = values[ri]; ri += 1
        if ch.endswith("rotation"):
            rot.append(v)
        else:
            pos.append(v)
    return rot, pos


fk_rot = {}   # (frame, joint) -> 3x3 world rotation
fk_pos = {}   # (frame, joint) -> world position
loc_rot = {}  # (frame, joint) -> 3x3 local channel rotation
for fidx, vals in enumerate(frames):
    vi = 0
    wrot = {}
    wpos = {}
    lrot = {}
    for name in order:
        j = joints[name]
        n = len(j["channels"])
        cv = vals[vi:vi + n]; vi += n
        R = chan_rot(j["channels"], cv)
        lrot[name] = R
        # position channels (root only)
        p_local = Vector(j["offset"])
        for k, ch in enumerate(j["channels"]):
            if ch == "Xposition":
                p_local = p_local + Vector((cv[k], 0, 0))
            elif ch == "Yposition":
                p_local = p_local + Vector((0, cv[k], 0))
            elif ch == "Zposition":
                p_local = p_local + Vector((0, 0, cv[k]))
        if j["parent"] is None:
            wrot[name] = R
            wpos[name] = p_local
        else:
            p = j["parent"]
            wrot[name] = wrot[p] @ R
            wpos[name] = wpos[p] + wrot[p] @ Vector(j["offset"])
    fk_rot[fidx] = wrot
    fk_pos[fidx] = wpos
    loc_rot[fidx] = lrot

print("✅ FK جاهز")

# ================= بلندر =================
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
             bpy.data.cameras, bpy.data.actions, bpy.data.armatures):
    for d in list(coll):
        if d.users == 0:
            coll.remove(d)

scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]

mn = Vector((1e9, 1e9, 1e9))
mx = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for k in range(3):
            mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
H = mx.z - mn.z
W = mx.x - mn.x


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
    b.head = head; b.tail = tail
    if parent:
        b.parent = eb[parent]; b.use_connect = connect
    B[name] = (Vector(head), Vector(tail))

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

# ---- الاوزان ----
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
        if "face" in n or "hair" in n:
            o.vertex_groups["head"].add([v.index], 1.0, "REPLACE"); continue
        if "boot" in n or "shoe" in n or n.startswith("k0051"):
            bn = "foot.L" if wp.x > 0 else "foot.R"
            o.vertex_groups[bn].add([v.index], 1.0, "REPLACE"); continue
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
print("✅ الاوزان")

# ================= إعادة الاستهداف =================
MAP = {
    "hips": "Hips", "spine": "LowerBack", "chest": "Spine1",
    "neck": "Neck1", "head": "Head",
    "shoulder.L": "LeftShoulder", "upperarm.L": "LeftArm",
    "forearm.L": "LeftForeArm", "hand.L": "LeftHand",
    "shoulder.R": "RightShoulder", "upperarm.R": "RightArm",
    "forearm.R": "RightForeArm", "hand.R": "RightHand",
    "thigh.L": "LeftUpLeg", "shin.L": "LeftLeg", "foot.L": "LeftFoot",
    "thigh.R": "RightUpLeg", "shin.R": "RightLeg", "foot.R": "RightFoot",
}
# ا尺度: ارتفاع الورك
bvh_hip_h = 0.0
for nm in ("LeftUpLeg", "RightUpLeg"):
    if 0 in fk_pos and nm in fk_pos[0] and "Hips" in fk_pos[0]:
        bvh_hip_h = max(bvh_hip_h, (fk_pos[0]["Hips"] - fk_pos[0][nm]).length)
scale = (0.53 * H) / max(bvh_hip_h, 1e-6)
print("📏 scale:", round(scale, 4))

rest_world = {}
for bname in B:
    pb = arm.pose.bones[bname]
    rest_world[bname] = arm.matrix_world @ arm.data.bones[bname].matrix_local

# تحويل Y-up (موكاب) ← Z-up (بلندر)
C = Matrix.Rotation(math.pi / 2, 3, "X")
Cinv = C.inverted()

# ---- محاذاة المحاور: اتجاه عظمة CMU (T-pose) مقابل عظمتنا (A-pose) ----
# المحور الخاطئ هنا = سبب التواء الايدي/القدمين!
child_off = {}
for nm, j in joints.items():
    p = j.get("parent")
    if p and p in joints:
        child_off.setdefault(p, []).append(Vector(j["offset"]))

Gq = {}
for bname, jname in MAP.items():
    offs = [o for o in child_off.get(jname, []) if o.length > 0.01]
    raw = offs[0] if offs else Vector(joints[jname]["offset"])
    a = (C @ raw)
    if a.length < 0.01:
        a = C @ Vector((0.0, 1.0, 0.0))
    a = a.normalized()
    b = (rest_world[bname].to_3x3() @ Vector((0, 1, 0))).normalized()
    c = a.cross(b)
    d = max(-1.0, min(1.0, a.dot(b)))
    if d < -0.999999:
        q = Quaternion(a.orthogonal().normalized(), math.pi)
    else:
        q = Quaternion((1.0 + d, c.x, c.y, c.z)); q.normalize()
    Gq[bname] = q.to_matrix()
print("🧭 المحاذاة جاهزة")

root_pos0 = C @ fk_pos[0].get("Hips", Vector((0, 0, 0)))
STEP = 4          # كل4 اطارات (120fps → 30fps)
KEY_FRAMES = list(range(0, len(frames), STEP))
IDENT = Quaternion((1.0, 0.0, 0.0, 0.0))
for fidx in KEY_FRAMES:
    wpos = fk_pos[fidx]
    # الاهداف العالمية لكل عظمة: G·ΔR·G⁻¹ ·Rw (تتبع اتجاه صحيح + محاذاة)
    T = {}
    for bname, jname in MAP.items():
        if jname not in fk_rot[fidx]:
            continue
        Rw = rest_world[bname].to_3x3()
        G = Gq[bname]
        dR = C @ Matrix(fk_rot[fidx][jname]) @ Cinv
        T[bname] = G @ dR @ G.inverted() @ Rw
    # الاهداف ← دورانات محلية دقيقة (سلسلة الابوين مضمونة)
    for bname, jname in MAP.items():
        if bname not in T:
            continue
        pb = arm.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"
        restW_j = rest_world[bname].to_3x3()
        par = pb.parent
        if par and par.name in T:
            rel_rest = rest_world[par.name].to_3x3().inverted() @ restW_j
            Mpose = (T[par.name] @ rel_rest).inverted() @ T[bname]
        else:
            Mpose = restW_j.inverted() @ T[bname]
        q = Mpose.to_quaternion()
        if bname.startswith("hand"):
            q = q.slerp(IDENT, 0.7)   # تخفيف المعصم: يد مسترخية بدل الالتواء
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=int(fidx / STEP) + 1)
    # جذر: ركض بالمكان (نلغي الانزلاق الامامي) + ارتداد حقيقي
    hips_pb = arm.pose.bones["hips"]
    delta = scale * ((C @ wpos["Hips"]) - root_pos0)
    delta.y = 0.0   # محور التقدم (امام) — نلغيه للركض بالمكان
    hips_pb.location = delta + (rest_world["hips"].translation - arm.data.bones["hips"].head_local)
    hips_pb.keyframe_insert("location", frame=int(fidx / STEP) + 1)

print("✅ النقل:", len(KEY_FRAMES), "مفتاح حركة")

# ================= الاستوديو =================
scene.frame_start = 1
scene.frame_end = max(2, len(KEY_FRAMES))
bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, mn.z))
floor = bpy.context.object
fm = bpy.data.materials.new("FloorM"); fm.use_nodes = True
fb = fm.node_tree.nodes.get("Principled BSDF")
if fb:
    try:
        fb.inputs["Base Color"].default_value = (0.09, 0.10, 0.11, 1)
        fb.inputs["Roughness"].default_value = 0.75
    except Exception:
        pass
floor.data.materials.append(fm)

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.045, 0.05, 0.06, 1)

def area(name, loc, energy, size):
    d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.size = size
    ob = bpy.data.objects.new(name, d); ob.location = loc
    scene.collection.objects.link(ob)
    ob.rotation_euler = (Vector((0, 0, 0.9 * H)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area("Key", (2.2 * H, -2.4 * H, 2.6 * H), 900 * H, 1.6)
area("Fill", (-2.6 * H, -1.8 * H, 1.2 * H), 320 * H, 2.2)
area("Rim", (0.5 * H, 2.8 * H, 2.4 * H), 520 * H, 1.5)

cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 55
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (1.9 * H, -2.6 * H, 1.15 * H)
cam.rotation_euler = (Vector((0, 0, 0.52 * H)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# ================= الرسم =================
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720

mode_env = os.environ.get("MM_RENDER", "preview")
if mode_env == "preview":
    scene.render.image_settings.file_format = "PNG"
    nk = max(1, len(KEY_FRAMES))
    for f in (nk * 5 // 12, nk * 7 // 12, nk * 9 // 12, nk * 11 // 12):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, "mocap_%02d.png" % f)
        bpy.ops.render.render(write_still=True)
        print("MM_PREVIEW|", scene.render.filepath)
else:
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.cycles.samples = 10
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = os.path.join(OUT, "neymar_mocap_run.mp4")
    bpy.ops.render.render(animation=True)
    print("MM_VIDEO|", scene.render.filepath)

# ================= تصدير GLB =================
try:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "neymar_mocap_run.glb"),
                              export_format="GLB", export_animations=True, export_yup=True)
    print("MM_GLB|", os.path.join(OUT, "neymar_mocap_run.glb"))
except Exception as e:
    print("export warn:", e)
print("MM_DONE mocap")
