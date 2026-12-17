# @title 📸→3D النسخة النهائية — ترتيب ذكي + فحص GPU + نزول النموذج لملفاتك
import os, sys, subprocess, time

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

# ---------- 1) التثبيت (مرة واحدة فقط) ----------
if not os.path.exists("/content/.mm3d_installed2"):
    print("⏬ التثبيت الكامل (دقائق)…")
    pkgs = ("'transformers<5' 'diffusers<0.36' pymeshlab omegaconf trimesh einops "
            "accelerate safetensors sentencepiece scikit-image scipy rembg "
            "onnxruntime opencv-python-headless pillow tqdm huggingface_hub")
    r = run("pip install -q " + pkgs)
    if r.returncode != 0:
        print(r.stderr[-3000:]); raise RuntimeError("فشل تثبيت الحزم — ارسل لي النص اعلاه")
    r = run("pip install -q hy3dgen --no-deps")
    if r.returncode != 0:
        print(r.stderr[-3000:]); raise RuntimeError("فشل تثبيت hy3dgen — ارسل لي النص اعلاه")
    open("/content/.mm3d_installed2", "w").write("1")

# ---------- 2) تحميل النموذج (مرة واحدة فقط) ----------
if not os.path.exists("/content/.mm3d_model"):
    print("⏬ تحميل نموذج الذكاء (مرة واحدة فقط — دقائق)…")
    run("pip install -q huggingface_hub")
    from huggingface_hub import snapshot_download
    snapshot_download("tencent/Hunyuan3D-2mini", local_dir="/content/hunyuan3d-2mini")
    open("/content/.mm3d_model", "w").write("1")

# ---------- 3) الفحص: الاستيراد + GPU ----------
print("🔍 فحص التثبيت والجهاز…")
check = '''
import torch, traceback
try:
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
    print("IMPORT OK | GPU:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "بدون GPU!")
except Exception:
    traceback.print_exc()
    raise
'''
open("/content/mm_check3d.py", "w").write(check)
r = subprocess.run([sys.executable, "/content/mm_check3d.py"], capture_output=True, text=True)
print(r.stdout)
if r.returncode != 0:
    print("═══════ نص الخطأ الكامل ═══════"); print(r.stderr[-4000:])
    raise RuntimeError("فحص التثبيت فشل — ارسل لي النص اعلاه")
if "GPU: True" not in r.stdout:
    print("⚠️ تحذير: لا يوجد GPU — غيّر الجلسة: Runtime → Change runtime type → T4 GPU")

# ---------- 4) اختر صورتك ----------
from google.colab import files
print("📷 اختر صورة من جهازك (شيء واحد — زاوية 3/4 افضل نتيجة!)…")
uploaded = files.upload()
img_path = list(uploaded.keys())[0]

# ---------- 5) التحويل (ترتيب ذكي للملفات + توليد) ----------
convert_py = '''
import sys, os, glob, shutil, traceback
try:
    import torch
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
    base = "/content/hunyuan3d-2mini"
    flist = [f.replace(base + "/", "") for f in glob.glob(base + "/**/*", recursive=True) if os.path.isfile(f)]
    print("ملفات النموذج:", flist[:30])

    # ترتيب ذكي: ايجاد config.yaml واعطاء المحرك المسار الذي يتوقعه
    want = os.path.join(base, "hunyuan3d-dit-v2-0")
    found = None
    for root, dirs, fs in os.walk(base):
        if "config.yaml" in fs:
            found = root
            break
    if found is None:
        raise RuntimeError("لم اجد config.yaml في الملفات: " + str(flist))
    if found == base:
        os.makedirs(want, exist_ok=True)
        for f in glob.glob(base + "/*"):
            if os.path.isfile(f):
                shutil.move(f, os.path.join(want, os.path.basename(f)))
    elif found != want and not os.path.exists(want):
        os.symlink(found, want)

    # اكتشاف صيغة الاوزان
    kw = {}
    if not glob.glob(want + "/model.fp16.safetensors"):
        if glob.glob(want + "/model.fp16.ckpt"):
            kw = dict(use_safetensors=False, variant="fp16")
        elif glob.glob(want + "/model.safetensors"):
            kw = dict(variant=None)
        elif glob.glob(want + "/model.ckpt"):
            kw = dict(use_safetensors=False, variant=None)
    if not torch.cuda.is_available():
        kw["device"] = "cpu"
        kw["dtype"] = torch.float32
        print("⚠️ بدون GPU — سيستغرق وقتاً طويلاً!")

    print("STEP 1/2: تحميل المحرك…", kw)
    p = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(base, **kw)
    print("STEP 2/2: توليد النموذج ثلاثي الابعاد…")
    mesh = p(image=sys.argv[1])[0]
    mesh.export("/content/mm_model.glb")
    try:
        print("POLYGONS:", len(mesh.faces))
    except Exception:
        pass
    print("DONE")
except Exception:
    traceback.print_exc()
    sys.exit(1)
'''
open("/content/mm_convert3d.py", "w").write(convert_py)

print("🧠 الذكاء يحول صورتك الى نموذج ثلاثي الابعاد… (1-3 دقائق)")
t0 = time.time()
r = subprocess.run([sys.executable, "/content/mm_convert3d.py", img_path], capture_output=True, text=True)
print(r.stdout)
if r.returncode != 0:
    print("═══════ نص الخطأ الكامل ═══════"); print(r.stderr[-5000:])
    raise RuntimeError("فشل التحويل — ارسل لي نص الخطأ اعلاه")

# ---------- 6) النزول الى ملفاتك فوراً! ----------
base = os.path.splitext(os.path.basename(img_path))[0]
out = "/content/MM3D_%s.glb" % base
os.replace("/content/mm_model.glb", out)
print("✅ اكتمل خلال %.0f ثانية!" % (time.time() - t0))
print("📲 ينزل الى ملفاتك الان…")
files.download(out)
print("🎉 النموذج في مجلد التنزيلات بجهازك!")
