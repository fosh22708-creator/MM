#pragma once
#include <cstdint>

// =====================================================================
//  الأوفسيتات — مستخرجة من libUE4.so (Gangstar Mirage City) بسكربتات
//  Python: نظام سجلات خصائص UE + فك تشفير الأسماء (XOR 0x5C) +
//  دوال OpGetGWorld. القيم "مؤكّدة" = مقروءة من جدول خصائص بالكامل.
//  أي تحديث للعبة يغيّر الأوفسيتات — أعد الاستخراج وقتها.
// =====================================================================
namespace Offsets {

// ---- GWorld: دالة OpGetGWorld = ldr x9,[base+GWorld]; ldr x9,[x9]
//    أي: World = **(uintptr_t**)(base + GWorld) — والكود يجرب أيضاً * واحدة.
inline uintptr_t GWorld           = 0xbb17e30;
inline uintptr_t GNames           = 0x0; // غير مطلوب حالياً

// ---- UWorld (جدول خصائص مؤكّد: PersistentLevel...NetDriver...GameState...) ----
inline uintptr_t World_PersistentLevel    = 0x30;  // مؤكّد
inline uintptr_t World_GameState          = 0x120; // مؤكّد AGameStateBase*
inline uintptr_t World_OwningGameInstance = 0x180; // مؤكّد (الاسم OwningGameInstance)
inline uintptr_t World_Levels             = 0x138; // مؤكّد TArray<ULevel*>

// ---- UGameInstance ----
inline uintptr_t GI_LocalPlayers = 0x38; // مؤكّد TArray<ULocalPlayer*>
// ملاحظة: ULocalPlayer بهذي النسخة ما عندها خاصية PlayerController!
// لذا الـ PC يُجيب من مرشّحين بالأسفل (يُختبر وقت التشغيل).

// ---- AController / APlayerController (جدول واحد متصل) ----
inline uintptr_t PC_PlayerState         = 0x238; // مؤكّد
inline uintptr_t PC_Pawn                = 0x260; // مؤكّد (أو AController::Pawn)
inline uintptr_t PC_ControlRotation     = 0x298; // مؤكّد
inline uintptr_t PC_AcknowledgedPawn    = 0x2b0; // مؤكّد — البيدق المحلي
inline uintptr_t PC_MyHUD               = 0x2c0; // مؤكّد
inline uintptr_t PC_PlayerCameraManager = 0x2c8; // مؤكّد

// ---- مرشّحات موقع الـ PlayerController (تُختبر مع فحص صحّة الكاميرا) ----
inline uintptr_t GS_PlayerController_Cand = 0x3d0; // cluster على GameState {Hud,PlayerController,PlayerState}
inline uintptr_t PS_PlayerController_Cand = 0x30;  // cluster {PlayerController,CurrentNetSpeed,...}

// ---- APlayerCameraManager (جدول كامل مؤكّد) ----
inline uintptr_t PCM_CameraCache            = 0x2a0;  // مؤكّد
inline uintptr_t PCM_LastFrameCameraCache   = 0x8d0;  // مؤكّد
inline uintptr_t PCM_ViewTarget             = 0xf00;  // مؤكّد
inline uintptr_t PCM_CameraCachePrivate     = 0x1bb0; // مؤكّد — نستعمله للكاميرا
inline uintptr_t PCM_LastFrameCachePrivate  = 0x21e0; // مؤكّد

// ---- FCameraCacheEntry ← FMinimalViewInfo (POV) ----
//  التخطيط يُكتشف تلقائياً وقت التشغيل (ESP.cpp يجرب القيم المرشّحة
//  ويختار اللي يعطي FOV منطقياً) — هذي الافتراضية الأرجح:
inline uintptr_t CacheEntry_POV = 0x8;  // {float Timestamp; POV@8} — يُجرب 0x4/0x8/0x10
inline uintptr_t POV_Location   = 0x00; // FVector (12 بايت — float)
inline uintptr_t POV_Rotation   = 0x0C; // FRotator بعد Location مباشرة — يُجرب 0x0C/0x18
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

// ---- ميزات المنيو العامة (ما تزال TODO — تُستخرج لاحقاً) ----
inline uintptr_t TakeDamage   = 0x0; // دالة الضرر (God Mode)
inline uintptr_t PlayerSpeed  = 0x0; // سرعة اللاعب
inline uintptr_t WeaponAmmo   = 0x0; // الذخيرة
inline uintptr_t VehicleSpeed = 0x0; // سرعة المركبة
inline uintptr_t Level_Actors = 0x0; // ULevel::Actors (بديل تجميع)
inline uintptr_t Actor_K2_GetActorLocation = 0x0; // بديل استدعاء دالة الموقع

} // namespace Offsets
