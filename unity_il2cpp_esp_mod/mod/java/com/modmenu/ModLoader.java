package com.modmenu;

import android.app.Activity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

/**
 * نقطة الدخول: تُستدعى من ModInitProvider عند ظهور نشاط اللعبة
 * (أو من باتش smali اختيارياً: ModLoader.init(Activity)).
 *
 * v4: الحقن لكل نشاط على حدة (كل نشاط له decorView مستقل، فالحارس العام
 * "مرة واحدة" كان يمنع الظهور على الشاشة الحقيقية إذا مرّ نشاط مؤقت أولاً).
 * الحماية من التكرار تتم بفحص Tag على الـ decorView نفسه.
 */
public class ModLoader {
    static {
        try {
            System.loadLibrary("mod");
        } catch (Throwable t) {
            android.util.Log.e("UnityEspMod", "loadLibrary failed", t);
        }
    }

    private static final Object INJECT_TAG = "UnityEspModMenu_injected_v4";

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
        if (activity == null) return;
        try {
            if (activity.isFinishing() || activity.isDestroyed()) return;

            final ViewGroup decor = (ViewGroup) activity.getWindow().getDecorView();
            if (INJECT_TAG.equals(decor.getTag())) return; // محقون مسبقاً بهذا النشاط

            Settings.apply();

            Runnable inject = new Runnable() {
                @Override
                public void run() {
                    if (INJECT_TAG.equals(decor.getTag())) return;
                    decor.setTag(INJECT_TAG);

                    // 1) القائمة أولاً (الزر) — حتى لو فشل أي شيء ثاني تبقى ظاهرة
                    try {
                        ModMenu menu = new ModMenu(activity);
                        menu.setTag(INJECT_TAG);
                        menu.setLayoutParams(new FrameLayout.LayoutParams(
                                FrameLayout.LayoutParams.MATCH_PARENT,
                                FrameLayout.LayoutParams.MATCH_PARENT));
                        decor.addView(menu);
                    } catch (Throwable t) {
                        android.util.Log.e("UnityEspMod", "menu add failed", t);
                    }

                    // 2) طبقة ESP بمعزل — فشلها لا يمنع ظهور القائمة أبداً
                    try {
                        ESPView espView = new ESPView(activity);
                        espView.setTag("UnityEspModEspView");
                        espView.setLayoutParams(new FrameLayout.LayoutParams(
                                FrameLayout.LayoutParams.MATCH_PARENT,
                                FrameLayout.LayoutParams.MATCH_PARENT));
                        decor.addView(espView);
                    } catch (Throwable t) {
                        android.util.Log.e("UnityEspMod", "espView add failed", t);
                    }

                    android.util.Log.i("UnityEspMod",
                            "MOD menu injected into " + activity.getClass().getName());
                    // تنبيه بصري للتشخيص: إذا ما طلع هذا التنبيه فالحقن ما وصل أصلاً
                    try {
                        android.widget.Toast.makeText(activity,
                                "MOD INJECTED OK", android.widget.Toast.LENGTH_LONG).show();
                    } catch (Throwable ignored) {}
                }
            };

            if (LooperIsMain()) {
                decor.post(inject);
            } else {
                activity.runOnUiThread(inject);
            }
        } catch (Throwable t) {
            android.util.Log.e("UnityEspMod", "ModLoader.init failed", t);
        }
    }

    private static boolean LooperIsMain() {
        return android.os.Looper.myLooper() == android.os.Looper.getMainLooper();
    }
}
