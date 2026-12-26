package com.modmenu;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.view.View;

/**
 * طبقة رسم الـ ESP فوق اللعبة.
 * البيانات من native: x1|y1|x2|y2|hp|armor|digitalId|dist|flags
 * flags: 1=أنت 2=NPC 4=ميت
 */
public class ESPView extends View {
    private final Paint boxPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);

    public ESPView(Context context) {
        super(context);
        setClickable(false);
        setFocusable(false);
        boxPaint.setStyle(Paint.Style.STROKE);
        boxPaint.setStrokeWidth(2.5f);
        textPaint.setTextSize(34f);
        textPaint.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
        textPaint.setShadowLayer(4f, 2f, 2f, Color.BLACK);
        linePaint.setStrokeWidth(2f);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);

        boolean ready = false;
        try { ready = ModLoader.isReady(); } catch (Throwable ignored) { }

        if (Settings.enabled && ready) {
            String data = "";
            try {
                data = ModLoader.getEspData(getWidth(), getHeight());
            } catch (Throwable ignored) {
            }
            if (data != null && !data.isEmpty()) {
                String[] rows = data.split("\n");
                for (String row : rows) {
                    try {
                        drawPlayer(canvas, row);
                    } catch (Throwable ignored) {
                    }
                }
            }
            postInvalidateDelayed(16);
        } else {
            // المود مو جاهز/مطفّي: فحص خفيف كل ربع ثانية (بدون ضغط على اللعبة وقت التحميل)
            postInvalidateDelayed(250);
        }
    }

    private void drawPlayer(Canvas canvas, String row) {
        String[] p = row.split("\\|");
        if (p.length < 9) return;
        float x1 = Float.parseFloat(p[0]);
        float y1 = Float.parseFloat(p[1]);
        float x2 = Float.parseFloat(p[2]);
        float y2 = Float.parseFloat(p[3]);
        int hp = Integer.parseInt(p[4]);
        int armor = Integer.parseInt(p[5]);
        long digitalId = Long.parseLong(p[6]);
        float dist = Float.parseFloat(p[7]);
        int flags = Integer.parseInt(p[8]);

        boolean isNpc = (flags & 2) != 0;
        boolean isDead = (flags & 4) != 0;
        boolean isLocal = (flags & 1) != 0;

        int color;
        if (isLocal) color = Color.CYAN;
        else if (isDead) color = Color.DKGRAY;
        else if (isNpc) color = Color.LTGRAY;
        else color = Color.RED;

        if (Settings.showLines) {
            linePaint.setColor(color);
            linePaint.setAlpha(140);
            canvas.drawLine(getWidth() / 2f, 0, (x1 + x2) / 2f, y1, linePaint);
        }

        if (Settings.showBox) {
            boxPaint.setColor(Color.BLACK);
            boxPaint.setStrokeWidth(5f);
            canvas.drawRect(x1, y1, x2, y2, boxPaint);
            boxPaint.setColor(color);
            boxPaint.setStrokeWidth(2.5f);
            canvas.drawRect(x1, y1, x2, y2, boxPaint);
        }

        float textX = (x1 + x2) / 2f;

        // الاسم / الآيدي فوق الصندوق
        if (Settings.showName) {
            String label;
            if (isLocal) label = "YOU";
            else if (isNpc) label = "NPC";
            else if (digitalId > 0) label = "ID:" + digitalId;
            else label = "PLAYER";
            textPaint.setColor(color);
            textPaint.setTextAlign(Paint.Align.CENTER);
            canvas.drawText(label, textX, y1 - 10f, textPaint);
        }

        // شريط الدم على اليسار
        if (Settings.showHealth && hp >= 0 && Settings.maxHealth > 0) {
            float h = y2 - y1;
            float frac = Math.max(0f, Math.min(1f, hp / (float) Settings.maxHealth));
            float barW = 8f;
            float bx = x1 - barW - 6f;
            fillPaint.setColor(Color.argb(160, 0, 0, 0));
            fillPaint.setStyle(Paint.Style.FILL);
            canvas.drawRect(bx, y1, bx + barW, y2, fillPaint);
            int hc;
            if (frac > 0.5f) hc = Color.GREEN;
            else if (frac > 0.25f) hc = Color.YELLOW;
            else hc = Color.RED;
            fillPaint.setColor(hc);
            canvas.drawRect(bx, y2 - h * frac, bx + barW, y2, fillPaint);
            textPaint.setColor(hc);
            textPaint.setTextAlign(Paint.Align.RIGHT);
            textPaint.setTextSize(28f);
            canvas.drawText(String.valueOf(hp), bx - 4f, y1 + 28f, textPaint);
            textPaint.setTextSize(34f);
        }

        // الدرع + المسافة تحت الصندوق
        String below = "";
        if (Settings.showArmor && armor > 0) below += "ARMOR " + armor + "  ";
        if (Settings.showDistance) below += ((int) dist) + "m";
        if (!below.trim().isEmpty()) {
            textPaint.setColor(Color.WHITE);
            textPaint.setTextAlign(Paint.Align.CENTER);
            textPaint.setTextSize(28f);
            canvas.drawText(below.trim(), textX, y2 + 34f, textPaint);
            textPaint.setTextSize(34f);
        }
    }
}
