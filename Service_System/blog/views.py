import mimetypes

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .clip_storage import enforce_clip_storage_limit
from .forms import PostForm
from . import study
from .models import MonitorConfig, Post, StudySession, UserSettings
from .serializers import (EdgeReportSerializer, ImageSerializer, MonitorConfigSerializer, PostSerializer,
                          StudySessionSerializer, UserSettingsSerializer, validate_class_list)


class BlogImages(viewsets.ModelViewSet):
    """GET/POST /api_root/Post/ (2-3). 수정(Phase 1, 2-1): 토큰·세션 인증 사용자만, 본인 게시물만 조회·수정·삭제."""

    serializer_class = PostSerializer

    def get_queryset(self):
        # 다른 사용자의 게시물은 목록에 나오지 않고 단건 요청은 404
        return Post.objects.filter(author=self.request.user).order_by('pk')

    def perform_create(self, serializer):
        # 수정(Phase 1): 인증이 필수가 되어 익명 요청용 기본 작성자(_resolve_default_author)를 없애고 로그인 사용자를 작성자로 지정
        serializer.save(author=self.request.user)
        # ID 10 기능 B: 클립이 추가되면 총용량 상한을 확인해 오래된 클립부터 정리
        if serializer.instance.clip:
            enforce_clip_storage_limit()


class ImageViewSet(viewsets.ReadOnlyModelViewSet):
    """추가(Phase 1, 2-4): 이미지 목록·획득 API. 본인 게시물 중 이미지가 있는 것만, 최신순.

    GET /api_root/images/            목록 (?q= 제목·본문 검색)
    GET /api_root/images/<id>/       단건 정보
    GET /api_root/images/<id>/file/  이미지 파일 바이트 (토큰 인증 필요)
    """

    serializer_class = ImageSerializer

    def get_queryset(self):
        queryset = Post.objects.filter(author=self.request.user).exclude(image='').order_by('-created_date')
        q = self.request.query_params.get('q', '').strip()
        if q:
            queryset = queryset.filter(Q(title__icontains=q) | Q(text__icontains=q))
        return queryset

    @action(detail=True, methods=['get'])
    def file(self, request, pk=None):
        post = self.get_object()
        try:
            image = post.image.open('rb')
        except FileNotFoundError:
            raise Http404('이미지 파일이 없습니다.')
        content_type = mimetypes.guess_type(post.image.name)[0] or 'application/octet-stream'
        return FileResponse(image, content_type=content_type)


class MonitorConfigView(generics.RetrieveUpdateAPIView):
    """GET/PUT/PATCH /api_root/config/ — Android가 설정을 바꾸고 Edge가 읽는다 (ID 10 기능 A).
    Android HttpURLConnection은 PATCH를 지원하지 않아 앱은 PUT(전체 필드)으로 저장한다."""

    serializer_class = MonitorConfigSerializer

    def get_object(self):
        return MonitorConfig.load()


class EdgeHeartbeatView(APIView):
    """POST /api_root/config/edge/ — Edge 접속 기록 + 모델 클래스 등록, 응답으로 현재 설정을 돌려준다."""

    def post(self, request):
        config = MonitorConfig.load()
        classes = request.data.get('available_classes')
        if classes is not None:
            config.available_classes = validate_class_list(classes)
        config.edge_last_seen = timezone.now()
        config.save()
        return Response(MonitorConfigSerializer(config).data)


# ---------------------------------------------------------------------------
# 추가(Phase 2, F1): 공부 세션 API
# ---------------------------------------------------------------------------

class StudySessionViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                          viewsets.GenericViewSet):
    """
    POST /api_root/sessions/                 (Android) 공부 시작: 과목·제목 → READY
    GET  /api_root/sessions/, /<id>/         본인 세션 목록·상세
    GET  /api_root/sessions/active/          (Android) 진행 중 세션 (없으면 session: null)
    POST /api_root/sessions/<id>/stop/       (Android) 공부 종료 요청
    POST /api_root/sessions/<id>/live/       (Edge) 실시간 상태·누적값·미리보기
    POST /api_root/sessions/<id>/finish/     (Edge) 최종 측정값·대표 이미지 → DONE, 기록 1건 게시
    GET  /api_root/sessions/<id>/preview/    최신 미리보기 JPEG (본인만)
    """

    serializer_class = StudySessionSerializer

    def get_queryset(self):
        return StudySession.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        active = self.get_queryset().filter(status__in=StudySession.ACTIVE_STATUSES).first()
        if active is not None:
            # 한 사용자는 동시에 세션 하나만 측정한다 (Edge 카메라 1대)
            data = {'detail': '이미 진행 중인 공부가 있어요.', 'session': self.get_serializer(active).data}
            return Response(data, status=status.HTTP_409_CONFLICT)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'])
    def active(self, request):
        session = self.get_queryset().filter(status__in=StudySession.ACTIVE_STATUSES).first()
        settings_obj = UserSettings.for_user(request.user)
        return Response({
            'session': self.get_serializer(session).data if session else None,
            'edge_online': study.edge_online(settings_obj.edge_last_seen),
            'camera_ok': settings_obj.camera_ok,
        })

    @action(detail=True, methods=['post'])
    def stop(self, request, pk=None):
        session = self.get_object()
        if session.status == StudySession.READY:
            session.status = StudySession.CANCELLED
            session.ended_at = timezone.now()
            session.save()
        elif session.status == StudySession.RUNNING:
            session.status = StudySession.STOPPING
            session.stop_requested_at = timezone.now()
            if study.edge_online(session.last_edge_update):
                session.save()  # Edge가 다음 보고 때 종료 요청을 받고 마무리한다
            else:
                study.finalize_without_edge(session)
        return Response(self.get_serializer(session).data)

    def _edge_report(self, request, pk, final):
        session = self.get_object()
        if session.status in (StudySession.DONE, StudySession.CANCELLED):
            # 같은 종료 보고가 다시 와도 기록을 새로 만들지 않는다 (재시도·중복 요청)
            return Response({'status': session.status, 'stop_requested': True,
                             'session': self.get_serializer(session).data})
        report = EdgeReportSerializer(data=request.data)
        report.is_valid(raise_exception=True)
        study.apply_edge_report(session, report.validated_data)
        # 측정 중에는 Edge가 poll 대신 live만 보내므로 여기서도 Edge 연결·카메라 상태를 갱신한다
        settings_obj = UserSettings.for_user(request.user)
        settings_obj.edge_last_seen = session.last_edge_update
        settings_obj.camera_ok = report.validated_data.get('state') != StudySession.UNAVAILABLE
        settings_obj.save(update_fields=['edge_last_seen', 'camera_ok'])
        if session.status == StudySession.READY:
            session.status = StudySession.RUNNING
        image = request.FILES.get('image')
        if final:
            session.status = StudySession.DONE
            session.ended_at = timezone.now()
            session.current_state = ''
            study.publish_record(session, image.read() if image else None)
        elif image is not None:
            if session.preview:
                session.preview.delete(save=False)  # 최신 1장만 보관
            session.preview.save('session_{0}.jpg'.format(session.pk), image, save=False)
        session.save()
        return Response({'status': session.status,
                         'stop_requested': session.status in (StudySession.STOPPING, StudySession.DONE),
                         'session': self.get_serializer(session).data})

    @action(detail=True, methods=['post'])
    def live(self, request, pk=None):
        return self._edge_report(request, pk, final=False)

    @action(detail=True, methods=['post'])
    def finish(self, request, pk=None):
        return self._edge_report(request, pk, final=True)

    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        session = self.get_object()
        if not session.preview:
            raise Http404('미리보기가 없습니다.')
        try:
            return FileResponse(session.preview.open('rb'), content_type='image/jpeg')
        except FileNotFoundError:
            raise Http404('미리보기가 없습니다.')


class EdgePollView(APIView):
    """추가(Phase 2, F1): POST /api_root/edge/poll/ — Edge가 1~2초마다 호출.
    Edge 접속·카메라 상태를 기록하고, 측정할 세션(READY/RUNNING/STOPPING)과 판단 기준을 돌려준다."""

    def post(self, request):
        settings_obj = UserSettings.for_user(request.user)
        settings_obj.edge_last_seen = timezone.now()
        if 'camera_ok' in request.data:
            settings_obj.camera_ok = bool(request.data.get('camera_ok'))
        settings_obj.save(update_fields=['edge_last_seen', 'camera_ok'])
        session = StudySession.objects.filter(user=request.user, status__in=StudySession.ACTIVE_STATUSES).first()
        return Response({
            'session': StudySessionSerializer(session, context={'request': request}).data if session else None,
            'settings': UserSettingsSerializer(settings_obj).data,
        })


class UserSettingsView(generics.RetrieveUpdateAPIView):
    """추가(Phase 2, F1·F3): GET/PUT /api_root/settings/ — 일일 목표, 휴대폰·자리 비움 판단 기준, 알림."""

    serializer_class = UserSettingsSerializer

    def get_object(self):
        return UserSettings.for_user(self.request.user)


# 수정(Phase 1, 2-1·2-2): 웹 블로그도 로그인 사용자 본인 게시물만 보고 관리한다
@login_required
def post_list(request):
    posts = Post.objects.filter(author=request.user).order_by('-created_date')
    return render(request, 'blog/post_list.html', {'posts': posts})


@login_required
def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk, author=request.user)
    return render(request, 'blog/post_detail.html', {'post': post})


@login_required
def post_new(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.published_date = timezone.now()
            post.save()
            return redirect('post_detail', pk=post.pk)
    else:
        form = PostForm()
    return render(request, 'blog/post_edit.html', {'form': form})


@login_required
def post_edit(request, pk):
    # 수정(Phase 1): 기존에는 누구의 글이든 수정하고 작성자를 편집자로 바꿨다 → 본인 글만 수정, 작성자 유지
    post = get_object_or_404(Post, pk=pk, author=request.user)
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            post = form.save(commit=False)
            post.published_date = timezone.now()
            post.save()
            return redirect('post_detail', pk=post.pk)
    else:
        form = PostForm(instance=post)
    return render(request, 'blog/post_edit.html', {'form': form})


@login_required
@require_POST
def post_delete(request, pk):
    """추가(Phase 1, 2-2): 게시물 삭제 (POST만, 본인 글만). 이미지·클립 파일은 signals.delete_post_files가 지운다."""
    post = get_object_or_404(Post, pk=pk, author=request.user)
    post.delete()
    return redirect('post_list')
