package com.modmenu;

/** إعدادات الـ ESP - تُزامن للـ native عند أي تغيير */
public class Settings {
    public static boolean enabled = true;
    public static boolean showBox = true;
    public static boolean showName = true;      // DigitalId
    public static boolean showHealth = true;
    public static boolean showArmor = true;
    public static boolean showDistance = true;
    public static boolean showLines = false;
    public static boolean onlyPlayers = false;  // إخفاء NPC
    public static boolean hideDead = false;
    public static boolean showSelf = false;
    public static float maxDistance = 300f;     // 0 = بلا حد
    public static int maxHealth = 100;

    public static void apply() {
        try {
            ModLoader.updateSettings(enabled, showBox, showName, showHealth,
                    showArmor, showDistance, showLines, onlyPlayers,
                    hideDead, showSelf, maxDistance, maxHealth);
        } catch (Throwable ignored) {
        }
    }
}
