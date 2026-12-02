# مولّد سيارة BMW M4 داخل بلندر — يُستدعى من أزرار الإضافة
import bpy, math, os
from mathutils import Vector, Matrix

def build_bmw():
    # BMW M4 G82 — بناء احترافي داخل Blender (bpy) وتصدير GLB
    # التشغيل: LD_LIBRARY_PATH=/tmp/xlibs python3 blender/build_bmw.py

    # تنظيف المشهد يدوياً (بدون إعادة ضبط المصنع حتى لا تتعطل الإضافة)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for _c in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        pass


    # ---------- خامات Principled ----------
    def mat(name, color, metallic=0.0, roughness=0.4, coat=0.0, emission=None, estr=0.0, alpha=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (*color, 1)
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Roughness"].default_value = roughness
        if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = coat
        if emission:
            bs.inputs["Emission Color"].default_value = (*emission, 1)
            bs.inputs["Emission Strength"].default_value = estr
        if alpha < 1.0:
            bs.inputs["Alpha"].default_value = alpha
            m.surface_render_method = 'DITHERED'
        return m

    PAINT   = mat("Paint",      (0.72,0.82,0.012), metallic=0.0, roughness=0.32, coat=1.0)
    CARBON  = mat("Carbon",     (0.012,0.014,0.018), metallic=0.6, roughness=0.35, coat=0.8)
    BGLOSS  = mat("BlackGloss", (0.004,0.005,0.008), metallic=0.8, roughness=0.12, coat=1.0)
    MATT    = mat("MatteBlack", (0.008,0.008,0.01), roughness=0.95)
    GLASSM  = mat("Glass",      (0.004,0.008,0.014), metallic=0.9, roughness=0.05, coat=1.0)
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

    def set_mat(obj, material):
        obj.data.materials.append(material)

    def smooth(obj):
        for p in obj.data.polygons: p.use_smooth = True

    def add_subdiv(obj, levels=2):
        mod = obj.modifiers.new("Subdiv", 'SUBSURF'); mod.levels = levels; mod.render_levels = levels
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        wn = obj.modifiers.new("WN", 'WEIGHTED_NORMAL')
        bpy.ops.object.modifier_apply(modifier=wn.name)

    # ---------- توليد جسم Loft بمقاطع عرضية ----------
    def ring_points(s, radial, top_narrow, top_pow, narrow_pow):
        x, w, y0, y1 = s
        mid = (y0+y1)/2; topH = y1-mid; botH = mid-y0
        pts = []
        for j in range(radial):
            th = j/radial*2*math.pi; co = math.cos(th); si = math.sin(th)
            yy = w*math.copysign(abs(co)**0.72, co)
            if si >= 0:
                zz = mid + topH*(si**top_pow); yy *= 1-top_narrow*(si**narrow_pow)
            else:
                zz = mid + botH*si
            pts.append((x, yy, zz))
        return pts

    def loft_obj(name, stations, material, radial=20, top_narrow=0.15, top_pow=0.85, narrow_pow=2, subdiv=2):
        # تنعيم المحطات بـ Catmull-Rom (أخذ عينات)
        def cr(p0,p1,p2,p3,t):
            return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
        sampled = []
        N = 40
        for i in range(N):
            f = i/(N-1)*(len(stations)-1); idx = min(len(stations)-2, int(f)); t = f-idx
            row = []
            for k in range(4):
                row.append(cr(stations[max(0,idx-1)][k], stations[idx][k], stations[idx+1][k], stations[min(len(stations)-1,idx+2)][k], t))
            sampled.append(tuple(row))
        verts = []; faces = []
        for s in sampled:
            verts.extend(ring_points(s, radial, top_narrow, top_pow, narrow_pow))
        R = radial
        for i in range(len(sampled)-1):
            for j in range(R):
                a = i*R+j; b = i*R+(j+1)%R; c = (i+1)*R+j; d = (i+1)*R+(j+1)%R
                faces.append((a,d,b)); faces.append((a,c,d))
        # أغطية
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

    BODY_ST = [
        ( 2.48,0.45,0.42,0.60),( 2.42,0.84,0.30,0.69),( 2.26,0.92,0.23,0.78),( 1.95,0.95,0.21,0.85),
        ( 1.58,0.97,0.20,0.895),( 0.90,0.94,0.20,0.925),( 0.00,0.95,0.20,0.945),(-1.00,0.97,0.20,0.955),
        (-1.58,1.00,0.20,0.96),(-2.05,0.97,0.22,0.955),(-2.36,0.91,0.28,0.915),(-2.47,0.68,0.40,0.84),
    ]
    body = loft_obj("Body", BODY_ST, PAINT, radial=22, top_narrow=0.15)

    CABIN_ST = [
        ( 1.08,0.40,0.86,0.94),( 0.88,0.64,0.86,1.12),( 0.55,0.71,0.86,1.27),( 0.15,0.74,0.86,1.325),
        (-0.45,0.75,0.86,1.335),(-0.95,0.72,0.86,1.31),(-1.35,0.65,0.86,1.20),(-1.68,0.50,0.86,1.01),(-1.80,0.34,0.86,0.93),
    ]
    cabin = loft_obj("Cabin", CABIN_ST, GLASSM, radial=20, top_narrow=0.52, top_pow=0.55, narrow_pow=1.15)

    # سقف كاربون (شريط سطحي علوي)
    def band_obj(name, stations, material):
        verts=[]; faces=[]; steps=8
        sampled=[]
        N=30
        def cr(p0,p1,p2,p3,t): return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
        for i in range(N):
            f=i/(N-1)*(len(stations)-1); idx=min(len(stations)-2,int(f)); t=f-idx
            sampled.append(tuple(cr(stations[max(0,idx-1)][k],stations[idx][k],stations[idx+1][k],stations[min(len(stations)-1,idx+2)][k],t) for k in range(4)))
        for s in sampled:
            x,w,y0,y1=s; mid=(y0+y1)/2; topH=y1-mid
            for j in range(steps+1):
                th=0.85+(2.29-0.85)*j/steps; co=math.cos(th); si=math.sin(th)
                yy=w*math.copysign(abs(co)**0.72,co); yy*=1-0.52*(si**1.15)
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

    # ---------- صناديق بحواف Bevel ----------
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

    def torus(name, loc, major, minor, material, rot=(math.pi/2,0,0), maj=40, mino=14):
        bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=maj, minor_segments=mino, location=loc, rotation=rot)
        ob = bpy.context.active_object; ob.name = name
        set_mat(ob, material); smooth(ob); return ob

    # أرضية كاربون
    box("Underbody", (0,0,0.17), (4.45,1.62,0.13), CARBON, 0.05)
    # زعنفة قرش
    box("SharkFin", (-1.06,0,1.36), (0.20,0.032,0.085), BGLOSS, 0.014, rot=(0,0.22,0))

    # ---------- الواجهة ----------
    for sz in (-1,1):
        box("Kidney", (2.46,sz*0.29,0.52), (0.13,0.53,0.74), BGLOSS, 0.06)
        for i in range(6):
            box("GrilleSlat", (2.53,sz*0.29,0.26+i*0.105), (0.04,0.45,0.03), CHROME, 0.01)
        box("Intake", (2.44,sz*0.62,0.30), (0.09,0.42,0.20), HONEYM, 0.04)
        # أنوار أمامية
        box("Headlight", (2.38,sz*0.63,0.715), (0.13,0.44,0.135), BGLOSS, 0.05, rot=(0,0,sz*-0.2))
        box("DRL", (2.45,sz*0.63,0.735), (0.03,0.36,0.03), LEDM, 0.012, rot=(0,0,sz*-0.2))
        box("DRL2", (2.45,sz*0.645,0.685), (0.03,0.28,0.025), LEDM, 0.01, rot=(0,0,sz*-0.2))
    box("IntakeC", (2.36,0,0.29), (0.09,0.40,0.19), HONEYM, 0.04)
    box("Splitter", (2.46,0,0.145), (0.10,1.60,0.07), CARBON, 0.03)
    box("PlateF", (2.545,0,0.52), (0.025,0.70,0.15), PLATEM, 0.008)
    box("RoundelF", (2.50,0,0.86), (0.02,0.15,0.15), CHROME, 0.006)

    # ---------- الخلفية ----------
    box("RearBumper", (-2.46,0,0.40), (0.14,1.72,0.22), PAINT, 0.05)
    box("Spoiler", (-2.40,0,0.938), (0.30,1.50,0.045), CARBON, 0.02)
    box("Diffuser", (-2.47,0,0.25), (0.15,1.60,0.26), CARBON, 0.05)
    for sz in (-1,1):
        box("TailLight", (-2.50,sz*0.57,0.755), (0.05,0.58,0.10), TAILM, 0.02)
        box("Reflector", (-2.52,sz*0.79,0.42), (0.025,0.02,0.11), TAILM, 0.008)
    for zz in (-0.60,-0.40,0.40,0.60):
        cyl("Exhaust", (-2.56,zz,0.27), 0.052, 0.24, CHROME, rot=(0,math.pi/2,0))
    box("PlateR", (-2.53,0,0.55), (0.02,0.70,0.15), PLATEM, 0.008)

    # ---------- مرايا + عتبات + خياشيم ----------
    for sz in (-1,1):
        box("MirrorStalk", (0.82,sz*0.79,1.0), (0.15,0.22,0.028), BGLOSS, 0.012)
        box("Mirror", (0.85,sz*0.94,1.06), (0.21,0.14,0.115), CARBON, 0.05)
        box("SideSkirt", (-0.05,sz*0.745,0.225), (1.95,0.07,0.08), CARBON, 0.025)
        gill = box("Gill", (1.04,sz*0.95,0.65), (0.065,0.04,0.27), BGLOSS, 0.018); gill.rotation_euler = (0,-0.16,0)

    # ---------- داخلية ----------
    for sz in (-1,1):
        box("Seat", (-0.02,sz*0.35,0.93), (0.5,0.4,0.55), LEATHM, 0.09)
    box("SteeringWheel", (0.60,0.35,1.03), (0.30,0.05,0.30), MATT, 0.02)

    # ---------- أبواب منحنية (أصلها عند المفصلة) ----------
    def door_obj(name, sz):
        # رقعة من سطح الجسم بين x 0.70 و -0.82
        def cr(p0,p1,p2,p3,t): return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
        sampled=[]
        for i in range(50):
            f=i/49*(len(BODY_ST)-1); idx=min(len(BODY_ST)-2,int(f)); t=f-idx
            sampled.append(tuple(cr(BODY_ST[max(0,idx-1)][k],BODY_ST[idx][k],BODY_ST[idx+1][k],BODY_ST[min(len(BODY_ST)-1,idx+2)][k],t) for k in range(4)))
        st=[s for s in sampled if -0.83 <= s[0] <= 0.71]
        steps=12; verts=[]; faces=[]
        hinge=(0.70, sz*0.93, 0)
        for s in st:
            x,w,y0,y1=s; mid=(y0+y1)/2; topH=y1-mid; botH=mid-y0
            for j in range(steps+1):
                th=-1.04+2.08*j/steps; co=math.cos(th); si=math.sin(th)
                yy=w*math.copysign(abs(co)**0.72,co)
                if si>=0: zz=mid+topH*(si**0.85); yy*=1-0.15*si*si
                else: zz=mid+botH*si
                verts.append((x-hinge[0], sz*yy-hinge[1], zz))
        cols=steps+1
        for i in range(len(st)-1):
            for j in range(steps):
                a=i*cols+j; b=a+1; c=a+cols; d=c+1; faces.append((a,d,b)); faces.append((a,c,d))
        me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
        uvl=me.uv_layers.new(name="UVMap")
        for loop in me.loops: uvl.data[loop.index].uv=(verts[loop.vertex_index][0]+0.5, verts[loop.vertex_index][2])
        ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
        ob.location=hinge; set_mat(ob,PAINT); smooth(ob)
        # يد الباب
        return ob
    door_obj("Door_R", 1); door_obj("Door_L", -1)
    for sz, nm in ((1,"DoorHandle_R"),(-1,"DoorHandle_L")):
        box(nm, (-0.40,sz*0.805,0.78), (0.23,0.035,0.03), PAINT, 0.013)

    # ---------- عجلات (كل عجلة كائن واحد أصله عند المحور) ----------
    def build_wheel(name, wx, wy):
        parts=[]
        # إطار: حلقة torus مثخنة جانبياً
        t = torus("Tire_tmp", (0,0,0), 0.295, 0.098, TIREM)
        bpy.context.view_layer.objects.active=t
        # توسيع العرض على محور Y
        for v in t.data.vertices: v.co.z *= 1.5
        parts.append(t)
        barrel = cyl("Barrel_tmp", (0,0,0), 0.29, 0.24, RIMM)
        # إزالة وجهي الأسطوانة حتى لا يغطي الأسود قرص الفرامل
        import bmesh as _bm
        _b = _bm.new(); _b.from_mesh(barrel.data)
        _faces = [f for f in _b.faces if abs(f.normal.z) > 0.9]
        _bm.ops.delete(_b, geom=_faces, context='FACES')
        _b.to_mesh(barrel.data); _b.free()
        parts.append(barrel)
        disc = cyl("Disc_tmp", (0,0,0), 0.232, 0.25, BRAKEM); parts.append(disc)
        # أضلع الجنط: لوح موحّد (shapely) إن توفرت، وإلا صناديق احتياطية
        _plates_done = False
        try:
            # لوح أضلع موحّد لكل وجه: اتحاد كل المستطيلات بقطعة واحدة (لا أسطح متقاتلة)
            from shapely.geometry import Polygon as _Poly
            from shapely.ops import unary_union as _union
            _rects=[]
            def _rect(p1,p2,w):
                d=p2-p1; d.normalize(); n=Vector((-d.y,0,d.x))*(w/2)
                pp=[p1+n,p1-n,p2-n,p2+n]
                return _Poly([(q.x,q.z) for q in pp])
            for i in range(5):
                a=i/5*2*math.pi
                _rects.append(_rect(Vector((math.cos(a)*0.03,0,math.sin(a)*0.03)), Vector((math.cos(a)*0.19,0,math.sin(a)*0.19)), 0.058))
                for off in (-0.32,0.32):
                    _rects.append(_rect(Vector((math.cos(a+off)*0.13,0,math.sin(a+off)*0.13)), Vector((math.cos(a+off)*0.292,0,math.sin(a+off)*0.292)), 0.044))
            _star=_union(_rects)
            _polys=list(_star.geoms) if _star.geom_type=='MultiPolygon' else [_star]
            for _side in (1,-1):
                _verts=[]; _faces=[]
                for _poly in _polys:
                    _ring=list(_poly.exterior.coords)[:-1]
                    _base=len(_verts)
                    for (_px,_pz) in _ring: _verts.append((_px,_side*0.09,_pz))
                    for (_px,_pz) in _ring: _verts.append((_px,_side*0.2075,_pz))
                    _n=len(_ring)
                    _faces.append(tuple(_base+i for i in range(_n)))
                    # الوجه الخلفي مخفي داخل الجنط: لا نضيفه حتى لا يقاتل أسطحاً داخلية
                    for _i in range(_n):
                        _j=(_i+1)%_n
                        _faces.append((_base+_i,_base+_j,_base+_n+_j,_base+_n+_i))
                _me=bpy.data.meshes.new("Spokes"); _me.from_pydata(_verts,[],_faces); _me.update()
                _ob=bpy.data.objects.new("Spokes",_me); bpy.context.collection.objects.link(_ob)
                set_mat(_ob,RIMM); parts.append(_ob)
            _plates_done = True
        except ImportError:
            _plates_done = False
        if not _plates_done:
            for _side in (1,-1):
                for _i in range(5):
                    _a = _i/5*2*math.pi
                    _segs = [((math.cos(_a)*0.03,math.sin(_a)*0.03),(math.cos(_a)*0.19,math.sin(_a)*0.19),0.058),
                             ((math.cos(_a-0.32)*0.13,math.sin(_a-0.32)*0.13),(math.cos(_a-0.32)*0.292,math.sin(_a-0.32)*0.292),0.044),
                             ((math.cos(_a+0.32)*0.13,math.sin(_a+0.32)*0.13),(math.cos(_a+0.32)*0.292,math.sin(_a+0.32)*0.292),0.044)]
                    for (_p1,_p2,_w) in _segs:
                        _mx=(_p1[0]+_p2[0])/2; _mz=(_p1[1]+_p2[1])/2; _ln=math.hypot(_p2[0]-_p1[0],_p2[1]-_p1[1])
                        bpy.ops.mesh.primitive_cube_add(location=(_mx,_side*0.185,_mz))
                        _sp=bpy.context.active_object; _sp.dimensions=(_ln,0.045,_w)
                        _sp.rotation_euler=(0,-math.atan2(_p2[1]-_p1[1],_p2[0]-_p1[0]),0)
                        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
                        set_mat(_sp,RIMM); parts.append(_sp)
        cal = box("Caliper_tmp", (0.15,0,0.09), (0.09,0.20,0.095), CALIPM, 0.025); parts.append(cal)
        # دمج
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts: o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        wheel = bpy.context.active_object; wheel.name = name
        wheel.location = (wx, wy, 0.387)
        return wheel

    build_wheel("Wheel_FR", 1.58, 0.90); build_wheel("Wheel_FL", 1.58, -0.90)
    build_wheel("Wheel_RR", -1.58, 0.90); build_wheel("Wheel_RL", -1.58, -0.90)

    # تسمية + تصدير
    return [o.name for o in bpy.data.objects]