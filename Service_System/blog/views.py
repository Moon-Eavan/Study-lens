import mimetypes

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .clip_storage import enforce_clip_storage_limit
from .forms import PostForm
from .models import MonitorConfig, Post
from .serializers import ImageSerializer, MonitorConfigSerializer, PostSerializer, validate_class_list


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
