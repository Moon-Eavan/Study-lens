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

from .models import MonitorConfig, Post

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
