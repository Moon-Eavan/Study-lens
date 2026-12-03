package com.example.photoviewer.study;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.widget.GridLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.R;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.Locale;

/**
 * 추가(Phase 4, F3): 공부 통계 — GET /api_root/stats/?period=day|week|month&date=YYYY-MM-DD.
 * 서버(blog/stats.py)가 계산한 값을 그대로 표시한다 (앱에서 다시 계산하지 않아 웹과 값이 같다).
 */
public class StatsActivity extends AppCompatActivity {

    private String period = "week";
    private String anchor;          // 기간 기준 날짜 (null = 오늘)
    private JSONObject data;
    private TextView tabDay, tabWeek, tabMonth;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_stats);
        BottomNav.attach(this, BottomNav.STATS);  // 수정(Phase 5): 뒤로 버튼 대신 하단 내비게이션 탭
        tabDay = findViewById(R.id.tabDay);
        tabWeek = findViewById(R.id.tabWeek);
        tabMonth = findViewById(R.id.tabMonth);
        tabDay.setOnClickListener(v -> selectPeriod("day"));
        tabWeek.setOnClickListener(v -> selectPeriod("week"));
        tabMonth.setOnClickListener(v -> selectPeriod("month"));
        findViewById(R.id.btnPrev).setOnClickListener(v -> move(-1));
        findViewById(R.id.btnNext).setOnClickListener(v -> move(1));
        selectPeriod("week");
    }

    private void selectPeriod(String p) {
        period = p;
        for (TextView tab : new TextView[]{tabDay, tabWeek, tabMonth}) {
            boolean active = tab == ("day".equals(p) ? tabDay : "week".equals(p) ? tabWeek : tabMonth);
            tab.setBackgroundResource(active ? R.drawable.sl_card : 0);
            tab.setTextColor(ContextCompat.getColor(this, active ? R.color.sl_ink : R.color.sl_muted));
            tab.setTypeface(null, active ? android.graphics.Typeface.BOLD : android.graphics.Typeface.NORMAL);
        }
        load();
    }

    /** 이전(-1)·다음(+1) 기간 */
    private void move(int direction) {
        if (data == null) return;
        Calendar c = Calendar.getInstance();
        String base = direction < 0 ? data.optString("start") : data.optString("end");
        c.set(Integer.parseInt(base.substring(0, 4)), Integer.parseInt(base.substring(5, 7)) - 1,
                Integer.parseInt(base.substring(8, 10)));
        c.add(Calendar.DAY_OF_MONTH, direction);
        Calendar today = Calendar.getInstance();
        if (direction > 0 && c.after(today)) return;  // 미래 기간은 보지 않는다
        anchor = String.format(Locale.US, "%04d-%02d-%02d", c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1,
                c.get(Calendar.DAY_OF_MONTH));
        load();
    }

    private void load() {
        String path = "/api_root/stats/?period=" + period + (anchor != null ? "&date=" + anchor : "");
        StudyApi.call("GET", path, null, result -> {
            if (!result.ok()) {
                ((TextView) findViewById(R.id.textEmpty)).setText("통계를 불러오지 못했어요. HTTP " + result.code);
                findViewById(R.id.textEmpty).setVisibility(View.VISIBLE);
                return;
            }
            try {
                data = new JSONObject(result.body);
                render();
            } catch (JSONException ignored) {
            }
        });
    }

    private void render() throws JSONException {
        String start = data.getString("start");
        String end = data.getString("end");
        ((TextView) findViewById(R.id.textRange)).setText(start.equals(end) ? pretty(start) : pretty(start) + " – " + pretty(end));
        findViewById(R.id.textEmpty).setVisibility(data.optBoolean("empty") ? View.VISIBLE : View.GONE);

        JSONObject t = data.getJSONObject("totals");
        JSONObject prev = data.getJSONObject("previous");
        JSONObject goal = data.getJSONObject("goal");
        GridLayout grid = findViewById(R.id.gridCards);
        grid.removeAllViews();
        String change = prev.isNull("change_pct") ? "이전 기간 기록 없음"
                : "이전 " + periodName() + " 대비 " + (prev.optDouble("change_pct") >= 0 ? "+" : "") + prev.optDouble("change_pct") + "%";
        addCard(grid, "누적 순공부 시간", TimeFormat.korean(t.optDouble("study_sec")), change,
                prev.optDouble("change_sec") >= 0 ? R.color.sl_green : R.color.sl_red, R.color.sl_ink);
        addCard(grid, "일평균 순공부", TimeFormat.korean(t.optDouble("daily_avg_study_sec")), t.optInt("day_count") + "일 기준",
                R.color.sl_muted, R.color.sl_ink);
        addCard(grid, "순공부 시간 비율", t.optDouble("study_ratio") + "%", "전체 " + TimeFormat.korean(t.optDouble("total_sec")),
                R.color.sl_muted, R.color.sl_green);
        addCard(grid, "최장 연속 공부", TimeFormat.korean(t.optDouble("longest_study_sec")), t.optInt("session_count") + "회 공부",
                R.color.sl_muted, R.color.sl_ink);
        addCard(grid, "휴대폰 감지", TimeFormat.korean(t.optDouble("phone_sec")), "총 " + t.optInt("phone_count") + "회 감지",
                R.color.sl_muted, R.color.sl_orange);
        addCard(grid, "자리 비움", TimeFormat.korean(t.optDouble("away_sec")), "총 " + t.optInt("away_count") + "회 감지",
                R.color.sl_muted, R.color.sl_ink);
        addCard(grid, "측정 불가", TimeFormat.korean(t.optDouble("unavailable_sec")), "Edge·웹캠 장애 시간",
                R.color.sl_muted, R.color.sl_red);
        addCard(grid, "일일 목표 달성률", goal.optDouble("avg_rate") + "%",
                "목표 " + TimeFormat.korean(goal.optInt("daily_goal_min") * 60) + " · 달성 " + goal.optInt("days_met") + "/" + goal.optInt("days_counted") + "일",
                R.color.sl_muted, R.color.sl_blue);

        JSONArray days = data.getJSONArray("days");
        int n = days.length();
        double[] study = new double[n], excluded = new double[n], phone = new double[n], ratio = new double[n];
        String[] labels = new String[n];
        for (int i = 0; i < n; i++) {
            JSONObject d = days.getJSONObject(i);
            study[i] = d.optDouble("study_sec");
            excluded[i] = d.optDouble("excluded_sec");
            phone[i] = d.optDouble("phone_sec");
            ratio[i] = d.optInt("session_count") > 0 ? d.optDouble("study_ratio") : -1;  // 기록 없는 날은 선에서 제외
            String date = d.getString("date");
            labels[i] = n > 10 ? ((i % 5 == 0) ? date.substring(8) : null) : date.substring(5).replace('-', '/');
        }
        ((StatsCharts.BarView) findViewById(R.id.chartDays)).setData(study, excluded, labels, StatsCharts.BLUE);
        ((StatsCharts.BarView) findViewById(R.id.chartPhone)).setData(phone, null, labels, 0xFFF0A361);
        ((StatsCharts.LineView) findViewById(R.id.chartRatio)).setData(ratio);

        JSONArray subjects = data.getJSONArray("by_subject");
        double[] shares = new double[subjects.length()];
        LinearLayout list = findViewById(R.id.layoutSubjects);
        list.removeAllViews();
        for (int i = 0; i < subjects.length(); i++) {
            JSONObject s = subjects.getJSONObject(i);
            shares[i] = s.optDouble("share");
            TextView row = new TextView(this);
            row.setText("■ " + s.getString("subject") + "   " + TimeFormat.korean(s.optDouble("study_sec")) + " · " + s.optDouble("share") + "%");
            row.setTextColor(StatsCharts.SUBJECT_COLORS[i % StatsCharts.SUBJECT_COLORS.length]);
            row.setTextSize(12);
            row.setPadding(0, 6, 0, 6);
            list.addView(row);
        }
        if (subjects.length() == 0) {
            TextView none = new TextView(this);
            none.setText("기록 없음");
            none.setTextColor(ContextCompat.getColor(this, R.color.sl_muted));
            list.addView(none);
        }
        ((StatsCharts.DonutView) findViewById(R.id.chartDonut)).setData(shares,
                String.format(Locale.KOREA, "%.1f시간", t.optDouble("study_sec") / 3600.0));

        JSONArray hourly = data.getJSONArray("hourly");
        double[] hours = new double[24];
        String[] hourLabels = new String[24];
        int peak = -1;
        for (int h = 0; h < 24; h++) {
            hours[h] = hourly.optDouble(h);
            hourLabels[h] = h % 3 == 0 ? String.valueOf(h) : null;
            if (hours[h] > 0 && (peak < 0 || hours[h] > hours[peak])) peak = h;
        }
        ((StatsCharts.BarView) findViewById(R.id.chartHours)).setData(hours, null, hourLabels, StatsCharts.BLUE);
        ((TextView) findViewById(R.id.textPeakHour)).setText(peak < 0 ? "기록이 없어요"
                : peak + "시대에 가장 많이 공부했어요 (" + TimeFormat.korean(hours[peak]) + ")");

        JSONArray cal = data.getJSONArray("calendar");
        double[] calValues = new double[cal.length()];
        for (int i = 0; i < cal.length(); i++) calValues[i] = cal.getJSONObject(i).optDouble("study_sec");
        ((StatsCharts.HeatmapView) findViewById(R.id.chartCalendar)).setData(calValues);
    }

    private void addCard(GridLayout grid, String label, String value, String sub, int subColor, int valueColor) {
        View card = LayoutInflater.from(this).inflate(R.layout.item_stat_card, grid, false);
        ((TextView) card.findViewById(R.id.textLabel)).setText(label);
        TextView v = card.findViewById(R.id.textValue);
        v.setText(value);
        v.setTextColor(ContextCompat.getColor(this, valueColor));
        TextView s = card.findViewById(R.id.textSub);
        s.setText(sub);
        s.setTextColor(ContextCompat.getColor(this, subColor));
        GridLayout.LayoutParams lp = new GridLayout.LayoutParams(GridLayout.spec(GridLayout.UNDEFINED),
                GridLayout.spec(GridLayout.UNDEFINED, 1f));
        lp.width = 0;
        int m = (int) (4 * getResources().getDisplayMetrics().density);
        lp.setMargins(m, m, m, m);
        grid.addView(card, lp);
    }

    private String periodName() {
        return "day".equals(period) ? "일" : "week".equals(period) ? "주" : "달";
    }

    private static String pretty(String iso) {
        return Integer.parseInt(iso.substring(5, 7)) + "월 " + Integer.parseInt(iso.substring(8, 10)) + "일";
    }
}
