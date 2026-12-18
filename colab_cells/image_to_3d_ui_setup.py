# @title ⚙️ خلية التجهيز (مرة واحدة فقط!) — تحمل كل شي وتضعه في قوقل درايف
import os, sys, subprocess, glob, tarfile

# ========== 1) قوقل درايف ==========
from google.colab import drive
drive.mount("/content/drive")
CACHE = "/content/drive/MyDrive/MM3D_cache"
os.makedirs(CACHE, exist_ok=True)

# ========== 2) حزم pip (تنزيل بس — التثبيت السريع بعدين محلي!) ==========
PKGS = ["transformers<5", "diffusers<0.36", "pymeshlab", "omegaconf", "trimesh",
        "einops", "accelerate", "safetensors", "sentencepiece", "scikit-image",
        "scipy", "pillow", "tqdm", "gradio==5.50.0"]
if not os.path.exists(os.path.join(CACHE, "wheels.tar")):
    print("⏬ تنزيل حزم pip (~400MB)…")
    subprocess.run([sys.executable, "-m", "pip", "download", "-q", "-d", "/content/mm_wheels"] + PKGS, check=True)
    subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "-d", "/content/mm_wheels", "hy3dgen"], check=True)
    print("📦 ضغط الحزم ووضعها في الدرايف…")
    with tarfile.open(os.path.join(CACHE, "wheels.tar"), "w") as t:
        t.add("/content/mm_wheels", arcname="mm_wheels")
    print("✅ الحزم جاهزة في الدرايف")
else:
    print("✅ الحزم موجودة مسبقاً")

# ========== 3) النموذج (~8GB) ==========
BASE = "/content/hunyuan3d-2mini"
DIT = os.path.join(BASE, "hunyuan3d-dit-v2-0")


def normalize():
    """يجد الـ config الصحيح (يحتوي model+vae) ويجمعه مع الاوزان في hunyuan3d-dit-v2-0"""
    import yaml
    good_cfg = None
    wnames = ("model.fp16.safetensors", "model.fp16.ckpt", "model.safetensors", "model.ckpt")
    weights = []
    for root, dirs, files in os.walk(BASE):
        for f in files:
            if f in wnames:
                weights.append(os.path.join(root, f))
        if "config.yaml" in files:
            p = os.path.join(root, "config.yaml")
            try:
                c = yaml.safe_load(open(p))
                if isinstance(c, dict) and "model" in c and "vae" in c:
                    if good_cfg is None:
                        good_cfg = p
                    if any(os.path.dirname(w) == root for w in weights):
                        good_cfg = p
            except Exception:
                pass
    if good_cfg is None:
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
    for w in weights:
        d = os.path.join(DIT, os.path.basename(w))
        if not os.path.exists(d):
            try:
                os.rename(w, d)
            except Exception:
                pass
    try:
        c = yaml.safe_load(open(target_cfg))
        return isinstance(c, dict) and "model" in c and "vae" in c
    except Exception:
        return False


if not os.path.exists(os.path.join(CACHE, "model.tar")):
    if not (os.path.isdir(BASE) and normalize()):
        from huggingface_hub import snapshot_download
        print("⏬ تحميل النموذج (~8GB) — قد ياخذ 10-30 دقيقة… لا تغلق الخلية!")
        snapshot_download("tencent/Hunyuan3D-2mini", local_dir=BASE)
    assert normalize(), "❌ ترتيب المجلدات فشل"
    print("📦 ضغط النموذج ووضعه في الدرايف (5-10 دقائق)…")
    with tarfile.open(os.path.join(CACHE, "model.tar"), "w") as t:
        t.add(BASE, arcname="hunyuan3d-2mini")
    print("✅ النموذج محفوظ في الدرايف")
else:
    print("✅ النموذج موجود مسبقاً في الدرايف")

print("\n" + "=" * 55)
print("✅✅ التجهيز كامل! الان كل جلسة جديدة = شغّل الخلية السريعة فقط")
print("    (خلية التشغيل السريع تجهز كل شي في ~3-5 دقائق)")
print("=" * 55)
