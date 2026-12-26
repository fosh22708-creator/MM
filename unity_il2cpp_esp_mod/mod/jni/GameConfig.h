#pragma once
// =====================================================================
// GameConfig.h - إعدادات اللعبة الحقيقية من تحليل dump.cs (48MB)
// اللعبة: Unity IL2CPP + Morpeh ECS (Scellecs.Morpeh) - RP أونلاين
// اللاعبون = Peds (كيانات ECS) تنعرض عبر PedViewProvider (MonoBehaviour)
// =====================================================================

// --- العرض المرئي للاعب (MonoBehaviour على بريفاب الشخصية) ---
// dev.Scripts.ECS.Morpeh.Features.PedViewFeature.Providers.PedViewProvider
//   private PedView serializedData;   // 0x28 (struct PedView inline)
//   private Stash<PedView> stash;     // 0x1C0
// PedView (struct): root Transform @0x18, headBone @0xC8, actor @0x10 ...
// EntityProvider (base): cachedEntity (Entity=long) @0x20
#define PED_PROVIDER_NAMESPACE "dev.Scripts.ECS.Morpeh.Features.PedViewFeature.Providers"
#define PED_PROVIDER_CLASS     "PedViewProvider"
#define PEDVIEW_STRUCT_CLASS   "PedView"
#define FIELD_SERIALIZED_DATA  "serializedData"
#define FIELD_ROOT_TRANSFORM   "root"
#define FIELD_HEAD_BONE        "headBone"
#define FIELD_CACHED_ENTITY    "cachedEntity"
// قيم احتياطية من الـdump إن فشل الحل بالاسم وقت التشغيل
#define PEDVIEW_ROOT_OFFSET_FALLBACK   0x18
#define PEDVIEW_HEAD_OFFSET_FALLBACK   0xC8

// --- Morpeh World ---
#define MORPEH_WORLD_NAMESPACE "Scellecs.Morpeh"
#define MORPEH_WORLD_CLASS     "World"

// --- مكونات ECS (كل وحدة لها GetStash(World) static) ---
// Health { int value } - ElementsFeature
#define HEALTH_NAMESPACE "dev.Scripts.ECS.Morpeh.Features.ElementsFeature.Components"
#define HEALTH_CLASS     "Health"
#define HEALTH_MAX_DEFAULT 100

// Armor { int value } - اختياري للعرض
#define ARMOR_CLASS "Armor"

// DigitalId { uint value } - آيدي اللاعب على الشبكة (بديل الاسم)
#define DIGITALID_NAMESPACE "dev.Scripts.ECS.Morpeh.Features.PlayersFeature.Components"
#define DIGITALID_CLASS     "DigitalId"

// PedNPC (Tag) - وجوده يعني NPC مو لاعب حقيقي
#define PEDNPC_NAMESPACE "dev.Scripts.ECS.Morpeh.Features.PedsFeature.Components"
#define PEDNPC_CLASS     "PedNPC"

// PedViewLocal - وجوده يعني اللاعب المحلي (أنت)
#define PEDVIEWLOCAL_NAMESPACE "dev.Scripts.ECS.Morpeh.Features.PedViewFeature.Components"
#define PEDVIEWLOCAL_CLASS     "PedViewLocal"

// PedViewDead - ميت/فاقد وعي
#define PEDVIEWDEAD_CLASS "PedViewDead"   // نفس namespace الـ PedViewLocal

// LocalPlayer (احتياطي ثاني لتحديد المحلي)
#define LOCALPLAYER_CLASS "LocalPlayer"   // namespace الـ DigitalId
