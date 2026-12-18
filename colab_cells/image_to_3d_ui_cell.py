# @title 🖼️ واجهة MM-3D داخل كولاب — ارفع صورة ← حوّل ← شوف النموذج!
import os, sys, subprocess, glob, time, re, json

# ========== 1) التثبيت (نفس وصفة v3 المجربة) ==========
pkgs = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
        "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
        "scipy", "onnxruntime", "opencv-python-headless", "pillow", "tqdm",
        "rembg", "gradio"]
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

# ========== 4) الواجهة (خادم gradio في مفسر جديد) ==========
app_code = '''
import os, json, time, tempfile, traceback
import torch
import gradio as gr
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

KW = json.loads(os.environ["MM_KW"])
BASE = os.environ["MM_BASE"]
device = "cuda" if torch.cuda.is_available() else "cpu"
if device == "cpu":
    KW.update(device="cpu", dtype=torch.float32)
print("loading pipeline…", flush=True)
pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(BASE, **KW)
print("PIPELINE OK", flush=True)


def convert(image):
    if image is None:
        return None, "⚠️ اختر صورة اولاً"
    try:
        t0 = time.time()
        img_path = os.path.join(tempfile.mkdtemp(), "input.png")
        image.save(img_path)
        mesh = pipeline(image=img_path)[0]
        out = os.path.join(tempfile.mkdtemp(), "model.glb")
        mesh.export(out)
        faces = len(mesh.faces) if hasattr(mesh, "faces") else 0
        msg = "✅ اكتمل خلال %.0f ثانية | 🔺 المضلعات: %s | 📥 زر التحميل موجود تحت النموذج" % (
            time.time() - t0, format(faces, ","))
        return out, msg
    except Exception:
        return None, "❌ خطأ:\\n```\\n" + traceback.format_exc()[-1200:] + "\\n```"


with gr.Blocks(title="MM-3D", theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        "# 📸→🧊 واجهة MM-3D — حوّل صورتك الى نموذج ثلاثي الابعاد\\n"
        "ارفع صورة (شيء واحد، زاوية 3/4 افضل نتيجة) ← اضغط تحويل ← شوف نموذجك التفاعلي وحمّله!"
    )
    with gr.Row():
        img_in = gr.Image(type="pil", label="📷 ارفع الصورة")
        model_out = gr.Model3D(label="🖼️ النموذج التفاعلي (ادوره + حمّله)")
    btn = gr.Button("🔄 تحويل الى 3D", variant="primary", size="lg")
    status = gr.Markdown()
    btn.click(convert, inputs=[img_in], outputs=[model_out, status])

demo.launch(server_name="0.0.0.0", server_port=8091, show_api=False)
'''
open("/content/mm_ui_server.py", "w").write(app_code)
env = dict(os.environ, MM_KW=json.dumps(kw), MM_BASE=BASE)
subprocess.run("pkill -9 -f '[m]m_ui_server'; sleep 1", shell=True)
subprocess.Popen([sys.executable, "/content/mm_ui_server.py"], env=env,
                 stdout=open("/content/mm_ui.log", "w"), stderr=subprocess.STDOUT)

print("⏳ تشغيل الواجهة…")
for i in range(300):
    time.sleep(2)
    if "PIPELINE OK" in open("/content/mm_ui.log").read():
        print("✅ الواجهة جاهزة!")
        break
    if i == 89:
        print("   (ما زال يحمل النموذج…)")
else:
    print("⚠️ تحقق من السجل:")
    print(open("/content/mm_ui.log").read()[-1200:])

# ========== 5) العرض داخل كولاب مباشرة (مثل بلندر!) ==========
from google.colab import output
output.serve_kernel_port_as_iframe(8091, height=720)
print("👆 الواجهة امامك اعلاه — ارفع صورتك وحوّلها!")
print("⚠️ الخادم يشتغل ما دامت الجلسة حية — اعادة التشغيل = شغّل الخلية مرة ثانية")
