#include "Menu.h"
#include "ESP.h"
#include "Offsets.h"
#include "imgui.h"
#include <cstdio>

namespace ModMenu {

// ---- ستايل غانغستار: داكن مع لمسات برتقالية ----
static void ApplyGangstarStyle() {
    ImGuiStyle& st = ImGui::GetStyle();
    st.WindowRounding   = 10.0f;
    st.FrameRounding    = 6.0f;
    st.GrabRounding     = 6.0f;
    st.TabRounding      = 6.0f;
    st.ScrollbarRounding= 6.0f;
    st.WindowPadding    = ImVec2(12, 10);
    st.FramePadding     = ImVec2(10, 6);
    st.ItemSpacing      = ImVec2(8, 6);
    st.WindowBorderSize = 1.0f;
    st.FrameBorderSize  = 0.0f;

    ImVec4* c = st.Colors;
    c[ImGuiCol_WindowBg]           = ImVec4(0.06f, 0.06f, 0.08f, 0.94f);
    c[ImGuiCol_TitleBg]            = ImVec4(0.10f, 0.05f, 0.03f, 1.00f);
    c[ImGuiCol_TitleBgActive]      = ImVec4(0.25f, 0.10f, 0.04f, 1.00f);
    c[ImGuiCol_TitleBgCollapsed]   = ImVec4(0.10f, 0.05f, 0.03f, 0.80f);
    c[ImGuiCol_Border]             = ImVec4(0.45f, 0.20f, 0.08f, 0.60f);
    c[ImGuiCol_FrameBg]            = ImVec4(0.14f, 0.13f, 0.15f, 1.00f);
    c[ImGuiCol_FrameBgHovered]     = ImVec4(0.30f, 0.16f, 0.08f, 1.00f);
    c[ImGuiCol_FrameBgActive]      = ImVec4(0.42f, 0.20f, 0.09f, 1.00f);
    c[ImGuiCol_CheckMark]          = ImVec4(1.00f, 0.45f, 0.15f, 1.00f);
    c[ImGuiCol_SliderGrab]         = ImVec4(1.00f, 0.40f, 0.12f, 1.00f);
    c[ImGuiCol_SliderGrabActive]   = ImVec4(1.00f, 0.55f, 0.20f, 1.00f);
    c[ImGuiCol_Button]             = ImVec4(0.30f, 0.14f, 0.06f, 1.00f);
    c[ImGuiCol_ButtonHovered]      = ImVec4(0.50f, 0.22f, 0.08f, 1.00f);
    c[ImGuiCol_ButtonActive]       = ImVec4(0.70f, 0.30f, 0.10f, 1.00f);
    c[ImGuiCol_Header]             = ImVec4(0.30f, 0.14f, 0.06f, 0.80f);
    c[ImGuiCol_HeaderHovered]      = ImVec4(0.45f, 0.20f, 0.08f, 1.00f);
    c[ImGuiCol_HeaderActive]       = ImVec4(0.60f, 0.26f, 0.09f, 1.00f);
    c[ImGuiCol_Tab]                = ImVec4(0.16f, 0.10f, 0.07f, 1.00f);
    c[ImGuiCol_TabHovered]         = ImVec4(0.50f, 0.22f, 0.08f, 1.00f);
    c[ImGuiCol_TabSelected]          = ImVec4(0.65f, 0.28f, 0.10f, 1.00f);
    c[ImGuiCol_TabDimmed]       = ImVec4(0.12f, 0.08f, 0.06f, 1.00f);
    c[ImGuiCol_TabDimmedSelected] = ImVec4(0.40f, 0.18f, 0.07f, 1.00f);
    c[ImGuiCol_Separator]          = ImVec4(0.45f, 0.20f, 0.08f, 0.80f);
    c[ImGuiCol_Text]               = ImVec4(0.95f, 0.93f, 0.90f, 1.00f);
    c[ImGuiCol_TextDisabled]       = ImVec4(0.60f, 0.56f, 0.52f, 1.00f);
}

void DrawESP() {
    ESP::Draw();
}

static bool TabButton(const char* label, int idx) {
    bool active = (g_cfg.activeTab == idx);
    if (active) {
        ImGui::PushStyleColor(ImGuiCol_Button,        ImVec4(0.65f, 0.28f, 0.10f, 1.00f));
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImVec4(0.75f, 0.33f, 0.12f, 1.00f));
    }
    bool pressed = ImGui::Button(label, ImVec2(-1, 0));
    if (active) ImGui::PopStyleColor(2);
    if (pressed) g_cfg.activeTab = idx;
    return pressed;
}

void DrawMenu() {
    // ضبط الحجم بدون تراكم (ScaleAllSizes تراكمي، فنحسب النسبة)
    static float lastScale = 1.0f;
    static bool styleInit = false;
    if (!styleInit) { ApplyGangstarStyle(); styleInit = true; }
    if (g_cfg.menuScale != lastScale) {
        ImGui::GetStyle().ScaleAllSizes(g_cfg.menuScale / lastScale);
        lastScale = g_cfg.menuScale;
    }
    const float s = g_cfg.menuScale;

    // ---- زر MOD المصغّر لما القائمة مسكّرة ----
    if (!g_cfg.menuOpen) {
        ImGui::SetNextWindowPos(ImVec2(16, 120), ImGuiCond_Always);
        ImGui::SetNextWindowSize(ImVec2(76 * s, 46 * s), ImGuiCond_Always);
        const ImGuiWindowFlags flags = ImGuiWindowFlags_NoTitleBar |
                                       ImGuiWindowFlags_NoResize |
                                       ImGuiWindowFlags_NoScrollbar |
                                       ImGuiWindowFlags_NoCollapse;
        ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.30f, 0.12f, 0.05f, 0.92f));
        if (ImGui::Begin("##modbtn", nullptr, flags)) {
            ImGui::PushStyleColor(ImGuiCol_Button, ImVec4(0.90f, 0.38f, 0.12f, 1.00f));
            if (ImGui::Button("MOD", ImVec2(-1, -1))) g_cfg.menuOpen = true;
            ImGui::PopStyleColor();
        }
        ImGui::End();
        ImGui::PopStyleColor();
        return;
    }

    // ---- القائمة الرئيسية ----
    ImGui::SetNextWindowSize(ImVec2(400 * s, 480 * s), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowPos(ImVec2(40, 60), ImGuiCond_FirstUseEver);
    if (ImGui::Begin("GANGSTAR MIRAGE CITY  —  MOD MENU", &g_cfg.menuOpen,
                     ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoScrollbar)) {

        // ---- شريط علوي: FPS + حالة ----
        if (g_cfg.showFps) {
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "FPS: %.0f", ImGui::GetIO().Framerate);
            ImGui::SameLine();
        }
        ImGui::TextColored(ImVec4(0.4f, 0.9f, 0.4f, 1.0f), "ARM64 | libUE4 hooked");
        ImGui::Separator();

        // ---- التبويبات (عمود يسار) ----
        ImGui::BeginChild("##tabs", ImVec2(110 * s, -1), true);
        TabButton("[1] اللاعب", 0);
        ImGui::Spacing();
        TabButton("[2] السلاح", 1);
        ImGui::Spacing();
        TabButton("[3] المركبة", 2);
        ImGui::Spacing();
        TabButton("[4] المرئيات", 3);
        ImGui::Spacing();
        TabButton("[5] الشرطة", 4);
        ImGui::Spacing();
        TabButton("[6] الإعدادات", 5);
        ImGui::EndChild();

        ImGui::SameLine();

        // ---- المحتوى ----
        ImGui::BeginChild("##content", ImVec2(0, -1), true);

        switch (g_cfg.activeTab) {

        case 0: { // اللاعب
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "اللاعب — Player");
            ImGui::Separator();
            ImGui::Checkbox("God Mode (مناعة كاملة)", &g_cfg.godMode);
            ImGui::Checkbox("صحة كاملة دائماً", &g_cfg.fullHealth);
            ImGui::SliderFloat("مضاعف الصحة القصوى", &g_cfg.healthMul, 1.0f, 10.0f, "x%.1f");
            ImGui::Spacing();
            ImGui::SliderFloat("سرعة المشي", &g_cfg.playerSpeedMul, 1.0f, 10.0f, "x%.1f");
            ImGui::SliderFloat("سرعة الركض", &g_cfg.runSpeedMul, 1.0f, 10.0f, "x%.1f");
            ImGui::SliderFloat("سرعة السبرنت", &g_cfg.sprintSpeedMul, 1.0f, 10.0f, "x%.1f");
            ImGui::Spacing();
            ImGui::Checkbox("طاقة لا نهائية", &g_cfg.infiniteStamina);
            ImGui::Checkbox("مانا لا نهائية", &g_cfg.infiniteMana);
            ImGui::Spacing();
            ImGui::TextDisabled("الصحة: StatsComponent+0x38 | God Mode: SAFL_Health_SetInvulnerable");
            break;
        }

        case 1: { // السلاح
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "السلاح — Weapon");
            ImGui::Separator();
            ImGui::Checkbox("ذخيرة لا نهائية", &g_cfg.infiniteAmmo);
            ImGui::Checkbox("بلا تلقيم", &g_cfg.noReload);
            ImGui::Checkbox("بلا ارتداد", &g_cfg.noRecoil);
            ImGui::SliderFloat("مضاعف سرعة الرمي", &g_cfg.fireRateMul, 1.0f, 5.0f, "x%.1f");
            ImGui::SliderFloat("مضاعف ضرر السلاح", &g_cfg.weaponDamageMul, 1.0f, 20.0f, "x%.1f");
            ImGui::Spacing();
            ImGui::TextDisabled("الذخيرة: CurrentAmmo+0x390 | الضرر: SAFL_Weapon_SetDamage");
            break;
        }

        case 2: { // المركبة
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "المركبة — Vehicle");
            ImGui::Separator();
            ImGui::SliderFloat("سرعة المركبة", &g_cfg.vehicleSpeedMul, 1.0f, 8.0f, "x%.1f");
            ImGui::Checkbox("نيترو/تعزيز إضافي", &g_cfg.vehicleBoost);
            ImGui::Spacing();
            ImGui::TextDisabled("السرعة: VehicleSpeed+0x25c | Car_Speed: SAFL_Car_Speed");
            break;
        }

        case 3: { // المرئيات
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "المرئيات — Visuals / ESP");
            ImGui::Separator();
            ImGui::Checkbox("تفعيل ESP", &g_cfg.espEnabled);
            if (g_cfg.espEnabled) {
                ImGui::Indent();
                ImGui::Checkbox("صناديق", &g_cfg.espBoxes);
                ImGui::Checkbox("أسماء", &g_cfg.espNames);
                ImGui::Checkbox("مسافة", &g_cfg.espDistance);
                ImGui::Checkbox("شريط صحة", &g_cfg.espHealthBar);
                ImGui::Checkbox("خطوط (Snaplines)", &g_cfg.espSnaplines);
                ImGui::SliderFloat("أقصى مسافة (م)", &g_cfg.espMaxDist, 25.0f, 1000.0f, "%.0f");
                ImGui::Unindent();
            }
            ImGui::Spacing();
            ImGui::TextDisabled("GWorld+0xbb17e30 → GameState+0x120 → PlayerArray+0x248");
            break;
        }

        case 4: { // الشرطة
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "الشرطة — Wanted");
            ImGui::Separator();
            ImGui::Checkbox("الشرطة تتجاهلك (Never Wanted)", &g_cfg.neverWanted);
            ImGui::SliderInt("مستوى المطلوبية", &g_cfg.wantedLevel, 0, 6);
            ImGui::TextDisabled("0 = بريء | 6 = مطلوب جداً");
            ImGui::Spacing();
            if (ImGui::Button("صفّر المطلوبية الآن", ImVec2(-1, 0))) g_cfg.wantedLevel = 0;
            ImGui::Spacing();
            ImGui::TextDisabled("SAFL_Wanted_IgnorePlayer + SAFL_Wanted_SetLevel");
            ImGui::TextDisabled("ملاحظة: بعضها قد يُعاد ضبطه من السيرفر");
            break;
        }

        case 5: { // الإعدادات
            ImGui::TextColored(ImVec4(1.0f, 0.55f, 0.2f, 1.0f), "الإعدادات — Settings");
            ImGui::Separator();
            ImGui::Checkbox("إظهار FPS", &g_cfg.showFps);
            ImGui::SliderFloat("حجم القائمة", &g_cfg.menuScale, 0.6f, 2.0f, "x%.1f");
            ImGui::ColorEdit4("لون القائمة", g_cfg.accentColor);
            ImGui::Spacing();
            if (ImGui::Button("إعادة ضبط كل شي", ImVec2(-1, 0))) g_cfg = Config{};
            ImGui::Spacing();
            ImGui::TextDisabled("Extract: dump_everything.py ← libUE4_dump.txt");
            ImGui::TextDisabled("الفلوس/الألماس محمية سيرفر-سايد");
            break;
        }
        }

        ImGui::EndChild();
    }
    ImGui::End();
}

} // namespace ModMenu
