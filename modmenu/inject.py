#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
أداة حقن libmodmenu.so داخل نسخة مفكوكة بـ apktool (الطريقة الموثوقة)،
أو داخل ملف APK مباشرة (يضيف المكتبة فقط — ما زلت تحتاج باتش smali).

الاستخدام الموصى به:
    apktool d MirageCity.apk -o decoded
    python3 inject.py --decoded decoded --so out/libmodmenu.so
    # بعدها حمّل المكتبة بـ loadLibrary داخل GameActivity.smali (شوف README)
    apktool b decoded -o modded.apk
    zipalign -p -f 4 modded.apk modded-aligned.apk
    apksigner sign --ks debug.keystore modded-aligned.apk
"""
import argparse
import os
import shutil
import sys
import zipfile

TARGET = "lib/arm64-v8a/libmodmenu.so"


def inject_decoded(decoded, so):
    dest_dir = os.path.join(decoded, "lib", "arm64-v8a")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "libmodmenu.so")
    shutil.copyfile(so, dest)
    print(f"✔ نُسخ إلى: {dest}")

    found = []
    for root, _dirs, files in os.walk(decoded):
        if os.path.basename(root).startswith("smali"):
            for f in files:
                if f in ("GameActivity.smali", "MainActivity.smali"):
                    found.append(os.path.join(root, f))
    for p in found:
        print(f"وجدنا ملف النشاط الرئيسي: {p}")

    print("""
الخطوة اليدوية التالية (ضرورية): حمّل المكتبة عند بدء اللعبة.
افتح GameActivity.smali وابحث عن:
    .method static constructor <clinit>()V
أضف داخلها (قبل return-void):
    const-string v0, "modmenu"
    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V
إذا ما وجدت <clinit> ضع نفس السطرين بأول onCreate (عدّل رقم الريجستر حسب .registers).

ثم:
    apktool b decoded -o modded.apk
    zipalign -p -f 4 modded.apk modded-aligned.apk
    apksigner sign --ks debug.keystore modded-aligned.apk
""")


def inject_apk(apk, so, out):
    zin = zipfile.ZipFile(apk, "r")
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        name = item.filename
        if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".MF")):
            continue  # التوقيع القديم لازم ينشال
        if name == TARGET:
            continue
        data = zin.read(name)
        if name.startswith("lib/") and name.endswith(".so"):
            info = zipfile.ZipInfo(name, item.date_time)
            info.compress_type = zipfile.ZIP_STORED  # مكتبات Android تُخزّن بدون ضغط
            info.external_attr = item.external_attr
            zout.writestr(info, data)
        else:
            zout.writestr(name, data)
    info = zipfile.ZipInfo(TARGET)
    info.compress_type = zipfile.ZIP_STORED
    with open(so, "rb") as f:
        zout.writestr(info, f.read())
    zout.close()
    zin.close()
    print(f"✔ كُتب: {out}")
    print("ملاحظة: هذي الطريقة تضيف المكتبة فقط — بعد لازم باتش loadLibrary بـ smali وتوقيع apksigner.")


def main():
    ap = argparse.ArgumentParser(description="حقن libmodmenu.so — Mirage City Mod Menu")
    ap.add_argument("--so", required=True, help="مسار libmodmenu.so المبني")
    ap.add_argument("--decoded", help="مجلد ناتج apktool d (الطريقة الموثوقة)")
    ap.add_argument("--apk", help="ملف APK الأصلي (يضيف المكتبة فقط)")
    ap.add_argument("--out", default="modded.apk", help="الناتج عند استعمال --apk")
    args = ap.parse_args()

    if not os.path.isfile(args.so):
        print(f"الملف ما موجود: {args.so} — ابنِ المشروع أولاً: bash build.sh")
        sys.exit(1)

    if args.decoded:
        inject_decoded(args.decoded, args.so)
    elif args.apk:
        inject_apk(args.apk, args.so, args.out)
    else:
        print("حدّد --decoded (موصى به) أو --apk")
        sys.exit(1)


if __name__ == "__main__":
    main()
