"""추가(Phase 3, F2): 세션 전체 영상 — 조각 업로드, 구간(Range) 재생, 보관 용량 정책.

- 영상은 공개 정적 경로(/media/)가 아니라 settings.PRIVATE_MEDIA_ROOT에 저장한다.
  PythonAnywhere 정적 서버는 Range를 지원하지 않고(T15-03) 인증 없이 열리므로, 재생은 range_response()로만 한다.
- Edge는 영상을 1MB씩 보낸다. 서버는 받은 크기(offset)를 기억해 끊겨도 이어서 받는다.
"""
import os
import re
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.utils import timezone

from .models import StudySession

CHUNK_MAX_BYTES = 2 * 1024 * 1024        # 조각 1개 최대 크기
RANGE_MAX_BYTES = 2 * 1024 * 1024        # 끝이 열린 Range 요청("bytes=N-")에 한 번에 보낼 최대 크기
RANGE_RE = re.compile(r'^bytes=(\d*)-(\d*)$')


def private_root():
    return Path(settings.PRIVATE_MEDIA_ROOT)


def upload_tmp_path(session):
    return private_root() / 'uploads' / '{0}.part'.format(session.uuid.hex)


def video_abs_path(session):
    return private_root() / session.video_path if session.video_path else None


def received_bytes(session):
    path = upload_tmp_path(session)
    return path.stat().st_size if path.exists() else 0


def init_upload(session, size, now=None):
    """업로드 시작(또는 재개). 이미 받은 크기를 돌려준다."""
    if session.upload_status == StudySession.UPLOAD_DONE:
        return session.video_size
    path = upload_tmp_path(session)
    path.parent.mkdir(parents=True, exist_ok=True)
    if session.upload_size and session.upload_size != size and path.exists():
        path.unlink()  # 영상이 바뀌었으면(Edge 재인코딩) 처음부터 다시 받는다
    session.upload_status = StudySession.UPLOAD_UPLOADING
    session.upload_size = size
    session.upload_received = received_bytes(session)
    session.upload_updated_at = now or timezone.now()
    session.save()
    return session.upload_received


def append_chunk(session, offset, data):
    """offset이 서버가 받은 크기와 같을 때만 이어 붙인다. (성공 여부, 받은 크기)"""
    current = received_bytes(session)
    if offset != current or current + len(data) > session.upload_size:
        return False, current
    with open(upload_tmp_path(session), 'ab') as f:
        f.write(data)
    session.upload_received = current + len(data)
    session.upload_updated_at = timezone.now()
    session.save(update_fields=['upload_received', 'upload_updated_at'])
    return True, session.upload_received


def complete_upload(session, duration_sec):
    """받은 크기가 전체와 같으면 영상 파일로 옮기고 DONE. (성공 여부, 메시지)"""
    if session.upload_status == StudySession.UPLOAD_DONE:
        return True, 'already done'
    tmp = upload_tmp_path(session)
    current = received_bytes(session)
    if current != session.upload_size or current == 0:
        return False, '받은 크기 {0} / 전체 {1}'.format(current, session.upload_size)
    rel = Path('videos') / '{0:%Y/%m/%d}'.format(timezone.localtime()) / 'session_{0}.mp4'.format(session.uuid.hex)
    dest = private_root() / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.replace(tmp, dest)
    session.video_path = str(rel)
    session.video_size = current
    session.video_duration_sec = duration_sec
    session.upload_status = StudySession.UPLOAD_DONE
    session.upload_received = current
    session.upload_updated_at = timezone.now()
    session.save()
    enforce_video_storage_limit()
    return True, 'done'


def delete_video_files(session):
    for path in (video_abs_path(session), upload_tmp_path(session)):
        if path is not None and path.exists():
            path.unlink()


def enforce_video_storage_limit():
    """영상 총용량이 상한을 넘으면 오래된 세션 영상부터 파일만 지우고 EXPIRED로 표시한다."""
    limit = settings.VIDEO_STORAGE_LIMIT_MB * 1024 * 1024
    sessions = list(StudySession.objects.filter(upload_status=StudySession.UPLOAD_DONE).order_by('created_at'))
    total = sum(s.video_size for s in sessions)
    expired = []
    for session in sessions:
        if total <= limit:
            break
        delete_video_files(session)
        total -= session.video_size
        session.upload_status = StudySession.UPLOAD_EXPIRED
        session.video_path = ''
        session.save(update_fields=['upload_status', 'video_path'])
        expired.append(session.pk)
    return expired


def range_response(request, path, content_type='video/mp4'):
    """HTTP Range 요청을 처리해 206 Partial Content로 일부만 보낸다 (재생 위치 이동·배속 재생용)."""
    size = path.stat().st_size
    header = request.META.get('HTTP_RANGE', '').strip()
    match = RANGE_RE.match(header) if header else None
    if not match or (not match.group(1) and not match.group(2)):
        response = FileResponse(open(path, 'rb'), content_type=content_type)
        response['Accept-Ranges'] = 'bytes'
        response['Content-Length'] = str(size)
        return response
    start_text, end_text = match.groups()
    if start_text:
        start = int(start_text)
        end = int(end_text) if end_text else min(start + RANGE_MAX_BYTES, size) - 1
    else:  # "bytes=-500" : 끝에서 500바이트
        start = max(0, size - int(end_text))
        end = size - 1
    end = min(end, size - 1)
    if start >= size or start > end:
        response = HttpResponse(status=416)
        response['Content-Range'] = 'bytes */{0}'.format(size)
        return response
    with open(path, 'rb') as f:
        f.seek(start)
        data = f.read(end - start + 1)
    response = HttpResponse(data, status=206, content_type=content_type)
    response['Content-Range'] = 'bytes {0}-{1}/{2}'.format(start, end, size)
    response['Accept-Ranges'] = 'bytes'
    response['Content-Length'] = str(len(data))
    return response
