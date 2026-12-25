// =====================================================================
// Mirage City Mod Menu — نقطة الدخول (JNI_OnLoad)
// ينتظر تحميل libUE4.so، يثبّت هوك eglSwapBuffers حتى يرسم قائمة
// ImGui فوق اللعبة، ويثبت هوكات اللعبة حسب الأوفسيتات (Offsets.h).
// =====================================================================
#include <jni.h>
#include <dlfcn.h>
#include <thread>
#include <chrono>
#include <atomic>
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <android/log.h>

#include "imgui.h"
#include "backends/imgui_impl_opengl3.h"
#include "Hook.h"
#include "Offsets.h"
#include "Menu.h"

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

// ---------------------------------------------------------------------
// مثال هوك: دالة الضرر. عدّل الـ signature والأوفسيت حسب SDK دالتك.
// لحد ما تضبط Offsets::TakeDamage الهوك أصلاً ما يتثبت (شوف تحت).
// ---------------------------------------------------------------------
using TakeDamageFn = float (*)(void* self, float damage);
static TakeDamageFn orig_TakeDamage = nullptr;
static float hook_TakeDamage(void* self, float damage) {
    if (ModMenu::g_cfg.godMode) damage = 0.0f; // God Mode
    return orig_TakeDamage ? orig_TakeDamage(self, damage) : 0.0f;
}

static uintptr_t g_ue4Base = 0;

static void InstallGameHooks(uintptr_t base) {
    g_ue4Base = base;
    if (Offsets::TakeDamage) {
        mmhook::HookFunction((void*)(base + Offsets::TakeDamage),
                             (void*)&hook_TakeDamage,
                             (void**)&orig_TakeDamage);
    } else {
        LOGI("Offsets::TakeDamage = 0 — God Mode يحتاج أوفسيت من SDK اللعبة");
    }
    // TODO: أضف هنا هوكات ثانية بنفس النمط (ذخيرة، سرعة مركبة...)
}

// ---------------------------------------------------------------------
// تطبّق كل فريم المميّزات اللي تعتمد على كتابة قيم بالذاكرة.
// مثال سرعة اللاعب (يحتاج سلسلة مؤشرات صحيحة من الـ SDK):
//   uintptr_t world  = ReadPtr(g_ue4Base + Offsets::GWorld);
//   uintptr_t player = world ? ReadPtr(world + Offsets::LocalPlayer) : 0;
//   if (player && Offsets::PlayerSpeed)
//       WriteFloat(player + Offsets::PlayerSpeed,
//                  600.0f * ModMenu::g_cfg.playerSpeedMul); // 600 = سرعة أساسية مثال
// ---------------------------------------------------------------------
static void ApplyMemoryFeatures() {
    if (!g_ue4Base) return;
    if (Offsets::PlayerSpeed && Offsets::GWorld) {
        uintptr_t world = ReadPtr(g_ue4Base + Offsets::GWorld);
        if (world) {
            // TODO: فعّل المثال بالتعليق فوق بعد ما تضبط Offsets::LocalPlayer
            (void)world;
        }
    }
    (void)&ReadFloat;
    (void)&WriteInt;
}

// ---------------------------------------------------------------------
// هوك eglSwapBuffers: هنا نرسم قائمة ImGui فوق اللعبة.
// (يعمل إذا اللعبة تستعمل OpenGL ES — إذا Vulkan شوف README)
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
    ImGui::StyleColorsDark();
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
    // مهلة قصيرة حتى تخلص اللعبة تحميل المكتبات (خصوصاً إذا تحمّلنا
    // كـ DT_NEEDED قبل libUE4.so) — الخيط ينتظر القاعدة تحت أصلاً.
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
    InstallGameHooks(base);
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

// DT_NEEDED لا يستدعي JNI_OnLoad بالضرورة، لذلك نبدأ من constructor
// أيضاً. الـ atomic يمنع تشغيل خيطين إذا اللعبة حمّلت المكتبة مرتين.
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
