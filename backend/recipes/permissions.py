"""Права доступа для API."""

from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAuthorAdminOrReadOnly(BasePermission):
    """Разрешает запись только автору объекта или администратору.

    Безопасные методы (GET, HEAD, OPTIONS) доступны всем,
    изменение и удаление — только автору объекта или staff-пользователю.
    """

    def has_object_permission(self, request, view, obj):
        """Проверяет права на уровне конкретного объекта."""
        return (request.method in SAFE_METHODS
                or obj.author == request.user
                or request.user.is_staff)
