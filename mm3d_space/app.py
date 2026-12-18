# -*- coding: utf-8 -*-
# MM-3D — موقع تحويل الصور الى نماذج ثلاثية الابعاد (Hunyuan3D-2mini)
# يعمل مجاناً على HuggingFace Spaces — بدون كولاب!
import os
import sys
import subprocess
import time
import tempfile
import traceback


def ensure_deps():
    try:
        import hy3dgen  # noqa: F401
    except Exception:
        pkgs = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
                "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
                "scipy", "onnxruntime", "opencv-python-headless", "pillow", "tqdm", "rembg"]
        subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + pkgs, check=False)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "hy3dgen", "--no-deps"], check=False)


ensure_deps()

import gradio as gr
import torch

MODEL_ID = "tencent/Hunyuan3D-2mini"
PIPE = None

# دعم ZeroGPU (يتحرك النموذج للـ GPU تلقائياً اثناء التنفيذ)
try:
    import spaces
    GPU = spaces.GPU(duration=300)
except Exception:
    def GPU(f):
        return f


def get_pipe():
    global PIPE
    if PIPE is None:
        from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
        kw = {}
        if not torch.cuda.is_available():
            kw = dict(device="cpu", dtype=torch.float32)
        PIPE = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(MODEL_ID, **kw)
    return PIPE


@GPU
def convert(image):
    if image is None:
        return None, "⚠️ ارفع صورة اولاً"
    try:
        t0 = time.time()
        p = get_pipe()
        img_path = os.path.join(tempfile.mkdtemp(), "input.png")
        image.save(img_path)
        mesh = p(image=img_path)[0]
        out = os.path.join(tempfile.mkdtemp(), "model.glb")
        mesh.export(out)
        try:
            polys = len(mesh.faces)
        except Exception:
            polys = 0
        msg = "✅ اكتمل خلال %.0f ثانية | 🔺 المضلعات: %s | 📥 اضغط على النموذج ثم زر التحميل" % (
            time.time() - t0, format(polys, ","))
        return out, msg
    except Exception:
        return None, "❌ خطأ:\n```\n" + traceback.format_exc()[-1500:] + "\n```"


with gr.Blocks(title="MM-3D", theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        "# 📸→3D موقع MM — حوّل صورتك الى نموذج ثلاثي الابعاد\n"
        "ارفع صورة شيء واحد (زاوية 3/4 افضل نتيجة) — واحصل على ملف GLB تفاعلي تحمّله لجهازك!"
    )
    with gr.Row():
        img_in = gr.Image(type="pil", label="📷 الصورة")
        model_out = gr.Model3D(label="🖼️ النموذج التفاعلي (اضغط للتدوير — وزر التحميل للملف)")
    btn = gr.Button("🔄 تحويل الى 3D", variant="primary", size="lg")
    status = gr.Markdown()
    btn.click(convert, inputs=[img_in], outputs=[model_out, status])

if __name__ == "__main__":
    demo.launch()
