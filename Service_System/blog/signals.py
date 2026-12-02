from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Post, StudySession


@receiver(post_delete, sender=Post)
def delete_post_files(sender, instance, **kwargs):
    """ID 10 기능 B: Django는 게시물을 지워도 업로드 파일을 남기므로 이미지·클립 파일을 함께 지운다."""
    for field_file in (instance.image, instance.clip):
        if field_file:
            field_file.delete(save=False)


@receiver(post_delete, sender=StudySession)
def delete_session_files(sender, instance, **kwargs):
    """추가(Phase 2, F1): 세션을 지우면 미리보기 이미지 파일도 지운다."""
    if instance.preview:
        instance.preview.delete(save=False)
    from .video import delete_video_files  # 추가(Phase 3, F2): 세션 영상·업로드 임시 파일
    delete_video_files(instance)
