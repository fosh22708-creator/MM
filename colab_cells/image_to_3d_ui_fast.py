# @title ⚡ واجهة MM-3D السريعة v3 — اصلاح ذاتي للنموذج + واجهة فورية!
import os, sys, subprocess, glob, time, re, json, tarfile

T0 = time.time()


def mark(msg):
    print("⏱️ [%4.0f ثانية] %s" % (time.time() - T0, msg))


CACHE = "/content/drive/MyDrive/MM3D_cache"
BASE = "/content/hunyuan3d-2mini"
DIT = os.path.join(BASE, "hunyuan3d-dit-v2-0")
WEIGHT_NAMES = ("model.fp16.safetensors", "model.fp16.ckpt", "model.safetensors", "model.ckpt")

# ========== 1) قوقل درايف + فحص GPU ==========
from google.colab import drive
drive.mount("/content/drive")
mark("قوقل درايف جاهز")

import torch
if torch.cuda.is_available():
    mark("🎮 GPU جاهز: %s ✅" % torch.cuda.get_device_name(0))
else:
    print("⚠️⚠️ لا يوجد GPU — التحويل سيكون بطيئاً جداً!")
    print("👉 الحل: القائمة ≡ ← Runtime (تشغيل) ← Change runtime type ← اختر T4 GPU ← Save")
    print("   ثم اعد تشغيل الخلية!")

# ========== 2) الحزم (يتخطاها لو مثبتة في نفس الجلسة!) ==========
PKGS = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
        "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
        "scipy", "pillow", "tqdm", "gradio==5.50.0"]


def imports_ok():
    try:
        import gradio, transformers, diffusers, trimesh, omegaconf, einops, safetensors, pymeshlab  # noqa
        import importlib.metadata as md
        return md.version("gradio") == "5.50.0"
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


# ========== 3) النموذج — اصلاح ذكي v2: يتحقق من config.yaml ومن محتوى الاوزان! ==========
def st_has_model(path):
    """فحص سريع لملف safetensors: هل يحتوي مفاتيح model.*؟ (بدون تحميل!)"""
    if not path.endswith(".safetensors"):
        return os.path.getsize(path) > 1_000_000_000  # ckpt: حجم فقط
    try:
        import json as _json
        with open(path, "rb") as f:
            n = int.from_bytes(f.read(8), "little")
            hdr = _json.loads(f.read(n))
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
    # بناء DIT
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
            os.remove(target_w)  # ملف خاطئ (vae) كان جالس مكانه!
        if not os.path.exists(target_w):
            os.rename(good_w, target_w)
    # تنظيف اي ملفات اوزان خاطئة داخل DIT
    for f in os.listdir(DIT):
        p = os.path.join(DIT, f)
        if f in WEIGHT_NAMES and f != os.path.basename(target_w) and os.path.isfile(p) and not st_has_model(p):
            os.remove(p)
    # تحقق نهائي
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
    # جرّب الدرايف ثم HF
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
assert src != "FAIL", "❌ النموذج غير جاهز — امسح مجلد /content/hunyuan3d-2mini وشغّل خلية التجهيز!"
mark("النموذج جاهز ومصحح ✅ (مصدره: %s)" % src)

kw = {}
for name, k in (("model.fp16.safetensors", {}),
                ("model.safetensors", dict(variant=None)),
                ("model.fp16.ckpt", dict(use_safetensors=False, variant="fp16")),
                ("model.ckpt", dict(use_safetensors=False, variant=None))):
    p = os.path.join(DIT, name)
    if os.path.exists(p) and st_has_model(p):
        kw = k
        break

# ========== 4) الواجهة تظهر فوراً — والنموذج يحمّل خلف الكواليس! ==========
app_code = '''
import os, json, time, tempfile, traceback, threading
import torch
import gradio as gr

KW = json.loads(os.environ["MM_KW"])
BASE = os.environ["MM_BASE"]
STATE = {"pipe": None, "err": None}


def load():
    try:
        from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
        kw = dict(KW)
        if not torch.cuda.is_available():
            kw.update(device="cpu", dtype=torch.float32)
        STATE["pipe"] = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(BASE, **kw)
        print("PIPELINE OK", flush=True)
    except Exception:
        STATE["err"] = traceback.format_exc()
        print("PIPELINE FAIL\\n" + STATE["err"], flush=True)


threading.Thread(target=load, daemon=True).start()


def convert(image):
    if image is None:
        yield None, "⚠️ اختر صورة اولاً"
        return
    if STATE["err"]:
        yield None, "❌ خطأ بالتحميل:\\n```\\n" + STATE["err"][-800:] + "\\n```"
        return
    if STATE["pipe"] is None:
        yield None, "⏳ النموذج يجهز الان… سيبدأ التحويل تلقائياً فور الجاهزية! (انتظر — لا تغلق)"
        for _ in range(900):
            if STATE["pipe"] is not None or STATE["err"]:
                break
            time.sleep(2)
        if STATE["pipe"] is None:
            yield None, "❌ تاخر التجهيز — اعد المحاولة"
            return
    try:
        t0 = time.time()
        img_path = os.path.join(tempfile.mkdtemp(), "input.png")
        image.save(img_path)
        mesh = STATE["pipe"](image=img_path)[0]
        out = os.path.join(tempfile.mkdtemp(), "model.glb")
        mesh.export(out)
        faces = len(mesh.faces) if hasattr(mesh, "faces") else 0
        yield out, "✅ اكتمل خلال %.0f ثانية | 🔺 المضلعات: %s | 📥 زر التحميل تحت النموذج" % (
            time.time() - t0, format(faces, ","))
    except Exception:
        yield None, "❌ خطأ:\\n```\\n" + traceback.format_exc()[-1200:] + "\\n```"


with gr.Blocks(title="MM-3D", theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        "# 📸→🧊 واجهة MM-3D — حوّل صورتك الى نموذج ثلاثي الابعاد\\n"
        "⚡ ارفع صورتك واضغط تحويل — النموذج قد يجهز بالخلفية، والتحويل يبدأ تلقائياً!"
    )
    with gr.Row():
        img_in = gr.Image(type="pil", label="📷 ارفع الصورة")
        model_out = gr.Model3D(label="🖼️ النموذج التفاعلي (ادوره + حمّله)")
    btn = gr.Button("🔄 تحويل الى 3D", variant="primary", size="lg")
    status = gr.Markdown("⏳ جاري تجهيز النموذج بالخلفية… ارفع صورتك من الان!")
    btn.click(convert, inputs=[img_in], outputs=[model_out, status])

demo.launch(server_name="0.0.0.0", server_port=8091, show_api=False)
'''
open("/content/mm_ui_server.py", "w").write(app_code)
env = dict(os.environ, MM_KW=json.dumps(kw), MM_BASE=BASE)
subprocess.run("pkill -9 -f '[m]m_ui_server'; sleep 1", shell=True)
subprocess.Popen([sys.executable, "/content/mm_ui_server.py"], env=env,
                 stdout=open("/content/mm_ui.log", "w"), stderr=subprocess.STDOUT)

mark("تشغيل الواجهة…")
ready = False
for i in range(150):
    time.sleep(2)
    try:
        import urllib.request
        urllib.request.urlopen("http://127.0.0.1:8091/", timeout=2)
        ready = True
        break
    except Exception:
        pass
if ready:
    mark("✅ الواجهة جاهزة وظهرت!")
else:
    print("⚠️ الواجهة ما استجابت — اخر السجل:")
    print(open("/content/mm_ui.log").read()[-1500:])

# ========== 5) العرض داخل كولاب مباشرة ==========
from google.colab import output
output.serve_kernel_port_as_iframe(8091, height=720)
print("👆 الواجهة اعلاه! ارفع صورتك واضغط تحويل 🚀")
