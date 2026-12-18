# @title 🧊 MM-3D (نسخة Kaggle/المستقلة) — توليد + عارض مدمج + تحميل بكيفك!
import os, sys, subprocess, glob, time, json, base64, struct

T0 = time.time()


def mark(msg):
    print("⏱️ [%4.0f ثانية] %s" % (time.time() - T0, msg))


BASE = "/kaggle/working/hunyuan3d-2mini"
DIT = os.path.join(BASE, "hunyuan3d-dit-v2-0")
WEIGHT_NAMES = ("model.fp16.safetensors", "model.fp16.ckpt", "model.safetensors", "model.ckpt")

# ========== 1) فحص GPU ==========
import torch
if torch.cuda.is_available():
    mark("🎮 GPU جاهز: %s ✅" % torch.cuda.get_device_name(0))
else:
    print("⚠️ لا يوجد GPU — فعّله من Settings ← Accelerator ← GPU T4")
    print("   (التوليد بدون GPU بطيئ جداً!)")

# ========== 2) الحزم ==========
PKGS = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
        "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
        "scipy", "pillow", "tqdm"]
need = []
for p in PKGS:
    name = p.split("<")[0].split("=")[0]
    mod = "PIL" if name == "pillow" else name.replace("-", "_")
    try:
        __import__(mod)
    except Exception:
        need.append(p)
if need:
    mark("تثبيت: %s" % need)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + need, check=False)
try:
    import hy3dgen  # noqa
except Exception:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "hy3dgen", "--no-deps"], check=False)
mark("الحزم جاهزة ✅")

# ========== 3) النموذج (اقتران config+weights من نفس مجلد dit) ==========
def st_has_model(path):
    if not path.endswith(".safetensors"):
        return os.path.getsize(path) > 1_000_000_000
    try:
        with open(path, "rb") as f:
            n = int.from_bytes(f.read(8), "little")
            hdr = json.loads(f.read(n))
        keys = [k for k in hdr.keys() if k != "__metadata__"]
        return any(k.startswith("model.") for k in keys)
    except Exception:
        return os.path.getsize(path) > 1_000_000_000


def normalize():
    """يختار ثنائي (config + اوزان) من نفس المجلد فقط — يفضّل مجلدات dit"""
    import yaml
    best = None
    for root, dirs, files in os.walk(BASE):
        if "config.yaml" not in files:
            continue
        cfgp = os.path.join(root, "config.yaml")
        try:
            c = yaml.safe_load(open(cfgp))
        except Exception:
            continue
        if not (isinstance(c, dict) and "model" in c and "vae" in c):
            continue
        ws = [os.path.join(root, f) for f in files
              if f in WEIGHT_NAMES and st_has_model(os.path.join(root, f))]
        score = (3 if ws else 0) + (1 if "dit" in root.lower() else 0)
        if best is None or score > best[0]:
            best = (score, cfgp, ws)
    if best is None:
        return False
    good_cfg, ws = best[1], best[2]
    cands = ws if ws else [os.path.join(dp, f) for dp, dn, fn in os.walk(BASE)
                           for f in fn if f in WEIGHT_NAMES]
    good_w = None

    def w_rank(w):
        return (1 if (w.endswith(".safetensors") and st_has_model(w)) else 0, os.path.getsize(w))

    for w in sorted(cands, key=w_rank, reverse=True):
        if st_has_model(w):
            good_w = w
            break
    if good_w is None:
        good_w = max(cands, key=os.path.getsize) if cands else None
    if good_w is None:
        return False
    target_cfg = os.path.join(DIT, "config.yaml")
    if os.path.realpath(good_cfg) != os.path.realpath(target_cfg):
        if os.path.islink(DIT):
            os.remove(DIT)
        if not os.path.isdir(DIT):
            os.makedirs(DIT)
        if os.path.exists(target_cfg):
            os.remove(target_cfg)
        os.rename(good_cfg, target_cfg)
    target_w = os.path.join(DIT, os.path.basename(good_w))
    if os.path.realpath(good_w) != os.path.realpath(target_w):
        if os.path.exists(target_w) and not st_has_model(target_w):
            os.remove(target_w)
        if not os.path.exists(target_w):
            os.rename(good_w, target_w)
    for f in os.listdir(DIT):
        p = os.path.join(DIT, f)
        if f in WEIGHT_NAMES and f != os.path.basename(target_w) and os.path.isfile(p) and not st_has_model(p):
            os.remove(p)
    try:
        import yaml
        c = yaml.safe_load(open(target_cfg))
        return (isinstance(c, dict) and "model" in c and "vae" in c
                and os.path.exists(target_w) and st_has_model(target_w))
    except Exception:
        return False


if os.path.isdir(BASE) and normalize():
    mark("النموذج موجود مسبقاً ✅")
else:
    mark("تنزيل النموذج من HF (~8GB — دقائق)…")
    from huggingface_hub import snapshot_download
    snapshot_download("tencent/Hunyuan3D-2mini", local_dir=BASE)
    assert normalize(), "❌ ترتيب النموذج فشل — امسح المجلد واعد المحاولة"
    mark("النموذج جاهز ✅")

kw = {}
for name, k in (("model.fp16.safetensors", {}),
                ("model.safetensors", dict(variant=None)),
                ("model.fp16.ckpt", dict(use_safetensors=False, variant="fp16")),
                ("model.ckpt", dict(use_safetensors=False, variant=None))):
    p = os.path.join(DIT, name)
    if os.path.exists(p) and st_has_model(p):
        kw = k
        break

# ========== 4) اختر صورك! ==========
import ipywidgets as widgets
from IPython.display import display, HTML

up = widgets.FileUpload(accept="image/*", multiple=True, description="📷 اختر الصور")
display(up)
print("⏳ اختر الصورة من الزر اعلاه…")
while True:
    items = up.value
    if items:
        break
    time.sleep(1)

if isinstance(items, dict):
    items = [{"name": k, "content": v["content"]} for k, v in items.items()]
imgs = []
for i, it in enumerate(items):
    safe = "".join(ch for ch in it["name"] if ch.isalnum() or ch in "._-") or "img.png"
    p = "/kaggle/working/mm_in_%d_%s" % (i, safe)
    open(p, "wb").write(bytes(it["content"]))
    imgs.append(p)
    print("✅", it["name"])
assert imgs, "⚠️ ما اخترت صورة"

# ========== 5) التوليد (subprocess) ==========
conv_code = r'''
import json, sys, torch
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
BASE, KWJ, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]
imgs = sys.argv[4:]
KW = json.loads(KWJ)
if not torch.cuda.is_available():
    KW.update(device="cpu", dtype=torch.float32)
p = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(BASE, **KW)
for i, img in enumerate(imgs):
    mesh = p(image=img)[0]
    out = OUTDIR + "/MM3D_%d.glb" % i
    mesh.export(out)
    print("DONE", out, len(mesh.faces), flush=True)
'''
outdir = "/kaggle/working/mm_out"
os.makedirs(outdir, exist_ok=True)
for f in glob.glob(outdir + "/MM3D_*.glb"):
    os.remove(f)
mark("بدء التوليد… (1.5-3 دقائق مع GPU)")
r = subprocess.run([sys.executable, "-c", conv_code, BASE, json.dumps(kw), outdir] + imgs,
                   capture_output=True, text=True)
print(r.stdout[-1500:])
if r.returncode != 0:
    if r.returncode < 0:
        print("💥 انهيار (إشارة %d)" % (-r.returncode))
    err = r.stderr or ""
    print(err[:3000] if len(err) < 6000 else err[:3000] + "\n...\n" + err[-3000:])
    raise SystemExit("❌ فشل التوليد")

glbs = sorted(glob.glob(outdir + "/MM3D_*.glb"))
assert glbs, "❌ ما انتج شي"

# ========== 6) احصائيات دقيقة + عارض مدمج (بدون سيرفرات!) ==========
MODEL = glbs[-1]
data = open(MODEL, "rb").read()
jl = struct.unpack("<I", data[12:16])[0]
j = json.loads(data[20:20 + jl])
tris = verts = 0
for m in j.get("meshes", []):
    for p in m.get("primitives", []):
        if "indices" in p:
            tris += j["accessors"][p["indices"]]["count"] // 3
        else:
            tris += j["accessors"][p["attributes"]["POSITION"]]["count"] // 3
        verts += j["accessors"][p["attributes"]["POSITION"]]["count"]
mark("✅ التوليد كامل! 🔺 المضلعات: %s | ⚪ الرؤوس: %s" % (format(tris, ","), format(verts, ",")))

b64 = base64.b64encode(data).decode()
data_uri = "data:model/gltf-binary;base64," + b64
html = r'''<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<style>html,body{margin:0;height:100%;background:#14161b;overflow:hidden}canvas{display:block}
#info{position:fixed;top:10px;left:10px;right:10px;color:#9fe;background:rgba(0,0,0,.6);padding:9px 13px;border-radius:9px;font-family:system-ui,sans-serif;font-size:13px;z-index:5;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
#dl{color:#58e6ff;font-weight:800;text-decoration:none;border:1.5px solid #58e6ff;padding:6px 13px;border-radius:8px}
#load{position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);color:#9fe;font-family:system-ui,sans-serif}</style>
<script type="importmap">
{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"}}
</script></head><body>
<div id="info"><span>🖐️ اسحب للتدوير • مرّر/قرص للتكبير</span><a id="dl" href="#" download="MM3D_model.glb">📥 تحميل GLB</a></div>
<div id="load">⏳ تحميل النموذج…</div>
<script>
const DATA_URI = "__DATA_URI__";
document.getElementById('dl').href = DATA_URI;
</script>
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
new GLTFLoader().load(DATA_URI, (g)=>{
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
</script></body></html>'''.replace("__DATA_URI__", data_uri)

display(HTML(html))
print("👆 العارض اعلاه — نفس الملف بالضبط (بدون نقصان او زياده)!")
print("📥 التحميل بكيفك: زر «تحميل GLB» فوق العارض")
print("📂 الملفات ايضاً في: %s" % outdir)
