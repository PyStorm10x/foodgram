"""Административная панель приложения users."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from users.models import CustomUser, Subscription


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Управление пользователями: наследуем штатную логику Django."""

    list_display = ('username', 'email', 'first_name', 'last_name')
    search_fields = ('username', 'email')
    list_filter = ('is_staff', 'is_active')
    empty_value_display = '-пусто-'

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Личная информация',
         {'fields': ('first_name', 'last_name', 'email', 'avatar')}),
        ('Права', {
            'fields': ('is_active', 'is_staff', 'is_superuser',
                       'groups', 'user_permissions'),
        }),
        ('Важные даты', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'password1', 'password2'),
        }),
    )


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Подписки: кто на кого подписан."""

    list_display = ('user', 'author')
    search_fields = ('user__username', 'author__username')
    empty_value_display = '-пусто-'
