# -*- coding: utf-8 -*-
# ===== أمر MM v2: تصميم احترافي لسيارة رياضية من الصفر — بيد الذكاء الاصطناعي =====
# نسب احترافية + فواصل اpanels + خطوط تصميم + جناح + ديفيوزر + تفاصيل كاملة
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


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t +
                  (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                  (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


# ---------- 1) مسح المشهد ----------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# ---------- 2) معادلات التصميم (نسب سوبركار احترافية) ----------
# (y، نصف العرض، اعلى z، اسفل z، استدارة العرض، استدارة الارتفاع)
STATIONS = [
    (2.32, 0.26, 0.400, 0.220, 2.2, 2.2),
    (2.20, 0.55, 0.460, 0.160, 2.4, 2.5),
    (2.03, 0.78, 0.520, 0.130, 2.7, 2.8),
    (1.75, 0.92, 0.585, 0.120, 2.9, 3.0),
    (1.35, 1.00, 0.635, 0.115, 3.0, 3.1),   # قوس العجلات الامامي
    (1.00, 0.955, 0.700, 0.115, 3.0, 3.2),
    (0.65, 0.925, 0.755, 0.115, 3.0, 3.2),  # قاعدة الزجاج
    (0.32, 0.905, 0.860, 0.115, 2.9, 3.1),
    (-0.02, 0.895, 1.075, 0.115, 2.7, 2.9), # الزجاج الامامي
    (-0.38, 0.885, 1.185, 0.115, 2.6, 2.8), # ذروة السقف
    (-0.78, 0.905, 1.165, 0.115, 2.6, 2.8),
    (-1.25, 1.030, 1.055, 0.115, 2.8, 3.0), # الورك العريض
    (-1.62, 1.020, 0.985, 0.115, 2.9, 3.1),
    (-1.95, 0.965, 0.925, 0.120, 3.0, 3.2),
    (-2.22, 0.860, 0.845, 0.150, 2.8, 3.0),
    (-2.40, 0.600, 0.740, 0.220, 2.5, 2.6), # الذيل
]


def sample(y):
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


def section_xz(y, t):
    w, zt, zb, nx, nz = sample(y)
    cz, hh = (zt + zb) / 2.0, (zt - zb) / 2.0
    ct, st = math.cos(t), math.sin(t)
    x = w * math.copysign(abs(ct) ** (2.0 / nx), ct)
    z = cz + hh * math.copysign(abs(st) ** (2.0 / nz), st)
    return x, z, cz


print("🎨 1) رسم الهيكل — 16 محطة تصميم × شبكة ناعمة…")
NY, M = 80, 40
ys = [2.36 - (2.36 + 2.44) * i / (NY - 1) for i in range(NY)]
verts, faces = [], []
for i, y in enumerate(ys):
    for j in range(M):
        x, z, _ = section_xz(y, 2 * math.pi * j / M)
        verts.append((x, y, z))
for i in range(NY - 1):
    for j in range(M):
        a = i * M + j
        b = i * M + (j + 1) % M
        faces.append((a, a + M, b + M, b))
faces.append(tuple(range(M - 1, -1, -1)))
faces.append(tuple((NY - 1) * M + j for j in range(M)))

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

print("🪄 2) تنعيم احترافي (Subdivision x2)…")
sub = body.modifiers.new("Smooth", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
bpy.ops.object.modifier_apply(modifier="Smooth")

print("✂️ 3) قص اقواس العجلات بدقة (Boolean)…")
cutters = []
for ycut in (1.35, -1.25):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.435, depth=2.8,
                                        location=(0, ycut, 0.34),
                                        rotation=(0, math.pi / 2, 0))
    cutters.append(bpy.context.object)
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

# ---------- 3) التلوين الاحترافي ----------
print("🎨 4) طلاء فراري معدني + زجاج…")
mat_body = make_mat("MM_FerrariRed", color=(0.55, 0.008, 0.012, 1),
                    metallic=1.0, rough=0.24, coat=1.0, bump=0.015)
mat_glass = make_mat("MM_Glass", color=(0.09, 0.11, 0.14, 1),
                     rough=0.05, alpha=0.30)
mat_gap = make_mat("MM_PanelGap", color=(0.008, 0.008, 0.01, 1), rough=0.3)
body.data.materials.append(mat_body)
body.data.materials.append(mat_glass)

for poly in body.data.polygons:
    c = poly.center
    w, zt, zb, nx, nz = sample(max(min(c.y, 2.32), -2.40))
    if c.z > zt * 0.72 and abs(c.x) < w * 0.62:
        poly.material_index = 1

# ---------- 4) خطوط التصميم + فواصل الابواب (شرائط على سطح الهيكل) ----------
print("✏️ 5) رسم خطوط التصميم وفواصل الابواب…")


def add_ribbon(name, pts, width_ang=0.05, lift=0.006):
    v, f = [], []
    for (y, t) in pts:
        x1, z1, cz = section_xz(y, t)
        x2, z2, _ = section_xz(y, t + width_ang)
        n1 = math.hypot(x1, z1 - cz) or 1.0
        n2 = math.hypot(x2, z2 - cz) or 1.0
        v.append((x1 + x1 / n1 * lift, y, z1 + (z1 - cz) / n1 * lift))
        v.append((x2 + x2 / n2 * lift, y, z2 + (z2 - cz) / n2 * lift))
    for k in range(len(pts) - 1):
        a = 2 * k
        f.append((a, a + 2, a + 3, a + 1))
    m = bpy.data.meshes.new(name)
    m.from_pydata(v, [], f)
    m.update()
    ob = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat_gap)
    return ob


def mirror_x(ob):
    n = ob.copy()
    n.data = ob.data.copy()
    for vv in n.data.vertices:
        vv.co.x = -vv.co.x
    bpy.context.collection.objects.link(n)


def line_y(y0, t0, t1, n=36):
    return [(y0, t0 + (t1 - t0) * k / (n - 1)) for k in range(n)]


def line_t(t0, y0, y1, n=48):
    return [(y0 + (y1 - y0) * k / (n - 1), t0) for k in range(n)]


PI = math.pi
# فواصل الابواب
mirror_x(add_ribbon("Gap_DoorFront", line_y(0.62, -0.22 * PI, 0.30 * PI)))
mirror_x(add_ribbon("Gap_DoorRear", line_y(-0.85, -0.22 * PI, 0.30 * PI)))
mirror_x(add_ribbon("Gap_Rocker", line_t(1.83 * PI, 0.95, -1.05)))
# غطاء المحرك الامامي
mirror_x(add_ribbon("Gap_HoodSide", line_t(0.37 * PI, 2.10, 0.70)))
add_ribbon("Gap_HoodFront", line_y(2.10, 0.37 * PI, 0.63 * PI))
# غطاء المحرك الخلفي (السيارة وسطية المحرك!)
add_ribbon("Gap_Deck", line_y(-1.92, 0.38 * PI, 0.62 * PI))
# الخط الجانبي المميز (Beltline)
mirror_x(add_ribbon("Line_Belt", line_t(0.215 * PI, 2.02, -2.12), width_ang=0.028, lift=0.004))

# ---------- 5) العجلات الاحترافية (اطار + جنط 10 اذرع + مكبس + قرص) ----------
print("🛞 6) تصميم العجلات + المكابح…")
mat_tire = make_mat("MM_Tire", color=(0.02, 0.02, 0.022, 1), rough=0.85, bump=0.25)
mat_rim = make_mat("MM_Rim", color=(0.42, 0.43, 0.45, 1), metallic=1.0, rough=0.28)
mat_hub = make_mat("MM_Hub", color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.12)
mat_disc = make_mat("MM_Disc", color=(0.55, 0.55, 0.57, 1), metallic=1.0, rough=0.35)
mat_cal = make_mat("MM_Caliper", color=(0.7, 0.02, 0.02, 1), rough=0.3, coat=0.6)

for sx in (-1, 1):
    for cy in (1.35, -1.25):
        cx, cz = sx * 0.80, 0.34
        bpy.ops.mesh.primitive_torus_add(major_radius=0.235, minor_radius=0.105,
                                         location=(cx, cy, cz),
                                         rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_tire)
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cylinder_add(radius=0.215, depth=0.15,
                                            location=(cx, cy, cz),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_rim)
        bpy.ops.object.shade_smooth()
        # حافة الجنط اللامعة
        bpy.ops.mesh.primitive_torus_add(major_radius=0.215, minor_radius=0.018,
                                         location=(cx + sx * 0.085, cy, cz),
                                         rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_hub)
        bpy.ops.object.shade_smooth()
        # قرص المكبس
        bpy.ops.mesh.primitive_cylinder_add(radius=0.155, depth=0.022,
                                            location=(cx - sx * 0.02, cy, cz),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_disc)
        # المكبس الاحمر
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.055,
                                            location=(cx - sx * 0.02, cy + 0.125, cz + 0.045),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_cal)
        # الغطاء المركزي
        bpy.ops.mesh.primitive_cylinder_add(radius=0.048, depth=0.03,
                                            location=(cx + sx * 0.095, cy, cz),
                                            rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_hub)
        # 10 اذرع
        for k in range(10):
            th = 2 * math.pi * k / 10
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.017, depth=0.185,
                location=(cx + sx * 0.02, cy + 0.105 * math.sin(th), cz + 0.105 * math.cos(th)),
                rotation=(-th, 0, 0))
            bpy.context.object.data.materials.append(mat_rim)
            bpy.ops.object.shade_smooth()

# حواف اقواس العجلات (تريم داكن)
for sx in (-1, 1):
    for cy in (1.35, -1.25):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.445, minor_radius=0.02,
                                         location=(sx * 0.875, cy, 0.34),
                                         rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat_gap)
        bpy.ops.object.shade_smooth()

# ---------- 6) التفاصيل الاحترافية ----------
print("✨ 7) الاضاءات + المرايا + الجناح + الديفيوزر + الشكمان…")
mat_head = make_mat("MM_Headlight", color=(0.9, 0.93, 1, 1), rough=0.1,
                    emit=(0.85, 0.92, 1, 1), emit_str=3.0)
mat_led = make_mat("MM_LED", color=(1, 1, 1, 1), rough=0.2,
                   emit=(0.9, 0.95, 1, 1), emit_str=5.0)
mat_tail = make_mat("MM_Taillight", color=(0.75, 0.01, 0.01, 1), rough=0.15,
                    emit=(1, 0.02, 0.02, 1), emit_str=3.5)
mat_dark = make_mat("MM_Carbon", color=(0.028, 0.028, 0.032, 1), metallic=0.35,
                    rough=0.32, bump=0.12)
mat_chrome = make_mat("MM_Chrome", color=(0.85, 0.87, 0.9, 1), metallic=1.0, rough=0.1)


def ellipsoid(loc, scale, mat, rot=(0, 0, 0), seg=24, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=seg, ring_count=ring, location=loc)
    o = bpy.context.object
    o.scale = scale
    o.rotation_euler = rot
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


# اضاءات امامية + شريط LED
for sx in (-1, 1):
    ellipsoid((sx * 0.55, 2.06, 0.50), (0.235, 0.075, 0.105), mat_head,
              rot=(math.radians(-12), 0, sx * math.radians(20)))
    ellipsoid((sx * 0.55, 2.03, 0.585), (0.185, 0.028, 0.020), mat_led,
              rot=(math.radians(-12), 0, sx * math.radians(20)))

# اضاءات خلفية دائرية مزدوجة (اسلوب فراري)
for sx in (-1, 1):
    for dx in (0.42, 0.70):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.068, depth=0.055,
                                            location=(sx * dx, -2.31, 0.72),
                                            rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(mat_tail)
        bpy.ops.object.shade_smooth()

# فتحات الهواء
ellipsoid((0, 2.17, 0.27), (0.50, 0.075, 0.105), mat_dark)            # المصد الامامي
for sx in (-1, 1):
    ellipsoid((sx * 0.80, 1.92, 0.375), (0.10, 0.155, 0.085), mat_dark)   # فتحات الاجنحة
    ellipsoid((sx * 0.94, -0.95, 0.52), (0.07, 0.33, 0.135), mat_dark)    # فتحات جانبية
    ellipsoid((sx * 0.34, 1.32, 0.655), (0.135, 0.215, 0.014), mat_dark)  # فتحات الكبوت
    ellipsoid((sx * 0.32, -1.12, 1.075), (0.155, 0.255, 0.014), mat_dark) # فتحات غطاء المحرك

# المرايا الجانبية
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.17,
                                        location=(sx * 0.965, 0.60, 0.90),
                                        rotation=(0, sx * math.radians(65), 0))
    bpy.context.object.data.materials.append(mat_dark)
    ellipsoid((sx * 1.07, 0.585, 0.93), (0.055, 0.098, 0.048), mat_dark)

# الجناح الخلفي (منحنى Bezier)
cd = bpy.data.curves.new("MM_Spoiler", "CURVE")
cd.dimensions = "3D"
sp = cd.splines.new("BEZIER")
sp.bezier_points.add(2)
for p, (px, pz) in zip(sp.bezier_points, [(-0.82, 1.015), (0, 1.10), (0.82, 1.015)]):
    p.co = (px, -1.93, pz)
    p.handle_left_type = p.handle_right_type = "AUTO"
cd.extrude = 0.105
cd.bevel_depth = 0.021
cd.fill_mode = "FULL"
wing = bpy.data.objects.new("MM_Spoiler", cd)
bpy.context.collection.objects.link(wing)
wing.data.materials.append(mat_dark)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.027, depth=0.19,
                                        location=(sx * 0.58, -1.93, 0.945))
    bpy.context.object.data.materials.append(mat_dark)

# الديفيوزر الخلفي + زعانف
ellipsoid((0, -2.26, 0.225), (0.58, 0.155, 0.10), mat_dark)
for dx in (-0.28, 0.0, 0.28):
    ellipsoid((dx, -2.30, 0.235), (0.012, 0.115, 0.075), mat_dark)

# شكمان رباعي
for sx in (-1, 1):
    for dx in (0.13, 0.29):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.047, depth=0.13,
                                            location=(sx * dx, -2.36, 0.335),
                                            rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(mat_chrome)
        bpy.ops.object.shade_smooth()

# ---------- 7) استوديو تصوير احترافي ----------
print("💡 8) استوديو الاضاءة + الكاميرا (Depth of Field)…")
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

bpy.ops.object.empty_add(location=(0, 0.12, 0.56))
target = bpy.context.object
target.name = "AI_Target"


def track(obj, t):
    c = obj.constraints.new("TRACK_TO")
    c.target = t
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


bpy.ops.object.camera_add(location=(-4.7, 5.1, 1.8))
cam = bpy.context.object
cam.data.lens = 46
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

for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces[0].shading.type = "MATERIAL"
        area.spaces[0].region_3d.view_perspective = "CAMERA"

total = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
print("🏁 التصميم الاحترافي اكتمل! قطع مصممة: %d | مضلعات: %s" %
      (len([o for o in bpy.context.scene.objects if o.type == "MESH"]), format(total, ",")))
print("✏️ فواصل اpanels + خطوط تصميم + جناح + ديفيوزر + مكابح — كلها من صنع الذكاء!")
