"""Административная панель приложения recipes."""

from django.contrib import admin

from .models import (Tag, Ingredient, Recipe, AmountIngredient,
                     Favorite, ShoppingCart)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Управление тегами в админке."""

    list_display = ('name', 'slug')
    search_fields = ('name',)


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    """Управление ингредиентами в админке."""

    list_display = ('name', 'measurement_unit')
    search_fields = ('name',)
    list_filter = ('measurement_unit',)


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

    @admin.display(description='В избранном (раз)')
    def favorites_count(self, obj):
        """Считает, у скольких пользователей рецепт в избранном."""
        return obj.favorited_by.count()


@admin.register(Favorite)
@admin.register(ShoppingCart)
class FavoriteAdmin(admin.ModelAdmin):
    """Управление избранным и списком покупок (одна таблица в админке)."""

    list_display = ('user', 'recipe')
    search_fields = ('user__username', 'recipe__name')
