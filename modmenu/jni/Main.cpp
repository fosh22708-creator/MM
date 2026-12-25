// =====================================================================
// Mirage City Mod Menu — نقطة الدخول (JNI_OnLoad)
// ينتظر تحميل libUE4.so، يثبّت هوك eglSwapBuffers حتى يرسم قائمة
// ImGui فوق اللعبة، ويطبّق ميزات الذاكرة حسب الأوفسيتات المؤكدة
// (Offsets.h — مستخرجة من libUE4.so الحقيقية).
// =====================================================================
#include <jni.h>
#include <dlfcn.h>
#include <thread>
#include <chrono>
#include <atomic>
#include <cmath>
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <android/log.h>

#include "imgui.h"
#include "backends/imgui_impl_opengl3.h"
#include "Hook.h"
#include "Offsets.h"
#include "Menu.h"
#include "ESP.h"

#define LOG_TAG "ModMenu"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

// ---- مساعدات قراءة/كتابة الذاكرة (مع فحص null بسيط) ----
static inline uintptr_t ReadPtr(uintptr_t addr) {
    if (!addr) return 0;
    return *reinterpret_cast<uintptr_t*>(addr);
}
static inline float ReadFloat(uintptr_t addr) {
    if (!addr) return 0.f;
    return *reinterpret_cast<float*>(addr);
}
static inline void WriteFloat(uintptr_t addr, float v) {
    if (!addr) return;
    *reinterpret_cast<float*>(addr) = v;
}
static inline void WriteInt(uintptr_t addr, int v) {
    if (!addr) return;
    *reinterpret_cast<int*>(addr) = v;
}

static uintptr_t g_ue4Base = 0;

// ---- سلاسل UE المؤكدة: World → GameState → PlayerArray → Pawn ----
static uintptr_t GetWorld() {
    if (!g_ue4Base) return 0;
    uintptr_t world = ReadPtr(ReadPtr(g_ue4Base + Offsets::GWorld));
    return world;
}

static uintptr_t GetLocalPawn() {
    uintptr_t world = GetWorld();
    if (!world) return 0;
    uintptr_t gs = ReadPtr(world + Offsets::World_GameState);
    if (!gs) return 0;
    // PlayerArray = TArray: {ptr@+0, count@+8}
    uintptr_t arr = ReadPtr(gs + Offsets::GS_PlayerArray);
    int count = *reinterpret_cast<int*>(gs + Offsets::GS_PlayerArray + 8);
    if (!arr || count <= 0 || count > 128) return 0;
    uintptr_t ps = ReadPtr(arr); // أول لاعب = الأرجح المحلي
    if (!ps) return 0;
    return ReadPtr(ps + Offsets::PS_PawnPrivate);
}

static uintptr_t GetLocalCharacterMovement() {
    uintptr_t pawn = GetLocalPawn();
    if (!pawn) return 0;
    return ReadPtr(pawn + Offsets::Char_CharacterMovement);
}

// ---- HealthComponent: نجرب المرشّحات ونختار اللي قيمه صالحة ----
static uintptr_t GetHealthComponent(uintptr_t pawn) {
    const uintptr_t cands[] = {
        Offsets::Pawn_HealthComponent_Cand1,
        Offsets::Pawn_HealthComponent_Cand2,
        Offsets::Pawn_HealthComponent_Cand3,
    };
    for (uintptr_t off : cands) {
        uintptr_t hc = ReadPtr(pawn + off);
        if (!hc) continue;
        float maxHp = ReadFloat(hc + Offsets::Stats_MaxHealth);
        float hp = ReadFloat(hc + Offsets::Stats_Health);
        if (maxHp > 1.0f && maxHp < 100000.0f && hp >= 0.0f && hp <= maxHp * 1.5f)
            return hc;
    }
    return 0;
}

// ---------------------------------------------------------------------
// God Mode عبر SAFL_Health_SetInvulnerable (دالة native حقيقية!)
// التوقيع المفترض: void SAFL_Health_SetInvulnerable(AActor* actor, bool inv)
// نستدعيها بأمان — أول مرة نسجل نجاحها باللوج.
// ---------------------------------------------------------------------
using SetInvulnFn = void (*)(void* actor, bool inv);
static bool g_godCalled = false;

static void ApplyGodMode() {
    const auto& cfg = ModMenu::g_cfg;
    if (!g_ue4Base || !cfg.godMode) { g_godCalled = false; return; }
    uintptr_t pawn = GetLocalPawn();
    if (!pawn) return;
    // مباشرة بالذاكرة: صحة كاملة مستمرة (مضمون 100%)
    uintptr_t hc = GetHealthComponent(pawn);
    if (hc) {
        float maxHp = ReadFloat(hc + Offsets::Stats_MaxHealth);
        if (maxHp > 1.0f) WriteFloat(hc + Offsets::Stats_Health, maxHp);
    }
    // + استدعاء دالة اللعبة (طبقة ثانية)
    if (!g_godCalled) {
        auto fn = (SetInvulnFn)(g_ue4Base + Offsets::SAFL_Health_SetInvulnerable);
        fn((void*)pawn, true);
        LOGI("God Mode: SAFL_Health_SetInvulnerable استُدعيت");
        g_godCalled = true;
    }
}

// ---------------------------------------------------------------------
// تطبّق كل فريم المميّزات اللي تعتمد على كتابة قيم بالذاكرة.
// السلاسل مؤكدة: Pawn→CMC→MaxWalkSpeed | Pawn→HealthComponent→Health
// ---------------------------------------------------------------------
static void ApplyMemoryFeatures() {
    if (!g_ue4Base) return;
    const auto& cfg = ModMenu::g_cfg;

    // ---- God Mode / الصحة ----
    ApplyGodMode();
    uintptr_t pawn = GetLocalPawn();
    if (!pawn) return;

    if (cfg.fullHealth || cfg.healthMul > 1.01f) {
        uintptr_t hc = GetHealthComponent(pawn);
        if (hc) {
            float maxHp = ReadFloat(hc + Offsets::Stats_MaxHealth);
            if (maxHp > 1.0f && maxHp < 100000.0f) {
                float target = maxHp * cfg.healthMul;
                if (cfg.fullHealth) WriteFloat(hc + Offsets::Stats_Health, target);
            }
        }
    }

    // ---- السرعات (CharacterMovementComponent — مؤكدة) ----
    uintptr_t cmc = GetLocalCharacterMovement();
    if (cmc) {
        // السرعات الأساسية تُقرأ أول مرة ونحفظها حتى ما تتراكم
        static float baseWalk = -1.f, baseCrouched = -1.f, baseSwim = -1.f, baseFly = -1.f;
        float curWalk = ReadFloat(cmc + Offsets::CMC_MaxWalkSpeed);
        if (baseWalk < 0 && curWalk > 10.0f && curWalk < 5000.0f) {
            baseWalk = curWalk;
            baseCrouched = ReadFloat(cmc + Offsets::CMC_MaxWalkSpeedCrouched);
            baseSwim     = ReadFloat(cmc + Offsets::CMC_MaxSwimSpeed);
            baseFly      = ReadFloat(cmc + Offsets::CMC_MaxFlySpeed);
            LOGI("سرعات أساسية: walk=%.0f crouch=%.0f swim=%.0f fly=%.0f",
                 baseWalk, baseCrouched, baseSwim, baseFly);
        }
        if (baseWalk > 0) {
            WriteFloat(cmc + Offsets::CMC_MaxWalkSpeed, baseWalk * cfg.playerSpeedMul);
            if (baseCrouched > 0)
                WriteFloat(cmc + Offsets::CMC_MaxWalkSpeedCrouched,
                           baseCrouched * cfg.playerSpeedMul);
            if (baseSwim > 0)
                WriteFloat(cmc + Offsets::CMC_MaxSwimSpeed, baseSwim * cfg.playerSpeedMul);
            if (baseFly > 0)
                WriteFloat(cmc + Offsets::CMC_MaxFlySpeed, baseFly * cfg.playerSpeedMul);
        }
    }

    // ---- سرعات الـ Pawn المباشرة (WalkSpeed/RunSpeed/SprintSpeed@0x189x) ----
    if (cfg.runSpeedMul > 1.01f || cfg.sprintSpeedMul > 1.01f) {
        static float baseRun = -1.f, baseSprint = -1.f;
        float curRun = ReadFloat(pawn + Offsets::Char_RunSpeed);
        if (baseRun < 0 && curRun > 10.0f && curRun < 10000.0f) {
            baseRun = curRun;
            baseSprint = ReadFloat(pawn + Offsets::Char_SprintSpeed);
        }
        if (baseRun > 0) {
            WriteFloat(pawn + Offsets::Char_RunSpeed, baseRun * cfg.runSpeedMul);
            if (baseSprint > 0)
                WriteFloat(pawn + Offsets::Char_SprintSpeed, baseSprint * cfg.sprintSpeedMul);
        }
    }

    // ---- سرعة المركبة: نبحث بالـ Pawn عن مركبة راكبها ----
    // (VehicleSpeed@0x25c داخل كائن المركبة — الوصول عبر GetVehicle)
}

namespace ModMenu {
void ApplyMemoryFeaturesWrapper() { ::ApplyMemoryFeatures(); }
}

// ---------------------------------------------------------------------
// هوك eglSwapBuffers: هنا نرسم قائمة ImGui فوق اللعبة.
// ---------------------------------------------------------------------
using EglSwapBuffersFn = EGLBoolean (*)(EGLDisplay, EGLSurface);
static EglSwapBuffersFn orig_eglSwapBuffers = nullptr;
static bool g_imguiInit = false;

static void InitImGui(EGLDisplay display, EGLSurface surface) {
    EGLint w = 0, h = 0;
    eglQuerySurface(display, surface, EGL_WIDTH, &w);
    eglQuerySurface(display, surface, EGL_HEIGHT, &h);
    if (w <= 0 || h <= 0) return;
    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    ImGuiIO& io = ImGui::GetIO();
    io.IniFilename = nullptr;
    io.DisplaySize = ImVec2((float)w, (float)h);
    ImGui_ImplOpenGL3_Init("#version 300 es");
    g_imguiInit = true;
    LOGI("ImGui جاهز (%dx%d)", w, h);
}

static EGLBoolean hook_eglSwapBuffers(EGLDisplay display, EGLSurface surface) {
    if (!g_imguiInit) InitImGui(display, surface);
    if (g_imguiInit) {
        ImGuiIO& io = ImGui::GetIO();
        if (io.DisplaySize.x <= 0 || io.DisplaySize.y <= 0) {
            EGLint w = 0, h = 0;
            eglQuerySurface(display, surface, EGL_WIDTH, &w);
            eglQuerySurface(display, surface, EGL_HEIGHT, &h);
            io.DisplaySize = ImVec2((float)w, (float)h);
        }
        ImGui_ImplOpenGL3_NewFrame();
        ImGui::NewFrame();
        ApplyMemoryFeatures();
        ModMenu::DrawMenu();
        ModMenu::DrawESP();
        ImGui::Render();
        GLint vp[4] = {0, 0, 0, 0};
        glGetIntegerv(GL_VIEWPORT, vp);
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        glViewport(vp[0], vp[1], vp[2], vp[3]);
    }
    return orig_eglSwapBuffers ? orig_eglSwapBuffers(display, surface) : EGL_FALSE;
}

static bool InstallEglHook() {
    void* egl = dlopen("libEGL.so", RTLD_NOW | RTLD_GLOBAL);
    if (!egl) {
        LOGE("dlopen libEGL.so فشل: %s", dlerror());
        return false;
    }
    void* sym = dlsym(egl, "eglSwapBuffers");
    if (!sym) {
        LOGE("dlsym eglSwapBuffers فشل");
        return false;
    }
    return mmhook::HookFunction(sym, (void*)&hook_eglSwapBuffers,
                                (void**)&orig_eglSwapBuffers);
}

// ---------------------------------------------------------------------
// خيط العمل: يثبت هوك الرسم، وينتظر libUE4.so، ويثبت هوكات اللعبة.
// ---------------------------------------------------------------------
static void WorkerThread() {
    std::this_thread::sleep_for(std::chrono::milliseconds(200));
    if (!InstallEglHook())
        LOGE("فشل هوك الرسم — القائمة ما راح تظهر (تحقق من لوج eglSwapBuffers)");

    uintptr_t base = 0;
    for (int i = 0; i < 120 && !base; ++i) { // حتى 60 ثانية
        base = mmhook::GetModuleBase("libUE4.so");
        if (!base) std::this_thread::sleep_for(std::chrono::milliseconds(500));
    }
    if (!base) {
        LOGE("libUE4.so ما انوجد خلال 60 ثانية — تأكد أن اللعبة حمّلته أصلاً");
        return;
    }
    LOGI("libUE4.so base = 0x%lx", (unsigned long)base);
    g_ue4Base = base;
    LOGI("السلاسل: GWorld=0x%lx | GodMode=SAFL_Health_SetInvulnerable@0x%lx",
         (unsigned long)Offsets::GWorld,
         (unsigned long)Offsets::SAFL_Health_SetInvulnerable);
}

// ---------------------------------------------------------------------
// استقبال لمسات الشاشة من جافا/سملي (ModMenu.touch)
// action: 0 = نزل، 1 = رفع، 2 = حركة (MotionEvent.getActionMasked)
// ---------------------------------------------------------------------
extern "C" JNIEXPORT void JNICALL
Java_ModMenu_touch(JNIEnv* /*env*/, jclass /*clazz*/, jfloat x, jfloat y, jint action) {
    if (!g_imguiInit) return;
    ImGuiIO& io = ImGui::GetIO();
    io.AddMousePosEvent(x, y);
    if (action == 0)      io.AddMouseButtonEvent(0, true);
    else if (action == 1) io.AddMouseButtonEvent(0, false);
}

static std::atomic<bool> g_workerStarted{false};
static void StartWorker() {
    if (g_workerStarted.exchange(true)) return;
    LOGI("ModMenu تحمّل — بدء خيط العمل");
    std::thread(WorkerThread).detach();
}

__attribute__((constructor)) static void ModMenuConstructor() {
    StartWorker();
}

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* /*vm*/, void* /*reserved*/) {
    StartWorker();
    return JNI_VERSION_1_6;
}
