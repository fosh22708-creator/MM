# -*- coding: utf-8 -*-
# MM AI Watcher v2 — "عين" الذكاء الاصطناعي + استلام الفيديو تلقائياً
# تسحب أوامر MM من المستودع كل 5 ثواني وتنفّذها داخل بلندر مباشرة
import subprocess
import os
import glob
import hashlib
import socket
import json
import time

REPO = "/content/mm-ai-watch"
BRANCH = "arena/675f5065-mm"
CMD_PATH = "blender_ai/next.py"
OUT_DIR = "/content/mm_ai_out"

os.makedirs(OUT_DIR, exist_ok=True)

print("⏬ جلب مستودع الأوامر…")
if not os.path.exists(REPO):
    subprocess.run(
        ["git", "clone", "--depth", "1", "-b", BRANCH,
         "https://github.com/fosh22708-creator/MM", REPO],
        check=True,
    )


def run_in_blender(code, cid):
    s = socket.create_connection(("127.0.0.1", 9877), timeout=1800)
    s.sendall((json.dumps({"id": cid, "code": code}) + "\n__END__\n").encode())
    resp = b""
    while True:
        ch = s.recv(65536)
        if not ch:
            break
        resp += ch
    s.close()
    return json.loads(resp.decode())


seen_videos = set()


def check_outputs():
    """يعرض اي فيديو جديد ينتجه الذكاء ويجري تحميله تلقائياً"""
    for p in sorted(glob.glob(os.path.join(OUT_DIR, "*.mp4"))):
        if p in seen_videos:
            continue
        seen_videos.add(p)
        print("\n🎬✨ الفيديو جاهز! يعرض الان ويتحمل للهاتف تلقائياً…")
        try:
            from IPython.display import Video, display
            display(Video(p, embed=True, width=760))
        except Exception as e:
            print("⚠️ عرض:", e)
        try:
            from google.colab import files
            files.download(p)
        except Exception as e:
            print("⚠️ تحميل:", e)


last = ""
print("👁️ العين تراقب أوامر MM الآن… (اترك الخلية شغالة)")
print("💡 اطلب من MM أي شيء في الشات، وستراه يبنى أمامك في بلندر خلال ثوانٍ!")
while True:
    try:
        check_outputs()
        subprocess.run(
            ["git", "-C", REPO, "fetch", "origin", BRANCH, "--depth", "1", "-q"],
            check=True,
        )
        code = subprocess.run(
            ["git", "-C", REPO, "show", "FETCH_HEAD:" + CMD_PATH],
            capture_output=True, text=True,
        ).stdout
        cid = hashlib.sha1(code.encode()).hexdigest()[:10]
        if code.strip() and cid != last:
            print("\n🤖 [%s] أمر جديد من MM — ينفّذ الآن في بلندر…" % time.strftime("%H:%M:%S"))
            try:
                res = run_in_blender(code, cid)
            except Exception as e:
                print("❌ تعذر الاتصال ببلندر:", e, "— سيحاول مجدداً…")
            else:
                if res.get("status") == "ok":
                    print("✅ تم التنفيذ — شاهد بلندر!")
                    if res.get("out", "").strip():
                        print(res["out"][:1500])
                else:
                    print("❌ خطأ:", res.get("out", "")[:1500])
                last = cid
    except Exception as e:
        print("⚠️", e)
    time.sleep(5)
