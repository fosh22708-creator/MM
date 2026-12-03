# ============================================================
# AURORA GT — تايرات وجنوط مصممة خصيصاً للمفهوم (لا تمس التايرات المخزونة)
# مقاس متدرّج: أمامي 265/35 R21 — خلفي 305/30 R21
# جنط توربيني انسيابي (Aero-Turbine) بخمس شفرات ملتوية + فرامل مثقوبة وكاليبر بلون الجسم
# يبني 4 عجلات بأسماء Wheel_FR/FL/RR/RL في مواضع تركيبها على الهيكل
# ============================================================
import bpy, math

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic=0.0, roughness=0.4, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = coat
    return m

RUBBER = mat("TireRubber", (0.008,0.008,0.009), roughness=0.94)
RUBBER2= mat("TireSide",   (0.016,0.016,0.018), roughness=0.88)
RIMD   = mat("RimDark",    (0.05,0.055,0.065), metallic=0.9, roughness=0.30, coat=1.0)
RIMC   = mat("RimChrome",  (0.45,0.48,0.52),  metallic=1.0, roughness=0.14)
STEEL  = mat("BrakeSteel", (0.5,0.53,0.57),    metallic=0.95, roughness=0.34)
TEAL   = mat("CaliperTeal",(0.0,0.35,0.32),   metallic=0.2, roughness=0.3, coat=0.8)
DARK   = mat("DarkHole",   (0.004,0.004,0.005), roughness=0.9)

def set_mat(o, m): o.data.materials.append(m)
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def box(name, loc, dims, material, bevel=0.004, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name; ob.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = ob.modifiers.new("Bevel", 'BEVEL'); mod.width = bevel; mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    set_mat(ob, material); smooth(ob); return ob

def cyl(name, loc, radius, depth, material, rot=(math.pi/2,0,0), verts=36):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    set_mat(ob, material); smooth(ob); return ob

def torus(name, loc, major, minor, material, rot=(math.pi/2,0,0), maj=48, mino=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=maj, minor_segments=mino, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    set_mat(ob, material); smooth(ob); return ob

# ---- إطار بمقطع مدروس (Lathe حول محور Y) ----
def tire_mesh(name, W, Rt, Rr):
    prof = [(-W/2+0.012, Rr), (-W/2, Rr+0.028), (-W/2+0.006, Rr+0.075), (-W/2+0.028, Rt-0.055),
            (-W*0.30, Rt-0.018), (-W*0.16, Rt-0.004), (0.0, Rt), (W*0.16, Rt-0.004),
            (W*0.30, Rt-0.018), (W/2-0.028, Rt-0.055), (W/2-0.006, Rr+0.075), (W/2, Rr+0.028), (W/2-0.012, Rr)]
    SEG = 56; verts = []; faces = []
    for (yy, rr) in prof:
        for j in range(SEG):
            a = j/SEG*2*math.pi
            verts.append((rr*math.cos(a), yy, rr*math.sin(a)))
    P = len(prof)
    for i in range(P-1):
        for j in range(SEG):
            a=i*SEG+j; b=i*SEG+(j+1)%SEG; c=(i+1)*SEG+j; d=(i+1)*SEG+(j+1)%SEG
            faces.append((a,b,d)); faces.append((a,d,c))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops: uv.data[loop.index].uv = (0.5, 0.5)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    set_mat(ob, RUBBER); smooth(ob); return ob

def join_into(target, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()

def build_wheel(name, W, Rt=0.365, Rr=0.267):
    parts_tire = []
    t = tire_mesh(name+"_Tire", W, Rt, Rr); parts_tire.append(t)
    # أخاديد محيطية (3) بقراءة احترافية
    for gy in (-W*0.22, 0.0, W*0.22):
        parts_tire.append(torus(name+"_Groove", (0, gy, 0), Rt-0.001, 0.0035, DARK, maj=56, mino=6))
    # كتل مداس لا متماثلة على شكل V — صفّان متعاكسان
    NB = 54
    for i in range(NB):
        a = i/NB*2*math.pi
        for sgn, yo in ((-1, -W*0.235), (1, W*0.235)):
            ca, sa = math.cos(a), math.sin(a)
            b = box(name+"_Tread", ( (Rt-0.002)*ca, yo, (Rt-0.002)*sa ),
                    (0.009, W*0.40, 0.047), RUBBER2, bevel=0.003)
            b.rotation_euler = (0, -a, 0)  # توجيه مماسي حول المحور Y
            parts_tire.append(b)
    # حلقات جانبية منقوشة + واقي جنط
    for sy in (-1, 1):
        parts_tire.append(torus(name+"_SideRing", (0, sy*(W/2-0.004), 0), Rr+0.055, 0.0032, RUBBER2, maj=48, mino=6))
        parts_tire.append(torus(name+"_SideRing2", (0, sy*(W/2-0.004), 0), Rr+0.085, 0.0022, RUBBER2, maj=48, mino=6))
    join_into(t, parts_tire); t.name = name+"_Tire"

    parts_rim = []
    # برميل الجنط (أنبوب مفتوح حتى تظهر الفرامل خلف الشفرات)
    _bar = cyl(name+"_Barrel", (0,0.02,0), Rr-0.004, W*0.55, DARK, verts=40)
    import bmesh as _bm
    _b = _bm.new(); _b.from_mesh(_bar.data)
    _bm.ops.delete(_b, geom=[f for f in _b.faces if abs(f.normal.z) > 0.9], context='FACES')
    _b.to_mesh(_bar.data); _b.free()
    parts_rim.append(_bar)
    # شفة خارجية مصقولة
    parts_rim.append(torus(name+"_Lip", (0, -W/2+0.012, 0), Rr-0.008, 0.011, RIMC, maj=48, mino=10))
    # عشر زعانف توربينية رفيعة ملتوية (قراءة احترافية)
    for k in range(10):
        a = k/10*2*math.pi
        ca, sa = math.cos(a), math.sin(a)
        bl = box(name+"_Blade", (ca*0.130, -W/2+0.032, sa*0.130), (0.200, 0.026, 0.046), RIMD, bevel=0.006)
        bl.rotation_euler = (math.radians(30), -a, 0)
        parts_rim.append(bl)
    # حلقة داخلية كروم رفيعة تربط الزعانف بصرياً
    parts_rim.append(torus(name+"_InnerRing", (0, -W/2+0.034, 0), 0.205, 0.007, RIMC, maj=44, mino=8))
    # قرص مركزي + غطاء + صواميل
    parts_rim.append(cyl(name+"_Hub", (0, -W/2+0.030, 0), 0.052, 0.030, RIMD, verts=28))
    parts_rim.append(cyl(name+"_Cap", (0, -W/2+0.016, 0), 0.036, 0.012, TEAL, verts=24))
    for k in range(5):
        a = k/5*2*math.pi + 0.31
        parts_rim.append(cyl(name+"_Lug", (math.cos(a)*0.047, -W/2+0.018, math.sin(a)*0.047), 0.0085, 0.014, RIMC, verts=12))
    join_into(parts_rim[0], parts_rim); rim = bpy.context.active_object; rim.name = name+"_Rim"

    # قرص فرامل مثقوب + كاليبر بلون الجسم
    disc = cyl(name+"_Disc", (0, 0.015, 0), 0.185, 0.024, STEEL, verts=44)
    holes = []
    for k in range(14):
        a = k/14*2*math.pi
        holes.append(cyl(name+"_Hole", (math.cos(a)*0.150, 0.015, math.sin(a)*0.150), 0.011, 0.028, DARK, verts=10))
    join_into(disc, [disc]+holes); disc.name = name+"_Disc"
    cal = box(name+"_Caliper", (-0.135, 0.015, 0.105), (0.075, 0.075, 0.115), TEAL, bevel=0.012)
    return [t, rim, disc, cal]

# العجلة الأولى (أمامية يسرى من جهة الكاميرا -Y) ثم ننسخ الباقي
base = build_wheel("Wheel_FL", 0.27)
def place(objs, name, loc, flip):
    out = []
    for o in objs:
        n = o.copy(); n.name = o.name.replace("Wheel_FL", name)
        bpy.context.collection.objects.link(n)
        n.location = loc
        if flip: n.rotation_euler = (0, 0, math.pi)
        out.append(n)
    return out

for o in base: o.location = (1.45, -0.878, 0.365)
place(base, "Wheel_FR", (1.45, 0.878, 0.365), True)
place(base, "Wheel_RL", (-1.45, -0.862, 0.365), False)
place(base, "Wheel_RR", (-1.45, 0.862, 0.365), True)
# الخلفية أعرض: نكبّر سماكة العجلتين الخلفيتين قليلاً بمقياس Y
for o in bpy.data.objects:
    if o.name.startswith(("Wheel_RL", "Wheel_RR")):
        o.scale.y = 1.15

print("AURORA WHEELS OK:", len(bpy.data.objects), "objects")
