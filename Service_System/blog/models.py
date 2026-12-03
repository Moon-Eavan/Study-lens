import uuid

from django.conf import settings
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Post(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    text = models.TextField()
    created_date = models.DateTimeField(default=timezone.now)
    published_date = models.DateTimeField(blank=True, null=True)
    image = models.ImageField(upload_to='blog_image/%Y/%m/%d/', blank=True)
    # ID 10 기능 B: 이벤트 전후 클립. 클립 총용량이 상한을 넘으면 오래된 것부터 파일만 지우고 clip_expired로 표시
    clip = models.FileField(upload_to='blog_clip/%Y/%m/%d/', blank=True,
                            validators=[FileExtensionValidator(['mp4'])])
    clip_expired = models.BooleanField(default=False)

    def publish(self):
        self.published_date = timezone.now()
        self.save()

    def __str__(self):
        return self.title


class MonitorConfig(models.Model):
    """ID 10 기능 A: 원격 감시 설정. 행 1개(pk=1)만 사용한다."""

    enabled = models.BooleanField(default=True)
    # 빈 리스트 = 전체 클래스 감시
    target_classes = models.JSONField(default=list, blank=True)
    conf_threshold = models.FloatField(
        default=0.5, validators=[MinValueValidator(0.25), MaxValueValidator(0.9)])
    cooldown_sec = models.PositiveIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(3600)])
    # 아래 두 필드는 Edge heartbeat로만 바뀐다
    available_classes = models.JSONField(default=list, blank=True)
    edge_last_seen = models.DateTimeField(blank=True, null=True)

    @classmethod
    def load(cls):
        config, _ = cls.objects.get_or_create(pk=1)
        return config

    def __str__(self):
        return 'MonitorConfig'


# ---------------------------------------------------------------------------
# 추가(Phase 2, F1): 공부 세션과 사용자 설정
# 시간 값은 모두 Edge가 실제 경과 시간(monotonic) 기준으로 계산해 보낸 값을 저장한다.
# ---------------------------------------------------------------------------

class StudySession(models.Model):
    """공부 1회. Android가 만들고(READY), Edge가 측정하며(RUNNING), 종료 후 DONE."""

    READY = 'READY'          # Android가 시작 요청, Edge가 아직 받지 않음
    RUNNING = 'RUNNING'      # Edge가 측정 중
    STOPPING = 'STOPPING'    # Android가 종료 요청, Edge가 마무리 중
    DONE = 'DONE'            # 측정 종료 (기록 게시됨)
    CANCELLED = 'CANCELLED'  # Edge가 시작하기 전에 취소
    STATUS_CHOICES = [(s, s) for s in (READY, RUNNING, STOPPING, DONE, CANCELLED)]
    ACTIVE_STATUSES = (READY, RUNNING, STOPPING)

    STUDYING = 'STUDYING'
    PHONE = 'PHONE'
    AWAY = 'AWAY'
    UNAVAILABLE = 'UNAVAILABLE'
    STATES = (STUDYING, PHONE, AWAY, UNAVAILABLE)

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='study_sessions')
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    subject = models.CharField(max_length=50)
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=READY)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(blank=True, null=True)
    ended_at = models.DateTimeField(blank=True, null=True)
    stop_requested_at = models.DateTimeField(blank=True, null=True)

    current_state = models.CharField(max_length=12, blank=True)
    total_sec = models.FloatField(default=0)
    study_sec = models.FloatField(default=0)
    phone_sec = models.FloatField(default=0)
    away_sec = models.FloatField(default=0)
    unavailable_sec = models.FloatField(default=0)
    phone_count = models.PositiveIntegerField(default=0)
    away_count = models.PositiveIntegerField(default=0)
    longest_study_sec = models.FloatField(default=0)
    # 상태 구간 [[상태, 시작 초, 끝 초], ...] (세션 시작 기준 경과 초)
    timeline = models.JSONField(default=list, blank=True)
    last_edge_update = models.DateTimeField(blank=True, null=True)
    preview = models.ImageField(upload_to='previews/', blank=True)  # Edge가 보낸 최신 화면 1장
    post = models.OneToOneField(Post, on_delete=models.SET_NULL, blank=True, null=True,
                                related_name='study_session')  # 종료 시 자동 게시된 기록

    # 추가(Phase 3, F2): 세션 전체 영상. 영상은 공개 /media/가 아니라 PRIVATE_MEDIA_ROOT에 두고 인증 API로만 제공한다
    UPLOAD_NONE = 'NONE'            # 아직 업로드 시작 전 (녹화·인코딩 중)
    UPLOAD_UPLOADING = 'UPLOADING'  # 조각 업로드 중
    UPLOAD_DONE = 'DONE'            # 영상 저장 완료
    UPLOAD_EXPIRED = 'EXPIRED'      # 보관 용량 정책으로 영상 파일 삭제 (기록·썸네일은 유지)
    UPLOAD_CHOICES = [(s, s) for s in (UPLOAD_NONE, UPLOAD_UPLOADING, UPLOAD_DONE, UPLOAD_EXPIRED)]
    upload_status = models.CharField(max_length=10, choices=UPLOAD_CHOICES, default=UPLOAD_NONE)
    # 수정(Phase 3, TS-05): Edge가 종료 보고 때 녹화 영상이 있다고 알린 세션만 업로드 지연을 판단한다
    # (영상 녹화 기능 이전의 세션·녹화 실패 세션을 "업로드 대기"로 잘못 표시하던 문제)
    video_expected = models.BooleanField(default=False)
    upload_size = models.BigIntegerField(default=0)       # Edge가 알려준 전체 크기
    upload_received = models.BigIntegerField(default=0)   # 서버가 받은 크기
    upload_updated_at = models.DateTimeField(blank=True, null=True)
    upload_retry_requested_at = models.DateTimeField(blank=True, null=True)  # 앱의 "업로드 재시도"
    video_path = models.CharField(max_length=255, blank=True)  # PRIVATE_MEDIA_ROOT 기준 상대 경로
    video_size = models.BigIntegerField(default=0)
    video_duration_sec = models.FloatField(default=0)

    class Meta:
        ordering = ['-created_at']

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES

    @property
    def study_ratio(self):
        return round(self.study_sec / self.total_sec * 100, 1) if self.total_sec > 0 else 0.0

    def __str__(self):
        return '[{0}] {1}'.format(self.subject, self.title)


class UserSettings(models.Model):
    """사용자별 측정 기준·목표와 Edge 연결 상태."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='study_settings')
    daily_goal_min = models.PositiveIntegerField(
        default=300, validators=[MinValueValidator(10), MaxValueValidator(1440)])
    phone_threshold_sec = models.PositiveIntegerField(
        default=10, validators=[MinValueValidator(3), MaxValueValidator(120)])
    away_threshold_sec = models.PositiveIntegerField(
        default=30, validators=[MinValueValidator(5), MaxValueValidator(600)])
    phone_alert = models.BooleanField(default=True)
    edge_last_seen = models.DateTimeField(blank=True, null=True)
    camera_ok = models.BooleanField(blank=True, null=True)

    @classmethod
    def for_user(cls, user):
        obj, _ = cls.objects.get_or_create(user=user)
        return obj

    def __str__(self):
        return 'UserSettings({0})'.format(self.user)
