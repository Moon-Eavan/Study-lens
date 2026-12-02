from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import serializers

from .models import MonitorConfig, Post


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
