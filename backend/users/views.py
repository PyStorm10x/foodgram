"""Представления приложения users: профиль, аватар и подписки."""

from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from djoser.views import UserViewSet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from users.models import Subscription
from users.serializers import (CustomUserSerializer, SetAvatarSerializer,
                               UserWithRecipesSerializer)

from foodgram.pagination import CustomPageNumberPagination

CustomUser = get_user_model()


class CustomUserViewSet(UserViewSet):
    """Пользователи: профиль, аватар, подписки и авторизация через Djoser."""

    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer
    pagination_class = CustomPageNumberPagination

    def get_permissions(self):
        """Настраивает права по действиям вьюсета."""
        if self.action in ('avatar', 'subscriptions', 'subscribe'):
            return [IsAuthenticated()]
        if self.action in ('retrieve', 'list'):
            return [AllowAny()]
        return super().get_permissions()

    def get_serializer_context(self):
        """Передает в сериализатор лимит рецептов из query-параметра."""
        context = super().get_serializer_context()
        recipes_limit = self.request.query_params.get('recipes_limit')
        if recipes_limit is not None:
            if not recipes_limit.isdigit():
                raise ValidationError(
                    {'recipes_limit': 'Должно быть целым числом'})
            context['recipes_limit'] = int(recipes_limit)
        return context

    @action(detail=False, methods=['put', 'delete'],
            url_path='me/avatar')
    def avatar(self, request):
        """Устанавливает или удаляет аватар текущего пользователя."""
        user = request.user
        if request.method == 'PUT':
            serializer = SetAvatarSerializer(
                user, data=request.data,
                context={'request': request}
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

        if user.avatar:
            user.avatar.delete(save=False)
            user.avatar = None
            user.save(update_fields=['avatar'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'])
    def subscriptions(self, request):
        """Возвращает страницу авторов, на которых подписан пользователь."""
        queryset = CustomUser.objects.filter(subscribers__user=request.user)
        page = self.paginate_queryset(queryset)
        serializer = UserWithRecipesSerializer(
            page, many=True,
            context=self.get_serializer_context())
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=['post', 'delete'])
    def subscribe(self, request, id=None):
        """Подписывает на автора или отписывает с проверкой дубликатов."""
        author = get_object_or_404(CustomUser, pk=id)
        user = request.user

        if request.method == 'POST':
            if user == author:
                return Response(
                    {'errors': 'Нельзя подписаться на себя'},
                    status=status.HTTP_400_BAD_REQUEST)
            _, created = Subscription.objects.get_or_create(user=user,
                                                            author=author)
            if not created:
                return Response(
                    {'errors': 'Вы уже подписаны на этого автора'},
                    status=status.HTTP_400_BAD_REQUEST)
            serializer = UserWithRecipesSerializer(
                author, context=self.get_serializer_context())
            return Response(serializer.data,
                            status=status.HTTP_201_CREATED)

        subscription = user.subscriptions.filter(author=author)
        if not subscription.exists():
            return Response(
                {'errors': 'Вы не были подписаны на этого автора'},
                status=status.HTTP_400_BAD_REQUEST)
        subscription.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
