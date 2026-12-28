from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

User = settings.AUTH_USER_MODEL


def validate_image_size(file):
    if file.size > 5 * 1024 * 1024:
        raise ValidationError('Файл больше 5 МБ.')


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', blank=True, validators=[validate_image_size])
    bio = models.CharField('О себе', max_length=500, blank=True)

    def __str__(self):
        return f'Профиль {self.user}'


class Post(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'На проверке'
        APPROVED = 'approved', 'Одобрено'
        REJECTED = 'rejected', 'Отклонено'

    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    text = models.TextField('Текст', max_length=5000)
    image = models.ImageField(upload_to='posts/', blank=True, validators=[validate_image_size])
    status = models.CharField('Статус', max_length=10, choices=Status.choices, default=Status.PENDING)
    # Идентификатор от мобильного клиента: защищает от дубликатов при повторной отправке
    client_id = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Изменено', auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.UniqueConstraint(fields=['author', 'client_id'], name='unique_post_client_id'),
        ]

    def __str__(self):
        return self.text[:40]


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    text = models.TextField('Текст', max_length=1000)
    client_id = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        constraints = [
            models.UniqueConstraint(fields=['author', 'client_id'], name='unique_comment_client_id'),
        ]

    def __str__(self):
        return self.text[:40]


class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes')
    value = models.PositiveSmallIntegerField(
        'Оценка', default=5, validators=[MinValueValidator(1), MaxValueValidator(5)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.UniqueConstraint(fields=['post', 'user'], name='unique_like'),
            models.CheckConstraint(condition=models.Q(value__gte=1, value__lte=5), name='like_value_1_5'),
        ]

    def __str__(self):
        return f'{self.user}: {self.value}'


class ModerationLog(models.Model):
    moderator = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='moderation_logs')
    action = models.CharField('Действие', max_length=50)
    object_type = models.CharField('Тип', max_length=20)
    object_id = models.PositiveBigIntegerField()
    object_text = models.TextField('Копия текста', blank=True)
    created_at = models.DateTimeField('Когда', auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.action} {self.object_type} #{self.object_id}'


def log_action(moderator, action, obj):
    """Записывает действие модератора. Вызывать ДО удаления объекта."""
    ModerationLog.objects.create(
        moderator=moderator, action=action, object_type=obj._meta.model_name,
        object_id=obj.pk, object_text=getattr(obj, 'text', str(obj)))
