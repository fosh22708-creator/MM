#include <jni.h>
#include <pthread.h>
#include <unistd.h>
#include <ctime>
#include "Il2cppResolver.h"
#include "UnityEsp.h"

static volatile bool g_started = false;
static volatile bool g_ready = false;

static void* initThread(void*) {
    // v9: الخيط الخلفي يفعل شيئين آمنين فقط: (١) انتظار تحميل اللعبة
    // لـlibil2cpp عبر dlopen NOLOAD، (٢) حل الرموز بـ dlsym. لا ينادي أي
    // دالة il2cpp أبداً — التهيئة الفعلية على الخيط الرئيسي (انظر isReady).
    g_il2cpp.stage("S1 initThread started");
    bool loaded = false;
    for (int i = 0; i < 480 && !loaded; i++) {  // حتى ~2 دقيقة
        loaded = g_il2cpp.libraryLoaded();
        if (!loaded) usleep(250 * 1000);
    }
    if (!loaded) {
        g_il2cpp.stage("S1b FAIL libil2cpp never appeared");
        g_il2cpp.appendLog("[E] libil2cpp.so ما ظهرت أبداً");
        return nullptr;
    }
    g_il2cpp.stage("S1b libil2cpp loaded by game - settling 3s");
    usleep(3000 * 1000); // دع UnityMain يكمل il2cpp_init بهدوء
    if (g_il2cpp.resolveSymbols()) {
        g_il2cpp.stage("S2 symbols resolved (bg thread, zero il2cpp calls)");
    } else {
        g_il2cpp.stage("S2 FAIL symbols unresolved");
    }
    g_il2cpp.stage("S4 initThread exiting - il2cpp init deferred to main thread");
    return nullptr;
}

static int64_t mainNowMs() {
    struct timespec ts{};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

// v9: التهيئة الكاملة على الخيط الحالي (الرئيسي/واجهة المستخدم — خيط اللعبة نفسه)
static void tryInitOnThisThread() {
    if (g_ready) return;
    static int64_t lastTryMs = 0;
    int64_t t = mainNowMs();
    if (t - lastTryMs < 500) return; // محاولة كل نصف ثانية كحد أقصى
    lastTryMs = t;
    g_il2cpp.ensureThreadAttached(); // يكمل init() عند أول استدعاء من هذا الخيط
    if (g_il2cpp.ready() && g_esp.init()) {
        g_ready = true;
        g_il2cpp.stage("S3 ESP READY (init on main thread)");
    }
}

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm, void*) {
    (void)vm;
    g_il2cpp.stage("S0 JNI_OnLoad entered v9");
    if (!g_started) {
        g_started = true;
        pthread_t t;
        if (pthread_create(&t, nullptr, initThread, nullptr) == 0) {
            pthread_detach(t);
        } else {
            g_started = false;
            g_il2cpp.appendLog("[E] فشل إنشاء خيط التهيئة");
        }
    }
    return JNI_VERSION_1_6;
}

extern "C" JNIEXPORT jboolean JNICALL
Java_com_modmenu_ModLoader_isReady(JNIEnv*, jclass) {
    // يُستدعى من خيط الواجهة كل فريم تقريباً — هنا تتم التهيئة الآمنة
    tryInitOnThisThread();
    return g_ready ? JNI_TRUE : JNI_FALSE;
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_modmenu_ModLoader_getLog(JNIEnv* env, jclass) {
    std::string s = g_il2cpp.log();
    if (g_ready) {
        char buf[128];
        snprintf(buf, sizeof(buf), "\n[I] players drawn: %d", g_esp.lastPlayerCount());
        s += buf;
    }
    return env->NewStringUTF(s.c_str());
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_modmenu_ModLoader_getEspData(JNIEnv* env, jclass, jint viewW, jint viewH) {
    tryInitOnThisThread();
    if (!g_ready) return env->NewStringUTF("");
    std::string data = g_esp.buildEspData(g_espSettings, viewW, viewH);
    return env->NewStringUTF(data.c_str());
}

extern "C" JNIEXPORT void JNICALL
Java_com_modmenu_ModLoader_updateSettings(JNIEnv*, jclass,
        jboolean enabled, jboolean box, jboolean name, jboolean health,
        jboolean armor, jboolean dist, jboolean lines, jboolean onlyPlayers,
        jboolean hideDead, jboolean showSelf, jfloat maxDist, jint maxHealth) {
    g_espSettings.enabled = enabled;
    g_espSettings.showBox = box;
    g_espSettings.showName = name;
    g_espSettings.showHealth = health;
    g_espSettings.showArmor = armor;
    g_espSettings.showDistance = dist;
    g_espSettings.showLines = lines;
    g_espSettings.onlyPlayers = onlyPlayers;
    g_espSettings.hideDead = hideDead;
    g_espSettings.showSelf = showSelf;
    g_espSettings.maxDistance = maxDist;
    g_espSettings.maxHealth = maxHealth > 0 ? maxHealth : 100;
}

extern "C" JNIEXPORT jint JNICALL
Java_com_modmenu_ModLoader_getPlayerCount(JNIEnv*, jclass) {
    return g_esp.lastPlayerCount();
}
