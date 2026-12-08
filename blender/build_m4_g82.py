# ============================================================
# BMW M4 Competition Coupé (G82) — هيكل بمحطات مرسومة وملامح G82 الحقيقية
# فلسفة مستعارة من كبار المصمّمين المدفوعين (انظر DESIGN-PHILOSOPHY.md):
#  - النِّسب أولاً: محور طويل، مقصورة متراجعة، وقفة عريضة
#  - خطّان فقط يبنيان الجسم كله؛ الباقي نحت وتوتّر سطحي (Tension)
#  - جسم انسيابي (Fuselage): أنف مستدير وذيل مقصوص حاد (Kamm)
#  - أحجام فوق العجلات، تقويس سلبي في الباب، ودسّ سفلي (Tuck-under)
# التشغيل داخل Blender عبر MCP أو: blender -b --python build_concept.py
# (يبني الهيكل فقط — بلا عجلات؛ التايرات المخزونة تُركّب للمعاينة فقط)
# ============================================================
import bpy, math
from mathutils import Vector

# تنظيف المشهد
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    pass

# ---------- خامات ----------
def mat(name, color, metallic=0.0, roughness=0.4, coat=0.0, emission=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bs.inputs: bs.inputs["Coat Roughness"].default_value = 0.05
    if emission:
        bs.inputs["Emission Color"].default_value = (*emission, 1)
        bs.inputs["Emission Strength"].default_value = estr
    if alpha < 1.0:
        bs.inputs["Alpha"].default_value = alpha
        m.surface_render_method = 'DITHERED'
    return m

PAINT  = mat("SaoPauloYellow", (0.32,0.54,0.005), metallic=0.08, roughness=0.20, coat=1.0)  # لون إطلاق G82
CARBON = mat("Carbon",  (0.012,0.014,0.018), metallic=0.6, roughness=0.35, coat=0.8)
BGLOSS = mat("BlackGloss", (0.004,0.005,0.008), metallic=0.8, roughness=0.12, coat=1.0)
MATT   = mat("MatteBlack", (0.008,0.008,0.01), roughness=0.95)
GLASSM = mat("Glass", (0.008,0.016,0.028), metallic=0.4, roughness=0.05, coat=1.0, alpha=0.48)
CHROME = mat("DarkChrome", (0.11,0.13,0.16), metallic=1.0, roughness=0.22)
LEDM   = mat("LightBlade", (0.85,0.93,1.0), emission=(0.55,0.8,1.0), estr=6.0, roughness=0.2)
TAILM  = mat("TailBlade", (0.3,0.0,0.02), emission=(1.0,0.04,0.08), estr=5.0, roughness=0.2)
LEATH  = mat("Leather", (0.006,0.006,0.008), roughness=0.85)
LEATHT = mat("LeatherTeal", (0.0,0.10,0.09), roughness=0.8)
SCREENM= mat("Screen", (0.01,0.03,0.08), emission=(0.1,0.3,0.8), estr=0.8, roughness=0.3)

# رقائق معدنية مجهرية في الطلاء
_nt = PAINT.node_tree
_nz = _nt.nodes.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 900; _nz.inputs['Detail'].default_value = 2
_bp = _nt.nodes.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.012; _bp.inputs['Distance'].default_value = 0.01
_nt.links.new(_nz.outputs['Fac'], _bp.inputs['Height'])
_nt.links.new(_bp.outputs['Normal'], _nt.nodes['Principled BSDF'].inputs['Normal'])

def set_mat(o, m): o.data.materials.append(m)
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def add_subdiv(o, levels=1):
    mod = o.modifiers.new("Subdiv", 'SUBSURF'); mod.levels = levels; mod.render_levels = levels
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    wn = o.modifiers.new("WN", 'WEIGHTED_NORMAL'); wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=wn.name)
    try:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))
    except Exception: pass

def cr_sample(stations, N):
    def cr(p0,p1,p2,p3,t):
        return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
    out = []
    for i in range(N):
        f = i/(N-1)*(len(stations)-1); idx = min(len(stations)-2, int(f)); t = f-idx
        out.append(tuple(cr(stations[max(0,idx-1)][k], stations[idx][k], stations[idx+1][k], stations[min(len(stations)-1,idx+2)][k], t) for k in range(4)))
    return out

def G(v, c, w):  # غاوسي
    return math.exp(-((v-c)/w)**2)

def crN(stations, N):
    def cr(p0,p1,p2,p3,t):
        return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
    out = []; K = len(stations[0])
    for i in range(N):
        f = i/(N-1)*(len(stations)-1); idx = min(len(stations)-2, int(f)); t = f-idx
        out.append(tuple(cr(stations[max(0,idx-1)][k], stations[idx][k], stations[idx+1][k], stations[min(len(stations)-1,idx+2)][k], t) for k in range(K)))
    return out

# ---------- مقطع جسم مرسوم بنقاط تحكم (كما يرسم المصممون المقطع العرضي) ----------
def _section_loop(s):
    x,zT,wT,zS,wS,zM,wM,zL,wL,zB,wB = s
    P = [(0.0,zT),(wT,zT-0.015),(wS,zS),(wM,zM),(wL,zL),(wB,zB+0.02),(0.0,zB)]
    loop = P + [(-yy,zz) for (yy,zz) in reversed(P[1:-1])]
    # تنعيم الحلقة بمنحنى Catmull-Rom مغلق (يمنع كسر الانعكاس عند نقاط التحكم)
    sm = []; n = len(loop)
    for i in range(n):
        p0 = loop[(i-1)%n]; p1 = loop[i]; p2 = loop[(i+1)%n]; p3 = loop[(i+2)%n]
        for j in range(4):
            u = j/4
            yy = 0.5*((2*p1[0])+(-p0[0]+p2[0])*u+(2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*u*u+(-p0[0]+3*p1[0]-3*p2[0]+p3[0])*u*u*u)
            zz = 0.5*((2*p1[1])+(-p0[1]+p2[1])*u+(2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*u*u+(-p0[1]+3*p1[1]-3*p2[1]+p3[1])*u*u*u)
            sm.append((yy,zz))
    return sm, (zT+zB)/2

def profile(s, th):
    loop, cz = _section_loop(s)
    x = s[0]
    dy, dz = math.cos(th), math.sin(th)
    best = None
    n = len(loop)
    for i in range(n):
        ay,az = loop[i]; by,bz = loop[(i+1)%n]
        ex,ez = by-ay, bz-az
        den = dy*ez - dz*ex
        if abs(den) < 1e-9: continue
        ax, azz = ay, az-cz
        tt = (ax*ez - azz*ex)/den
        uu = (ax*dz - azz*dy)/den
        if tt > 1e-6 and -0.01 <= uu <= 1.01 and (best is None or tt < best):
            best = tt
    if best is None: best = 0.5
    yy = best*dy; zz = cz + best*dz
    # لمسات نحت فوق المقطع المرسوم
    yy *= 1 + 0.030*G(zz, s[3], 0.040)                                   # إبراز خط الكتف
    yy *= 1 - 0.05*G(zz, 0.55, 0.13)*G(x, 0.05, 0.80)                    # فراغ محفور بالباب
    yy *= 1 + (0.012*G(x, 1.4285, 0.40) + 0.015*G(x, -1.4285, 0.46))*G(zz, 0.72, 0.24)  # حجم فوق العجلات
    yy *= 1 - 0.025*G(x, 0.92, 0.16)*G(zz, 0.50, 0.16)                   # تحرير خلف القوس الأمامي
    return yy, zz

def ring(s, radial):
    return [(s[0],)+profile(s, j/radial*2*math.pi) for j in range(radial)]

def loft(name, stations, material, radial=36, subdiv=1, prof=None):
    sampled = crN(stations, 64) if prof else cr_sample(stations, 56)
    verts = []; faces = []
    for s in sampled:
        if prof: verts.extend(prof(s, radial))
        else:
            x, w, y0, y1 = s; mid = (y0+y1)/2; topH = y1-mid; botH = mid-y0
            for j in range(radial):
                th = j/radial*2*math.pi; co = math.cos(th); si = math.sin(th)
                yy = w*math.copysign(abs(co)**0.70, co)
                if si >= 0: zz = mid+topH*(si**0.50); yy *= 1-0.44*(si**1.1)
                else: zz = mid+botH*si
                verts.append((x, yy, zz))
    R = radial
    for i in range(len(sampled)-1):
        for j in range(R):
            a=i*R+j; b=i*R+(j+1)%R; c=(i+1)*R+j; d=(i+1)*R+(j+1)%R
            faces.append((a,d,b)); faces.append((a,c,d))
    for si2, flip in ((0, True), (len(sampled)-1, False)):
        s = sampled[si2]; ci = len(verts)
        _cz = (s[1]+s[9])/2 if prof else (s[2]+s[3])/2
        verts.append((s[0], 0, _cz))
        for j in range(R):
            a=si2*R+j; b=si2*R+(j+1)%R
            faces.append((ci,a,b) if flip else (ci,b,a))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        vi = loop.vertex_index
        uv.data[loop.index].uv = ((vi//R)/(len(sampled)-1)*4.0, (vi%R)/R) if vi < len(sampled)*R else (0.5, 0.5)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    set_mat(ob, material); smooth(ob)
    if subdiv: add_subdiv(ob, subdiv)
    return ob

def box(name, loc, dims, material, bevel=0.03, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name; ob.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = ob.modifiers.new("Bevel", 'BEVEL'); mod.width = bevel; mod.segments = 3
        bpy.ops.object.modifier_apply(modifier=mod.name)
    set_mat(ob, material); smooth(ob); return ob

def cyl(name, loc, radius, depth, material, rot=(math.pi/2,0,0), verts=36):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    set_mat(ob, material); smooth(ob); return ob

# ---------- الجسم: محطات مرسومة بنِسب GT كلاسيكية ----------
BODY_ST = [
    ( 2.42,0.580,0.200,0.540,0.290,0.440,0.320,0.300,0.260,0.280,0.120),
    ( 2.36,0.700,0.270,0.600,0.440,0.460,0.570,0.270,0.480,0.240,0.240),
    ( 2.22,0.795,0.330,0.760,0.330,0.550,0.600,0.300,0.622,0.190,0.622),
    ( 2.02,0.865,0.542,0.630,0.832,0.550,0.886,0.300,0.870,0.155,0.870),
    ( 1.78,0.948,0.620,0.780,0.900,0.550,0.972,0.300,0.963,0.140,0.936),
    ( 1.55,0.976,0.620,0.880,0.850,0.600,0.973,0.300,0.956,0.135,0.956),
    ( 1.45,0.986,0.620,0.880,0.872,0.800,0.976,0.300,0.948,0.135,0.948),
    ( 1.25,0.985,0.620,0.905,0.825,0.750,0.970,0.300,0.966,0.135,0.966),
    ( 1.00,0.995,0.800,0.900,0.850,0.550,0.978,0.300,0.962,0.135,0.936),
    ( 0.65,1.015,0.762,0.965,0.862,0.700,0.980,0.300,0.957,0.135,0.922),
    ( 0.30,1.170,0.800,1.130,0.954,0.750,0.994,0.300,0.961,0.135,0.926),
    ( 0.00,1.020,0.800,0.980,0.904,0.750,0.993,0.300,0.953,0.135,0.918),
    (-0.35,1.020,0.800,0.980,0.908,0.750,0.991,0.300,0.952,0.135,0.906),
    (-0.70,1.020,0.800,0.980,0.905,0.750,0.985,0.300,0.954,0.135,0.854),
    (-1.05,1.020,0.800,0.980,0.914,0.500,0.995,0.300,0.985,0.135,0.957),
    (-1.35,1.070,0.789,1.030,0.841,0.800,0.987,0.300,0.954,0.135,0.954),
    (-1.45,1.070,0.793,1.030,0.846,0.800,0.986,0.300,0.950,0.140,0.950),
    (-1.70,1.050,0.780,1.030,0.825,0.650,0.994,0.300,0.973,0.145,0.973),
    (-1.95,1.060,0.760,0.980,0.852,0.550,0.978,0.300,0.955,0.155,0.420),
    (-2.15,1.080,0.700,0.930,0.818,0.600,0.908,0.300,0.908,0.170,0.711),
    (-2.30,1.095,0.660,0.760,0.818,0.700,0.848,0.300,0.861,0.185,0.744),
    (-2.40,1.100,0.520,0.700,0.755,0.400,0.773,0.300,0.773,0.210,0.752),
    (-2.42,0.920,0.400,0.660,0.620,0.450,0.700,0.290,0.600,0.235,0.420),
    (-2.44,0.680,0.260,0.620,0.580,0.500,0.660,0.280,0.520,0.260,0.300),
]
body = loft("Body", BODY_ST, PAINT, radial=40, subdiv=1, prof=lambda s, r: ring(s, r))

# فتحات أقواس حقيقية + بطون داخلية
for _wx in (1.4285, -1.4285):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.405, depth=2.4, location=(_wx,0,0.365), rotation=(math.pi/2,0,0))
    _cut = bpy.context.active_object; _cut.name = "ArchCut"
    _mod = body.modifiers.new("Arch", 'BOOLEAN'); _mod.operation = 'DIFFERENCE'; _mod.solver = 'EXACT'; _mod.object = _cut
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=_mod.name)
    bpy.data.objects.remove(_cut, do_unlink=True)
    cyl("WheelWell", (_wx,0,0.365), 0.408, 1.15, MATT)

# شفاه أقواس بلون الجسم (حلقة مقصوصة عند سطح الجسم تقريباً بحلقة كاملة يخفي الجسم داخلها)
for _wx in (1.4285, -1.4285):
    for _sz in (1,-1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.418, minor_radius=0.018, major_segments=44, minor_segments=10,
                                         location=(_wx, _sz*0.82, 0.365), rotation=(math.pi/2,0,0))
        _lip = bpy.context.active_object; _lip.name = "ArchLip"
        import bmesh as _bm
        _b = _bm.new(); _b.from_mesh(_lip.data)
        _bm.ops.delete(_b, geom=[v for v in _b.verts if v.co.y < -0.06], context='VERTS')
        _b.to_mesh(_lip.data); _b.free()
        set_mat(_lip, PAINT); smooth(_lip)

# ---------- مقصورة متراجعة (غطاء طويل) وسقف منساب ----------
CABIN_ST = [
    (0.85,0.440,0.92,1.100),(0.62,0.700,0.92,1.126),(0.35,0.651,0.92,1.284),(0.05,0.700,0.92,1.412),(-0.30,0.700,0.92,1.442),(-0.65,0.700,0.92,1.442),(-1.00,0.694,0.92,1.435),(-1.35,0.700,0.92,1.330),(-1.65,0.660,0.92,1.218),(-1.85,0.536,0.92,1.060),
]
cabin = loft("Cabin", CABIN_ST, GLASSM, radial=28, subdiv=1)

# شريط سقف كاربوني يربط الزجاج بصرياً
def roof_band():
    sampled = cr_sample(CABIN_ST, 40); steps = 8; verts = []; faces = []
    for s in sampled:
        x,w,y0,y1 = s; mid=(y0+y1)/2; topH=y1-mid
        for j in range(steps+1):
            th = 0.85+(2.29-0.85)*j/steps; co=math.cos(th); si=math.sin(th)
            yy = w*math.copysign(abs(co)**0.70, co); yy *= 1-0.50*(si**1.1)
            zz = mid+topH*(max(si,0)**0.52)
            verts.append((x, yy*1.016, zz+0.006))
    cols = steps+1
    for i in range(len(sampled)-1):
        for j in range(steps):
            a=i*cols+j; b=a+1; c=a+cols; d=c+1
            faces.append((a,d,b)); faces.append((a,c,d))
    me = bpy.data.meshes.new("RoofBand"); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops: uv.data[loop.index].uv = (verts[loop.vertex_index][0]/5+0.5, verts[loop.vertex_index][2])
    ob = bpy.data.objects.new("RoofBand", me); bpy.context.collection.objects.link(ob)
    set_mat(ob, CARBON); smooth(ob); return ob
roof_band()
box("SharkFin", (-0.80,0,1.432), (0.17,0.024,0.05), BGLOSS, 0.012, rot=(0,0.16,0))

# ---------- فواصل أبواب تتبع السطح المنحوت ----------
def _off(s, yy, zz, f=1.008):
    cz = (s[1]+s[9])/2
    return yy*f, cz+(zz-cz)*f

def ribbon(name, pairs, material):
    verts = []; faces = []
    for a,b in pairs: verts.append(a); verts.append(b)
    for i in range(len(pairs)-1):
        a=i*2; b=a+1; c=a+2; d=a+3
        faces.append((a,d,b)); faces.append((a,c,d))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops: uv.data[loop.index].uv = (verts[loop.vertex_index][0]+2.5, verts[loop.vertex_index][2])
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    set_mat(ob, material); smooth(ob); return ob

_sampledB = crN(BODY_ST, 90)
def surf_pt(x0, th):
    s = min(_sampledB, key=lambda q: abs(q[0]-x0))
    yy, zz = profile(s, th)
    return s, yy, zz

for _sz in (1,-1):
    for _xn, _nm in ((0.62,"DoorLineF"), (-0.78,"DoorLineR")):
        pairs = []
        ths = [(-1.02 + 2.04*i/24) if _sz>0 else (math.pi-1.02 + 2.04*i/24) for i in range(25)]
        for th in ths:
            s, yy, zz = surf_pt(_xn, th)
            pairs.append(((s[0]-0.006, _off(s, yy, zz)[0], _off(s, yy, zz)[1]), (s[0]+0.006, _off(s, yy, zz)[0], _off(s, yy, zz)[1])))
        ribbon(_nm, pairs, MATT)
    # خط سفلي للباب
    pairs = []
    thc = -0.98 if _sz>0 else math.pi+0.98
    for s in [q for q in _sampledB if -0.78 <= q[0] <= 0.62]:
        row = []
        for th in (thc-0.045, thc+0.045):
            yy, zz = profile(s, th)
            row.append((s[0], _off(s, yy, zz, 1.011)[0], _off(s, yy, zz, 1.011)[1]))
        pairs.append(tuple(row))
    ribbon("DoorLineB", pairs, MATT)
    # مقبض مدمج Flush
    s, yy, zz = surf_pt(-0.55, -0.42 if _sz>0 else math.pi+0.42)
    box("DoorHandle", (-0.55, _sz*(abs(yy)+0.004), 0.86), (0.17,0.016,0.028), BGLOSS, 0.008)
    # مرآة انسيابية على ذراع + سطح عاكس
    box("MirrorArm", (0.62, _sz*0.90, 1.00), (0.075,0.12,0.02), BGLOSS, 0.008)
    box("Mirror", (0.58, _sz*0.965, 1.04), (0.19,0.085,0.080), BGLOSS, 0.036)
    box("MirrorGlass", (0.58, _sz*1.008, 1.04), (0.145,0.010,0.058), CHROME, 0.005)
    # عتبة سفلية داكنة (Light-catcher مقلوب: ظل يخفف الكتلة)
    box("SideSkirt", (-0.05, _sz*0.77, 0.155), (2.05,0.10,0.075), CARBON, 0.025)

# ---------- هوية ضوئية: شفرة أمامية كاملة العرض + شريط خلفي ----------
# شبك كليتي عمودي مزدوج (بصمة G82) بشرائح أفقية
for _sz in (1,-1):
    box("KidneyFrame", (2.415,_sz*0.125,0.565), (0.075,0.225,0.46), BGLOSS, 0.045)
    for _i in range(5):
        box("KidneySlat", (2.452,_sz*0.125,0.395+_i*0.082), (0.018,0.175,0.020), BGLOSS, 0.005)
box("PlateStrip", (2.44,0,0.475), (0.03,0.36,0.075), BGLOSS, 0.01)
box("PlateF", (2.458,0,0.475), (0.018,0.44,0.105), mat("PlateW",(0.85,0.87,0.90), roughness=0.4), 0.006)
# أنوار ليزر نحيفة زاوية بسطر DRL مضيء
for _sz in (1,-1):
    box("Headlight", (2.20,_sz*0.60,0.755), (0.24,0.37,0.075), BGLOSS, 0.032, rot=(0,-0.10,_sz*-0.30))
    box("DRL", (2.306,_sz*0.575,0.768), (0.035,0.27,0.024), LEDM, 0.010, rot=(0,-0.10,_sz*-0.30))
    box("DRL2", (2.296,_sz*0.585,0.73), (0.03,0.20,0.020), LEDM, 0.008, rot=(0,-0.10,_sz*-0.30))
    # مآخذ زوايا ضخمة بزعنفة عمودية
    box("CornerIntake", (2.30,_sz*0.68,0.35), (0.17,0.32,0.24), MATT, 0.045, rot=(0,-0.05,_sz*-0.18))
    box("IntakeFin", (2.345,_sz*0.60,0.35), (0.10,0.022,0.20), BGLOSS, 0.006, rot=(0,-0.05,_sz*-0.18))
# شريط سفلي مقوّس من 5 قطع يتبع انحناء الأنف (مأخذ سفلي نظيف بلا تقاطعات مسننة)
for _yy in (-0.52,-0.26,0.0,0.26,0.52):
    _xx = 2.445 - 0.10*(_yy/0.52)**2
    box("FrontLowerBand", (_xx,_yy,0.27), (0.08,0.30,0.20), BGLOSS, 0.03, rot=(0,-0.05,-_yy*0.50))

for _sz in (1,-1):
    box("TailHousing", (-2.415,_sz*0.52,0.825), (0.05,0.70,0.085), BGLOSS, 0.025, rot=(0,0.05,_sz*0.05))
    box("TailLight", (-2.438,_sz*0.485,0.83), (0.028,0.58,0.042), TAILM, 0.012, rot=(0,0.05,_sz*0.05))
    box("TailCorner", (-2.368,_sz*0.818,0.822), (0.17,0.045,0.038), TAILM, 0.010, rot=(0,0.05,_sz*0.35))
box("PlateRecess", (-2.462,0,0.60), (0.025,0.56,0.15), MATT, 0.01)
box("PlateR", (-2.478,0,0.60), (0.015,0.50,0.115), mat("PlateW",(0.85,0.87,0.90), roughness=0.4), 0.005)
# عوادم رباعية (اثنان لكل جهة) داخل الديفيوزر
for _sz in (1,-1):
    for _yy in (0.52, 0.68):
        cyl("ExhaustTip", (-2.47,_sz*_yy,0.26), 0.048, 0.13, CHROME, rot=(0,math.pi/2,0), verts=20)
        cyl("ExhaustHole", (-2.518,_sz*_yy,0.26), 0.038, 0.02, MATT, rot=(0,math.pi/2,0), verts=16)
# ذيل مقصوص: شفة Ducktail كاربونية
box("Ducktail", (-2.33,0,0.885), (0.20,1.28,0.030), CARBON, 0.012, rot=(0,0.10,0))
# ديفيوزر بزعانف
box("Diffuser", (-2.375,0,0.235), (0.24,0.62,0.13), CARBON, 0.03, rot=(0,0.05,0))
for _sz in (1,-1):
    box("DiffuserSide", (-2.31,_sz*0.508,0.230), (0.22,0.55,0.12), CARBON, 0.025, rot=(0,0.05,_sz*0.38))
for _i in range(5):
    box("DiffFin", (-2.40, -0.48+_i*0.24, 0.225), (0.20,0.016,0.11), BGLOSS, 0.005, rot=(0,0.05,0))
# شعار مفهوم أصلي: قرص معدني أمام/خلف
bpy.ops.mesh.primitive_torus_add(major_radius=0.034, minor_radius=0.008, major_segments=28, minor_segments=8, location=(2.432,0,0.47), rotation=(0,math.pi/2,0))
_bf = bpy.context.active_object; _bf.name = "BadgeF"; set_mat(_bf, CHROME); smooth(_bf)
cyl("BadgeFCore", (2.43,0,0.47), 0.030, 0.014, mat("BadgeBlue",(0.02,0.20,0.72), metallic=0.3, roughness=0.3, coat=0.8), rot=(0,math.pi/2,0))
bpy.ops.mesh.primitive_torus_add(major_radius=0.034, minor_radius=0.008, major_segments=28, minor_segments=8, location=(-2.452,0,0.66), rotation=(0,math.pi/2,0))
_br = bpy.context.active_object; _br.name = "BadgeR"; set_mat(_br, CHROME); smooth(_br)
cyl("BadgeRCore", (-2.45,0,0.66), 0.030, 0.014, mat("BadgeBlue",(0.02,0.20,0.72), metallic=0.3, roughness=0.3, coat=0.8), rot=(0,math.pi/2,0))

# خياشيم M (Air Breather) خلف العجلة الأمامية بلمسة كروم
for _sz in (1,-1):
    _s98 = min(_sampledB, key=lambda q: abs(q[0]-0.90))
    _rng = [(-1.2 + 2.4*i/60) if _sz>0 else (math.pi-1.2 + 2.4*i/60) for i in range(61)]
    _th = min(_rng, key=lambda a: abs(profile(_s98, a)[1]-0.62))
    _gy = abs(profile(_s98, _th)[0])
    box("MGill", (0.90, _sz*(_gy+0.002), 0.62), (0.17,0.028,0.095), MATT, 0.012)
    box("MGillFin", (0.90, _sz*(_gy+0.012), 0.635), (0.12,0.012,0.022), CHROME, 0.005)
    # ساق مرآة ثانية (بصمة مرايا M)
    box("MirrorStalk2", (0.64, _sz*0.90, 1.005), (0.05,0.12,0.018), BGLOSS, 0.006)
# ---------- داخلية مرئية عبر الزجاج ----------
box("InteriorTub", (-0.10,0,0.72), (2.0,1.02,0.22), LEATH, 0.07)
box("Dashboard", (0.52,0,0.93), (0.34,1.02,0.12), LEATH, 0.05, rot=(0,-0.22,0))
box("DashScreen", (0.44,0,0.99), (0.03,0.44,0.25), SCREENM, 0.008, rot=(0,-0.22,0))
box("DashTrim", (0.47,0,0.90), (0.02,0.95,0.03), CHROME, 0.006, rot=(0,-0.22,0))
bpy.ops.mesh.primitive_torus_add(major_radius=0.165, minor_radius=0.018, major_segments=32, minor_segments=10, location=(0.32,-0.33,0.99), rotation=(0,math.pi/2-0.30,0))
_sw = bpy.context.active_object; _sw.name = "SteeringWheel"; set_mat(_sw, LEATH); smooth(_sw)
box("SteerColumn", (0.44,-0.33,1.00), (0.22,0.05,0.05), LEATH, 0.015, rot=(0,-0.22,0))
def seat(name, x, sz):
    box(name+"Base", (x, sz*0.33, 0.80), (0.56,0.50,0.13), LEATH, 0.05)
    box(name+"Back", (x-0.27, sz*0.33, 0.94), (0.15,0.50,0.40), LEATH, 0.06, rot=(0,-0.24,0))
    box(name+"Insert", (x-0.185, sz*0.33, 0.95), (0.03,0.34,0.30), LEATHT, 0.012, rot=(0,-0.24,0))
    box(name+"Head", (x-0.38, sz*0.33, 1.12), (0.13,0.26,0.13), LEATH, 0.05, rot=(0,-0.24,0))
seat("SeatL", 0.02, -1); seat("SeatR", 0.02, 1)
box("RearBenchBase", (-1.08,0,0.80), (0.55,0.95,0.13), LEATH, 0.05)
box("RearBenchBack", (-1.33,0,0.90), (0.15,0.95,0.36), LEATH, 0.06, rot=(0,-0.24,0))
box("Console", (0.02,0,0.84), (0.70,0.24,0.10), LEATH, 0.04)

# خطوط إغلاق غطاء وصندوق تتبع سطح الجسم العلوي
def top_line(name, x0, x1, tha, thb):
    for sgn in (1,-1):
        pairs = []
        for s in [q for q in _sampledB if x0 <= q[0] <= x1]:
            row = []
            for th in ((tha, thb) if sgn>0 else (math.pi-thb, math.pi-tha)):
                yy, zz = profile(s, th)
                row.append((s[0], _off(s, yy, zz)[0], _off(s, yy, zz)[1]))
            pairs.append(tuple(row))
        ribbon(name, pairs, MATT)
top_line("HoodLine", 0.98, 2.30, 1.04, 1.12)
top_line("TrunkLine", -2.36, -1.58, 1.04, 1.12)

# تشذيب كروم على قاعدة الزجاج يتبع المقصورة
def glass_trim():
    sampled = cr_sample(CABIN_ST, 50)
    st = [s for s in sampled if -1.70 <= s[0] <= 0.78]
    for sgn in (1,-1):
        pairs = []
        for s in st:
            x,w,y0,y1 = s; mid=(y0+y1)/2; topH=y1-mid; botH=mid-y0
            row = []
            for th in ((-0.90,-0.83) if sgn>0 else (math.pi+0.83, math.pi+0.90)):
                co=math.cos(th); si=math.sin(th)
                yy = w*math.copysign(abs(co)**0.70, co)
                zz = mid+botH*si if si<0 else mid+topH*(si**0.50)
                if si>=0: yy *= 1-0.44*(si**1.1)
                row.append((x, yy*1.014, zz))
            pairs.append(tuple(row))
        ribbon("GlassTrim", pairs, BGLOSS)
glass_trim()

def end_seam(name, x_lo, x_hi, zt, f=1.008):
    for sgn in (1,-1):
        sts = [q for q in _sampledB if x_lo <= q[0] <= x_hi]
        rng = [(-1.2 + 2.4*i/60) if sgn>0 else (math.pi-1.2 + 2.4*i/60) for i in range(61)]
        ths = [min(rng, key=lambda a: abs(profile(s, a)[1]-zt)) for s in sts]
        for _sm in range(3):  # تنعيم تسلسل الزوايا حتى لا يتموّج الخط
            ths = [ths[0]] + [(ths[i-1]+2*ths[i]+ths[i+1])/4 for i in range(1, len(ths)-1)] + [ths[-1]]
        pairs = []
        for s, th in zip(sts, ths):
            row = []
            for thh in (th-0.035, th+0.035):
                yy, zz = profile(s, thh)
                row.append((s[0], _off(s, yy, zz, f)[0], _off(s, yy, zz, f)[1]))
            pairs.append(tuple(row))
        ribbon(name, pairs, MATT)
end_seam("FrontSeam", 2.02, 2.31, 0.52, f=1.003)
end_seam("RearSeam", -2.36, -2.02, 0.54)

# قوائم زجاج عمودية تتبع سطح المقصورة (تقسيم زجاج جانبي احترافي)
def cabin_pt(s, th):
    x,w,y0,y1 = s; mid=(y0+y1)/2; topH=y1-mid; botH=mid-y0
    co=math.cos(th); si=math.sin(th)
    yy = w*math.copysign(abs(co)**0.70, co)
    if si >= 0: zz = mid+topH*(si**0.50); yy *= 1-0.44*(si**1.1)
    else: zz = mid+botH*si
    return yy, zz
_cabS = cr_sample(CABIN_ST, 80)
for _px, _nm in ((-0.52,"BPillar"), (-1.08,"QuarterPillar")):
    _s = min(_cabS, key=lambda q: abs(q[0]-_px))
    for _sz in (1,-1):
        pairs = []
        ths = [(-1.05 + 2.0*i/20) if _sz>0 else (math.pi-1.05 + 2.0*i/20) for i in range(21)]
        for th in ths:
            row = []
            for dx in (-0.022, 0.022):
                yy, zz = cabin_pt(_s, th)
                _cm = (_s[2]+_s[3])/2
                row.append((_s[0]+dx, yy*1.024, _cm+(zz-_cm)*1.024))
            pairs.append(tuple(row))
        ribbon(_nm, pairs, BGLOSS)

# تنظيف QA أخير: دمج نقاط مكررة + إزالة عناصر منحلة
import bmesh as _bmq
for _o in list(bpy.data.objects):
    if _o.type != 'MESH': continue
    _b = _bmq.new(); _b.from_mesh(_o.data)
    _bmq.ops.remove_doubles(_b, verts=_b.verts, dist=0.0001)
    _bmq.ops.dissolve_degenerate(_b, edges=_b.edges, dist=0.0001)
    _b.to_mesh(_o.data); _b.free()

print("BMW M4 G82 BUILD OK:", len(bpy.data.objects), "objects")
