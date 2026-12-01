"""Представления приложения recipes: теги, ингредиенты, рецепты."""

from django.http import HttpResponse
from django.shortcuts import redirect
from django.views.generic import View
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from recipes.filters import filter_recipes
from recipes.models import Favorite, Ingredient, Recipe, ShoppingCart, Tag
from recipes.permissions import IsAuthorAdminOrReadOnly
from recipes.serializers import (IngredientSerializer, RecipeCreateSerializer,
                                 RecipeSerializer, RecipeShortSerializer,
                                 TagSerializer)
from recipes.services import build_shopping_cart


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """Теги: только чтение, без пагинации."""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    pagination_class = None


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    """Ингредиенты: только чтение, без пагинации."""

    serializer_class = IngredientSerializer
    pagination_class = None

    def get_queryset(self):
        """Фильтрует ингредиенты по началу названия (query-параметр name)."""
        queryset = Ingredient.objects.all()
        name = self.request.query_params.get('name')
        if name:
            queryset = queryset.filter(name__istartswith=name)
        return queryset


class RecipeViewSet(viewsets.ModelViewSet):
    """Рецепты: CRUD, избранное, корзина, список покупок и короткая ссылка."""

    serializer_class = RecipeSerializer
    permission_classes = (IsAuthorAdminOrReadOnly,)

    def get_queryset(self):
        """Возвращает рецепты с оптимизацией запросов и фильтрацией."""
        queryset = Recipe.objects.select_related('author') \
            .prefetch_related('tags', 'recipe_ingredients__ingredient')
        return filter_recipes(
            queryset, self.request.query_params, self.request.user)

    def get_serializer_class(self):
        """Выбирает сериализатор записи или чтения по действию."""
        if self.action in ('create', 'update', 'partial_update'):
            return RecipeCreateSerializer
        return RecipeSerializer

    def get_permissions(self):
        """Требует авторизации для создания, изменения и удаления."""
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return (IsAuthenticated(), IsAuthorAdminOrReadOnly())
        return super().get_permissions()

    def perform_create(self, serializer):
        """Сохраняет рецепт с текущим пользователем как автором."""
        serializer.save(author=self.request.user)

    def partial_update(self, request, *args, **kwargs):
        """Запрещает частичное обновление: PATCH работает как PUT."""
        kwargs['partial'] = False
        return self.update(request, *args, **kwargs)

    @action(methods=('post', 'delete'), detail=True,
            permission_classes=(IsAuthenticated,))
    def favorite(self, request, pk=None):
        """Добавляет рецепт в избранное или удаляет из него."""
        return self._toggle(request, self.get_object(), Favorite)

    @action(methods=('post', 'delete'), detail=True,
            permission_classes=(IsAuthenticated,))
    def shopping_cart(self, request, pk=None):
        """Добавляет рецепт в список покупок или удаляет из него."""
        return self._toggle(request, self.get_object(), ShoppingCart)

    def _toggle(self, request, recipe, model):
        """Добавляет или удаляет рецепт в списке (Favorite, ShoppingCart).

        Повторное добавление и удаление отсутствующей записи
        возвращает ошибку 400.
        """
        obj, created = model.objects.get_or_create(user=request.user,
                                                   recipe=recipe)
        if request.method == 'POST':
            if not created:
                return Response(
                    {'errors': 'Рецепт уже добавлен.'},
                    status=status.HTTP_400_BAD_REQUEST)
            return Response(RecipeShortSerializer(recipe).data,
                            status=status.HTTP_201_CREATED)
        if created:
            obj.delete()
            return Response(
                {'errors': 'Рецепта нет в списке.'},
                status=status.HTTP_400_BAD_REQUEST)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(methods=('get',), detail=False,
            permission_classes=(IsAuthenticated,))
    def download_shopping_cart(self, request):
        """Отдает список покупок пользователя текстовым файлом."""
        rows = build_shopping_cart(request.user)
        lines = ['Список покупок', '']
        for num, row in enumerate(rows, start=1):
            lines.append(
                f"{num}. {row['name']} — {row['total']} "
                f"{row['measurement_unit']}")
        if not rows:
            lines.append('Корзина пуста.')
        content = '\n'.join(lines)
        response = HttpResponse(
            content, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = (
            'attachment; filename="shopping_cart.txt"')
        return response

    @action(methods=('get',), detail=True, url_path='get-link')
    def get_link(self, request, pk=None):
        """Возвращает короткую ссылку на рецепт."""
        recipe = self.get_object()
        return Response(
            {'short-link': request.build_absolute_uri(
                f'/s/{recipe.id}/')})


class RecipeShortLinkView(View):
    """Перенаправляет короткую ссылку на страницу рецепта."""

    def get(self, request, recipe_id):
        return redirect(f'/recipes/{recipe_id}/')
