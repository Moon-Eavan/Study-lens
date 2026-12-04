"""추가(Phase 2, F1): 공부 세션 처리 (상태 전이, 종료 처리, 기록 게시).

시간 값은 Edge가 계산한 값을 그대로 저장한다. 서버가 시간을 직접 계산하는 경우는
Edge가 끊긴 상태에서 사용자가 종료했을 때 "마지막 Edge 보고 이후 ~ 종료"를 측정 불가로 더하는 것 하나뿐이다.
"""
import math
from datetime import timedelta

from django.core.files.base import ContentFile
from django.utils import timezone

from .models import Post, StudySession

# Edge가 1초마다 상태를 보내므로 15초 동안 보고가 없으면 연결이 끊긴 것으로 본다
EDGE_TIMEOUT_SEC = 15
# 날짜 필터·통계의 기준 시간대 (서버 TIME_ZONE은 UTC)
LOCAL_TZ = 'Asia/Seoul'
TOTAL_FIELDS = ('total_sec', 'study_sec', 'phone_sec', 'away_sec', 'unavailable_sec',
                'phone_count', 'away_count', 'longest_study_sec')


def edge_online(last_seen, now=None):
    if last_seen is None:
        return False
    return (now or timezone.now()) - last_seen <= timedelta(seconds=EDGE_TIMEOUT_SEC)


def format_duration(seconds):
    """3725 → '1시간 2분 5초' (0초 단위는 생략, 1분 미만이면 초만).

    수정(Phase 5, TS-07): 0.5초는 올림. Python round()는 짝수 쪽으로 반올림(448.5 → 448)해서
    Android Math.round()(448.5 → 449)와 1초 달랐다.
    """
    seconds = int(math.floor(seconds + 0.5))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    parts = []
    if hours:
        parts.append('{0}시간'.format(hours))
    if minutes:
        parts.append('{0}분'.format(minutes))
    if secs or not parts:
        parts.append('{0}초'.format(secs))
    return ' '.join(parts)


def summary_text(session):
    return ('순공부 {0} ({1}%) / 전체 {2}\n'
            '휴대폰 감지 {3} ({4}회) · 자리 비움 {5} ({6}회) · 측정 불가 {7}\n'
            '최장 연속 공부 {8}').format(
        format_duration(session.study_sec), session.study_ratio, format_duration(session.total_sec),
        format_duration(session.phone_sec), session.phone_count,
        format_duration(session.away_sec), session.away_count,
        format_duration(session.unavailable_sec), format_duration(session.longest_study_sec))


def apply_edge_report(session, data):
    """Edge의 live/finish 보고(검증된 dict)를 세션에 반영한다."""
    for field in TOTAL_FIELDS:
        if field in data:
            setattr(session, field, data[field])
    if 'timeline' in data:
        session.timeline = data['timeline']
    if 'state' in data:
        session.current_state = data['state']
    if data.get('started_at') and session.started_at is None:
        session.started_at = data['started_at']
    session.last_edge_update = timezone.now()


def publish_record(session, image_bytes=None):
    """세션당 기록 1건을 Image Blog 게시물로 만든다. 이미 있으면 새로 만들지 않는다(중복 게시 방지)."""
    if session.post_id:
        return session.post
    post = Post(author=session.user, title='[{0}] {1}'.format(session.subject, session.title),
                text=summary_text(session), published_date=timezone.now())
    if image_bytes:
        post.image.save('session_{0}.jpg'.format(session.uuid.hex[:12]), ContentFile(image_bytes), save=False)
    post.save()
    session.post = post
    return post


def finalize_without_edge(session, now=None):
    """Edge가 끊긴 상태에서 종료 요청이 오면 서버가 마무리한다.
    마지막 Edge 보고 이후 종료까지의 시간은 측정할 수 없었으므로 측정 불가(UNAVAILABLE)로 더한다."""
    now = now or timezone.now()
    if session.started_at is not None:
        real_total = max((now - session.started_at).total_seconds(), session.total_sec)
        gap = real_total - session.total_sec
        if gap > 0:
            session.timeline = list(session.timeline) + [[StudySession.UNAVAILABLE, session.total_sec, real_total]]
            session.unavailable_sec += gap
            session.total_sec = real_total
    session.current_state = ''
    session.status = StudySession.DONE
    session.ended_at = now
    publish_record(session)
    session.save()
