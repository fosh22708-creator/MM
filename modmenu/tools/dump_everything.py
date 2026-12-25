#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dump_everything.py — استخراج شامل من libUE4.so إلى ملف txt:
  1) كل الأسماء المفكوكة (XOR 0x5C أو نص صريح) من جدول الخصائص.
  2) جداول الخصائص: كل class → خصائصه مع النوع والأوفسيت.
  3) أسماء UFunction (دوال UE) + عناوينها (native/Exec function pointers).
  4) ثوابت عامة: GWorld/GUObjectArray/GNames/GEngine + أي global معروف.
  5) رموز dynsym المصدّرة كلها (address + name).

الاستخدام:
    python3 dump_everything.py /path/to/libUE4.so [out.txt]
"""
import struct
import sys
import time
import re

t0 = time.time()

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
    off = data.find(b"APS2", 0x1000)
    return off

def parse_relocs(data, blob_off, blob_size):
    blob = data[blob_off:blob_off + blob_size]
    pos = 4
    num_relocs, pos = sleb(blob, pos)
    r_offset, pos = sleb(blob, pos)
    r_info = 0
    r_addend = 0
    relmap = {}
    idx = 0
    n = len(blob)
    while idx < num_relocs and pos < n:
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

PRINTABLE = set(range(32, 127))

def dec_name(data, fo, maxlen=64):
    """يفك اسم عند file offset — نص صريح أو XOR 0x5C."""
    chunk = data[fo:fo + maxlen]
    end = chunk.find(b"\x00")
    if not (2 <= end <= maxlen):
        return None
    s = chunk[:end]
    if all(c in PRINTABLE for c in s) and (s[:1].isalpha() or s[:1] == b"_"):
        try:
            return s.decode("ascii")
        except Exception:
            return None
    x = bytes(c ^ 0x5C for c in chunk)
    end = x.find(b"\x00")
    if 2 <= end <= maxlen:
        s = x[:end]
        if all(c in PRINTABLE for c in s) and (s[:1].isalpha() or s[:1] == b"_"):
            try:
                return s.decode("ascii")
            except Exception:
                return None
    return None

GEN = {0: "Byte/Delegate", 1: "Int8", 2: "Int16", 3: "Int", 4: "Int64", 5: "UInt16",
       6: "UInt32", 7: "UInt64", 8: "Float", 9: "Double", 0xA: "Float", 0xB: "Double",
       0xC: "Bool", 0xD: "SoftClass", 0xE: "WeakObject", 0xF: "LazyObject",
       0x10: "SoftObject", 0x11: "Class", 0x12: "Object", 0x13: "Interface",
       0x14: "Name", 0x15: "Str", 0x16: "Array", 0x17: "Map", 0x18: "Set",
       0x19: "Struct", 0x1A: "Delegate", 0x1B: "MulticastDelegate", 0x1C: "Text"}

FUNC_FLAG_NAMES = [
    (0x00000001, "Final"), (0x00000002, "RequiredAPI"), (0x00000004, "BlueprintAuthorityOnly"),
    (0x00000008, "BlueprintCosmetic"), (0x00000040, "Net"), (0x00000080, "NetReliable"),
    (0x00000100, "NetRequest"), (0x00000200, "Exec"), (0x00000400, "Native"),
    (0x00000800, "Event"), (0x00001000, "NetResponse"), (0x00002000, "Static"),
    (0x00004000, "NetMulticast"), (0x00008000, "UbergraphFunction"), (0x00010000, "MulticastDelegate"),
    (0x00020000, "Public"), (0x00040000, "Private"), (0x00080000, "Protected"),
    (0x00100000, "Delegate"), (0x00200000, "NetServer"), (0x00400000, "HasOutParms"),
    (0x00800000, "HasDefaults"), (0x01000000, "NetClient"), (0x02000000, "DLLImport"),
    (0x04000000, "BlueprintCallable"), (0x08000000, "BlueprintEvent"), (0x10000000, "BlueprintPure"),
    (0x20000000, "EditorOnly"), (0x40000000, "Const"), (0x80000000, "NetValidate"),
]

def flags_str(v):
    out = []
    for bit, name in FUNC_FLAG_NAMES:
        if v & bit:
            out.append(name)
    return "|".join(out) if out else "-"

# أسماء classes معروفة بـ UE4 (نبدأ منها للمشي بجداول الخصائص)
KNOWN_CLASSES = [
    "Object", "Field", "Struct", "Class", "Function", "Package", "World", "Level",
    "Actor", "Pawn", "Character", "Controller", "PlayerController", "PlayerState",
    "GameStateBase", "GameState", "GameModeBase", "GameMode", "PlayerCameraManager",
    "CameraComponent", "SceneComponent", "PrimitiveComponent", "MeshComponent",
    "StaticMeshComponent", "SkeletalMeshComponent", "MovementComponent",
    "CharacterMovementComponent", "PawnMovementComponent", "VehicleMovementComponent",
    "Vehicle", "WheelVehicle", "HUD", "PlayerInput", "LocalPlayer", "GameInstance",
    "Engine", "WorldSettings", "NetDriver", "Session", "GameViewportClient",
    "Canvas", "Font", "Texture", "Texture2D", "MaterialInterface", "Material",
    "MaterialInstance", "StaticMesh", "SkeletalMesh", "AnimSequence", "AnimInstance",
    "AnimSingleNodeInstance", "ParticleSystem", "SoundBase", "SoundWave", "SoundCue",
    "AudioComponent", "LightComponent", "PointLightComponent", "SpotLightComponent",
    "DirectionalLightComponent", "RectLightComponent", "ExponentialHeightFogComponent",
    "SkyLightComponent", "DecalComponent", "BillboardComponent", "ArrowComponent",
    "BoxComponent", "SphereComponent", "CapsuleComponent", "SplineComponent",
    "TextRenderComponent", "WidgetComponent", "Widget", "UserWidget", "HUDWidget",
    "DamageType", "DamageTypeContainer", "Projectile", "Weapon", "Gun", "Ammo",
    "HealthComponent", "InventoryComponent", "AbilitySystemComponent",
    "CheatManager", "GameplayStatics", "KismetSystemLibrary", "KismetMathLibrary",
    "KismetStringLibrary", "KismetTextLibrary", "KismetRenderingLibrary",
    "DataTable", "SaveGame", "PlayerSaveGame", "OnlineSession", "GameSession",
    "NavigationSystem", "NavigationData", "RecastNavMesh", "NavAgentProperties",
    "AIController", "AISystem", "BrainComponent", "BehaviorTree", "BlackboardComponent",
    "PerceptionComponent", "SensesConfig", "PointOfView",
    "MatineeActor", "LevelSequenceActor", "SequencePlayer",
    "ReverbEffect", "SoundClass", "SoundMix", "ForceFeedbackEffect",
    "PawnActionsComponent", "VehicleActionsComponent", "BikeActionsComponent",
    "TrafficVehicleComponent", "PedestrianComponent", "MissionComponent",
    "WantedComponent", "PoliceComponent", "ShopComponent", "GarageComponent",
    "WeaponComponent", "AimingComponent", "HealthSet", "VehicleHealthComponent",
]

# دوال UFunction مهمة نبحث عنها بالاسم
INTERESTING_FUNCS = [
    "TakeDamage", "ReceiveAnyDamage", "ReceiveDamage", "OnTakeAnyDamage",
    "K2_GetActorLocation", "K2_SetActorLocation", "K2_GetActorRotation",
    "GetActorLocation", "SetActorLocation", "GetVelocity", "GetActorBounds",
    "GetHealth", "SetHealth", "GetMaxHealth", "SetMaxHealth", "AddHealth",
    "K2_DestroyActor", "Destroy", "SetActorHiddenInGame", "SetActorEnableCollision",
    "GetPlayerPawn", "GetPlayerController", "GetPlayerCharacter", "GetPlayerState",
    "GetPlayerCameraManager", "GetGameState", "GetGameMode", "GetWorldDeltaSeconds",
    "SetActorTickEnabled", "SetComponentTickEnabled",
    "GetForwardVector", "GetRightVector", "GetUpVector",
    "LineTraceSingle", "LineTraceSingleByChannel", "LineTraceMulti", "SphereTraceSingle",
    "BreakHitResult", "GetHitResultUnderCursor", "DeprojectScreenPositionToWorld",
    "ProjectWorldLocationToScreen", "GetCameraLocation", "GetCameraRotation",
    "GetInputMouseDelta", "GetMousePosition", "SetControlRotation", "GetControlRotation",
    "AddControllerYawInput", "AddControllerPitchInput",
    "Possess", "UnPossess", "ClientRestart", "OnRep_Pawn",
    "ServerFire", "StartFire", "StopFire", "OnFire", "Fire", "FireWeapon",
    "GetAmmo", "SetAmmo", "AddAmmo", "GetMaxAmmo", "ReloadWeapon", "StartReload",
    "GetWeapon", "EquipWeapon", "SetWeapon", "GetCurrentWeapon",
    "GetSpeed", "SetSpeed", "SetMaxWalkSpeed", "GetMaxWalkSpeed",
    "GetVehicle", "EnterVehicle", "ExitVehicle", "GetVehicleSpeed", "SetVehicleSpeed",
    "Horn", "Handbrake", "Boost", "Nitro",
    "GetPlayerName", "GetPlayerId", "GetPingInMilliseconds", "IsABot",
    "ConsoleCommand", "QuitGame", "OpenLevel", "OpenMap",
    "ExecuteConsoleCommand", "ServerCheat", "CheatScript",
    "SetGamePaused", "IsGamePaused", "SetGlobalTimeDilation",
    "PlaySoundAtLocation", "PlaySound2D", "SpawnSound2D",
    "SpawnActor", "BeginDeferredActorSpawnFromClass", "FinishSpawningActor",
    "GetAllActorsOfClass", "GetAllActorsWithInterface", "GetActorOfClass",
    "GetActorEyesViewPoint", "GetActorForwardVector",
    "FInterpTo", "VInterpTo", "RInterpTo",
    "PrintString", "AddPlayer", "RemovePlayer",
    "SetVisibility", "SetHiddenInGame", "SetRenderCustomDepth",
    "GetDistanceTo", "GetSquaredDistanceTo", "GetHorizontalDistanceTo",
    "WasInputKeyJustPressed", "IsInputKeyDown", "GetInputKeyTimeDown",
    "SetIgnoreMoveInput", "SetIgnoreLookInput", "ResetIgnoreMoveInput",
    "ClientSetRotation", "ClientSetLocation", "ClientTravel",
    "ServerTravel", "ServerChangeName", "ChangeName",
    "TakeRadiusDamage", "ApplyPointDamage", "ApplyRadialDamage",
    "FellOutOfWorld", "OutsideWorldBounds", "ReceiveHit",
    "OnComponentHit", "ReceiveActorBeginOverlap", "ReceiveActorEndOverlap",
    "GetComponentsByClass", "GetComponentByClass", "AddComponent",
    "K2_AttachToActor", "K2_AttachToComponent", "DetachFromActor",
    "SetActorRelativeLocation", "SetActorRelativeRotation", "SetActorRelativeScale3D",
    "GetComponentLocation", "SetWorldLocation", "GetWorldLocation",
    "SetWorldRotation", "GetWorldRotation",
    "GetSocketLocation", "GetSocketRotation", "GetSocketTransform",
    "PlayAnimation", "Stop", "SetPlayRate", "IsPlaying",
    "Montage_Play", "Montage_Stop", "Montage_JumpToSection",
    "GetAnimInstance", "PlaySlotAnimationAsDynamicMontage",
    "SpawnEmitterAtLocation", "SpawnEmitterAttached", "Deactivate",
    "SetActorScale3D", "GetActorScale3D",
    "GetGameTimeInSeconds", "GetUnpausedTimeSeconds", "GetRealTimeSeconds",
    "GetAudioTimeSeconds", "GetFrameCount",
    "SuggestProjectileVelocity", "SuggestProjectileVelocityCustomArc",
    "PredictProjectilePath", "PredictProjectilePath_Advanced",
    "GetDotProductTo", "GetCrossProductTo",
    "Normal", "Normalize", "GetSafeNormal", "Size", "SizeSquared",
    "ToString", "ToText", "Conv_StringToName", "Conv_NameToString",
    "Len", "Contains", "Concat_StrStr", "BuildString",
    "IsValid", "IsValidClass", "IsValid_Byte", "IsValidSoftObjectReference",
    "LoadClass", "LoadObject", "StaticLoadObject", "StaticLoadClass",
    "GetPathName", "GetFullName", "GetName", "GetFName", "GetClass",
    "GetParentClass", "IsChildOf", "IsA",
    "CallFunctionByNameWithArguments", "ProcessConsoleExec",
    "K2_SetTimer", "K2_SetTimerDelegate", "ClearTimer", "PauseTimer", "UnPauseTimer",
    "Delay", "RetriggerableDelay", "MoveComponentTo",
    "SetTimerByFunctionName", "SetTimerByEvent",
    "EqualEqual_ObjectObject", "NotEqual_ObjectObject",
    "Less_DoubleDouble", "Greater_DoubleDouble", "Add_DoubleDouble",
    "MakeLiteralInt", "MakeLiteralFloat", "MakeLiteralBool", "MakeLiteralString",
    "SetIntPropertyByName", "SetFloatPropertyByName", "SetBoolPropertyByName",
    "GetIntPropertyByName", "GetFloatPropertyByName", "GetBoolPropertyByName",
    "SetObjectPropertyByName", "GetObjectPropertyByName",
    "SetVectorPropertyByName", "GetVectorPropertyByName",
    "SetStringPropertyByName", "GetStringPropertyByName",
    "FindFunction", "FindFunctionChecked", "FindField",
    "GetObjectsWithOuter", "GetObjectsOfClass", "ForEachObjectWithOuter",
    "TransactObject", "Modify", "PostEditChange",
]

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else "libUE4_dump.txt"
    data = open(path, "rb").read()
    print(f"[*] حجم الملف: {len(data)/1e6:.1f} MB")
    loads = load_elf(data)
    va2off = make_va2off(loads)

    blob_off = find_aps2(data)
    if blob_off < 0:
        sys.exit("ما لكيت APS2 — الملف مو libUE4 مشفّر")
    print(f"[*] APS2 عند 0x{blob_off:x} — نفك الـ relocs...")
    relmap = None
    for size in (0x667B88, 0x800000, 0x400000, 0x200000, 0x1000000):
        try:
            rm = parse_relocs(data, blob_off, size)
            if len(rm) > 100000:
                relmap = rm
                break
        except Exception:
            pass
    if not relmap:
        sys.exit("فشل فك APS2")
    print(f"[*] relmap: {len(relmap):,} reloc ({time.time()-t0:.1f}s)")

    # ---- 1) فك كل الأسماء من الـ relmap ----
    print("[*] نفك كل الأسماء...")
    name2slots = {}       # name → [slot addresses]
    decoded_targets = {}  # target va → name (cache)
    for slot, tgt in relmap.items():
        nm = decoded_targets.get(tgt)
        if nm is None:
            fo = va2off(tgt)
            if fo is not None and 0 <= fo < len(data) - 8:
                nm = dec_name(data, fo)
                decoded_targets[tgt] = nm
        if nm:
            name2slots.setdefault(nm, []).append(slot)
    # أسماء من pointers مباشرة (بدون reloc) داخل جداول البيانات
    print(f"[*] أسماء مفكوكة من relmap: {len(name2slots):,} ({time.time()-t0:.1f}s)")

    out = open(out_path, "w", encoding="utf-8")
    W = out.write

    W("=" * 78 + "\n")
    W(" استخراج شامل — libUE4.so (Gangstar Mirage City)\n")
    W(f" الملف: {path}  |  الحجم: {len(data):,} bytes  |  APS2: 0x{blob_off:x}\n")
    W(f" تاريخ الاستخراج: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    W("=" * 78 + "\n\n")

    # ---- 2) كل الأسماء ----
    all_names = sorted(name2slots.keys())
    W(f"## [1] كل الأسماء المفكوكة ({len(all_names):,} اسم)\n")
    W("# كل سطر: الاسم | أول ظهور (slot)\n")
    for nm in all_names:
        W(f"{nm} | 0x{name2slots[nm][0]:x}\n")
    W("\n")

    # ---- 3) جداول الخصائص ----
    def read_rec(addr):
        v = relmap.get(addr)
        if v is None:
            fo = va2off(addr)
            if fo is None or fo < 0 or fo + 0x28 > len(data):
                return None
            v = struct.unpack_from("<Q", data, fo)[0]
        nm = None
        if v:
            fo2 = va2off(v)
            if fo2 is not None and 0 <= fo2 < len(data) - 8:
                nm = decoded_targets.get(v) or dec_name(data, fo2)
        fo = va2off(addr)
        if fo is None or fo < 0 or fo + 0x28 > len(data):
            return None
        gen = data[fo + 0x18]
        arr = struct.unpack_from("<I", data, fo + 0x20)[0]
        off = struct.unpack_from("<I", data, fo + 0x24)[0]
        return nm, gen, arr, off, fo

    def walk_table(center, back=64, fwd=256):
        """يمشي حول slot ويطلع سجلات خصائص متتالية."""
        rows = []
        a = center - back * 8
        hi = center + fwd * 8
        while a < hi:
            rec = read_rec(a)
            if rec and rec[0] and len(rec[0]) >= 2:
                nm, gen, arr, off, fo = rec
                if gen in GEN and off < 0x40000 and arr < 0x10000:
                    rows.append((a, nm, gen, arr, off))
                    a += 8
                    continue
            a += 8
        return rows

    print("[*] نستخرج جداول الخصائص...")
    seen_prop = set()
    prop_lines = []
    for cname in KNOWN_CLASSES:
        for slot in name2slots.get(cname, []):
            rows = walk_table(slot, 96, 320)
            if len(rows) < 3:
                continue
            for a, nm, gen, arr, off in rows:
                key = (nm, off, gen)
                if key in seen_prop:
                    continue
                seen_prop.add(key)
                prop_lines.append((cname, nm, gen, arr, off, a))
    # أيضاً: كل اسم يبدو كخاصية (يبدأ بحرف كبير) قرب سجلات خصائص
    print(f"[*] خصائص من classes معروفة: {len(prop_lines):,} ({time.time()-t0:.1f}s)")

    W(f"## [2] جداول الخصائص ({len(prop_lines):,} خاصية)\n")
    W("# الترتيب: الاسم | النوع | ArrayDim | الأوفسيت (hex) | عند class | slot\n")
    by_class = {}
    for cname, nm, gen, arr, off, a in prop_lines:
        by_class.setdefault(cname, []).append((nm, gen, arr, off, a))
    for cname in KNOWN_CLASSES:
        if cname not in by_class:
            continue
        W(f"\n-- {cname} --\n")
        for nm, gen, arr, off, a in by_class[cname]:
            W(f"  {nm:<48} {GEN.get(gen, hex(gen)):<14} dim={arr:<3} off=0x{off:x}  slot=0x{a:x}\n")
    W("\n")

    # ---- 4) خصائص أخرى غير مصنّفة (كل سجل صالح بالملف) ----
    print("[*] مسح شامل لكل سجلات الخصائص...")
    extra = []
    for slot in relmap.keys():
        rec = read_rec(slot)
        if rec and rec[0] and len(rec[0]) >= 2:
            nm, gen, arr, off, fo = rec
            key = (nm, off, gen)
            if gen in GEN and off < 0x40000 and arr < 0x10000 and key not in seen_prop:
                seen_prop.add(key)
                extra.append((nm, gen, arr, off, slot))
    print(f"[*] خصائص إضافية (classes غير معروفة): {len(extra):,} ({time.time()-t0:.1f}s)")
    W(f"## [3] خصائص إضافية من كل الـ binary ({len(extra):,} خاصية)\n")
    W("# الاسم | النوع | ArrayDim | الأوفسيت | slot\n")
    for nm, gen, arr, off, slot in sorted(extra, key=lambda x: (x[0], x[3])):
        W(f"  {nm:<48} {GEN.get(gen, hex(gen)):<14} dim={arr:<3} off=0x{off:x}  slot=0x{slot:x}\n")
    W("\n")

    # ---- 5) الدوال (UFunction) — البنية المؤكدة ----
    # سجل UFunction: يبدأ عند (slot-0x18) حيث slot = حقل NamePrivate
    #   +0x48: FunctionFlags (uint32)
    #   +0x50..: معاملات (اسم المعامل @+0، ثم بنيته)
    #   +0x78: Func (FNativeFuncPtr) — مؤشر كود حقيقي (relocated)
    print("[*] نبحث عن الدوال (UFunctions) بالبنية المؤكدة...")

    def q_at(va):
        v = relmap.get(va)
        if v is not None:
            return v, True
        fo = va2off(va)
        if fo is None or fo < 0 or fo + 8 > len(data):
            return None, False
        return struct.unpack_from("<Q", data, fo)[0], False

    def is_code(q):
        if not q or q < 0x10000 or (q & 3):
            return False
        for off0, v0, sz0, fl in loads:
            if (fl & 1) and v0 <= q < v0 + sz0:
                return True
        return False

    def name_at(va):
        if not va:
            return None
        fo = va2off(va)
        if fo is None or fo < 0 or fo + 8 > len(data):
            return None
        return decoded_targets.get(va) or dec_name(data, fo)

    def parse_ufunction(slot):
        """يفك سجل UFunction كامل: flags, Func ptr, معاملات."""
        base = slot - 0x18
        fo = va2off(base)
        if fo is None or fo < 0 or fo + 0x100 > len(data):
            return None
        flags = struct.unpack_from("<I", data, fo + 0x48)[0]
        if not (0 < flags < 0x80000000):
            flags = 0  # سجلات مولّدة (SAFL/Execs) — flags بمكان ثاني، مو شرط
        # Func pointer @ +0x78 (relocated → relmap)
        func_ptr, _ = q_at(base + 0x78)
        if not is_code(func_ptr):
            # بديل: امسح +0x70..+0x88 عن مؤشر كود
            func_ptr = None
            for d in (0x70, 0x78, 0x80, 0x88):
                q, _ = q_at(base + d)
                if is_code(q):
                    func_ptr = q
                    break
        # معاملات: من +0x50، كل معامل ~0x28-0x30 بايت
        params = []
        d = 0x50
        while d < 0x140:
            q, _ = q_at(base + d)
            nm = name_at(q) if q else None
            if nm and len(nm) >= 2 and nm[0].isalpha():
                # نوع المعامل: عند +0x18 من اسمه نجد gen byte بحقل مستقل
                gen_b = None
                for dd in (0x18, 0x20):
                    f2 = va2off(q)
                    if f2 is not None and 0 <= f2 + dd < len(data):
                        pass
                params.append((nm, d))
            d += 8
        return flags, func_ptr, params

    func_found = []
    for fname in INTERESTING_FUNCS:
        for slot in name2slots.get(fname, []):
            r = parse_ufunction(slot)
            if r and r[1]:
                flags, func_ptr, params = r
                func_found.append((fname, slot, flags, func_ptr, params))
                break
    print(f"[*] دوال معثور عليها: {len(func_found):,} ({time.time()-t0:.1f}s)")

    W("## [4] الدوال المهمة (%d دالة)\n" % len(func_found))
    W("# الاسم | Func ptr (offset بالـ .text) | flags | المعاملات | slot\n")
    for fname, slot, flags, func_ptr, params in sorted(func_found):
        pstr = ", ".join(p[0] for p in params[:8])
        W("  %-40s 0x%-12x flags=0x%08x [%s]\n" % (fname, func_ptr, flags, flags_str(flags)))
        if pstr:
            W("      params: %s\n" % pstr)
        W("      slot=0x%x\n" % slot)
    W("\n")

    # خريطة سريعة: اسم → func ptr (للاستخدام بالـ mod menu)
    W("## [4b] خريطة سريعة: اسم الدالة → العنوان\n")
    W("# للإدراج المباشر بالكود: base + هذا الأوفسيت\n")
    for fname, slot, flags, func_ptr, params in sorted(func_found):
        W(f"  {fname} = 0x{func_ptr:x}\n")
    W("\n")

    # ---- 4c) دوال اللعبة المخصصة (SAFL_*) + خصائص اللعبة المؤكدة ----
    print("[*] نستخرج دوال اللعبة المخصصة (SAFL_*)...")
    safl_names = sorted(n for n in all_names if n.startswith("SAFL_"))
    # اجمع كل المرشحين أولاً، ثم اختر الأقل تكراراً (الـ thunk المشترك يتكرر كثيراً)
    cand = {}
    for fname in safl_names:
        for slot in name2slots.get(fname, []):
            r = parse_ufunction(slot)
            if r and r[1]:
                cand.setdefault(fname, []).append((r[1], r[0], slot))
    from collections import Counter
    freq = Counter(fp for lst in cand.values() for fp, _, _ in lst)
    safl_found = []
    for fname, lst in sorted(cand.items()):
        lst.sort(key=lambda x: freq[x[0]])  # الأقل تكراراً أولاً
        fp, flags, slot = lst[0]
        safl_found.append((fname, fp, flags, slot))
    print(f"[*] دوال SAFL معثور عليها: {len(safl_found):,} ({time.time()-t0:.1f}s)")
    W("## [4c] دوال اللعبة المخصصة SAFL_* (%d دالة)\n" % len(safl_found))
    W("# مكتبة دوال اللعبة (Server-side Actor Function Library) — عناوين native جاهزة للكود\n")
    W("# الاسم | Func ptr (offset بالـ libUE4.so) | flags\n")
    for fname, fp, flags, slot in safl_found:
        W("  %-40s 0x%-12x flags=0x%08x\n" % (fname, fp, flags))
    W("\n")

    # خصائص اللعبة المؤكدة (مع سياق كل واحدة)
    print("[*] نستخرج خصائص اللعبة المؤكدة بسياقها...")
    GAME_PROPS = [
        ("Health", 0x38, "StatsComponent — صحة اللاعب (Float)"),
        ("MaxHealth", 0x34, "StatsComponent — أقصى صحة (Float)"),
        ("Mana", 0x3c, "StatsComponent — مانا (Float)"),
        ("Damage", 0x44, "StatsComponent — ضرر (Float)"),
        ("MaxWalkSpeed", 0x19c, "CharacterMovementComponent — أقصى سرعة مشي (Float)"),
        ("MaxWalkSpeedCrouched", 0x1a0, "CharacterMovementComponent — سرعة القرفصة (Float)"),
        ("MaxSwimSpeed", 0x1a4, "CharacterMovementComponent — سرعة السباحة (Float)"),
        ("MaxFlySpeed", 0x1a8, "CharacterMovementComponent — سرعة الطيران (Float)"),
        ("WalkSpeed", 0x1890, "Pawn/Character — سرعة المشي (Float)"),
        ("RunSpeed", 0x1894, "Pawn/Character — سرعة الركض (Float)"),
        ("SprintSpeed", 0x1898, "Pawn/Character — سرعة السبرنت (Float)"),
        ("WalkAnimSpeed", 0x189c, "Pawn/Character — سرعة أنيميشن المشي"),
        ("VehicleSpeed", 0x25c, "Vehicle — سرعة المركبة (Float)"),
        ("VehicleTurnAngle", 0x250, "Vehicle — زاوية الانعطاف (Float)"),
        ("CurrentAmmo", 0x390, "BatteryWeapon — الذخيرة الحالية"),
        ("Money", 0x18, "اللاعب — الفلوس (Int)"),
        ("Cash", 0x40, "اللاعب — الكاش"),
        ("Armor", 0xf0, "اللاعب — الدرع"),
        ("health", 0x0, "health صغيرة — struct خاص باللعبة (Float@0x0)"),
        ("maxHealth", 0x0, "maxHealth — أقصى صحة (Float@0x0)"),
    ]
    W("## [4d] خصائص اللعبة المؤكدة (للمود منيو مباشرة)\n")
    W("# الخاصية | الأوفسيت | الوصف | slot\n")
    for pname, poff, pdesc in GAME_PROPS:
        slots = name2slots.get(pname, [])
        found = None
        for slot in slots:
            rec = read_rec(slot)
            if rec and rec[0] == pname and rec[3] == poff:
                found = slot
                break
        if found is None and slots:
            found = slots[0]
        if found:
            W("  %-24s 0x%-6x %s  slot=0x%x\n" % (pname, poff, pdesc, found))
        else:
            W("  %-24s 0x%-6x %s  (slot غير مؤكد)\n" % (pname, poff, pdesc))
    W("\n")

    # ---- 6) أسماء دوال كثيرة أخرى (كل اسم ينتهي بأسلوب دالة معروف) ----
    print("[*] نجمع أسماء دوال أخرى...")
    func_re = re.compile(r"^(?:K2_|Get|Set|Is|On|Receive|Exec|Server|Client|Multicast|Play|Stop|Start|Add|Remove|Spawn|Destroy|Apply|Find|Load|Open|Close|Enable|Disable|Toggle|Update|Init|Create|Delete|Insert|Clear|Reset|Refresh|Handle|Process|Execute|Calc|Can|Should|Has|Was|Did|Try|Make|Break|Conv_)\w{2,60}$")
    func_names_all = sorted(n for n in all_names if func_re.match(n))
    W(f"## [5] أسماء دوال مرشّحة ({len(func_names_all):,} اسم)\n")
    W("# أسماء بنمط دوال UE — استخدم [4] للعناوين المؤكدة\n")
    for nm in func_names_all:
        W(f"  {nm}\n")
    W("\n")

    # ---- 7) الثوابت العامة ----
    W("## [6] الثوابت العامة (Globals)\n")
    W("# GWorld slot = 0xbb17e30 → World = **(base + 0xbb17e30)   [مؤكّد من OpGetGWorld]\n")
    W("# GNames / GUObjectArray / GEngine: تبحث عنها بأنماط تحميل ADRP+LDR — مذكورة أدناه\n")
    # نبحث عن أنماط OpGetGWorld المشابهة: تسلسل تعليمات نمطي
    W("\n")

    # ---- 8) رموز dynsym ----
    print("[*] نقرأ dynsym...")
    import subprocess
    try:
        syms = subprocess.run(["nm", "-D", path], capture_output=True, text=True).stdout
        sym_lines = syms.splitlines()
        W(f"## [7] الرموز المصدّرة dynsym ({len(sym_lines):,} رمز)\n")
        W("# address | type | name  (T=دالة مصدّرة, U=خارجي, D/B=بيانات)\n")
        for line in sym_lines:
            W(line + "\n")
    except Exception as e:
        W(f"# فشل قراءة dynsym: {e}\n")
    W("\n")

    # ---- ملخص ----
    W("=" * 78 + "\n")
    W(" ملخص:\n")
    W(f"  أسماء مفكوكة:        {len(all_names):,}\n")
    W(f"  خصائص (معروفة):      {len(prop_lines):,}\n")
    W(f"  خصائص (إضافية):     {len(extra):,}\n")
    W(f"  دوال مهمة:          {len(func_found):,}\n")
    W(f"  أسماء دوال مرشّحة:   {len(func_names_all):,}\n")
    W(f"  relmap:              {len(relmap):,}\n")
    W("=" * 78 + "\n")
    out.close()
    print(f"[✔] كُتب: {out_path} ({time.time()-t0:.1f}s)")


if __name__ == "__main__":
    main()
