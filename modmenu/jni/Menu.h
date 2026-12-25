#pragma once

namespace ModMenu {

struct Config {
    // القائمة
    bool  menuOpen        = true;
    float menuScale       = 1.0f;
    bool  showFps         = true;
    int   activeTab       = 0; // 0=لاعب 1=سلاح 2=مركبة 3=مرئيات 4=شرطة 5=إعدادات

    // اللاعب
    bool  godMode         = false;
    float playerSpeedMul  = 1.0f;   // مضاعف سرعة المشي
    float runSpeedMul     = 1.0f;   // مضاعف سرعة الركض
    float sprintSpeedMul  = 1.0f;   // مضاعف سرعة السبرنت
    bool  infiniteStamina = false;
    bool  infiniteMana    = false;
    bool  neverWanted     = false;  // الشرطة تتجاهلك
    int   wantedLevel     = 0;      // مستوى المطلوبية (0-6)
    float healthMul       = 1.0f;   // مضاعف الصحة القصوى
    bool  fullHealth      = false;  // صحة كاملة دائماً

    // السلاح
    bool  noReload        = false;
    bool  noRecoil        = false;
    float fireRateMul     = 1.0f;
    float weaponDamageMul = 1.0f;   // مضاعف ضرر السلاح
    bool  infiniteAmmo    = false;

    // المركبة
    float vehicleSpeedMul = 1.0f;
    bool  vehicleBoost    = false;

    // المرئيات (ESP)
    bool  espEnabled      = false;
    bool  espBoxes        = true;
    bool  espNames        = true;
    bool  espDistance     = true;
    bool  espHealthBar    = true;   // شريط صحة فوق الرأس
    bool  espSnaplines    = false;  // خطوط من الشاشة للاعبين
    float espMaxDist      = 300.0f; // بالمتر

    // ألوان
    float accentColor[4]  = {1.0f, 0.35f, 0.15f, 1.0f}; // برتقالي غانغستار
};

inline Config g_cfg;

void DrawMenu();
void DrawESP();
void ApplyMemoryFeatures(); // تُستدعى كل فريم من Main.cpp

} // namespace ModMenu
