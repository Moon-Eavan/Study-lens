from django.urls import include, path
from rest_framework import routers

from . import views

router = routers.DefaultRouter()
router.register('Post', views.BlogImages, basename='post')
router.register('images', views.ImageViewSet, basename='images')  # 추가(Phase 1, 2-4)
router.register('sessions', views.StudySessionViewSet, basename='study-session')  # 추가(Phase 2, F1)

urlpatterns = [
    path('', views.home, name='home'),  # 수정(Phase 5): 첫 화면을 StudyLens 홈으로
    path('posts/', views.post_list, name='post_list'),  # 수정(Phase 5): Photo Blog 목록은 /posts/ (이름 유지)
    path('settings/', views.settings_page, name='settings_page'),  # 추가(Phase 5)
    path('post/<int:pk>/', views.post_detail, name='post_detail'),
    path('post/new/', views.post_new, name='post_new'),
    path('post/<int:pk>/edit/', views.post_edit, name='post_edit'),
    path('post/<int:pk>/delete/', views.post_delete, name='post_delete'),  # 추가(Phase 1, 2-2)
    path('api_root/config/', views.MonitorConfigView.as_view(), name='monitor_config'),
    path('api_root/config/edge/', views.EdgeHeartbeatView.as_view(), name='edge_heartbeat'),
    path('records/', views.record_list, name='record_list'),  # 추가(Phase 3, F2)
    path('records/<int:pk>/', views.record_detail, name='record_detail'),  # 추가(Phase 3, F2)
    path('records/<int:pk>/delete/', views.record_delete, name='record_delete'),  # 추가(Phase 3, F2)
    path('stats/', views.stats_page, name='stats_page'),  # 추가(Phase 4, F3)
    path('api_root/stats/', views.StatsView.as_view(), name='stats'),  # 추가(Phase 4, F3)
    path('api_root/edge/poll/', views.EdgePollView.as_view(), name='edge_poll'),  # 추가(Phase 2, F1)
    path('api_root/settings/', views.UserSettingsView.as_view(), name='user_settings'),  # 추가(Phase 2, F1)
    path('api_root/', include(router.urls)),
]
