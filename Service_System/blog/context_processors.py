"""추가(Phase 5): 웹 사이드바의 저장 공간 카드.

Figma 프로토타입의 고정값("6.8 GB / 10 GB") 대신 로그인 사용자의 업로드 완료 영상 크기 합계와
서버 보관 상한(VIDEO_STORAGE_LIMIT_MB)을 보여 준다. 앱 설정 화면과 같은 계산(UserSettingsSerializer).
"""
from django.conf import settings

from .models import StudySession


def sidebar_storage(request):
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {}
    sizes = list(StudySession.objects.filter(user=user, upload_status=StudySession.UPLOAD_DONE)
                 .values_list('video_size', flat=True))
    used = sum(sizes)
    limit = int(settings.VIDEO_STORAGE_LIMIT_MB * 1024 * 1024)
    return {'storage': {
        'used_mb': used / 1048576, 'limit_mb': limit / 1048576, 'count': len(sizes),
        'pct': min(100.0, used / limit * 100) if limit else 0.0,
    }}
