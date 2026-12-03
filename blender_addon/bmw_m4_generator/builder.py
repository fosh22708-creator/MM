# مولّد تلقائياً من blender/build_bmw.py — لا تحرّره يدوياً
import bpy, math, os
from mathutils import Vector

def build_bmw():
    # تنظيف المشهد يدوياً (حتى لا تتعطل الإضافة)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


    # ---------- خامات Principled ----------
    def mat(name, color, metallic=0.0, roughness=0.4, coat=0.0, emission=None, estr=0.0, alpha=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (*color, 1)
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Roughness"].default_value = roughness
        if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bs.inputs: bs.inputs["Coat Roughness"].default_value = 0.06
        if emission:
            bs.inputs["Emission Color"].default_value = (*emission, 1)
            bs.inputs["Emission Strength"].default_value = estr
        if alpha < 1.0:
            bs.inputs["Alpha"].default_value = alpha
            m.surface_render_method = 'DITHERED'
        return m

    PAINT   = mat("Paint",      (0.32,0.54,0.005), metallic=0.05, roughness=0.22, coat=1.0)
    PAINTD  = mat("PaintDark",  (0.22,0.38,0.004), metallic=0.05, roughness=0.30, coat=1.0)
    CARBON  = mat("Carbon",     (0.012,0.014,0.018), metallic=0.6, roughness=0.35, coat=0.8)
    BGLOSS  = mat("BlackGloss", (0.004,0.005,0.008), metallic=0.8, roughness=0.12, coat=1.0)
    MATT    = mat("MatteBlack", (0.008,0.008,0.01), roughness=0.95)
    GLASSM  = mat("Glass",      (0.01,0.02,0.035), metallic=0.4, roughness=0.06, coat=1.0, alpha=0.55)
    CHROME  = mat("DarkChrome", (0.11,0.13,0.16), metallic=1.0, roughness=0.22)
    TIREM   = mat("Tire",       (0.006,0.006,0.007), roughness=0.96)
    RIMM    = mat("RimBlack",   (0.008,0.009,0.011), metallic=0.0, roughness=0.32, coat=1.0)
    BRAKEM  = mat("BrakeDisc",  (0.55,0.58,0.62), metallic=0.95, roughness=0.32)
    CALIPM  = mat("Caliper",    (0.85,0.55,0.03), metallic=0.0, roughness=0.32, coat=0.6)
    LEDM    = mat("LED",        (0.8,0.92,1.0), emission=(0.45,0.75,1.0), estr=5.0, roughness=0.2)
    TAILM   = mat("TailLED",    (0.3,0.0,0.02), emission=(1.0,0.03,0.08), estr=4.0, roughness=0.2)
    HONEYM  = mat("Honeycomb",  (0.004,0.004,0.005), roughness=0.9)
    LEATHM  = mat("Leather",    (0.015,0.015,0.016), roughness=0.85)
    PLATEM  = mat("Plate",      (0.92,0.94,0.96), roughness=0.4)
    BLUEM   = mat("RoundelBlue",(0.02,0.20,0.72), metallic=0.3, roughness=0.25, coat=1.0)
    SCREENM = mat("Screen",     (0.01,0.03,0.08), emission=(0.1,0.3,0.8), estr=0.7, roughness=0.3)

    # رقائق لونية مجهرية داخل الطلاء تنكسر عليها الإضاءة
    _nt = PAINT.node_tree
    _nz = _nt.nodes.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 900; _nz.inputs['Detail'].default_value = 2
    _bp = _nt.nodes.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.015; _bp.inputs['Distance'].default_value = 0.01
    _nt.links.new(_nz.outputs['Fac'], _bp.inputs['Height'])
    _nt.links.new(_bp.outputs['Normal'], _nt.nodes['Principled BSDF'].inputs['Normal'])

    def set_mat(obj, material):
        obj.data.materials.append(material)

    def smooth(obj):
        for p in obj.data.polygons: p.use_smooth = True

    def add_subdiv(obj, levels=2):
        mod = obj.modifiers.new("Subdiv", 'SUBSURF'); mod.levels = levels; mod.render_levels = levels
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        wn = obj.modifiers.new("WN", 'WEIGHTED_NORMAL'); wn.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=wn.name)
        try:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))
        except Exception:
            pass

    def cr_sample(stations, N):
        def cr(p0,p1,p2,p3,t):
            return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
        sampled = []
        for i in range(N):
            f = i/(N-1)*(len(stations)-1); idx = min(len(stations)-2, int(f)); t = f-idx
            sampled.append(tuple(cr(stations[max(0,idx-1)][k], stations[idx][k], stations[idx+1][k], stations[min(len(stations)-1,idx+2)][k], t) for k in range(4)))
        return sampled

    # مقطع الجسم الاحترافي: كتف محدد وجوانب شبه عمودية (كما في السيارات الحقيقية)
    def body_profile(s, th):
        x,w,y0,y1 = s
        mid=(y0+y1)/2; topH=y1-mid; botH=mid-y0
        co=math.cos(th); si=math.sin(th)
        yy = w*math.copysign(abs(co)**0.30, co)
        if si>=0:
            zz = mid + topH*(si**0.55)
            yy *= 1-0.02*(si**2)
            yy *= 1-0.05*math.exp(-((si-0.25)/0.10)**2)   # تجويف عضلي تحت الكتف
            yy *= 1-0.17*math.exp(-((si-0.66)/0.065)**2)  # خط كتف حاد وواضح
            # انتفاخ رفرف/ردف فوق العجلات (ينحته المصممون يدوياً حول القوس)
            _swell = 0.045*math.exp(-((x-1.45)/0.52)**2) + 0.055*math.exp(-((x+1.45)/0.58)**2)
            if yy != 0:
                yy += math.copysign(_swell*math.exp(-((si-0.30)/0.20)**2), yy)
            # انحسار علوي (Tumblehome) في منطقة الأبواب كما في السيارات الحقيقية
            yy *= 1-0.05*math.exp(-((x+0.10)/0.85)**2)*(si**3)
        else:
            zz = mid + botH*si
            yy *= 1-0.045*math.exp(-((si+0.32)/0.09)**2)  # خط شخصية سفلي محفور
            yy *= 1-0.20*(si**2)  # دسّ القاع للداخل بقوة
        return yy, zz

    # ---------- جسم Loft بمقاطع عرضية ----------
    def ring_points(s, radial, top_narrow, top_pow, narrow_pow, side_pow=0.70, profile="std"):
        x, w, y0, y1 = s
        mid = (y0+y1)/2; topH = y1-mid; botH = mid-y0
        pts = []
        for j in range(radial):
            th = j/radial*2*math.pi
            if profile == "body":
                yy, zz = body_profile(s, th); pts.append((x, yy, zz)); continue
            co = math.cos(th); si = math.sin(th)
            yy = w*math.copysign(abs(co)**side_pow, co)
            if si >= 0:
                zz = mid + topH*(si**top_pow); yy *= 1-top_narrow*(si**narrow_pow)
            else:
                zz = mid + botH*si
            pts.append((x, yy, zz))
        return pts

    def loft_obj(name, stations, material, radial=24, top_narrow=0.15, top_pow=0.85, narrow_pow=2, subdiv=2, side_pow=0.70, profile="std"):
        sampled = cr_sample(stations, 48)
        verts = []; faces = []
        for s in sampled:
            verts.extend(ring_points(s, radial, top_narrow, top_pow, narrow_pow, side_pow, profile))
        R = radial
        for i in range(len(sampled)-1):
            for j in range(R):
                a = i*R+j; b = i*R+(j+1)%R; c = (i+1)*R+j; d = (i+1)*R+(j+1)%R
                faces.append((a,d,b)); faces.append((a,c,d))
        for si, flip in ((0, True), (len(sampled)-1, False)):
            s = sampled[si]; ci = len(verts); verts.append((s[0], 0, (s[2]+s[3])/2))
            for j in range(R):
                a = si*R+j; b = si*R+(j+1)%R
                faces.append((ci,a,b) if flip else (ci,b,a))
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            vi = loop.vertex_index
            if vi < len(sampled)*R:
                uv.data[loop.index].uv = ((vi//R)/(len(sampled)-1)*4.0, (vi%R)/R)
            else:
                uv.data[loop.index].uv = (0.5, 0.5)
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        set_mat(ob, material); smooth(ob)
        if subdiv: add_subdiv(ob, subdiv)
        return ob

    # هيكل v2: أنف منخفض، أكتاف خلفية أعرض (عضلات)، قاعدة عجلات أطول
    BODY_ST = [
        ( 2.42,0.52,0.36,0.58),( 2.36,0.82,0.27,0.70),( 2.20,0.88,0.23,0.76),( 2.00,0.93,0.20,0.83),
        ( 1.80,0.965,0.18,0.885),( 1.60,0.955,0.17,0.92),( 1.45,0.975,0.17,0.945),( 1.20,0.95,0.17,0.96),
        ( 1.00,0.925,0.17,0.97),( 0.60,0.905,0.17,0.975),( 0.20,0.90,0.17,0.98),(-0.20,0.905,0.17,0.98),
        (-0.60,0.92,0.17,0.975),(-1.00,0.95,0.17,0.97),(-1.45,1.005,0.17,0.96),(-1.80,1.00,0.18,0.955),
        (-2.00,0.96,0.20,0.945),(-2.20,0.90,0.24,0.915),(-2.36,0.80,0.30,0.875),(-2.42,0.64,0.37,0.82),
    ]
    body = loft_obj("Body", BODY_ST, PAINT, radial=36, subdiv=1, profile="body")

    # فتحات أقواس عجلات حقيقية (Boolean) — معيار أساسي في نماذج الألعاب
    for _wx in (1.45,-1.45):
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.43, depth=2.4, location=(_wx,0,0.365), rotation=(math.pi/2,0,0))
        _cut = bpy.context.active_object; _cut.name = "ArchCut"
        _mod = body.modifiers.new("Arch", 'BOOLEAN'); _mod.operation = 'DIFFERENCE'; _mod.solver = 'EXACT'; _mod.object = _cut
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.modifier_apply(modifier=_mod.name)
        bpy.data.objects.remove(_cut, do_unlink=True)

    # بطون أقواس داخلية داكنة — القوس تجويف حقيقي لا نفق ترى من خلاله
    for _wx in (1.45,-1.45):
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.428, depth=1.74, location=(_wx,0,0.365), rotation=(math.pi/2,0,0))
        _well = bpy.context.active_object; _well.name = "WheelWell"
        set_mat(_well, MATT); smooth(_well)

    # مقصورة زجاجية أنحف وأكثر انسيابية
    CABIN_ST = [
        ( 1.06,0.30,0.92,0.95),( 0.90,0.50,0.90,1.07),( 0.64,0.585,0.90,1.21),( 0.36,0.625,0.90,1.315),
        ( 0.05,0.645,0.90,1.365),(-0.25,0.65,0.90,1.375),(-0.55,0.64,0.90,1.365),(-0.85,0.615,0.90,1.325),
        (-1.15,0.565,0.90,1.25),(-1.45,0.49,0.90,1.14),(-1.72,0.35,0.90,0.99),(-1.84,0.25,0.90,0.93),
    ]
    cabin = loft_obj("Cabin", CABIN_ST, GLASSM, radial=24, subdiv=1, top_narrow=0.46, top_pow=0.48, narrow_pow=1.05)

    # سقف كاربون (شريط سطحي علوي فوق المقصورة)
    def band_obj(name, stations, material):
        verts=[]; faces=[]; steps=8
        sampled = cr_sample(stations, 34)
        for s in sampled:
            x,w,y0,y1=s; mid=(y0+y1)/2; topH=y1-mid
            for j in range(steps+1):
                th=0.85+(2.29-0.85)*j/steps; co=math.cos(th); si=math.sin(th)
                yy=w*math.copysign(abs(co)**0.70,co); yy*=1-0.52*(si**1.15)
                zz=mid+topH*(max(si,0)**0.55)
                verts.append((x, yy*1.01, zz+0.006))
        cols=steps+1
        for i in range(len(sampled)-1):
            for j in range(steps):
                a=i*cols+j; b=a+1; c=a+cols; d=c+1; faces.append((a,d,b)); faces.append((a,c,d))
        me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
        uvl=me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv=(verts[loop.vertex_index][0]/5+0.5, verts[loop.vertex_index][2])
        ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
        set_mat(ob,material); smooth(ob); return ob
    roof = band_obj("RoofCarbon", CABIN_ST, CARBON)

    # إطار زجاج سفلي منحني يتبع سطح المقصورة (كما في الألواح المدفوعة)
    def cabin_trim(name, sz):
        sampled = cr_sample(CABIN_ST, 60)
        st = [s for s in sampled if -1.60 <= s[0] <= 0.85]
        tha, thb = (-0.50, -0.37) if sz > 0 else (math.pi+0.37, math.pi+0.50)
        verts = []; faces = []
        for s in st:
            x, w, y0, y1 = s; mid = (y0+y1)/2; topH = y1-mid; botH = mid-y0
            for th in (tha, thb):
                co = math.cos(th); si = math.sin(th)
                yy = w*math.copysign(abs(co)**0.70, co)
                if si >= 0:
                    yy *= 1-0.46*(si**1.05); zz = mid+topH*(si**0.48)
                else:
                    zz = mid+botH*si
                verts.append((x, yy*1.012, zz))
        for i in range(len(st)-1):
            a = i*2; b = a+1; c = a+2; d = a+3
            faces.append((a, d, b)); faces.append((a, c, d))
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        uvl = me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv = (verts[loop.vertex_index][0]+2.5, verts[loop.vertex_index][2])
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        set_mat(ob, CHROME); smooth(ob); return ob
    cabin_trim("GlassTrim_R", 1); cabin_trim("GlassTrim_L", -1)


    # ---------- بدائيات ----------
    def box(name, loc, dims, material, bevel=0.03, rot=(0,0,0)):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
        ob = bpy.context.active_object; ob.name = name; ob.dimensions = dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if bevel > 0:
            mod = ob.modifiers.new("Bevel", 'BEVEL'); mod.width = bevel; mod.segments = 3
            bpy.ops.object.modifier_apply(modifier=mod.name)
        set_mat(ob, material); smooth(ob); return ob

    def cyl(name, loc, radius, depth, material, rot=(math.pi/2,0,0), verts=32):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
        ob = bpy.context.active_object; ob.name = name
        set_mat(ob, material); smooth(ob); return ob

    def torus(name, loc, major, minor, material, rot=(math.pi/2,0,0), maj=48, mino=16):
        bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=maj, minor_segments=mino, location=loc, rotation=rot)
        ob = bpy.context.active_object; ob.name = name
        set_mat(ob, material); smooth(ob); return ob

    # أرضية + زعنفة قرش
    # لا لوح قاع ظاهر — الديفيوزر والسبليتر يغطيان الطرفين
    box("SharkFin", (-0.92,0,1.33), (0.18,0.025,0.055), BGLOSS, 0.012, rot=(0,0.18,0))

    # (لا أعمدة منفصلة: الزجاج قطعة واحدة نظيفة)

    # ---------- الواجهة: شبك Kidney عمودي ضخم (بصمة G82) ----------
    for sz in (-1,1):
        box("KidneyFrame", (2.455,sz*0.23,0.44), (0.10,0.46,0.56), CHROME, 0.04)
        box("Kidney", (2.46,sz*0.23,0.44), (0.11,0.42,0.53), BGLOSS, 0.045)
        box("KidneyMesh", (2.49,sz*0.23,0.44), (0.03,0.37,0.47), HONEYM, 0.01)
        for i in range(7):
            box("GrilleSlat", (2.50,sz*0.23,0.235+i*0.075), (0.03,0.37,0.024), CHROME, 0.007)
        box("Intake", (2.42,sz*0.71,0.29), (0.10,0.32,0.21), HONEYM, 0.035)
        # أنوار أنحف بعدستين
        box("Headlight", (2.35,sz*0.60,0.665), (0.13,0.33,0.10), BGLOSS, 0.04, rot=(0,0,sz*-0.10))
        box("DRL", (2.42,sz*0.60,0.688), (0.025,0.26,0.022), LEDM, 0.009, rot=(0,0,sz*-0.10))
        box("DRL2", (2.42,sz*0.605,0.645), (0.025,0.21,0.019), LEDM, 0.008, rot=(0,0,sz*-0.10))
        cyl("Lens", (2.42,sz*0.52,0.665), 0.027, 0.022, LEDM, rot=(0,math.pi/2,0))
        cyl("Lens", (2.42,sz*0.68,0.665), 0.027, 0.022, LEDM, rot=(0,math.pi/2,0))
        box("LaserAccent", (2.42,sz*0.67,0.70), (0.022,0.08,0.015), BLUEM, 0.005)
        cyl("ProjRing", (2.405,sz*0.52,0.665), 0.034, 0.045, BGLOSS, rot=(0,math.pi/2,0))
        cyl("ProjRing", (2.405,sz*0.68,0.665), 0.034, 0.045, BGLOSS, rot=(0,math.pi/2,0))
        box("IntakeFin", (2.455,sz*0.71,0.29), (0.06,0.016,0.16), CARBON, 0.005)
    box("GrilleTop", (2.46,0,0.72), (0.08,1.0,0.04), BGLOSS, 0.018)
    box("IntakeC", (2.38,0,0.27), (0.09,0.34,0.17), HONEYM, 0.04)
    box("Splitter", (2.46,0,0.12), (0.20,1.80,0.08), CARBON, 0.03)
    box("LowerIntake", (2.42,0,0.185), (0.10,1.40,0.10), HONEYM, 0.03)
    for _sy in (-0.32,0.0,0.32):
        box("IntakeStrut", (2.45,_sy,0.185), (0.08,0.035,0.10), CARBON, 0.008)
    for _wz in (-1,1):
        box("SplitterWing", (2.38,_wz*0.84,0.15), (0.30,0.20,0.03), CARBON, 0.01, rot=(0,0,_wz*-0.22))
    box("PlateF", (2.515,0,0.43), (0.022,0.62,0.13), PLATEM, 0.008)
    # شعار دائري أمامي
    cyl("RoundelF", (2.45,0,0.705), 0.047, 0.018, CHROME, rot=(0,math.pi/2,0))
    cyl("RoundelFBlue", (2.465,0,0.705), 0.031, 0.02, BLUEM, rot=(0,math.pi/2,0))
    cyl("RoundelW", (2.467,0,0.705), 0.017, 0.021, PLATEM, rot=(0,math.pi/2,0))

    # ---------- الخلفية ----------
    box("RearBumper", (-2.46,0,0.42), (0.12,1.70,0.24), PAINT, 0.045)
    box("Spoiler", (-2.44,0,0.90), (0.26,1.44,0.045), CARBON, 0.014, rot=(0,-0.12,0))
    for _sz in (-1,1):
        box("SpoilerPlate", (-2.44,_sz*0.71,0.885), (0.20,0.02,0.075), CARBON, 0.008)
    box("Diffuser", (-2.47,0,0.25), (0.14,1.58,0.24), CARBON, 0.045)
    for i, fy in enumerate((-0.58,-0.19,0.19,0.58)):
        box("DiffuserFin", (-2.50,fy,0.22), (0.16,0.016,0.13), CARBON, 0.006)
    for sz in (-1,1):
        box("TailLight", (-2.50,sz*0.44,0.76), (0.045,0.52,0.07), TAILM, 0.018)
        for _ty in (0.30,0.44,0.58):
            box("TailSeg", (-2.525,sz*_ty,0.78), (0.02,0.014,0.07), BGLOSS, 0.004)
        box("TailLeg", (-2.50,sz*0.68,0.705), (0.04,0.07,0.13), TAILM, 0.014)
        box("TailStrip", (-2.50,sz*0.18,0.775), (0.035,0.12,0.028), TAILM, 0.008)
        box("Reflector", (-2.52,sz*0.68,0.40), (0.022,0.018,0.10), TAILM, 0.008)
    for zz in (-0.60,-0.40,0.40,0.60):
        cyl("Exhaust", (-2.56,zz,0.28), 0.055, 0.20, BGLOSS, rot=(0,math.pi/2,0))
        cyl("ExhaustTip", (-2.665,zz,0.28), 0.058, 0.03, CHROME, rot=(0,math.pi/2,0))
        cyl("ExhaustHole", (-2.685,zz,0.28), 0.040, 0.02, MATT, rot=(0,math.pi/2,0))
    box("PlateR", (-2.535,0,0.53), (0.02,0.62,0.13), PLATEM, 0.008)
    cyl("RoundelR", (-2.50,0,0.83), 0.045, 0.018, CHROME, rot=(0,math.pi/2,0))
    box("BadgeM4", (-2.51,0.50,0.68), (0.018,0.14,0.04), CHROME, 0.006)

    # ---------- جوانب: مرايا، عتبات، خياشيم M، أطر نوافذ، أقواس عجلات ----------
    for sz in (-1,1):
        box("MirrorStalk", (0.84,sz*0.80,1.0), (0.15,0.22,0.028), BGLOSS, 0.012)
        box("MirrorStalk2", (0.80,sz*0.87,0.965), (0.12,0.15,0.02), BGLOSS, 0.008)
        if sz == 1:
            cyl("FuelCap", (-1.88,0.955,0.72), 0.055, 0.014, MATT, rot=(math.pi/2,0,0), verts=24)
        box("Mirror", (0.87,sz*0.95,1.06), (0.21,0.14,0.115), CARBON, 0.05)
        box("MirrorLED", (0.90,sz*1.005,1.03), (0.15,0.02,0.022), LEDM, 0.006)
        box("SideSkirt", (-0.02,sz*0.88,0.185), (1.85,0.12,0.075), CARBON, 0.018)
        gill = box("Gill", (1.04,sz*0.935,0.70), (0.06,0.035,0.16), BGLOSS, 0.014); gill.rotation_euler = (0,-0.16,0)
        box("GillChrome", (1.06,sz*0.95,0.70), (0.03,0.02,0.11), CHROME, 0.006)
        # قوس عجلة أسود على حافة الفتحة الحقيقية
        for wx in (1.45,-1.45):
            _ay = 0.97 if wx > 0 else 1.00
            for _nm,_mt,_rad,_tb in (("ArchFlare", PAINT, 0.45, 0.05), ("ArchLip", MATT, 0.435, 0.016)):
                arch = torus(_nm, (wx,sz*_ay,0.365), _rad, _tb, _mt, maj=44, mino=10)
                bpy.context.view_layer.objects.active = arch
                import bmesh as _abm
                _ab = _abm.new(); _ab.from_mesh(arch.data)
                _del = [v for v in _ab.verts if v.co.z < 0.30]
                _abm.ops.delete(_ab, geom=_del, context='VERTS')
                _ab.to_mesh(arch.data); _ab.free()

    # ---------- داخلية ----------
    box("Dashboard", (0.62,0,0.98), (0.34,1.30,0.16), LEATHM, 0.05)
    for _vy in (-0.42,0.0,0.42):
        box("DashVent", (0.445,_vy,1.03), (0.02,0.24,0.035), MATT, 0.006)
    box("Screen", (0.50,-0.10,1.06), (0.03,0.42,0.15), SCREENM, 0.01, rot=(0,0,0.15))
    torus("SteeringWheel", (0.58,0.36,1.02), 0.16, 0.022, MATT, rot=(0,math.pi/2,0), maj=32, mino=10)
    for sz in (-1,1):
        box("Seat", (-0.05,sz*0.36,0.90), (0.52,0.42,0.52), LEATHM, 0.09)
        box("SeatBolster", (-0.05,sz*0.36-0.20,0.96), (0.46,0.09,0.44), LEATHM, 0.04)
        box("SeatBolster", (-0.05,sz*0.36+0.20,0.96), (0.46,0.09,0.44), LEATHM, 0.04)
        box("Headrest", (-0.22,sz*0.36,1.22), (0.16,0.24,0.14), LEATHM, 0.05)
    box("RearSeat", (-1.05,0,0.88), (0.45,1.05,0.42), LEATHM, 0.09)
    box("Console", (0.05,0,0.82), (0.85,0.26,0.14), CARBON, 0.04)

    # ---------- ألواح علوية مستقلة: غطاء محرك + صندوق (مع فواصل) ----------
    def top_patch(name, stations, material, xmin, xmax, lift=0.004, yscale=1.004, th0=0.95, th1=2.19):
        sampled = cr_sample(stations, 60)
        st = [s for s in sampled if xmin <= s[0] <= xmax]
        steps=10; verts=[]; faces=[]
        for s in st:
            x,w,y0,y1=s; mid=(y0+y1)/2; topH=y1-mid
            for j in range(steps+1):
                th=th0+(th1-th0)*j/steps
                yy,zz = body_profile(s, th)
                verts.append((x, yy*yscale, zz+lift))
        cols=steps+1
        for i in range(len(st)-1):
            for j in range(steps):
                a=i*cols+j; b=a+1; c=a+cols; d=c+1; faces.append((a,d,b)); faces.append((a,c,d))
        me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
        uvl=me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv=(verts[loop.vertex_index][0]+2.5, verts[loop.vertex_index][2])
        ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
        set_mat(ob,material); smooth(ob); return ob
    top_patch("HoodGap", BODY_ST, MATT, 0.97, 2.03, lift=0.002, yscale=1.003, th0=1.28, th1=1.86)
    top_patch("Hood", BODY_ST, PAINT, 0.98, 2.02, lift=0.005, th0=1.32, th1=1.82)
    top_patch("PowerDome", BODY_ST, PAINT, 1.02, 1.98, lift=0.016, th0=1.40, th1=1.74)
    top_patch("TrunkGap", BODY_ST, MATT, -2.32, -1.53, lift=0.002, yscale=1.003, th0=1.28, th1=1.86)
    top_patch("TrunkLid", BODY_ST, PAINT, -2.31, -1.54, lift=0.005, th0=1.32, th1=1.82)

    # شفرة شخصية جانبية غائرة اللون تتبع خط الكتف (تصميم أقوى من الجانب الأملس)
    def side_blade(name, sz):
        sampled = cr_sample(BODY_ST, 60)
        st = [s for s in sampled if -1.80 <= s[0] <= 0.85]
        tha, thb = (0.40, 0.62) if sz > 0 else (math.pi-0.62, math.pi-0.40)
        verts = []; faces = []
        for s in st:
            for th in (tha, thb):
                yy, zz = body_profile(s, th)
                verts.append((s[0], yy*1.012, zz+0.002))
        for i in range(len(st)-1):
            a = i*2; b = a+1; c = a+2; d = a+3
            faces.append((a, d, b)); faces.append((a, c, d))
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        uvl = me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv = (verts[loop.vertex_index][0]+2.5, verts[loop.vertex_index][2])
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        set_mat(ob, PAINTD); smooth(ob); return ob
    side_blade("SideBlade_R", 1); side_blade("SideBlade_L", -1)

    # فواصل ألواح حقيقية حول الباب (أمامي/خلفي/سفلي) — توقيع النماذج المدفوعة
    def _ribbon(name, pts_pairs, material):
        verts = []; faces = []
        for a, b in pts_pairs:
            verts.append(a); verts.append(b)
        for i in range(len(pts_pairs)-1):
            a = i*2; b = a+1; c = a+2; d = a+3
            faces.append((a, d, b)); faces.append((a, c, d))
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        uvl = me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv = (verts[loop.vertex_index][0]+2.5, verts[loop.vertex_index][2])
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        set_mat(ob, material); smooth(ob); return ob

    def door_vline(name, sz, x0):
        sampled = cr_sample(BODY_ST, 90)
        s = min(sampled, key=lambda q: abs(q[0]-x0))
        if sz > 0:
            ths = [-1.02 + 2.04*i/24 for i in range(25)]
        else:
            ths = [math.pi-1.02 + 2.04*i/24 for i in range(25)]
        pairs = []
        for th in ths:
            yy, zz = body_profile(s, th)
            pairs.append(((s[0]-0.006, yy*1.004, zz), (s[0]+0.006, yy*1.004, zz)))
        return _ribbon(name, pairs, MATT)

    def door_hline(name, sz):
        sampled = cr_sample(BODY_ST, 70)
        st = [s for s in sampled if -0.80 <= s[0] <= 0.66]
        thc = -0.98 if sz > 0 else math.pi+0.98
        pairs = []
        for s in st:
            row = []
            for th in (thc-0.045, thc+0.045):
                yy, zz = body_profile(s, th)
                row.append((s[0], yy*1.004, zz))
            pairs.append(tuple(row))
        return _ribbon(name, pairs, MATT)

    for _sz in (1, -1):
        door_vline("DoorLineF", _sz, 0.66)
        door_vline("DoorLineR", _sz, -0.80)
        door_hline("DoorLineB", _sz)

    # ---------- أبواب منحنية (أصلها عند المفصلة الأمامية) ----------
    def door_obj(name, sz, material=None, xscale=1.0, yscale=1.0, thmul=1.0, z_off=0.0):
        sampled = cr_sample(BODY_ST, 50)
        st = [s for s in sampled if -0.83 <= s[0] <= 0.69]
        steps=12; verts=[]; faces=[]
        hinge=(0.68, sz*0.93, 0)
        for s in st:
            x,w,y0,y1=s; mid=(y0+y1)/2; topH=y1-mid; botH=mid-y0
            for j in range(steps+1):
                th=(-1.04+2.08*j/steps)*thmul
                yy,zz = body_profile(s, th)
                verts.append(((x-hinge[0])*xscale, sz*(yy*yscale)-hinge[1], zz+z_off))
        cols=steps+1
        for i in range(len(st)-1):
            for j in range(steps):
                a=i*cols+j; b=a+1; c=a+cols; d=c+1; faces.append((a,d,b)); faces.append((a,c,d))
        me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
        uvl=me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv=(verts[loop.vertex_index][0]+0.5, verts[loop.vertex_index][2])
        ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
        ob.location=hinge; set_mat(ob, material or PAINT); smooth(ob)
        return ob
    doorR = door_obj("Door_R", 1); doorL = door_obj("Door_L", -1)
    bpy.context.view_layer.update()  # تحديث المصفوفات قبل الربط الأبوي
    innerR = door_obj("DoorInner_R", 1, LEATHM, yscale=0.982, z_off=0.0)
    innerR.parent = doorR; innerR.matrix_parent_inverse = doorR.matrix_world.inverted()
    innerL = door_obj("DoorInner_L", -1, LEATHM, yscale=0.982, z_off=0.0)
    innerL.parent = doorL; innerL.matrix_parent_inverse = doorL.matrix_world.inverted()
    # أيدي أبواب مدمجة تتحرك مع الباب (أبناء للأبواب)
    bpy.context.view_layer.update()
    for sz, door in ((1,doorR),(-1,doorL)):
        h = box("DoorHandle", (-0.42,sz*0.915,0.80), (0.17,0.03,0.028), PAINT, 0.012)
        h.parent = door
        h.matrix_parent_inverse = door.matrix_world.inverted()

    # ---------- عجلات v2: إطار أعرض، حافة فضية، أضلع نجمة، قرص مثقوب ----------
    def build_wheel(name, wx, wy):
        parts=[]
        t = torus("Tire_tmp", (0,0,0), 0.272, 0.093, TIREM)
        for v in t.data.vertices: v.co.z *= 1.55
        parts.append(t)
        # مداس: كتل مائلة متناوبة حول المحيط
        for _i in range(30):
            _a = _i/30*2*math.pi
            _tb = box("Tread_tmp", (math.cos(_a)*0.360, 0, math.sin(_a)*0.360), (0.012,0.245,0.048), TIREM, bevel=0.003, rot=(0.30 if _i%2 else -0.30, -_a, 0))
            parts.append(_tb)
        # حافة جنط فضية مصقولة عند الوجه الخارجي
        for _ss in (1,-1):
            _sw = torus("SidewallRing_tmp", (0,_ss*0.147,0), 0.295, 0.005, MATT); parts.append(_sw)
        for _ls in (1,-1):
            lip = torus("Lip_tmp", (0,_ls*0.20,0), 0.282, 0.015, CHROME); parts.append(lip)
        barrel = cyl("Barrel_tmp", (0,0,0), 0.285, 0.25, RIMM)
        import bmesh as _bm
        _b = _bm.new(); _b.from_mesh(barrel.data)
        _faces = [f for f in _b.faces if abs(f.normal.z) > 0.9]
        _bm.ops.delete(_b, geom=_faces, context='FACES')
        _b.to_mesh(barrel.data); _b.free()
        parts.append(barrel)
        disc = cyl("Disc_tmp", (0,0,0), 0.215, 0.26, BRAKEM); parts.append(disc)
        for _hi in range(12):
            _ha = _hi/12*2*math.pi
            _hole = cyl("Hole_tmp", (math.cos(_ha)*0.165,0,math.sin(_ha)*0.165), 0.013, 0.265, BGLOSS, verts=12); parts.append(_hole)
        for _hs in (1,-1):
            hub = cyl("Hub_tmp", (0,_hs*0.10,0), 0.075, 0.10, RIMM); parts.append(hub)
            cap = cyl("Cap_tmp", (0,_hs*0.155,0), 0.042, 0.02, CHROME); parts.append(cap)
            capb = cyl("CapBlue_tmp", (0,_hs*0.163,0), 0.026, 0.022, BLUEM); parts.append(capb)
            for i in range(5):
                a = i/5*2*math.pi + 0.6
                bolt = cyl("Bolt_tmp", (math.cos(a)*0.052,_hs*0.15,math.sin(a)*0.052), 0.011, 0.025, CHROME); parts.append(bolt)
        # لوح أضلع موحّد (اتحاد shapely) لكل وجه — بلا أسطح متقاتلة
        from shapely.geometry import Polygon as _Poly
        from shapely.ops import unary_union as _union
        _rects=[]
        def _rect(p1,p2,w):
            d=p2-p1; d.normalize(); n=Vector((-d.y,0,d.x))*(w/2)
            pp=[p1+n,p1-n,p2-n,p2+n]
            return _Poly([(q.x,q.z) for q in pp])
        for i in range(5):
            a=i/5*2*math.pi
            _rects.append(_rect(Vector((math.cos(a)*0.03,0,math.sin(a)*0.03)), Vector((math.cos(a)*0.20,0,math.sin(a)*0.20)), 0.078))
            for off in (-0.30,0.30):
                _rects.append(_rect(Vector((math.cos(a+off)*0.11,0,math.sin(a+off)*0.11)), Vector((math.cos(a+off)*0.275,0,math.sin(a+off)*0.275)), 0.056))
        _star=_union(_rects)
        _polys=list(_star.geoms) if _star.geom_type=='MultiPolygon' else [_star]
        for _side in (1,-1):
            _verts=[]; _faces=[]
            for _poly in _polys:
                _ring=list(_poly.exterior.coords)[:-1]
                _base=len(_verts)
                for (_px,_pz) in _ring: _verts.append((_px,_side*0.085,_pz))
                for (_px,_pz) in _ring: _verts.append((_px,_side*0.215,_pz))
                _n=len(_ring)
                _faces.append(tuple(_base+i for i in range(_n)))
                for _i in range(_n):
                    _j=(_i+1)%_n
                    _faces.append((_base+_i,_base+_j,_base+_n+_j,_base+_n+_i))
            _me=bpy.data.meshes.new("Spokes"); _me.from_pydata(_verts,[],_faces); _me.update()
            _ob=bpy.data.objects.new("Spokes",_me); bpy.context.collection.objects.link(_ob)
            set_mat(_ob,RIMM); parts.append(_ob)
        cal = box("Caliper_tmp", (0.155,0,0.10), (0.095,0.21,0.10), CALIPM, 0.025); parts.append(cal)
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts: o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        wheel = bpy.context.active_object; wheel.name = name
        wheel.location = (wx, wy, 0.365)
        return wheel

    build_wheel("Wheel_FR", 1.45, 0.88); build_wheel("Wheel_FL", 1.45, -0.88)
    build_wheel("Wheel_RR", -1.45, 0.88); build_wheel("Wheel_RL", -1.45, -0.88)

    # تسمية + تصدير
    print("Objects:", [o.name for o in bpy.data.objects])
    return [o.name for o in bpy.data.objects]