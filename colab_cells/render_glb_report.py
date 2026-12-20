# -*- coding: utf-8 -*-
# MM: GLB render + analysis report — finds neymar_3d_model.glb (or any GLB) in Drive,
# renders 4 studio views with bpy (Cycles CPU), prints mesh stats, shows + auto-downloads PNGs.
import os, sys, subprocess, glob, textwrap
from google.colab import drive, files
from IPython.display import display, Image as IPyImage

print("🔎 ابحث عن النموذج في الدرايف...")
drive.mount('/content/drive')
glbs = sorted(glob.glob('/content/drive/MyDrive/**/neymar_3d_model.glb', recursive=True))
if not glbs:
    glbs = sorted(glob.glob('/content/drive/MyDrive/**/*.glb', recursive=True))
if glbs:
    GLB = glbs[0]
    print("✅ لقيت:", GLB)
else:
    print("⚠️ ما لقيت ملف GLB بالدرايف — ارفعه يدوياً:")
    up = files.upload()
    GLB = '/content/' + list(up.keys())[0]
    print("✅ ارتفع:", GLB)

print("📦 اجهّز محرك الرسم (bpy)...")
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'bpy'], check=False)

RENDERER = textwrap.dedent('''
    import bpy, os, sys, math
    from mathutils import Vector
    args = sys.argv[sys.argv.index('--')+1:]
    GLB, OUT = args[0], args[1]
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    verts = sum(len(o.data.vertices) for o in meshes)
    faces = sum(len(o.data.polygons) for o in meshes)
    mats = len(bpy.data.materials)
    imgs = len(bpy.data.images)
    print(f"MMSTATS|meshes={len(meshes)}|verts={verts}|faces={faces}|materials={mats}|images={imgs}")
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    center = (mn + mx) / 2
    size = max((mx - mn).length, 1e-3)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 720
    world = bpy.data.worlds.new('W'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.78, 0.79, 0.81, 1)
    bg.inputs[1].default_value = 1.0
    def area(name, loc, energy):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size
        ob = bpy.data.objects.new(name, d); ob.location = loc
        scene.collection.objects.link(ob)
        ob.rotation_euler = (center - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area('key',  center + Vector(( size*1.1, -size*1.2,  size*1.0)), 900*size)
    area('fill', center + Vector((-size*1.3, -size*0.7,  size*0.4)), 350*size)
    area('rim',  center + Vector(( 0.0,       size*1.5,  size*1.1)), 550*size)
    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 60
    cam = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam); scene.camera = cam
    views = {'front': 0, 'three_quarter': 45, 'left': 90, 'right': -90}
    for name, yaw in views.items():
        a = math.radians(yaw)
        dist = size * 1.55
        loc = center + Vector((math.sin(a)*dist, -math.cos(a)*dist, size*0.12))
        cam.location = loc
        cam.rotation_euler = (center - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(OUT, 'view_%s.png' % name)
        bpy.ops.render.render(write_still=True)
        print('MMRENDER|' + scene.render.filepath)
    print('MMDONE')
''')

with open('/tmp/mm_renderer.py', 'w') as f:
    f.write(RENDERER)

OUT = '/content/mm_glb_report'
print("🎬 ارسم 4 زوايا (CPU — دقيقة او دقيقتين)...")
r = subprocess.run([sys.executable, '/tmp/mm_renderer.py', GLB, OUT],
                   capture_output=True, text=True, timeout=1200)
tail = (r.stdout or '')[-1500:] + ((r.stderr or '')[-800:] if r.returncode != 0 else '')
print(tail)
if r.returncode != 0:
    print("❌ صار خطأ — ابعت لي النص فوق!")
    raise SystemExit(1)

for line in (r.stdout or '').splitlines():
    if line.startswith('MMSTATS|'):
        d = dict(x.split('=') for x in line.split('|')[1:])
        print("\n📊 احصائيات النموذج:")
        print(f"   🧩 اجزاء (Meshes): {d['meshes']}")
        print(f"   📐 رؤوس (Vertices): {d['verts']}")
        print(f"   🔺 مضلعات (Faces): {d['faces']}")
        print(f"   🎨 مواد (Materials): {d['materials']}")
        print(f" 🖼️ انسجة (Textures): {d['images']}")

pngs = sorted(glob.glob(OUT + '/*.png'))
print(f"\n🖼️ الرسومات: {len(pngs)}")
for p in pngs:
    display(IPyImage(filename=p))
print("📥 تحميل تلقائي على جهازك...")
for p in pngs:
    files.download(p)
print("✅✅ خلص! ابعت لي الصور هنا واقوم اوقيّم النموذج!")
