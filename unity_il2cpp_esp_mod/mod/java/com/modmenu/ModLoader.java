package com.modmenu;

import android.app.Activity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

/**
 * نقطة الدخول: تُستدعى من MainActivity بعد onCreate (باتش smali)
 *   invoke-static {p0}, Lcom/modmenu/ModLoader;->init(Landroid/app/Activity;)V
 */
public class ModLoader {
    static {
        try {
            System.loadLibrary("mod");
        } catch (Throwable t) {
            android.util.Log.e("UnityEspMod", "loadLibrary failed", t);
        }
    }

    private static boolean inited = false;

    // ---- natives (Main.cpp) ----
    public static native boolean isReady();
    public static native String getLog();
    public static native String getEspData(int viewW, int viewH);
    public static native int getPlayerCount();
    public static native void updateSettings(boolean enabled, boolean box, boolean name,
            boolean health, boolean armor, boolean dist, boolean lines,
            boolean onlyPlayers, boolean hideDead, boolean showSelf,
            float maxDist, int maxHealth);

    public static void init(final Activity activity) {
        if (inited || activity == null) return;
        inited = true;
        Settings.apply();

        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ViewGroup decor = (ViewGroup) activity.getWindow().getDecorView();

                    ESPView espView = new ESPView(activity);
                    espView.setLayoutParams(new FrameLayout.LayoutParams(
                            FrameLayout.LayoutParams.MATCH_PARENT,
                            FrameLayout.LayoutParams.MATCH_PARENT));
                    decor.addView(espView);

                    ModMenu menu = new ModMenu(activity);
                    menu.setLayoutParams(new FrameLayout.LayoutParams(
                            FrameLayout.LayoutParams.MATCH_PARENT,
                            FrameLayout.LayoutParams.MATCH_PARENT));
                    decor.addView(menu);
                } catch (Throwable t) {
                    android.util.Log.e("UnityEspMod", "init UI failed", t);
                }
            }
        });
    }
}
