# @title 🖼️ عارض النموذج 3D تفاعلي — بنفس الدقة تماماً (بدون نقصان او زياده)
import os, glob, io, struct, json as js, subprocess, socket, time, re

# ---------- 1) ايجاد النموذج (نفس الملف بالضبط) ----------
MODEL = None
cands = sorted(glob.glob("/content/mm_out/MM3D_*.glb") + glob.glob("/content/MM3D_*.glb") + glob.glob("/content/mm_model.glb"))
if cands:
    MODEL = cands[-1]
    print("✅ النموذج موجود محلياً (نفس الملف):", MODEL)
else:
    print("⏬ تحميل النموذج من رابط الدرايف بحسابك (نفس الملف بالضبط)…")
    from google.colab import auth
    auth.authenticate_user()
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    drive = build("drive", "v3")
    req = drive.files().get_media(fileId="1ZpdHsEb4JaUHjfFFsjOKhBLQW_srQm4t")
    buf = io.BytesIO()
    down = MediaIoBaseDownload(buf, req)
    done = False
    while not done:
        status, done = down.next_chunk()
        if status:
            print("   ⏬ %d%%" % (status.progress() * 100))
    MODEL = "/content/MM3D_from_drive.glb"
    open(MODEL, "wb").write(buf.getvalue())

print("📦 الحجم: %.2f MB" % (os.path.getsize(MODEL) / 1e6))

# ---------- 2) احصائيات دقيقة (دليل: بدون نقصان او زياده) ----------
data = open(MODEL, "rb").read()
jl = struct.unpack("<I", data[12:16])[0]
j = js.loads(data[20:20 + jl])
tris = verts = 0
for m in j.get("meshes", []):
    for p in m.get("primitives", []):
        if "indices" in p:
            tris += j["accessors"][p["indices"]]["count"] // 3
        else:
            tris += j["accessors"][p["attributes"]["POSITION"]]["count"] // 3
        verts += j["accessors"][p["attributes"]["POSITION"]]["count"]
print("📊 الاحصائيات الدقيقة للملف:")
print("   🔺 المضلعات:", format(tris, ","))
print("   ⚪ الرؤوس:", format(verts, ","))

# ---------- 3) عارض three.js تفاعلي (الملف كما هو!) ----------
os.makedirs("/content/mm_viewer", exist_ok=True)
import shutil
shutil.copy(MODEL, "/content/mm_viewer/model.glb")
open("/content/mm_viewer/index.html", "w").write(r'''<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<style>html,body{margin:0;height:100%;background:#14161b;overflow:hidden}canvas{display:block}
#info{position:fixed;top:10px;left:10px;color:#9fe;background:rgba(0,0,0,.55);padding:8px 13px;border-radius:9px;font-family:system-ui,sans-serif;font-size:13px;z-index:5}
#load{position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);color:#9fe;font-family:system-ui,sans-serif}</style>
<script type="importmap">
{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"}}
</script></head><body>
<div id="info">🖐️ اسحب للتدوير • مرّر/قرص للتكبير</div>
<div id="load">⏳ تحميل النموذج…</div>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x14161b);
const cam = new THREE.PerspectiveCamera(50, innerWidth/innerHeight, 0.01, 200);
const controls = new OrbitControls(cam, renderer.domElement);
controls.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xffffff, 0x223344, 1.2));
const d1 = new THREE.DirectionalLight(0xffffff, 2.1); d1.position.set(4,6,5); scene.add(d1);
const d2 = new THREE.DirectionalLight(0x88aaff, 1.0); d2.position.set(-5,3,-4); scene.add(d2);
const d3 = new THREE.DirectionalLight(0xffddcc, 0.7); d3.position.set(0,-2,5); scene.add(d3);
new GLTFLoader().load('model.glb', (g)=>{
  document.getElementById('load').remove();
  const root = g.scene;
  scene.add(root);
  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const ctr = box.getCenter(new THREE.Vector3());
  root.position.sub(ctr);
  const r = Math.max(size.x, size.y, size.z) || 1;
  cam.position.set(r*1.35, r*0.85, r*1.45);
  controls.target.set(0,0,0);
  controls.update();
});
addEventListener('resize', ()=>{
  cam.aspect = innerWidth/innerHeight;
  cam.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
(function loop(){ requestAnimationFrame(loop); controls.update(); renderer.render(scene, cam); })();
</script></body></html>''')

print("🖥️ العرض داخل كولاب مباشرة (بدون اي روابط!)…")
subprocess.run("pkill -9 -f '[m]m_viewer_srv'; sleep 1", shell=True)
subprocess.Popen("python3 -m http.server 8090 --directory /content/mm_viewer >/content/mm_viewer_srv.log 2>&1 & echo started", shell=True)
time.sleep(2)
try:
    from google.colab import output as colab_output
    colab_output.serve_kernel_port_as_iframe(8090, height=700)
    print("👆 النموذج التفاعلي امامك اعلاه — اسحب لتدويره، وقرّب للتكبير!")
except Exception as e:
    print("⚠️ عرض داخلي:", e)

print("🌐 (اختياري) رابط خارجي لو اشتغل على شبكتك…")
subprocess.run("wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared && chmod +x /usr/local/bin/cloudflared", shell=True, check=False)
subprocess.Popen("cloudflared tunnel --url http://localhost:8090 >/content/cf_viewer.log 2>&1", shell=True)
url = None
for i in range(15):
    time.sleep(2)
    try:
        m = re.search(r"https://[-a-z0-9]+\.trycloudflare\.com", open("/content/cf_viewer.log").read())
        if m:
            url = m.group(0)
            break
    except Exception:
        pass
if url:
    print("   الرابط (اختياري):", url)
else:
    print("   لا يهم — العرض اعلاه داخل كولاب هو الاساسي ✅")

# ---------- 4) مكافأة: عرضه في بلندر (نفس الملف) ----------
show3d = '''
import bpy, math, mathutils
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath="__MODEL__")
objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent is None]
mn = mathutils.Vector((1e9, 1e9, 1e9)); mx = mathutils.Vector((-1e9, -1e9, -1e9))
for o in objs:
    for c in o.bound_box:
        w = o.matrix_world @ mathutils.Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2
size = max(mx - mn)
sc = 2.2 / size if size > 0 else 1
bpy.ops.object.empty_add(location=(0, 0, 0))
piv = bpy.context.object
for o in objs:
    o.parent = piv
    o.matrix_parent_inverse = piv.matrix_world.inverted()
piv.scale = (sc, sc, sc)
piv.location = (-ctr.x * sc, -ctr.y * sc, -mn.z * sc)
bpy.ops.object.camera_add(location=(3.1, -3.1, 2.0), rotation=(math.radians(66), 0, math.radians(45)))
bpy.context.scene.camera = bpy.context.object
bpy.ops.object.light_add(type="SUN", location=(3, -3, 6))
bpy.ops.object.light_add(type="AREA", location=(-3, -2, 4))
bpy.ops.object.select_all(action="SELECT")
try:
    bpy.ops.object.shade_smooth()
except Exception:
    pass
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces[0].shading.type = "MATERIAL"
        area.spaces[0].region_3d.view_perspective = "CAMERA"
print("BLENDER OK")
'''.replace("__MODEL__", MODEL)

try:
    s = socket.create_connection(("127.0.0.1", 9877), timeout=60)
    s.sendall((json.dumps({"id": "show_model", "code": show3d}) + "\n__END__\n").encode())
    resp = b""
    while True:
        ch = s.recv(65536)
        if not ch:
            break
        resp += ch
    s.close()
    print("🎁 النموذج ظهر في بلندر ايضاً (بنفس الملف)!")
except Exception:
    print("💡 بلندر غير مفتوح حالياً — العارض التفاعلي اعلاه يكفي!")
