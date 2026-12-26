#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
edit_axml_provider.py - يحقن <provider> داخل <application> بملف AndroidManifest.xml
بصيغته الثنائية (AXML) مباشرة، بدون apktool.

يُستخدم لإضافة ModInitProvider (نقطة دخول مكتبة المود) إلى أي APK:
  python3 edit_axml_provider.py <input AndroidManifest.xml> <output AndroidManifest.xml> [package]

- يضيف السلاسل اللازمة لنهاية الـ string pool (باقي السلاسل والفهارس كما هي).
- يدرج عنصر provider كآخر ابن داخل <application>.
- يحدّث أحجام الـ chunks.
- idempotent: إن كان الـ provider موجوداً يخرج دون تغيير.
"""
import struct
import sys

RES_STRING_POOL = 0x0001
RES_XML_START_ELEMENT = 0x0102
RES_XML_END_ELEMENT = 0x0103
UTF8_FLAG = 0x100
ANDROID_NS = "http://schemas.android.com/apk/res/android"
PROVIDER_CLASS = "com.modmenu.ModInitProvider"
DEFAULT_PACKAGE = "com.Chillgaming.oneState"


def u16str_bytes(s: str) -> bytes:
    units = s.encode("utf-16-le")
    n = len(units) // 2
    if n < 0x8000:
        hdr = struct.pack("<H", n)
    else:
        hdr = struct.pack("<HH", n | 0x8000, n >> 16)
    return hdr + units + b"\x00\x00"


def parse_pool(data: bytes):
    _t, _hs, psize, scount, stylecount, flags, strings_start, _styles_start = struct.unpack_from(
        "<HHIIIIII", data, 8)
    if stylecount != 0:
        raise SystemExit("string pool به styles - الأداة تدعم styleCount=0 فقط")
    if flags & UTF8_FLAG:
        raise SystemExit("UTF-8 string pool غير مدعوم (هذا الـ manifest غالباً UTF-16)")
    offs = list(struct.unpack_from(f"<{scount}I", data, 8 + 28))
    base = 8 + strings_start
    strs = []
    for o in offs:
        p = base + o
        ln = struct.unpack_from("<H", data, p)[0]
        if ln & 0x8000:
            ln = ((ln & 0x7FFF) << 16) | struct.unpack_from("<H", data, p + 2)[0]
            hdr = 4
        else:
            hdr = 2
        strs.append(data[p + hdr:p + hdr + ln * 2].decode("utf-16-le"))
    return {"size": psize, "count": scount, "flags": flags, "strings_start": strings_start,
            "offsets": offs, "strings": strs}


def ensure_strings(data: bytearray, pool, wanted: list):
    """يرجع (indexes, pool_delta) بعد إضافة الناقص لنهاية الـ pool data."""
    idx = {}
    added = b""
    new_offsets = []
    cur_end = pool["size"] - (28 + pool["strings_start"])  # بايتات منطقة النصوص الحالية بعد الـ offsets؟ (نحسبها من offsets أدناه)
    # مجموع بايتات النصوص الحالية = من أول سلسلة لنهاية منطقة النصوص بالـ chunk
    data_len = pool["size"] - pool["strings_start"] - 4 * 0  # stringsStart نسبي لبداية الـ chunk
    # منطقة النصوص تبدأ عند strings_start داخل الـ chunk، وتمتد لنهاية الـ chunk
    existing_data_len = pool["size"] - pool["strings_start"]
    for w in wanted:
        if w in pool["strings"]:
            idx[w] = pool["strings"].index(w)
        else:
            new_idx = pool["count"] + len(new_offsets)
            new_offsets.append(existing_data_len + len(added))
            added += u16str_bytes(w)
            idx[w] = new_idx
    if not added:
        return idx, 0, b""

    total_delta = 4 * len(new_offsets) + len(added)
    # محاذاة 4 بايت لحجم الـ pool الجديد
    pool_new_size = pool["size"] + total_delta
    pad = (-pool_new_size) % 4
    added += b"\x00" * pad
    total_delta += pad

    # إعادة بناء الـ pool chunk:
    # [header 28][offsets القديمة][offsets الجديدة][نصوص قديمة][نصوص جديدة+حشو]
    chunk_off = 8
    header = bytearray(data[chunk_off:chunk_off + 28])
    # ترويسة الـ pool: type(0) headerSize(2) size(4) stringCount(8) styleCount(12) flags(16) stringsStart(20) stylesStart(24)
    struct.pack_into("<I", header, 4, pool["size"] + total_delta)           # size
    struct.pack_into("<I", header, 8, pool["count"] + len(new_offsets))    # stringCount
    # stringsStart يزيد لأن مصفوفة الـ offsets كبرت (منطقة النصوص تنزاح)
    struct.pack_into("<I", header, 20, pool["strings_start"] + 4 * len(new_offsets))
    old_offsets_bytes = data[chunk_off + 28: chunk_off + 28 + 4 * pool["count"]]
    new_offsets_bytes = struct.pack(f"<{len(new_offsets)}I", *new_offsets)
    strings_data = data[chunk_off + pool["strings_start"]: chunk_off + pool["size"]]
    new_pool = bytes(header) + old_offsets_bytes + new_offsets_bytes + strings_data + added
    assert len(new_pool) == pool["size"] + total_delta, (len(new_pool), pool["size"] + total_delta)
    # استبدل الـ pool (نفس الموقع، الحجم يكبر - الباقي ينزاح لاحقاً عند التركيب النهائي)
    data[chunk_off:chunk_off + pool["size"]] = new_pool
    return idx, total_delta, new_pool


def walk_chunks(data: bytes, pool_size: int):
    """يرجع قائمة (offset, type, size, name_idx أو None) لكل chunks العناصر بعد الـ pool."""
    pos = 8 + pool_size
    out = []
    while pos + 8 <= len(data):
        ctype, _hs, csize = struct.unpack_from("<HHI", data, pos)
        if csize < 8 or pos + csize > len(data) + 8:
            break
        name_idx = None
        if ctype in (RES_XML_START_ELEMENT, RES_XML_END_ELEMENT):
            # name بعد: header(8)+line(4)+comment(4)+ns(4) للـ end، وللـ start بعد attrExt.ns
            if ctype == RES_XML_END_ELEMENT:
                name_idx = struct.unpack_from("<I", data, pos + 20)[0]
            else:
                name_idx = struct.unpack_from("<I", data, pos + 20)[0]
        out.append((pos, ctype, csize, name_idx))
        pos += csize
        if ctype == 0x0101:  # END_NAMESPACE غالباً آخر شي قبل نهاية الملف
            pass
    return out


def build_provider_chunks(strs_idx, android_ns_idx):
    def attr(ns, name, raw, dtype, value):
        # ResXMLTree_attribute (20B): ns, name, rawValue, Res_value{size=8,res0,dataType,data}
        return struct.pack("<IIIHBBI", ns, name, raw, 8, 0, dtype, value)

    T_STRING, T_BOOL, T_INT = 0x03, 0x12, 0x10
    NONE = 0xFFFFFFFF
    attrs = b"".join([
        attr(android_ns_idx, strs_idx["name"], strs_idx[PROVIDER_CLASS], T_STRING, strs_idx[PROVIDER_CLASS]),
        attr(android_ns_idx, strs_idx["authorities"], strs_idx["AUTH"], T_STRING, strs_idx["AUTH"]),
        attr(android_ns_idx, strs_idx["exported"], NONE, T_BOOL, 0),
        attr(android_ns_idx, strs_idx["initOrder"], NONE, T_INT, 2147483647),
    ])
    start_size = 36 + len(attrs)
    start = struct.pack("<HHI", RES_XML_START_ELEMENT, 16, start_size)
    start += struct.pack("<II", 0, NONE)  # lineNumber, comment (NONE بمعنى لا تعليق)
    # attrExt (20B): ns, name, attributeStart=20, attributeSize=20,
    #   ثم u32 = attributeCount(منخفض) | idIndex<<16 ، ثم u32 = classIndex | styleIndex<<16
    count_packed = (0xFFFF << 16) | 4
    start += struct.pack("<IIHHII", NONE, strs_idx["provider"], 20, 20, count_packed, 0xFFFFFFFF)
    start += attrs
    end = struct.pack("<HHI", RES_XML_END_ELEMENT, 16, 24)
    end += struct.pack("<II", 0, NONE)
    end += struct.pack("<II", NONE, strs_idx["provider"])
    assert len(start) == start_size and len(end) == 24
    return start + end


def main():
    if len(sys.argv) < 3:
        print("usage: edit_axml_provider.py <in.xml> <out.xml> [package]")
        sys.exit(2)
    src, dst = sys.argv[1], sys.argv[2]
    package = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_PACKAGE
    data = bytearray(open(src, "rb").read())

    pool = parse_pool(data)
    strs = pool["strings"]
    wanted_names = ["provider", "name", "authorities", "exported", "initOrder", ANDROID_NS]
    for w in wanted_names:
        if w not in strs:
            raise SystemExit(f"السلسلة المطلوبة '{w}' غير موجودة بالـ pool")

    auth = f"{package}.modmenu.init"
    idx, pool_delta, _new_pool = ensure_strings(data, pool, [PROVIDER_CLASS, auth])
    if pool_delta:
        print(f"[i] أُضيفت سلسلتان للـ pool (+{pool_delta} بايت)")

    idx["authorities"] = strs.index("authorities") if "authorities" in strs else idx.get("authorities")
    # فهارس الثوابت من الـ pool الأصلي
    idx["provider"] = strs.index("provider")
    idx["name"] = strs.index("name")
    idx["exported"] = strs.index("exported")
    idx["initOrder"] = strs.index("initOrder")
    idx["AUTH"] = idx[auth]
    android_ns_idx = strs.index(ANDROID_NS)

    new_pool_size = pool["size"] + pool_delta
    chunks = walk_chunks(bytes(data), new_pool_size)

    # مدخل أي provider موجود مسبقاً؟
    app_pos = None
    depth = 0
    insert_at = None
    for (pos, ctype, _csize, name_idx) in chunks:
        if ctype == RES_XML_START_ELEMENT:
            nm = strs[name_idx] if name_idx is not None and name_idx < len(strs) else (PROVIDER_CLASS if name_idx == idx[PROVIDER_CLASS] else auth if name_idx == idx[auth] else None)
            if nm == "application" and app_pos is None:
                app_pos = pos
                depth = 1
                continue
            if app_pos is not None:
                depth += 1
        elif ctype == RES_XML_END_ELEMENT and app_pos is not None:
            depth -= 1
            if depth == 0:
                insert_at = pos
                break

    if app_pos is None or insert_at is None:
        raise SystemExit("ما لكيت عنصر <application> أو نهايةه")
    print(f"[i] application @ {app_pos}، الإدخال قبل نهايته @ {insert_at}")

    # تحقق من عدم التكرار: أي provider بـ com.modmenu.ModInitProvider؟
    # (نقرأ قيم الـ name للعناصر provider الحالية من الـ strings الأصلية)
    # ببساطة: إن كانت السلسلة أصلية موجودة بpool قبل إضافتنا فغالباً مكرر
    if PROVIDER_CLASS in strs:
        print("[+] ModInitProvider موجود مسبقاً في الملف - لا تغيير")
        out = bytes(data)
        open(dst, "wb").write(out)
        return

    insert_bytes = build_provider_chunks(idx, android_ns_idx)
    out = bytes(data[:insert_at]) + insert_bytes + bytes(data[insert_at:])
    # حدّث حجم الـ file chunk
    total = struct.unpack_from("<I", out, 4)[0] + pool_delta + len(insert_bytes)
    out = out[:4] + struct.pack("<I", total) + out[8:]
    assert len(out) == total, (len(out), total)
    open(dst, "wb").write(out)
    print(f"[+] كتب: {dst} ({total} بايت) - أُضيف provider: {PROVIDER_CLASS} authorities={auth}")


if __name__ == "__main__":
    main()
