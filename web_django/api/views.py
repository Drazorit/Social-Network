import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Prefetch, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from social.models import Comment, Like, ModerationLog, Post, Profile, log_action

from .permissions import IsAuthorOrModeratorOrReadOnly
from .serializers import (CommentSerializer, LikeSerializer, ModerationLogSerializer,
                          PostSerializer, PostStatusSerializer, ProfileSerializer,
                          RegisterSerializer, UserSerializer)

User = get_user_model()


def token_response(user, request, code=status.HTTP_200_OK):
    token, _ = Token.objects.get_or_create(user=user)
    data = UserSerializer(user, context={'request': request}).data
    return Response({'token': token.key, 'user': data}, status=code)


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return token_response(serializer.save(), request, status.HTTP_201_CREATED)


class LoginView(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        return token_response(serializer.validated_data['user'], request)


class MyProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        return Profile.objects.get_or_create(user=self.request.user)[0]


def visible_posts(user):
    """Отклонённые посты видят только их автор и модератор."""
    posts = Post.objects.all()
    if user.is_staff:
        return posts
    condition = ~Q(status=Post.Status.REJECTED)
    if user.is_authenticated:
        condition |= Q(author=user)
    return posts.filter(condition)


def date_param(params, name):
    raw = params.get(name)
    if not raw:
        return None
    try:
        value = parse_date(raw)
    except ValueError:
        value = None
    if value is None:
        raise ValidationError({name: 'Дата в формате ГГГГ-ММ-ДД.'})
    return value


def filter_by_date(queryset, params):
    date_from, date_to = date_param(params, 'date_from'), date_param(params, 'date_to')
    if date_from:
        queryset = queryset.filter(created_at__date__gte=date_from)
    if date_to:
        queryset = queryset.filter(created_at__date__lte=date_to)
    return queryset


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsAuthorOrModeratorOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        posts = visible_posts(user).select_related('author__profile').annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count('comments', distinct=True),
            rating=Avg('likes__value'),
        ).order_by('-created_at', '-id')
        if user.is_authenticated:
            posts = posts.prefetch_related(
                Prefetch('likes', Like.objects.filter(user=user), to_attr='my_likes'))
        if self.action != 'list':
            return posts
        params = self.request.query_params
        if params.get('search'):
            # iregex: в SQLite icontains различает регистр русских букв
            query = re.escape(params['search'])
            posts = posts.filter(Q(text__iregex=query) | Q(author__username__iregex=query))
        if params.get('status'):
            posts = posts.filter(status=params['status'])
        if params.get('author') == 'me':
            posts = posts.filter(author_id=user.id)
        return filter_by_date(posts, params)

    def fresh(self, pk):
        post = self.get_queryset().get(pk=pk)
        return self.get_serializer(post).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        client_id = serializer.validated_data.get('client_id')
        same = Post.objects.filter(author=request.user, client_id=client_id)
        if client_id and same.exists():
            return Response(self.fresh(same.get().pk))
        try:
            with transaction.atomic():
                post = serializer.save(author=request.user)
        except IntegrityError:
            if not client_id:
                raise
            return Response(self.fresh(same.get().pk))
        return Response(self.fresh(post.pk), status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        post = serializer.instance
        if post.author_id != self.request.user.id:
            log_action(self.request.user, 'edit', post)
        changed = {'text', 'image'} & set(serializer.validated_data)
        # client_id задаётся только при создании
        serializer.validated_data.pop('client_id', None)
        if changed and not self.request.user.is_staff:
            serializer.save(status=Post.Status.PENDING)
        else:
            serializer.save()

    def perform_destroy(self, instance):
        if self.request.user.is_staff:
            log_action(self.request.user, 'delete', instance)
        instance.delete()

    @action(detail=True, methods=['patch'], url_path='status',
            permission_classes=[permissions.IsAdminUser])
    def set_status(self, request, pk=None):
        post = self.get_object()
        serializer = PostStatusSerializer(post, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request.user, f'status:{post.status}', post)
        return Response(self.fresh(post.pk))

    @action(detail=True, methods=['get', 'post'],
            permission_classes=[permissions.IsAuthenticatedOrReadOnly])
    def comments(self, request, pk=None):
        post = self.get_object()
        if request.method == 'POST':
            serializer = CommentSerializer(data=request.data, context=self.get_serializer_context())
            serializer.is_valid(raise_exception=True)
            client_id = serializer.validated_data.get('client_id')
            same = client_id and Comment.objects.filter(author=request.user, client_id=client_id).first()
            if same:  # повторная отправка после обрыва связи
                return Response(CommentSerializer(same, context=self.get_serializer_context()).data)
            serializer.save(post=post, author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        page = self.paginate_queryset(post.comments.select_related('author__profile'))
        serializer = CommentSerializer(page, many=True, context=self.get_serializer_context())
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=['put', 'delete'],
            permission_classes=[permissions.IsAuthenticated])
    def like(self, request, pk=None):
        post = self.get_object()
        if request.method == 'PUT':
            serializer = LikeSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            Like.objects.update_or_create(
                post=post, user=request.user,
                defaults={'value': serializer.validated_data['value']})
        else:
            Like.objects.filter(post=post, user=request.user).delete()
        return Response(self.fresh(post.pk))


class CommentViewSet(mixins.ListModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.action == 'list':
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated(), IsAuthorOrModeratorOrReadOnly()]

    def get_queryset(self):
        comments = Comment.objects.select_related('author__profile').order_by('-created_at', '-id')
        if self.action != 'list':
            return comments
        params = self.request.query_params
        if params.get('search'):
            query = re.escape(params['search'])
            comments = comments.filter(Q(text__iregex=query) | Q(author__username__iregex=query))
        return filter_by_date(comments, params)

    def perform_destroy(self, instance):
        if self.request.user.is_staff:
            log_action(self.request.user, 'delete', instance)
        instance.delete()


class UserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        users = User.objects.select_related('profile').order_by('id')
        search = self.request.query_params.get('search')
        return users.filter(username__iregex=re.escape(search)) if search else users


class LogListView(generics.ListAPIView):
    serializer_class = ModerationLogSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        return filter_by_date(ModerationLog.objects.select_related('moderator'),
                              self.request.query_params)


class StatsView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        since = timezone.localdate() - timedelta(days=29)

        def by_day(model):
            rows = (model.objects.filter(created_at__date__gte=since)
                    .annotate(day=TruncDate('created_at')).values('day')
                    .annotate(count=Count('id')).order_by('day'))
            return {row['day']: row['count'] for row in rows}

        posts, comments, likes = by_day(Post), by_day(Comment), by_day(Like)
        days = [since + timedelta(days=i) for i in range(30)]
        return Response({
            'totals': {'users': User.objects.count(), 'posts': Post.objects.count(),
                       'comments': Comment.objects.count(), 'likes': Like.objects.count()},
            'daily': [{'date': d.isoformat(), 'posts': posts.get(d, 0),
                       'comments': comments.get(d, 0), 'likes': likes.get(d, 0)} for d in days],
        })
