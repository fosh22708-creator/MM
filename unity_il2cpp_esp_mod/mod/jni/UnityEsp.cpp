#include "UnityEsp.h"
#include "Il2cppResolver.h"
#include "GameConfig.h"
#include <cmath>
#include <cstdio>
#include <ctime>

UnityEsp g_esp;
EspSettings g_espSettings;

static int64_t nowMs() {
    struct timespec ts{};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

static float vecDist(const Vector3& a, const Vector3& b) {
    float dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z;
    return std::sqrt(dx * dx + dy * dy + dz * dz);
}

bool UnityEsp::init() {
    g_il2cpp.stage("E0 esp.init enter");
    if (!g_il2cpp.ready()) { g_il2cpp.appendLog("[E] ESP: il2cpp مو جاهز"); return false; }
    if (!resolveStaticTypes()) return false;
    g_il2cpp.stage("E1 static types OK");
    m_world = resolveWorld();
    g_il2cpp.stage(m_world ? "E2 world resolved" : "E2 world null (fallback later)");
    if (!m_world) g_il2cpp.appendLog("[!] ESP: World.Default ما وُجدت بعد - البوكس يشتغل، الاسم/الدم يتعبّأ لاحقاً");
    // ملاحظة v6: لا نحل الـ stashes هنا (خيط خلفي وقت تهيئة اللعبة) — تُحل كسولاً
    // من buildEspData على خيط الواجهة عندما يستقر العالم.
    m_readyAtMs = nowMs();
    m_ready = true;
    g_il2cpp.appendLog("[I] ESP init OK (PedViewProvider paths resolved)");
    return true;
}

bool UnityEsp::resolveStaticTypes() {
    auto& R = g_il2cpp;

    m_providerClass = R.findClass(PED_PROVIDER_NAMESPACE, PED_PROVIDER_CLASS);
    if (!m_providerClass) m_providerClass = R.findClassAnyImage(PED_PROVIDER_CLASS);
    if (!m_providerClass) { R.appendLog("[E] ESP: PedViewProvider ما وُجد"); return false; }

    m_offSerializedData = R.fieldOffsetWalk(m_providerClass, FIELD_SERIALIZED_DATA);
    m_offCachedEntity   = R.fieldOffsetWalk(m_providerClass, FIELD_CACHED_ENTITY);
    if (m_offSerializedData == SIZE_MAX) m_offSerializedData = 0x28;  // من الـdump
    if (m_offCachedEntity == SIZE_MAX)   m_offCachedEntity = 0x20;   // من الـdump

    // أوفسيتات داخل struct الـ PedView (نسبية لبداية الـ struct)
    Il2CppClass* pedViewClass = R.findClass(PED_PROVIDER_NAMESPACE, PEDVIEW_STRUCT_CLASS);
    if (!pedViewClass) pedViewClass = R.findClassAnyImage(PEDVIEW_STRUCT_CLASS);
    m_offRoot = PEDVIEW_ROOT_OFFSET_FALLBACK;
    m_offHead = PEDVIEW_HEAD_OFFSET_FALLBACK;
    if (pedViewClass) {
        size_t r = R.fieldOffset(pedViewClass, FIELD_ROOT_TRANSFORM);
        size_t h = R.fieldOffset(pedViewClass, FIELD_HEAD_BONE);
        if (r != SIZE_MAX) m_offRoot = r;
        if (h != SIZE_MAX) m_offHead = h;
    }
    char buf[256];
    snprintf(buf, sizeof(buf), "[I] ESP offsets: serializedData=0x%zx root=+0x%zx head=+0x%zx entity=0x%zx",
             m_offSerializedData, m_offRoot, m_offHead, m_offCachedEntity);
    R.appendLog(buf);

    // World.get_Default
    Il2CppClass* worldClass = R.findClass(MORPEH_WORLD_NAMESPACE, MORPEH_WORLD_CLASS);
    if (worldClass) m_worldGetDefault = R.findMethod(worldClass, "get_Default", 0);
    if (!m_worldGetDefault) R.appendLog("[!] ESP: World.get_Default ما وُجد");

    // Unity APIs
    if (R.cameraClass) {
        m_camGetMain = R.findMethod(R.cameraClass, "get_main", 0);
        m_camWorldToScreen = R.findMethod(R.cameraClass, "WorldToScreenPoint", 1);
    }
    if (R.componentClass) {
        m_compGetTransform = R.findMethod(R.componentClass, "get_transform", 0);
        m_compGetGameObject = R.findMethod(R.componentClass, "get_gameObject", 0);
    }
    if (R.transformClass) m_transGetPosition = R.findMethod(R.transformClass, "get_position", 0);
    if (R.screenClass) {
        m_screenGetWidth  = R.findMethod(R.screenClass, "get_width", 0);
        m_screenGetHeight = R.findMethod(R.screenClass, "get_height", 0);
    }
    Il2CppClass* goClass = R.findClass("UnityEngine", "GameObject");
    if (goClass) m_goActiveInHierarchy = R.findMethod(goClass, "get_activeInHierarchy", 0);

    if (!m_camGetMain || !m_camWorldToScreen || !m_transGetPosition) {
        R.appendLog("[E] ESP: دوال كاميرا/ترانسفورم ناقصة");
        return false;
    }
    return true;
}

void* UnityEsp::resolveWorld() {
    if (m_worldGetDefault) {
        void* w = g_il2cpp.invoke(m_worldGetDefault, nullptr);
        if (w) return w;
    }
    return nullptr;
}

bool UnityEsp::tryWorldFallback(void* firstProvider) {
    // PedViewProvider.stash (Stash<PedView>) -> .world (داخل Stash<T>)
    auto& R = g_il2cpp;
    size_t offStash = R.fieldOffsetWalk(m_providerClass, "stash");
    if (offStash == SIZE_MAX) offStash = 0x1C0; // من الـdump
    void* stash = R.readPtr(firstProvider, offStash);
    if (!stash) return false;
    Il2CppClass* stashClass = R.objectClass(stash);
    size_t offWorld = R.fieldOffsetWalk(stashClass, "world");
    if (offWorld == SIZE_MAX) return false;
    m_world = R.readPtr(stash, offWorld);
    return m_world != nullptr;
}

bool UnityEsp::resolveStash(const char* ns, const char* cls, StashRef& out) {
    auto& R = g_il2cpp;
    out = StashRef{};
    if (!m_world) return false;
    Il2CppClass* compClass = R.findClass(ns, cls);
    if (!compClass) compClass = R.findClassAnyImage(cls);
    if (!compClass) { R.appendLog(std::string("[!] Stash: الكلاس ما وُجد ") + cls); return false; }

    Il2CppMethod* getStash = R.findMethod(compClass, "GetStash", 1);
    if (!getStash) { R.appendLog(std::string("[!] Stash: GetStash مفقودة ") + cls); return false; }

    void* params[] = { m_world };
    Il2CppObject* obj = R.invoke(getStash, nullptr, params);
    if (!obj) { R.appendLog(std::string("[!] Stash: GetStash رجعت null ") + cls); return false; }

    out.obj = obj;
    Il2CppClass* instClass = R.objectClass(obj);
    out.has = R.findMethod(instClass, "Has", 1);
    out.getBoxed = R.findMethod(instClass, "GetBoxed", 2);
    if (!out.has) R.appendLog(std::string("[!] Stash: Has مفقودة على ") + cls);
    return true;
}

void UnityEsp::resolveAllStashes() {
    resolveStash(HEALTH_NAMESPACE, HEALTH_CLASS, m_stHealth);
    resolveStash(HEALTH_NAMESPACE, ARMOR_CLASS, m_stArmor);
    resolveStash(DIGITALID_NAMESPACE, DIGITALID_CLASS, m_stDigitalId);
    resolveStash(PEDVIEWLOCAL_NAMESPACE, PEDVIEWLOCAL_CLASS, m_stLocal);
    resolveStash(DIGITALID_NAMESPACE, LOCALPLAYER_CLASS, m_stLocalPlayer);
    resolveStash(PEDVIEWLOCAL_NAMESPACE, PEDVIEWDEAD_CLASS, m_stDead);
    resolveStash(PEDNPC_NAMESPACE, PEDNPC_CLASS, m_tagNpc);
    g_il2cpp.appendLog("[I] ESP stashes resolved (Health/Armor/DigitalId/Local/NPC/Dead)");
}

bool UnityEsp::stashHas(StashRef& st, uint64_t entityPacked) {
    if (m_ecsDisabled || !st.obj || !st.has) return false;
    void* params[] = { &entityPacked };
    Il2CppObject* r = g_il2cpp.invoke(reinterpret_cast<Il2CppMethod*>(st.has), st.obj, params);
    if (g_il2cpp.takeInvokeException()) {
        if (++m_ecsFailures > 30) {
            m_ecsDisabled = true;
            g_il2cpp.appendLog("[!] ESP: ECS enrichment معطّل (أخطاء متكررة) - وضع البوكس فقط");
        }
        return false;
    }
    if (!r) return false;
    void* u = g_il2cpp.unboxValue(r);
    return u && *reinterpret_cast<bool*>(u);
}

int UnityEsp::stashGetInt(StashRef& st, uint64_t entityPacked) {
    if (m_ecsDisabled || !st.obj || !st.getBoxed) return -1;
    bool exists = false;
    void* params[] = { &entityPacked, &exists };
    Il2CppObject* r = g_il2cpp.invoke(reinterpret_cast<Il2CppMethod*>(st.getBoxed), st.obj, params);
    if (g_il2cpp.takeInvokeException()) {
        if (++m_ecsFailures > 30) m_ecsDisabled = true;
        return -1;
    }
    if (!r || !exists) return -1;
    void* u = g_il2cpp.unboxValue(r);
    if (!u) return -1;
    return *reinterpret_cast<int*>(u); // Health.value / Armor.value عند 0x0
}

uint32_t UnityEsp::stashGetUint(StashRef& st, uint64_t entityPacked) {
    int v = stashGetInt(st, entityPacked);
    return v < 0 ? 0 : (uint32_t)v;
}

std::string UnityEsp::buildEspData(const EspSettings& s, int viewW, int viewH) {
    auto& R = g_il2cpp;
    m_lastCount = 0;
    if (!m_ready || !s.enabled) return "";

    // فترة سماح بعد التهيئة: المشهد بعده يتحمّل والكائنات تتبدّل بسرعة —
    // أي استدعاء il2cpp بهاللحظة خطر كراش. انتظر استقرار اللعبة أولاً.
    if (nowMs() - m_readyAtMs < 2000) return "";
    { static bool b0 = false; if (!b0) { b0 = true; R.stage("B0 buildEspData first (post-grace)"); } }

    // تحديث العالم إن تغيّر (دخول خادم جديد...) - كل 120 فريم فقط لتخفيف الحمل
    if (!m_world || (m_frameCounter++ % 120 == 0)) {
        void* curWorld = resolveWorld();
        if (curWorld && curWorld != m_world) m_world = curWorld;
    }

    // حل الـ stashes كسولاً على هذا الخيط عندما يتوفر عالم مستقر
    if (m_world && m_stashWorld != m_world) {
        m_stashWorld = m_world;
        R.stage("B1 stashes resolving (GetStash invokes)");
        resolveAllStashes();
        R.stage("B2 stashes done");
    }

    { static bool b3 = false; if (!b3) { b3 = true; R.stage("B3 camera.main invoke"); } }
    Il2CppObject* camObj = R.invoke(m_camGetMain, nullptr);
    if (!camObj) return "";
    { static bool b4 = false; if (!b4) { b4 = true; R.stage("B4 camera.main OK"); } }

    // مقاسات الشاشة الحقيقية (WorldToScreenPoint ترجع بكسلاتها)
    int scrW = viewW, scrH = viewH;
    if (m_screenGetWidth)  { int v = R.invokeValue<int>(m_screenGetWidth, nullptr, nullptr, 0);  if (v > 0) scrW = v; }
    if (m_screenGetHeight) { int v = R.invokeValue<int>(m_screenGetHeight, nullptr, nullptr, 0); if (v > 0) scrH = v; }
    if (scrW <= 0 || scrH <= 0 || viewW <= 0 || viewH <= 0) return "";
    float scaleX = (float)viewW / scrW, scaleY = (float)viewH / scrH;

    // موقع الكاميرا (للمسافة)
    Vector3 camPos{0, 0, 0};
    if (m_compGetTransform) {
        Il2CppObject* camTr = R.invoke(m_compGetTransform, camObj);
        if (camTr) camPos = R.invokeValue<Vector3>(m_transGetPosition, camTr, nullptr, camPos);
    }

    // تحديث قائمة اللاعبين كل 250ms فقط (FindObjectsOfTypeAll ثقيل جداً كل فريم
    // ويسبب ضغط GC/تجميد خصوصاً ببداية تحميل المشهد)
    int64_t now = nowMs();
    bool haveProviders = R.gchandleAvailable() ? !m_providerHandles.empty() : !m_cachedProviders.empty();
    if (!haveProviders || now - m_lastProviderRefreshMs >= 250) {
        { static bool b5 = false; if (!b5) { b5 = true; R.stage("B5 findObjectsOfType invoke"); } }
        std::vector<void*> found = R.findObjectsOfType(m_providerClass);
        { std::string bs = "B6 findObjects count=" + std::to_string(found.size()); R.stage(bs.c_str()); }
        m_lastProviderRefreshMs = now;
        // v6: ثبّت الكائنات بمقابض GC (تبقى حية ومؤشراتها محدّثة دائماً)
        for (uint32_t h : m_providerHandles) R.unpinObject(h);
        for (uint32_t h : m_rootHandles) R.unpinObject(h);
        for (uint32_t h : m_headHandles) R.unpinObject(h);
        m_providerHandles.clear();
        m_rootHandles.clear();
        m_headHandles.clear();
        m_cachedProviders.clear();
        if (R.gchandleAvailable()) {
            for (void* o : found) {
                uint32_t h = R.pinObject(o);
                if (!h) continue;
                // v10: ثبّت الـ Transforms أيضاً — تُقرأ الآن والكائنات طازجة،
                // وتبقى حية ومؤشراتها محدّثة حتى بعد تبدّل/تفريغ المشهد
                uintptr_t base = (uintptr_t)o + m_offSerializedData;
                void* rootPtr = R.readPtr((void*)base, m_offRoot);
                void* headPtr = R.readPtr((void*)base, m_offHead);
                m_providerHandles.push_back(h);
                m_rootHandles.push_back(rootPtr ? R.pinObject(rootPtr) : 0);
                m_headHandles.push_back(headPtr ? R.pinObject(headPtr) : 0);
            }
        } else {
            m_cachedProviders = found;
        }
        if (!m_world) {
            void* firstProv = R.gchandleAvailable()
                ? (m_providerHandles.empty() ? nullptr : R.pinnedTarget(m_providerHandles[0]))
                : (m_cachedProviders.empty() ? nullptr : m_cachedProviders[0]);
            if (firstProv && tryWorldFallback(firstProv)) {
                m_stashWorld = m_world;
                resolveAllStashes();
            }
        }
    }
    Il2CppMethod* compGetGO = m_compGetGameObject;

    std::string out;
    char line[512];
    int drawn = 0;

    size_t provCount = R.gchandleAvailable() ? m_providerHandles.size() : m_cachedProviders.size();
    for (size_t pi = 0; pi < provCount; pi++) {
        void* prov = R.gchandleAvailable() ? R.pinnedTarget(m_providerHandles[pi])
                                           : m_cachedProviders[pi];
        if (!prov) continue;
        // حماية: تأكد المؤشر ما زال بروفايدراً صالحاً (GC/مشهد متبدّل)
        if (!R.isInstanceOf(prov, m_providerClass)) continue;
        if (drawn >= 128) break;

        // v10: فحص النشاط أولاً — البروفايدرز المدمّرة (تبدّل المشهد) تُتخطى
        // قبل لمس أي Transform، فاستدعاءاتها على كائنات ميتة خطرة
        if (m_goActiveInHierarchy && compGetGO) {
            Il2CppObject* go = R.invoke(compGetGO, prov);
            if (R.takeInvokeException()) continue; // مدمّر/ميت — تخطَّ بأمان
            if (go) {
                bool active = R.invokeValue<bool>(m_goActiveInHierarchy, go, nullptr, true);
                if (R.takeInvokeException()) continue; // كائن مدمّر رمى استثناء — تخطَّ
                if (!active) continue;
            }
        }

        // الـ Transforms: من المقابض المثبتة أولاً، وإلا قراءة مباشرة احتياطية
        void* rootTr = nullptr;
        void* headTr = nullptr;
        if (R.gchandleAvailable()) {
            if (pi < m_rootHandles.size() && m_rootHandles[pi]) rootTr = R.pinnedTarget(m_rootHandles[pi]);
            if (pi < m_headHandles.size() && m_headHandles[pi]) headTr = R.pinnedTarget(m_headHandles[pi]);
        }
        if (!rootTr) {
            uintptr_t base = (uintptr_t)prov + m_offSerializedData;
            rootTr = R.readPtr((void*)base, m_offRoot);
            if (!headTr) headTr = R.readPtr((void*)base, m_offHead);
        }
        if (!rootTr) continue;
        if (!R.isInstanceOf(rootTr, R.transformClass)) continue;
        if (headTr && !R.isInstanceOf(headTr, R.transformClass)) headTr = nullptr;

        Vector3 feet = R.invokeValue<Vector3>(m_transGetPosition, rootTr, nullptr, Vector3{0, -9999, 0});
        if (feet.y < -9000) continue;
        if (!std::isfinite(feet.x) || !std::isfinite(feet.y) || !std::isfinite(feet.z)) continue;
        if (std::fabs(feet.x) > 1e6f || std::fabs(feet.y) > 1e6f || std::fabs(feet.z) > 1e6f) continue;

        Vector3 head = feet; head.y += 1.8f;
        if (headTr) {
            Vector3 hb = R.invokeValue<Vector3>(m_transGetPosition, headTr, nullptr, Vector3{0, -9999, 0});
            if (hb.y > -9000) head = hb;
        }

        float dist = vecDist(camPos, feet);
        if (s.maxDistance > 0 && dist > s.maxDistance) continue;

        void* pFeet[] = { &feet };
        Vector3 sf = R.invokeValue<Vector3>(m_camWorldToScreen, camObj, pFeet, Vector3{0, 0, -1});
        if (sf.z <= 0) continue; // خلف الكاميرا
        void* pHead[] = { &head };
        Vector3 sh = R.invokeValue<Vector3>(m_camWorldToScreen, camObj, pHead, sf);

        float feetX = sf.x * scaleX, feetY = (scrH - sf.y) * scaleY;
        float headX = sh.x * scaleX, headY = (scrH - sh.y) * scaleY;
        float boxH = std::fabs(feetY - headY);
        if (boxH < 4) continue;
        float boxW = boxH * 0.5f;
        float cx = (feetX + headX) * 0.5f;
        float x1 = cx - boxW / 2, x2 = cx + boxW / 2;
        float y1 = headY, y2 = feetY;

        // بيانات ECS
        uint64_t entityPacked = 0;
        if (m_offCachedEntity != SIZE_MAX)
            entityPacked = *(uint64_t*)((uintptr_t)prov + m_offCachedEntity);

        int flags = 0;
        int hp = -1, armor = -1;
        uint32_t digitalId = 0;
        if (entityPacked != 0 && m_world) {
            bool isLocal = stashHas(m_stLocal, entityPacked) || stashHas(m_stLocalPlayer, entityPacked);
            if (isLocal) { flags |= 1; if (!s.showSelf) continue; }
            if (stashHas(m_tagNpc, entityPacked)) { flags |= 2; if (s.onlyPlayers) continue; }
            if (stashHas(m_stDead, entityPacked)) { flags |= 4; if (s.hideDead) continue; }
            hp = stashGetInt(m_stHealth, entityPacked);
            armor = stashGetInt(m_stArmor, entityPacked);
            digitalId = stashGetUint(m_stDigitalId, entityPacked);
        }

        snprintf(line, sizeof(line), "%.1f|%.1f|%.1f|%.1f|%d|%d|%u|%.1f|%d",
                 x1, y1, x2, y2, hp, armor, digitalId, dist, flags);
        if (!out.empty()) out += "\n";
        out += line;
        drawn++;
    }

    m_lastCount = drawn;
    return out;
}
