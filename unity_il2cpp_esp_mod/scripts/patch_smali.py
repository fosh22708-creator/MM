#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_smali.py - الطريقة البديلة (بدون Provider): حقن ModLoader.init داخل
onCreate الخاص بـ UnityPlayerActivity (أو النشاط الرئيسي بالـ Manifest)
Usage: python3 patch_smali.py <apktool-work-dir>
- يبحث بالـ Manifest عن النشاط الرئيسي (MAIN/LAUNCHER)، ثم عن ملف smali مالته.
- يدرج الاستدعاء بعد invoke-super ... onCreate إن وُجدت، وإلا قبل أول return-void.
- idempotent + نسخة احتياطية .bak
"""
import os
import re
import sys

CALL = "    invoke-static {p0}, Lcom/modmenu/ModLoader;->init(Landroid/app/Activity;)V\n"


def find_main_activity(manifest_path):
    with open(manifest_path, encoding="utf-8") as f:
        xml = f.read()
    # أول <activity ... android:name="X" ...> يحتوي MAIN + LAUNCHER في نطاقه القريب
    for m in re.finditer(r"<activity\b[^>]*android:name=\"([^\"]+)\"[^>]*>(.*?)</activity>", xml, re.S):
        body = m.group(2)
        if "android.intent.action.MAIN" in body and "android.intent.category.LAUNCHER" in body:
            name = m.group(1)
            return name[1:] if name.startswith(".") else name
    # fallback: أي activity مذكورة (غالباً UnityPlayerActivity)
    m = re.search(r'android:name="([A-Za-z0-9_.]*UnityPlayerActivity)"', xml)
    return m.group(1) if m else None


def activity_to_smali(work, activity):
    candidates = []
    if activity.startswith("."):
        activity = activity[1:]
    parts = activity.split(".")
    for root, _dirs, files in os.walk(work):
        if "smali" not in root.split(os.sep):
            continue
        for fn in files:
            if fn == parts[-1] + ".smali":
                rel = os.path.relpath(os.path.join(root, fn), work)
                # طابق نهاية المسار مع الحزمة كاملة إن أمكن
                expect = os.path.join(*parts[:-1], fn) if len(parts) > 1 else fn
                candidates.append((0 if rel.endswith(expect) else 1, os.path.join(root, fn)))
    if not candidates:
        return None
    candidates.sort()
    return candidates[0][1]


def patch_file(path):
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    text = "".join(lines)
    if "com/modmenu/ModLoader;->init" in text:
        print(f"[+] موجود مسبقاً: {path}")
        return True

    # ابحث عن دالة onCreate
    start = None
    for i, ln in enumerate(lines):
        if re.search(r"\.method.*\bonCreate\s*\(", ln):
            start = i
            break
    if start is None:
        print(f"[!] onCreate ما وُجدت في {path}")
        return False

    # نهاية الدالة
    end = None
    for i in range(start + 1, len(lines)):
        if lines[i].strip() == ".end method":
            end = i
            break
    if end is None:
        print(f"[!] .end method ما وُجدت في {path}")
        return False

    insert_at = None
    # الأفضل: بعد invoke-super الخاص بـ onCreate
    for i in range(start, end):
        if "invoke-super" in lines[i] and "onCreate" in lines[i]:
            insert_at = i + 1
            break
    if insert_at is None:
        # وإلا قبل أول return-void
        for i in range(start, end):
            if lines[i].strip() == "return-void":
                insert_at = i
                break
    if insert_at is None:
        print(f"[!] ما لكيت مكان حقن مناسب في {path}")
        return False

    with open(path + ".bak", "w", encoding="utf-8") as f:
        f.write(text)
    lines.insert(insert_at, CALL)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"[+] حُقن ModLoader.init في {path} (احتياطي .bak)")
    return True


def main():
    if len(sys.argv) < 2:
        print("usage: patch_smali.py <apktool-work-dir>")
        sys.exit(2)
    work = sys.argv[1]
    activity = find_main_activity(os.path.join(work, "AndroidManifest.xml"))
    print(f"[i] النشاط الرئيسي: {activity}")
    if not activity:
        print("[!] ما لكيت نشاط MAIN/LAUNCHER بالـ Manifest")
        sys.exit(1)
    smali = activity_to_smali(work, activity)
    if not smali:
        # جرّب UnityPlayerActivity مباشرة
        smali = activity_to_smali(work, "com.unity3d.player.UnityPlayerActivity")
    if not smali:
        print("[!] ما لكيت ملف smali للنشاط")
        sys.exit(1)
    sys.exit(0 if patch_file(smali) else 1)


if __name__ == "__main__":
    main()
