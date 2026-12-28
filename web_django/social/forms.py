from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Comment, Post, Profile


class NoBrowserRequiredMixin:
    """Пустые поля проверяет Django и показывает «This field is required.» (TC-W01)."""
    use_required_attribute = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class RegisterForm(NoBrowserRequiredMixin, UserCreationForm):
    pass


class PostForm(NoBrowserRequiredMixin, forms.ModelForm):
    class Meta:
        model = Post
        fields = ('text', 'image')
        labels = {'image': 'Картинка'}


class CommentForm(NoBrowserRequiredMixin, forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)
        widgets = {'text': forms.Textarea(attrs={'rows': 3})}


class ProfileForm(NoBrowserRequiredMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('avatar', 'bio')
        labels = {'avatar': 'Аватар'}


class LikeForm(forms.Form):
    value = forms.IntegerField(min_value=1, max_value=5)
