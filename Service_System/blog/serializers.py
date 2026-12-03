from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import serializers

from .models import MonitorConfig, Post, StudySession, UserSettings


class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        # 수정(Phase 1): 단건 조회·삭제에 쓸 수 있도록 id를 응답에 포함
        fields = ['id', 'author', 'title', 'text', 'created_date', 'published_date', 'image', 'clip', 'clip_expired']
        # author는 클라이언트가 직접 지정하지 않는다 (BlogImages.perform_create에서 로그인 사용자로 지정).
        # clip_expired는 보관 정책(clip_storage)만 바꾼다
        read_only_fields = ['author', 'clip_expired']


class ImageSerializer(serializers.ModelSerializer):
    """추가(Phase 1, 2-4): 이미지 목록·획득 API 응답. file은 토큰 인증으로 이미지 바이트를 받는 주소."""

    file = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ['id', 'title', 'text', 'created_date', 'published_date', 'image', 'file']

    def get_file(self, obj):
        request = self.context.get('request')
        path = reverse('images-file', args=[obj.pk])
        return request.build_absolute_uri(path) if request else path


# Edge가 5초마다 heartbeat를 보내므로 15초(3회 누락) 안에 기록이 있으면 온라인으로 본다
EDGE_ONLINE_SECONDS = 15


def validate_class_list(value):
    if not isinstance(value, list) or not all(isinstance(c, str) for c in value):
        raise serializers.ValidationError('클래스명(문자열) 리스트여야 합니다.')
    return value


class MonitorConfigSerializer(serializers.ModelSerializer):
    # 온라인 판정은 서버 시각 기준으로 계산한다 (휴대폰과 서버 시계 차이 영향 없음)
    edge_online = serializers.SerializerMethodField()
    edge_seen_sec = serializers.SerializerMethodField()

    class Meta:
        model = MonitorConfig
        fields = ['enabled', 'target_classes', 'conf_threshold', 'cooldown_sec',
                  'available_classes', 'edge_last_seen', 'edge_online', 'edge_seen_sec']
        read_only_fields = ['available_classes', 'edge_last_seen']

    def get_edge_online(self, obj):
        if obj.edge_last_seen is None:
            return False
        return timezone.now() - obj.edge_last_seen <= timedelta(seconds=EDGE_ONLINE_SECONDS)

    def get_edge_seen_sec(self, obj):
        # 마지막 heartbeat 후 경과 초 (Android "n초 전" 표시용, 기록 없으면 null)
        if obj.edge_last_seen is None:
            return None
        return int((timezone.now() - obj.edge_last_seen).total_seconds())

    def validate_target_classes(self, value):
        validate_class_list(value)
        available = self.instance.available_classes if self.instance else []
        unknown = [c for c in value if available and c not in available]
        if unknown:
            raise serializers.ValidationError('Edge 모델에 없는 클래스: ' + ', '.join(unknown))
        return value


# ---------------------------------------------------------------------------
# 추가(Phase 2, F1): 공부 세션·사용자 설정
# ---------------------------------------------------------------------------

class StudySessionSerializer(serializers.ModelSerializer):
    """Android·웹이 읽는 세션. 측정값은 Edge만 바꾸므로 읽기 전용이고, 만들 때는 과목·제목만 받는다."""

    study_ratio = serializers.FloatField(read_only=True)
    edge_online = serializers.SerializerMethodField()
    preview_url = serializers.SerializerMethodField()
    post_id = serializers.IntegerField(read_only=True)
    # 추가(Phase 3, F2): 영상·업로드 상태
    upload_progress = serializers.SerializerMethodField()
    upload_stalled = serializers.SerializerMethodField()
    video_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = StudySession
        fields = ['id', 'uuid', 'subject', 'title', 'status', 'created_at', 'started_at', 'ended_at',
                  'current_state', 'total_sec', 'study_sec', 'phone_sec', 'away_sec', 'unavailable_sec',
                  'phone_count', 'away_count', 'longest_study_sec', 'study_ratio', 'timeline',
                  'last_edge_update', 'edge_online', 'preview_url', 'post_id',
                  'upload_status', 'upload_size', 'upload_received', 'upload_progress', 'upload_stalled',
                  'video_url', 'video_size', 'video_duration_sec', 'thumbnail_url', 'video_expected']
        read_only_fields = [f for f in fields if f not in ('subject', 'title')]

    def validate_subject(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('과목을 입력해 주세요.')
        return value

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('제목을 입력해 주세요.')
        return value

    def get_edge_online(self, obj):
        from .study import edge_online
        return edge_online(obj.last_edge_update)

    def _absolute(self, path):
        request = self.context.get('request')
        return request.build_absolute_uri(path) if request else path

    def get_upload_progress(self, obj):
        if obj.upload_status in (StudySession.UPLOAD_DONE, StudySession.UPLOAD_EXPIRED):
            return 100.0
        return round(obj.upload_received / obj.upload_size * 100, 1) if obj.upload_size else 0.0

    def get_upload_stalled(self, obj):
        """업로드가 30초 넘게 진행되지 않거나, 종료 후 2분이 지나도 업로드가 시작되지 않으면 True (앱이 재시도 안내)."""
        now = timezone.now()
        if obj.upload_status == StudySession.UPLOAD_UPLOADING and obj.upload_updated_at:
            return now - obj.upload_updated_at > timedelta(seconds=30)
        if (obj.status == StudySession.DONE and obj.upload_status == StudySession.UPLOAD_NONE and obj.ended_at
                and obj.video_expected):  # 수정(TS-05): 영상이 없는 세션은 지연이 아님
            return now - obj.ended_at > timedelta(seconds=120)
        return False

    def get_video_url(self, obj):
        if obj.upload_status != StudySession.UPLOAD_DONE:
            return None
        return self._absolute(reverse('study-session-video-file', args=[obj.pk]))

    def get_thumbnail_url(self, obj):
        if not obj.post_id or not obj.post or not obj.post.image:
            return None
        return self._absolute(reverse('images-file', args=[obj.post_id]))

    def get_preview_url(self, obj):
        if not obj.preview:
            return None
        request = self.context.get('request')
        path = reverse('study-session-preview', args=[obj.pk])
        return request.build_absolute_uri(path) if request else path


def validate_timeline(value):
    """[[상태, 시작 초, 끝 초], ...] 형식과 순서를 검사한다."""
    if not isinstance(value, list):
        raise serializers.ValidationError('구간 목록이어야 합니다.')
    previous_end = 0.0
    for item in value:
        if not (isinstance(item, list) and len(item) == 3 and item[0] in StudySession.STATES
                and all(isinstance(x, (int, float)) for x in item[1:])):
            raise serializers.ValidationError('구간은 [상태, 시작 초, 끝 초] 형식이어야 합니다.')
        if item[1] < previous_end - 0.01 or item[2] < item[1]:
            raise serializers.ValidationError('구간 시각이 겹치거나 거꾸로입니다.')
        previous_end = item[2]
    return value


class EdgeReportSerializer(serializers.Serializer):
    """Edge의 실시간 보고(live)와 종료 보고(finish) 본문."""

    state = serializers.ChoiceField(choices=StudySession.STATES, required=False, allow_blank=True)
    started_at = serializers.DateTimeField(required=False)
    total_sec = serializers.FloatField(min_value=0)
    study_sec = serializers.FloatField(min_value=0)
    phone_sec = serializers.FloatField(min_value=0)
    away_sec = serializers.FloatField(min_value=0)
    unavailable_sec = serializers.FloatField(min_value=0)
    phone_count = serializers.IntegerField(min_value=0)
    away_count = serializers.IntegerField(min_value=0)
    longest_study_sec = serializers.FloatField(min_value=0)
    timeline = serializers.JSONField(validators=[validate_timeline])
    has_video = serializers.BooleanField(required=False, default=False)  # 추가(TS-05): 종료 보고 때 녹화 영상 유무

    def validate(self, attrs):
        parts = attrs['study_sec'] + attrs['phone_sec'] + attrs['away_sec'] + attrs['unavailable_sec']
        # 상태별 시간은 겹치지 않고 합이 전체와 같아야 한다 (부동소수 오차 1초 허용)
        if abs(parts - attrs['total_sec']) > 1.0:
            raise serializers.ValidationError('상태별 시간의 합이 전체 측정 시간과 다릅니다.')
        if attrs['longest_study_sec'] > attrs['study_sec'] + 0.01:
            raise serializers.ValidationError('최장 연속 공부 시간이 순공부 시간보다 깁니다.')
        return attrs


class UserSettingsSerializer(serializers.ModelSerializer):
    edge_online = serializers.SerializerMethodField()
    # 추가(Phase 5): 설정 화면의 저장 공간·연결 정보 (Figma의 고정값 "6.8 GB / 10 GB", "192.168.0.12" 대신 실제 값)
    username = serializers.SerializerMethodField()
    video_storage_used_bytes = serializers.SerializerMethodField()
    video_storage_limit_bytes = serializers.SerializerMethodField()
    video_count = serializers.SerializerMethodField()
    edge_seen_sec = serializers.SerializerMethodField()

    class Meta:
        model = UserSettings
        fields = ['daily_goal_min', 'phone_threshold_sec', 'away_threshold_sec', 'phone_alert',
                  'edge_last_seen', 'camera_ok', 'edge_online', 'edge_seen_sec', 'username',
                  'video_storage_used_bytes', 'video_storage_limit_bytes', 'video_count']
        read_only_fields = ['edge_last_seen', 'camera_ok']

    def _videos(self, obj):
        return StudySession.objects.filter(user=obj.user, upload_status=StudySession.UPLOAD_DONE)

    def get_username(self, obj):
        return obj.user.get_username()

    def get_video_storage_used_bytes(self, obj):
        return sum(self._videos(obj).values_list('video_size', flat=True))

    def get_video_storage_limit_bytes(self, obj):
        from django.conf import settings as dj_settings
        return int(dj_settings.VIDEO_STORAGE_LIMIT_MB * 1024 * 1024)  # 서버 전체 보관 상한

    def get_video_count(self, obj):
        return self._videos(obj).count()

    def get_edge_seen_sec(self, obj):
        if obj.edge_last_seen is None:
            return None
        return int((timezone.now() - obj.edge_last_seen).total_seconds())

    def get_edge_online(self, obj):
        from .study import edge_online
        return edge_online(obj.edge_last_seen)
