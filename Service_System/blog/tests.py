import json
import os
import tempfile
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import MonitorConfig, Post, StudySession

# Django test runner는 settings.DATABASES와 별개로 전용 테스트 DB를 새로 만들고
# 테스트가 끝나면 삭제하므로, 여기서 만드는 데이터는 실제 db.sqlite3(수동/운영 데이터)와
# 완전히 분리되어 있다. 업로드 테스트도 실제 media/ 디렉터리를 건드리지 않도록
# MEDIA_ROOT를 임시 디렉터리로 override한다.
TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='photoblog_test_media_')

# 1x1 투명 PNG (Pillow 없이도 유효한 ImageField 업로드가 되도록 실제 PNG 바이트 사용).
# API 테스트와 웹 뷰 테스트 양쪽에서 공용으로 사용한다.
PNG_1X1_BYTES = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01'
    b'\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
)


def make_test_png(name='test_image.png'):
    return SimpleUploadedFile(name, PNG_1X1_BYTES, content_type='image/png')


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PostApiTests(APITestCase):
    """GET/POST /api_root/Post/ 자동 검증 (새 최종 결과보고서 ID 6)."""

    POST_LIST_URL = '/api_root/Post/'

    REQUIRED_FIELDS = ['id', 'author', 'title', 'text', 'created_date', 'published_date', 'image']

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.author = User.objects.create_user(username='api_test_author', password='unused-pw')
        # 수정(Phase 1, 2-1): API는 토큰 인증 사용자만 사용하므로 테스트 사용자의 토큰을 만든다
        cls.token = Token.objects.create(user=cls.author)
        cls.post1 = Post.objects.create(
            author=cls.author,
            title='자동 테스트 게시물 1',
            text='자동 테스트용 본문 1',
        )
        cls.post2 = Post.objects.create(
            author=cls.author,
            title='자동 테스트 게시물 2',
            text='자동 테스트용 본문 2',
        )

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def test_get_post_list_returns_200(self):
        response = self.client.get(self.POST_LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_post_list_returns_json_array(self):
        response = self.client.get(self.POST_LIST_URL)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 2)

    def test_get_post_list_items_have_required_fields(self):
        response = self.client.get(self.POST_LIST_URL)
        for item in response.data:
            for field in self.REQUIRED_FIELDS:
                self.assertIn(field, item)

    def test_get_post_list_field_values_match_created_posts(self):
        response = self.client.get(self.POST_LIST_URL)
        titles = {item['title'] for item in response.data}
        self.assertIn(self.post1.title, titles)
        self.assertIn(self.post2.title, titles)

    def test_post_create_post_returns_201(self):
        payload = {
            'title': '새로 업로드된 게시물',
            'text': '새로 업로드된 본문',
        }
        response = self.client.post(self.POST_LIST_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_post_create_post_reflects_title_and_text(self):
        payload = {
            'title': '필드 반영 확인용 제목',
            'text': '필드 반영 확인용 본문',
        }
        response = self.client.post(self.POST_LIST_URL, payload)
        self.assertEqual(response.data['title'], payload['title'])
        self.assertEqual(response.data['text'], payload['text'])

    def test_post_create_post_persists_to_database(self):
        payload = {
            'title': 'DB 저장 확인용 제목',
            'text': 'DB 저장 확인용 본문',
        }
        self.client.post(self.POST_LIST_URL, payload)
        self.assertTrue(Post.objects.filter(title=payload['title']).exists())

    def test_post_create_post_reflects_uploaded_image(self):
        payload = {
            'title': '이미지 업로드 확인용 제목',
            'text': '이미지 업로드 확인용 본문',
            'image': make_test_png(),
        }
        response = self.client.post(self.POST_LIST_URL, payload, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['image'])

        created = Post.objects.get(title=payload['title'])
        self.assertTrue(bool(created.image))

    def test_post_create_post_ignores_client_supplied_author(self):
        # author는 read_only_fields이므로 클라이언트가 보낸 값과 무관하게
        # 토큰의 사용자(로그인 사용자)가 작성자로 저장되어야 한다. (수정 Phase 1)
        other_author = get_user_model().objects.create_user(username='someone_else')
        payload = {
            'title': 'author 무시 확인용 제목',
            'text': 'author 무시 확인용 본문',
            'author': other_author.pk,
        }
        response = self.client.post(self.POST_LIST_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Post.objects.get(title=payload['title'])
        self.assertNotEqual(created.author_id, other_author.pk)
        self.assertEqual(created.author_id, self.author.pk)

    def test_post_create_post_missing_title_returns_400(self):
        payload = {
            'text': '제목 없이 보낸 본문',
        }
        response = self.client.post(self.POST_LIST_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)

    def test_post_create_post_missing_text_returns_400(self):
        payload = {
            'title': '본문 없이 보낸 제목',
        }
        response = self.client.post(self.POST_LIST_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('text', response.data)

    def test_get_single_post_detail_returns_200(self):
        response = self.client.get(f'{self.POST_LIST_URL}{self.post1.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], self.post1.title)

    def test_get_nonexistent_post_detail_returns_404(self):
        response = self.client.get(f'{self.POST_LIST_URL}999999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_post_create_with_browser_session_sets_author_to_logged_in_user(self):
        # 브라우저(세션 인증)로 API를 호출해도 로그인 사용자가 작성자가 된다 (SessionAuthentication)
        self.client.credentials()
        self.client.login(username='api_test_author', password='unused-pw')
        payload = {
            'title': '로그인 사용자 API 작성 확인용 제목',
            'text': '로그인 사용자 API 작성 확인용 본문',
        }
        response = self.client.post(self.POST_LIST_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Post.objects.get(title=payload['title'])
        self.assertEqual(created.author_id, self.author.pk)

    # 수정(Phase 1, 2-1): 기존 test_post_create_with_no_existing_users_auto_creates_default_author는
    # 익명 업로드용 기본 작성자(mobile_uploader 자동 생성)를 검증했으나, 인증이 필수가 되어 해당 코드와 함께 삭제했다.
    # 대신 익명·잘못된 토큰 요청이 거부되는지 검증한다.
    def test_anonymous_get_returns_401(self):
        self.client.credentials()
        response = self.client.get(self.POST_LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_post_returns_401_and_creates_nothing(self):
        self.client.credentials()
        response = self.client.post(self.POST_LIST_URL, {'title': '익명 게시 3591', 'text': '익명'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Post.objects.filter(title='익명 게시 3591').exists())

    def test_wrong_token_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + '0' * 40)
        response = self.client.post(self.POST_LIST_URL, {'title': '잘못된 토큰 3591', 'text': 'x'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Post.objects.filter(title='잘못된 토큰 3591').exists())

    def test_other_users_posts_are_hidden_and_protected(self):
        other = get_user_model().objects.create_user(username='api_other', password='unused-pw')
        other_post = Post.objects.create(author=other, title='다른 사용자 글', text='비공개')
        titles = {item['title'] for item in self.client.get(self.POST_LIST_URL).data}
        self.assertNotIn(other_post.title, titles)
        detail = f'{self.POST_LIST_URL}{other_post.pk}/'
        self.assertEqual(self.client.get(detail).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(detail).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Post.objects.filter(pk=other_post.pk).exists())

    def test_owner_can_delete_own_post(self):
        response = self.client.delete(f'{self.POST_LIST_URL}{self.post1.pk}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=self.post1.pk).exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PostModelTests(TestCase):
    """Post 모델의 동작(단순 필드 선언이 아닌 실제 메서드)을 검증한다."""

    def test_publish_sets_published_date_and_persists(self):
        post = Post.objects.create(
            author=get_user_model().objects.create_user(username='model_test_author'),
            title='publish 테스트',
            text='publish 테스트 본문',
        )
        self.assertIsNone(post.published_date)

        post.publish()

        self.assertIsNotNone(post.published_date)
        post.refresh_from_db()
        self.assertIsNotNone(post.published_date)

    def test_str_returns_title(self):
        post = Post.objects.create(
            author=get_user_model().objects.create_user(username='model_test_author2'),
            title='문자열 표현 확인용 제목',
            text='본문',
        )
        self.assertEqual(str(post), '문자열 표현 확인용 제목')


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PostWebViewTests(TestCase):
    """post_list/post_detail/post_new/post_edit 웹 화면 자동 검증 (회귀 방지용)."""

    USERNAME = 'web_test_user'
    PASSWORD = 'web-test-pw-12345'
    OTHER_USERNAME = 'web_test_other'

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username=cls.USERNAME, password=cls.PASSWORD)
        cls.other_user = User.objects.create_user(username=cls.OTHER_USERNAME, password=cls.PASSWORD)
        cls.post = Post.objects.create(author=cls.user, title='웹 테스트 게시물', text='웹 테스트 본문')

    def login(self):
        self.client.login(username=self.USERNAME, password=self.PASSWORD)

    # 수정(Phase 1, 2-1·2-2): 목록·상세도 로그인 사용자 본인 글만 보여준다
    def test_post_list_anonymous_redirects_to_login(self):
        response = self.client.get(reverse('post_list'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(settings.LOGIN_URL))

    def test_post_list_returns_200_and_contains_only_own_titles(self):
        Post.objects.create(author=self.other_user, title='남의 글 제목', text='x')
        self.login()
        response = self.client.get(reverse('post_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)
        self.assertNotContains(response, '남의 글 제목')

    def test_post_detail_returns_200_and_contains_title(self):
        self.login()
        response = self.client.get(reverse('post_detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)

    def test_post_detail_of_other_user_returns_404(self):
        other_post = Post.objects.create(author=self.other_user, title='남의 글', text='x')
        self.login()
        response = self.client.get(reverse('post_detail', args=[other_post.pk]))
        self.assertEqual(response.status_code, 404)

    def test_post_detail_nonexistent_returns_404(self):
        self.login()
        response = self.client.get(reverse('post_detail', args=[999999]))
        self.assertEqual(response.status_code, 404)

    def test_post_new_anonymous_redirects_to_login(self):
        response = self.client.get(reverse('post_new'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(settings.LOGIN_URL))

    def test_post_edit_anonymous_redirects_to_login(self):
        response = self.client.get(reverse('post_edit', args=[self.post.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(settings.LOGIN_URL))

    def test_post_new_authenticated_get_returns_200(self):
        self.login()
        response = self.client.get(reverse('post_new'))
        self.assertEqual(response.status_code, 200)

    def test_post_new_authenticated_post_creates_post_and_redirects(self):
        self.login()
        response = self.client.post(reverse('post_new'), {
            'title': '웹에서 새로 작성',
            'text': '웹에서 새로 작성한 본문',
        })
        created = Post.objects.get(title='웹에서 새로 작성')
        self.assertRedirects(response, reverse('post_detail', args=[created.pk]))
        self.assertEqual(created.author, self.user)
        self.assertIsNotNone(created.published_date)

    def test_post_new_authenticated_post_with_image_sets_image_field(self):
        self.login()
        response = self.client.post(reverse('post_new'), {
            'title': '이미지 포함 웹 작성',
            'text': '이미지 포함 웹 본문',
            'image': make_test_png('web_upload.png'),
        })
        created = Post.objects.get(title='이미지 포함 웹 작성')
        self.assertRedirects(response, reverse('post_detail', args=[created.pk]))
        self.assertTrue(bool(created.image))

    def test_post_edit_authenticated_get_returns_200_with_prefilled_form(self):
        # post_edit의 GET 분기(기존 게시물 instance로 PostForm을 미리 채워 보여주는 경로)를 검증한다.
        self.login()
        response = self.client.get(reverse('post_edit', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)

    # 수정(Phase 1): 기존 test_post_edit_authenticated_post_updates_post_and_reassigns_author는
    # "남의 글을 수정하면 작성자가 편집자로 바뀌는" 동작을 검증했다. 다른 사용자 기록 접근 차단 요구에 맞지 않아
    # 본인 글 수정(작성자 유지)과 남의 글 수정 거부(404)로 바꿨다.
    def test_post_edit_own_post_updates_and_keeps_author(self):
        self.login()
        response = self.client.post(reverse('post_edit', args=[self.post.pk]), {
            'title': '수정된 제목',
            'text': '수정된 본문',
        })
        self.post.refresh_from_db()
        self.assertRedirects(response, reverse('post_detail', args=[self.post.pk]))
        self.assertEqual(self.post.title, '수정된 제목')
        self.assertEqual(self.post.author, self.user)

    def test_post_edit_other_users_post_returns_404_and_keeps_data(self):
        other_post = Post.objects.create(
            author=self.other_user, title='다른 사용자가 작성한 글', text='다른 사용자 본문')
        self.login()
        response = self.client.post(reverse('post_edit', args=[other_post.pk]), {
            'title': '수정 시도', 'text': '수정 시도',
        })
        self.assertEqual(response.status_code, 404)
        other_post.refresh_from_db()
        self.assertEqual(other_post.title, '다른 사용자가 작성한 글')
        self.assertEqual(other_post.author, self.other_user)

    def test_post_delete_own_post_removes_and_redirects(self):
        self.login()
        response = self.client.post(reverse('post_delete', args=[self.post.pk]))
        self.assertRedirects(response, reverse('post_list'))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_post_delete_requires_post_method(self):
        self.login()
        response = self.client.get(reverse('post_delete', args=[self.post.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_post_delete_other_users_post_returns_404(self):
        other_post = Post.objects.create(author=self.other_user, title='남의 글', text='x')
        self.login()
        response = self.client.post(reverse('post_delete', args=[other_post.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Post.objects.filter(pk=other_post.pk).exists())

    def test_post_edit_nonexistent_returns_404_even_when_authenticated(self):
        self.login()
        response = self.client.get(reverse('post_edit', args=[999999]))
        self.assertEqual(response.status_code, 404)


class MonitorConfigApiTests(APITestCase):
    """GET/PATCH /api_root/config/, POST /api_root/config/edge/ (ID 10 기능 A)."""

    CONFIG_URL = '/api_root/config/'
    EDGE_URL = '/api_root/config/edge/'
    CLASSES = ['person', 'bicycle', 'cell phone']

    def setUp(self):
        # 추가(Phase 1, 2-1): 설정·heartbeat API도 토큰 인증 필요
        user = get_user_model().objects.create_user(username='config_user', password='unused-pw')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=user).key)

    def test_anonymous_config_and_heartbeat_return_401(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.CONFIG_URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post(self.EDGE_URL, {}, format='json').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_creates_default_config(self):
        response = self.client.get(self.CONFIG_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['enabled'], True)
        self.assertEqual(response.data['target_classes'], [])
        self.assertEqual(response.data['conf_threshold'], 0.5)
        self.assertEqual(response.data['cooldown_sec'], 0)
        self.assertFalse(response.data['edge_online'])
        self.assertIsNone(response.data['edge_seen_sec'])
        self.assertEqual(MonitorConfig.objects.count(), 1)

    def test_patch_updates_settings(self):
        self.client.post(self.EDGE_URL, {'available_classes': self.CLASSES}, format='json')
        response = self.client.patch(self.CONFIG_URL, {
            'enabled': False, 'target_classes': ['person'], 'conf_threshold': 0.7, 'cooldown_sec': 30,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        config = MonitorConfig.load()
        self.assertFalse(config.enabled)
        self.assertEqual(config.target_classes, ['person'])
        self.assertEqual(config.conf_threshold, 0.7)
        self.assertEqual(config.cooldown_sec, 30)

    def test_patch_conf_threshold_out_of_range_returns_400(self):
        for value in (0.1, 0.95):
            response = self.client.patch(self.CONFIG_URL, {'conf_threshold': value}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(MonitorConfig.load().conf_threshold, 0.5)

    def test_patch_negative_cooldown_returns_400(self):
        response = self.client.patch(self.CONFIG_URL, {'cooldown_sec': -1}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_unknown_target_class_returns_400(self):
        self.client.post(self.EDGE_URL, {'available_classes': self.CLASSES}, format='json')
        response = self.client.patch(self.CONFIG_URL, {'target_classes': ['dragon']}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_target_classes_must_be_string_list(self):
        response = self.client.patch(self.CONFIG_URL, {'target_classes': 'person'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_cannot_change_edge_fields(self):
        self.client.patch(self.CONFIG_URL, {
            'available_classes': ['hacked'], 'edge_last_seen': '2026-01-01T00:00:00Z',
        }, format='json')
        config = MonitorConfig.load()
        self.assertEqual(config.available_classes, [])
        self.assertIsNone(config.edge_last_seen)

    def test_put_updates_all_settings(self):
        # Android는 PATCH를 쓸 수 없어 PUT으로 전체 필드를 보낸다
        response = self.client.put(self.CONFIG_URL, {
            'enabled': False, 'target_classes': [], 'conf_threshold': 0.6, 'cooldown_sec': 5,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        config = MonitorConfig.load()
        self.assertFalse(config.enabled)
        self.assertEqual(config.conf_threshold, 0.6)
        self.assertEqual(config.cooldown_sec, 5)

    def test_edge_heartbeat_records_classes_and_returns_config(self):
        response = self.client.post(self.EDGE_URL, {'available_classes': self.CLASSES}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['available_classes'], self.CLASSES)
        self.assertTrue(response.data['edge_online'])
        self.assertIn('conf_threshold', response.data)
        self.assertIsNotNone(MonitorConfig.load().edge_last_seen)

    def test_edge_heartbeat_without_classes_keeps_previous_classes(self):
        self.client.post(self.EDGE_URL, {'available_classes': self.CLASSES}, format='json')
        self.client.post(self.EDGE_URL, {}, format='json')
        self.assertEqual(MonitorConfig.load().available_classes, self.CLASSES)

    def test_edge_heartbeat_invalid_classes_returns_400(self):
        response = self.client.post(self.EDGE_URL, {'available_classes': [1, 2]}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_edge_offline_after_15_seconds(self):
        config = MonitorConfig.load()
        config.edge_last_seen = timezone.now() - timedelta(seconds=16)
        config.save()
        response = self.client.get(self.CONFIG_URL)
        self.assertFalse(response.data['edge_online'])
        self.assertGreaterEqual(response.data['edge_seen_sec'], 16)


def make_test_clip(name='clip.mp4', size=1000):
    # 보관 정책은 파일 크기만 보므로 실제 영상이 아니어도 된다
    return SimpleUploadedFile(name, b'\0' * size, content_type='video/mp4')


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PostClipTests(APITestCase):
    """clip 업로드, 파일 정리 시그널, 용량 기준 보관 정책 (ID 10 기능 B)."""

    POST_LIST_URL = '/api_root/Post/'

    def setUp(self):
        # 추가(Phase 1, 2-1): 업로드는 토큰 인증, 웹 화면은 같은 사용자로 세션 로그인
        self.user = get_user_model().objects.create_user(username='clip_user', password='unused-pw')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=self.user).key)
        self.client.force_login(self.user)

    def upload(self, title='person', clip=None):
        data = {'title': title, 'text': title + ', ', 'image': make_test_png()}
        if clip is not None:
            data['clip'] = clip
        return self.client.post(self.POST_LIST_URL, data, format='multipart')

    def test_post_with_clip_returns_clip_url(self):
        response = self.upload(clip=make_test_clip())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('/media/blog_clip/', response.data['clip'])
        self.assertTrue(response.data['clip'].endswith('.mp4'))
        self.assertFalse(response.data['clip_expired'])

    def test_post_without_clip_still_works(self):
        response = self.upload()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data['clip'])
        self.assertFalse(response.data['clip_expired'])

    def test_non_mp4_clip_returns_400(self):
        response = self.upload(clip=make_test_clip(name='clip.avi'))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_clip_expired_is_read_only(self):
        response = self.client.post(self.POST_LIST_URL, {
            'title': 't', 'text': 't', 'clip_expired': True,
        }, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.data['clip_expired'])

    @override_settings(CLIP_STORAGE_LIMIT_MB=2500 / (1024 * 1024))
    def test_storage_limit_expires_oldest_clips_first(self):
        for i in range(4):
            self.upload(title='event%d' % i, clip=make_test_clip(size=1000))
        posts = list(Post.objects.order_by('created_date'))
        # 1000바이트 4개 = 4000 > 2500 → 오래된 2개 만료, 최근 2개(2000) 유지
        self.assertEqual([p.clip_expired for p in posts], [True, True, False, False])
        self.assertEqual([bool(p.clip) for p in posts], [False, False, True, True])
        # 게시물·썸네일 이미지는 남는다
        self.assertEqual(Post.objects.count(), 4)
        self.assertTrue(all(p.image for p in posts))

    @override_settings(CLIP_STORAGE_LIMIT_MB=2500 / (1024 * 1024))
    def test_storage_limit_deletes_expired_clip_file(self):
        self.upload(title='old', clip=make_test_clip(size=1000))
        old_path = Post.objects.get(title='old').clip.path
        self.upload(title='new1', clip=make_test_clip(size=1000))
        self.upload(title='new2', clip=make_test_clip(size=1000))
        self.assertFalse(os.path.exists(old_path))

    def test_storage_under_limit_keeps_all_clips(self):
        for i in range(3):
            self.upload(title='event%d' % i, clip=make_test_clip())
        self.assertFalse(Post.objects.filter(clip_expired=True).exists())

    def test_deleting_post_removes_image_and_clip_files(self):
        self.upload(clip=make_test_clip())
        post = Post.objects.get()
        image_path, clip_path = post.image.path, post.clip.path
        self.assertTrue(os.path.exists(image_path) and os.path.exists(clip_path))
        post.delete()
        self.assertFalse(os.path.exists(image_path))
        self.assertFalse(os.path.exists(clip_path))

    def test_web_detail_shows_video_or_expired_message(self):
        self.upload(title='with_clip', clip=make_test_clip())
        post = Post.objects.get(title='with_clip')
        response = self.client.get(reverse('post_detail', kwargs={'pk': post.pk}))
        self.assertContains(response, '<video')
        self.assertContains(response, post.clip.url)

        post.clip.delete(save=False)
        post.clip = ''
        post.clip_expired = True
        post.save()
        response = self.client.get(reverse('post_detail', kwargs={'pk': post.pk}))
        self.assertNotContains(response, '<video')
        self.assertContains(response, '클립 만료됨')

    def test_web_list_shows_clip_badge(self):
        self.upload(title='with_clip', clip=make_test_clip())
        response = self.client.get(reverse('post_list'))
        self.assertContains(response, '▶ 클립')


class TokenAuthTests(APITestCase):
    """추가(Phase 1, 2-1): 보안키(토큰) 발급 POST /api-token-auth/."""

    URL = '/api-token-auth/'

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='token_user', password='token-pw-3591')

    def test_valid_credentials_return_token(self):
        response = self.client.post(self.URL, {'username': 'token_user', 'password': 'token-pw-3591'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['token'], Token.objects.get(user=self.user).key)

    def test_same_user_gets_same_token(self):
        first = self.client.post(self.URL, {'username': 'token_user', 'password': 'token-pw-3591'}).data['token']
        second = self.client.post(self.URL, {'username': 'token_user', 'password': 'token-pw-3591'}).data['token']
        self.assertEqual(first, second)

    def test_wrong_password_returns_400_without_token(self):
        response = self.client.post(self.URL, {'username': 'token_user', 'password': 'wrong'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn('token', response.data)

    def test_issued_token_allows_api_access(self):
        token = self.client.post(self.URL, {'username': 'token_user', 'password': 'token-pw-3591'}).data['token']
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token)
        self.assertEqual(self.client.get('/api_root/images/').status_code, status.HTTP_200_OK)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ImageApiTests(APITestCase):
    """추가(Phase 1, 2-4): 이미지 목록·획득 API (/api_root/images/)."""

    LIST_URL = '/api_root/images/'

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='image_user', password='unused-pw')
        cls.other = User.objects.create_user(username='image_other', password='unused-pw')
        cls.token = Token.objects.create(user=cls.user)
        cls.old = Post.objects.create(author=cls.user, title='이미지 3591 old', text='자료구조', image=make_test_png('old.png'))
        cls.new = Post.objects.create(author=cls.user, title='이미지 3591 new', text='운영체제', image=make_test_png('new.png'))
        cls.no_image = Post.objects.create(author=cls.user, title='이미지 없음', text='x')
        cls.others = Post.objects.create(author=cls.other, title='남의 이미지', text='x', image=make_test_png('o.png'))

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def test_list_returns_only_own_posts_with_images_newest_first(self):
        response = self.client.get(self.LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in response.data], [self.new.pk, self.old.pk])

    def test_list_items_have_id_image_and_file_url(self):
        item = self.client.get(self.LIST_URL).data[0]
        for field in ('id', 'title', 'text', 'created_date', 'image', 'file'):
            self.assertIn(field, item)
        self.assertIn('/media/blog_image/', item['image'])
        self.assertTrue(item['file'].endswith(f'/api_root/images/{self.new.pk}/file/'))

    def test_search_filters_by_title_or_text(self):
        response = self.client.get(self.LIST_URL, {'q': '운영체제'})
        self.assertEqual([item['id'] for item in response.data], [self.new.pk])

    def test_detail_returns_single_image(self):
        response = self.client.get(f'{self.LIST_URL}{self.old.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], self.old.title)

    def test_file_returns_image_bytes(self):
        response = self.client.get(f'{self.LIST_URL}{self.new.pk}/file/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertEqual(b''.join(response.streaming_content), PNG_1X1_BYTES)

    def test_other_users_image_and_post_without_image_return_404(self):
        for pk in (self.others.pk, self.no_image.pk):
            self.assertEqual(self.client.get(f'{self.LIST_URL}{pk}/').status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(self.client.get(f'{self.LIST_URL}{pk}/file/').status_code, status.HTTP_404_NOT_FOUND)

    def test_anonymous_and_wrong_token_return_401(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.LIST_URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(f'{self.LIST_URL}{self.new.pk}/file/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + '0' * 40)
        self.assertEqual(self.client.get(self.LIST_URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_images_api_is_read_only(self):
        response = self.client.post(self.LIST_URL, {'title': 'x', 'text': 'x'})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.delete(f'{self.LIST_URL}{self.new.pk}/').status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


# ---------------------------------------------------------------------------
# 추가(Phase 2, F1): 공부 세션 API
# ---------------------------------------------------------------------------

def make_jpeg(name='frame.jpg'):
    # 1x1 JPEG 대신 PNG 바이트를 써도 서버는 그대로 저장·전달만 한다
    return SimpleUploadedFile(name, PNG_1X1_BYTES, content_type='image/jpeg')


def report(total=100.0, study=70.0, phone=20.0, away=10.0, unavailable=0.0, state='STUDYING', **extra):
    data = {
        'state': state, 'total_sec': total, 'study_sec': study, 'phone_sec': phone, 'away_sec': away,
        'unavailable_sec': unavailable, 'phone_count': 1, 'away_count': 1, 'longest_study_sec': 40.0,
        'timeline': [['STUDYING', 0, 30], ['PHONE', 30, 50], ['STUDYING', 50, 90], ['AWAY', 90, 100]],
        'started_at': '2026-12-03T10:00:00+09:00',
    }
    data.update(extra)
    return data


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class StudySessionApiTests(APITestCase):
    URL = '/api_root/sessions/'

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='study_user', password='unused-pw')
        cls.other = User.objects.create_user(username='study_other', password='unused-pw')
        cls.token = Token.objects.create(user=cls.user)
        cls.other_token = Token.objects.create(user=cls.other)

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def start(self, subject='자료구조', title='기말 대비 3591'):
        return self.client.post(self.URL, {'subject': subject, 'title': title}, format='json')

    def live(self, pk, data=None, image=None):
        payload = dict(data or report())
        if image is not None:
            payload = {k: (json.dumps(v) if isinstance(v, list) else v) for k, v in payload.items()}
            payload['image'] = image
            return self.client.post(f'{self.URL}{pk}/live/', payload, format='multipart')
        return self.client.post(f'{self.URL}{pk}/live/', payload, format='json')

    def set_edge_seen(self, session, seconds_ago):
        StudySession.objects.filter(pk=session).update(last_edge_update=timezone.now() - timedelta(seconds=seconds_ago))

    # --- 시작 ---
    def test_start_creates_ready_session(self):
        response = self.start()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'READY')
        self.assertEqual(response.data['subject'], '자료구조')
        self.assertEqual(StudySession.objects.get().user, self.user)

    def test_second_start_while_active_returns_409(self):
        first = self.start().data['id']
        response = self.start(title='두 번째')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['session']['id'], first)
        self.assertEqual(StudySession.objects.count(), 1)

    def test_start_requires_subject_and_title(self):
        self.assertEqual(self.start(subject='  ').status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.start(title='').status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_cannot_set_measurements_on_create(self):
        response = self.client.post(self.URL, {'subject': 's', 'title': 't', 'study_sec': 9999, 'status': 'DONE'},
                                    format='json')
        self.assertEqual(response.data['study_sec'], 0)
        self.assertEqual(response.data['status'], 'READY')

    # --- Edge polling ---
    def test_edge_poll_records_connection_and_returns_active_session_and_settings(self):
        pk = self.start().data['id']
        response = self.client.post('/api_root/edge/poll/', {'camera_ok': True}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['session']['id'], pk)
        self.assertEqual(response.data['settings']['phone_threshold_sec'], 10)
        self.assertEqual(response.data['settings']['away_threshold_sec'], 30)
        self.assertTrue(response.data['settings']['edge_online'])
        active = self.client.get(f'{self.URL}active/').data
        self.assertTrue(active['edge_online'])
        self.assertTrue(active['camera_ok'])

    def test_edge_poll_without_session_returns_null(self):
        response = self.client.post('/api_root/edge/poll/', {}, format='json')
        self.assertIsNone(response.data['session'])

    def test_active_without_session_returns_null(self):
        self.assertIsNone(self.client.get(f'{self.URL}active/').data['session'])

    # --- 실시간 보고 ---
    def test_first_live_report_starts_running_and_saves_values(self):
        pk = self.start().data['id']
        response = self.live(pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['stop_requested'])
        session = StudySession.objects.get(pk=pk)
        self.assertEqual(session.status, 'RUNNING')
        self.assertEqual(session.study_sec, 70.0)
        self.assertEqual(session.current_state, 'STUDYING')
        self.assertEqual(len(session.timeline), 4)
        self.assertIsNotNone(session.started_at)
        self.assertEqual(self.client.get(f'{self.URL}{pk}/').data['study_ratio'], 70.0)

    def test_live_report_keeps_edge_online_and_camera_state(self):
        pk = self.start().data['id']
        self.live(pk)
        active = self.client.get(f'{self.URL}active/').data
        self.assertTrue(active['edge_online'])
        self.assertTrue(active['camera_ok'])
        self.assertTrue(active['session']['edge_online'])
        self.live(pk, report(state='UNAVAILABLE', study=60, unavailable=10))
        self.assertFalse(self.client.get(f'{self.URL}active/').data['camera_ok'])

    def test_live_rejects_times_that_do_not_add_up(self):
        pk = self.start().data['id']
        response = self.live(pk, report(total=100, study=80, phone=20, away=10))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_live_rejects_longest_longer_than_study(self):
        pk = self.start().data['id']
        self.assertEqual(self.live(pk, report(longest_study_sec=71)).status_code, status.HTTP_400_BAD_REQUEST)

    def test_live_rejects_bad_timeline(self):
        pk = self.start().data['id']
        for bad in ([['SLEEPING', 0, 10]], [['STUDYING', 10, 5]], [['STUDYING', 0, 50], ['PHONE', 40, 60]]):
            self.assertEqual(self.live(pk, report(timeline=bad)).status_code, status.HTTP_400_BAD_REQUEST)

    def test_live_preview_is_saved_and_served_only_to_owner(self):
        pk = self.start().data['id']
        self.assertEqual(self.live(pk, image=make_jpeg()).status_code, status.HTTP_200_OK)
        self.live(pk, image=make_jpeg('second.jpg'))  # 덮어쓰기
        session = StudySession.objects.get(pk=pk)
        self.assertTrue(session.preview)
        preview = self.client.get(f'{self.URL}{pk}/preview/')
        self.assertEqual(preview.status_code, status.HTTP_200_OK)
        self.assertEqual(preview['Content-Type'], 'image/jpeg')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.other_token.key)
        self.assertEqual(self.client.get(f'{self.URL}{pk}/preview/').status_code, status.HTTP_404_NOT_FOUND)

    def test_other_user_cannot_read_or_report_session(self):
        pk = self.start().data['id']
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.other_token.key)
        self.assertEqual(self.client.get(f'{self.URL}{pk}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.live(pk).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.post(f'{self.URL}{pk}/stop/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(self.URL).data, [])

    # --- 종료 ---
    def test_stop_with_online_edge_then_finish_publishes_one_record(self):
        pk = self.start().data['id']
        self.live(pk)
        stop = self.client.post(f'{self.URL}{pk}/stop/')
        self.assertEqual(stop.data['status'], 'STOPPING')
        self.assertTrue(self.live(pk).data['stop_requested'])  # Edge가 다음 보고에서 종료 요청을 받음
        final = report(total=120, study=80, phone=20, away=20, state='')
        payload = {k: (json.dumps(v) if isinstance(v, list) else v) for k, v in final.items()}
        payload['image'] = make_jpeg('thumb.jpg')
        response = self.client.post(f'{self.URL}{pk}/finish/', payload, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        session = StudySession.objects.get(pk=pk)
        self.assertEqual(session.status, 'DONE')
        self.assertEqual(session.total_sec, 120)
        self.assertIsNotNone(session.ended_at)
        post = session.post
        self.assertEqual(post.title, '[자료구조] 기말 대비 3591')
        self.assertIn('순공부 1분 20초 (66.7%)', post.text)
        self.assertTrue(post.image)
        # 같은 종료 보고가 다시 와도 게시물은 1건
        again = self.client.post(f'{self.URL}{pk}/finish/', report(total=999, study=999, phone=0, away=0, longest_study_sec=1), format='json')
        self.assertEqual(again.status_code, status.HTTP_200_OK)
        self.assertEqual(Post.objects.filter(author=self.user).count(), 1)
        self.assertEqual(StudySession.objects.get(pk=pk).total_sec, 120)
        # 기록 게시물은 이미지 API에도 나온다 (2-4)
        images = self.client.get('/api_root/images/').data
        self.assertEqual([item['id'] for item in images], [post.pk])

    def test_stop_before_edge_starts_cancels(self):
        pk = self.start().data['id']
        response = self.client.post(f'{self.URL}{pk}/stop/')
        self.assertEqual(response.data['status'], 'CANCELLED')
        self.assertIsNone(self.client.get(f'{self.URL}active/').data['session'])
        self.assertEqual(self.start().status_code, status.HTTP_201_CREATED)  # 다시 시작 가능

    def test_stop_with_offline_edge_finalizes_and_counts_gap_as_unavailable(self):
        pk = self.start().data['id']
        self.live(pk)  # total 100초까지 보고
        StudySession.objects.filter(pk=pk).update(started_at=timezone.now() - timedelta(seconds=160))
        self.set_edge_seen(pk, 60)  # 60초 전부터 Edge 끊김
        response = self.client.post(f'{self.URL}{pk}/stop/')
        self.assertEqual(response.data['status'], 'DONE')
        session = StudySession.objects.get(pk=pk)
        self.assertAlmostEqual(session.total_sec, 160, delta=2)
        self.assertAlmostEqual(session.unavailable_sec, 60, delta=2)
        self.assertEqual(session.timeline[-1][0], 'UNAVAILABLE')
        self.assertAlmostEqual(session.study_sec + session.phone_sec + session.away_sec + session.unavailable_sec,
                               session.total_sec, delta=0.01)
        self.assertIsNotNone(session.post)

    def test_anonymous_requests_are_rejected(self):
        self.client.credentials()
        self.assertEqual(self.start().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post('/api_root/edge/poll/', {}).status_code, status.HTTP_401_UNAUTHORIZED)


class UserSettingsApiTests(APITestCase):
    URL = '/api_root/settings/'

    def setUp(self):
        user = get_user_model().objects.create_user(username='settings_user', password='unused-pw')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=user).key)

    def test_get_returns_defaults(self):
        data = self.client.get(self.URL).data
        self.assertEqual((data['daily_goal_min'], data['phone_threshold_sec'], data['away_threshold_sec']), (300, 10, 30))
        self.assertTrue(data['phone_alert'])

    def test_settings_include_real_storage_and_username(self):
        data = self.client.get(self.URL).data
        self.assertEqual(data['username'], 'settings_user')
        self.assertEqual((data['video_storage_used_bytes'], data['video_count']), (0, 0))
        self.assertGreater(data['video_storage_limit_bytes'], 0)
        self.assertIsNone(data['edge_seen_sec'])

    def test_put_updates_and_validates_ranges(self):
        response = self.client.put(self.URL, {'daily_goal_min': 240, 'phone_threshold_sec': 5,
                                              'away_threshold_sec': 60, 'phone_alert': False}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(self.URL).data['phone_threshold_sec'], 5)
        bad = self.client.put(self.URL, {'daily_goal_min': 240, 'phone_threshold_sec': 1,
                                         'away_threshold_sec': 60, 'phone_alert': True}, format='json')
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------------------------
# 추가(Phase 3, F2): 세션 영상 조각 업로드·Range 재생·보관 정책·기록 관리
# ---------------------------------------------------------------------------

TEST_PRIVATE_ROOT = tempfile.mkdtemp(prefix='studylens_test_private_')
VIDEO_BYTES = bytes(range(256)) * 40  # 10,240바이트 가짜 영상 (서버는 내용을 해석하지 않음)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT, PRIVATE_MEDIA_ROOT=TEST_PRIVATE_ROOT)
class SessionVideoTests(APITestCase):
    URL = '/api_root/sessions/'

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='video_user', password='unused-pw')
        cls.other = User.objects.create_user(username='video_other', password='unused-pw')
        cls.token = Token.objects.create(user=cls.user)
        cls.other_token = Token.objects.create(user=cls.other)

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def finished_session(self, subject='자료구조', title='F2 영상 3591'):
        pk = self.client.post(self.URL, {'subject': subject, 'title': title}, format='json').data['id']
        final = report(state='')
        payload = {k: (json.dumps(v) if isinstance(v, list) else v) for k, v in final.items()}
        payload['image'] = make_jpeg('end.jpg')
        self.client.post(f'{self.URL}{pk}/finish/', payload, format='multipart')
        return pk

    def chunk(self, pk, offset, data):
        return self.client.post(f'{self.URL}{pk}/video/chunk/',
                                {'offset': offset, 'chunk': SimpleUploadedFile('c.bin', data)}, format='multipart')

    def upload_all(self, pk, data=VIDEO_BYTES, chunk_size=4096, duration=100.0):
        self.assertEqual(self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(data)}, format='json').data['received'], 0)
        for offset in range(0, len(data), chunk_size):
            self.assertEqual(self.chunk(pk, offset, data[offset:offset + chunk_size]).status_code, 200)
        return self.client.post(f'{self.URL}{pk}/video/complete/',
                                {'duration_sec': duration, 'image': make_jpeg('thumb.jpg')}, format='multipart')

    # --- 조각 업로드 ---
    def test_chunked_upload_completes_and_reports_progress(self):
        pk = self.finished_session()
        self.assertEqual(self.client.get(f'{self.URL}{pk}/').data['upload_status'], 'NONE')
        self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(VIDEO_BYTES)}, format='json')
        self.chunk(pk, 0, VIDEO_BYTES[:4096])
        mid = self.client.get(f'{self.URL}{pk}/').data
        self.assertEqual(mid['upload_status'], 'UPLOADING')
        self.assertEqual(mid['upload_progress'], 40.0)
        self.assertIsNone(mid['video_url'])
        for offset in range(4096, len(VIDEO_BYTES), 4096):
            self.chunk(pk, offset, VIDEO_BYTES[offset:offset + 4096])
        done = self.client.post(f'{self.URL}{pk}/video/complete/', {'duration_sec': 100.0}, format='multipart').data
        self.assertEqual(done['upload_status'], 'DONE')
        self.assertEqual(done['upload_progress'], 100.0)
        self.assertEqual(done['video_size'], len(VIDEO_BYTES))
        self.assertTrue(done['video_url'].endswith(f'/api_root/sessions/{pk}/video/'))
        session = StudySession.objects.get(pk=pk)
        self.assertTrue(os.path.exists(os.path.join(TEST_PRIVATE_ROOT, session.video_path)))
        self.assertFalse(session.video_path.startswith('/'))

    def test_misaligned_or_duplicate_chunk_returns_409_with_received(self):
        pk = self.finished_session()
        self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(VIDEO_BYTES)}, format='json')
        self.chunk(pk, 0, VIDEO_BYTES[:4096])
        duplicate = self.chunk(pk, 0, VIDEO_BYTES[:4096])  # 재전송된 같은 조각
        self.assertEqual(duplicate.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(duplicate.data['received'], 4096)
        gap = self.chunk(pk, 8192, VIDEO_BYTES[8192:])
        self.assertEqual(gap.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(StudySession.objects.get(pk=pk).upload_received, 4096)

    def test_resume_after_interruption_continues_from_received(self):
        pk = self.finished_session()
        self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(VIDEO_BYTES)}, format='json')
        self.chunk(pk, 0, VIDEO_BYTES[:4096])
        # Edge 재시작 → 다시 init하면 받은 곳부터
        resumed = self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(VIDEO_BYTES)}, format='json')
        self.assertEqual(resumed.data['received'], 4096)
        self.chunk(pk, 4096, VIDEO_BYTES[4096:])
        self.assertEqual(self.client.post(f'{self.URL}{pk}/video/complete/', {}, format='multipart').status_code, 200)
        path = os.path.join(TEST_PRIVATE_ROOT, StudySession.objects.get(pk=pk).video_path)
        with open(path, 'rb') as f:
            self.assertEqual(f.read(), VIDEO_BYTES)

    def test_complete_before_all_bytes_returns_409(self):
        pk = self.finished_session()
        self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(VIDEO_BYTES)}, format='json')
        self.chunk(pk, 0, VIDEO_BYTES[:4096])
        response = self.client.post(f'{self.URL}{pk}/video/complete/', {}, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(StudySession.objects.get(pk=pk).upload_status, 'UPLOADING')

    def test_complete_is_idempotent_and_replaces_thumbnail(self):
        pk = self.finished_session()
        old_image = StudySession.objects.get(pk=pk).post.image.name
        self.assertEqual(self.upload_all(pk).status_code, 200)
        post = StudySession.objects.get(pk=pk).post
        self.assertNotEqual(post.image.name, old_image)  # 영상에서 뽑은 썸네일로 교체
        again = self.client.post(f'{self.URL}{pk}/video/complete/', {}, format='multipart')
        self.assertEqual(again.status_code, 200)
        self.assertEqual(Post.objects.filter(author=self.user).count(), 1)  # 세션당 게시물 1건 유지
        self.assertTrue(self.client.get(f'{self.URL}{pk}/').data['thumbnail_url'].endswith(f'/api_root/images/{post.pk}/file/'))

    # --- Range 재생 ---
    def test_video_supports_range_requests(self):
        pk = self.finished_session()
        self.upload_all(pk)
        url = f'{self.URL}{pk}/video/'
        partial = self.client.get(url, HTTP_RANGE='bytes=100-199')
        self.assertEqual(partial.status_code, 206)
        self.assertEqual(partial['Content-Range'], f'bytes 100-199/{len(VIDEO_BYTES)}')
        self.assertEqual(partial.content, VIDEO_BYTES[100:200])
        tail = self.client.get(url, HTTP_RANGE='bytes=-24')
        self.assertEqual(tail.content, VIDEO_BYTES[-24:])
        open_ended = self.client.get(url, HTTP_RANGE='bytes=10000-')
        self.assertEqual(open_ended.status_code, 206)
        self.assertEqual(open_ended.content, VIDEO_BYTES[10000:])
        full = self.client.get(url)
        self.assertEqual(full.status_code, 200)
        self.assertEqual(full['Accept-Ranges'], 'bytes')
        self.assertEqual(b''.join(full.streaming_content), VIDEO_BYTES)
        self.assertEqual(self.client.get(url, HTTP_RANGE=f'bytes={len(VIDEO_BYTES)}-').status_code, 416)

    def test_video_is_private(self):
        pk = self.finished_session()
        self.upload_all(pk)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.other_token.key)
        self.assertEqual(self.client.get(f'{self.URL}{pk}/video/').status_code, 404)
        self.assertEqual(self.client.post(f'{self.URL}{pk}/video/init/', {'size': 10}, format='json').status_code, 404)
        self.client.credentials()
        self.assertEqual(self.client.get(f'{self.URL}{pk}/video/').status_code, 401)

    # --- 보관 정책 ---
    @override_settings(VIDEO_STORAGE_LIMIT_MB=15000 / (1024 * 1024))
    def test_storage_limit_expires_oldest_videos(self):
        first = self.finished_session(title='첫 번째')
        self.upload_all(first)
        second = self.finished_session(title='두 번째')
        self.upload_all(second)  # 10,240 × 2 = 20,480 > 15,000 → 오래된 첫 번째 만료
        old = StudySession.objects.get(pk=first)
        self.assertEqual(old.upload_status, 'EXPIRED')
        self.assertIsNotNone(old.post)  # 기록·썸네일 유지
        self.assertEqual(self.client.get(f'{self.URL}{first}/video/').status_code, 404)
        self.assertEqual(StudySession.objects.get(pk=second).upload_status, 'DONE')

    # --- 기록 관리 ---
    def test_edit_title_and_subject_updates_post_title_only(self):
        pk = self.finished_session()
        response = self.client.put(f'{self.URL}{pk}/', {'subject': '운영체제', 'title': '수정한 제목 3591',
                                                         'study_sec': 1}, format='json')
        self.assertEqual(response.status_code, 200)
        session = StudySession.objects.get(pk=pk)
        self.assertEqual((session.subject, session.title), ('운영체제', '수정한 제목 3591'))
        self.assertEqual(session.study_sec, 70.0)  # 측정값은 수정 불가
        self.assertEqual(session.post.title, '[운영체제] 수정한 제목 3591')

    def test_delete_removes_session_post_and_files(self):
        pk = self.finished_session()
        self.upload_all(pk)
        session = StudySession.objects.get(pk=pk)
        video_file = os.path.join(TEST_PRIVATE_ROOT, session.video_path)
        image_file = session.post.image.path
        self.assertEqual(self.client.delete(f'{self.URL}{pk}/').status_code, 204)
        self.assertFalse(StudySession.objects.filter(pk=pk).exists())
        self.assertFalse(Post.objects.filter(author=self.user).exists())
        self.assertFalse(os.path.exists(video_file))
        self.assertFalse(os.path.exists(image_file))

    def test_cannot_delete_active_session_or_others(self):
        pk = self.client.post(self.URL, {'subject': 's', 'title': 't'}, format='json').data['id']
        self.assertEqual(self.client.delete(f'{self.URL}{pk}/').status_code, status.HTTP_409_CONFLICT)
        self.client.post(f'{self.URL}{pk}/stop/')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.other_token.key)
        self.assertEqual(self.client.delete(f'{self.URL}{pk}/').status_code, 404)

    def test_list_filters_by_subject_date_and_query_and_hides_cancelled(self):
        a = self.finished_session(subject='자료구조', title='트리 복습 3591')
        b = self.finished_session(subject='운영체제', title='스케줄링 3591')
        cancelled = self.client.post(self.URL, {'subject': '자료구조', 'title': '취소'}, format='json').data['id']
        self.client.post(f'{self.URL}{cancelled}/stop/')
        ids = lambda params: [item['id'] for item in self.client.get(self.URL, params).data]
        self.assertEqual(set(ids({})), {a, b})
        self.assertEqual(ids({'subject': '운영체제'}), [b])
        self.assertEqual(ids({'q': '트리'}), [a])
        from zoneinfo import ZoneInfo
        today = timezone.now().astimezone(ZoneInfo('Asia/Seoul')).date().isoformat()
        self.assertEqual(set(ids({'date': today})), {a, b})
        self.assertEqual(ids({'date': '2000-01-01'}), [])
        self.assertEqual(ids({'date': 'not-a-date'}), [])

    def test_retry_request_is_delivered_to_edge_poll(self):
        pk = self.finished_session()
        session = StudySession.objects.get(pk=pk)
        self.assertEqual(self.client.post('/api_root/edge/poll/', {}, format='json').data['retry_uploads'], [])
        self.client.post(f'{self.URL}{pk}/video/retry/')
        self.assertEqual(self.client.post('/api_root/edge/poll/', {}, format='json').data['retry_uploads'], [session.uuid.hex])
        self.upload_all(pk)
        self.assertEqual(self.client.post('/api_root/edge/poll/', {}, format='json').data['retry_uploads'], [])

    def test_session_without_video_is_not_reported_as_stalled(self):
        # TS-05: 영상 녹화 기능 이전 세션·녹화 실패 세션은 "업로드 대기"가 아니라 영상 없음
        pk = self.finished_session()  # 종료 보고에 has_video 없음
        StudySession.objects.filter(pk=pk).update(ended_at=timezone.now() - timedelta(seconds=200))
        data = self.client.get(f'{self.URL}{pk}/').data
        self.assertFalse(data['video_expected'])
        self.assertFalse(data['upload_stalled'])

    def test_upload_stalled_flags(self):
        pk = self.finished_session()
        StudySession.objects.filter(pk=pk).update(ended_at=timezone.now() - timedelta(seconds=200), video_expected=True)
        self.assertTrue(self.client.get(f'{self.URL}{pk}/').data['upload_stalled'])  # 종료 후 업로드 시작 안 됨
        self.client.post(f'{self.URL}{pk}/video/init/', {'size': len(VIDEO_BYTES)}, format='json')
        self.assertFalse(self.client.get(f'{self.URL}{pk}/').data['upload_stalled'])
        StudySession.objects.filter(pk=pk).update(upload_updated_at=timezone.now() - timedelta(seconds=40))
        self.assertTrue(self.client.get(f'{self.URL}{pk}/').data['upload_stalled'])  # 업로드 멈춤


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT, PRIVATE_MEDIA_ROOT=TEST_PRIVATE_ROOT)
class RecordWebTests(TestCase):
    """추가(Phase 3, F2): 웹 공부 기록 목록·상세·수정·삭제."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='web_record_user', password='pw-3591-web')
        cls.other = User.objects.create_user(username='web_record_other', password='pw-3591-web')
        cls.session = StudySession.objects.create(
            user=cls.user, subject='자료구조', title='웹 기록 3591', status=StudySession.DONE,
            total_sec=100, study_sec=70, phone_sec=20, away_sec=10, phone_count=1, away_count=1,
            longest_study_sec=40, timeline=[['STUDYING', 0, 30], ['PHONE', 30, 50], ['STUDYING', 50, 90], ['AWAY', 90, 100]])
        cls.others = StudySession.objects.create(user=cls.other, subject='남의 과목', title='남의 기록', status=StudySession.DONE)

    def setUp(self):
        self.client.login(username='web_record_user', password='pw-3591-web')

    def test_list_shows_only_own_records_and_filters(self):
        response = self.client.get(reverse('record_list'))
        self.assertContains(response, '웹 기록 3591')
        self.assertNotContains(response, '남의 기록')
        self.assertNotContains(self.client.get(reverse('record_list'), {'subject': '운영체제'}), '웹 기록 3591')
        self.assertContains(self.client.get(reverse('record_list'), {'q': '웹 기록'}), '웹 기록 3591')

    def test_detail_shows_events_with_seek_positions(self):
        response = self.client.get(reverse('record_detail', args=[self.session.pk]))
        self.assertContains(response, 'data-start="30')   # 휴대폰 감지 30초
        self.assertContains(response, 'data-start="90')   # 자리 비움 90초
        self.assertContains(response, '감지 이벤트 <span class="count">2</span>', html=False)
        self.assertNotContains(response, '<video')         # 아직 영상 없음
        self.assertEqual(self.client.get(reverse('record_detail', args=[self.others.pk])).status_code, 404)

    def test_edit_and_delete(self):
        self.client.post(reverse('record_detail', args=[self.session.pk]), {'subject': '운영체제', 'title': '고친 제목 3591'})
        self.session.refresh_from_db()
        self.assertEqual(self.session.title, '고친 제목 3591')
        self.client.post(reverse('record_delete', args=[self.session.pk]))
        self.assertFalse(StudySession.objects.filter(pk=self.session.pk).exists())

    def test_anonymous_redirects_to_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('record_list')).status_code, 302)


# ---------------------------------------------------------------------------
# 추가(Phase 4, F3): 통계 — 손으로 합산한 값과 API 결과 비교
# ---------------------------------------------------------------------------

def kst(*args):
    from zoneinfo import ZoneInfo
    import datetime as _dt
    return _dt.datetime(*args, tzinfo=ZoneInfo('Asia/Seoul'))


class StatsApiTests(APITestCase):
    """기간: 2026-11-23(월) ~ 11-29(일) 주. 세션 값과 기대값은 주석으로 직접 계산."""

    URL = '/api_root/stats/'

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='stats_user', password='unused-pw')
        cls.other = User.objects.create_user(username='stats_other', password='unused-pw')
        cls.token = Token.objects.create(user=cls.user)
        done = StudySession.DONE
        # S1 11-24 09:30, 자료구조: 공부 0~1800·2200~3400 (=3000), 휴대폰 400(2회), 자리 비움 200(1회)
        cls.s1 = StudySession.objects.create(
            user=cls.user, subject='자료구조', title='S1 3591', status=done, started_at=kst(2026, 11, 24, 9, 30),
            total_sec=3600, study_sec=3000, phone_sec=400, away_sec=200, phone_count=2, away_count=1,
            longest_study_sec=1800,
            timeline=[['STUDYING', 0, 1800], ['PHONE', 1800, 2200], ['STUDYING', 2200, 3400], ['AWAY', 3400, 3600]])
        # S2 11-24 23:50 (자정을 넘김), 운영체제: 공부 1200 → 23시 600초 + 0시 600초, 날짜는 시작일 11-24
        cls.s2 = StudySession.objects.create(
            user=cls.user, subject='운영체제', title='S2 3591', status=done, started_at=kst(2026, 11, 24, 23, 50),
            total_sec=1200, study_sec=1200, longest_study_sec=1200, timeline=[['STUDYING', 0, 1200]])
        # S3 11-27 14:00, 자료구조: 공부 600+300=900, 휴대폰 300(1), 자리 비움 300(1), 측정 불가 300
        cls.s3 = StudySession.objects.create(
            user=cls.user, subject='자료구조', title='S3 3591', status=done, started_at=kst(2026, 11, 27, 14, 0),
            total_sec=1800, study_sec=900, phone_sec=300, away_sec=300, unavailable_sec=300, phone_count=1,
            away_count=1, longest_study_sec=600,
            timeline=[['STUDYING', 0, 600], ['PHONE', 600, 900], ['STUDYING', 900, 1200], ['AWAY', 1200, 1500],
                      ['UNAVAILABLE', 1500, 1800]])
        # S4 이전 주 11-18: 공부 2000
        StudySession.objects.create(user=cls.user, subject='네트워크', title='S4', status=done,
                                    started_at=kst(2026, 11, 18, 10, 0), total_sec=2500, study_sec=2000,
                                    away_sec=500, away_count=1, longest_study_sec=2000,
                                    timeline=[['STUDYING', 0, 2000], ['AWAY', 2000, 2500]])
        # 제외 대상: 측정 중 세션, 취소 세션, 다른 사용자
        StudySession.objects.create(user=cls.user, subject='x', title='running', status=StudySession.RUNNING,
                                    started_at=kst(2026, 11, 25, 10, 0), total_sec=999, study_sec=999)
        StudySession.objects.create(user=cls.user, subject='x', title='cancelled', status=StudySession.CANCELLED,
                                    started_at=kst(2026, 11, 25, 11, 0))
        StudySession.objects.create(user=cls.other, subject='x', title='other', status=done,
                                    started_at=kst(2026, 11, 25, 12, 0), total_sec=500, study_sec=500)

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def get(self, **params):
        response = self.client.get(self.URL, params)
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def test_week_totals_match_hand_sum(self):
        data = self.get(period='week', date='2026-11-26')
        self.assertEqual((data['start'], data['end']), ('2026-11-23', '2026-11-29'))
        t = data['totals']
        self.assertEqual(t['study_sec'], 5100)        # 3000 + 1200 + 900
        self.assertEqual(t['total_sec'], 6600)        # 3600 + 1200 + 1800
        self.assertEqual((t['phone_sec'], t['phone_count']), (700, 3))
        self.assertEqual((t['away_sec'], t['away_count']), (500, 2))
        self.assertEqual(t['unavailable_sec'], 300)
        self.assertEqual(t['session_count'], 3)
        self.assertEqual(t['study_ratio'], 77.3)      # 5100 / 6600
        self.assertEqual(t['longest_study_sec'], 1800)
        self.assertEqual(t['daily_avg_study_sec'], 728.6)  # 지난 주 → 7일로 나눔
        self.assertFalse(data['empty'])

    def test_days_subjects_and_previous_period(self):
        data = self.get(period='week', date='2026-11-23')
        by_date = {d['date']: d for d in data['days']}
        self.assertEqual(len(data['days']), 7)
        self.assertEqual((by_date['2026-11-24']['study_sec'], by_date['2026-11-24']['total_sec']), (4200, 4800))
        self.assertEqual(by_date['2026-11-24']['excluded_sec'], 600)
        self.assertEqual(by_date['2026-11-25']['study_sec'], 0)   # 측정 중·취소·남의 세션 제외
        self.assertEqual(by_date['2026-11-27']['study_ratio'], 50.0)
        subjects = [(s['subject'], s['study_sec'], s['share']) for s in data['by_subject']]
        self.assertEqual(subjects, [('자료구조', 3900, 76.5), ('운영체제', 1200, 23.5)])
        self.assertEqual(data['previous']['study_sec'], 2000)
        self.assertEqual((data['previous']['change_sec'], data['previous']['change_pct']), (3100, 155.0))

    def test_hourly_pattern_splits_study_segments_by_clock_hour(self):
        hourly = self.get(period='week', date='2026-11-23')['hourly']
        self.assertEqual(hourly[9], 1800)    # S1 09:30~10:00
        self.assertEqual(hourly[10], 1200)   # S1 10:06:40~10:26:40
        self.assertEqual(hourly[23], 600)    # S2 23:50~24:00
        self.assertEqual(hourly[0], 600)     # S2 00:00~00:10 (자정 넘김)
        self.assertEqual(hourly[14], 900)    # S3 14:00~14:10 + 14:15~14:20
        self.assertEqual(sum(hourly), 5100)  # 시간대 합 = 순공부 합

    def test_day_and_month_periods(self):
        day = self.get(period='day', date='2026-11-24')
        self.assertEqual((day['totals']['study_sec'], day['totals']['session_count']), (4200, 2))
        self.assertEqual(day['previous']['start'], '2026-11-23')
        month = self.get(period='month', date='2026-11-10')
        self.assertEqual((month['start'], month['end']), ('2026-11-01', '2026-11-30'))
        self.assertEqual(month['totals']['study_sec'], 7100)  # S4 포함
        self.assertEqual(len(month['days']), 30)

    def test_goal_rate_follows_goal_setting(self):
        data = self.get(period='week', date='2026-11-23')
        self.assertEqual(data['goal']['daily_goal_min'], 300)
        by_date = {d['date']: d for d in data['days']}
        self.assertEqual(by_date['2026-11-24']['goal_rate'], 23.3)  # 4200 / 18000
        self.assertEqual(data['goal']['days_met'], 0)
        self.client.put('/api_root/settings/', {'daily_goal_min': 60, 'phone_threshold_sec': 10,
                                                'away_threshold_sec': 30, 'phone_alert': True}, format='json')
        data = self.get(period='week', date='2026-11-23')
        by_date = {d['date']: d for d in data['days']}
        self.assertEqual(by_date['2026-11-24']['goal_rate'], 100.0)  # 목표 초과는 100%
        self.assertEqual(by_date['2026-11-27']['goal_rate'], 25.0)   # 900 / 3600
        self.assertEqual(data['goal']['days_met'], 1)

    def test_empty_period(self):
        data = self.get(period='week', date='2026-10-01')
        self.assertTrue(data['empty'])
        self.assertEqual(data['totals']['study_sec'], 0)
        self.assertEqual(data['totals']['study_ratio'], 0.0)
        self.assertEqual(data['by_subject'], [])
        self.assertEqual(sum(data['hourly']), 0)
        self.assertIsNone(data['previous']['change_pct'])

    def test_delete_and_edit_are_reflected(self):
        self.client.delete(f'/api_root/sessions/{self.s3.pk}/')
        data = self.get(period='week', date='2026-11-23')
        self.assertEqual(data['totals']['study_sec'], 4200)
        self.client.put(f'/api_root/sessions/{self.s2.pk}/', {'subject': '자료구조', 'title': 'S2'}, format='json')
        subjects = self.get(period='week', date='2026-11-23')['by_subject']
        self.assertEqual([(s['subject'], s['study_sec']) for s in subjects], [('자료구조', 4200)])

    def test_calendar_covers_twelve_weeks(self):
        data = self.get(period='week', date='2026-11-23')
        self.assertEqual(len(data['calendar']), 84)
        self.assertEqual(data['calendar'][-1]['date'], '2026-11-29')
        cal = {c['date']: c['study_sec'] for c in data['calendar']}
        self.assertEqual((cal['2026-11-24'], cal['2026-11-18']), (4200, 2000))

    def test_invalid_params_and_auth(self):
        self.assertEqual(self.client.get(self.URL, {'period': 'year'}).status_code, 400)
        self.assertEqual(self.client.get(self.URL, {'date': '2026-13-40'}).status_code, 400)
        self.client.credentials()
        self.assertEqual(self.client.get(self.URL).status_code, 401)

    def test_web_stats_page_shows_same_numbers(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('stats_page'), {'period': 'week', 'date': '2026-11-23'})
        self.assertContains(response, '1시간 25분')   # 5100초
        self.assertContains(response, '77.3%')
        self.assertContains(response, '자료구조')

    # 추가(Phase 5): 이전 기간 대비 표시 (11/23 주 5100초, 이전 주 2000초 → +155.0%, +51분 40초)
    def test_web_stats_previous_period_text(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('stats_page'), {'period': 'week', 'date': '2026-11-23'})
        self.assertContains(response, '이전 주 대비 +155.0% (+51분 40초)')
        # 11/16 주의 이전 주(11/9~15)는 기록이 없다 → "- (…)" 대신 "기록 없음"
        response = self.client.get(reverse('stats_page'), {'period': 'week', 'date': '2026-11-16'})
        self.assertContains(response, '이전 주 기록 없음')
        self.assertNotContains(response, '대비 -')


class Phase5WebTests(TestCase):
    """추가(Phase 5): 웹 홈·설정·사이드바 (값은 실제 DB 값)."""

    @classmethod
    def setUpTestData(cls):
        from .models import UserSettings
        User = get_user_model()
        cls.user = User.objects.create_user(username='web5_3591', password='unused-pw')
        cls.other = User.objects.create_user(username='web5_other', password='unused-pw')
        now = timezone.now()
        # 오늘 세션: 순공부 600초, 휴대폰 120초(1회), 업로드 완료 영상 5MB
        StudySession.objects.create(
            user=cls.user, subject='자료구조', title='홈 기록 3591', status=StudySession.DONE,
            started_at=now - timedelta(minutes=15), ended_at=now - timedelta(minutes=2),
            total_sec=780, study_sec=600, phone_sec=120, phone_count=1, away_sec=60, away_count=1,
            upload_status=StudySession.UPLOAD_DONE, video_size=5 * 1024 * 1024, video_expected=True)
        StudySession.objects.create(
            user=cls.other, subject='x', title='남의 기록', status=StudySession.DONE,
            started_at=now - timedelta(minutes=30), total_sec=100, study_sec=100,
            upload_status=StudySession.UPLOAD_DONE, video_size=50 * 1024 * 1024)
        UserSettings.for_user(cls.user)

    def setUp(self):
        self.client.force_login(self.user)

    def test_home_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])

    def test_home_shows_real_today_values_and_recent_own_records(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, '10분')          # 순공부 600초
        self.assertContains(response, '13분')          # 전체 780초
        self.assertContains(response, '2분')           # 휴대폰 120초
        self.assertContains(response, '홈 기록 3591')
        self.assertNotContains(response, '남의 기록')
        self.assertContains(response, '공부 시작은 Android 앱에서')

    def test_photo_blog_list_moved_to_posts(self):
        self.assertEqual(reverse('post_list'), '/posts/')
        self.assertContains(self.client.get('/posts/'), 'Photo Blog')

    def test_sidebar_storage_uses_own_uploaded_videos(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, '5.0 MB')
        self.assertContains(response, '녹화 영상 1개')

    def test_settings_page_saves_values(self):
        from .models import UserSettings
        response = self.client.get(reverse('settings_page'))
        self.assertContains(response, '일일 공부 목표')
        response = self.client.post(reverse('settings_page'), {
            'daily_goal_min': 180, 'phone_threshold_sec': 15, 'away_threshold_sec': 60})  # 알림 체크 해제
        self.assertRedirects(response, reverse('settings_page') + '?saved=1')
        s = UserSettings.objects.get(user=self.user)
        self.assertEqual((s.daily_goal_min, s.phone_threshold_sec, s.away_threshold_sec, s.phone_alert),
                         (180, 15, 60, False))
        self.assertContains(self.client.get(reverse('settings_page') + '?saved=1'), '저장했어요')

    def test_settings_page_rejects_out_of_range(self):
        from .models import UserSettings
        response = self.client.post(reverse('settings_page'), {
            'daily_goal_min': 180, 'phone_threshold_sec': 1, 'away_threshold_sec': 60, 'phone_alert': 'on'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(UserSettings.objects.get(user=self.user).phone_threshold_sec, 10)

    def test_web_times_are_shown_in_kst(self):
        """TS-06: 서버 TIME_ZONE은 UTC지만 웹 화면 시각은 한국 시간이어야 한다 (앱과 같은 시각)."""
        import datetime as _dt
        from zoneinfo import ZoneInfo
        s = StudySession.objects.create(
            user=self.user, subject='시각', title='KST 3591', status=StudySession.DONE,
            started_at=_dt.datetime(2026, 12, 3, 16, 0, tzinfo=_dt.timezone.utc),   # = 12/4 01:00 KST
            ended_at=_dt.datetime(2026, 12, 3, 16, 30, tzinfo=_dt.timezone.utc), total_sec=1800, study_sec=1500)
        self.assertContains(self.client.get(reverse('record_list'), {'q': 'KST'}), '12월 4일 01:00–01:30')
        self.assertContains(self.client.get(reverse('record_detail', args=[s.pk])), '01:00')

    def test_edge_last_seen_is_korean(self):
        """웹 홈·설정의 "마지막 연결"이 영어(timesince) 대신 한국어로 나온다."""
        from .models import UserSettings
        UserSettings.objects.filter(user=self.user).update(edge_last_seen=timezone.now() - timedelta(hours=10, minutes=46))
        for name in ('home', 'settings_page'):
            response = self.client.get(reverse(name))
            self.assertContains(response, '마지막 연결 10시간 46분 전')
            self.assertNotContains(response, 'hours')


class FormatDurationTests(TestCase):
    """TS-07: 웹(서버)과 앱(Java Math.round)의 반올림을 같게 — 0.5초는 올림."""

    def test_half_second_rounds_up_like_android(self):
        from .study import format_duration
        self.assertEqual(format_duration(448.5), '7분 29초')   # 이전: round() → 448 → '7분 28초'
        self.assertEqual(format_duration(448.4), '7분 28초')
        self.assertEqual(format_duration(0.5), '1초')
        self.assertEqual(format_duration(3725), '1시간 2분 5초')
