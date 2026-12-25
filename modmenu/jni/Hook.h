#pragma once
// =====================================================================
// ARM64 Inline Hook بسيط (absolute jump) — نفس أسلوب And64InlineHook
// يبدّل أول 16 بايت (4 تعليمات) من الدالة المستهدفة بـ jump
// للدالة الهوك، والترامبولين ينسخ التعليمات الأصلية ثم يرجع
// للدالة الأصلية. بهذا ما تحتاج مكتبات Hook خارجية (Dobby وغيرها).
//
// ملاحظة: إذا أول 4 تعليمات بيها تعليمة فرع / PC-relative (B, BL,
// ADR, ADRP, CBZ, LDR literal...) راح نرفض الهوك ونطبع باللوج،
// لأن نقلها للترامبولين راح يكسر عنوانها. أغلب دوال UE4 تبدأ بـ
// STP (prologue) فهي آمنة.
// =====================================================================
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <string.h>
#include <dlfcn.h>
#include <link.h>
#include <sys/mman.h>
#include <unistd.h>
#include <android/log.h>

#ifndef LOG_TAG
#define LOG_TAG "ModMenu"
#endif
#define MM_LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define MM_LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

namespace mmhook {

inline bool IsUnsafeAtTrampoline(uint32_t insn) {
    if ((insn & 0x7C000000u) == 0x14000000u) return true; // B
    if ((insn & 0x7C000000u) == 0x94000000u) return true; // BL
    if ((insn & 0x9F000000u) == 0x10000000u) return true; // ADR / ADRP
    if ((insn & 0xFF000010u) == 0x54000000u) return true; // B.cond
    if ((insn & 0x7E000000u) == 0x34000000u) return true; // CBZ / CBNZ
    if ((insn & 0x7E000000u) == 0x36000000u) return true; // TBZ / TBNZ
    if ((insn & 0x3F000000u) == 0x18000000u) return true; // LDR literal
    return false;
}

// LDR X16, [PC, #8] ; BR X16 ; .quad target   (16 بايت)
inline void WriteAbsoluteJump(uint8_t* dst, uintptr_t target) {
    const uint32_t ldr = 0x58000050u; // LDR X16, [PC, #8]
    const uint32_t br  = 0xD61F0200u; // BR X16
    memcpy(dst,     &ldr,    4);
    memcpy(dst + 4, &br,     4);
    memcpy(dst + 8, &target, 8);
}

inline bool HookFunction(void* target, void* hook, void** original) {
    if (!target || !hook) return false;
    const uintptr_t addr = (uintptr_t)target;

    uint32_t stolen[4];
    memcpy(stolen, target, 16);
    for (int i = 0; i < 4; ++i) {
        if (IsUnsafeAtTrampoline(stolen[i])) {
            MM_LOGE("Hook مرفوض عند %p: تعليمة رقم %d (0x%08x) ما تنتقل للترامبولين",
                    target, i, stolen[i]);
            return false;
        }
    }

    void* tramp = mmap(nullptr, 4096, PROT_READ | PROT_WRITE | PROT_EXEC,
                       MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (tramp == MAP_FAILED) {
        MM_LOGE("mmap فشل ببناء الترامبولين");
        return false;
    }
    uint8_t* t = (uint8_t*)tramp;
    memcpy(t, stolen, 16);                    // التعليمات الأصلية
    WriteAbsoluteJump(t + 16, addr + 16);     // والرجوع للدالة الأصلية
    __builtin___clear_cache((char*)tramp, (char*)tramp + 32);

    const long pageSize = sysconf(_SC_PAGESIZE);
    const uintptr_t pageStart = addr & ~(uintptr_t)(pageSize - 1);
    if (mprotect((void*)pageStart, (size_t)pageSize * 2,
                 PROT_READ | PROT_WRITE | PROT_EXEC) != 0) {
        MM_LOGE("mprotect فشل عند %p", target);
        return false;
    }
    WriteAbsoluteJump((uint8_t*)target, (uintptr_t)hook);
    __builtin___clear_cache((char*)addr, (char*)addr + 16);
    mprotect((void*)pageStart, (size_t)pageSize * 2, PROT_READ | PROT_EXEC);

    if (original) *original = tramp; // استدعِ الدالة الأصلية من هذا المؤشر
    MM_LOGI("Hook تم: %p -> %p (ترامبولين %p)", target, hook, tramp);
    return true;
}

struct PhdrCtx { const char* module; uintptr_t base; bool found; };

inline int PhdrCallback(dl_phdr_info* info, size_t /*size*/, void* data) {
    PhdrCtx* ctx = (PhdrCtx*)data;
    if (!info->dlpi_name) return 0;
    const char* slash = strrchr(info->dlpi_name, '/');
    const char* name = slash ? slash + 1 : info->dlpi_name;
    if (strcmp(name, ctx->module) == 0) {
        ctx->base = info->dlpi_addr;
        ctx->found = true;
        return 1; // وقّف البحث
    }
    return 0;
}

// عنوان تحميل مكتبة (مثل "libUE4.so") أو 0 إذا ما محمّلة بعد
inline uintptr_t GetModuleBase(const char* module) {
    PhdrCtx ctx{module, 0, false};
    dl_iterate_phdr(&PhdrCallback, &ctx);
    return ctx.found ? ctx.base : 0;
}

inline void* GetSymbol(const char* lib, const char* sym) {
    void* h = dlopen(lib, RTLD_NOW);
    if (!h) h = RTLD_DEFAULT;
    return h ? dlsym(h, sym) : nullptr;
}

} // namespace mmhook
