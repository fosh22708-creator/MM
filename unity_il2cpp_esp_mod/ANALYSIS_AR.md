# تحليل dump.cs — نتائج حقيقية من الملف (48MB / 1,468,252 سطر / 41,196 نوع)

## طبيعة اللعبة
- Unity IL2CPP + URP + Addressables + Animancer + FMOD + Morpeh ECS (`Scellecs.Morpeh.dll`)
- لعبة RP أونلاين (Peds + مركبات + وظائف + كلانات + عقارات + Mob...): **مو FPS كلاسيكي**
- كود اللعبة كله تحت namespace: `dev.Scripts.*`
- لهذا المحلّل العام (`scripts/parse_dump.py`) يطلع نتيجة غلط هنا — هذا الملف هو المرجع الصح.

## أين يعيش اللاعب؟ (الطريق الصحيح للـ ESP)
اللاعب = كيان ECS (`Ped`/`Player` structs فاضية كعلامات) + عرضه المرئي MonoBehaviour:

| العنصر | التفصيل | المصدر |
|---|---|---|
| `PedViewProvider : EntityProvider` | MonoBehaviour على بريفاب الشخصية — **هذا نجمعه** بـ FindObjectsOfType | `…PedViewFeature.Providers`، TypeDef 10128 |
| `serializedData` (PedView struct) @ `0x28` | داخلها: `root` Transform @+0x18، `headBone` @+0xC8، `actor` @+0x10، `hips/chest`… | TypeDef 10692 |
| `cachedEntity` @ `0x20` | Entity (long مضغوط: worldId+gen+id+gen) معرّف بـ `EntityProvider` الأب | `Scellecs.Morpeh.EntityProvider` TypeDef 37726 |
| `stash` (Stash\<PedView\>) @ `0x1C0` | احتياطي لاستخراج الـ World | PedViewProvider fields |

## بيانات ECS (نقراها بـ Stash + World.Default)
كل مكوّن struct له `public static Stash<T> GetStash(World)`:

| المكون | الـ Namespace | الحقول | الاستخدام |
|---|---|---|---|
| `World.get_Default()` static | `Scellecs.Morpeh.World` | RVA 0x46CA720 | الحصول على العالم |
| `Stash<T>.Has(Entity)` / `GetBoxed(Entity, out bool)` | `Scellecs.Morpeh` | — | فحص/قراءة أي مكوّن |
| `Health { int value @0x0 }` | `…ElementsFeature.Components` | 0x0 | الدم (الحد الأقصى افتراضي 100 — تأكد بالتجربة) |
| `Armor { int value }` | نفسها | 0x0 | الدرع |
| `DigitalId { uint value @0x0 }` | `…PlayersFeature.Components` | 0x0 | آيدي اللاعب الشبكي (بديل الاسم) |
| `PedNPC` (Tag → TagStash) | `…PedsFeature.Components` | — | NPC مو لاعب حقيقي |
| `PedViewLocal` (Stash) | `…PedViewFeature.Components` | — | أنت (اللاعب المحلي) |
| `LocalPlayer` (Stash) | `…PlayersFeature.Components` | — | احتياطي لتحديد المحلي |
| `PedViewDead` (Stash) | `…PedViewFeature.Components` | — | ميت/فاقد وعي |
| `Position { Vector3 value }` | `…UnityViewFeature.Components` | 0x0 | موجود لكن الـ Transform أسهل |

## ملاحظات مهمة
- **الاسم النصي** ما وُجد له مكوّن ECS واضح (بحثنا بـ Nickname/Login في كل الـ dev.Scripts) —
  فالـ ESP يعرض `ID:<DigitalId>` بدل الاسم.
- Hash الصحة: نستخدم `GetBoxed` (يرجع struct مُعلّب) ثم `il2cpp_value_unbox` — آمن من استدعاء الـ `ref` المباشر.
- الـ Entity يُمرَّر كما هو (8 بايت من cachedEntity) للـ Has/GetBoxed — ما نحتاج نفكّ الـ Id أصلاً.
- إن فشل `World.Default` (عالم غير افتراضي) الرجوع التلقائي: `provider.stash.world`.

## ما لم نتحقق منه بعد (يحتاج جهازك)
1. الحد الأقصى للصحة فعلاً 100؟ (جرّب وعدّل `maxHealth` بالقائمة/الكود)
2. هل فيه anti-cheat يفحص توقيع APK أو وجود ملفات زائدة؟ (`il2cpp` integrity)
3. اسم الحزمة (package) ونشاط الإطلاق الفعلي — من الـ APK الأصلي.
