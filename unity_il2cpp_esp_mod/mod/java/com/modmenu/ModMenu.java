package com.modmenu;

import android.content.Context;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.CompoundButton;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;

/** قائمة المود: زر عائم MOD + لوحة تبديلات الإعدادات + لوج التشخيص */
public class ModMenu extends FrameLayout {
    private LinearLayout panel;
    private TextView logView;
    private TextView statusView;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean logRunning = false;

    private final Runnable logUpdater = new Runnable() {
        @Override
        public void run() {
            try {
                if (statusView != null) {
                    statusView.setText(ModLoader.isReady()
                            ? "READY - players: " + ModLoader.getPlayerCount()
                            : "LOADING il2cpp...");
                }
                if (logView != null) {
                    String log = ModLoader.getLog();
                    logView.setText(log == null || log.isEmpty() ? "(no log yet)" : log);
                }
            } catch (Throwable ignored) {
            }
            handler.postDelayed(this, 1000);
        }
    };

    public ModMenu(Context context) {
        super(context);
        setClickable(false);

        // --- زر MOD العائم ---
        Button modBtn = new Button(context);
        modBtn.setText("MOD");
        modBtn.setTextColor(Color.WHITE);
        modBtn.setTextSize(14f);
        GradientDrawable btnBg = new GradientDrawable();
        btnBg.setColor(Color.argb(200, 30, 30, 30));
        btnBg.setCornerRadius(40f);
        modBtn.setBackground(btnBg);
        FrameLayout.LayoutParams btnLp = new FrameLayout.LayoutParams(200, 150);
        btnLp.gravity = Gravity.TOP | Gravity.START;
        btnLp.setMargins(30, 150, 0, 0);
        addView(modBtn, btnLp);

        // --- اللوحة ---
        panel = new LinearLayout(context);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackgroundColor(Color.argb(235, 18, 18, 18));
        panel.setPadding(28, 20, 28, 20);
        FrameLayout.LayoutParams panelLp = new FrameLayout.LayoutParams(560, LayoutParams.WRAP_CONTENT);
        panelLp.gravity = Gravity.TOP | Gravity.START;
        panelLp.setMargins(24, 250, 0, 0);
        panel.setLayoutParams(panelLp);

        TextView title = new TextView(context);
        title.setText("ESP MOD MENU");
        title.setTextColor(Color.CYAN);
        title.setTextSize(20f);
        panel.addView(title);

        statusView = new TextView(context);
        statusView.setText("LOADING il2cpp...");
        statusView.setTextColor(Color.YELLOW);
        statusView.setTextSize(14f);
        panel.addView(statusView);

        addSwitch("Enabled", Settings.enabled, new CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(CompoundButton b, boolean c) { Settings.enabled = c; Settings.apply(); }
        });
        addSwitch("Box", Settings.showBox, checked -> { Settings.showBox = checked; Settings.apply(); });
        addSwitch("Player ID (name)", Settings.showName, checked -> { Settings.showName = checked; Settings.apply(); });
        addSwitch("Health bar", Settings.showHealth, checked -> { Settings.showHealth = checked; Settings.apply(); });
        addSwitch("Armor text", Settings.showArmor, checked -> { Settings.showArmor = checked; Settings.apply(); });
        addSwitch("Distance", Settings.showDistance, checked -> { Settings.showDistance = checked; Settings.apply(); });
        addSwitch("Snap lines", Settings.showLines, checked -> { Settings.showLines = checked; Settings.apply(); });
        addSwitch("Only players (hide NPC)", Settings.onlyPlayers, checked -> { Settings.onlyPlayers = checked; Settings.apply(); });
        addSwitch("Hide dead", Settings.hideDead, checked -> { Settings.hideDead = checked; Settings.apply(); });
        addSwitch("Show yourself", Settings.showSelf, checked -> { Settings.showSelf = checked; Settings.apply(); });

        // مسافة قصوى
        final TextView distLabel = new TextView(context);
        distLabel.setTextColor(Color.WHITE);
        distLabel.setTextSize(15f);
        panel.addView(distLabel);
        final float[] distValues = {50f, 100f, 150f, 200f, 300f, 400f, 600f, 1000f, 0f};
        final SeekBar seek = new SeekBar(context);
        seek.setMax(distValues.length - 1);
        seek.setProgress(4); // 300m
        distLabel.setText("Max distance: " + fmtDist(distValues[seek.getProgress()]));
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                Settings.maxDistance = distValues[p];
                Settings.apply();
                distLabel.setText("Max distance: " + fmtDist(distValues[p]));
            }
            public void onStartTrackingTouch(SeekBar s) {}
            public void onStopTrackingTouch(SeekBar s) {}
        });
        panel.addView(seek);

        // اللوج
        TextView logTitle = new TextView(context);
        logTitle.setText("LOG:");
        logTitle.setTextColor(Color.CYAN);
        logTitle.setTextSize(15f);
        panel.addView(logTitle);

        ScrollView scroll = new ScrollView(context);
        scroll.setLayoutParams(new LayoutParams(LayoutParams.MATCH_PARENT, 280));
        logView = new TextView(context);
        logView.setTextColor(Color.LTGRAY);
        logView.setTextSize(11f);
        scroll.addView(logView);
        panel.addView(scroll);

        panel.setVisibility(View.GONE);
        addView(panel);

        modBtn.setOnClickListener(new OnClickListener() {
            public void onClick(View v) {
                if (panel.getVisibility() == View.VISIBLE) {
                    panel.setVisibility(View.GONE);
                    stopLog();
                } else {
                    panel.setVisibility(View.VISIBLE);
                    startLog();
                }
            }
        });
    }

    private String fmtDist(float d) {
        return d <= 0 ? "OFF" : ((int) d) + "m";
    }

    private interface BoolCb { void onChanged(boolean checked); }

    private void addSwitch(String label, boolean initial, final CompoundButton.OnCheckedChangeListener l) {
        Switch sw = new Switch(getContext());
        sw.setText(label);
        sw.setTextColor(Color.WHITE);
        sw.setTextSize(16f);
        sw.setChecked(initial);
        sw.setOnCheckedChangeListener(l);
        panel.addView(sw);
    }

    // نسخة مختصرة للسويتشات الحديثة
    private void addSwitch(String label, boolean initial, final BoolCb cb) {
        Switch sw = new Switch(getContext());
        sw.setText(label);
        sw.setTextColor(Color.WHITE);
        sw.setTextSize(16f);
        sw.setChecked(initial);
        sw.setOnCheckedChangeListener(new CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(CompoundButton b, boolean c) { cb.onChanged(c); }
        });
        panel.addView(sw);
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
