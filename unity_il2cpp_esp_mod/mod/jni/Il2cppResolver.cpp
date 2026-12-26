#include "Il2cppResolver.h"
#include <dlfcn.h>
#include <android/log.h>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>

#define LOG_TAG "UnityEspMod"

Il2cppResolver g_il2cpp;

void Il2cppResolver::appendLog(const std::string& s) {
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "%s", s.c_str());
    std::lock_guard<std::mutex> lk(m_logMutex);
    if (!m_log.empty()) m_log += "\n";
    m_log += s;
    if (m_log.size() > 8192) m_log.erase(0, m_log.size() - 8192);
}

void Il2cppResolver::stage(const char* s) {
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "[STAGE] %s", s);
    // كل تشغيل جديد (S0) يصفّر الملف حتى يحتوي آخر محاولة فقط
    int flags = (s[0] == 'S' && s[1] == '0') ? (O_WRONLY | O_CREAT | O_TRUNC)
                                            : (O_WRONLY | O_CREAT | O_APPEND);
    int fd = open("/sdcard/Android/data/com.Chillgaming.oneState/files/UnityEspMod.log",
                  flags, 0644);
    if (fd < 0) return;
    std::string line = s;
    line += "\n";
    ssize_t w = write(fd, line.c_str(), line.size());
    (void)w;
    fsync(fd);
    close(fd);
}

#define SYM(member, funcname) do { \
    member = reinterpret_cast<decltype(member)>(dlsym(h, funcname)); \
    if (!member) appendLog(std::string("[E] dlsym failed: ") + funcname); \
} while (0)

bool Il2cppResolver::libraryLoaded() {
    // فحص آمن ١٠٠٪: dlopen بـ NOLOAD ما يحمّل شي وما ينادي أي كود il2cpp
    void* h = dlopen("libil2cpp.so", RTLD_NOLOAD | RTLD_LAZY);
    if (!h) return false;
    dlclose(h);
    return true;
}

bool Il2cppResolver::resolveSymbols() {
    if (m_symbolsReady) return true;
    // v9: حل الرموز فقط (dlopen NOLOAD + dlsym) — آمن من أي خيط، بلا أي استدعاء il2cpp
    void* h = dlopen("libil2cpp.so", RTLD_NOLOAD | RTLD_LAZY);
    if (!h) {
        static bool loggedWait = false;
        if (!loggedWait) { loggedWait = true; stage("I0 waiting-for-libil2cpp (NOLOAD)"); }
        return false;
    }
    stage("I1 libil2cpp handle OK");
    m_handle = h;

    SYM(m_domain_get, "il2cpp_domain_get");
    SYM(m_thread_attach, "il2cpp_thread_attach");
    SYM(m_thread_current, "il2cpp_thread_current");
    SYM(m_get_assemblies, "il2cpp_domain_get_assemblies");
    SYM(m_assembly_image, "il2cpp_assembly_get_image");
    SYM(m_class_from_name, "il2cpp_class_from_name");
    SYM(m_field_offset, "il2cpp_field_get_offset");
    SYM(m_field_type, "il2cpp_field_get_type");
    SYM(m_type_name, "il2cpp_type_get_name");
    SYM(m_field_from_name, "il2cpp_class_get_field_from_name");
    SYM(m_method_from_name, "il2cpp_class_get_method_from_name");
    SYM(m_runtime_invoke, "il2cpp_runtime_invoke");
    SYM(m_class_get_type, "il2cpp_class_get_type");
    SYM(m_type_get_object, "il2cpp_type_get_object");
    // il2cpp_value_unbox موجودة بمعظم نسخ Unity؛ إن غابت بنستخدم صندوق يدوي
    m_value_unbox = reinterpret_cast<il2cpp_value_unbox_t>(dlsym(h, "il2cpp_value_unbox"));
    SYM(m_class_parent, "il2cpp_class_get_parent");
    SYM(m_class_is_subclass_of, "il2cpp_class_is_subclass_of");
    // مقابض GC (اختيارية لكن مهمة ضد المؤشرات المعلّقة)
    m_gchandle_new = reinterpret_cast<il2cpp_gchandle_new_t>(dlsym(h, "il2cpp_gchandle_new"));
    m_gchandle_get_target = reinterpret_cast<il2cpp_gchandle_get_target_t>(dlsym(h, "il2cpp_gchandle_get_target"));
    m_gchandle_free = reinterpret_cast<il2cpp_gchandle_free_t>(dlsym(h, "il2cpp_gchandle_free"));
    appendLog(m_gchandle_new && m_gchandle_get_target
        ? "[I] GCHandle API متاح (حماية المؤشرات مفعّلة)"
        : "[!] GCHandle API غير متاح - المؤشرات الخام (خطر كراش أعلى)");

    if (!m_domain_get || !m_class_from_name || !m_runtime_invoke) {
        stage("I2 FAIL core il2cpp symbols missing");
        appendLog("[E] دوال il2cpp الأساسية ناقصة - نسخة Unity غريبة؟");
        return false;
    }
    stage("I2 core symbols OK");
    m_symbolsReady = true;
    return true;
}

bool Il2cppResolver::init() {
    // v9: تُستدعى من الخيط الرئيسي (خيط اللعبة) فقط — أول استدعاء il2cpp
    // فعلي (domain_get) من الخيط الخلفي كان يكرش، فعزلناه هنا نهائياً.
    if (m_ready) return true;
    if (!m_symbolsReady) return false; // الرموز تُحل من الخيط الخلفي فقط

    const Il2CppDomain* domain = m_domain_get();
    if (!domain) { stage("I3 FAIL domain null"); return false; }
    stage("I3 domain OK");
    if (m_thread_attach) m_thread = m_thread_attach(domain);
    stage("I4 thread attached");
    appendLog("[I] il2cpp متصل بنجاح");

    // v8: تأكد أن il2cpp أنهى تهيئته فعلاً قبل لمس أي شيء آخر —
    // إن كانت الـ assemblies غير ثابتة بعد، أعد المحاولة من الخارج
    if (m_get_assemblies) {
        size_t c1 = 0, c2 = 0;
        const Il2CppAssembly** a1 = m_get_assemblies(domain, &c1);
        usleep(300 * 1000);
        const Il2CppAssembly** a2 = m_get_assemblies(domain, &c2);
        char buf[128];
        snprintf(buf, sizeof(buf), "I4b assemblies c1=%zu c2=%zu", c1, c2);
        stage(buf);
        if (!a1 || !a2 || c1 == 0 || c1 != c2) {
            stage("I4b FAIL assemblies not stable yet - retry");
            return false;
        }
    }

    unityObjectClass = findClass("UnityEngine", "Object");
    componentClass   = findClass("UnityEngine", "Component");
    transformClass   = findClass("UnityEngine", "Transform");
    cameraClass      = findClass("UnityEngine", "Camera");
    resourcesClass   = findClass("UnityEngine", "Resources");
    screenClass      = findClass("UnityEngine", "Screen");
    stage("I5 unity classes resolved");
    appendLog("[I] UnityEngine.Object=" + std::string(unityObjectClass ? "OK" : "MISSING"));
    appendLog("[I] UnityEngine.Camera=" + std::string(cameraClass ? "OK" : "MISSING"));

    m_ready = true;
    return true;
}

void Il2cppResolver::ensureThreadAttached() {
    // v9: أول استدعاء من الخيط الرئيسي يكمل التهيئة (domain/attach/classes)
    if (!m_ready) {
        init();
        if (!m_ready) return;
    }
    if (!m_domain_get || !m_thread_attach) return;
    if (m_thread_current && m_thread_current()) return;
    const Il2CppDomain* domain = m_domain_get();
    if (domain) m_thread_attach(domain);
}

Il2CppClass* Il2cppResolver::findClass(const std::string& ns, const std::string& name) {
    if (!m_domain_get || !m_get_assemblies || !m_assembly_image || !m_class_from_name) return nullptr;
    const Il2CppDomain* domain = m_domain_get();
    if (!domain) return nullptr;
    size_t count = 0;
    const Il2CppAssembly** assemblies = m_get_assemblies(domain, &count);
    if (!assemblies) return nullptr;
    for (size_t i = 0; i < count; i++) {
        const Il2CppImage* img = m_assembly_image(assemblies[i]);
        if (!img) continue;
        Il2CppClass* k = m_class_from_name(img, ns.c_str(), name.c_str());
        if (k) return k;
    }
    return nullptr;
}

Il2CppClass* Il2cppResolver::findClassAnyImage(const std::string& name) {
    // جرّب namespace فاضي أولاً بكل الـ assemblies، وبعدها كلاس جاهز من GameConfig
    if (!m_domain_get || !m_get_assemblies || !m_assembly_image || !m_class_from_name) return nullptr;
    const Il2CppDomain* domain = m_domain_get();
    if (!domain) return nullptr;
    size_t count = 0;
    const Il2CppAssembly** assemblies = m_get_assemblies(domain, &count);
    if (!assemblies) return nullptr;
    for (size_t i = 0; i < count; i++) {
        const Il2CppImage* img = m_assembly_image(assemblies[i]);
        if (!img) continue;
        Il2CppClass* k = m_class_from_name(img, "", name.c_str());
        if (k) return k;
    }
    return nullptr;
}

uint32_t Il2cppResolver::pinObject(void* obj) {
    if (!obj || !m_gchandle_new) return 0;
    return m_gchandle_new(obj, false);
}

void* Il2cppResolver::pinnedTarget(uint32_t handle) {
    if (!handle || !m_gchandle_get_target) return nullptr;
    return m_gchandle_get_target(handle);
}

void Il2cppResolver::unpinObject(uint32_t handle) {
    if (!handle || !m_gchandle_free) return;
    m_gchandle_free(handle);
}

bool Il2cppResolver::isInstanceOf(void* obj, Il2CppClass* klass) const {
    if (!obj || !klass) return false;
    Il2CppClass* oc = objectClass(obj);
    if (!oc) return false;
    if (oc == klass) return true;
    if (m_class_is_subclass_of) return m_class_is_subclass_of(oc, klass, true);
    for (Il2CppClass* k = oc; k; k = m_class_parent ? m_class_parent(k) : nullptr) {
        if (k == klass) return true;
        if (!m_class_parent) break;
    }
    return false;
}

size_t Il2cppResolver::fieldOffset(Il2CppClass* klass, const std::string& fieldName) {
    if (!klass || fieldName.empty() || !m_field_from_name) return SIZE_MAX;
    Il2CppField* f = m_field_from_name(klass, fieldName.c_str());
    if (!f) return SIZE_MAX;
    return m_field_offset(f);
}

size_t Il2cppResolver::fieldOffsetWalk(Il2CppClass* klass, const std::string& fieldName) {
    // il2cpp_class_get_field_from_name تبحث بالكلاس الحالي فقط ببعض النسخ؛
    // مثلاً cachedEntity معرّف بـ EntityProvider الأب. نمشي بالوراثة احتياطياً.
    for (Il2CppClass* k = klass; k; k = m_class_parent ? m_class_parent(k) : nullptr) {
        size_t off = fieldOffset(k, fieldName);
        if (off != SIZE_MAX) return off;
        if (!m_class_parent) break;
    }
    return SIZE_MAX;
}

Il2CppMethod* Il2cppResolver::findMethod(Il2CppClass* klass, const std::string& name, int args) {
    if (!klass || !m_method_from_name) return nullptr;
    // args<0: جرّب 0..3 (il2cpp_class_get_method_from_name تحتاج العدد بالضبط)
    if (args >= 0) return m_method_from_name(klass, name.c_str(), args);
    for (int n = 0; n <= 3; n++) {
        Il2CppMethod* m = m_method_from_name(klass, name.c_str(), n);
        if (m) return m;
    }
    return nullptr;
}

Il2CppObject* Il2cppResolver::invoke(Il2CppMethod* method, void* obj, void** params) {
    if (!method || !m_runtime_invoke) return nullptr;
    void* exc = nullptr;
    Il2CppObject* r = m_runtime_invoke(method, obj, params, &exc);
    m_lastInvokeException = (exc != nullptr);
    return r;
}

bool Il2cppResolver::takeInvokeException() {
    bool v = m_lastInvokeException;
    m_lastInvokeException = false;
    return v;
}

void* Il2cppResolver::unboxValue(void* boxed) {
    if (!boxed) return nullptr;
    if (m_value_unbox) return m_value_unbox(reinterpret_cast<Il2CppObject*>(boxed));
    // احتياطي يدوي: الـboxed struct بعد ترويسة Il2CppObject (klass+monitor=16 بايت)
    return (char*)boxed + sizeof(void*) * 2;
}

std::vector<void*> Il2cppResolver::findObjectsOfType(Il2CppClass* klass) {
    std::vector<void*> result;
    if (!klass || !resourcesClass || !m_class_get_type || !m_type_get_object) return result;

    Il2CppObject* typeObj = m_type_get_object(m_class_get_type(klass));
    if (!typeObj) return result;

    Il2CppMethod* m = findMethod(resourcesClass, "FindObjectsOfTypeAll", 1);
    if (!m) return result;

    void* params[] = { typeObj };
    Il2CppObject* arr = invoke(m, nullptr, params);
    if (!arr) return result;

    // Il2CppArray: {klass, monitor, bounds, max_length} وبعدها العناصر
    struct ArrayLayout { void* klass; void* monitor; void* bounds; uintptr_t max_length; };
    auto* layout = reinterpret_cast<ArrayLayout*>(arr);
    if (layout->max_length > 4096) return result; // حماية من قراءة غلط
    auto** data = reinterpret_cast<void**>(layout + 1);
    for (uintptr_t i = 0; i < layout->max_length; i++)
        if (data[i]) result.push_back(data[i]);
    return result;
}

std::string Il2cppResolver::readIl2CppString(void* strObj) {
    if (!strObj) return "";
    auto* s = reinterpret_cast<Il2CppStringView*>(strObj);
    std::string out;
    out.reserve(s->length);
    for (int32_t i = 0; i < s->length; i++) {
        uint32_t c = s->chars[i];
        if (c < 0x80) out += (char)c;
        else if (c < 0x800) { out += (char)(0xC0 | (c >> 6)); out += (char)(0x80 | (c & 0x3F)); }
        else { out += (char)(0xE0 | (c >> 12)); out += (char)(0x80 | ((c >> 6) & 0x3F)); out += (char)(0x80 | (c & 0x3F)); }
    }
    return out;
}

bool Il2cppResolver::readBool(void* obj, size_t off) {
    if (!obj || off == SIZE_MAX) return false;
    return *(bool*)((uintptr_t)obj + off);
}
int Il2cppResolver::readInt(void* obj, size_t off) {
    if (!obj || off == SIZE_MAX) return 0;
    return *(int*)((uintptr_t)obj + off);
}
float Il2cppResolver::readFloat(void* obj, size_t off) {
    if (!obj || off == SIZE_MAX) return 0.f;
    return *(float*)((uintptr_t)obj + off);
}
void* Il2cppResolver::readPtr(void* obj, size_t off) {
    if (!obj || off == SIZE_MAX) return nullptr;
    return *(void**)((uintptr_t)obj + off);
}
