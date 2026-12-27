package com.modmenu;

import android.animation.ValueAnimator;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;

/**
 * قائمة المود الاحترافية (تصميم Eleutheria-style):
 * لوحة داكنة شفافة بحدود سماوية مخضرّة، تبويب ESP على اليسار،
 * والمحتوى (سويتشات ESP + سلايدر + الحالة + اللوج) على اليمين.
 * زر MOD دائري عائم للفتح، وعلامة ✕ أعلى اليمين للإغلاق.
 */
public class ModMenu extends FrameLayout {

    private static final int TEAL = Color.rgb(20, 184, 166);
    private static final int TEAL_DARK_TEXT = Color.rgb(4, 47, 42);
    private static final int PANEL_BG = Color.argb(210, 7, 13, 13);
    private static final int DIVIDER = Color.argb(120, 20, 184, 166);
    private static final int TEXT_WHITE = Color.rgb(240, 248, 247);
    private static final int TEXT_DIM = Color.rgb(170, 190, 188);
    private static final int AMBER = Color.rgb(245, 158, 11);
    private static final int TRACK_OFF = Color.argb(140, 110, 125, 125);

    private FrameLayout panelWrap;
    private TextView statusView;
    private View statusDot;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean logRunning = false;
    private float density = 1f;

    private final Runnable logUpdater = new Runnable() {
        @Override
        public void run() {
            boolean ready = false;
            int players = 0;
            try {
                ready = ModLoader.isReady();
                if (ready) players = ModLoader.getPlayerCount();
            } catch (Throwable ignored) {
            }
            if (statusView != null) {
                statusView.setText(ready ? "READY - players: " + players : "LOADING native...");
                statusView.setTextColor(ready ? TEAL : AMBER);
            }
            if (statusDot != null) statusDot.setBackground(dotDrawable(ready ? TEAL : AMBER));
            handler.postDelayed(this, 1000);
        }
    };

    public ModMenu(Context context) {
        super(context);
        density = context.getResources().getDisplayMetrics().density;
        setClickable(false);

        // --- زر MOD الدائري العائم (أعلى اليسار) ---
        TextView modBtn = new TextView(context);
        modBtn.setText("MOD");
        modBtn.setTextColor(Color.WHITE);
        modBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
        modBtn.setTypeface(Typeface.DEFAULT_BOLD);
        modBtn.setGravity(Gravity.CENTER);
        modBtn.setBackground(circleTeal());
        modBtn.setElevation(dp(6));
        int btnSize = dp(58);
        FrameLayout.LayoutParams btnLp = new FrameLayout.LayoutParams(btnSize, btnSize);
        btnLp.gravity = Gravity.TOP | Gravity.START;
        btnLp.setMargins(dp(16), dp(24), 0, 0);
        modBtn.setLayoutParams(btnLp);
        addView(modBtn);

        panelWrap = buildPanel(context);
        panelWrap.setVisibility(View.GONE);
        addView(panelWrap);

        // زر MOD قابل للسحب بأي مكان: اسحب فيتحرك، وانقر دون سحب فيفتح/يغلق القائمة
        modBtn.setOnTouchListener(new OnTouchListener() {
            private float downX, downY;
            private int startLeft, startTop;
            private boolean dragged;

            @Override
            public boolean onTouch(View v, MotionEvent ev) {
                FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) v.getLayoutParams();
                switch (ev.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        downX = ev.getRawX();
                        downY = ev.getRawY();
                        startLeft = lp.leftMargin;
                        startTop = lp.topMargin;
                        dragged = false;
                        return true;
                    case MotionEvent.ACTION_MOVE:
                        float dx = ev.getRawX() - downX;
                        float dy = ev.getRawY() - downY;
                        if (Math.abs(dx) > dp(8) || Math.abs(dy) > dp(8)) dragged = true;
                        if (dragged) {
                            ViewGroup parent = (ViewGroup) v.getParent();
                            int maxLeft = Math.max(0, parent.getWidth() - v.getWidth());
                            int maxTop = Math.max(0, parent.getHeight() - v.getHeight());
                            lp.leftMargin = Math.max(0, Math.min(startLeft + (int) dx, maxLeft));
                            lp.topMargin = Math.max(0, Math.min(startTop + (int) dy, maxTop));
                            v.setLayoutParams(lp);
                        }
                        return true;
                    case MotionEvent.ACTION_UP:
                        if (!dragged) {
                            if (panelWrap.getVisibility() == View.VISIBLE) {
                                panelWrap.setVisibility(View.GONE);
                                stopLog();
                            } else {
                                panelWrap.setVisibility(View.VISIBLE);
                                startLog();
                            }
                        }
                        return true;
                    default:
                        return false;
                }
            }
        });
    }

    // ---------- بناء اللوحة ----------
    private FrameLayout buildPanel(Context context) {
        FrameLayout wrap = new FrameLayout(context);
        wrap.setClipChildren(false);
        FrameLayout.LayoutParams wrapLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        wrapLp.gravity = Gravity.CENTER;
        wrap.setLayoutParams(wrapLp);

        android.util.DisplayMetrics dm = context.getResources().getDisplayMetrics();
        int panelW = Math.min(dp(460), (int) (dm.widthPixels * 0.52f));
        int panelH = Math.min(dp(320), (int) (dm.heightPixels * 0.80f));

        LinearLayout panel = new LinearLayout(context);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackground(panelBg());
        panel.setElevation(dp(10));
        FrameLayout.LayoutParams panelLp = new FrameLayout.LayoutParams(panelW, panelH);
        panelLp.gravity = Gravity.CENTER;
        panel.setLayoutParams(panelLp);

        // شريط العنوان
        FrameLayout titleBar = new FrameLayout(context);
        titleBar.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView title = new TextView(context);
        title.setText("OneState ESP  |  v9");
        title.setTextColor(TEXT_WHITE);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        title.setGravity(Gravity.CENTER);
        title.setPadding(0, dp(9), 0, dp(8));
        title.setLayoutParams(new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        titleBar.addView(title);

        TextView closeBtn = new TextView(context);
        closeBtn.setText("✕");
        closeBtn.setTextColor(Color.WHITE);
        closeBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17f);
        closeBtn.setTypeface(Typeface.DEFAULT_BOLD);
        closeBtn.setGravity(Gravity.CENTER);
        GradientDrawable closeBg = new GradientDrawable();
        closeBg.setShape(GradientDrawable.OVAL);
        closeBg.setColor(Color.argb(225, 5, 10, 10));
        closeBg.setStroke(Math.max(1, dp(1)), TEAL);
        closeBtn.setBackground(closeBg);
        int closeSize = dp(34);
        FrameLayout.LayoutParams closeLp = new FrameLayout.LayoutParams(closeSize, closeSize);
        closeLp.gravity = Gravity.END | Gravity.CENTER_VERTICAL;
        closeLp.setMargins(0, 0, dp(10), 0);
        closeBtn.setLayoutParams(closeLp);
        closeBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                panelWrap.setVisibility(View.GONE);
                stopLog();
            }
        });
        titleBar.addView(closeBtn);

        panel.addView(titleBar);
        panel.addView(hDivider());

        // الجسم: تبويبات يسار + محتوى يمين
        LinearLayout body = new LinearLayout(context);
        body.setOrientation(LinearLayout.HORIZONTAL);
        body.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // الشريط الجانبي: تبويب ESP الوحيد (مختار دائماً)
        LinearLayout sidebar = new LinearLayout(context);
        sidebar.setOrientation(LinearLayout.VERTICAL);
        sidebar.setPadding(dp(10), dp(12), dp(10), dp(14));
        sidebar.setLayoutParams(new LinearLayout.LayoutParams(dp(92), ViewGroup.LayoutParams.MATCH_PARENT));

        TextView espTab = new TextView(context);
        espTab.setText("ESP");
        espTab.setTextColor(TEAL_DARK_TEXT);
        espTab.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        espTab.setTypeface(Typeface.DEFAULT_BOLD);
        espTab.setGravity(Gravity.CENTER);
        espTab.setBackground(pill(TEAL));
        espTab.setPadding(dp(12), dp(5), dp(12), dp(5));
        LinearLayout.LayoutParams tabLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tabLp.gravity = Gravity.START;
        tabLp.setMargins(dp(2), 0, 0, 0);
        espTab.setLayoutParams(tabLp);
        sidebar.addView(espTab);
        body.addView(sidebar);

        View vDiv = new View(context);
        vDiv.setBackgroundColor(DIVIDER);
        vDiv.setLayoutParams(new LinearLayout.LayoutParams(dp(1), ViewGroup.LayoutParams.MATCH_PARENT));
        body.addView(vDiv);

        // المحتوى القابل للتمرير (يمين)
        ScrollView scroll = new ScrollView(context);
        scroll.setFillViewport(true);
        scroll.setLayoutParams(new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.MATCH_PARENT, 1f));

        LinearLayout content = new LinearLayout(context);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(16), dp(12), dp(16), dp(12));
        content.setLayoutParams(new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        scroll.addView(content);
        body.addView(scroll);

        buildEspContent(context, content);
        panel.addView(body);
        wrap.addView(panel);

        return wrap;
    }

    private void buildEspContent(Context context, LinearLayout content) {
        // صف الحالة
        LinearLayout statusRow = new LinearLayout(context);
        statusRow.setOrientation(LinearLayout.HORIZONTAL);
        statusRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams srLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        srLp.bottomMargin = dp(6);
        statusRow.setLayoutParams(srLp);

        statusDot = new View(context);
        statusDot.setBackground(dotDrawable(AMBER));
        statusRow.addView(statusDot, new LinearLayout.LayoutParams(dp(9), dp(9)));

        statusView = new TextView(context);
        statusView.setText("LOADING native...");
        statusView.setTextColor(AMBER);
        statusView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        LinearLayout.LayoutParams stLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        stLp.setMargins(dp(9), 0, 0, 0);
        statusView.setLayoutParams(stLp);
        statusRow.addView(statusView);
        content.addView(statusRow);
        content.addView(hDivider());

        // سويتشات الـ ESP
        addSwitchRow(context, content, "Enabled", Settings.enabled, c -> { Settings.enabled = c; Settings.apply(); });
        addSwitchRow(context, content, "Box", Settings.showBox, c -> { Settings.showBox = c; Settings.apply(); });
        addSwitchRow(context, content, "Player ID", Settings.showName, c -> { Settings.showName = c; Settings.apply(); });
        addSwitchRow(context, content, "Health bar", Settings.showHealth, c -> { Settings.showHealth = c; Settings.apply(); });
        addSwitchRow(context, content, "Armor text", Settings.showArmor, c -> { Settings.showArmor = c; Settings.apply(); });
        addSwitchRow(context, content, "Distance", Settings.showDistance, c -> { Settings.showDistance = c; Settings.apply(); });
        addSwitchRow(context, content, "Snap lines", Settings.showLines, c -> { Settings.showLines = c; Settings.apply(); });
        addSwitchRow(context, content, "Only players", Settings.onlyPlayers, c -> { Settings.onlyPlayers = c; Settings.apply(); });
        addSwitchRow(context, content, "Hide dead", Settings.hideDead, c -> { Settings.hideDead = c; Settings.apply(); });
        addSwitchRow(context, content, "Show yourself", Settings.showSelf, c -> { Settings.showSelf = c; Settings.apply(); });

        // سلايدر المسافة القصوى
        final TextView distLabel = new TextView(context);
        distLabel.setTextColor(TEXT_WHITE);
        distLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
        final float[] distValues = {50f, 100f, 150f, 200f, 300f, 400f, 600f, 1000f, 0f};
        final SeekBar seek = new SeekBar(context);
        seek.setMax(distValues.length - 1);
        seek.setProgress(4); // 300m
        seek.setProgressTintList(ColorStateList.valueOf(TEAL));
        seek.setThumbTintList(ColorStateList.valueOf(TEAL));
        distLabel.setText("Max distance: " + fmtDist(distValues[seek.getProgress()]));
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                Settings.maxDistance = distValues[p];
                Settings.apply();
                distLabel.setText("Max distance: " + fmtDist(distValues[p]));
            }
            @Override public void onStartTrackingTouch(SeekBar s) {}
            @Override public void onStopTrackingTouch(SeekBar s) {}
        });
        LinearLayout.LayoutParams dlLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        dlLp.topMargin = dp(10);
        distLabel.setLayoutParams(dlLp);
        content.addView(distLabel);
        content.addView(seek);

    }

    // ---------- عناصر قابلة لإعادة الاستخدام ----------
    private interface BoolCb { void onChanged(boolean checked); }

    private void addSwitchRow(Context context, LinearLayout parent, String label,
                              boolean initial, final BoolCb cb) {
        LinearLayout col = new LinearLayout(context);
        col.setOrientation(LinearLayout.VERTICAL);

        LinearLayout row = new LinearLayout(context);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(0, dp(5), 0, dp(5));

        TextView tv = new TextView(context);
        tv.setText(label);
        tv.setTextColor(TEXT_WHITE);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f);
        tv.setLayoutParams(new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        row.addView(tv);

        ToggleView sw = new ToggleView(context, initial, cb);
        row.addView(sw);

        col.addView(row);
        col.addView(hDivider());
        parent.addView(col);
    }

    /**
     * سويتش مخصص بحجم دقيق مناسب (44x24dp) — مثل قوائم المود الاحترافية:
     * مسار دائري يتلوّن من رمادي إلى teal، ومقبض أبيض ينزلق بحركة ناعمة.
     */
    private class ToggleView extends View {
        private boolean checked;
        private float progress;
        private final BoolCb cb;
        private ValueAnimator anim;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

        ToggleView(Context context, boolean initial, BoolCb cb) {
            super(context);
            this.checked = initial;
            this.cb = cb;
            this.progress = initial ? 1f : 0f;
            setClickable(true);
        }

        @Override
        protected void onMeasure(int wSpec, int hSpec) {
            setMeasuredDimension(dp(40), dp(22));
        }

        private void setCheckedInternal(boolean v, boolean animate) {
            checked = v;
            if (anim != null) anim.cancel();
            if (animate) {
                anim = ValueAnimator.ofFloat(progress, v ? 1f : 0f);
                anim.setDuration(180);
                anim.setInterpolator(new DecelerateInterpolator());
                anim.addUpdateListener(a -> {
                    progress = (Float) a.getAnimatedValue();
                    invalidate();
                });
                anim.start();
            } else {
                progress = v ? 1f : 0f;
                invalidate();
            }
        }

        @Override
        public boolean onTouchEvent(MotionEvent ev) {
            int action = ev.getActionMasked();
            if (action == MotionEvent.ACTION_DOWN) {
                return true;
            }
            if (action == MotionEvent.ACTION_UP) {
                boolean now = !checked;
                setCheckedInternal(now, true);
                if (cb != null) cb.onChanged(now);
                performClick();
                return true;
            }
            return false;
        }

        @Override
        public boolean performClick() {
            super.performClick();
            return true;
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth(), h = getHeight();
            float radius = h / 2f;
            paint.setStyle(Paint.Style.FILL);
            paint.setShadowLayer(0, 0, 0, Color.TRANSPARENT);
            paint.setColor(lerpColor(TRACK_OFF, TEAL, progress));
            canvas.drawRoundRect(0, 0, w, h, radius, radius, paint);

            float pad = dp(2);
            float knobR = (h - 2 * pad) / 2f;
            float cx = pad + knobR + progress * (w - 2 * pad - 2 * knobR);
            paint.setColor(Color.WHITE);
            paint.setShadowLayer(dp(3), 0, dp(1), Color.argb(90, 0, 0, 0));
            canvas.drawCircle(cx, h / 2f, knobR, paint);
            paint.clearShadowLayer();
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(Math.max(1, dp(1)));
            paint.setColor(Color.argb(70, 0, 0, 0));
            canvas.drawCircle(cx, h / 2f, knobR, paint);
            paint.setStyle(Paint.Style.FILL);
        }
    }

    private static int lerpColor(int c1, int c2, float t) {
        int r = (int) (Color.red(c1) + t * (Color.red(c2) - Color.red(c1)));
        int g = (int) (Color.green(c1) + t * (Color.green(c2) - Color.green(c1)));
        int b = (int) (Color.blue(c1) + t * (Color.blue(c2) - Color.blue(c1)));
        int a = (int) (Color.alpha(c1) + t * (Color.alpha(c2) - Color.alpha(c1)));
        return Color.argb(a, r, g, b);
    }

    private GradientDrawable pill(int color) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.RECTANGLE);
        g.setCornerRadius(dp(50));
        g.setColor(color);
        return g;
    }

    private GradientDrawable circleTeal() {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(TEAL);
        g.setStroke(Math.max(1, dp(2)), Color.argb(170, 255, 255, 255));
        return g;
    }

    private GradientDrawable dotDrawable(int color) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(color);
        g.setSize(dp(9), dp(9));
        return g;
    }

    private GradientDrawable panelBg() {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.RECTANGLE);
        g.setCornerRadius(dp(12));
        g.setColor(PANEL_BG);
        g.setStroke(Math.max(1, dp(1)), TEAL);
        return g;
    }

    private View hDivider() {
        View v = new View(getContext());
        v.setBackgroundColor(DIVIDER);
        v.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(1)));
        return v;
    }

    private int dp(float v) {
        return (int) (v * density + 0.5f);
    }

    private String fmtDist(float d) {
        return d <= 0 ? "OFF" : ((int) d) + "m";
    }

    private void startLog() {
        if (!logRunning) {
            logRunning = true;
            handler.post(logUpdater);
        }
    }

    private void stopLog() {
        logRunning = false;
        handler.removeCallbacks(logUpdater);
    }
}
