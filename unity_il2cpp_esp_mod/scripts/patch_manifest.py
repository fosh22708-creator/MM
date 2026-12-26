#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_manifest.py - يضيف ModInitProvider إلى AndroidManifest.xml المفكوك بـ apktool
(بديل نظيف لباتش الـ smali: تحميل تلقائي قبل أي Activity)
Usage: python3 patch_manifest.py <work_dir>
idempotent: إن كان الـ provider موجوداً ما يضيفه مرة ثانية.
"""
import os
import re
import sys

PROVIDER = (
    '        <provider android:name="com.modmenu.ModInitProvider"\n'
    '            android:authorities="${applicationId}.modmenu.init"\n'
    '            android:exported="false"\n'
    '            android:initOrder="2147483647" />\n'
)


def main():
    if len(sys.argv) < 2:
        print("usage: patch_manifest.py <apktool-work-dir>")
        sys.exit(2)
    path = os.path.join(sys.argv[1], "AndroidManifest.xml")
    if not os.path.isfile(path):
        print(f"[!] ما لكيت: {path}")
        sys.exit(1)

    with open(path, encoding="utf-8") as f:
        xml = f.read()

    if "com.modmenu.ModInitProvider" in xml:
        print("[+] ModInitProvider موجود مسبقاً - لا تغيير")
        return

    m = re.search(r"</application\s*>", xml)
    if not m:
        print("[!] ما لكيت </application> بالـ Manifest")
        sys.exit(1)

    xml = xml[:m.start()] + PROVIDER + xml[m.start():]
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
    print("[+] أُضيف ModInitProvider إلى AndroidManifest.xml")


if __name__ == "__main__":
    main()
