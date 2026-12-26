package com.modmenu;

import android.app.Activity;
import android.app.Application;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;

/**
 * نقطة الدخول التلقائية للمكتبة (Drop-in):
 * يُعرَّف كـ ContentProvider بالـ AndroidManifest، فيعمل قبل أي Activity.
 * يسجّل ActivityLifecycleCallbacks ويحقن القائمة بأي نشاط ينفتح داخل اللعبة
 * (v4: بدون الاعتماد على اسم UnityPlayerActivity — نشاط اللعبة الفعلي قد يكون
 * باسم مخصص أو يستضيف Unity كـ Fragment، إضافة لإعادة الحقن عند كل نشاط جديد
 * لأن كل نشاط له decorView مستقل).
 *
 * سطر الدمج الوحيد المطلوب بالـ Manifest داخل <application>:
 * <provider android:name="com.modmenu.ModInitProvider"
 *           android:authorities="${applicationId}.modmenu.init"
 *           android:exported="false" android:initOrder="2147483647" />
 */
public class ModInitProvider extends ContentProvider {

    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @Override
    public boolean onCreate() {
        try {
            Context ctx = getContext();
            if (ctx == null) return true;
            Application app = ctx.getApplicationContext() instanceof Application
                    ? (Application) ctx.getApplicationContext() : null;
            if (app == null && ctx instanceof Application) app = (Application) ctx;
            if (app == null) return true;

            // ملاحظة: لا نحمّل الـ native هنا (بداية التشغيل) حتى لا نتصادم
            // مع تحميل محرك اللعبة نفسه — التحميل يحدث عند ModLoader.init
            // عندما يظهر نشاط اللعبة ويكون كل شيء مستقراً.

            app.registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
                @Override
                public void onActivityCreated(Activity activity, Bundle savedInstanceState) {
                    Log.i("UnityEspMod", "activityCreated: " + activity.getClass().getName());
                    scheduleInject(activity);
                }

                @Override
                public void onActivityResumed(Activity activity) {
                    // شبكة أمان إضافية: لو فات الحقن من Created لأي سبب، يلتقطه Resumed.
                    scheduleInject(activity);
                }

                @Override public void onActivityStarted(Activity a) {}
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

    /** يؤجل حقن القائمة حتى تستقر نافذة النشاط (decorView جاهز) */
    private void scheduleInject(final Activity activity) {
        try {
            if (activity == null || activity.isFinishing() || activity.isDestroyed()) return;
            activity.getWindow().getDecorView().post(new Runnable() {
                @Override
                public void run() {
                    // على الخيط الرئيسي حصراً
                    if (Looper.myLooper() == Looper.getMainLooper()) {
                        ModLoader.init(activity);
                    } else {
                        mainHandler.post(new Runnable() {
                            @Override public void run() { ModLoader.init(activity); }
                        });
                    }
                }
            });
        } catch (Throwable t) {
            Log.e("UnityEspMod", "scheduleInject failed", t);
        }
    }

    @Override public Cursor query(Uri uri, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri uri) { return null; }
    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String s, String[] a) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String s, String[] a) { return 0; }
}
