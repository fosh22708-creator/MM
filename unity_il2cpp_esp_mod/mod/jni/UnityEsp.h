#pragma once
// UnityEsp - ESP لهذه اللعبة (Morpeh ECS + PedViewProvider)
// الطريقتان معاً:
//  1) الرسم: FindObjectsOfType<PedViewProvider> -> serializedData.root/headBone
//     (Transform) -> WorldToScreenPoint. ما تحتاج ECS أصلاً.
//  2) البيانات: cachedEntity + World.Default + Stash<Health/Armor/DigitalId>
//     و TagStash<PedNPC> و Stash<PedViewLocal/PedViewDead> عبر Has/GetBoxed.
#include <string>
#include <cstdint>
#include <cstddef>
#include <vector>

struct Il2CppClass;
struct Il2CppMethod;

struct EspSettings {
    bool enabled   = true;
    bool showBox   = true;
    bool showName  = true;    // آيدي اللاعب الرقمي DigitalId
    bool showHealth= true;
    bool showArmor = true;
    bool showDistance = true;
    bool showLines = false;
    bool onlyPlayers = false; // إخفاء NPC
    bool hideDead    = false;
    bool showSelf    = false;
    float maxDistance = 300.f;
    int   maxHealth = 100;
};

struct StashRef {
    void* obj = nullptr;
    void* has = nullptr;      // Il2CppMethod* Stash.Has(Entity)
    void* getBoxed = nullptr; // Il2CppMethod* Stash.GetBoxed(Entity, out bool)
};

class UnityEsp {
public:
    bool init();
    bool ready() const { return m_ready; }
    // سطور: x1|y1|x2|y2|hp|armor|digitalId|dist|flags  (flags: 1=أنت 2=NPC 4=ميت)
    std::string buildEspData(const EspSettings& s, int viewW, int viewH);
    int lastPlayerCount() const { return m_lastCount; }

private:
    bool resolveStaticTypes();
    void* resolveWorld();
    bool resolveStash(const char* ns, const char* cls, StashRef& out);
    void  resolveAllStashes();
    bool  stashHas(StashRef& st, uint64_t entityPacked);
    int   stashGetInt(StashRef& st, uint64_t entityPacked);   // -1 إن ما وُجد
    uint32_t stashGetUint(StashRef& st, uint64_t entityPacked);
    bool  tryWorldFallback(void* firstProvider);

    Il2CppClass* m_providerClass = nullptr;
    size_t m_offSerializedData = SIZE_MAX;
    size_t m_offRoot = 0, m_offHead = 0;
    size_t m_offCachedEntity = SIZE_MAX;

    Il2CppMethod* m_worldGetDefault = nullptr;
    void* m_world = nullptr;

    StashRef m_stHealth, m_stArmor, m_stDigitalId, m_stLocal, m_stLocalPlayer, m_stDead, m_tagNpc;

    Il2CppMethod* m_camGetMain = nullptr;
    Il2CppMethod* m_camWorldToScreen = nullptr;
    Il2CppMethod* m_compGetTransform = nullptr;
    Il2CppMethod* m_compGetGameObject = nullptr;
    std::vector<void*> m_cachedProviders;      // وضع احتياطي إن غابت GCHandle API
    std::vector<uint32_t> m_providerHandles;   // مقابض GC (الوضع الأساسي الآمن)
    std::vector<uint32_t> m_rootHandles;       // مقابض Transform الجذر (موازية للبروفايدرز)
    std::vector<uint32_t> m_headHandles;       // مقابض Transform الرأس (موازية للبروفايدرز)
    int64_t m_lastProviderRefreshMs = 0;
    int64_t m_readyAtMs = 0;                   // وقت نجاح init (فترة سماح بعدها)
    void* m_stashWorld = nullptr;              // العالم الذي حُلّت له الـ stashes
    int m_frameCounter = 0;
    int m_ecsFailures = 0;
    bool m_ecsDisabled = false;
    Il2CppMethod* m_transGetPosition = nullptr;
    Il2CppMethod* m_goActiveInHierarchy = nullptr;
    Il2CppMethod* m_screenGetWidth = nullptr;
    Il2CppMethod* m_screenGetHeight = nullptr;

    bool m_ready = false;
    int  m_lastCount = 0;
};

extern UnityEsp g_esp;
extern EspSettings g_espSettings;
