# 추가(Phase 4, F3): 템플릿에서 초를 "1시간 25분"처럼 표시 (API·앱과 같은 규칙: blog.study.format_duration)
from django import template

from blog.study import format_duration

register = template.Library()


@register.filter
def duration(seconds):
    try:
        return format_duration(float(seconds))
    except (TypeError, ValueError):
        return '-'


# 추가(Phase 5): 홈 화면 표시용
@register.filter
def duration_min(minutes):
    """일일 목표(분)를 "5시간", "1시간 30분"으로."""
    try:
        return format_duration(float(minutes) * 60)
    except (TypeError, ValueError):
        return '-'


@register.filter
def clock(seconds):
    """영상 길이 표시 "01:02:03" (앱 TimeFormat.clock과 같은 형식)."""
    try:
        total = int(round(float(seconds)))
    except (TypeError, ValueError):
        return '--:--:--'
    return '{0:02d}:{1:02d}:{2:02d}'.format(total // 3600, total % 3600 // 60, total % 60)


@register.filter
def abs_num(value):
    try:
        return abs(value)
    except TypeError:
        return value


@register.filter
def ago(value):
    """수정(Phase 5): Django timesince는 서버 언어(영어)로 "10 hours, 46 minutes"를 출력 → "10시간 46분"."""
    from django.utils import timezone
    if not value:
        return '-'
    sec = max(0, int((timezone.now() - value).total_seconds()))
    if sec < 60:
        return '{0}초'.format(sec)
    if sec < 3600:
        return '{0}분'.format(sec // 60)
    if sec < 86400:
        return '{0}시간 {1}분'.format(sec // 3600, sec % 3600 // 60)
    return '{0}일'.format(sec // 86400)
