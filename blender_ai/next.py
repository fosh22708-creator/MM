# -*- coding: utf-8 -*-
# ===== أمر MM: تصميم سيارة رياضية من الصفر بالكامل — بيد الذكاء الاصطناعي =====
# لا استيراد! كل منحنى مرسوم رياضياً: مقاطع عرضية + Catmull-Rom + Subdivision
# ينفّذ داخل بلندر كولاب مباشرة
import bpy
import math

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
             emit=None, emit_str=0.0, alpha=1.0):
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
    return m


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t +
                  (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                  (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


# ---------- 1) مسح المشهد ----------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# ---------- 2) معادلات هيكل السيارة (تصميم MM) ----------
# كل محطة: (الموقع y، نصف العرض، اعلى نقطة z، اسفل z، استدارة العرض n، استدارة الارتفاع n)
STATIONS = [
    (2.30, 0.30, 0.38, 0.20, 2.2, 2.2),   # طرف الانف
    (2.16, 0.62, 0.47, 0.15, 2.5, 2.6),
    (1.92, 0.84, 0.55, 0.13, 2.8, 2.9),
    (1.55, 0.96, 0.64, 0.12, 3.0, 3.1),   # اقواس العجلات الامامية
    (1.15, 0.92, 0.73, 0.12, 3.0, 3.2),
    (0.72, 0.90, 0.80, 0.12, 3.0, 3.2),   # قاعدة الزجاج
    (0.28, 0.885, 1.02, 0.12, 2.8, 3.0),  # الزجاج الامامي
    (-0.18, 0.875, 1.19, 0.12, 2.6, 2.8), # السقف
    (-0.62, 0.90, 1.17, 0.12, 2.6, 2.8),
    (-1.10, 0.98, 1.06, 0.12, 2.8, 3.0),  # الزجاج الخلفي
    (-1.52, 1.05, 0.99, 0.12, 3.0, 3.2),  # الورك العريض الخلفي
    (-1.92, 1.00, 0.92, 0.12, 3.0, 3.2),
    (-2.20, 0.86, 0.83, 0.16, 2.8, 3.0),  # الذيل المسطح
    (-2.32, 0.62, 0.74, 0.22, 2.5, 2.6),
]


def sample(y):
    """تقاطع Catmull-Rom: يعطي معلمات المقطع عند موقع y"""
    ys = [s[0] for s in STATIONS]
    if y >= ys[0]:
        return STATIONS[0][1:]
    if y <= ys[-1]:
        return STATIONS[-1][1:]
    i = 0
    while i < len(ys) - 1 and not (ys[i] >= y > ys[i + 1]):
        i += 1
    p1, p2 = STATIONS[i], STATIONS[i + 1]
    p0 = STATIONS[max(i - 1, 0)]
    p3 = STATIONS[min(i + 2, len(STATIONS) - 1)]
    t = (y - p1[0]) / (p2[0] - p1[0])
    return tuple(catmull(p0[k], p1[k], p2[k], p3[k], t) for k in range(1, 6))


print("🎨 1) رسم مقاطع الهيكل الرياضية…")
NY, M = 60, 30          # 60 مقطع × 30 نقطة = شبكة ناعمة
ys = [2.34 - (2.34 + 2.36) * i / (NY - 1) for i in range(NY)]
verts, faces = [], []
for i, y in enumerate(ys):
    w, zt, zb, nx, nz = sample(y)
    cz, hh = (zt + zb) / 2.0, (zt - zb) / 2.0
    for j in range(M):
        t = 2 * math.pi * j / M
        ct, st = math.cos(t), math.sin(t)
        x = w * math.copysign(abs(ct) ** (2.0 / nx), ct)
        z = cz + hh * math.copysign(abs(st) ** (2.0 / nz), st)
        verts.append((x, y, z))
for i in range(NY - 1):
    for j in range(M):
        a = i * M + j
        b = i * M + (j + 1) % M
        faces.append((a, a + M, b + M, b))
faces.append(tuple(range(M - 1, -1, -1)))                    # غطاء الامام
faces.append(tuple((NY - 1) * M + j for j in range(M)))      # غطاء الخلف

me = bpy.data.meshes.new("MM_CarBody")
me.from_pydata(verts, [], faces)
me.update()
body = bpy.data.objects.new("MM_CarBody", me)
bpy.context.collection.objects.link(body)
bpy.context.view_layer.objects.active = body
body.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")

print("🪄 2) تنعيم المنحنيات (Subdivision)…")
sub = body.modifiers.new("Smooth", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
bpy.ops.object.modifier_apply(modifier="Smooth")

print("✂️ 3) قص اقواس العجلات (Boolean)…")
cutters = []
for ycut in (1.55, -1.52):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.44, depth=2.8,
                                        location=(0, ycut, 0.34),
                                        rotation=(0, math.pi / 2, 0))
    c = bpy.context.object
    cutters.append(c)
for c in cutters:
    mod = body.modifiers.new("Arch", "BOOLEAN")
    mod.object = c
    mod.operation = "DIFFERENCE"
    try:
        mod.solver = "EXACT"
    except Exception:
        pass
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier="Arch")
for c in cutters:
    bpy.data.objects.remove(c, do_unlink=True)

bpy.context.view_layer.objects.active = body
bpy.ops.object.shade_smooth()

# ---------- 3) التلوين: احمر فراري + نطاق زجاج داكن ----------
print("🎨 4) التلوين…")
mat_body = make_mat("MM_FerrariRed", color=(0.62, 0.012, 0.018, 1),
                    metallic=1.0, rough=0.22, coat=1.0)
mat_glass = make_mat("MM_Glass", color=(0.10, 0.12, 0.15, 1),
                     metallic=0.0, rough=0.06, alpha=0.32)
body.data.materials.append(mat_body)   # فتحة 0 = الهيكل
body.data.materials.append(mat_glass)  # فتحة 1 = الزجاج


def ztop_of(y):
    return sample(max(min(y, 2.30), -2.32))[1]


for poly in body.data.polygons:
    c = poly.center
    w, zt, zb, nx, nz = sample(max(min(c.y, 2.30), -2.32))
    if c.z > zt * 0.72 and abs(c.x) < w * 0.62:
        poly.material_index = 1

# ---------- 4) العجلات المصممة (إطار + جنط + اذرع) ----------
print("🛞 5) تصميم العجلات…")
mat_tire = make_mat("MM_Tire", color=(0.02, 0.02, 0.022, 1), rough=0.85)
mat_rim = make_mat("MM_Rim", color=(0.5, 0.51, 0.53, 1), metallic=1.0, rough=0.28)
mat_hub = make_mat("MM_Hub", color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.12)

for sx in (-1, 1):
    for sy in (1.55, -1.52):
        cx, cy, cz = sx * 0.80, sy, 0.34
        bpy.ops.mesh.primitive_torus_add(major_radius=0.235, minor_radius=0.105,
                                         location=(cx, cy, cz),
                                         rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_tire)
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cylinder_add(radius=0.225, depth=0.16,
                                            location=(cx, cy, cz),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_rim)
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.20,
                                            location=(cx, cy, cz),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_hub)
        bpy.ops.object.shade_smooth()
        for k in range(5):                      # 5 اذرع للجنط
            th = 2 * math.pi * k / 5
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.023, depth=0.21,
                location=(cx, cy + 0.115 * math.sin(th), cz + 0.115 * math.cos(th)),
                rotation=(-th, 0, 0))
            bpy.context.object.data.materials.append(mat_rim)
            bpy.ops.object.shade_smooth()

# ---------- 5) التفاصيل: اضاءات، مراويح، جناح، شكمان ----------
print("✨ 6) التفاصيل: اضاءات + مراويح + جناح + شكمان…")
mat_head = make_mat("MM_Headlight", color=(0.9, 0.93, 1, 1), rough=0.1,
                    emit=(0.85, 0.92, 1, 1), emit_str=3.0)
mat_tail = make_mat("MM_Taillight", color=(0.75, 0.01, 0.01, 1), rough=0.15,
                    emit=(1, 0.02, 0.02, 1), emit_str=3.5)
mat_dark = make_mat("MM_Dark", color=(0.025, 0.025, 0.03, 1), rough=0.5)
mat_chrome = make_mat("MM_Chrome", color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.1)

# اضاءات امامية (عدسة مبطحة)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=24, ring_count=12,
                                         location=(sx * 0.52, 2.10, 0.50))
    o = bpy.context.object
    o.scale = (0.24, 0.075, 0.105)
    o.rotation_euler = (math.radians(-12), 0, sx * math.radians(18))
    o.data.materials.append(mat_head)
    bpy.ops.object.shade_smooth()

# اضاءات خلفية دائرية (اسلوب فراري)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=0.06,
                                        location=(sx * 0.56, -2.26, 0.72),
                                        rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(mat_tail)
    bpy.ops.object.shade_smooth()

# فتحات الهواء (مصد امامي + جانبية)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=24, ring_count=12,
                                     location=(0, 2.22, 0.26))
o = bpy.context.object
o.scale = (0.52, 0.07, 0.11)
o.data.materials.append(mat_dark)
bpy.ops.object.shade_smooth()
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=20, ring_count=10,
                                         location=(sx * 0.93, -1.05, 0.52))
    o = bpy.context.object
    o.scale = (0.07, 0.34, 0.14)
    o.data.materials.append(mat_dark)
    bpy.ops.object.shade_smooth()

# المرايا الجانبية
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.16,
                                        location=(sx * 0.96, 0.62, 0.90),
                                        rotation=(0, sx * math.radians(65), 0))
    bpy.context.object.data.materials.append(mat_dark)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=8,
                                         location=(sx * 1.06, 0.60, 0.93))
    o = bpy.context.object
    o.scale = (0.055, 0.095, 0.048)
    o.data.materials.append(mat_dark)
    bpy.ops.object.shade_smooth()

# الجناح الخلفي (منحنى مرسوم بـ Bezier)
cd = bpy.data.curves.new("MM_Spoiler", "CURVE")
cd.dimensions = "3D"
sp = cd.splines.new("BEZIER")
sp.bezier_points.add(2)
for p, (px, pz) in zip(sp.bezier_points, [(-0.80, 1.005), (0, 1.085), (0.80, 1.005)]):
    p.co = (px, -1.96, pz)
    p.handle_left_type = p.handle_right_type = "AUTO"
cd.extrude = 0.105
cd.bevel_depth = 0.02
cd.fill_mode = "FULL"
wing = bpy.data.objects.new("MM_Spoiler", cd)
bpy.context.collection.objects.link(wing)
wing.data.materials.append(mat_dark)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.028, depth=0.18,
                                        location=(sx * 0.58, -1.96, 0.94))
    bpy.context.object.data.materials.append(mat_dark)

# الشكمانان
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.052, depth=0.14,
                                        location=(sx * 0.22, -2.30, 0.34),
                                        rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(mat_chrome)
    bpy.ops.object.shade_smooth()

# ---------- 6) مشهد الاستوديو ----------
print("💡 7) اضاءة الاستوديو + الكاميرا…")
bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, 0))
floor = bpy.context.object
m = make_mat("MM_Floor", color=(0.011, 0.012, 0.016, 1), metallic=0.6, rough=0.08)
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

bpy.ops.object.empty_add(location=(0, 0.1, 0.60))
target = bpy.context.object
target.name = "AI_Target"


def track(obj, t):
    c = obj.constraints.new("TRACK_TO")
    c.target = t
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


bpy.ops.object.camera_add(location=(-5.3, 5.7, 2.2))
cam = bpy.context.object
cam.data.lens = 42
track(cam, target)
bpy.context.scene.camera = cam

for loc, energy, size in (((6, 3, 6), 3000, 8), ((-7, 2, 4.5), 1300, 11), ((5, -7, 5), 2600, 6)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    L = bpy.context.object
    L.data.energy = energy
    L.data.size = size
    track(L, target)

for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces[0].shading.type = "MATERIAL"
        area.spaces[0].region_3d.view_perspective = "CAMERA"

total = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
print("🏁 اكتمل التصميم! قطع مصممة: %d | مضلعات: %s" %
      (len([o for o in bpy.context.scene.objects if o.type == "MESH"]), format(total, ",")))
print("🎨 هذه السيارة مرسومة رياضياً من الصفر — لا موديل مستورد!")
