// =====================================================================
// Mirage City — ESP Only (JNI_OnLoad)
// ينتظر تحميل libUE4.so ويثبّت هوك eglSwapBuffers حتى يرسم قائمة
// ESP بـ ImGui فوق اللعبة. بدون أي ميزات غش — ESP فقط.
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

static uintptr_t g_ue4Base = 0;

// ---------------------------------------------------------------------
// هوك eglSwapBuffers: هنا نرسم قائمة ESP فوق اللعبة.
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
    LOGI("ImGui جاهز (%dx%d) — ESP Only", w, h);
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
        ModMenu::DrawMenu();   // قائمة ESP
        ModMenu::DrawESP();    // رسم ESP فوق اللعبة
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
// خيط العمل: يثبت هوك الرسم وينتظر libUE4.so (لأوفسيتات ESP).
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
    g_ue4Base = base;
    LOGI("libUE4.so base = 0x%lx — ESP جاهز (GWorld slot=0x%lx)",
         (unsigned long)base, (unsigned long)Offsets::GWorld);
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
    LOGI("ModMenu (ESP Only) تحمّل — بدء خيط العمل");
    std::thread(WorkerThread).detach();
}

__attribute__((constructor)) static void ModMenuConstructor() {
    StartWorker();
}

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* /*vm*/, void* /*reserved*/) {
    StartWorker();
    return JNI_VERSION_1_6;
}
