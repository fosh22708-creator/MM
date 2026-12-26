// menu.cpp — Dear ImGui mod menu native library.
//
// Implements a custom Dear ImGui platform backend (no GLFW/SDL). Unity drives
// everything through the C API in menu.h:
//   - menu_init()            -> ImGui + OpenGL ES backend init
//   - menu_set_screen()      -> display size / DPI
//   - menu_set_targets()     -> ESP entity list (screen-space, computed by Unity)
//   - menu_touch/mouse()     -> input forwarding
//   - menu_render()          -> build + draw one frame into the GL context
//
// The menu UI and ESP overlay are both drawn with Dear ImGui, rendered into the
// game's current OpenGL ES context, so they appear on top of the game.

#include "menu.h"

#include "imgui.h"
#include "imgui_impl_opengl3.h"

#include <cmath>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <string>

// ---- ImGui category enum (matches menu.h + the C# side) ----
enum EspCategory
{
    EspCat_Player = 0,
    EspCat_Enemy = 1,
    EspCat_Vehicle = 2,
    EspCat_Checkpoint = 3,
    EspCat_Npc = 4,
    EspCat_Item = 5,
    EspCat_Other = 6,
};

// ---- Global state ----
static bool g_initialized = false;
static bool g_enabled = true;
static int  g_width = 1080;
static int  g_height = 1920;
static float g_dpi = 1.0f;

static float g_mouse_x = 0.0f;
static float g_mouse_y = 0.0f;
static bool  g_mouse_down = false;
static float g_mouse_wheel = 0.0f;

// ESP targets: each is [x, y, category, health, distance]
static std::vector<float> g_targets;

// Settings (kept in native memory; mirrored in C# optionally).
static bool g_showBox = true;
static bool g_showTracer = true;
static bool g_showLabel = true;
static bool g_showDistance = true;
static bool g_showHealth = true;
static float g_boxSize = 1.2f;
static float g_maxDistance = 200.0f;

static ImVec4 CatColor(int cat)
{
    switch (cat)
    {
        case EspCat_Player:      return ImVec4(0.10f, 1.00f, 0.20f, 1.0f); // green
        case EspCat_Enemy:       return ImVec4(1.00f, 0.20f, 0.20f, 1.0f); // red
        case EspCat_Vehicle:     return ImVec4(0.20f, 0.90f, 1.00f, 1.0f); // cyan
        case EspCat_Checkpoint:  return ImVec4(1.00f, 0.80f, 0.10f, 1.0f); // orange
        case EspCat_Npc:         return ImVec4(1.00f, 0.40f, 1.00f, 1.0f); // magenta
        case EspCat_Item:        return ImVec4(1.00f, 1.00f, 0.20f, 1.0f); // yellow
        default:                 return ImVec4(0.60f, 0.60f, 0.60f, 1.0f); // grey
    }
}

static const char* CatName(int cat)
{
    switch (cat)
    {
        case EspCat_Player:      return "Player";
        case EspCat_Enemy:       return "Enemy";
        case EspCat_Vehicle:     return "Vehicle";
        case EspCat_Checkpoint:  return "Checkpoint";
        case EspCat_Npc:         return "NPC";
        case EspCat_Item:        return "Item";
        default:                 return "Entity";
    }
}

// Convert an ImVec4 (float color) to the packed ImU32 the draw-list API expects.
static ImU32 ColU32(const ImVec4& c)
{
    return ImGui::ColorConvertFloat4ToU32(c);
}

// Forward declarations (defined below menu_render).
static void DrawMenu();
static void DrawEsp();

// ---- C API ----

extern "C" void menu_init(void)
{
    if (g_initialized)
        return;

    // ImGui core setup.
    ImGui::CreateContext();
    ImGuiIO& io = ImGui::GetIO();
    io.ConfigFlags |= ImGuiConfigFlags_NavEnableKeyboard;

    // Style.
    ImGui::StyleColorsDark();
    ImGuiStyle& style = ImGui::GetStyle();
    style.WindowRounding = 10.0f;
    style.FrameRounding = 6.0f;
    style.GrabRounding = 6.0f;
    style.ScrollbarSize = 10.0f;

    // OpenGL ES backend. glsl_version = nullptr -> auto ("#version 300 es" on Android).
    ImGui_ImplOpenGL3_Init(nullptr);

    g_initialized = true;
}

extern "C" void menu_shutdown(void)
{
    if (!g_initialized)
        return;
    ImGui_ImplOpenGL3_Shutdown();
    ImGui::DestroyContext();
    g_initialized = false;
}

extern "C" void menu_set_enabled(int enabled)
{
    g_enabled = (enabled != 0);
}

extern "C" int menu_is_enabled(void)
{
    return g_enabled ? 1 : 0;
}

extern "C" void menu_set_screen(int width, int height, float dpi)
{
    g_width = width > 0 ? width : 1;
    g_height = height > 0 ? height : 1;
    g_dpi = dpi > 0.0f ? dpi : 1.0f;
}

extern "C" void menu_set_targets(const float* data, int count)
{
    if (!g_initialized || data == nullptr || count <= 0)
        return;
    g_targets.assign(data, data + count * 5);
}

extern "C" void menu_touch(int x, int y, int action)
{
    if (!g_initialized)
        return;
    ImGuiIO& io = ImGui::GetIO();
    io.MousePos = ImVec2((float)x, (float)y);
    switch (action)
    {
        case 0: // move
            break;
        case 1: // down
            io.MouseDown[0] = true;
            break;
        case 2: // up
            io.MouseDown[0] = false;
            break;
    }
}

extern "C" void menu_mouse(int x, int y, int down)
{
    if (!g_initialized)
        return;
    ImGuiIO& io = ImGui::GetIO();
    io.MousePos = ImVec2((float)x, (float)y);
    io.MouseDown[0] = (down != 0);
}

extern "C" void menu_mouse_wheel(float delta)
{
    if (!g_initialized)
        return;
    ImGui::GetIO().MouseWheel = delta;
}

extern "C" void menu_render(void)
{
    if (!g_initialized || !g_enabled)
        return;

    ImGuiIO& io = ImGui::GetIO();

    // ---- Custom platform backend: display, input, time ----
    io.DisplaySize = ImVec2((float)g_width, (float)g_height);
    io.DisplayFramebufferScale = ImVec2(g_dpi, g_dpi);
    io.DeltaTime = 1.0f / 60.0f; // Unity calls us once per frame; assume 60fps.
    io.MousePos = ImVec2(g_mouse_x, g_mouse_y);
    io.MouseDown[0] = g_mouse_down;
    io.MouseWheel = g_mouse_wheel;
    g_mouse_wheel = 0.0f;

    // Touch -> also mirror to mouse pos for hover.
    // (menu_touch already set io directly; keep g_* in sync for next frame.)
    g_mouse_x = io.MousePos.x;
    g_mouse_y = io.MousePos.y;
    g_mouse_down = io.MouseDown[0];

    // Start a new frame.
    ImGui_ImplOpenGL3_NewFrame();
    ImGui::NewFrame();

    // ---- Draw the menu + ESP ----
    DrawMenu();
    DrawEsp();

    // ---- Render ----
    ImGui::Render();
    ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
}

// ---------------- Menu UI ----------------

static void DrawMenu()
{
    // A small always-visible toggle button (top-right) to open/close the panel.
    float btnW = 64.0f, btnH = 40.0f;
    float btnX = (float)g_width - btnW - 24.0f;
    float btnY = 24.0f;
    ImGui::SetNextWindowPos(ImVec2(btnX, btnY), ImGuiCond_FirstUseEver);

    static bool panelOpen = true;

    // Toggle button.
    ImGui::PushStyleColor(ImGuiCol_Button, ImVec4(0.15f, 0.15f, 0.15f, 1.0f));
    ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImVec4(0.30f, 0.30f, 0.30f, 1.0f));
    if (ImGui::Button("MENU", ImVec2(btnW, btnH)))
        panelOpen = !panelOpen;
    ImGui::PopStyleColor(2);

    if (!panelOpen)
        return;

    ImGui::SetNextWindowPos(ImVec2(24.0f, 70.0f), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowSize(ImVec2(340.0f, 0.0f), ImGuiCond_FirstUseEver);
    ImGui::Begin("Mod Menu", nullptr,
                 ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove |
                 ImGuiWindowFlags_AlwaysAutoResize);

    // Master toggle.
    if (ImGui::Checkbox("ESP Enabled", &g_enabled))
    {
        // g_enabled drives the whole overlay.
    }
    ImGui::Separator();

    // ESP drawing toggles.
    ImGui::Checkbox("Box", &g_showBox);
    ImGui::Checkbox("Tracer", &g_showTracer);
    ImGui::Checkbox("Label", &g_showLabel);
    ImGui::Checkbox("Distance", &g_showDistance);
    ImGui::Checkbox("Health bar", &g_showHealth);
    ImGui::Separator();

    // Sliders.
    ImGui::SliderFloat("Box size", &g_boxSize, 0.5f, 5.0f);
    ImGui::SliderFloat("Max distance", &g_maxDistance, 20.0f, 500.0f);
    ImGui::Separator();

    ImGui::Text("Targets: %d", (int)(g_targets.size() / 5));
    ImGui::Separator();
    ImGui::Text("ImGui Menu  |  Android native");
    ImGui::End();
}

// ---------------- ESP overlay ----------------

static void DrawEsp()
{
    if (g_targets.empty())
        return;

    const int count = (int)(g_targets.size() / 5);

    // Draw ESP as an overlay window covering the whole screen, with no title bar
    // and no background, so boxes/labels float over the game.
    ImGui::SetNextWindowPos(ImVec2(0, 0), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowSize(ImVec2((float)g_width, (float)g_height), ImGuiCond_FirstUseEver);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.0f, 0.0f, 0.0f, 0.0f));
    ImGui::PushStyleColor(ImGuiCol_Border, ImVec4(0.0f, 0.0f, 0.0f, 0.0f));
    ImGui::Begin("ESP##overlay", nullptr,
                 ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoBackground |
                 ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove |
                 ImGuiWindowFlags_NoInputs | ImGuiWindowFlags_NoSavedSettings);

    // The overlay window covers the full screen at (0,0), so screen-space
    // coordinates map directly onto its draw list.
    float boxHalf = (g_boxSize * 40.0f > 12.0f) ? (g_boxSize * 40.0f) : 12.0f;

    for (int i = 0; i < count; i++)
    {
        const float* t = &g_targets[i * 5];
        float x = t[0];
        float y = t[1];
        int   cat = (int)t[2];
        float health = t[3];
        float dist = t[4];

        // Off-screen culling (small margin).
        if (x < -80 || x > g_width + 80 || y < -80 || y > g_height + 80)
            continue;

        // Distance filter.
        if (dist > g_maxDistance)
            continue;

        ImVec4 col = CatColor(cat);
        ImU32  colU = ColU32(col);
        ImVec2 center(x, y);

        // ---- Tracer (from bottom-center to target) ----
        if (g_showTracer)
        {
            ImVec2 from((float)g_width * 0.5f, (float)g_height);
            ImGui::GetWindowDrawList()->AddLine(from, center, ColU32(ImVec4(col.x, col.y, col.z, 0.5f)), 1.5f);
        }

        // ---- Box ----
        if (g_showBox)
        {
            ImVec2 p1(center.x - boxHalf, center.y - boxHalf);
            ImVec2 p2(center.x + boxHalf, center.y + boxHalf);
            ImGui::GetWindowDrawList()->AddRect(p1, p2, colU, 0.0f, 1.5f);
        }

        // ---- Health bar ----
        if (g_showHealth && health >= 0.0f)
        {
            float h = health < 0.0f ? 0.0f : (health > 1.0f ? 1.0f : health);
            float barW = 44.0f, barH = 5.0f;
            ImVec2 bp(center.x - barW * 0.5f, center.y - boxHalf - 16.0f);
            ImGui::GetWindowDrawList()->AddRectFilled(bp, ImVec2(bp.x + barW, bp.y + barH),
                                                      ColU32(ImVec4(0, 0, 0, 0.6f)));
            ImVec4 hc = h > 0.5f ? ImVec4(0.2f, 1.0f, 0.2f, 1.0f)
                                 : (h > 0.25f ? ImVec4(1.0f, 1.0f, 0.2f, 1.0f)
                                              : ImVec4(1.0f, 0.2f, 0.2f, 1.0f));
            ImGui::GetWindowDrawList()->AddRectFilled(bp, ImVec2(bp.x + barW * h, bp.y + barH), ColU32(hc));
        }

        // ---- Label + distance ----
        if (g_showLabel)
        {
            std::string text = CatName(cat);
            if (g_showDistance && dist >= 0.0f)
            {
                char buf[32];
                std::snprintf(buf, sizeof(buf), " [%.0fm]", dist);
                text += buf;
            }
            ImVec2 ts = ImGui::CalcTextSize(text.c_str());
            ImVec2 lp(center.x - ts.x * 0.5f, center.y + boxHalf + 4.0f);
            ImGui::GetWindowDrawList()->AddText(lp, colU, text.c_str());
        }
    }

    ImGui::End();
    ImGui::PopStyleColor(2);
}
