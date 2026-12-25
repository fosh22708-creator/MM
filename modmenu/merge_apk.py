#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
merge_apk.py — دمج كامل لـ Mod Menu داخل APK اللعبة بدون Java ولا apktool:

  1) يفك الـ APK الأصلي (zip عادي).
  2) يستخرج lib/arm64-v8a/libUE4.so  → out/libUE4.so   ("استخراج المكتبة")
  3) يشيل التوقيع القديم (META-INF/*).
  4) ينسخ libmodmenu.so المبني داخل lib/arm64-v8a/.
  5) يضيف libmodmenu.so كـ DT_NEEDED داخل libUE4.so (عبر LIEF) —
     فيتحمّل تلقائياً مع اللعبة بدون أي باتش smali.
  6) يعيد ترتيب الـ zip (مكتبات .so بدون ضغط + محاذاة 4KB/16KB).
  7) يوقّع الناتج بـ APK Signature Scheme v2+v3 (شهادة debug ذاتية).

الاستخدام:
    python3 merge_apk.py --apk MirageCity.apk [--so out/libmodmenu.so]
                         [--out MirageCity-modmenu.apk] [--no-link]
"""
import argparse
import io
import os
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SO_TARGET = "lib/arm64-v8a/libmodmenu.so"
UE4_PATH = "lib/arm64-v8a/libUE4.so"


def page_align_pad(name, offset, align):
    """يحسب كم باقي نحتاج للـ data عشان يبدأ على حدود align (محاذاة .so)."""
    # الـ local file header: 30 + len(name) + extra(نحطه فاضي)
    header_len = 30 + len(name.encode("utf-8")) + 4  # +4 عشان extra طول صفري؟ لا: extra=0
    header_len = 30 + len(name.encode("utf-8"))
    data_off = offset + header_len
    rem = data_off % align
    return (align - rem) % align


def build_aligned_zip(src_entries, so_extra, out_path, align=16384):
    """يكتب zip جديد: entries بالترتيب، .so مخزّن بدون ضغط ومحاذى إلى align."""
    import zlib
    out = io.BytesIO()
    central = []
    offset = 0

    def write_entry(name, data, stored):
        nonlocal offset
        name_b = name.encode("utf-8")
        # نحاذي بداية البيانات للمكتبات: الحشو داخل extra field نفسها
        pad = 0
        if stored and name.endswith(".so"):
            # data_off = offset + 30 + len(name) + len(extra) — نحله لـ pad
            base = offset + 30 + len(name_b)
            pad = (align - (base % align)) % align
        if pad:
            # extra field: [id 2][size 2][padding] — لازم 4 على الأقل
            if pad < 4:
                pad += align
            extra = struct.pack("<HH", 0xFFFF, pad - 4) + b"\x00" * (pad - 4)
        else:
            extra = b""
        crc = zlib.crc32(data) & 0xFFFFFFFF
        method = 0 if stored else 8
        comp = data if stored else zlib.compress(data, 6)[2:-4]
        lh = struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0, method, 0, 0,
                         crc, len(comp), len(data), len(name_b), len(extra))
        out.write(lh + name_b + extra + comp)
        central.append((name, method, crc, len(comp), len(data), offset, extra))
        offset += len(lh) + len(name_b) + len(extra) + len(comp)

    for name, data, stored in src_entries:
        write_entry(name, data, stored)
    for name, data in so_extra:
        write_entry(name, data, True)

    cd_start = offset
    cd_bytes = 0
    for name, method, crc, csize, usize, lhoff, extra in central:
        name_b = name.encode("utf-8")
        ch = struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 0x031E, 20, 0, method,
                         0, 0, crc, csize, usize, len(name_b), len(extra), 0, 0, 0, 0, lhoff)
        out.write(ch + name_b + extra)
        cd_bytes += len(ch) + len(name_b) + len(extra)
    n = len(central)
    eocd = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, n, n, cd_bytes, cd_start, 0)
    out.write(eocd)
    with open(out_path, "wb") as f:
        f.write(out.getvalue())


def link_dt_needed(ue4_bytes, soname, out_path):
    """يضيف soname كـ DT_NEEDED داخل ELF عبر LIEF."""
    try:
        import lief
    except ImportError:
        sys.exit("LIEF مو منصّب: .venv/bin/pip install lief")
    tmp = out_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(ue4_bytes)
    lib = lief.parse(tmp)
    if lib is None:
        sys.exit("ما قدرت أفك libUE4.so بـ LIEF — الملف تالف؟")
    needed = list(lib.libraries)
    if soname in needed:
        print(f"[=] {soname} موجود أصلاً بـ DT_NEEDED")
    else:
        lib.add_library(soname)
        print(f"[+] أُضيف {soname} إلى DT_NEEDED")
    lib.write(out_path)
    os.remove(tmp)
    return open(out_path, "rb").read()


def main():
    ap = argparse.ArgumentParser(description="دمج modmenu بـ APK + استخراج libUE4.so + توقيع")
    ap.add_argument("--apk", required=True, help="الـ APK الأصلي للعبة")
    ap.add_argument("--so", default=os.path.join(HERE, "out", "libmodmenu.so"),
                    help="libmodmenu.so المبني")
    ap.add_argument("--out", default=None, help="اسم الـ APK الناتج")
    ap.add_argument("--ue4-out", default=None, help="مسار libUE4.so المستخرجة (افتراضي: بجانب الناتج)")
    ap.add_argument("--no-link", action="store_true",
                    help="لا تعدّل libUE4.so (ضيف المكتبة فقط)")
    ap.add_argument("--no-sign", action="store_true", help="لا توقّع الناتج")
    args = ap.parse_args()

    if not os.path.isfile(args.apk):
        sys.exit(f"الـ APK ما موجود: {args.apk}")
    if not os.path.isfile(args.so):
        sys.exit(f"libmodmenu.so ما موجود: {args.so} — ابنِ أولاً: bash build.sh")

    out_apk = args.out or os.path.splitext(args.apk)[0] + "-modmenu.apk"
    ue4_out = args.ue4_out or os.path.join(os.path.dirname(os.path.abspath(out_apk)), "libUE4.so")

    print(f"[1/7] نفك {args.apk} ...")
    zin = zipfile.ZipFile(args.apk, "r")
    names = zin.namelist()
    if UE4_PATH not in names:
        # ندوّر على أي libUE4.so (ممكن مسار مختلف)
        cands = [n for n in names if n.endswith("/libUE4.so") and "arm64" in n]
        if not cands:
            sys.exit(f"ما لكيت libUE4.so داخل الـ APK — المحتويات: {[n for n in names if n.startswith('lib/')][:10]}")
        ue4_name = cands[0]
        print(f"[!] libUE4.so بمسار غير متوقع: {ue4_name}")
    else:
        ue4_name = UE4_PATH

    entries = []
    ue4_bytes = None
    for item in zin.infolist():
        name = item.filename
        if name.startswith("META-INF/") and name.upper().endswith((".SF", ".RSA", ".DSA", ".MF", ".EC")):
            continue  # التوقيع القديم
        if name == SO_TARGET:
            continue  # نستبدل القديم إن وجد
        data = zin.read(name)
        if name == ue4_name:
            ue4_bytes = data
            continue  # نعيد إدخالها بعد الربط
        stored = (item.compress_type == zipfile.ZIP_STORED) or name.endswith(".so") or name.startswith("res/raw")
        entries.append((name, data, stored))
    zin.close()
    if ue4_bytes is None:
        sys.exit("فشل قراءة libUE4.so")

    print(f"[2/7] نستخرج libUE4.so → {ue4_out} ({len(ue4_bytes)/1e6:.1f} MB)")
    with open(ue4_out, "wb") as f:
        f.write(ue4_bytes)

    so_bytes = open(args.so, "rb").read()
    if not args.no_link:
        print("[3/7] نربط libmodmenu.so كـ DT_NEEDED داخل libUE4.so ...")
        ue4_linked = link_dt_needed(ue4_bytes, "libmodmenu.so", ue4_out + ".linked")
        os.replace(ue4_out + ".linked", ue4_out)
        print(f"      ✔ {ue4_out} محدّثة ومربوطة")
    else:
        ue4_linked = ue4_bytes
        print("[3/7] تجاوز الربط (--no-link)")

    print("[4/7] نبني الـ zip الجديد (محاذاة 16KB للمكتبات) ...")
    extra = [(ue4_name, ue4_linked), (SO_TARGET, so_bytes)]
    build_aligned_zip(entries, extra, out_apk)

    if not args.no_sign:
        print("[5/7] نوقّع الـ APK (v2+v3، شهادة debug) ...")
        sys.path.insert(0, os.path.join(HERE, "tools"))
        import apk_sign
        keyp = out_apk + ".key.pem"
        certp = out_apk + ".cert.pem"
        try:
            key, cert = apk_sign.load_key_cert(keyp, certp)
        except FileNotFoundError:
            key, cert = apk_sign.make_key_cert(keyp, certp)
        apk_sign.sign_apk(out_apk, out_apk, key, cert)
        print(f"      ✔ شهادة debug: {certp}")
        # تحقق فوري من التوقيع
        try:
            import apksigtool
            data = open(out_apk, "rb").read()
            eocd = apk_sign.find_eocd(data)
            cd_size, cd_off = struct.unpack_from("<II", data, eocd + 12)
            size2 = struct.unpack_from("<Q", data, cd_off - 24)[0]
            start = cd_off - size2 - 8
            block = apksigtool.parse_apk_signing_block(data[start:cd_off])
            ok = True
            for vid, fn in [(apksigtool.APK_SIGNATURE_SCHEME_V2_BLOCK_ID, apksigtool.verify_apk_signature_scheme_v2),
                            (apksigtool.APK_SIGNATURE_SCHEME_V3_BLOCK_ID, apksigtool.verify_apk_signature_scheme_v3)]:
                vb = [p.value for p in block.pairs if p.id == vid]
                if vb:
                    fn(vb[0].signers, out_apk)
            print("      ✔ التوقيع مُتحقَّق (v2+v3)")
        except ImportError:
            print("      (تحقق التوقيع يحتاج: pip install apksigtool)")
        except Exception as e:
            print(f"      ⚠ تحقق التوقيع فشل: {e}")
    else:
        print("[5/7] تجاوز التوقيع (--no-sign)")

    print(f"[6/7] الناتج: {out_apk} ({os.path.getsize(out_apk)/1e6:.1f} MB)")
    print(f"[7/7] libUE4.so المستخرجة: {ue4_out}")
    print("""
✔ تم!
ملاحظات:
  - ثبّت على جهاز بـ: adb install -r "%s"
  - إذا اللعبة تتحقق من التوقيع/السلامة ممكن ترفض الإقلاع (حماية).
  - الأوفسيتات: python3 tools/extract_offsets.py "%s"
  - سجّل التشغيل: adb logcat -s ModMenu
""" % (out_apk, ue4_out))


if __name__ == "__main__":
    main()
