#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
parse_dump.py - محلّل dump.cs (Il2CppDumper) لألعاب Unity IL2CPP

يقرأ dump.cs ويطلع:
  1) output/report.md        - تقرير مرتب: أفضل مرشحين لكلاس اللاعب/العدو
  2) output/game_config.json - إعدادات جاهزة للصق في GameConfig.h
  3) output/GameConfig.h     - ملف C++ جاهز (يحل الكلاس بالاسم وقت التشغيل
                               عبر il2cpp API، فلا نحتاج script.json / RVA)

Usage:
  python3 parse_dump.py [dump.cs] [--out output_dir]
مثال:
  python3 scripts/parse_dump.py input/dump.cs
"""
import argparse
import json
import os
import re
import sys

# ---------------------------------------------------------------- keywords
def norm(name: str) -> str:
    """health / _health / m_Health / <Health>k__BackingField -> health"""
    n = name.strip()
    m = re.match(r"<([^>]+)>.*", n)
    if m:
        n = m.group(1)
    n = n.lstrip("_")
    if n.startswith("m_"):
        n = n[2:]
    return n.lower()

HEALTH = {"health", "hp", "curhp", "currenthp", "curhealth", "currenthealth",
          "hitpoints", "hpvalue", "life", "lifepoints", "vitality", "blood"}
MAXHEALTH = {"maxhealth", "maxhp", "maximumhealth", "maxlife", "fullhp", "initialhp"}
NAME_F = {"playername", "nickname", "nick", "username", "charname", "charactername",
          "displayname", "playernameid", "name", "character_name"}
TEAM_F = {"teamid", "team", "teamindex", "teamnumber", "fraction", "side", "faction", "team_id"}
DEAD_F = {"isdead", "dead", "isalive", "alive", "isdeadplayer"}
LOCAL_F = {"islocalplayer", "islocal", "ismine", "isowned", "isowner", "localplayer",
           "ismainplayer", "isplayerowned", "ownplayer", "islocalactor"}
CLASS_GOOD = {
    "player": 30, "playercontroller": 28, "character": 28, "actor": 25, "pawn": 25,
    "enemy": 22, "soldier": 22, "avatar": 20, "fighter": 18, "hero": 18, "bot": 18,
    "playermovement": 12, "charactercontroller": 12, "humanoid": 15, "unit": 15,
    "combatant": 20, "entity": 8, "mob": 12, "npc": 12,
}
CLASS_BAD = ["ui", "menu", "manager", "weapon", "gun", "bullet", "projectile", "item",
             "inventory", "shop", "audio", "sound", "camera", "settings", "config",
             "spawner", "spawnpoint", "animation", "animator", "networkmanager",
             "gamemanager", "matchmaking", "leaderboard", "store", "vehiclecontroller",
             "parameters", "spawnnpc", "datagram", "message", "model"]


# ---------------------------------------------------------------- parsing
NS_RE = re.compile(r"//\s*Namespace:\s*(.*)")
TYPE_RE = re.compile(
    r"^\s*(?:public|private|internal|protected)?\s*"
    r"(?:sealed\s+|abstract\s+|static\s+|partial\s+)*"
    r"(class|struct|interface|enum)\s+([A-Za-z_][\w]*)"
    r"(?:\s*<[^>]*>)?\s*(?::\s*([^\{;/]+))?"
)
FIELD_RE = re.compile(
    r"^\s*(?:public|private|protected|internal)?\s*(?:static\s+)?(?:const\s+)?"
    r"([\w<>\[\]\.,\?]+)\s+(<[^>]+>[\w]*|[A-Za-z_][\w]*)\s*(?:=[^;]*)?;\s*(?://\s*(0x[0-9A-Fa-f]+))?"
)
METHOD_RE = re.compile(
    r"^\s*(?:public|private|protected|internal)?\s*(?:static\s+|virtual\s+|override\s+|abstract\s+|sealed\s+)*"
    r"[\w<>\[\]\.,\?]+\s+([A-Za-z_][\w]*)\s*\("
)
RVA_RE = re.compile(r"//\s*RVA:\s*(0x[0-9A-Fa-f]+)")


def strip_comments_and_strings(line: str) -> str:
    line = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
    line = re.sub(r"//.*", "", line)
    return line


def parse_dump(path: str):
    types = []
    namespace = ""
    stack = []          # each: {"info": dict, "body_depth": int|None}
    depth = 0
    pending_rva = None

    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    for raw in lines:
        line = raw.rstrip("\n")
        stripped = line.strip()

        m_ns = NS_RE.search(line)
        if m_ns:
            namespace = m_ns.group(1).strip()
            continue
        m_rva = RVA_RE.search(line)
        if m_rva:
            pending_rva = m_rva.group(1)
            continue
        if stripped.startswith("//"):
            continue

        m_type = TYPE_RE.match(line)
        if m_type and "(" not in stripped.split("{")[0]:
            info = {
                "kind": m_type.group(1),
                "name": m_type.group(2),
                "namespace": namespace,
                "base": (m_type.group(3) or "").strip().rstrip(",")
                        .split(",")[0].strip() if m_type.group(3) else "",
                "fields": [],
                "methods": [],
            }
            types.append(info)
            stack.append({"info": info, "body_depth": None, "pending": True})
        elif stack and stack[-1]["body_depth"] == depth and depth > 0:
            # directly inside the innermost type body
            top = stack[-1]["info"]
            if "(" in line and ";" not in line.split("(")[0]:
                m_m = METHOD_RE.match(line)
                if m_m and m_m.group(1) not in ("if", "while", "for", "switch", "return"):
                    top["methods"].append({"name": m_m.group(1), "rva": pending_rva})
                    pending_rva = None
            elif ";" in line:
                m_f = FIELD_RE.match(line)
                if m_f and "(" not in line:
                    off = m_f.group(3)
                    top["fields"].append({
                        "type": m_f.group(1),
                        "name": m_f.group(2),
                        "norm": norm(m_f.group(2)),
                        "offset": off,
                        "offset_int": int(off, 16) if off else None,
                    })
                    pending_rva = None
            elif stripped:
                pending_rva = None

        code = strip_comments_and_strings(line)
        for ch in code:
            if ch == "{":
                depth += 1
                if stack and stack[-1].get("pending"):
                    stack[-1]["body_depth"] = depth
                    stack[-1]["pending"] = False
            elif ch == "}":
                depth -= 1
                while stack and stack[-1]["body_depth"] is not None and depth < stack[-1]["body_depth"]:
                    stack.pop()
    return types


# ---------------------------------------------------------------- scoring
def find_field(t, names):
    for f in t["fields"]:
        if f["norm"] in names:
            return f
    return None


def score_type(t):
    lname = t["name"].lower()
    score, reasons = 0, []

    if lname in CLASS_GOOD:
        s = CLASS_GOOD[lname]
        score += s; reasons.append(f"اسم الكلاس يطابق كلمة لاعب (+{s})")
    else:
        for k, s in CLASS_GOOD.items():
            if k in lname:
                score += s // 2; reasons.append(f"الاسم يحتوي '{k}' (+{s//2})"); break

    checks = [
        (HEALTH, "حقل دم/Health", 35),
        (MAXHEALTH, "حقل MaxHealth", 15),
        (NAME_F, "حقل اسم لاعب", 15),
        (TEAM_F, "حقل فريق/Team", 12),
        (DEAD_F, "حقل ميت/Alive", 10),
        (LOCAL_F, "حقل اللاعب المحلي", 12),
    ]
    for names, label, pts in checks:
        f = find_field(t, names)
        if f:
            score += pts; reasons.append(f"{label}: {f['name']} ({f['type']}) +{pts}")

    for f in t["fields"]:
        if f["type"] in ("Transform", "UnityEngine.Transform") or f["norm"] in (
                "transform", "roottransform", "charactertransform", "avatartransform", "bodytransform"):
            score += 10; reasons.append(f"يحمل Transform: {f['name']} +10"); break

    if re.search(r"Vector3\s+(position|pos|location|spawnposition)", " ".join(
            f"{f['type']} {f['name']}" for f in t["fields"])):
        score += 8; reasons.append("يحمل Vector3 موقع +8")

    base = t["base"].lower()
    if any(b in base for b in ("monobehaviour", "networkbehaviour", "photonbehaviour", "player")):
        score += 10; reasons.append(f"ويرث من {t['base']} +10")

    mnames = " ".join(m["name"].lower() for m in t["methods"])
    for kw, pts in (("takedamage", 10), ("die", 8), ("onhealthchanged", 10),
                    ("healthchanged", 10), ("respawn", 6), ("get_health", 6)):
        if kw in mnames:
            score += pts; reasons.append(f"دالة '{kw}' +{pts}")

    for bad in CLASS_BAD:
        if bad in lname and "player" not in lname and "character" not in lname:
            score -= 30; reasons.append(f"اسم يوحي UI/Manager/Weapon ('{bad}') -30"); break
    return score, reasons


def main():
    ap = argparse.ArgumentParser(description="Il2CppDumper dump.cs ESP analyzer")
    ap.add_argument("dump", nargs="?", default=os.path.join("input", "dump.cs"))
    ap.add_argument("--out", default="output")
    args = ap.parse_args()

    if not os.path.isfile(args.dump):
        print(f"[!] ما لكيت الملف: {args.dump}")
        print("    حط dump.cs في input/ أو مرر المسار: python3 parse_dump.py path/to/dump.cs")
        sys.exit(1)

    os.makedirs(args.out, exist_ok=True)
    types = parse_dump(args.dump)
    scored = []
    for t in types:
        if t["kind"] != "class":
            continue
        s, reasons = score_type(t)
        t["score"] = s; t["reasons"] = reasons
        scored.append(t)
    scored.sort(key=lambda x: -x["score"])

    best = scored[0] if scored else None

    # managers: static fields that hold List/Dictionary of a candidate class
    managers = []
    cand_names = {t["name"] for t in scored[:30]}
    for t in types:
        for f in t["fields"]:
            if any(c in f["type"] for c in cand_names) and (
                    "List<" in f["type"] or "Dictionary<" in f["type"] or f["type"].endswith("[]")):
                managers.append((t, f))

    # ---------------- report.md
    rp = os.path.join(args.out, "report.md")
    with open(rp, "w", encoding="utf-8") as out:
        out.write("# تقرير تحليل dump.cs - مرشحون ESP\n\n")
        out.write(f"- عدد الأنواع المقروءة: {len(types)}\n\n")
        out.write("## أفضل 30 مرشح (كلاس لاعب/عدو محتمل)\n")
        for i, t in enumerate(scored[:30], 1):
            out.write(f"\n### {i}. `{t['namespace']}.{t['name']}` - درجة {t['score']}\n")
            out.write(f"- يرث من: `{t['base'] or '-'}`\n- أسباب: {'; '.join(t['reasons']) or '-'}\n")
            out.write("\n| الحقل | النوع | Offset |\n|---|---|---|\n")
            for f in t["fields"]:
                out.write(f"| `{f['name']}` | `{f['type']}` | `{f['offset'] or '-'}` |\n")
        out.write("\n## مديري قوائم اللاعبين (مصدر بديل للتجميع)\n")
        if managers:
            for t, f in managers:
                out.write(f"- `{t['namespace']}.{t['name']}.{f['name']}` : `{f['type']}` (Offset {f['offset']})\n")
        else:
            out.write("- ما لكينا قوائم واضحة - بنجمع اللاعبين عبر FindObjectsOfType.\n")

    if not best:
        print("[!] ما لكينا أي كلاس. تأكد أن الملف dump.cs صحيح من Il2CppDumper.")
        sys.exit(1)

    def pick(names):
        f = find_field(best, names)
        return f["name"] if f else ""

    def pick_type(names):
        f = find_field(best, names)
        return f["type"] if f else ""

    cfg = {
        "player_class": best["name"],
        "player_namespace": best["namespace"],
        "base_class": best["base"],
        "score": best["score"],
        "fields": {
            "health": pick(HEALTH), "health_type": pick_type(HEALTH),
            "max_health": pick(MAXHEALTH),
            "player_name": pick(NAME_F),
            "team": pick(TEAM_F),
            "is_dead": pick(DEAD_F),
            "is_local": pick(LOCAL_F),
        },
        "field_offsets_hex": {f["name"]: f["offset"] for f in best["fields"] if f["offset"]},
        "managers": [{"class": f"{t['namespace']}.{t['name']}", "field": f["name"],
                      "type": f["type"]} for t, f in managers[:10]],
        "_note": "تحقق يدوياً من report.md قبل اعتماد أي حقل. "
                 "GameConfig.h يستخدم أسماء الحقول (il2cpp_field_get_offset وقت التشغيل) لا الأوفسيتات الثابتة.",
    }
    with open(os.path.join(args.out, "game_config.json"), "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)

    # ---------------- GameConfig.h
    def cpp_str(s):
        return '"' + (s or "").replace("\\", "\\\\").replace('"', '\\"') + '"'

    h = (f"// تولّد تلقائياً من parse_dump.py - تحقق من report.md\n"
         f"#pragma once\n\n"
         f"#define GAME_PLAYER_NAMESPACE {cpp_str(cfg['player_namespace'])}\n"
         f"#define GAME_PLAYER_CLASS     {cpp_str(cfg['player_class'])}\n"
         f'#define FIELD_HEALTH      {cpp_str(cfg["fields"]["health"])}\n'
         f'#define FIELD_MAX_HEALTH  {cpp_str(cfg["fields"]["max_health"])}\n'
         f'#define FIELD_PLAYER_NAME {cpp_str(cfg["fields"]["player_name"])}\n'
         f'#define FIELD_TEAM        {cpp_str(cfg["fields"]["team"])}\n'
         f'#define FIELD_IS_DEAD     {cpp_str(cfg["fields"]["is_dead"])}\n'
         f'#define FIELD_IS_LOCAL    {cpp_str(cfg["fields"]["is_local"])}\n')
    with open(os.path.join(args.out, "GameConfig.h"), "w", encoding="utf-8") as fh:
        fh.write(h)

    print(f"[+] الأنواع: {len(types)} | أفضل مرشح: {best['namespace']}.{best['name']} (درجة {best['score']})")
    print(f"[+] كتب: {rp}")
    print(f"[+] كتب: {os.path.join(args.out, 'game_config.json')}")
    print(f"[+] كتب: {os.path.join(args.out, 'GameConfig.h')}  <- الصقه فوق mod/jni/GameConfig.h")
    print("\n--- أسباب الترشيح ---")
    for r in best["reasons"]:
        print("  -", r)


if __name__ == "__main__":
    main()
