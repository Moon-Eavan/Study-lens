from django import forms

from .models import Post, UserSettings


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ('title', 'text', 'image')


# 추가(Phase 5): 웹 설정 화면. 선택지는 Android 설정 화면과 같고, 값 검증은 모델 validator가 한다
GOAL_CHOICES = [(m, '{0}시간'.format(m // 60)) for m in (60, 120, 180, 240, 300, 360, 420, 480)]
PHONE_CHOICES = [(s, '{0}초'.format(s)) for s in (5, 10, 15, 30)]
AWAY_CHOICES = [(s, '{0}초'.format(s)) for s in (15, 30, 60, 120)]


def _with_current(choices, value, unit_label):
    """API로 선택지 밖의 값이 저장돼 있으면 그 값도 보여 준다 (임의로 바꾸지 않기 위해)."""
    if value is None or value in dict(choices):
        return choices
    return sorted(choices + [(value, unit_label(value))])


class UserSettingsForm(forms.ModelForm):
    class Meta:
        model = UserSettings
        fields = ('daily_goal_min', 'phone_threshold_sec', 'away_threshold_sec', 'phone_alert')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        inst = self.instance
        self.fields['daily_goal_min'].widget = forms.Select(choices=_with_current(
            GOAL_CHOICES, inst.daily_goal_min, lambda v: '{0}분'.format(v)))
        self.fields['phone_threshold_sec'].widget = forms.Select(choices=_with_current(
            PHONE_CHOICES, inst.phone_threshold_sec, lambda v: '{0}초'.format(v)))
        self.fields['away_threshold_sec'].widget = forms.Select(choices=_with_current(
            AWAY_CHOICES, inst.away_threshold_sec, lambda v: '{0}초'.format(v)))
