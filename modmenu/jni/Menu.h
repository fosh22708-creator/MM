#pragma once

namespace ModMenu {

// قائمة ESP فقط — بدون أي ميزات غش أخرى
struct Config {
    // القائمة
    bool  menuOpen    = true;
    float menuScale   = 1.0f;
    bool  showFps     = true;

    // ESP
    bool  espEnabled  = true;
    bool  espBoxes    = true;   // صناديق حول اللاعبين
    bool  espNames    = true;   // أسماء اللاعبين
    bool  espDistance = true;   // المسافة بالمتر
    bool  espHealthBar= true;   // شريط الصحة
    bool  espSnaplines= false;  // خطوط من الشاشة للاعبين
    float espMaxDist  = 300.0f; // أقصى مسافة بالمتر
    float espColor[4] = {1.0f, 0.25f, 0.25f, 1.0f}; // لون الصناديق (أحمر افتراضياً)
};

inline Config g_cfg;

void DrawMenu();
void DrawESP();

} // namespace ModMenu
