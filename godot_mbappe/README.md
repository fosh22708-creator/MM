# ⚽ Mbappe Runner PES v5 — Godot 4.8 Project

مشروع Godot 4 احترافي: موديل مبابي (eFootball) يركض بحرية في ملعب نهاري 🏟️
- كاميرا شخص ثالث (تتبع + سحب بالإصبع للدوران + زر تقريب)
- تحكم بالجوال: **جوستيك يسار** + زرّي **SPRINT** و **CAM** يمين
- حركة Run حقيقية من الموديل (15 مفتاح @30fps — دورة ركض كاملة)
- واجهة/كود بالإنجليزي

---

## 📱 طريقة التشغيل على الجوال (موصى به):

### أ) عبر تطبيق Godot على الأندرويد (الأسهل):
1. نزّل تطبيق **Godot Engine** من Google Play (مجاني).
2. انسخ مجلد `godot_mbappe` كامل إلى جوالك.
3. افتح Godot → **Import** → اختر ملف `project.godot` داخل المجلد.
4. اضغط ▶ Run — اللعبة تشتغل مباشرة!
5. **للتصدير كتطبيق APK**: في Godot: Project → Export → Android (يطلب تثبيت قوالب التصدير مرة واحدة من داخل Godot: Editor → Manage Export Templates → Download).

### ب) على الحاسوب:
1. نزّل Godot 4.8+ من godotengine.org (مجاني).
2. افتح المشروع (Import → project.godot) واضغط ▶.
3. على الحاسوب: WASD/الأسهم للحركة، Shift للجري، اسحب بالماوس (يسار) لدوران الكاميرا، زر C للتقريب.

---

## 🎮 التحكم (مثل PES):
| الإجراء | الطريقة |
|---|---|
| الحركة | 🕹️ **الجوستيك الثابت** أسفل يسار الشاشة |
| السرعة | **تناسب قوة الدفع** — خفيف = مشي، أقصى = سبرنت كامل |
| الكاميرا | **تتبع تلقائي** من خلف اللاعب (بدون أزرار) |

> الواجهة بدون أي أزرار — جوستيك فقط ✅

## 📁 بنية المشروع:
```
godot_mbappe/
├── project.godot          ← افتح هذا الملف
├── scenes/main.tscn       ← المشهد الرئيسي (ملعب + لاعب + كاميرا + واجهة)
├── scripts/
│   ├── game.gd            ← الإقلاع + اختبار
│   ├── player.gd          ← تحكم اللاعب + حركة Run
│   ├── camera_rig.gd      ← كاميرا شخص ثالث
│   └── touch_ui.gd        ← الجوستيك والأزرار
└── models/
    └── player_110718_mbappe.glb  ← موديل مبابي + حركة Run
```

## ⚙️ الملاحظات:
- محرك **Godot 4.8+** (المشروع مُختبر على 4.8).
- أول فتح يستورد الموديل تلقائياً (ثوانٍ معدودة).
- الأداء مضبوط للجوال: Mobile renderer + ضغط ETC2/ASTC + ظلال محدودة المدى.
- اللاعب يقف بحركة ركض بطيئة خفيفة عند الوقوف (الموديل لا يحتوي Idle — هذي مقصودة لتبدو طبيعية).

---
صُنع بواسطة Arena Agent — استمتع! ⚽

## 🤖 AI Link (Live Editing — NO Colab!)
The project includes the **AI Link** plugin (`addons/ai_link/`). When the
project is open in the Godot editor, the agent can push commands straight
to this project through GitHub (no Colab, no tokens):
- A small **AI Link** dock shows status (left side).
- **Snapshot** saves a screenshot (`ai_snap.png`) to Pictures/Downloads —
  send it back in the chat so the agent can SEE and refine.
- Commands apply automatically within seconds ("Apply now" forces it).

## 🏟️ Real Stadium (v18)
The project now includes `models/stadium_029_day.glb` — a full day stadium
at REAL scale (105x68 m pitch, stands, sky dome, goals, flags). The player
spawns at the centre spot. The stadium model is used AS-IS (no scaling).
