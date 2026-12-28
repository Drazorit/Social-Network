from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register('posts', views.PostViewSet, basename='post')
router.register('comments', views.CommentViewSet, basename='comment')

urlpatterns = [
    path('auth/register/', views.RegisterView.as_view()),
    path('auth/login/', views.LoginView.as_view()),
    path('profile/me/', views.MyProfileView.as_view()),
    path('users/', views.UserListView.as_view()),
    path('logs/', views.LogListView.as_view()),
    path('stats/', views.StatsView.as_view()),
    path('', include(router.urls)),
]
