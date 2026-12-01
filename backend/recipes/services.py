"""Сервисные функции приложения recipes."""

from django.db.models import F, Sum

from recipes.models import AmountIngredient


def build_shopping_cart(user):
    """Собирает список покупок пользователя: ингредиенты всех
    рецептов в корзине, суммированные по одному."""
    recipe_ids = user.shopping_cart.values('recipe')
    return (
        AmountIngredient.objects.filter(recipe_id__in=recipe_ids)
        .values(name=F('ingredient__name'),
                measurement_unit=F('ingredient__measurement_unit'))
        .annotate(total=Sum('amount'))
        .order_by('name')
    )
