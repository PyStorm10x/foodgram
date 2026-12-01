"""Сериализаторы приложения recipes."""

from rest_framework import serializers

from recipes.models import (AmountIngredient, Favorite, Ingredient, Recipe,
                            ShoppingCart, Tag)
from recipes.utils import Base64ImageField
from recipes.validators import validate_no_duplicates
from users.serializers import CustomUserSerializer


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


class RecipeIngredientSerializer(serializers.ModelSerializer):
    """Вложенный вывод состава рецепта: ингредиент и количество."""

    id = serializers.IntegerField(source='ingredient.id')
    name = serializers.CharField(source='ingredient.name')
    measurement_unit = serializers.CharField(
        source='ingredient.measurement_unit')
    amount = serializers.IntegerField()

    class Meta:
        model = AmountIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')


class RecipeSerializer(serializers.ModelSerializer):
    """Чтение рецепта."""

    tags = TagSerializer(many=True, read_only=True)
    author = CustomUserSerializer(read_only=True)
    ingredients = RecipeIngredientSerializer(
        many=True, source='recipe_ingredients')
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = ('id', 'tags', 'author', 'ingredients', 'name',
                  'image', 'text', 'cooking_time',
                  'is_favorited', 'is_in_shopping_cart')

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

    image = Base64ImageField(required=False, allow_null=True)
    tags = serializers.PrimaryKeyRelatedField(
        many=True, allow_empty=False, queryset=Tag.objects.all())
    ingredients = IngredientAmountSerializer(many=True, allow_empty=False)
    cooking_time = serializers.IntegerField(min_value=1)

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

    def validate(self, attrs):
        """Картинка обязательна только при создании рецепта."""
        if self.instance is None and not attrs.get('image'):
            raise serializers.ValidationError(
                {'image': 'Загрузите изображение рецепта.'})
        return super().validate(attrs)

    def update(self, instance, validated_data):
        """Обновляет рецепт, сохраняя прежнюю картинку, если новой нету."""
        image = validated_data.pop('image', serializers.empty)
        if image is not serializers.empty and image is not None:
            instance.image = image
        tags = validated_data.pop('tags')
        ingredients = validated_data.pop('ingredients')
        instance = super().update(instance, validated_data)
        instance.tags.set(tags)
        instance.recipe_ingredients.all().delete()
        self._save_ingredients(instance, ingredients)
        return instance
