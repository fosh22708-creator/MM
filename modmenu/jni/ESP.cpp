// =====================================================================
// كشف ESP لـ Unreal Engine 4 (Gangstar Mirage City / Android ARM64)
//
// سلسلة الوصول للاعبين:
//   GWorld ← GameState ← PlayerArray ← PlayerState ← PawnPrivate
// سلسلة لاعبك أنت (للاستثناء والكاميرا):
//   GWorld ← GameState ← PC (مرشّح مُتحقَّق) ← PlayerCameraManager
//          ← CameraCachePrivate ← POV   +   AcknowledgedPawn
//
// كل الأوفسيتات من Offsets.h (مستخرجة من libUE4.so بسكربتات Python
// + OpGetGWorld — شوف README و tools/).
// =====================================================================
#include "ESP.h"
#include "Offsets.h"
#include "Menu.h"
#include "Hook.h"
#include "imgui.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>

namespace ESP {
namespace {

constexpr float kPi = 3.1415926535f;

// ---------- قراءة ذاكرة آمنة (فحص حدود بسيط قبل الدي-ريف) ----------
bool ValidPtr(uintptr_t p) { return p > 0x10000ULL && p < 0x7FFFFFFFFFFFULL; }
bool Aligned(uintptr_t p) { return (p & 3ULL) == 0; }

uintptr_t RPtr(uintptr_t a) {
    return (ValidPtr(a) && Aligned(a)) ? *reinterpret_cast<const uintptr_t*>(a) : 0;
}
int32_t RI32(uintptr_t a) {
    return (ValidPtr(a) && Aligned(a)) ? *reinterpret_cast<const int32_t*>(a) : 0;
}
float RF32(uintptr_t a) {
    return (ValidPtr(a) && Aligned(a)) ? *reinterpret_cast<const float*>(a) : 0.f;
}
bool RVec(uintptr_t a, FVector& out) {
    if (!ValidPtr(a) || !Aligned(a)) return false;
    out = *reinterpret_cast<const FVector*>(a);
    return std::isfinite(out.x) && std::isfinite(out.y) && std::isfinite(out.z);
}

// TArray في UE4: { T* Data; int32 Num; int32 Max; }
struct TArrayHdr { uintptr_t data; int32_t num; int32_t max; };
bool ReadArray(uintptr_t arrAddr, TArrayHdr& out) {
    out.data = RPtr(arrAddr);
    out.num = RI32(arrAddr + 8);
    out.max = RI32(arrAddr + 12);
    return ValidPtr(out.data) && out.num >= 0 && out.num <= 4096 && out.max >= out.num;
}

uintptr_t g_ue4Base = 0;

// ---------------------------------------------------------------------
// GetWorld: GWorld داخل libUE4 — من دالة OpGetGWorld:
//   ldr x9, [base+0xbb17e30] ; ldr x9, [x9]   ← deref مرتين
// نجرب المزدوج ثم المفرد، ونتحقّق بسلسلة صحّة (GameState أو
// OwningGameInstance لازم يقرؤون كمؤشرات معقولة).
// ---------------------------------------------------------------------
uintptr_t GetWorld() {
    if (!g_ue4Base) g_ue4Base = mmhook::GetModuleBase("libUE4.so");
    if (!g_ue4Base || !Offsets::GWorld) return 0;
    uintptr_t holder = RPtr(g_ue4Base + Offsets::GWorld);
    if (!holder) return 0;

    auto looksLikeWorld = [](uintptr_t w) -> bool {
        if (!w) return false;
        uintptr_t gs = RPtr(w + Offsets::World_GameState);
        uintptr_t gi = RPtr(w + Offsets::World_OwningGameInstance);
        return ValidPtr(gs) || ValidPtr(gi);
    };

    uintptr_t w = RPtr(holder); // deref ثانٍ (الصيغة الأصلية)
    if (looksLikeWorld(w)) return w;
    if (looksLikeWorld(holder)) return holder; // بديل: deref واحد
    return 0;
}

// ---------------------------------------------------------------------
// CameraInfo + تخطيط POV: FCameraCacheEntry + FMinimalViewInfo — نجرب
// التركيبات المحتملة ونختار اللي يعطي FOV منطقياً (يُخزَّن).
// ---------------------------------------------------------------------
struct CameraInfo {
    FVector pos;
    FRotator rot;
    float fov;
    uintptr_t pawn; // بيدقك (للاستثناء)
};

struct PovLayout { uintptr_t entry; uintptr_t loc; uintptr_t rot; uintptr_t fov; };
static const PovLayout kPovLayouts[] = {
    {0x08, 0x00, 0x0C, 0x18}, // Timestamp4 + POV@8 ; FVector12+FRotator12 (float)
    {0x08, 0x00, 0x18, 0x30}, // POV@8 مع محاور طويلة
    {0x10, 0x00, 0x0C, 0x18}, // POV@0x10 (التخمين القديم)
    {0x10, 0x00, 0x18, 0x30},
    {0x04, 0x00, 0x0C, 0x18}, // POV@4 بلا محاذاة
};
static int g_povIdx = -1; // مؤشّر التخطيط المكتشف (-1 = ما بعد)

bool ReadPOV(uintptr_t pcm, const PovLayout& L, CameraInfo& cam) {
    uintptr_t pov = pcm + Offsets::PCM_CameraCachePrivate + L.entry;
    if (!RVec(pov + L.loc, cam.pos)) return false;
    FVector rotTmp{};
    if (!RVec(pov + L.rot, rotTmp)) return false;
    if (!(std::fabs(rotTmp.x) <= 360.f && std::fabs(rotTmp.y) <= 360.f)) return false;
    if (!(std::fabs(cam.pos.x) < 1.e7f && std::fabs(cam.pos.y) < 1.e7f && std::fabs(cam.pos.z) < 1.e7f)) return false;
    cam.rot.pitch = rotTmp.x;
    cam.rot.yaw = rotTmp.y;
    cam.rot.roll = rotTmp.z;
    cam.fov = RF32(pov + L.fov);
    if (cam.fov < 1.f || cam.fov > 179.f) return false;
    return true;
}

// فحص صحّة مرشّح PC: يوصل لكاميرا تقرأ بصحة
bool PC_CameraOK(uintptr_t pc, CameraInfo* out = nullptr) {
    if (!pc || !Offsets::PC_PlayerCameraManager) return false;
    uintptr_t pcm = RPtr(pc + Offsets::PC_PlayerCameraManager);
    if (!pcm) return false;
    CameraInfo tmp{};
    if (g_povIdx >= 0) {
        if (ReadPOV(pcm, kPovLayouts[g_povIdx], tmp)) {
            if (out) *out = tmp;
            return true;
        }
        g_povIdx = -1; // التخطيط تغيّر — أعد الاكتشاف
    }
    for (int i = 0; i < (int)(sizeof(kPovLayouts) / sizeof(kPovLayouts[0])); ++i) {
        if (ReadPOV(pcm, kPovLayouts[i], tmp)) {
            g_povIdx = i;
            if (out) *out = tmp;
            return true;
        }
    }
    return false;
}

// ---------------------------------------------------------------------
// FindPC: يجد PlayerController بأحد المرشّحين ويثبت عليه:
//   1) GameState + GS_PlayerController_Cand (عنقودGameState باللعبة)
//   2) كل PlayerState + PS_PlayerController_Cand
// الشروط: الكاميرا تقرؤ بصحة عبره.
// ---------------------------------------------------------------------
uintptr_t g_pcCache = 0;
uintptr_t FindPC(uintptr_t world, uintptr_t gs) {
    if (g_pcCache && PC_CameraOK(g_pcCache)) return g_pcCache;
    g_pcCache = 0;

    if (gs) {
        uintptr_t c = RPtr(gs + Offsets::GS_PlayerController_Cand);
        if (PC_CameraOK(c)) { g_pcCache = c; return c; }
    }
    if (gs && Offsets::GS_PlayerArray) {
        TArrayHdr players{};
        if (ReadArray(gs + Offsets::GS_PlayerArray, players)) {
            for (int32_t i = 0; i < players.num; ++i) {
                uintptr_t ps = RPtr(players.data + i * (intptr_t)sizeof(uintptr_t));
                if (!ps) continue;
                uintptr_t c = RPtr(ps + Offsets::PS_PlayerController_Cand);
                if (c && PC_CameraOK(c)) { g_pcCache = c; return c; }
            }
        }
    }
    (void)world;
    return 0;
}

// ---------------------------------------------------------------------
// GetCamera: يقرأ الكاميرا من PlayerCameraManager الخاص بالـ PC:
//   PC ← PlayerCameraManager(0x2c8) ← CameraCachePrivate(0x1bb0) ← POV
// ويرجّع معها بيدقك (AcknowledgedPawn @0x2b0) للاستثناء.
// ---------------------------------------------------------------------
bool GetCamera(uintptr_t world, CameraInfo& cam) {
    uintptr_t gs = Offsets::World_GameState ? RPtr(world + Offsets::World_GameState) : 0;
    uintptr_t pc = FindPC(world, gs);
    if (!pc) return false;
    cam.pawn = Offsets::PC_AcknowledgedPawn ? RPtr(pc + Offsets::PC_AcknowledgedPawn) : 0;
    return PC_CameraOK(pc, &cam);
}

// ---------------------------------------------------------------------
// WorldToScreen: تحوّل نقطة من عالم اللعبة لإحداثيات شاشة.
// نستخدم مصفوفة دوران الكاميرا (FRotationMatrix) مثل محرك UE4 نفسه:
// نطرح موقع الكاميرا، ثم نضرب بالمحاور (يمين/فوق/أمام)،
/// ونقسّم على العمق مع عامل الزوم (FOV). خلف الكاميرا ← false.
// ---------------------------------------------------------------------
bool WorldToScreen(const FVector& worldPos, const CameraInfo& cam,
                   float screenW, float screenH, ImVec2& out) {
    const float pitch = cam.rot.pitch * kPi / 180.f;
    const float yaw = cam.rot.yaw * kPi / 180.f;
    const float roll = cam.rot.roll * kPi / 180.f;
    const float sp = std::sin(pitch), cp = std::cos(pitch);
    const float sy = std::sin(yaw), cy = std::cos(yaw);
    const float sr = std::sin(roll), cr = std::cos(roll);

    // محاور الكاميرا (صفوف FRotationMatrix: X=أمام، Y=يمين، Z=فوق)
    const FVector axisX{cp * cy, cp * sy, sp};
    const FVector axisY{sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp};
    const FVector axisZ{-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp};

    const FVector d{worldPos.x - cam.pos.x, worldPos.y - cam.pos.y, worldPos.z - cam.pos.z};
    const float tx = d.x * axisY.x + d.y * axisY.y + d.z * axisY.z; // يمين/يسار
    const float ty = d.x * axisZ.x + d.y * axisZ.y + d.z * axisZ.z; // فوق/تحت
    const float tz = d.x * axisX.x + d.y * axisX.y + d.z * axisX.z; // العمق (الأمام)
    if (tz < 1.f) return false; // وراء الكاميرا

    const float fovRad = cam.fov * kPi / 180.f;
    const float focal = (screenW * 0.5f) / std::tan(fovRad * 0.5f);
    out.x = screenW * 0.5f + (tx / tz) * focal;
    out.y = screenH * 0.5f - (ty / tz) * focal;
    return std::isfinite(out.x) && std::isfinite(out.y);
}

// ---------------------------------------------------------------------
// GetActorLocation: موقع أي Actor (بيدق لاعب).
// الطريقة الافتراضية: RootComponent ← RelativeLocation
// (الـ RootComponent بلا أب، فموقعه النسبي = موقع العالم).
// بديل اختياري: إذا ضبطت Offsets::Actor_K2_GetActorLocation من IDA
// نستدعي دالة اللعبة نفسها (إرجاع FVector بالقيمة = sret عبر X8).
// ---------------------------------------------------------------------
bool GetActorLocation(uintptr_t actor, FVector& out) {
    if (Offsets::Actor_K2_GetActorLocation && g_ue4Base) {
        using Fn = void (*)(FVector*, uintptr_t);
        auto fn = reinterpret_cast<Fn>(g_ue4Base + Offsets::Actor_K2_GetActorLocation);
        out = FVector{};
        fn(&out, actor);
        return std::isfinite(out.x) && std::isfinite(out.y) && std::isfinite(out.z);
    }
    if (!Offsets::Actor_RootComponent || !Offsets::SceneComp_RelativeLocation) return false;
    uintptr_t root = RPtr(actor + Offsets::Actor_RootComponent);
    return root && RVec(root + Offsets::SceneComp_RelativeLocation, out);
}

// ---------------------------------------------------------------------
// ReadFString: يقرأ FString (TArray<wchar_t> UTF-16) ويحوّله UTF-8
// لاستعماله بنص ImGui (أسماء اللاعبين).
// ---------------------------------------------------------------------
std::string ReadFString(uintptr_t addr) {
    TArrayHdr a{};
    if (!ReadArray(addr, a) || a.num < 1 || a.num > 64) return std::string();
    const uint16_t* s = reinterpret_cast<const uint16_t*>(a.data);
    int32_t count = a.num;
    if (count > 0 && s[count - 1] == 0) --count; // شيل الـ null الختامي

    std::string out;
    for (int32_t i = 0; i < count; ++i) {
        uint32_t cp = s[i];
        if (cp >= 0xD800 && cp <= 0xDBFF && i + 1 < count) { // surrogate pair
            uint32_t lo = s[i + 1];
            if (lo >= 0xDC00 && lo <= 0xDFFF) {
                cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
                ++i;
            }
        }
        if (cp < 0x80) {
            out += static_cast<char>(cp);
        } else if (cp < 0x800) {
            out += static_cast<char>(0xC0 | (cp >> 6));
            out += static_cast<char>(0x80 | (cp & 0x3F));
        } else if (cp < 0x10000) {
            out += static_cast<char>(0xE0 | (cp >> 12));
            out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
            out += static_cast<char>(0x80 | (cp & 0x3F));
        } else {
            out += static_cast<char>(0xF0 | (cp >> 18));
            out += static_cast<char>(0x80 | ((cp >> 12) & 0x3F));
            out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
            out += static_cast<char>(0x80 | (cp & 0x3F));
        }
    }
    return out;
}

// ---------------------------------------------------------------------
// GetHealth: صحة اللاعب الحقيقية — Pawn → HealthComponent → Stats_Health@0x38
// مكتبة Gameloft تضيف مكوّن صحة خاص باللعبة على الأغلب. من IDA:
// دوّر اسم كلاس الصحة بالـ name pool ("Health..." مثلاً) ← دالة
// التسجيل ← أوفسيتات الحقول، ثم اجلب المكوّن من OwnedComponents
// واقرأ القيمة هنا. حالياً يرجّع -1 والراسم يتجاهل شريط الصحة.
// ---------------------------------------------------------------------
float GetHealth(uintptr_t actor) {
    if (!actor) return -1.f;
    const uintptr_t cands[] = {
        Offsets::Pawn_HealthComponent_Cand1,
        Offsets::Pawn_HealthComponent_Cand2,
        Offsets::Pawn_HealthComponent_Cand3,
    };
    for (uintptr_t off : cands) {
        uintptr_t hc = RPtr(actor + off);
        if (!hc) continue;
        float maxHp = RF32(hc + Offsets::Stats_MaxHealth);
        float hp = RF32(hc + Offsets::Stats_Health);
        if (maxHp > 1.f && maxHp < 100000.f && hp >= 0.f && hp <= maxHp * 1.5f)
            return hp;
    }
    return -1.f;
}

float GetMaxHealth(uintptr_t actor) {
    if (!actor) return -1.f;
    const uintptr_t cands[] = {
        Offsets::Pawn_HealthComponent_Cand1,
        Offsets::Pawn_HealthComponent_Cand2,
        Offsets::Pawn_HealthComponent_Cand3,
    };
    for (uintptr_t off : cands) {
        uintptr_t hc = RPtr(actor + off);
        if (!hc) continue;
        float maxHp = RF32(hc + Offsets::Stats_MaxHealth);
        if (maxHp > 1.f && maxHp < 100000.f) return maxHp;
    }
    return -1.f;
}

} // namespace

// ---------------------------------------------------------------------
// الدالة الرئيسية: تُستدعى كل فريم. تمشي على PlayerArray، وتحوّل
// موقع كل بيدق لشاشة، وترسم: صندوق + اسم + مسافة (+ صحة لاحقاً).
// نستثني بيدقك أنت، ونتجاهل أي شيء أوفسيته غير مضبوط.
// ---------------------------------------------------------------------
void Draw() {
    const ModMenu::Config& cfg = ModMenu::g_cfg;
    if (!cfg.espEnabled) return;

    ImDrawList* dl = ImGui::GetBackgroundDrawList();
    const ImVec2 disp = ImGui::GetIO().DisplaySize;
    if (disp.x <= 0 || disp.y <= 0) return;

    auto hint = [&](const char* msg) {
        dl->AddText(ImVec2(disp.x * 0.5f - 190.f, disp.y * 0.5f),
                    IM_COL32(255, 255, 0, 255), msg);
    };

    uintptr_t world = GetWorld();
    if (!world) { hint("ESP: GWorld ما انقرا — تحقق Offsets.h (OpGetGWorld)"); return; }

    CameraInfo cam{};
    if (!GetCamera(world, cam)) {
        hint("ESP: PC/الكاميرا مو موجودة — جرّب تشغيل المباراة أول");
        return;
    }
    if (!Offsets::World_GameState || !Offsets::GS_PlayerArray) {
        hint("ESP: GameState/PlayerArray مو مضبوطة بـ Offsets.h");
        return;
    }

    uintptr_t gs = RPtr(world + Offsets::World_GameState);
    if (!gs) return;
    TArrayHdr players{};
    if (!ReadArray(gs + Offsets::GS_PlayerArray, players)) return;

    // لون الصناديق من إعدادات القائمة (افتراضي أحمر)
    const ImU32 boxCol = IM_COL32(
        (int)(cfg.espColor[0] * 255.f), (int)(cfg.espColor[1] * 255.f),
        (int)(cfg.espColor[2] * 255.f), (int)(cfg.espColor[3] * 255.f));
    int drawn = 0;

    for (int32_t i = 0; i < players.num; ++i) {
        uintptr_t ps = RPtr(players.data + i * static_cast<intptr_t>(sizeof(uintptr_t)));
        if (!ps || !Offsets::PS_PawnPrivate) continue;
        uintptr_t pawn = RPtr(ps + Offsets::PS_PawnPrivate);
        if (!pawn) continue;

        FVector loc{};
        if (!GetActorLocation(pawn, loc)) continue;

        const FVector delta{loc.x - cam.pos.x, loc.y - cam.pos.y, loc.z - cam.pos.z};
        const float distM = std::sqrt(delta.x * delta.x + delta.y * delta.y + delta.z * delta.z) / 100.f;

        // نستثني بيدقك: إما عبر AcknowledgedPawn، أو (بديل) أقرب بيدق للكاميرا
        if (cam.pawn) { if (pawn == cam.pawn) continue; }
        else if (distM < 2.5f) continue;

        if (distM > cfg.espMaxDist) continue;

        // موقع البيدق = منتصف الكبسولة (نصف ارتفاعها ~88 سم)
        const FVector top{loc.x, loc.y, loc.z + 88.f};
        const FVector bot{loc.x, loc.y, loc.z - 88.f};
        ImVec2 vTop{}, vBot{};
        if (!WorldToScreen(top, cam, disp.x, disp.y, vTop)) continue;
        if (!WorldToScreen(bot, cam, disp.x, disp.y, vBot)) continue;

        const float height = vBot.y - vTop.y;
        if (height < 4.f) continue;
        const float width = height * 0.45f;
        const float cx = (vTop.x + vBot.x) * 0.5f;
        const ImVec2 p1(cx - width * 0.5f, vTop.y);
        const ImVec2 p2(cx + width * 0.5f, vBot.y);

        if (cfg.espBoxes) {
            dl->AddRect(p1, p2, IM_COL32(0, 0, 0, 200), 0.f, 0, 4.f); // ظل أسود
            dl->AddRect(p1, p2, boxCol, 0.f, 0, 1.6f);
        }

        // Snaplines: خط من أسفل الشاشة لكل لاعب
        if (cfg.espSnaplines) {
            ImVec2 bottom(disp.x * 0.5f, disp.y);
            dl->AddLine(bottom, ImVec2(cx, p2.y), IM_COL32(255, 200, 0, 160), 1.4f);
        }

        // شريط الصحة (الأوفسيتات الحقيقية: Stats_MaxHealth@0x34 / Stats_Health@0x38)
        float hp = GetHealth(pawn);
        float maxHp = GetMaxHealth(pawn);
        if (hp >= 0.f && cfg.espHealthBar) {
            float frac = (maxHp > 0.f) ? (hp / maxHp) : (hp > 100.f ? 1.f : hp / 100.f);
            if (frac > 1.f) frac = 1.f; if (frac < 0.f) frac = 0.f;
            float barTop = p2.y - height * frac;
            dl->AddRectFilled(ImVec2(p1.x - 6.f, p1.y), ImVec2(p1.x - 3.f, p2.y), IM_COL32(0, 0, 0, 200));
            dl->AddRectFilled(ImVec2(p1.x - 6.f, barTop), ImVec2(p1.x - 3.f, p2.y),
                              IM_COL32(static_cast<int>(255.f * (1.f - frac)),
                                       static_cast<int>(255.f * frac), 0, 255));
        }

        if (cfg.espNames && Offsets::PS_PlayerNamePrivate) {
            std::string name = ReadFString(ps + Offsets::PS_PlayerNamePrivate);
            if (!name.empty()) {
                float tw = ImGui::CalcTextSize(name.c_str()).x;
                dl->AddText(ImVec2(cx - tw * 0.5f + 1.f, p1.y - 15.f), IM_COL32(0, 0, 0, 220), name.c_str());
                dl->AddText(ImVec2(cx - tw * 0.5f, p1.y - 16.f), IM_COL32(255, 255, 255, 255), name.c_str());
            }
        }

        if (cfg.espDistance) {
            char buf[32];
            std::snprintf(buf, sizeof(buf), "%.0fm", distM);
            float tw = ImGui::CalcTextSize(buf).x;
            dl->AddText(ImVec2(cx - tw * 0.5f + 1.f, p2.y + 3.f), IM_COL32(0, 0, 0, 220), buf);
            dl->AddText(ImVec2(cx - tw * 0.5f, p2.y + 2.f), IM_COL32(255, 255, 255, 255), buf);
        }

        ++drawn;
    }

    char buf[48];
    std::snprintf(buf, sizeof(buf), "Players: %d", drawn);
    dl->AddText(ImVec2(16.f, 172.f), IM_COL32(255, 255, 255, 255), buf);
}

} // namespace ESP
