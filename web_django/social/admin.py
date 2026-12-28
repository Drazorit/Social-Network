from django.contrib import admin

from .models import Comment, Like, ModerationLog, Post, Profile, log_action

admin.site.site_header = 'Social Network: администрирование'


class LoggedDeleteMixin:
    """Удаление через админку тоже попадает в журнал модерации."""

    def delete_model(self, request, obj):
        log_action(request.user, 'delete', obj)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            log_action(request.user, 'delete', obj)
        super().delete_queryset(request, queryset)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'bio')
    search_fields = ('user__username', 'bio')


@admin.register(Post)
class PostAdmin(LoggedDeleteMixin, admin.ModelAdmin):
    list_display = ('id', 'author', 'text', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('text', 'author__username')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and 'status' in form.changed_data:
            log_action(request.user, f'status:{obj.status}', obj)


@admin.register(Comment)
class CommentAdmin(LoggedDeleteMixin, admin.ModelAdmin):
    list_display = ('id', 'author', 'post', 'text', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('text', 'author__username')


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'value', 'created_at')
    list_filter = ('value',)


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'moderator', 'action', 'object_type', 'object_id')
    list_filter = ('action', 'object_type')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
