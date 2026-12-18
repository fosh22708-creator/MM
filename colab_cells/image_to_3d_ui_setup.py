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


def find_cfg():
    if not os.path.isdir(BASE):
        return None
    for root, dirs, files in os.walk(BASE):
        if "config.yaml" in files:
            return root
    return None


if not os.path.exists(os.path.join(CACHE, "model.tar")):
    cfg = find_cfg()
    if cfg is None:
        from huggingface_hub import snapshot_download
        print("⏬ تحميل النموذج (~8GB) — قد ياخذ 10-30 دقيقة… لا تغلق الخلية!")
        snapshot_download("tencent/Hunyuan3D-2mini", local_dir=BASE)
        cfg = find_cfg()
    # ترتيب ذكي (نفس المنطق المجرب)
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
    assert os.path.exists(os.path.join(DIT, "config.yaml")), "❌ ترتيب المجلدات فشل"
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
