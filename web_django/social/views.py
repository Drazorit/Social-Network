import re

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CommentForm, LikeForm, PostForm, ProfileForm, RegisterForm
from .models import Comment, Like, Post, Profile, log_action


def visible_posts(user):
    """Отклонённые посты видят только автор и модератор."""
    posts = Post.objects.all()
    if not user.is_staff:
        condition = ~Q(status=Post.Status.REJECTED)
        if user.is_authenticated:
            condition |= Q(author=user)
        posts = posts.filter(condition)
    return posts.select_related('author__profile').annotate(
        likes_count=Count('likes', distinct=True),
        comments_count=Count('comments', distinct=True),
        rating=Avg('likes__value'),
    ).order_by('-created_at', '-id')


def paginate(request, queryset):
    return Paginator(queryset, 10).get_page(request.GET.get('page'))


def check_owner(request, obj):
    if obj.author_id != request.user.id and not request.user.is_staff:
        raise PermissionDenied


def feed(request):
    query = request.GET.get('q', '').strip()
    posts = visible_posts(request.user)
    if query:
        pattern = re.escape(query)  # поиск без учёта регистра, в том числе для русских букв
        posts = posts.filter(Q(text__iregex=pattern) | Q(author__username__iregex=pattern))
    return render(request, 'social/feed.html', {'page': paginate(request, posts), 'query': query})


def post_detail(request, pk):
    post = get_object_or_404(visible_posts(request.user), pk=pk)
    form = CommentForm()
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        form = CommentForm(request.POST)
        if form.is_valid():
            form.instance.post = post
            form.instance.author = request.user
            form.save()
            return redirect('post', pk=pk)
    my_like = None
    if request.user.is_authenticated:
        my_like = post.likes.filter(user=request.user).first()
    return render(request, 'social/post_detail.html', {
        'post': post, 'form': form, 'my_like': my_like, 'marks': range(1, 6),
        'comments': post.comments.select_related('author__profile'),
    })


@login_required
def post_edit(request, pk=None):
    post = get_object_or_404(Post, pk=pk) if pk else Post(author=request.user)
    if pk:
        check_owner(request, post)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == 'POST' and form.is_valid():
        if pk and post.author_id != request.user.id:
            log_action(request.user, 'edit', Post.objects.get(pk=pk))
        if form.has_changed() and not request.user.is_staff:
            post.status = Post.Status.PENDING
        form.save()
        messages.success(request, 'Публикация сохранена.')
        return redirect('post', pk=post.pk)
    return render(request, 'social/form.html', {
        'form': form, 'title': 'Редактирование' if pk else 'Новая публикация',
        'button': 'Сохранить' if pk else 'Создать'})


@login_required
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    check_owner(request, post)
    if request.method == 'POST':
        if request.user.is_staff:
            log_action(request.user, 'delete', post)
        post.delete()
        messages.success(request, 'Публикация удалена.')
        return redirect('cabinet')
    return render(request, 'social/confirm_delete.html', {'post': post})


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    check_owner(request, comment)
    post_id = comment.post_id
    if request.user.is_staff:
        log_action(request.user, 'delete', comment)
    comment.delete()
    return redirect('post', pk=post_id)


@login_required
@require_POST
def like(request, pk):
    post = get_object_or_404(visible_posts(request.user), pk=pk)
    if 'remove' in request.POST:
        Like.objects.filter(post=post, user=request.user).delete()
    else:
        form = LikeForm(request.POST)
        if form.is_valid():
            Like.objects.update_or_create(
                post=post, user=request.user, defaults={'value': form.cleaned_data['value']})
    return redirect('post', pk=pk)


def register(request):
    if request.user.is_authenticated:
        return redirect('feed')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        return redirect('feed')
    return render(request, 'social/form.html', {
        'form': form, 'title': 'Регистрация', 'button': 'Зарегистрироваться'})


@login_required
def cabinet(request):
    profile = Profile.objects.get_or_create(user=request.user)[0]
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Профиль сохранён.')
        return redirect('cabinet')
    posts = visible_posts(request.user).filter(author=request.user)
    # Аватар берём из базы: при ошибке формы в profile лежит неподтверждённый файл
    return render(request, 'social/cabinet.html', {
        'form': form, 'page': paginate(request, posts),
        'profile': Profile.objects.get(pk=profile.pk)})
