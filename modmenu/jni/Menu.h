#pragma once

namespace ModMenu {

struct Config {
    bool  menuOpen        = true;
    bool  godMode         = false;
    float playerSpeedMul  = 1.0f;
    bool  infiniteStamina = false;
    bool  noReload        = false;
    bool  noRecoil        = false;
    float fireRateMul     = 1.0f;
    float vehicleSpeedMul = 1.0f;
    bool  espEnabled      = false;
    bool  espBoxes        = true;
    bool  espNames        = true;
    bool  espDistance     = true;
    float espMaxDist      = 300.0f; // بالمتر
    bool  showFps         = true;
    float menuScale       = 1.0f;
};

inline Config g_cfg;

void DrawMenu();
void DrawESP();

} // namespace ModMenu
