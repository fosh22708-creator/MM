# @title ⚡ خلية API — كولاب يولد API والموقع يستعمله! (تثبيت كامل + نموذج + خادم + روابط)
import os, sys, subprocess, glob, socket, time, re, json

# ========== 1) التثبيت الكامل (نفس وصفة v3 المجربة) ==========
pkgs = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
        "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
        "scipy", "onnxruntime", "opencv-python-headless", "pillow", "tqdm",
        "rembg", "fastapi", "uvicorn", "python-multipart"]
need = []
for p in pkgs:
    name = re.split(r"[<>=!]", p)[0]
    try:
        __import__(name.replace("-", "_") if name != "pillow" else "PIL")
    except Exception:
        need.append(p)
if need:
    print("⏬ تثبيت:", need)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + need, check=False)
try:
    import hy3dgen  # noqa
except Exception:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "hy3dgen", "--no-deps"], check=False)
print("✅ التثبيت جاهز")

# ========== 2) النموذج (ذكي — يكمل من الذاكرة) ==========
BASE = "/content/hunyuan3d-2mini"
if os.path.exists(os.path.join(BASE, ".mm3d_model")):
    print("✅ النموذج موجود مسبقاً")
else:
    from huggingface_hub import snapshot_download
    print("⏬ تحميل النموذج (مرة واحدة)…")
    snapshot_download("tencent/Hunyuan3D-2mini", local_dir=BASE)
    cfg_path = None
    for root, dirs, files in os.walk(BASE):
        if "config.yaml" in files:
            cfg_path = root
            break
    dit = os.path.join(BASE, "hunyuan3d-dit-v2-0")
    if cfg_path == BASE:
        os.makedirs(dit, exist_ok=True)
        for f in os.listdir(BASE):
            if f not in ("hunyuan3d-dit-v2-0", ".mm3d_model"):
                s = os.path.join(BASE, f)
                d = os.path.join(dit, f)
                if not os.path.exists(d):
                    os.rename(s, d)
    elif cfg_path:
        if not os.path.exists(dit):
            os.symlink(cfg_path, dit)
    weights = glob.glob(os.path.join(dit, "model*"))
    print("✅ جاهز — الاوزان:", [os.path.basename(w) for w in weights])
    open(os.path.join(BASE, ".mm3d_model"), "w").write("ok")

# ========== 3) كشف صيغة الاوزان ==========
from huggingface_hub import snapshot_download  # noqa
dit = os.path.join(BASE, "hunyuan3d-dit-v2-0")
kw = {}
if os.path.exists(os.path.join(dit, "model.fp16.safetensors")):
    kw = {}
elif os.path.exists(os.path.join(dit, "model.fp16.ckpt")):
    kw = dict(use_safetensors=False, variant="fp16")
elif os.path.exists(os.path.join(dit, "model.safetensors")):
    kw = dict(variant=None)
elif os.path.exists(os.path.join(dit, "model.ckpt")):
    kw = dict(use_safetensors=False, variant=None)
print("⚙️ اعدادات التحميل:", kw)

# ========== 4) كتابة الخادم وتشغيله (subprocess = مفسر جديد) ==========
server_code = '''
import io, os, time, json, tempfile, traceback
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import torch
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

KW = json.loads(os.environ["MM_KW"])
BASE = os.environ["MM_BASE"]
device = "cuda" if torch.cuda.is_available() else "cpu"
if device == "cpu":
    KW.update(device="cpu", dtype=torch.float32)
print("loading pipeline…", flush=True)
pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(BASE, **KW)
print("PIPELINE OK", flush=True)

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root():
    return {"ok": True, "device": device, "usage": "POST /convert (multipart field: image)"}

@app.post("/convert")
async def convert(image: UploadFile = File(...)):
    try:
        t0 = time.time()
        data = await image.read()
        tmp = tempfile.mktemp(suffix=".png")
        open(tmp, "wb").write(data)
        mesh = pipeline(image=tmp)[0]
        out = io.BytesIO()
        mesh.export(out)
        faces = len(mesh.faces) if hasattr(mesh, "faces") else 0
        headers = {"X-Faces": str(faces), "X-Time": str(round(time.time() - t0, 1)),
                   "Access-Control-Allow-Origin": "*",
                   "Access-Control-Expose-Headers": "X-Faces,X-Time"}
        return Response(out.getvalue(), media_type="model/gltf-binary", headers=headers)
    except Exception:
        return JSONResponse({"error": traceback.format_exc()[-1500:]}, status_code=500)

import uvicorn
uvicorn.run(app, host="0.0.0.0", port=8095, log_level="warning")
'''
open("/content/mm_api_server.py", "w").write(server_code)
env = dict(os.environ, MM_KW=json.dumps(kw), MM_BASE=BASE)
subprocess.run("pkill -9 -f '[m]m_api_server'; sleep 1", shell=True)
subprocess.Popen([sys.executable, "/content/mm_api_server.py"], env=env,
                 stdout=open("/content/mm_api.log", "w"), stderr=subprocess.STDOUT)

print("⏳ تحميل النموذج في الخادم…")
for i in range(180):
    time.sleep(2)
    if "PIPELINE OK" in open("/content/mm_api.log").read():
        print("✅ الخادم شغّال!")
        break
    if i == 89:
        print("   (ما زال يحمل… النموذج كبير شوي)")
else:
    print("⚠️ تحقق من السجل:")
    print(open("/content/mm_api.log").read()[-1200:])

# ========== 5) اトンيلات عامة (عدة روابط) ==========
print("🌐 تجهيز روابط الوصول…")
subprocess.run("wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared && chmod +x /usr/local/bin/cloudflared", shell=True, check=False)
subprocess.Popen("cloudflared tunnel --url http://localhost:8095 >/content/cf_api.log 2>&1", shell=True)
subprocess.Popen("ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R 80:localhost:8095 localhost.run >/content/lhr_api.log 2>&1", shell=True)
subprocess.Popen("npx -y localtunnel --port 8095 >/content/lt_api.log 2>&1", shell=True)

urls = {}
for i in range(25):
    time.sleep(2)
    for key, path, pat in (
        ("lhr", "/content/lhr_api.log", r"https://[-a-z0-9]+\.lhr\.life"),
        ("cf", "/content/cf_api.log", r"https://[-a-z0-9]+\.trycloudflare\.com"),
        ("lt", "/content/lt_api.log", r"https://[-a-z0-9]+\.loca\.lt"),
    ):
        if key not in urls:
            try:
                m = re.search(pat, open(path).read())
                if m:
                    urls[key] = m.group(0)
            except Exception:
                pass
    if len(urls) >= 2:
        break

print("\n" + "=" * 62)
print("🎯 انسخ رابط API والصقه في موقعك (جرّب بالترتيب):")
names = {"lhr": "localhost.run", "cf": "cloudflared", "lt": "localtunnel"}
for key in ("lhr", "cf", "lt"):
    if key in urls:
        print(f"   ✅ {names[key]}: {urls[key]}")
if not urls:
    print("   ⚠️ ما ظهرت روابط؟ انسخ السجل:")
    for p in ("/content/lhr_api.log", "/content/cf_api.log", "/content/lt_api.log"):
        try:
            print(open(p).read()[-300:])
        except Exception:
            pass
print("=" * 62)
print("📲 افتح موقعك ← قسم «وضع كولاب API» ← الصق الرابط ← استعمل!")
print("⚠️ الخادم يشتغل ما دامت هذه الجلسة حية (لا تغلق كولاب)")
