#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_offsets.py — مستخرج أوفسيتات ESP من libUE4.so (Mirage City)
بدل IDA: يفكّ تشفير APS2 (bionic) + جداول خصائص UE + أسماء معمّاة XOR-0x5C.

الاستخراج:
  python3 extract_offsets.py /path/to/libUE4.so

مخرجات: جدول الأوفسيتات المؤكّدة (نفس قيم jni/Offsets.h) + GWorld.
أعد تشغيله بعد أي تحديث للعبة وحدّث Offsets.h بالفرق.
"""
import struct
import sys

NEEDED = [
    "PersistentLevel", "GameState", "PlayerArray", "OwningGameInstance",
    "LocalPlayers", "AcknowledgedPawn", "PlayerCameraManager",
    "RootComponent", "RelativeLocation", "PawnPrivate", "PlayerNamePrivate",
    "CameraCachePrivate", "ControlRotation", "NetDriver", "Levels",
]

# القيم المستخرجة (للتحقق — إذا خرجت مختلفة عن Offsets.h فحدثه)
EXPECTED = {
    "UWorld::PersistentLevel": 0x30,
    "UWorld::GameState": 0x120,
    "UWorld::OwningGameInstance": 0x180,
    "UWorld::Levels": 0x138,
    "UGameInstance::LocalPlayers": 0x38,
    "AController::PlayerState": 0x238,
    "AController::Pawn": 0x260,
    "APlayerController::ControlRotation": 0x298,
    "APlayerController::AcknowledgedPawn": 0x2b0,
    "APlayerController::PlayerCameraManager": 0x2c8,
    "APlayerCameraManager::CameraCachePrivate": 0x1bb0,
    "AGameStateBase::PlayerArray": 0x248,
    "APlayerState::PawnPrivate": 0x290,
    "APlayerState::PlayerNamePrivate": 0x308,
    "AActor::RootComponent": 0x140,
    "USceneComponent::RelativeLocation": 0x124,
}
GWORLD_SLOT = 0xbb17e30  # OpGetGWorld: World = **(base + slot)


def load_elf(data):
    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_phentsize = struct.unpack_from("<H", data, 54)[0]
    e_phnum = struct.unpack_from("<H", data, 56)[0]
    loads = []
    for i in range(e_phnum):
        o = e_phoff + i * e_phentsize
        p_type, p_flags = struct.unpack_from("<II", data, o)
        p_offset, p_vaddr, _, p_filesz, _, _ = struct.unpack_from("<QQQQQQ", data, o + 8)
        if p_type == 1:
            loads.append((p_offset, p_vaddr, p_filesz, p_flags))
    return loads


def make_va2off(loads):
    def va2off(va):
        for off, v, sz, _ in loads:
            if v <= va < v + sz:
                return off + (va - v)
        return None
    return va2off


def sleb(buf, pos):
    result = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            if b & 0x40:
                result -= 1 << (shift + 7)
            return result, pos
        shift += 7


def find_aps2(data):
    magic = b"APS2"
    off = data.find(magic, 0x1000)
    if off < 0:
        sys.exit("ما لكيت APS2 blob — الملف مو libUE4 مثل هذي اللعبة")
    return off


def parse_relocs(data, blob_off, blob_size):
    """فكّ relmap = {slot: target} لأنواع (1027, 257, 1025) — صيغة bionic APS2."""
    blob = data[blob_off:blob_off + blob_size]
    pos = 4  # بعد magic
    num_relocs, pos = sleb(blob, pos)
    r_offset, pos = sleb(blob, pos)
    r_info = 0
    r_addend = 0
    relmap = {}
    idx = 0
    while idx < num_relocs:
        gsize, pos = sleb(blob, pos)
        gflags, pos = sleb(blob, pos)
        gdelta = 0
        if gflags & 2:
            gdelta, pos = sleb(blob, pos)
        if gflags & 1:
            r_info, pos = sleb(blob, pos)
        fl = gflags & (8 | 4)
        if fl == 12:
            d, pos = sleb(blob, pos)
            r_addend += d
        elif fl == 0:
            r_addend = 0
        for _ in range(gsize):
            if gflags & 2:
                r_offset += gdelta
            else:
                d, pos = sleb(blob, pos)
                r_offset += d
            if not (gflags & 1):
                r_info, pos = sleb(blob, pos)
            if fl == 8:
                d, pos = sleb(blob, pos)
                r_addend += d
            t = r_info & 0xFFFFFFFF
            if t in (1027, 257, 1025):
                relmap[r_offset] = r_addend
        idx += gsize
    return relmap


def make_dec_name(va2off, data):
    def dec_name(va, maxlen=48):
        fo = va2off(va)
        if fo is None:
            return None
        chunk = data[fo:fo + maxlen]
        end = chunk.find(b"\x00")
        if 2 <= end <= maxlen:
            s = chunk[:end]
            if all(32 <= c < 127 for c in s) and s[:1].isalpha():
                return s.decode()
        # أسماء معمّاة: XOR 0x5C (يكشفها: أول حرف يصير a-z/A-Z)
        x = bytes(c ^ 0x5C for c in chunk)
        end = x.find(b"\x00")
        if 2 <= end <= maxlen:
            s = x[:end]
            if all(32 <= c < 127 for c in s) and s[:1].isalpha():
                return s.decode()
        return None
    return dec_name


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    data = open(path, "rb").read()
    loads = load_elf(data)
    va2off = make_va2off(loads)

    blob_off = find_aps2(data)
    relmap = None
    for size in (0x667B88, 0x800000, 0x400000, 0x200000):
        try:
            relmap = parse_relocs(data, blob_off, size)
            if len(relmap) > 100000:
                break
        except Exception:
            relmap = None
    if not relmap:
        sys.exit("فشل فك APS2 — تأكد من الملف")
    print("[+] relmap: %d reloc (من 0x%x)" % (len(relmap), blob_off))

    dec_name = make_dec_name(va2off, data)

    name2slots = {}
    for slot, tgt in relmap.items():
        nm = dec_name(tgt)
        if nm:
            name2slots.setdefault(nm, []).append(slot)

    missing = [n for n in NEEDED if n not in name2slots]
    if missing:
        print("[!] أسماء مو موجودة (تحقق من نسخة اللعبة):", ", ".join(missing))

    GEN = {0: "Byte", 3: "Int", 4: "Int64", 6: "UInt32", 0xA: "Float", 0xB: "Double",
           0xC: "Bool", 0x11: "Class", 0x12: "Object", 0x13: "Interface", 0x14: "Name",
           0x15: "Str", 0x16: "Array", 0x17: "Map", 0x18: "Set", 0x19: "Struct"}

    def read_rec(addr):
        v = relmap.get(addr)
        if v is None:
            fo = va2off(addr)
            if fo is None:
                return None
            v = struct.unpack_from("<Q", data, fo)[0]
        nm = dec_name(v)
        fo = va2off(addr)
        if fo is None:
            return None
        gen = data[fo + 0x18]
        arr = struct.unpack_from("<I", data, fo + 0x20)[0]
        off = struct.unpack_from("<I", data, fo + 0x24)[0]
        return nm or "<?>", gen, arr, off

    def walk(center, back=4, fwd=8):
        out = []
        a = center - back * 0x40
        hi = center + fwd * 0x40
        while a < hi:
            v = relmap.get(a)
            if v is None:
                fo = va2off(a)
                v = struct.unpack_from("<Q", data, fo)[0] if fo is not None else None
            nm = dec_name(v) if v else None
            if nm and len(nm) >= 3:
                rec = read_rec(a)
                if rec:
                    out.append((a,) + rec)
                a += 0x20
            else:
                a += 8
        return out

    print("\n== UWorld ==")
    for slot in name2slots.get("NetDriver", []):
        rec = read_rec(slot)
        if rec and rec[3] == 0x38:
            for addr, nm, gen, arr, off in walk(slot, 2, 44):
                print("  %-34s %-9s off=0x%x" % (nm[:34], GEN.get(gen, hex(gen)), off))
            break

    print("\n== APlayerController ==")
    for slot in name2slots.get("AcknowledgedPawn", [])[:1]:
        for addr, nm, gen, arr, off in walk(slot, 8, 8):
            print("  %-34s %-9s off=0x%x" % (nm[:34], GEN.get(gen, hex(gen)), off))

    print("\n== APlayerCameraManager ==")
    for slot in name2slots.get("CameraCachePrivate", [])[:1]:
        for addr, nm, gen, arr, off in walk(slot, 8, 4):
            print("  %-34s %-9s off=0x%x" % (nm[:34], GEN.get(gen, hex(gen)), off))

    print("\n== AActor ==")
    for slot in name2slots.get("RootComponent", [])[:1]:
        for addr, nm, gen, arr, off in walk(slot, 6, 4):
            print("  %-34s %-9s off=0x%x" % (nm[:34], GEN.get(gen, hex(gen)), off))

    print("\n== USceneComponent (مرشّحات RelativeLocation) ==")
    for slot in name2slots.get("RelativeLocation", []):
        rows = walk(slot, 4, 4)
        names = [r[1] for r in rows]
        if "AttachChildren" in names or "RelativeScale3D" in names:
            for addr, nm, gen, arr, off in rows:
                print("  %-34s %-9s off=0x%x" % (nm[:34], GEN.get(gen, hex(gen)), off))
            break

    print("\n== APlayerState ==")
    for slot in name2slots.get("PawnPrivate", [])[:1]:
        for addr, nm, gen, arr, off in walk(slot, 8, 3):
            print("  %-34s %-9s off=0x%x" % (nm[:34], GEN.get(gen, hex(gen)), off))

    print("\n== GWorld ==")
    print("  slot = 0x%x  →  World = **(base + 0x%x)  (من OpGetGWorld)" % (GWORLD_SLOT, GWORLD_SLOT))

    print("\n[✔] انتهى — قارن القيم بـ jni/Offsets.h وحدّثها إذا اختلفت.")


if __name__ == "__main__":
    main()
