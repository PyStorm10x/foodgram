"""Сериализаторы приложения users."""

from django.contrib.auth import get_user_model
from django.contrib.auth.validators import UnicodeUsernameValidator
from djoser.serializers import UserCreateSerializer
from rest_framework import serializers

from recipes.models import Recipe
from recipes.utils import Base64ImageField

CustomUser = get_user_model()


class CustomUserCreateSerializer(UserCreateSerializer):
    """Регистрация пользователя Djoser с валидным юзернеймом."""

    username = serializers.CharField(
        max_length=150, validators=[UnicodeUsernameValidator()])

    class Meta(UserCreateSerializer.Meta):
        model = CustomUser
        fields = ('email', 'id', 'username', 'first_name',
                  'last_name', 'password')


class CustomUserSerializer(serializers.ModelSerializer):
    """Чтение профиля пользователя с признаком подписки на него."""

    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ('email', 'id', 'username', 'first_name',
                  'last_name', 'is_subscribed', 'avatar')

    def get_is_subscribed(self, obj):
        """Возвращает признак: текущий пользователь подписан на автора."""
        request = self.context.get('request')
        if request is None or request.user.is_anonymous:
            return False
        return obj.subscribers.filter(user=request.user).exists()


class SetAvatarSerializer(serializers.ModelSerializer):
    """Обновление аватара пользователя: картинка приходит в base64."""

    avatar = Base64ImageField(required=True)

    class Meta:
        model = CustomUser
        fields = ('avatar',)


class RecipeShortSerializer(serializers.ModelSerializer):
    """RecipeMinified из спецификации — короткая версия рецепта."""

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')


class UserWithRecipesSerializer(CustomUserSerializer):
    """Профиль автора с его рецептами и их количеством.

    Количество рецептов ограничивается query-параметром `recipes_limit`.
    """

    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.IntegerField(
        source='recipes.count', read_only=True)

    class Meta(CustomUserSerializer.Meta):
        fields = CustomUserSerializer.Meta.fields + (
            'recipes', 'recipes_count')

    def get_recipes(self, obj):
        """Возвращает короткий список рецептов автора с учетом лимита."""
        queryset = obj.recipes.all()
        recipes_limit = self.context.get('recipes_limit')
        if recipes_limit:
            queryset = queryset[:recipes_limit]
        return RecipeShortSerializer(queryset, many=True,
                                     context=self.context).data
