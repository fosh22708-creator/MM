package com.modmenu;

import android.app.Activity;
import android.app.Application;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;

/**
 * نقطة الدخول التلقائية للمكتبة (Drop-in):
 * يُعرَّف كـ ContentProvider بالـ AndroidManifest، فيعمل قبل أي Activity.
 * يسجّل ActivityLifecycleCallbacks، وعندما تظهر UnityPlayerActivity
 * يحقن قائمة المود + طبقة ESP مباشرة — بدون أي باتش Smali.
 *
 * سطر الدمج الوحيد المطلوب بالـ Manifest داخل <application>:
 * <provider android:name="com.modmenu.ModInitProvider"
 *           android:authorities="${applicationId}.modmenu.init"
 *           android:exported="false" android:initOrder="2147483647" />
 */
public class ModInitProvider extends ContentProvider {

    @Override
    public boolean onCreate() {
        try {
            Context ctx = getContext();
            if (ctx == null) return true;
            Application app = ctx.getApplicationContext() instanceof Application
                    ? (Application) ctx.getApplicationContext() : null;
            if (app == null && ctx instanceof Application) app = (Application) ctx;
            if (app == null) return true;

            // ملاحظة v3: لا نحمّل الـ native هنا (بداية التشغيل) حتى لا نتصادم
            // مع تحميل محرك اللعبة نفسه - التحميل يحدث عند ModLoader.init
            // عندما تظهر UnityPlayerActivity ويكون كل شيء مستقراً.

            app.registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
                @Override
                public void onActivityCreated(Activity activity, Bundle savedInstanceState) {
                    String name = activity.getClass().getName();
                    Log.i("UnityEspMod", "activityCreated: " + name);
                    if (isUnityActivity(activity)) {
                        // انتظر إنشاء نافذة النشاط حتى يتوفر decorView مستقر
                        activity.getWindow().getDecorView().post(new Runnable() {
                            @Override
                            public void run() {
                                ModLoader.init(activity);
                            }
                        });
                    }
                }

                @Override public void onActivityStarted(Activity a) {}
                @Override public void onActivityResumed(Activity a) {}
                @Override public void onActivityPaused(Activity a) {}
                @Override public void onActivityStopped(Activity a) {}
                @Override public void onActivitySaveInstanceState(Activity a, Bundle b) {}
                @Override public void onActivityDestroyed(Activity a) {}
            });
        } catch (Throwable t) {
            Log.e("UnityEspMod", "ModInitProvider failed", t);
        }
        return true;
    }

    /** UnityPlayerActivity نفسه أو أي كلاس يرث منه (أسماء مخصصة باللعبة) */
    private static boolean isUnityActivity(Activity activity) {
        Class<?> cls = activity.getClass();
        while (cls != null) {
            String n = cls.getName();
            if (n.contains("UnityPlayerActivity") || n.contains("unity3d")) return true;
            cls = cls.getSuperclass();
        }
        return false;
    }

    @Override public Cursor query(Uri uri, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri uri) { return null; }
    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String s, String[] a) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String s, String[] a) { return 0; }
}
