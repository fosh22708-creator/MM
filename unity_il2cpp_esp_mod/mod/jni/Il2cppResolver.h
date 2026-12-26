#pragma once
// Il2cppResolver - حلّ كلاسات/حقول/دوال IL2CPP وقت التشغيل عبر il2cpp API
// الميزة: ما نحتاج script.json ولا RVA ثابت. الاسم من dump.cs يكفي،
// والأوفسيت يُقرأ وقت التشغيل بـ il2cpp_field_get_offset.
#include <cstdint>
#include <cstddef>
#include <string>
#include <vector>

struct Il2CppDomain;
struct Il2CppThread;
struct Il2CppAssembly;
struct Il2CppImage;
struct Il2CppClass;
struct Il2CppObject;
struct Il2CppField;
struct Il2CppMethod;
struct Il2CppType;

struct Vector3 { float x, y, z; };

// Il2CppString: { Il2CppObject } + int32 length + uint16 chars[]
struct Il2CppStringView {
    void* klass; void* monitor;
    int32_t length;
    uint16_t chars[1];
};

typedef const Il2CppDomain* (*il2cpp_domain_get_t)();
typedef Il2CppThread* (*il2cpp_thread_attach_t)(const Il2CppDomain*);
typedef Il2CppThread* (*il2cpp_thread_current_t)();
typedef const Il2CppAssembly** (*il2cpp_domain_get_assemblies_t)(const Il2CppDomain*, size_t*);
typedef const Il2CppImage* (*il2cpp_assembly_get_image_t)(const Il2CppAssembly*);
typedef Il2CppClass* (*il2cpp_class_from_name_t)(const Il2CppImage*, const char*, const char*);
typedef Il2CppField* (*il2cpp_class_get_field_from_name_t)(Il2CppClass*, const char*);
typedef size_t (*il2cpp_field_get_offset_t)(Il2CppField*);
typedef const Il2CppType* (*il2cpp_field_get_type_t)(Il2CppField*);
typedef char* (*il2cpp_type_get_name_t)(const Il2CppType*);
typedef Il2CppMethod* (*il2cpp_class_get_method_from_name_t)(Il2CppClass*, const char*, int);
typedef Il2CppObject* (*il2cpp_runtime_invoke_t)(Il2CppMethod*, void*, void**, void**);
typedef const Il2CppType* (*il2cpp_class_get_type_t)(Il2CppClass*);
typedef Il2CppObject* (*il2cpp_type_get_object_t)(const Il2CppType*);
typedef void* (*il2cpp_value_unbox_t)(Il2CppObject*);
typedef bool (*il2cpp_class_is_subclass_of_t)(Il2CppClass*, Il2CppClass*, bool);
typedef Il2CppClass* (*il2cpp_class_get_parent_t)(Il2CppClass*);

class Il2cppResolver {
public:
    bool init();                       // dlsym من libil2cpp.so + attach
    void ensureThreadAttached();       // لخيوط جديدة (UI thread) قبل أي استدعاء il2cpp
    bool ready() const { return m_ready; }
    const std::string& log() const { return m_log; }
    void appendLog(const std::string& s);

    Il2CppClass* findClass(const std::string& ns, const std::string& name);
    Il2CppClass* findClassAnyImage(const std::string& name); // أي assembly
    size_t fieldOffset(Il2CppClass* klass, const std::string& fieldName); // SIZE_MAX إن ما وُجد
    size_t fieldOffsetWalk(Il2CppClass* klass, const std::string& fieldName); // يمشي بالوراثة (base classes)
    Il2CppClass* objectClass(void* obj) const {
        return obj ? *reinterpret_cast<Il2CppClass**>(obj) : nullptr;
    }
    Il2CppMethod* findMethod(Il2CppClass* klass, const std::string& name, int args = -1);

    Il2CppObject* invoke(Il2CppMethod* method, void* obj, void** params = nullptr);
    bool takeInvokeException(); // true إن آخر invoke رمى IL2CPP exception (ويصفّر العلم)
    void* unboxValue(void* boxed); // il2cpp_value_unbox (قد ترجع nullptr إن ما وُجدت)
    template <typename T> T invokeValue(Il2CppMethod* method, void* obj, void** params, T fallback) {
        Il2CppObject* r = invoke(method, obj, params);
        if (!r || !m_value_unbox) return fallback;
        return *reinterpret_cast<T*>(m_value_unbox(r));
    }

    std::vector<void*> findObjectsOfType(Il2CppClass* klass); // Resources.FindObjectsOfTypeAll
    std::string readIl2CppString(void* strObj);
    bool readBool(void* obj, size_t off);
    int   readInt(void* obj, size_t off);
    float readFloat(void* obj, size_t off);
    void* readPtr(void* obj, size_t off);

    // دوال Unity المستخدمة للـ ESP
    Il2CppClass* unityObjectClass = nullptr;    // UnityEngine.Object
    Il2CppClass* componentClass   = nullptr;    // UnityEngine.Component
    Il2CppClass* transformClass   = nullptr;    // UnityEngine.Transform
    Il2CppClass* cameraClass      = nullptr;    // UnityEngine.Camera
    Il2CppClass* resourcesClass   = nullptr;    // UnityEngine.Resources
    Il2CppClass* screenClass      = nullptr;    // UnityEngine.Screen

private:
    void* m_handle = nullptr;
    bool  m_ready = false;
    std::string m_log;
    Il2CppThread* m_thread = nullptr;

    il2cpp_domain_get_t m_domain_get = nullptr;
    il2cpp_thread_attach_t m_thread_attach = nullptr;
    il2cpp_thread_current_t m_thread_current = nullptr;
    il2cpp_domain_get_assemblies_t m_get_assemblies = nullptr;
    il2cpp_assembly_get_image_t m_assembly_image = nullptr;
    il2cpp_class_from_name_t m_class_from_name = nullptr;
    il2cpp_class_get_field_from_name_t m_field_from_name = nullptr;
    il2cpp_field_get_offset_t m_field_offset = nullptr;
    il2cpp_field_get_type_t m_field_type = nullptr;
    il2cpp_type_get_name_t m_type_name = nullptr;
    il2cpp_class_get_method_from_name_t m_method_from_name = nullptr;
    il2cpp_runtime_invoke_t m_runtime_invoke = nullptr;
    il2cpp_class_get_type_t m_class_get_type = nullptr;
    il2cpp_type_get_object_t m_type_get_object = nullptr;
    bool m_lastInvokeException = false;
    il2cpp_value_unbox_t m_value_unbox = nullptr;
    il2cpp_class_get_parent_t m_class_parent = nullptr;
};

extern Il2cppResolver g_il2cpp;
