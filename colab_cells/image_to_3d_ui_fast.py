# @title ⚡ واجهة MM-3D السريعة v2 — الواجهة تظهر فوراً! (النموذج يحمّل خلف الكواليس)
import os, sys, subprocess, glob, time, re, json, tarfile

T0 = time.time()


def mark(msg):
    print("⏱️ [%4.0f ثانية] %s" % (time.time() - T0, msg))


CACHE = "/content/drive/MyDrive/MM3D_cache"
BASE = "/content/hunyuan3d-2mini"
DIT = os.path.join(BASE, "hunyuan3d-dit-v2-0")

# ========== 1) قوقل درايف ==========
from google.colab import drive
drive.mount("/content/drive")
mark("قوقل درايف جاهز")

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
    mark("الحزم مثبتة مسبقاً — تخطي! ✅")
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


# ========== 3) النموذج (تنزيل سريع من HF اولاً — كولاب سريع!) ==========
def find_cfg():
    if not os.path.isdir(BASE):
        return None
    for root, dirs, files in os.walk(BASE):
        if "config.yaml" in files:
            return root
    return None


def arrange(cfg):
    if cfg == BASE:
        os.makedirs(DIT, exist_ok=True)
        for f in os.listdir(BASE):
            if f in ("hunyuan3d-dit-v2-0",):
                continue
            s, d = os.path.join(BASE, f), os.path.join(DIT, f)
            if os.path.isfile(s) and not os.path.exists(d):
                os.rename(s, d)
    elif cfg and os.path.realpath(cfg) != os.path.realpath(DIT):
        if os.path.islink(DIT):
            os.remove(DIT)
        if not os.path.exists(DIT):
            os.symlink(cfg, DIT)


cfg = find_cfg()
if cfg:
    mark("النموذج موجود مسبقاً ✅")
else:
    try:
        from huggingface_hub import snapshot_download
        mark("تنزيل النموذج من HF (~8GB — كولاب سريع، دقائق)…")
        snapshot_download("tencent/Hunyuan3D-2mini", local_dir=BASE)
        arrange(find_cfg())
        mark("النموذج نزل من HF ✅")
    except Exception as e:
        mark("HF تعثر — جلب النسخة من الدرايف…")
        tarfile.open(os.path.join(CACHE, "model.tar")).extractall("/content")
        arrange(find_cfg())
        mark("النموذج مستعاد من الدرايف ✅")

assert os.path.exists(os.path.join(DIT, "config.yaml")), "❌ النموذج غير جاهز — شغّل خلية التجهيز!"

kw = {}
if os.path.exists(os.path.join(DIT, "model.fp16.ckpt")):
    kw = dict(use_safetensors=False, variant="fp16")
elif os.path.exists(os.path.join(DIT, "model.safetensors")):
    kw = dict(variant=None)
elif os.path.exists(os.path.join(DIT, "model.ckpt")):
    kw = dict(use_safetensors=False, variant=None)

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
    mark("✅ الواجهة جاهزة وظهرت! (النموذج يكمل بالخلفية)")
else:
    print("⚠️ الواجهة ما استجابت — اخر السجل:")
    print(open("/content/mm_ui.log").read()[-1500:])

# ========== 5) العرض داخل كولاب مباشرة ==========
from google.colab import output
output.serve_kernel_port_as_iframe(8091, height=720)
print("👆 الواجهة اعلاه! ارفع صورتك واضغط تحويل — اضغط على اخر السجل «⏱️» لمعرفة وين الوقت يروح")
