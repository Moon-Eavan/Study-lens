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
from .forms import PostForm, UserSettingsForm
from . import stats, study, video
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
                          mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """
    POST /api_root/sessions/                 (Android) 공부 시작: 과목·제목 → READY
    GET  /api_root/sessions/, /<id>/         본인 세션 목록·상세
    GET  /api_root/sessions/active/          (Android) 진행 중 세션 (없으면 session: null)
    POST /api_root/sessions/<id>/stop/       (Android) 공부 종료 요청
    POST /api_root/sessions/<id>/live/       (Edge) 실시간 상태·누적값·미리보기
    POST /api_root/sessions/<id>/finish/     (Edge) 최종 측정값·대표 이미지 → DONE, 기록 1건 게시
    GET  /api_root/sessions/<id>/preview/    최신 미리보기 JPEG (본인만)
    -- 추가(Phase 3, F2) --
    GET  /api_root/sessions/?subject=&date=YYYY-MM-DD&q=   기록 목록 필터·검색 (취소된 세션 제외)
    PUT/PATCH /api_root/sessions/<id>/       제목·과목 수정 (게시물 제목도 함께)
    DELETE /api_root/sessions/<id>/          기록 삭제 (영상·미리보기·게시물·사진 파일 함께)
    POST /api_root/sessions/<id>/video/init/      (Edge) 업로드 시작·재개 {size} → {received}
    POST /api_root/sessions/<id>/video/chunk/     (Edge) 조각 {offset, chunk} → {received} (어긋나면 409)
    POST /api_root/sessions/<id>/video/complete/  (Edge) {duration_sec, image(썸네일)} → DONE
    POST /api_root/sessions/<id>/video/retry/     (Android) 업로드 재시도 요청
    GET  /api_root/sessions/<id>/video/           영상 재생 (Range 206, 본인만)
    """

    serializer_class = StudySessionSerializer

    def get_queryset(self):
        queryset = StudySession.objects.filter(user=self.request.user).select_related('post')
        if self.action == 'list':
            queryset = queryset.exclude(status=StudySession.CANCELLED)
            params = self.request.query_params
            if params.get('subject'):
                queryset = queryset.filter(subject=params['subject'])
            if params.get('date'):
                # 날짜는 서버 시간대(UTC)가 아니라 사용자 시간대(한국) 기준 → created_at을 KST 날짜로 비교
                queryset = self._filter_local_date(queryset, params['date'])
            if params.get('q', '').strip():
                q = params['q'].strip()
                queryset = queryset.filter(Q(title__icontains=q) | Q(subject__icontains=q))
        return queryset

    @staticmethod
    def _filter_local_date(queryset, date_text):
        import datetime
        from zoneinfo import ZoneInfo
        try:
            day = datetime.date.fromisoformat(date_text)
        except ValueError:
            return queryset.none()
        tz = ZoneInfo(study.LOCAL_TZ)
        start = datetime.datetime.combine(day, datetime.time.min, tzinfo=tz)
        return queryset.filter(created_at__gte=start, created_at__lt=start + datetime.timedelta(days=1))

    def perform_update(self, serializer):
        session = serializer.save()
        if session.post_id:  # 게시물 제목도 같은 규칙으로 맞춘다
            session.post.title = '[{0}] {1}'.format(session.subject, session.title)
            session.post.save(update_fields=['title'])

    def destroy(self, request, *args, **kwargs):
        session = self.get_object()
        if session.is_active:
            return Response({'detail': '측정 중인 기록은 삭제할 수 없어요. 먼저 공부를 종료해 주세요.'},
                            status=status.HTTP_409_CONFLICT)
        video.delete_video_files(session)
        if session.post_id:
            session.post.delete()  # 게시물 사진 파일은 signals.delete_post_files가 지운다
        session.delete()            # 미리보기 파일은 signals.delete_session_files가 지운다
        return Response(status=status.HTTP_204_NO_CONTENT)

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
            session.video_expected = report.validated_data.get('has_video', False)  # 추가(TS-05)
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

    # ----- 추가(Phase 3, F2): 영상 업로드·재생 -----
    @action(detail=True, methods=['post'], url_path='video/init')
    def video_init(self, request, pk=None):
        session = self.get_object()
        try:
            size = int(request.data.get('size'))
        except (TypeError, ValueError):
            return Response({'detail': 'size가 필요합니다.'}, status=status.HTTP_400_BAD_REQUEST)
        if size <= 0:
            return Response({'detail': 'size가 0보다 커야 합니다.'}, status=status.HTTP_400_BAD_REQUEST)
        received = video.init_upload(session, size)
        return Response({'received': received, 'upload_status': session.upload_status})

    @action(detail=True, methods=['post'], url_path='video/chunk')
    def video_chunk(self, request, pk=None):
        session = self.get_object()
        chunk = request.FILES.get('chunk')
        try:
            offset = int(request.data.get('offset'))
        except (TypeError, ValueError):
            offset = -1
        if session.upload_status != StudySession.UPLOAD_UPLOADING or chunk is None or offset < 0:
            return Response({'detail': '업로드를 먼저 시작해야 합니다.', 'received': video.received_bytes(session)},
                            status=status.HTTP_400_BAD_REQUEST)
        if chunk.size > video.CHUNK_MAX_BYTES:
            return Response({'detail': '조각이 너무 큽니다.'}, status=status.HTTP_400_BAD_REQUEST)
        ok, received = video.append_chunk(session, offset, chunk.read())
        if not ok:
            # 어긋난 위치: Edge는 응답의 received부터 다시 보낸다 (재전송·중복 조각 무시)
            return Response({'received': received}, status=status.HTTP_409_CONFLICT)
        return Response({'received': received})

    @action(detail=True, methods=['post'], url_path='video/complete')
    def video_complete(self, request, pk=None):
        session = self.get_object()
        try:
            duration = float(request.data.get('duration_sec', 0))
        except (TypeError, ValueError):
            duration = 0.0
        ok, message = video.complete_upload(session, duration)
        if not ok:
            return Response({'detail': message, 'received': video.received_bytes(session)},
                            status=status.HTTP_409_CONFLICT)
        image = request.FILES.get('image')
        if image is not None and session.post_id:
            # 영상에서 뽑은 썸네일로 게시물 대표 이미지를 바꾼다 (Image Blog·이미지 API에 표시)
            post = session.post
            if post.image:
                post.image.delete(save=False)
            post.image.save('session_{0}_thumb.jpg'.format(session.uuid.hex[:12]), image, save=True)
        session.refresh_from_db()
        return Response(self.get_serializer(session).data)

    @action(detail=True, methods=['post'], url_path='video/retry')
    def video_retry(self, request, pk=None):
        session = self.get_object()
        session.upload_retry_requested_at = timezone.now()
        session.save(update_fields=['upload_retry_requested_at'])
        return Response(self.get_serializer(session).data)

    @action(detail=True, methods=['get'], url_path='video')
    def video_file(self, request, pk=None):
        session = self.get_object()
        path = video.video_abs_path(session)
        if session.upload_status != StudySession.UPLOAD_DONE or path is None or not path.exists():
            raise Http404('영상이 없습니다.')
        return video.range_response(request, path)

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
        # 추가(Phase 3, F2): 앱에서 "업로드 재시도"를 누른 세션 (Edge가 즉시 다시 올린다)
        retry = StudySession.objects.filter(user=request.user, upload_retry_requested_at__isnull=False) \
            .exclude(upload_status__in=(StudySession.UPLOAD_DONE, StudySession.UPLOAD_EXPIRED)) \
            .values_list('uuid', flat=True)
        return Response({
            'session': StudySessionSerializer(session, context={'request': request}).data if session else None,
            'settings': UserSettingsSerializer(settings_obj).data,
            'retry_uploads': [u.hex for u in retry],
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


# ---------------------------------------------------------------------------
# 추가(Phase 3, F2): 웹 공부 기록 목록·상세 (영상 재생·타임라인·이벤트 이동·수정·삭제)
# 디자인은 Phase 5에서 Figma 데스크톱 레이아웃으로 바꾼다
# ---------------------------------------------------------------------------

def _timeline_events(session):
    events = []
    total = session.total_sec or 0
    for state, start, end in session.timeline or []:
        if state != StudySession.STUDYING and end > start:
            events.append({'state': state, 'start': start, 'length': end - start,
                           'label': STATE_LABELS.get(state, state)})
    segments = [{'state': state.lower(), 'width': (end - start) / total * 100 if total else 0}
                for state, start, end in (session.timeline or [])]
    return events, segments


STATE_LABELS = {'STUDYING': '공부 중', 'PHONE': '휴대폰 감지', 'AWAY': '자리 비움', 'UNAVAILABLE': '측정 불가'}


@login_required
def record_list(request):
    sessions = StudySession.objects.filter(user=request.user).exclude(status=StudySession.CANCELLED)
    subject = request.GET.get('subject', '')
    date_text = request.GET.get('date', '')
    q = request.GET.get('q', '').strip()
    if subject:
        sessions = sessions.filter(subject=subject)
    if date_text:
        sessions = StudySessionViewSet._filter_local_date(sessions, date_text)
    if q:
        sessions = sessions.filter(Q(title__icontains=q) | Q(subject__icontains=q))
    subjects = StudySession.objects.filter(user=request.user).values_list('subject', flat=True).distinct()
    return render(request, 'blog/record_list.html', {
        'sessions': sessions.select_related('post'), 'subjects': sorted(set(subjects)),
        'subject': subject, 'date': date_text, 'q': q,
    })


@login_required
def record_detail(request, pk):
    session = get_object_or_404(StudySession, pk=pk, user=request.user)
    if request.method == 'POST' and not session.is_active:
        subject = request.POST.get('subject', '').strip()
        title = request.POST.get('title', '').strip()
        if subject and title:
            session.subject, session.title = subject[:50], title[:200]
            session.save(update_fields=['subject', 'title'])
            if session.post_id:
                session.post.title = '[{0}] {1}'.format(subject, title)
                session.post.save(update_fields=['title'])
        return redirect('record_detail', pk=pk)
    events, segments = _timeline_events(session)
    return render(request, 'blog/record_detail.html', {
        'session': session, 'events': events, 'segments': segments,
        'has_video': session.upload_status == StudySession.UPLOAD_DONE,
    })


@login_required
@require_POST
def record_delete(request, pk):
    session = get_object_or_404(StudySession, pk=pk, user=request.user)
    if not session.is_active:
        video.delete_video_files(session)
        if session.post_id:
            session.post.delete()
        session.delete()
    return redirect('record_list')


# ---------------------------------------------------------------------------
# 추가(Phase 4, F3): 통계 API·웹 페이지 (계산은 blog/stats.py 하나로, Android·웹 값이 같다)
# ---------------------------------------------------------------------------

def _stats_params(params):
    import datetime as _dt
    period = params.get('period', 'week')
    anchor = None
    if params.get('date'):
        anchor = _dt.date.fromisoformat(params['date'])
    return period, anchor


class StatsView(APIView):
    """GET /api_root/stats/?period=day|week|month&date=YYYY-MM-DD (date 생략 시 오늘, 한국 시간)"""

    def get(self, request):
        try:
            period, anchor = _stats_params(request.query_params)
            data = stats.build_stats(request.user, period, anchor)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(data)


@login_required
def stats_page(request):
    try:
        period, anchor = _stats_params(request.GET)
        data = stats.build_stats(request.user, period, anchor)
    except ValueError:
        return redirect('stats_page')
    import datetime as _dt
    start = _dt.date.fromisoformat(data['start'])
    prev_anchor = stats.previous_anchor(data['period'], start).isoformat()
    next_anchor = (_dt.date.fromisoformat(data['end']) + _dt.timedelta(days=1)).isoformat()
    max_day = max([d['total_sec'] for d in data['days']] + [1])
    max_hour = max(data['hourly'] + [1])
    max_cal = max([c['study_sec'] for c in data['calendar']] + [1])
    for d in data['days']:
        d['study_pct'] = d['study_sec'] / max_day * 100
        d['excluded_pct'] = d['excluded_sec'] / max_day * 100
    hours = [{'hour': h, 'sec': v, 'pct': v / max_hour * 100} for h, v in enumerate(data['hourly'])]
    cal = [dict(c, level=0 if c['study_sec'] <= 0 else min(4, 1 + int(c['study_sec'] / max_cal * 3.99))) for c in data['calendar']]
    return render(request, 'blog/stats.html', {
        's': data, 'hours': hours, 'cal': cal,
        'prev_anchor': prev_anchor, 'next_anchor': next_anchor,
        'is_current': start <= stats.today() <= _dt.date.fromisoformat(data['end']),
        'prev_label': {'day': '전날', 'week': '이전 주', 'month': '이전 달'}[data['period']],  # 추가(Phase 5)
    })


# ---------------------------------------------------------------------------
# 추가(Phase 5): 웹 홈(대시보드)·설정 (Figma Dashboard·Settings, 데스크톱)
# 값은 모두 실제 데이터: 오늘·이번 주 통계는 stats.build_stats(앱 홈과 같은 계산), Edge 상태는 UserSettings
# ---------------------------------------------------------------------------

WEEKDAY_LABELS = ['월', '화', '수', '목', '금', '토', '일']


@login_required
def home(request):
    today = stats.build_stats(request.user, 'day')
    week = stats.build_stats(request.user, 'week')
    settings_obj = UserSettings.for_user(request.user)
    active = StudySession.objects.filter(user=request.user, status__in=StudySession.ACTIVE_STATUSES).first()
    recent = (StudySession.objects.filter(user=request.user, status=StudySession.DONE)
              .select_related('post').order_by('-started_at', '-created_at')[:3])
    max_day = max([d['study_sec'] for d in week['days']] + [1])
    week_bars = [dict(d, label=WEEKDAY_LABELS[i], pct=d['study_sec'] / max_day * 100)
                 for i, d in enumerate(week['days'])]
    local_now = timezone.now().astimezone(stats.tz())
    local_today, now_hour = local_now.date(), local_now.hour
    greeting = ('좋은 아침이에요' if 5 <= now_hour < 12 else '오후도 힘내요' if now_hour < 18
                else '오늘도 수고했어요' if now_hour < 23 else '늦은 시간까지 수고 많아요')
    return render(request, 'blog/home.html', {
        'today': today, 'week': week, 'week_bars': week_bars, 'recent': recent, 'active': active,
        'edge_online': study.edge_online(settings_obj.edge_last_seen), 'camera_ok': settings_obj.camera_ok,
        'edge_last_seen': settings_obj.edge_last_seen, 'greeting': greeting,
        'today_label': '{0}년 {1}월 {2}일 {3}요일'.format(
            local_today.year, local_today.month, local_today.day, WEEKDAY_LABELS[local_today.weekday()]),
    })


@login_required
def settings_page(request):
    settings_obj = UserSettings.for_user(request.user)
    saved = False
    if request.method == 'POST':
        form = UserSettingsForm(request.POST, instance=settings_obj)
        if form.is_valid():
            form.save()
            return redirect('{0}?saved=1'.format(request.path))
    else:
        form = UserSettingsForm(instance=settings_obj)
        saved = request.GET.get('saved') == '1'
    return render(request, 'blog/settings.html', {
        'form': form, 'saved': saved,
        'edge_online': study.edge_online(settings_obj.edge_last_seen), 'camera_ok': settings_obj.camera_ok,
        'edge_last_seen': settings_obj.edge_last_seen,
    })
