"""Административная панель приложения recipes."""

from django.contrib import admin
from django.db.models import Count

from .models import (AmountIngredient, Favorite, Ingredient, Recipe,
                     ShoppingCart, Tag)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Управление тегами в админке."""

    list_display = ('name', 'slug')
    search_fields = ('name',)
    empty_value_display = '-пусто-'


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    """Управление ингредиентами в админке."""

    list_display = ('name', 'measurement_unit')
    search_fields = ('name',)
    list_filter = ('measurement_unit',)
    empty_value_display = '-пусто-'


class AmountIngredientInline(admin.TabularInline):
    """Редактирование состава ингредиентов внутри страницы рецепта."""

    model = AmountIngredient
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    """Управление рецептами с их составом в табличном инлайне."""

    list_display = ('name', 'author', 'favorites_count')
    search_fields = ('name', 'author__username', 'author__email')
    list_filter = ('tags',)
    inlines = (AmountIngredientInline,)
    empty_value_display = '-пусто-'

    def get_queryset(self, request):
        """Аннотирует рецепты числом добавлений в избранное."""
        return super().get_queryset(request).annotate(
            _favorites_count=Count('favorited_by'))

    @admin.display(description='В избранном (раз)')
    def favorites_count(self, obj):
        """Возвращает число добавлений рецепта в избранное."""
        return obj._favorites_count


@admin.register(Favorite)
@admin.register(ShoppingCart)
class FavoriteAdmin(admin.ModelAdmin):
    """Управление избранным и списком покупок (одна таблица в админке)."""

    list_display = ('user', 'recipe')
    search_fields = ('user__username', 'recipe__name')
    empty_value_display = '-пусто-'
