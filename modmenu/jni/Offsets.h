#pragma once
#include <cstdint>

// =====================================================================
//  الأوفسيتات — مستخرجة فعلياً من libUE4.so الحقيقية (196MB) بـ
//  dump_everything.py: جداول خصائص UE + فك تشفير الأسماء (XOR 0x5C)
//  + بنية سجلات UFunction المؤكدة (Func ptr @ سجل+0x78).
//  كل القيم أدناه "مؤكّدة" = مقروءة من جدول الخصائص بالكامل.
//  أي تحديث للعبة يغيّر الأوفسيتات — أعد الاستخراج وقتها.
// =====================================================================
namespace Offsets {

// ---- GWorld: دالة OpGetGWorld = ldr x9,[base+GWorld]; ldr x9,[x9]
//    أي: World = **(uintptr_t**)(base + GWorld)
inline uintptr_t GWorld           = 0xbb17e30;
inline uintptr_t GNames           = 0x0; // غير مطلوب حالياً

// ---- UWorld (جدول خصائص مؤكّد) ----
inline uintptr_t World_PersistentLevel    = 0x30;  // مؤكّد
inline uintptr_t World_GameState          = 0x120; // مؤكّد AGameStateBase*
inline uintptr_t World_OwningGameInstance = 0x180; // مؤكّد
inline uintptr_t World_Levels             = 0x138; // مؤكّد TArray<ULevel*>

// ---- UGameInstance ----
inline uintptr_t GI_LocalPlayers = 0x38; // مؤكّد TArray<ULocalPlayer*>

// ---- AController / APlayerController (جدول واحد متصل — مؤكّد) ----
inline uintptr_t PC_PlayerState         = 0x238; // مؤكّد
inline uintptr_t PC_Pawn                = 0x260; // مؤكّد
inline uintptr_t PC_ControlRotation     = 0x298; // مؤكّد
inline uintptr_t PC_AcknowledgedPawn    = 0x2b0; // مؤكّد — البيدق المحلي
inline uintptr_t PC_MyHUD               = 0x2c0; // مؤكّد
inline uintptr_t PC_PlayerCameraManager = 0x2c8; // مؤكّد

// ---- مرشّحات موقع الـ PlayerController (تُختبر مع فحص صحّة الكاميرا) ----
inline uintptr_t GS_PlayerController_Cand = 0x3d0; // cluster على GameState
inline uintptr_t PS_PlayerController_Cand = 0x30;  // cluster على PlayerState

// ---- APlayerCameraManager (جدول كامل مؤكّد) ----
inline uintptr_t PCM_CameraCache            = 0x2a0;  // مؤكّد
inline uintptr_t PCM_LastFrameCameraCache   = 0x8d0;  // مؤكّد
inline uintptr_t PCM_ViewTarget             = 0xf00;  // مؤكّد
inline uintptr_t PCM_CameraCachePrivate     = 0x1bb0; // مؤكّد — نستعمله للكاميرا
inline uintptr_t PCM_LastFrameCachePrivate  = 0x21e0; // مؤكّد

// ---- FCameraCacheEntry ← FMinimalViewInfo (POV) ----
//  التخطيط يُكتشف تلقائياً وقت التشغيل (ESP.cpp يجرب القيم المرشّحة)
inline uintptr_t CacheEntry_POV = 0x8;  // {float Timestamp; POV@8}
inline uintptr_t POV_Location   = 0x00; // FVector (12 بايت — float)
inline uintptr_t POV_Rotation   = 0x0C; // FRotator — يُجرب 0x0C/0x18
inline uintptr_t POV_FOV        = 0x18; // float بعد Rotation — يُجرب 0x18/0x30

// ---- AGameStateBase ----
inline uintptr_t GS_PlayerArray       = 0x248; // مؤكّد TArray<APlayerState*>
inline uintptr_t GS_GameModeClass     = 0x230; // مؤكّد
inline uintptr_t GS_SpectatorClass    = 0x240; // مؤكّد

// ---- APlayerState ----
inline uintptr_t PS_PawnPrivate       = 0x290; // مؤكّد APawn*
inline uintptr_t PS_PlayerNamePrivate = 0x308; // مؤكّد FString
inline uintptr_t PS_UniqueId          = 0x260; // مؤكّد
inline uintptr_t PS_PlayerId          = 0x234; // مؤكّد int32

// ---- AActor / USceneComponent ----
inline uintptr_t Actor_RootComponent        = 0x140; // مؤكّد
inline uintptr_t Actor_Instigator           = 0x128; // مؤكّد
inline uintptr_t SceneComp_RelativeLocation = 0x124; // مؤكّد FVector(12B)
inline uintptr_t SceneComp_RelativeRotation = 0x130; // مؤكّد FRotator(12B)

// ==== خصائص اللعبة المؤكدة (من الاستخراج الشامل) ====

// ==== سلاسل الوصول المؤكدة ====

// ---- ACharacter: الوصول لـ CharacterMovementComponent — مؤكّد ----
inline uintptr_t Char_CharacterMovement = 0x298; // Object — داخل ACharacter

// ---- StatsComponent (صحة/ضرر اللاعب) — مؤكّد من جدول الخصائص ----
inline uintptr_t Stats_MaxHealth    = 0x34;  // Float — أقصى صحة
inline uintptr_t Stats_Health       = 0x38;  // Float — الصحة الحالية
inline uintptr_t Stats_Mana         = 0x3c;  // Float — مانا
inline uintptr_t Stats_Damage       = 0x44;  // Float — الضرر
inline uintptr_t Stats_SpellDamage  = 0x48;  // Float
inline uintptr_t Stats_PhysDamage   = 0x4c;  // Float
inline uintptr_t Stats_CritChance   = 0x50;  // Float
inline uintptr_t Stats_CritMulti    = 0x54;  // Float
inline uintptr_t Stats_ArmorReduction = 0x58; // Float

// ---- HealthComponent داخل Pawn — مرشّحات (تُجرّب وقت التشغيل) ----
inline uintptr_t Pawn_HealthComponent_Cand1 = 0xa0;   // الأرجح
inline uintptr_t Pawn_HealthComponent_Cand2 = 0xde8;
inline uintptr_t Pawn_HealthComponent_Cand3 = 0x3410;

// ---- CharacterMovementComponent — مؤكّد (جدول UE قياسي) ----
inline uintptr_t CMC_MaxWalkSpeed         = 0x19c; // Float
inline uintptr_t CMC_MaxWalkSpeedCrouched = 0x1a0; // Float
inline uintptr_t CMC_MaxSwimSpeed         = 0x1a4; // Float
inline uintptr_t CMC_MaxFlySpeed          = 0x1a8; // Float

// ---- Pawn/Character (سرعات اللعبة) — مؤكّد ----
inline uintptr_t Char_WalkSpeed      = 0x1890; // Float
inline uintptr_t Char_RunSpeed       = 0x1894; // Float
inline uintptr_t Char_SprintSpeed    = 0x1898; // Float
inline uintptr_t Char_WalkAnimSpeed  = 0x189c; // Float

// ---- Vehicle — مؤكّد ----
inline uintptr_t Veh_TurnAngle   = 0x250; // Float
inline uintptr_t Veh_Speed       = 0x25c; // Float — سرعة المركبة

// ---- BatteryWeapon (سلاح) — مؤكّد ----
inline uintptr_t Wep_CurrentAmmo  = 0x390; // Struct — الذخيرة الحالية

// ---- اللاعب (اقتصاد) — مؤكّد ----
inline uintptr_t Plr_Money = 0x18; // Int
inline uintptr_t Plr_Cash  = 0x40; // Struct
inline uintptr_t Plr_Armor = 0xf0; // Struct

// ==== دوال اللعبة المخصصة SAFL_* — عناوين native جاهزة (مؤكّدة) ====
//  النداء: ((fn_t)(base + SAFL_xxx))(args...) — تواقيع UE القياسية
inline uintptr_t SAFL_Health_SetInvulnerable = 0x6b4d170; // God Mode مباشرة!
inline uintptr_t SAFL_Health_IsAlive         = 0x6b48ef8;
inline uintptr_t SAFL_Health_IsDead          = 0x6b4d0ac;
inline uintptr_t SAFL_Health_GetPercent      = 0x6b48ab4;
inline uintptr_t SAFL_Health_GetRatio        = 0x6b489f8;
inline uintptr_t SAFL_Health_Init            = 0x6b488ec;
inline uintptr_t SAFL_Car_Speed              = 0x6b46d18;
inline uintptr_t SAFL_Car_IsRunning          = 0x6b4aa6c;
inline uintptr_t SAFL_Car_IsStopped          = 0x6b4c064;
inline uintptr_t SAFL_Ctrl_Posses           = 0x6b46bd0;
inline uintptr_t SAFL_IsLocal                = 0x6b49304;
inline uintptr_t SAFL_Player_GetLocation     = 0x6b47890;
inline uintptr_t SAFL_Player_GetOnlineUid    = 0x6b4cc60;
inline uintptr_t SAFL_VehicleStopFast        = 0x6b4f0a4;
inline uintptr_t SAFL_Wanted_SetLevel        = 0x6b4f23c; // مستوى المطلوبية
inline uintptr_t SAFL_Wanted_SetLevelHigher  = 0x6b487e4;
inline uintptr_t SAFL_Wanted_IgnorePlayer    = 0x6b480e0; // تجاهل الشرطة للاعب
inline uintptr_t SAFL_Wanted_IgnoreTarget    = 0x6b48434;
inline uintptr_t SAFL_Wanted_SetFake         = 0x6b482e0;
inline uintptr_t SAFL_Wanted_SetIgnored      = 0x6b4f1f8;
inline uintptr_t SAFL_Wanted_AddThreat       = 0x6b481e0;
inline uintptr_t SAFL_Weapon_SetDamage       = 0x6a6c5a0; // ضرر السلاح!
inline uintptr_t SAFL_Weapon_SetDamageDefault= 0x64563cc;

// ==== دوال UE4 قياسية — عناوين native مؤكّدة ====
inline uintptr_t Func_K2_GetActorLocation = 0x717f8ec; // FVector K2_GetActorLocation(AActor*)
inline uintptr_t Func_PrintString         = 0x7181258;
inline uintptr_t Func_GetHealth           = 0x66b61a0;
inline uintptr_t Func_Fire                = 0x43d0e84;

// ---- ميزات المنيو العامة (بقياس وقت التشغيل — تُضبط ديناميكياً) ----
// ملاحظة: Health/MaxWalkSpeed أعلاه هي أوفسيتات "داخل الكائن" —
// نحتاج أولاً نوصل لمؤشر StatsComponent/CMC عبر الكائن (شوف Main.cpp).
inline uintptr_t Actor_K2_GetActorLocation = 0x717f8ec; // مؤكّد! K2_GetActorLocation
inline uintptr_t TakeDamage   = 0x0; // دالة الضرر — تُربط لاحقاً
inline uintptr_t PlayerSpeed  = 0x0; // يُستعمل CMC_MaxWalkSpeed بدالها
inline uintptr_t WeaponAmmo   = 0x0; // يُستعمل Wep_CurrentAmmo بدالها
inline uintptr_t VehicleSpeed = 0x0; // يُستعمل Veh_Speed بدالها
inline uintptr_t Level_Actors = 0x0; // ULevel::Actors — يُستخرج لاحقاً

} // namespace Offsets
