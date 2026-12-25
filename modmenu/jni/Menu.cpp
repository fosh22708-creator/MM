#include "Menu.h"
#include "ESP.h"
#include "imgui.h"

namespace ModMenu {

// ستايل داكن بلمسات حمراء (ESP)
static void ApplyStyle() {
    ImGuiStyle& st = ImGui::GetStyle();
    st.WindowRounding = 10.0f;
    st.FrameRounding  = 6.0f;
    st.GrabRounding   = 6.0f;
    st.WindowPadding  = ImVec2(12, 10);
    st.FramePadding   = ImVec2(10, 6);
    st.ItemSpacing    = ImVec2(8, 6);
    st.WindowBorderSize = 1.0f;

    ImVec4* c = st.Colors;
    c[ImGuiCol_WindowBg]       = ImVec4(0.06f, 0.06f, 0.08f, 0.94f);
    c[ImGuiCol_TitleBg]        = ImVec4(0.12f, 0.04f, 0.04f, 1.00f);
    c[ImGuiCol_TitleBgActive]  = ImVec4(0.35f, 0.08f, 0.08f, 1.00f);
    c[ImGuiCol_Border]         = ImVec4(0.55f, 0.15f, 0.15f, 0.60f);
    c[ImGuiCol_FrameBg]        = ImVec4(0.14f, 0.13f, 0.15f, 1.00f);
    c[ImGuiCol_FrameBgHovered] = ImVec4(0.32f, 0.12f, 0.12f, 1.00f);
    c[ImGuiCol_FrameBgActive]  = ImVec4(0.45f, 0.15f, 0.15f, 1.00f);
    c[ImGuiCol_CheckMark]      = ImVec4(1.00f, 0.30f, 0.30f, 1.00f);
    c[ImGuiCol_SliderGrab]     = ImVec4(1.00f, 0.28f, 0.28f, 1.00f);
    c[ImGuiCol_SliderGrabActive] = ImVec4(1.00f, 0.45f, 0.45f, 1.00f);
    c[ImGuiCol_Button]         = ImVec4(0.32f, 0.10f, 0.10f, 1.00f);
    c[ImGuiCol_ButtonHovered]  = ImVec4(0.50f, 0.15f, 0.15f, 1.00f);
    c[ImGuiCol_ButtonActive]   = ImVec4(0.70f, 0.22f, 0.22f, 1.00f);
    c[ImGuiCol_Header]         = ImVec4(0.32f, 0.10f, 0.10f, 0.80f);
    c[ImGuiCol_HeaderHovered]  = ImVec4(0.45f, 0.15f, 0.15f, 1.00f);
    c[ImGuiCol_Separator]      = ImVec4(0.55f, 0.15f, 0.15f, 0.80f);
    c[ImGuiCol_Text]           = ImVec4(0.95f, 0.93f, 0.90f, 1.00f);
    c[ImGuiCol_TextDisabled]   = ImVec4(0.60f, 0.56f, 0.52f, 1.00f);
}

void DrawESP() {
    ESP::Draw();
}

void DrawMenu() {
    static float lastScale = 1.0f;
    static bool styleInit = false;
    if (!styleInit) { ApplyStyle(); styleInit = true; }
    if (g_cfg.menuScale != lastScale) {
        ImGui::GetStyle().ScaleAllSizes(g_cfg.menuScale / lastScale);
        lastScale = g_cfg.menuScale;
    }
    const float s = g_cfg.menuScale;

    // زر MOD المصغّر
    if (!g_cfg.menuOpen) {
        ImGui::SetNextWindowPos(ImVec2(16, 120), ImGuiCond_Always);
        ImGui::SetNextWindowSize(ImVec2(76 * s, 46 * s), ImGuiCond_Always);
        const ImGuiWindowFlags flags = ImGuiWindowFlags_NoTitleBar |
                                       ImGuiWindowFlags_NoResize |
                                       ImGuiWindowFlags_NoScrollbar |
                                       ImGuiWindowFlags_NoCollapse;
        ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.30f, 0.08f, 0.08f, 0.92f));
        if (ImGui::Begin("##modbtn", nullptr, flags)) {
            ImGui::PushStyleColor(ImGuiCol_Button, ImVec4(0.85f, 0.20f, 0.20f, 1.00f));
            if (ImGui::Button("ESP", ImVec2(-1, -1))) g_cfg.menuOpen = true;
            ImGui::PopStyleColor();
        }
        ImGui::End();
        ImGui::PopStyleColor();
        return;
    }

    // قائمة ESP الرئيسية
    ImGui::SetNextWindowSize(ImVec2(320 * s, 0), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowPos(ImVec2(40, 60), ImGuiCond_FirstUseEver);
    if (ImGui::Begin("MIRAGE CITY — ESP", &g_cfg.menuOpen,
                     ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoScrollbar)) {

        if (g_cfg.showFps)
            ImGui::TextColored(ImVec4(1.0f, 0.45f, 0.45f, 1.0f), "FPS: %.0f", ImGui::GetIO().Framerate);
        ImGui::SameLine();
        ImGui::TextColored(ImVec4(0.4f, 0.9f, 0.4f, 1.0f), "ESP ONLY");
        ImGui::Separator();

        ImGui::Checkbox("تفعيل ESP", &g_cfg.espEnabled);
        ImGui::Spacing();

        if (g_cfg.espEnabled) {
            ImGui::Checkbox("صناديق حول اللاعبين", &g_cfg.espBoxes);
            ImGui::Checkbox("أسماء اللاعبين", &g_cfg.espNames);
            ImGui::Checkbox("المسافة (متر)", &g_cfg.espDistance);
            ImGui::Checkbox("شريط الصحة", &g_cfg.espHealthBar);
            ImGui::Checkbox("خطوط (Snaplines)", &g_cfg.espSnaplines);
            ImGui::Spacing();
            ImGui::SliderFloat("أقصى مسافة", &g_cfg.espMaxDist, 25.0f, 1000.0f, "%.0f m");
            ImGui::ColorEdit4("لون الصناديق", g_cfg.espColor);
        }

        ImGui::Separator();
        ImGui::Checkbox("إظهار FPS", &g_cfg.showFps);
        ImGui::SliderFloat("حجم القائمة", &g_cfg.menuScale, 0.6f, 2.0f, "x%.1f");

        ImGui::Spacing();
        ImGui::TextDisabled("GWorld → GameState → PlayerArray → Pawn");
    }
    ImGui::End();
}

} // namespace ModMenu
