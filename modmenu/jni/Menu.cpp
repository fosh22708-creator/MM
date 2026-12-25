#include "Menu.h"
#include "imgui.h"

namespace ModMenu {

void DrawESP() {
    if (!g_cfg.espEnabled) return;
    // TODO (من الـ SDK): اجلب قائمة الـ Actors من GWorld، حوّل مواقعهم
    // لشاشة (WorldToScreen)، وارسم صندوق حول كل واحد، مثال:
    //   ImDrawList* dl = ImGui::GetBackgroundDrawList();
    //   dl->AddRect(ImVec2(x1, y1), ImVec2(x2, y2), IM_COL32(255, 0, 0, 255));
    //   dl->AddText(ImVec2(x1, y1 - 14), IM_COL32(255, 255, 255, 255), name);
    // لحد ما تضبط الأوفسيتات نعرض تنبيه حتى تعرف أن الميزة مفعّلة:
    ImDrawList* dl = ImGui::GetBackgroundDrawList();
    ImVec2 sz = ImGui::GetIO().DisplaySize;
    dl->AddText(ImVec2(sz.x * 0.5f - 150.0f, sz.y * 0.5f),
                IM_COL32(255, 255, 0, 255),
                "ESP مفعّل — اضبط GWorld من الـ SDK حتى يرسم اللاعبين");
}

void DrawMenu() {
    // ضبط حجم القائمة بدون تراكم (ScaleAllSizes تراكمي، فنحسب النسبة)
    static float lastScale = 1.0f;
    if (g_cfg.menuScale != lastScale) {
        ImGui::GetStyle().ScaleAllSizes(g_cfg.menuScale / lastScale);
        lastScale = g_cfg.menuScale;
    }
    const float s = g_cfg.menuScale;

    if (!g_cfg.menuOpen) {
        ImGui::SetNextWindowPos(ImVec2(16, 120), ImGuiCond_Always);
        ImGui::SetNextWindowSize(ImVec2(72 * s, 44 * s), ImGuiCond_Always);
        const ImGuiWindowFlags flags = ImGuiWindowFlags_NoTitleBar |
                                       ImGuiWindowFlags_NoResize |
                                       ImGuiWindowFlags_NoScrollbar;
        if (ImGui::Begin("##modbtn", nullptr, flags)) {
            if (ImGui::Button("MOD", ImVec2(-1, -1))) g_cfg.menuOpen = true;
        }
        ImGui::End();
        return;
    }

    ImGui::SetNextWindowSize(ImVec2(330 * s, 0), ImGuiCond_FirstUseEver);
    if (ImGui::Begin("Mirage City — Mod Menu", &g_cfg.menuOpen)) {
        if (g_cfg.showFps)
            ImGui::Text("FPS: %.0f", ImGui::GetIO().Framerate);

        if (ImGui::CollapsingHeader("Player")) {
            ImGui::Checkbox("God Mode", &g_cfg.godMode);
            ImGui::SliderFloat("Player Speed x", &g_cfg.playerSpeedMul, 1.0f, 10.0f);
            ImGui::Checkbox("Infinite Stamina", &g_cfg.infiniteStamina);
            ImGui::TextDisabled("يحتاج Offsets::PlayerSpeed من SDK");
        }

        if (ImGui::CollapsingHeader("Weapon")) {
            ImGui::Checkbox("No Reload", &g_cfg.noReload);
            ImGui::Checkbox("No Recoil", &g_cfg.noRecoil);
            ImGui::SliderFloat("Fire Rate x", &g_cfg.fireRateMul, 1.0f, 5.0f);
            ImGui::TextDisabled("يحتاج Offsets::WeaponAmmo من SDK");
        }

        if (ImGui::CollapsingHeader("Vehicle")) {
            ImGui::SliderFloat("Vehicle Speed x", &g_cfg.vehicleSpeedMul, 1.0f, 5.0f);
            ImGui::TextDisabled("يحتاج Offsets::VehicleSpeed من SDK");
        }

        if (ImGui::CollapsingHeader("Visuals")) {
            ImGui::Checkbox("ESP", &g_cfg.espEnabled);
            if (g_cfg.espEnabled) {
                ImGui::Checkbox("Boxes", &g_cfg.espBoxes);
                ImGui::Checkbox("Names", &g_cfg.espNames);
                ImGui::Checkbox("Distance", &g_cfg.espDistance);
                ImGui::SliderFloat("Max Distance (m)", &g_cfg.espMaxDist, 25.0f, 1000.0f);
            }
            ImGui::TextDisabled("الأوفسيتات من IDA ← Offsets.h (شوف README)");
        }

        if (ImGui::CollapsingHeader("Settings")) {
            ImGui::Checkbox("Show FPS", &g_cfg.showFps);
            ImGui::SliderFloat("Menu Scale", &g_cfg.menuScale, 0.6f, 2.0f);
        }

        ImGui::Separator();
        ImGui::TextDisabled("الأوفسيتات تُضبط بملف Offsets.h");
        ImGui::TextDisabled("الفلوس/الألماس محمية من السيرفر");
    }
    ImGui::End();
}

} // namespace ModMenu
