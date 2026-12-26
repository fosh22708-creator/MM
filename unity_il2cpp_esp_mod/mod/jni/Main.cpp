#include <jni.h>
#include <pthread.h>
#include <unistd.h>
#include "Il2cppResolver.h"
#include "UnityEsp.h"

static volatile bool g_started = false;
static volatile bool g_ready = false;

static void* initThread(void*) {
    g_il2cpp.stage("S1 initThread started");
    // انتظر تحميل libil2cpp.so من اللعبة (NOLOAD فقط - داخل init)
    for (int i = 0; i < 600; i++) {   // حتى ~5 دقائق كحد أقصى
        g_il2cpp.ensureThreadAttached();
        if (g_il2cpp.init()) {
            g_il2cpp.stage("S2 il2cpp init OK - settling 1.5s");
            usleep(1500 * 1000); // فترة استقرار: دع Unity يكمل تهيئته بالكامل
            // الكاميرا/المشهد قد ما يكون جاهز بأول محاولة - أعد المحاولة بهدوء
            for (int k = 0; k < 30 && !g_ready; k++) {
                if (g_esp.init()) { g_ready = true; break; }
                usleep(1000 * 1000);
            }
            if (!g_ready) g_il2cpp.appendLog("[E] ESP init فشل بعد محاولات - شوف اللوج");
            else g_il2cpp.stage("S3 ESP READY");
            break;
        }
        usleep(500 * 1000);
    }
    g_il2cpp.stage("S4 initThread exiting");
    return nullptr;
}

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm, void*) {
    (void)vm;
    g_il2cpp.stage("S0 JNI_OnLoad entered");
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
    if (!g_ready) return env->NewStringUTF("");
    g_il2cpp.ensureThreadAttached();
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
