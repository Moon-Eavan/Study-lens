from django.contrib import admin

from .models import MonitorConfig, Post, StudySession, UserSettings

admin.site.register(Post)
admin.site.register(MonitorConfig)
admin.site.register(StudySession)  # 추가(Phase 2, F1)
admin.site.register(UserSettings)  # 추가(Phase 2, F1)
