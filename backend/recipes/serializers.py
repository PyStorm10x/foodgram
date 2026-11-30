"""Сериализаторы приложения recipes."""

from rest_framework import serializers
from users.serializers import CustomUserSerializer

from recipes.models import (
    AmountIngredient,
    Favorite,
    Ingredient,
    Recipe,
    ShoppingCart,
    Tag,
)
from recipes.utils import Base64ImageField
from recipes.validators import validate_no_duplicates


class RecipeShortSerializer(serializers.ModelSerializer):
    """RecipeMinified из спецификации."""

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')


class TagSerializer(serializers.ModelSerializer):
    """Сериализатор тега: id, название и слаг."""

    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class IngredientSerializer(serializers.ModelSerializer):
    """Сериализатор ингредиента с единицей измерения."""

    class Meta:
        model = Ingredient
        fields = ('id', 'name', 'measurement_unit')


class RecipeSerializer(serializers.ModelSerializer):
    """Чтение рецепта."""

    tags = TagSerializer(many=True, read_only=True)
    author = CustomUserSerializer(read_only=True)
    ingredients = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = ('id', 'tags', 'author', 'ingredients', 'name',
                  'image', 'text', 'cooking_time',
                  'is_favorited', 'is_in_shopping_cart')

    def get_ingredients(self, obj):
        """Возвращает состав рецепта списком «ингредиент — количество»."""
        return [
            {
                'id': ing['ingredient_id'],
                'name': ing['ingredient__name'],
                'measurement_unit': ing['ingredient__measurement_unit'],
                'amount': ing['amount'],
            }
            for ing in obj.recipe_ingredients.values(
                'ingredient_id', 'ingredient__name',
                'ingredient__measurement_unit', 'amount')
        ]

    def _is_related(self, obj, model):
        """Проверяет, есть ли связь текущего пользователя с рецептом."""
        request = self.context.get('request')
        if request is None or request.user.is_anonymous:
            return False
        return model.objects.filter(user=request.user,
                                    recipe=obj).exists()

    def get_is_favorited(self, obj):
        """Возвращает признак: рецепт в избранном у пользователя."""
        return self._is_related(obj, Favorite)

    def get_is_in_shopping_cart(self, obj):
        """Возвращает признак: рецепт в списке покупок пользователя."""
        return self._is_related(obj, ShoppingCart)


class IngredientAmountSerializer(serializers.ModelSerializer):
    """Вложенный сериализатор «ингредиент — количество» при записи рецепта."""

    id = serializers.PrimaryKeyRelatedField(queryset=Ingredient.objects.all())
    amount = serializers.IntegerField(min_value=1)

    class Meta:
        model = AmountIngredient
        fields = ('id', 'amount')


class RecipeCreateSerializer(RecipeSerializer):
    """Запись рецепта: теги и ингредиенты приходят как id."""

    tags = serializers.PrimaryKeyRelatedField(
        many=True, allow_empty=False, queryset=Tag.objects.all())
    ingredients = IngredientAmountSerializer(many=True, allow_empty=False)
    cooking_time = serializers.IntegerField(min_value=1)

    class Meta(RecipeSerializer.Meta):
        pass

    def to_representation(self, instance):
        """Возвращает ответ в том же формате, что и при чтении рецепта."""
        return RecipeSerializer(instance, context=self.context).data

    def validate_tags(self, value):
        """Проверяет отсутствие повторяющихся тегов."""
        return validate_no_duplicates(value, 'Теги')

    def validate_ingredients(self, value):
        """Проверяет отсутствие повторяющихся ингредиентов."""
        return validate_no_duplicates(
            value, 'Ингредиенты', key_func=lambda item: item['id'])

    def _save_ingredients(self, recipe, ingredients):
        """Создает записи состава рецепта одним запросом."""
        AmountIngredient.objects.bulk_create([
            AmountIngredient(recipe=recipe,
                             ingredient=item['id'],
                             amount=item['amount'])
            for item in ingredients
        ])

    def create(self, validated_data):
        """Создает рецепт с тегами и составом ингредиентов."""
        tags = validated_data.pop('tags')
        ingredients = validated_data.pop('ingredients')
        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags)
        self._save_ingredients(recipe, ingredients)
        return recipe

    def update(self, instance, validated_data):
        """Обновляет рецепт: полностью заменяет теги и состав ингредиентов."""
        tags = validated_data.pop('tags', None)
        ingredients = validated_data.pop('ingredients', None)
        instance = super().update(instance, validated_data)
        if tags is not None:
            instance.tags.set(tags)
        if ingredients is not None:
            instance.recipe_ingredients.all().delete()
            self._save_ingredients(instance, ingredients)
        return instance
