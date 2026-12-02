package com.example.photoviewer.study;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.util.AttributeSet;
import android.view.View;

import androidx.core.content.ContextCompat;

import org.json.JSONArray;

import java.util.ArrayList;
import java.util.List;

/**
 * 추가(Phase 2, F1): 상태 타임라인 막대 (Figma .timeline / .large-timeline).
 * 서버 timeline [[상태, 시작 초, 끝 초], ...]를 전체 시간 비율로 그린다. 차트 라이브러리 없이 Canvas로 그린다.
 */
public class TimelineView extends View {

    private static class Segment {
        final StudyState state;
        final double start;
        final double end;

        Segment(StudyState state, double start, double end) {
            this.state = state;
            this.start = start;
            this.end = end;
        }
    }

    private final List<Segment> segments = new ArrayList<>();
    private double total;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF rect = new RectF();
    private final Path clip = new Path();
    private int emptyColor = 0x22FFFFFF;

    public TimelineView(Context context, AttributeSet attrs) {
        super(context, attrs);
    }

    public void setEmptyColor(int color) {
        emptyColor = color;
        invalidate();
    }

    public void setTimeline(JSONArray timeline, double totalSec) {
        segments.clear();
        total = totalSec;
        if (timeline != null) {
            for (int i = 0; i < timeline.length(); i++) {
                JSONArray item = timeline.optJSONArray(i);
                if (item == null || item.length() < 3) continue;
                StudyState state = StudyState.from(item.optString(0));
                if (state != null) {
                    segments.add(new Segment(state, item.optDouble(1), item.optDouble(2)));
                }
            }
        }
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        float w = getWidth();
        float h = getHeight();
        float radius = h / 2f;
        clip.reset();
        rect.set(0, 0, w, h);
        clip.addRoundRect(rect, radius, radius, Path.Direction.CW);
        canvas.save();
        canvas.clipPath(clip);
        paint.setColor(emptyColor);
        canvas.drawRect(rect, paint);
        if (total > 0) {
            for (Segment seg : segments) {
                float left = (float) (seg.start / total * w);
                float right = (float) (seg.end / total * w);
                if (right - left < 1f) right = left + 1f;  // 아주 짧은 구간도 보이게
                paint.setColor(ContextCompat.getColor(getContext(), seg.state.barColor));
                canvas.drawRect(left, 0, right, h, paint);
            }
        }
        canvas.restore();
    }
}
