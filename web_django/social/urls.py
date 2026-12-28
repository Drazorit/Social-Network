from django.contrib.auth import views as auth
from django.urls import path

from . import views
from .forms import NoBrowserRequiredMixin


class LoginForm(NoBrowserRequiredMixin, auth.AuthenticationForm):
    pass


urlpatterns = [
    path('', views.feed, name='feed'),
    path('posts/new/', views.post_edit, name='post_new'),
    path('posts/<int:pk>/', views.post_detail, name='post'),
    path('posts/<int:pk>/edit/', views.post_edit, name='post_edit'),
    path('posts/<int:pk>/delete/', views.post_delete, name='post_delete'),
    path('posts/<int:pk>/like/', views.like, name='like'),
    path('comments/<int:pk>/delete/', views.comment_delete, name='comment_delete'),
    path('register/', views.register, name='register'),
    path('login/', auth.LoginView.as_view(authentication_form=LoginForm), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('me/', views.cabinet, name='cabinet'),
]
