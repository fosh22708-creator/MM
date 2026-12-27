package com.modmenu;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.CompoundButton;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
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
    private static final int PANEL_BG = Color.argb(228, 7, 13, 13);
    private static final int DIVIDER = Color.argb(120, 20, 184, 166);
    private static final int TEXT_WHITE = Color.rgb(240, 248, 247);
    private static final int TEXT_DIM = Color.rgb(170, 190, 188);
    private static final int AMBER = Color.rgb(245, 158, 11);
    private static final int TRACK_OFF = Color.argb(140, 110, 125, 125);

    private FrameLayout panelWrap;
    private TextView logView;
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
            String log = null;
            try {
                ready = ModLoader.isReady();
                if (ready) players = ModLoader.getPlayerCount();
                log = ModLoader.getLog();
            } catch (Throwable ignored) {
            }
            if (statusView != null) {
                statusView.setText(ready ? "READY - players: " + players : "LOADING native...");
                statusView.setTextColor(ready ? TEAL : AMBER);
            }
            if (statusDot != null) statusDot.setBackground(dotDrawable(ready ? TEAL : AMBER));
            if (logView != null) {
                logView.setText(log == null || log.isEmpty() ? "(no log yet)" : log);
            }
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

        modBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                if (panelWrap.getVisibility() == View.VISIBLE) {
                    panelWrap.setVisibility(View.GONE);
                    stopLog();
                } else {
                    panelWrap.setVisibility(View.VISIBLE);
                    startLog();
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
        int panelW = Math.min(dp(640), (int) (dm.widthPixels * 0.92f));
        int panelH = Math.min(dp(330), (int) (dm.heightPixels * 0.78f));

        LinearLayout panel = new LinearLayout(context);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackground(panelBg());
        panel.setElevation(dp(10));
        FrameLayout.LayoutParams panelLp = new FrameLayout.LayoutParams(panelW, panelH);
        panelLp.gravity = Gravity.CENTER;
        panel.setLayoutParams(panelLp);

        // شريط العنوان
        TextView title = new TextView(context);
        title.setText("OneState ESP  |  v9");
        title.setTextColor(TEXT_WHITE);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setGravity(Gravity.CENTER);
        title.setPadding(0, dp(11), 0, dp(9));
        panel.addView(title, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        panel.addView(hDivider());

        // الجسم: تبويبات يسار + محتوى يمين
        LinearLayout body = new LinearLayout(context);
        body.setOrientation(LinearLayout.HORIZONTAL);
        body.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // الشريط الجانبي: تبويب ESP الوحيد (مختار دائماً)
        LinearLayout sidebar = new LinearLayout(context);
        sidebar.setOrientation(LinearLayout.VERTICAL);
        sidebar.setGravity(Gravity.CENTER_HORIZONTAL);
        sidebar.setPadding(dp(12), dp(14), dp(12), dp(14));
        sidebar.setLayoutParams(new LinearLayout.LayoutParams(dp(132), ViewGroup.LayoutParams.MATCH_PARENT));

        TextView espTab = new TextView(context);
        espTab.setText("ESP");
        espTab.setTextColor(TEAL_DARK_TEXT);
        espTab.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f);
        espTab.setTypeface(Typeface.DEFAULT_BOLD);
        espTab.setGravity(Gravity.CENTER);
        espTab.setBackground(pill(TEAL));
        espTab.setPadding(dp(22), dp(8), dp(22), dp(8));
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

        // زر الإغلاق ✕ (أعلى اليمين، خارج زاوية اللوحة مثل الصورة المرجعية)
        TextView closeBtn = new TextView(context);
        closeBtn.setText("✕");
        closeBtn.setTextColor(Color.WHITE);
        closeBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 24f);
        closeBtn.setTypeface(Typeface.DEFAULT_BOLD);
        closeBtn.setGravity(Gravity.CENTER);
        closeBtn.setShadowLayer(dp(6), 0, dp(1), Color.BLACK);
        closeBtn.setPadding(dp(8), dp(4), dp(8), dp(4));
        FrameLayout.LayoutParams closeLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        closeLp.gravity = Gravity.TOP | Gravity.END;
        closeLp.setMargins(0, -dp(18), -dp(4), 0);
        closeBtn.setLayoutParams(closeLp);
        closeBtn.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View v) {
                panelWrap.setVisibility(View.GONE);
                stopLog();
            }
        });
        wrap.addView(closeBtn);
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
        addSwitchRow(context, content, "Player ID (name)", Settings.showName, c -> { Settings.showName = c; Settings.apply(); });
        addSwitchRow(context, content, "Health bar", Settings.showHealth, c -> { Settings.showHealth = c; Settings.apply(); });
        addSwitchRow(context, content, "Armor text", Settings.showArmor, c -> { Settings.showArmor = c; Settings.apply(); });
        addSwitchRow(context, content, "Distance", Settings.showDistance, c -> { Settings.showDistance = c; Settings.apply(); });
        addSwitchRow(context, content, "Snap lines", Settings.showLines, c -> { Settings.showLines = c; Settings.apply(); });
        addSwitchRow(context, content, "Only players (hide NPC)", Settings.onlyPlayers, c -> { Settings.onlyPlayers = c; Settings.apply(); });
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

        // قسم اللوج
        View logDiv = hDivider();
        LinearLayout.LayoutParams ldLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(1));
        ldLp.topMargin = dp(12);
        logDiv.setLayoutParams(ldLp);
        content.addView(logDiv);

        TextView logTitle = new TextView(context);
        logTitle.setText("LOG");
        logTitle.setTextColor(TEAL);
        logTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f);
        logTitle.setTypeface(Typeface.DEFAULT_BOLD);
        logTitle.setLetterSpacing(0.15f);
        LinearLayout.LayoutParams ltLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        ltLp.topMargin = dp(10);
        logTitle.setLayoutParams(ltLp);
        content.addView(logTitle);

        ScrollView logScroll = new ScrollView(context);
        LinearLayout.LayoutParams lsLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(84));
        lsLp.topMargin = dp(6);
        logScroll.setLayoutParams(lsLp);
        logView = new TextView(context);
        logView.setTextColor(TEXT_DIM);
        logView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f);
        logView.setTypeface(Typeface.MONOSPACE);
        logView.setText("(no log yet)");
        logScroll.addView(logView);
        content.addView(logScroll);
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
        row.setPadding(0, dp(7), 0, dp(7));

        TextView tv = new TextView(context);
        tv.setText(label);
        tv.setTextColor(TEXT_WHITE);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f);
        tv.setLayoutParams(new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        row.addView(tv);

        Switch sw = makeSwitch(context, initial, cb);
        row.addView(sw);

        col.addView(row);
        col.addView(hDivider());
        parent.addView(col);
    }

    private Switch makeSwitch(Context context, boolean initial, final BoolCb cb) {
        Switch sw = new Switch(context);
        sw.setShowText(false);
        StateListDrawable track = new StateListDrawable();
        track.addState(new int[]{android.R.attr.state_checked}, pillDrawable(TEAL));
        track.addState(new int[]{}, pillDrawable(TRACK_OFF));
        sw.setTrackDrawable(track);

        GradientDrawable thumb = new GradientDrawable();
        thumb.setShape(GradientDrawable.OVAL);
        thumb.setColor(Color.WHITE);
        thumb.setStroke(Math.max(1, dp(1)), Color.argb(90, 0, 0, 0));
        thumb.setSize(dp(26), dp(26));
        sw.setThumbDrawable(thumb);

        sw.setMinWidth(dp(52));
        sw.setMinHeight(dp(32));
        sw.setPadding(0, 0, 0, 0);
        sw.setBackground(null);
        sw.setChecked(initial);
        sw.setOnCheckedChangeListener(new CompoundButton.OnCheckedChangeListener() {
            @Override
            public void onCheckedChanged(CompoundButton b, boolean c) { cb.onChanged(c); }
        });
        return sw;
    }

    private GradientDrawable pillDrawable(int color) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.RECTANGLE);
        g.setCornerRadius(dp(30));
        g.setColor(color);
        g.setSize(dp(52), dp(32));
        return g;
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
        g.setCornerRadius(dp(16));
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
