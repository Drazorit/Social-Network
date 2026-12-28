from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers

from social.models import Comment, Like, ModerationLog, Post, Profile

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password')

    def validate(self, data):
        try:
            validate_password(data['password'], User(username=data['username'], email=data.get('email', '')))
        except ValidationError as error:
            raise serializers.ValidationError({'password': error.messages})
        return data

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(source='profile.avatar', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'is_staff', 'date_joined', 'avatar')


class AuthorSerializer(serializers.ModelSerializer):
    """Публичные данные автора: без email и роли."""
    avatar = serializers.ImageField(source='profile.avatar', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'avatar')


class ProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Profile
        fields = ('user', 'avatar', 'bio')


class PostSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    likes_count = serializers.IntegerField(read_only=True, default=0)
    comments_count = serializers.IntegerField(read_only=True, default=0)
    rating = serializers.FloatField(read_only=True, default=None)
    my_like = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Post
        fields = ('id', 'author', 'text', 'image', 'status', 'status_display', 'client_id',
                  'created_at', 'updated_at', 'likes_count', 'comments_count', 'rating', 'my_like')
        read_only_fields = ('status',)
        validators = []  # уникальность client_id обрабатывается во view

    def get_my_like(self, post):
        likes = getattr(post, 'my_likes', [])
        return likes[0].value if likes else None


class PostStatusSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=Post.Status.choices)

    class Meta:
        model = Post
        fields = ('status',)


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'post', 'author', 'text', 'client_id', 'created_at')
        read_only_fields = ('post',)
        validators = []


class LikeSerializer(serializers.ModelSerializer):
    value = serializers.IntegerField(min_value=1, max_value=5, default=5)

    class Meta:
        model = Like
        fields = ('value',)


class ModerationLogSerializer(serializers.ModelSerializer):
    moderator = serializers.CharField(source='moderator.username', read_only=True, default=None)

    class Meta:
        model = ModerationLog
        fields = ('id', 'moderator', 'action', 'object_type', 'object_id', 'object_text', 'created_at')
