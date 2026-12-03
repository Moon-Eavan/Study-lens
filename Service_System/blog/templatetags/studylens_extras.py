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
