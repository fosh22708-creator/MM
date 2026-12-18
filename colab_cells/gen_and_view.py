# @title 🧊 توليد + عارض — اختر صورة ← ولّد ← ينزل لجهازك ويظهر تفاعلي!
import os, sys, subprocess, glob, time, json, tarfile, shutil, struct

T0 = time.time()


def mark(msg):
    print("⏱️ [%4.0f ثانية] %s" % (time.time() - T0, msg))


CACHE = "/content/drive/MyDrive/MM3D_cache"
BASE = "/content/hunyuan3d-2mini"
DIT = os.path.join(BASE, "hunyuan3d-dit-v2-0")
WEIGHT_NAMES = ("model.fp16.safetensors", "model.fp16.ckpt", "model.safetensors", "model.ckpt")

# ========== 1) قوقل درايف + فحص GPU ==========
from google.colab import drive, files as colab_files
drive.mount("/content/drive")
mark("قوقل درايف جاهز")

import torch
if torch.cuda.is_available():
    mark("🎮 GPU جاهز: %s ✅" % torch.cuda.get_device_name(0))
else:
    print("⚠️⚠️ لا يوجد GPU — التوليد سيكون بطيئاً جداً (نصف ساعة+)!")
    print("👉 الحل: القائمة ≡ ← Runtime (تشغيل) ← Change runtime type ← اختر T4 GPU ← Save")
    print("   ثم اعد تشغيل الخلية — يصير التوليد ~1.5 دقيقة فقط!")

# ========== 2) الحزم (سريعة من كاش الدرايف!) ==========
PKGS = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
        "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
        "scipy", "pillow", "tqdm"]


def imports_ok():
    try:
        import transformers, diffusers, trimesh, omegaconf, einops, safetensors, pymeshlab  # noqa
        return True
    except Exception:
        return False


if imports_ok():
    mark("الحزم مثبتة مسبقاً ✅")
else:
    wheels = os.path.join(CACHE, "wheels.tar")
    if os.path.exists(wheels):
        mark("استعادة الحزم من الدرايف…")
        if not os.path.isdir("/content/mm_wheels"):
            tarfile.open(wheels).extractall("/content")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-index",
                        "--find-links=/content/mm_wheels"] + PKGS, check=False)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-index",
                        "--find-links=/content/mm_wheels", "--no-deps", "hy3dgen"], check=False)
        mark("الحزم مثبتة من الدرايف ✅")
    else:
        mark("تنزيل الحزم (اول مرة فقط)…")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + PKGS, check=False)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "hy3dgen", "--no-deps"], check=False)
        mark("الحزم مثبتة ✅")

# ========== 3) النموذج — اصلاح ذكي (config + محتوى الاوزان) ==========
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


def has_valid_st():
    for w in ("model.fp16.safetensors", "model.safetensors"):
        p = os.path.join(DIT, w)
        if os.path.exists(p) and st_has_model(p):
            return True
    return False


def clean_bad_weights():
    if not os.path.isdir(DIT):
        return
    for f in list(os.listdir(DIT)):
        p = os.path.join(DIT, f)
        if f in WEIGHT_NAMES and os.path.isfile(p) and not st_has_model(p):
            os.remove(p)


def ensure_model():
    if os.path.isdir(BASE) and normalize() and has_valid_st():
        return "local"
    clean_bad_weights()
    try:
        mark("اكمال اي ملفات ناقصة/تالفة من HF…")
        from huggingface_hub import snapshot_download
        snapshot_download("tencent/Hunyuan3D-2mini", local_dir=BASE)
        if normalize() and has_valid_st():
            return "hf"
    except Exception as e:
        mark("HF تعثر: %s" % str(e)[:120])
    mtar = os.path.join(CACHE, "model.tar")
    if os.path.exists(mtar):
        try:
            mark("استعادة النموذج من الدرايف…")
            tarfile.open(mtar).extractall("/content")
            clean_bad_weights()
            normalize()
            if has_valid_st():
                return "drive"
        except Exception:
            pass
    return "FAIL"


src = ensure_model()
assert src != "FAIL", "❌ النموذج غير جاهز — امسح /content/hunyuan3d-2mini وشغّل الخلية مرة ثانية!"
mark("النموذج جاهز ومصحح ✅ (مصدره: %s)" % src)
for f in sorted(os.listdir(DIT)):
    p = os.path.join(DIT, f)
    if os.path.isfile(p):
        print("   📄 %s (%.2f GB)" % (f, os.path.getsize(p) / 1e9))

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
print("📷 اختر الصورة (يمكنك اختيار اكثر من صورة)…")
uploaded = colab_files.upload()
imgs = []
for i, (name, data) in enumerate(uploaded.items()):
    safe = "".join(ch for ch in os.path.basename(name) if ch.isalnum() or ch in "._-") or "img.png"
    p = "/content/mm_in_%d_%s" % (i, safe)
    open(p, "wb").write(data)
    imgs.append(p)
assert imgs, "⚠️ ما اخترت صورة"

# ========== 5) التوليد (subprocess — مفسر جديد — نفس الوصفة المضمونة) ==========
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
os.makedirs("/content/mm_out", exist_ok=True)
for f in glob.glob("/content/mm_out/MM3D_*.glb"):
    os.remove(f)
mark("بدء التوليد… (1.5-3 دقيقة لكل صورة)")
r = subprocess.run([sys.executable, "-c", conv_code, BASE, json.dumps(kw), "/content/mm_out"] + imgs,
                   capture_output=True, text=True)
print(r.stdout[-1500:])
if r.returncode != 0:
    if r.returncode < 0:
        print("💥 العملية انهارت (إشارة %d) — غالباً نقص ذاكرة او ملف اوزان تالف" % (-r.returncode))
    err = r.stderr or ""
    print("─── سجل الخطأ الكامل ───")
    print(err[:3000] if len(err) < 6000 else err[:3000] + "\n...\n" + err[-3000:])
    raise SystemExit("❌ فشل التوليد — انسخ الخطأ اعلاه")

glbs = sorted(glob.glob("/content/mm_out/MM3D_*.glb"))
assert glbs, "❌ ما انتج شي"

# ========== 6) تحميل لجهازك + نسخة للدرايف ==========
for g in glbs:
    shutil.copy(g, "/content/drive/MyDrive/" + os.path.basename(g))
mark("✅ النماذج جاهزة! (نسخة احتياطية بالدرايف — والتحميل من العارض متى ما بغيت!)")

# ========== 7) العارض التفاعلي — نفس الملف بالضبط (بدون نقصان او زياده!) ==========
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
print("📊 احصائيات دقيقة (دليل بدون نقصان او زياده):")
print("   🔺 المضلعات:", format(tris, ","))
print("   ⚪ الرؤوس:", format(verts, ","))

os.makedirs("/content/mm_viewer", exist_ok=True)
shutil.copy(MODEL, "/content/mm_viewer/model.glb")
open("/content/mm_viewer/index.html", "w").write(r'''<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<style>html,body{margin:0;height:100%;background:#14161b;overflow:hidden}canvas{display:block}
#info{position:fixed;top:10px;left:10px;color:#9fe;background:rgba(0,0,0,.55);padding:8px 13px;border-radius:9px;font-family:system-ui,sans-serif;font-size:13px;z-index:5}
#load{position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);color:#9fe;font-family:system-ui,sans-serif}</style>
<script type="importmap">
{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"}}
</script></head><body>
<div id="info">🖐️ اسحب للتدوير • مرّر/قرص للتكبير &nbsp; <a href="model.glb" download="MM3D_model.glb" style="color:#58e6ff;font-weight:800;text-decoration:none">📥 تحميل GLB</a></div>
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

subprocess.run("pkill -9 -f '[m]m_viewer_srv'; sleep 1", shell=True)
subprocess.Popen("python3 -m http.server 8090 --directory /content/mm_viewer >/content/mm_viewer_srv.log 2>&1 & echo started", shell=True)
time.sleep(2)

from google.colab import output
output.serve_kernel_port_as_iframe(8090, height=700)
print("👆 عارضك التفاعلي اعلاه — نفس الملف بالضبط (بدون نقصان او زياده)!")
print("🖐️ اسحب للتدوير • مرّر/قرص للتكبير")
print("📥 التحميل بيدك: اضغط «تحميل GLB» فوق العارض متى ما بغيت!")
print("💡 لعرضه مرة ثانية: شغّل خلية العارض فقط")
