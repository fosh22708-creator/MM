#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ربط المنيو بمكتبة اللعبة: يضيف libmodmenu.so كـ DT_NEEDED داخل
libUE4.so، فاللينكر في أندرويد يحمّل المنيو تلقائياً مع مكتبة اللعبة
(بدون باتش smali وبدون loadLibrary). الكود يبدأ بالعمل من الـ
constructor داخل libmodmenu.so (شوف Main.cpp).

يتطلب: pip install lief

أمثلة:
  # عرض مكتبات libUE4 الحالية (DT_NEEDED):
  python3 link_to_ue4.py --check decoded/lib/arm64-v8a/libUE4.so

  # ربط على ملف مكتبة مباشرة:
  python3 link_to_ue4.py --ue4 libUE4.so --so out/libmodmenu.so

  # داخل مجلد apktool (الطريقة الموثوقة): يربط libUE4.so
  # وينسخ libmodmenu.so إلى lib/arm64-v8a:
  python3 link_to_ue4.py --decoded decoded --so out/libmodmenu.so
"""
import argparse
import os
import shutil
import sys

LIB = "libmodmenu.so"


def lief_or_die():
    try:
        import lief
        return lief
    except ImportError:
        print("LIEF مو مثبّتة. ثبّتها بـ: pip install lief")
        sys.exit(1)


def parse(path):
    lief_or_die()
    import lief
    elf = lief.parse(path)
    if elf is None:
        print(f"ما گدرت أقرأ الملف: {path}")
        sys.exit(1)
    return elf


def check(path):
    elf = parse(path)
    print(f"{path}:")
    for name in elf.libraries:
        print(f"  NEEDED: {name}")
    if LIB in elf.libraries:
        print(f"  ✔ {LIB} مرتبطة أصلاً")
    return elf


def link(ue4_path):
    elf = parse(ue4_path)
    if elf.has_library(LIB):
        print(f"✔ {LIB} مرتبطة أصلاً بـ {ue4_path}")
        return
    elf.add_library(LIB)
    bak = ue4_path + ".bak"
    if not os.path.exists(bak):
        shutil.copyfile(ue4_path, bak)
        print(f"نسخة احتياطية: {bak}")
    elf.write(ue4_path)
    print(f"✔ ارتبطت {LIB} بـ {ue4_path}")


def main():
    ap = argparse.ArgumentParser(description="ربط libmodmenu.so بـ libUE4.so (DT_NEEDED)")
    ap.add_argument("--check", metavar="SO", help="عرض قائمة DT_NEEDED لملف مكتبة")
    ap.add_argument("--ue4", metavar="SO", help="ملف libUE4.so المراد ربط المنيو به")
    ap.add_argument("--decoded", metavar="DIR",
                    help="مجلد ناتج apktool d وفيه lib/arm64-v8a/libUE4.so")
    ap.add_argument("--so", metavar="PATH",
                    help="libmodmenu.so المبني (يُنسخ عند استعمال --decoded)")
    a = ap.parse_args()

    if a.check:
        check(a.check)
    elif a.decoded:
        ue4 = os.path.join(a.decoded, "lib", "arm64-v8a", "libUE4.so")
        if not os.path.isfile(ue4):
            print(f"ما لگيت: {ue4} — تأكد أنك فاكك الـ APK بـ apktool أولاً")
            sys.exit(1)
        link(ue4)
        if a.so:
            if not os.path.isfile(a.so):
                print(f"ملف المكتبة ما موجود: {a.so} — ابنِ المشروع أولاً: bash build.sh")
                sys.exit(1)
            dest = os.path.join(a.decoded, "lib", "arm64-v8a", LIB)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(a.so, dest)
            print(f"✔ نُسخ: {dest}")
        print("\nالتالي:\n  apktool b decoded -o modded.apk\n  zipalign + apksigner (شوف README)")
    elif a.ue4:
        link(a.ue4)
        if a.so:
            print(f"ملاحظة: لازم تحط {a.so} داخل الـ APK بمسار lib/arm64-v8a/")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
