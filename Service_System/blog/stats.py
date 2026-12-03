"""추가(Phase 4, F3): 공부 패턴 통계.

- 대상: 로그인 사용자의 종료(DONE) 세션. 값은 모두 DB에 저장된 Edge 측정값(초)이며 예시·고정 값은 쓰지 않는다.
- 날짜 기준: 한국 시간(study.LOCAL_TZ). 세션은 시작 시각의 날짜에 속한다(자정을 넘긴 세션도 시작일로 집계).
- 시간대별 패턴만 세션 timeline의 공부 구간을 실제 시각으로 펼쳐 시간(0~23시)별로 나눠 더한다.
- Android와 웹은 이 모듈 하나의 결과를 그대로 보여 주므로 두 화면 값이 같다.
"""
import calendar
import datetime
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone

from .models import StudySession, UserSettings
from .study import LOCAL_TZ

PERIODS = ('day', 'week', 'month')
CALENDAR_DAYS = 84  # 공부 캘린더: 최근 12주


def tz():
    return ZoneInfo(LOCAL_TZ)


def today():
    return timezone.now().astimezone(tz()).date()


def period_range(period, anchor):
    """anchor 날짜가 속한 기간의 [시작일, 끝일] (주는 월요일 시작)."""
    if period == 'day':
        return anchor, anchor
    if period == 'week':
        start = anchor - datetime.timedelta(days=anchor.weekday())
        return start, start + datetime.timedelta(days=6)
    start = anchor.replace(day=1)
    return start, anchor.replace(day=calendar.monthrange(anchor.year, anchor.month)[1])


def previous_anchor(period, start):
    if period == 'day':
        return start - datetime.timedelta(days=1)
    if period == 'week':
        return start - datetime.timedelta(days=7)
    return (start - datetime.timedelta(days=1)).replace(day=1)


def _sessions(user, start, end):
    """시작일(한국 시간)이 [start, end]인 종료 세션."""
    begin = datetime.datetime.combine(start, datetime.time.min, tzinfo=tz())
    finish = datetime.datetime.combine(end + datetime.timedelta(days=1), datetime.time.min, tzinfo=tz())
    # started_at이 없는(Edge가 시작하기 전 끝난) 세션은 created_at 기준
    in_range = (Q(started_at__gte=begin, started_at__lt=finish)
                | Q(started_at__isnull=True, created_at__gte=begin, created_at__lt=finish))
    return list(StudySession.objects.filter(in_range, user=user, status=StudySession.DONE))


def _local_date(session):
    return (session.started_at or session.created_at).astimezone(tz()).date()


def _totals(sessions):
    keys = ('total_sec', 'study_sec', 'phone_sec', 'away_sec', 'unavailable_sec')
    totals = {k: round(sum(getattr(s, k) for s in sessions), 1) for k in keys}
    totals['phone_count'] = sum(s.phone_count for s in sessions)
    totals['away_count'] = sum(s.away_count for s in sessions)
    totals['session_count'] = len(sessions)
    totals['longest_study_sec'] = round(max([s.longest_study_sec for s in sessions] or [0]), 1)
    totals['study_ratio'] = round(totals['study_sec'] / totals['total_sec'] * 100, 1) if totals['total_sec'] else 0.0
    return totals


def _hourly(sessions):
    """세션 timeline의 STUDYING 구간을 실제 시각으로 펼쳐 0~23시별 순공부 초로 나눈다."""
    hours = [0.0] * 24
    for s in sessions:
        if not s.started_at:
            continue
        base = s.started_at.astimezone(tz())
        for state, start, end in s.timeline or []:
            if state != StudySession.STUDYING or end <= start:
                continue
            cursor = base + datetime.timedelta(seconds=start)
            stop = base + datetime.timedelta(seconds=end)
            while cursor < stop:
                next_hour = (cursor + datetime.timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
                piece_end = min(stop, next_hour)
                hours[cursor.hour] += (piece_end - cursor).total_seconds()
                cursor = piece_end
    return [round(h, 1) for h in hours]


def build_stats(user, period='week', anchor=None):
    if period not in PERIODS:
        raise ValueError('period는 day, week, month 중 하나여야 합니다.')
    now_date = today()
    anchor = anchor or now_date
    start, end = period_range(period, anchor)
    settings_obj = UserSettings.for_user(user)
    goal_sec = settings_obj.daily_goal_min * 60

    sessions = _sessions(user, start, end)
    totals = _totals(sessions)

    # 일평균: 지난 기간은 기간 전체 일수, 진행 중인 기간은 오늘까지의 일수로 나눈다 (미래 날짜 제외)
    counted_end = min(end, now_date) if start <= now_date else end
    day_count = max(1, (counted_end - start).days + 1)
    totals['daily_avg_study_sec'] = round(totals['study_sec'] / day_count, 1)
    totals['day_count'] = day_count

    # 날짜별
    by_date = {}
    for s in sessions:
        by_date.setdefault(_local_date(s), []).append(s)
    days = []
    cursor = start
    while cursor <= end:
        day_sessions = by_date.get(cursor, [])
        t = _totals(day_sessions)
        days.append({
            'date': cursor.isoformat(),
            'study_sec': t['study_sec'], 'total_sec': t['total_sec'],
            'excluded_sec': round(t['total_sec'] - t['study_sec'], 1),
            'phone_sec': t['phone_sec'], 'phone_count': t['phone_count'],
            'away_sec': t['away_sec'], 'unavailable_sec': t['unavailable_sec'],
            'study_ratio': t['study_ratio'], 'session_count': t['session_count'],
            'goal_rate': round(min(t['study_sec'] / goal_sec, 1.0) * 100, 1) if goal_sec else 0.0,
            'future': cursor > now_date,
        })
        cursor += datetime.timedelta(days=1)

    # 과목별
    subjects = {}
    for s in sessions:
        item = subjects.setdefault(s.subject, {'subject': s.subject, 'study_sec': 0.0, 'total_sec': 0.0, 'session_count': 0})
        item['study_sec'] += s.study_sec
        item['total_sec'] += s.total_sec
        item['session_count'] += 1
    by_subject = sorted(subjects.values(), key=lambda x: -x['study_sec'])
    for item in by_subject:
        item['study_sec'] = round(item['study_sec'], 1)
        item['total_sec'] = round(item['total_sec'], 1)
        item['share'] = round(item['study_sec'] / totals['study_sec'] * 100, 1) if totals['study_sec'] else 0.0

    # 이전 기간 대비
    prev_start, prev_end = period_range(period, previous_anchor(period, start))
    prev = _totals(_sessions(user, prev_start, prev_end))
    change = round(totals['study_sec'] - prev['study_sec'], 1)

    # 목표 달성률: 기간 중 오늘까지의 날짜 평균, 오늘 달성률
    counted_days = [d for d in days if not d['future']]
    goal = {
        'daily_goal_min': settings_obj.daily_goal_min,
        'avg_rate': round(sum(d['goal_rate'] for d in counted_days) / len(counted_days), 1) if counted_days else 0.0,
        'days_met': sum(1 for d in counted_days if d['goal_rate'] >= 100),
        'days_counted': len(counted_days),
    }
    today_study = sum(s.study_sec for s in _sessions(user, now_date, now_date))
    goal['today_study_sec'] = round(today_study, 1)
    goal['today_rate'] = round(min(today_study / goal_sec, 1.0) * 100, 1) if goal_sec else 0.0

    # 공부 캘린더 (기간 끝 또는 오늘 중 이른 날 기준 최근 12주)
    cal_end = min(end, now_date)
    cal_start = cal_end - datetime.timedelta(days=CALENDAR_DAYS - 1)
    cal_sessions = {}
    for s in _sessions(user, cal_start, cal_end):
        cal_sessions[_local_date(s)] = cal_sessions.get(_local_date(s), 0.0) + s.study_sec
    calendar_days = [{'date': (cal_start + datetime.timedelta(days=i)).isoformat(),
                      'study_sec': round(cal_sessions.get(cal_start + datetime.timedelta(days=i), 0.0), 1)}
                     for i in range(CALENDAR_DAYS)]

    return {
        'period': period,
        'start': start.isoformat(),
        'end': end.isoformat(),
        'empty': totals['session_count'] == 0,
        'totals': totals,
        'previous': {'start': prev_start.isoformat(), 'end': prev_end.isoformat(),
                     'study_sec': prev['study_sec'], 'study_ratio': prev['study_ratio'],
                     'change_sec': change,
                     'change_pct': round(change / prev['study_sec'] * 100, 1) if prev['study_sec'] else None},
        'days': days,
        'by_subject': by_subject,
        'hourly': _hourly(sessions),
        'goal': goal,
        'calendar': calendar_days,
    }
