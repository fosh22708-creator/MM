# -*- coding: utf-8 -*-
# MM: خلية تشغيل حركة "لمس الاصابع + الطقطقة" ببلندر (مستقلة — بدون اعداد!)
# تثبت bpy، تسحب سكربت الحركة من المستودع، تنفّذه، ثم تعرض الفيديو + تحميله تلقائياً
import io
import os
import sys
import glob
import zipfile
import subprocess
import urllib.request

from google.colab import files
from IPython.display import Video, display

print("📦 اجهّز بلندر (bpy)...")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "bpy"], check=False)

print("⏬ اسحب سكربت الحركة...")
data = urllib.request.urlopen(
    "https://codeload.github.com/fosh22708-creator/MM/zip/refs/heads/arena/675f5065-mm"
).read()
z = zipfile.ZipFile(io.BytesIO(data))
name = [x for x in z.namelist() if x.endswith("blender_ai/next.py")][0]
with open("/tmp/mm_next.py", "wb") as f:
    f.write(z.read(name))

print("🎬 نفّذ الحركة (يد + لمس اصابع + طقطقة) — دقائق...")
r = subprocess.run([sys.executable, "/tmp/mm_next.py"],
                   capture_output=True, text=True, timeout=3600)
print((r.stdout or "")[-1200:])
if r.returncode != 0:
    print((r.stderr or "")[-800:])
    raise SystemExit("❌ صار خطأ — ابعت لي النص فوق!")

mp4s = sorted(glob.glob("/content/mm_ai_out/*.mp4"))
if not mp4s:
    raise SystemExit("❌ ما انتيج فيديو!")
for m in mp4s:
    display(Video(m, embed=True))
print("📥 تحميل تلقائي على جهازك...")
for m in mp4s:
    files.download(m)
print("✅✅ خلص! الفيديو عندك — لمس اصابع + طقطقة! 🤲⚡")
