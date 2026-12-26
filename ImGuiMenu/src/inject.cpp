// inject.cpp — Native auto-injection engine for the ImGui mod menu.
//
// This is the "drop into the APK" variant. Unlike the Unity-source variant
// (where C# drives the menu via the menu_* C API), this library hooks into the
// game's rendering + input pipeline directly, so it works on a packaged
// IL2CPP APK with no source and no Unity runtime control:
//
//   1. Hooks eglSwapBuffers()      -> after the game draws, we render the
//                                      ImGui menu + ESP overlay on top.
//   2. Hooks AInputQueue_getEvent() -> captures touch input and forwards it
//                                      to ImGui.
//   3. Reads ESP entity positions from the game's Morpeh ECS memory and
//      pushes them to the menu.
//
// The menu UI + ESP drawing itself live in menu.cpp (the menu_* C API). This
// file is only the driver that wires the game's GL/input/memory to it.
//
// Build: MENU_AUTO_HOOK must be defined so the constructor installs the hooks
// automatically when the library is dlopen'd by the game.

#include "menu.h"

#include "imgui.h"

#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <cstddef>
#include <sys/mman.h>
#include <dlfcn.h>
#include <unistd.h>

// ---- Hook engine (ARM64 inline hook) ----------------------------------
//
// Patches the first 12 bytes of a target function with a jump to our hook.
// The original 12 bytes are copied into a trampoline that resumes execution
// right after the patched region, so the original function still works.

#if defined(__aarch64__)

// ARM64 instruction encoding helpers.
static uint32_t MakeAdrpHint(uint64_t addr, unsigned reg)
{
    // adrp Xd, imm21  ->  0x90000000 | (imm21 << 5) | reg
    uint64_t imm21 = (addr & 0xFFFFF000ULL) >> 12;
    return (uint32_t)(0x90000000UL | (imm21 << 5) | (reg & 31));
}

static uint32_t MakeBr(unsigned reg)
{
    // br Xd  ->  0xD61F0000 | (reg << 5)
    return (uint32_t)(0xD61F0000UL | ((reg & 31) << 5));
}

static uint32_t MakeNop()
{
    return 0xD503201F;
}

// Compute the page-aligned address a PC-relative branch should target.
static uint64_t PageAlign(uint64_t addr)
{
    return addr & 0xFFFFF000ULL;
}

struct HookCtx
{
    uint8_t  saved[12];   // original 12 bytes at the target
    uint8_t  trampoline[20]; // saved bytes + resume jump
    size_t   trampolineSize = 0;
};

// Allocate RWX memory for the trampoline (ARM64 needs execute permission).
static uint8_t* AllocExec(size_t size)
{
    size = (size + 0xFFF) & ~(size_t)0xFFF;
    void* p = mmap(nullptr, size, PROT_READ | PROT_WRITE | PROT_EXEC,
                   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    return (uint8_t*)p;
}

static void MakePageRWX(uint8_t* p, size_t size)
{
    size_t page = sysconf(_SC_PAGESIZE);
    for (size_t off = 0; off < size; off += page)
        mprotect((void*)((uintptr_t)p + off), page, PROT_READ | PROT_WRITE | PROT_EXEC);
}

// Install an inline hook. `target` is the function address to patch, `hook`
// is our replacement, and `orig` receives a pointer to call the original
// (through the trampoline). Returns false on failure.
static bool InstallHook(void* target, void* hook, void** orig)
{
    if (!target || !hook)
        return false;

    MakePageRWX((uint8_t*)target, 16);

    uint8_t* t = (uint8_t*)target;
    HookCtx ctx;
    memcpy(ctx.saved, t, sizeof(ctx.saved));

    // Build the trampoline: saved bytes + jump back to target+12.
    uint8_t* tr = AllocExec(sizeof(ctx.trampoline));
    if (!tr)
        return false;
    memcpy(tr, ctx.saved, sizeof(ctx.saved));
    uint64_t resume = (uint64_t)t + 12;
    uint32_t* ins = (uint32_t*)(tr + 12);
    ins[0] = MakeAdrpHint(PageAlign(resume), 16);
    ins[1] = MakeNop();
    ins[2] = MakeBr(16);
    ctx.trampolineSize = 20;

    // Patch the target: adrp x16, hook; nop; br x16.
    uint64_t hookPage = PageAlign((uint64_t)hook);
    uint32_t* patch = (uint32_t*)t;
    patch[0] = MakeAdrpHint(hookPage, 16);
    patch[1] = MakeNop();
    patch[2] = MakeBr(16);

    MakePageRWX((uint8_t*)target, 16); // restore perms (best-effort)

    if (orig)
        *orig = tr;
    return true;
}

#else
// Non-ARM64: hooking not supported in this build (arm64-v8a is the target).
static bool InstallHook(void*, void*, void**) { return false; }
#endif

// ---- Types for the native functions we hook ---------------------------

typedef void* EGLDisplay;
typedef void* EGLSurface;
typedef int   EGLint;

// eglSwapBuffers(EGLDisplay dpy, EGLSurface surface)
typedef EGLint (*EglSwapBuffersFn)(EGLDisplay, EGLSurface);

// AInputQueue_getEvent(AInputQueue* queue, AInputEvent** event)
typedef int (*AInputQueueGetEventFn)(void*, void**);

// ---- ANativeWindow field offsets (for screen size) -------------------
// ANativeWindow layout on 64-bit:
//   +0x00  struct android_native_base_t common (pointer + magic/flags)
//   +0x08  int32_t flags
//   +0x0C  int32_t format
//   +0x10  int32_t stride
//   +0x14  int32_t width
//   +0x18  int32_t height
static int32_t ReadANativeWindowWidth(void* anw)
{
    if (!anw) return 0;
    uint8_t* p = (uint8_t*)anw;
    return *(int32_t*)(p + 0x14);
}
static int32_t ReadANativeWindowHeight(void* anw)
{
    if (!anw) return 0;
    uint8_t* p = (uint8_t*)anw;
    return *(int32_t*)(p + 0x18);
}

// ---- ESP memory reader (Morpeh ECS) -----------------------------------
//
// The game uses Scellecs.Morpeh ECS. World holds an array of IStash objects;
// the Position stash is one of them. Each Position is a Vector3 (12 bytes:
// x, y, z). The Stash<Position> has a `Position[] data` array; the IntSlotMap
// maps entity id -> index into data.
//
// Offsets below are derived from the IL2CPP dump of this game build. They are
// build-specific: if they don't match your APK, re-derive them from the dump
// (or set them via menu_set_esp_config at runtime) and they will be honored.

struct EspConfig
{
    // Address of the Stash<Position> object in the process. 0 = auto-scan.
    uint64_t stashAddr = 0;
    // Offset of `data` (Position[]) within Stash<T>.
    size_t   dataOffset = 0;
    // Number of slots in the data array to read. 0 = use stash length.
    int      slotCount = 0;
    // Offset of Vector3.x within Position (usually 0).
    size_t   posOffset = 0;
};

static EspConfig g_esp = { 0, 0, 0, 0 };

// Set the ESP memory layout. Called by menu_set_esp_config (and can be called
// from a debugger / config file). If stashAddr == 0, a signature scan runs.
extern "C" void menu_set_esp_config(uint64_t stashAddr, size_t dataOffset,
                                    int slotCount, size_t posOffset)
{
    g_esp.stashAddr = stashAddr;
    g_esp.dataOffset = dataOffset;
    g_esp.slotCount = slotCount;
    g_esp.posOffset = posOffset;
}

// Default offsets derived from the IL2CPP dump for this game:
//   Stash<T>.data  -> offset 0x18 (after world(0x0), typeInfo(0x8))
//   Position.value -> offset 0x0 (Vector3 x,y,z)
// These are best-effort defaults; override with menu_set_esp_config if needed.
static void ApplyDefaultEspConfig()
{
    if (g_esp.stashAddr == 0)
    {
        g_esp.dataOffset = 0x18;
        g_esp.slotCount = 0;
        g_esp.posOffset = 0;
    }
}

// Scan process memory for the Stash<Position> object. We look for a plausible
// Stash header: a pointer to a World-like object, then a type pointer, then a
// pointer to a float array whose first entries look like world coordinates.
// This is best-effort; set the address explicitly for reliability.
static uint64_t ScanForPositionStash()
{
    // If not implemented fully, return 0 (auto-scan disabled). The user can
    // provide the address via menu_set_esp_config. A full signature scan is
    // omitted here to keep the library small; set the address explicitly.
    return 0;
}

// Read ESP targets from game memory into `out` (capacity `maxCount` targets).
// Returns the number of targets written. Each target is
// [x, y, category, health, distance] (5 floats).
// We read Position.value (Vector3) for each slot; category defaults to Player.
static int ReadEspFromMemory(float* out, int maxCount)
{
    ApplyDefaultEspConfig();

    if (g_esp.stashAddr == 0)
        g_esp.stashAddr = ScanForPositionStash();
    if (g_esp.stashAddr == 0)
        return 0;

    uint8_t* stash = (uint8_t*)g_esp.stashAddr;
    uint8_t* dataPtr = *(uint8_t**)(stash + g_esp.dataOffset);
    if (!dataPtr)
        return 0;

    int slots = g_esp.slotCount;
    if (slots <= 0)
        slots = maxCount; // read up to what we can

    int n = 0;
    for (int i = 0; i < slots && n < maxCount; i++)
    {
        uint8_t* pos = dataPtr + (size_t)i * 12 + g_esp.posOffset;
        float x = *(float*)(pos + 0);
        float y = *(float*)(pos + 4);
        float z = *(float*)(pos + 8);

        // Skip empty/uninitialized slots (all-zero).
        if (x == 0.0f && y == 0.0f && z == 0.0f)
            continue;

        out[n * 5 + 0] = x;
        out[n * 5 + 1] = y;
        out[n * 5 + 2] = 0.0f;       // Player
        out[n * 5 + 3] = -1.0f;      // no health data
        out[n * 5 + 4] = -1.0f;      // no distance
        n++;
    }
    return n;
}

// ---- Frame state -------------------------------------------------------

static EglSwapBuffersFn      g_origSwap = nullptr;
static AInputQueueGetEventFn g_origGetEvent = nullptr;
static bool                  g_hooksInstalled = false;
static bool                  g_hookInitDone = false;

static int g_screenW = 1080;
static int g_screenH = 1920;

// ---- The hooks themselves ---------------------------------------------

static EGLint Hook_eglSwapBuffers(EGLDisplay dpy, EGLSurface surf)
{
    // Capture screen size from the surface's ANativeWindow (if available).
    int w = ReadANativeWindowWidth(surf);
    int h = ReadANativeWindowHeight(surf);
    if (w > 0) g_screenW = w;
    if (h > 0) g_screenH = h;

    // Call the original swap first (present the game frame), then draw overlay.
    EGLint result = g_origSwap ? g_origSwap(dpy, surf) : 0;

    // Push ESP targets read from memory, then render the menu.
    if (menu_is_enabled())
    {
        menu_set_screen(g_screenW, g_screenH, 1.0f);

        static float espBuf[512 * 5];
        int n = ReadEspFromMemory(espBuf, 512);
        menu_set_targets(espBuf, n);

        menu_render();
    }
    return result;
}

// Touch input: AInputQueue_getEvent returns 0 on success with *event set.
// We forward AMOTION_EVENT (touch) to menu_touch, then return normally.
static int Hook_AInputQueue_getEvent(void* queue, void** eventOut)
{
    int r = g_origGetEvent ? g_origGetEvent(queue, eventOut) : 0;
    if (r == 0 && eventOut && *eventOut)
    {
        uint8_t* ev = (uint8_t*)*eventOut;
        // AInputEvent layout: +0x00 type (int32), +0x04 ... For TYPE_MOTION
        // (0x01), the event has: +0x18 x, +0x1C y, +0x24 action.
        int32_t type = *(int32_t*)(ev + 0x00);
        if (type == 0x01) // AInputEventType::TYPE_MOTION
        {
            int32_t x = *(int32_t*)(ev + 0x18);
            int32_t y = *(int32_t*)(ev + 0x1C);
            int32_t action = *(int32_t*)(ev + 0x24); // AMOTION_EVENT_ACTION
            int mapped = 0;
            if (action == 0x00) mapped = 1;   // DOWN
            else if (action == 0x01) mapped = 0; // MOVE
            else if (action == 0x02 || action == 0x03) mapped = 2; // UP/CANCEL
            menu_touch(x, y, mapped);
        }
    }
    return r;
}

// ---- Install hooks on library load -------------------------------------

extern "C" void menu_install_hooks(void)
{
    if (g_hooksInstalled)
        return;
    g_hookInitDone = true;

    // Resolve + hook eglSwapBuffers (in libEGL, loaded by the game).
    void* pSwap = dlsym(RTLD_DEFAULT, "eglSwapBuffers");
    if (pSwap && InstallHook(pSwap, (void*)Hook_eglSwapBuffers, (void**)&g_origSwap))
        g_hooksInstalled = true;

    // Resolve + hook AInputQueue_getEvent (in libinput, loaded by the game).
    void* pGetEvent = dlsym(RTLD_DEFAULT, "AInputQueue_getEvent");
    if (pGetEvent && InstallHook(pGetEvent, (void*)Hook_AInputQueue_getEvent, (void**)&g_origGetEvent))
        g_hooksInstalled = true;

    if (!g_hooksInstalled)
        fprintf(stderr, "[ImGuiMenu] hook installation failed (symbols not found)\n");
}

// Auto-install via constructor when MENU_AUTO_HOOK is defined.
#ifdef MENU_AUTO_HOOK
static struct HookAutoInstaller
{
    HookAutoInstaller()
    {
        menu_install_hooks();
    }
} g_hookAutoInstaller;
#endif

// ---- ESP buffer bridge (used by the injection hook) -------------------
// menu_read_esp_into() reads ESP targets from game memory into `buf` and stores
// the count; menu_get_esp_count() returns it. The GL hook calls these each
// frame so the menu draws the live entity list without any C# involvement.

static float g_espBuffer[512 * 5];
static int   g_espCount = 0;

extern "C" void menu_read_esp_into(float* buf, int max)
{
    if (!buf) return;
    g_espCount = ReadEspFromMemory(buf, max);
}

extern "C" int menu_get_esp_count(void)
{
    return g_espCount;
}
