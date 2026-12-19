# @title 🌐 انشر موقع MM-3D الخاص بك (رابط دائم — بدون كولاب بعدها!)
# التحضير (مرة واحدة): انشئ توكن مجاني من huggingface.co/settings/tokens (نوع Read)
# ثم ضعه في Colab Secrets (🔑 الشريط الجانبي) باسم HF_TOKEN — لا ترسله لي ابداً!
import os, subprocess, zipfile

from google.colab import userdata
token = userdata.get("HF_TOKEN")
if not token:
    raise RuntimeError("⚠️ ضع التوكن في Colab Secrets باسم HF_TOKEN — من huggingface.co/settings/tokens (النوع Write — مجاني)")
os.environ["HF_TOKEN"] = token

print("⏬ جلب ملفات الموقع من مستودعنا…")
subprocess.run("wget -q -O /tmp/mm.zip https://codeload.github.com/fosh22708-creator/MM/zip/refs/heads/arena/675f5065-mm", shell=True, check=True)
z = zipfile.ZipFile("/tmp/mm.zip")
os.makedirs("/tmp/mm3d_space", exist_ok=True)
for name in z.namelist():
    if "/mm3d_space/" in name and not name.endswith("/"):
        out = "/tmp/mm3d_space/" + name.split("/mm3d_space/")[1]
        open(out, "wb").write(z.read(name))
        print("  ✅", out)

from huggingface_hub import HfApi, whoami
api = HfApi(token=token)
me = whoami(token=token)["name"]
repo = me + "/MM-3D"
print("🌐 انشاء الموقع:", repo)
api.create_repo(repo_id=repo, repo_type="space", space_sdk="gradio", exist_ok=True, private=False)
for fn in ("app.py", "requirements.txt", "README.md"):
    api.upload_file(path_or_fileobj="/tmp/mm3d_space/" + fn, path_in_repo=fn,
                    repo_id=repo, repo_type="space", commit_message="MM-3D deploy")
print("✅✅ تم النشر! (البناء الاول يستغرق 5-10 دقائق)")
print("🔗 موقعك الدائم:")
print("   https://huggingface.co/spaces/" + repo)
print("")
print("⚡ خطوة مهمة للسرعة القصوى (مجانية):")
print("   افتح الرابط ← Settings ← Hardware ← اختر ZeroGPU ← Save")
print("📲 احفظ الرابط في المفضلة — يشتغل اي وقت من الهاتف!")
