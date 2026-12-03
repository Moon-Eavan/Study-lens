package com.example.photoviewer.study;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.util.AttributeSet;
import android.view.View;

/**
 * 추가(Phase 4, F3): 통계 차트 (차트 라이브러리 없이 Canvas로 그림, Figma Stats 색).
 * 값은 모두 /api_root/stats/ 응답을 그대로 넣는다.
 */
public final class StatsCharts {

    private StatsCharts() {
    }

    static final int BLUE = 0xFF557DDC;
    static final int ORANGE = 0xFFEFAE72;
    static final int GREEN = 0xFF2D9D68;
    static final int MUTED = 0xFF697386;
    static final int LINE = 0xFFE5E9EF;
    static final int[] SUBJECT_COLORS = {0xFF356AE6, 0xFF22365F, 0xFF58B6AD, 0xFFCBD2DD, 0xFFE9852D, 0xFF7B8493};

    /** 막대 차트. second가 있으면 위에 쌓는다 (순공부 + 제외 시간). */
    public static class BarView extends View {
        private double[] first = new double[0];
        private double[] second;
        private String[] labels = new String[0];
        private int firstColor = BLUE;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF rect = new RectF();

        public BarView(Context context, AttributeSet attrs) {
            super(context, attrs);
            paint.setTextSize(getResources().getDisplayMetrics().scaledDensity * 9);
        }

        public void setData(double[] first, double[] second, String[] labels, int firstColor) {
            this.first = first;
            this.second = second;
            this.labels = labels;
            this.firstColor = firstColor;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas canvas) {
            int n = first.length;
            if (n == 0) return;
            float labelH = paint.getTextSize() + 8;
            float h = getHeight() - labelH;
            float slot = getWidth() / (float) n;
            double max = 1;
            for (int i = 0; i < n; i++) {
                max = Math.max(max, first[i] + (second != null ? second[i] : 0));
            }
            paint.setColor(LINE);
            canvas.drawRect(0, h, getWidth(), h + 1, paint);
            float bar = Math.max(2, slot * 0.6f);
            for (int i = 0; i < n; i++) {
                float left = i * slot + (slot - bar) / 2;
                float firstH = (float) (first[i] / max * (h - 4));
                paint.setColor(firstColor);
                rect.set(left, h - firstH, left + bar, h);
                canvas.drawRoundRect(rect, 3, 3, paint);
                if (second != null && second[i] > 0) {
                    float secondH = (float) (second[i] / max * (h - 4));
                    paint.setColor(ORANGE);
                    rect.set(left, h - firstH - secondH, left + bar, h - firstH);
                    canvas.drawRect(rect, paint);
                }
                if (labels.length > i && labels[i] != null) {
                    paint.setColor(MUTED);
                    float tw = paint.measureText(labels[i]);
                    canvas.drawText(labels[i], i * slot + (slot - tw) / 2, getHeight() - 2, paint);
                }
            }
        }
    }

    /** 과목별 비율 도넛 */
    public static class DonutView extends View {
        private double[] shares = new double[0];
        private String center = "";
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF rect = new RectF();

        public DonutView(Context context, AttributeSet attrs) {
            super(context, attrs);
        }

        public void setData(double[] shares, String center) {
            this.shares = shares;
            this.center = center;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas canvas) {
            float size = Math.min(getWidth(), getHeight());
            float stroke = size * 0.18f;
            rect.set((getWidth() - size) / 2 + stroke / 2, stroke / 2, (getWidth() + size) / 2 - stroke / 2, size - stroke / 2);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(stroke);
            paint.setColor(0xFFEDF0F4);
            canvas.drawArc(rect, 0, 360, false, paint);
            float start = -90;
            for (int i = 0; i < shares.length; i++) {
                float sweep = (float) (shares[i] / 100.0 * 360);
                paint.setColor(SUBJECT_COLORS[i % SUBJECT_COLORS.length]);
                canvas.drawArc(rect, start, sweep, false, paint);
                start += sweep;
            }
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(0xFF172033);
            paint.setTextSize(size * 0.13f);
            paint.setFakeBoldText(true);
            float tw = paint.measureText(center);
            canvas.drawText(center, (getWidth() - tw) / 2, size / 2 + paint.getTextSize() / 3, paint);
        }
    }

    /** 순공부 비율 추이 (0~100%) — 기록 없는 날(-1)은 건너뛴다 */
    public static class LineView extends View {
        private double[] values = new double[0];
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path path = new Path();

        public LineView(Context context, AttributeSet attrs) {
            super(context, attrs);
        }

        public void setData(double[] values) {
            this.values = values;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas canvas) {
            int n = values.length;
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(LINE);
            for (int g = 0; g <= 4; g++) {
                float y = getHeight() * g / 4f;
                canvas.drawRect(0, y, getWidth(), y + 1, paint);
            }
            if (n == 0) return;
            float step = n > 1 ? getWidth() / (float) (n - 1) : 0;
            path.reset();
            boolean started = false;
            paint.setColor(GREEN);
            for (int i = 0; i < n; i++) {
                if (values[i] < 0) continue;
                float x = n > 1 ? i * step : getWidth() / 2f;
                float y = (float) (getHeight() - values[i] / 100.0 * (getHeight() - 8) - 4);
                if (!started) {
                    path.moveTo(x, y);
                    started = true;
                } else {
                    path.lineTo(x, y);
                }
                canvas.drawCircle(x, y, 6, paint);
            }
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(5);
            canvas.drawPath(path, paint);
        }
    }

    /** 공부 캘린더 (최근 84일, 0~4단계 색) */
    public static class HeatmapView extends View {
        private double[] values = new double[0];
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF rect = new RectF();
        private static final int[] LEVELS = {0xFFEAF0EC, 0xFFDCEEE3, 0xFFB9DEC7, 0xFF71BB90, 0xFF2D9D68};
        private static final int COLUMNS = 14;

        public HeatmapView(Context context, AttributeSet attrs) {
            super(context, attrs);
        }

        public void setData(double[] values) {
            this.values = values;
            requestLayout();
            invalidate();
        }

        @Override
        protected void onMeasure(int widthSpec, int heightSpec) {
            int w = MeasureSpec.getSize(widthSpec);
            int rows = (int) Math.ceil(Math.max(values.length, 1) / (double) COLUMNS);
            setMeasuredDimension(w, (int) (w / (float) COLUMNS * rows));
        }

        @Override
        protected void onDraw(Canvas canvas) {
            double max = 1;
            for (double v : values) max = Math.max(max, v);
            float cell = getWidth() / (float) COLUMNS;
            float gap = cell * 0.15f;
            for (int i = 0; i < values.length; i++) {
                int level = values[i] <= 0 ? 0 : Math.min(4, 1 + (int) (values[i] / max * 3.99));
                paint.setColor(LEVELS[level]);
                float x = (i % COLUMNS) * cell;
                float y = (i / COLUMNS) * cell;
                rect.set(x + gap / 2, y + gap / 2, x + cell - gap / 2, y + cell - gap / 2);
                canvas.drawRoundRect(rect, 4, 4, paint);
            }
        }
    }
}
