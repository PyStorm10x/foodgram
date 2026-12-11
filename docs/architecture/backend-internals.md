# Внутреннее устройство бэкенда

> Аудитория: junior-разработчики.
> Цель: шаг за шагом разобрать, как написан бэкенд Foodgram, чтобы вы могли
> повторить этот подход в своём проекте.

Читайте этот документ параллельно с кодом. Мы идём «снизу вверх»: от моделей к
представлениям, повторяя путь реального HTTP-запроса.

## 0. Карта приложений

```
backend/
├── foodgram/            # конфигурация проекта
│   ├── settings.py      # настройки, DRF, Djoser
│   ├── urls.py          # корневые маршруты
│   ├── pagination.py    # общий класс пагинации
│   └── wsgi.py / asgi.py
├── users/               # приложение пользователей
│   ├── models.py        # CustomUser, Subscription
│   ├── serializers.py   # регистрация, профиль, аватар
│   ├── views.py         # CustomUserViewSet
│   ├── urls.py          # /api/users/
│   └── admin.py
└── recipes/             # приложение рецептов
    ├── models.py        # Tag, Ingredient, Recipe, AmountIngredient, Favorite, ShoppingCart
    ├── serializers.py   # чтение/запись рецептов, теги, ингредиенты
    ├── views.py         # TagViewSet, IngredientViewSet, RecipeViewSet
    ├── filters.py       # фильтрация рецептов
    ├── permissions.py   # IsAuthorAdminOrReadOnly
    ├── services.py      # build_shopping_cart
    ├── validators.py    # validate_no_duplicates
    ├── utils.py         # Base64ImageField
    ├── urls.py          # /api/recipes/, /api/tags/, /api/ingredients/
    ├── admin.py
    └── management/commands/  # load_tags, load_ingredients, load_recipes
```

## 1. Модели — фундамент

Модель — это описание таблицы в БД и одновременно Python-класс.

### 1.1 Пользователь

В [`backend/users/models.py`](../../backend/users/models.py:9) объявлен
`CustomUser`, наследник `AbstractUser`:

```python
class CustomUser(AbstractUser):
    email = models.EmailField('Адрес электронной почты', unique=True)
    avatar = models.ImageField('Аватар', upload_to='users/avatars/',
                               blank=True, null=True)
    username = models.CharField('Имя пользователя', max_length=150,
                                unique=True,
                                validators=[UnicodeUsernameValidator()])
    first_name = models.CharField('Имя', max_length=150)
    last_name = models.CharField('Фамилия', max_length=150)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']
```

Что важно понять:

- `AbstractUser` уже даёт поля `password`, `is_staff`, `is_superuser`,
  `date_joined` и т. д. Мы лишь переопределяем нужное.
- `USERNAME_FIELD = 'email'` говорит Django, что логин — это email.
- `REQUIRED_FIELDS` — какие поля спрашивать при `createsuperuser`
  (кроме самого `USERNAME_FIELD`).
- Модель обязательно надо указать в `AUTH_USER_MODEL` **до первой миграции**,
  иначе будет сложно мигрировать (см. [ADR-0002](../adr/0002-custom-user-email-login.md)).

### 1.2 Связь «многие-ко-многим» с дополнительным полем

Обычное `ManyToManyField` не хранит дополнительные данные. Когда нужно
«ингредиент + количество», используют **промежуточную модель** через
параметр `through`:

```python
class Recipe(models.Model):
    ingredients = models.ManyToManyField(
        Ingredient, through='AmountIngredient', verbose_name='Ингредиенты')
```

А сама связь описана отдельной моделью:

```python
class AmountIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE,
                               related_name='recipe_ingredients')
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    amount = models.PositiveSmallIntegerField('Количество')

    class Meta:
        constraints = [
            UniqueConstraint(fields=['recipe', 'ingredient'],
                             name='unique_recipe_ingredient'),
        ]
```

Полезно запомнить:

- `related_name` задаёт имя обратной связи: `recipe.recipe_ingredients.all()`.
- `on_delete=CASCADE` — при удалении родителя удалить и связь.
- `UniqueConstraint` на уровне БД — самый надёжный способ не допустить дублей.

### 1.3 Подписки, избранное, корзина — паттерн «связующая таблица»

Все три сущности устроены одинаково: это таблицы-связки «пользователь ↔ объект»
с `UniqueConstraint`:

- [`Subscription`](../../backend/users/models.py:29) — `user` + `author`;
- [`Favorite`](../../backend/recipes/models.py:90) — `user` + `recipe`;
- [`ShoppingCart`](../../backend/recipes/models.py:109) — `user` + `recipe`.

За счёт `related_name` мы получаем удобные обратные запросы:
`user.favorites`, `recipe.favorited_by`, `user.shopping_cart`,
`recipe.in_carts`, `user.subscriptions`, `author.subscribers`.

## 2. Сериализаторы — граница между JSON и моделями

Сериализатор делает две вещи: **валидирует вход** и **формирует выход**.

### 2.1 Разделение чтения и записи

Один и тот же рецепт по-разному выглядит при чтении и при создании. Поэтому
есть два сериализатора:

- [`RecipeSerializer`](../../backend/recipes/serializers.py:50) — **чтение**:
  вложенные теги, автор, состав с названиями ингредиентов;
- [`RecipeCreateSerializer`](../../backend/recipes/serializers.py:95) —
  **запись**: теги и ингредиенты приходят как `id`.

Как выбрать нужный, показано во вьюсете через `get_serializer_class()`.

### 2.2 Поля, которых нет в модели

Признаки `is_favorited` и `is_in_shopping_cart` вычисляются на лету:

```python
def _is_related(self, obj, model):
    request = self.context.get('request')
    if request is None or request.user.is_anonymous:
        return False
    return model.objects.filter(user=request.user, recipe=obj).exists()
```

Обратите внимание на `self.context.get('request')` — контекст передаётся
сериализатору вьюсетом автоматически. Если пользователь не авторизован,
возвращаем `False`.

### 2.3 Приём картинок в base64

Фронтенд присылает изображение строкой вида
`data:image/png;base64,XXXX`. Чтобы DRF это понял, написан кастомный
`Base64ImageField` в [`backend/recipes/utils.py`](../../backend/recipes/utils.py:10):

```python
class Base64ImageField(serializers.ImageField):
    def to_internal_value(self, data):
        if isinstance(data, str) and data.startswith('data:image'):
            format_, img_str = data.split(';base64,')
            ext = format_.split('/')[-1]
            data = ContentFile(base64.b64decode(img_str),
                               name=f'{uuid.uuid4()}.{ext}')
        return super().to_internal_value(data)
```

Метод `to_internal_value` — это точка входа: DRF вызывает его, чтобы
превратить «сырое» значение из JSON во внутренний объект (здесь — в файл).

### 2.4 Переиспользуемая валидация дублей

И теги, и ингредиенты не должны повторяться. Логика вынесена в функцию
[`validate_no_duplicates()`](../../backend/recipes/validators.py:10), которая
принимает «как достать ключ» из элемента:

```python
def validate_tags(self, value):
    return validate_no_duplicates(value, 'Теги')          # ключ = item.id

def validate_ingredients(self, value):
    return validate_no_duplicates(
        value, 'Ингредиенты', key_func=lambda item: item['id'])  # ключ = item['id']
```

### 2.5 Запись состава «одним запросом»

Вместо цикла с отдельными `create()` используется `bulk_create`:

```python
def _save_ingredients(self, recipe, ingredients):
    AmountIngredient.objects.bulk_create([
        AmountIngredient(recipe=recipe, ingredient=item['id'],
                         amount=item['amount'])
        for item in ingredients
    ])
```

Это заметно быстрее, когда ингредиентов много. При обновлении сначала
удаляем старый состав, затем создаём новый — это простой и предсказуемый
подход (см. [`update()`](../../backend/recipes/serializers.py:142)).

## 3. Представления (ViewSet) — контроллеры

DRF предоставляет готовые ViewSet'ы, которые нужно лишь настроить.

### 3.1 Справочники только для чтения

Теги и ингредиенты не редактируются через API, поэтому используются
`ReadOnlyModelViewSet`:

```python
class TagViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    pagination_class = None
```

`pagination_class = None` отключает пагинацию: справочник отдаётся целиком.

### 3.2 Фильтрация по началу названия

У ингредиентов реализован поиск через `get_queryset`:

```python
def get_queryset(self):
    queryset = Ingredient.objects.all()
    name = self.request.query_params.get('name')
    if name:
        queryset = queryset.filter(name__istartswith=name)
    return queryset
```

`istartswith` — «начинается с, без учёта регистра». Это дешевле, чем `icontains`,
и подходит для автодополнения.

### 3.3 Полноценный CRUD рецептов

[`RecipeViewSet`](../../backend/recipes/views.py:43) — обычный `ModelViewSet`
плюс несколько дополнительных действий (`@action`).

**Оптимизация запросов** — обязательный приём:

```python
def get_queryset(self):
    queryset = Recipe.objects.select_related('author') \
        .prefetch_related('tags', 'recipe_ingredients__ingredient')
    return filter_recipes(queryset, self.request.query_params, self.request.user)
```

`select_related` — для «один-к-одному/многим-к-одному» (JOIN),
`prefetch_related` — для «многие-ко-многим» (отдельные запросы + склейка в
Python). Без этого на списке из 6 рецептов было бы десятки лишних запросов (N+1).

**Выбор сериализатора по действию:**

```python
def get_serializer_class(self):
    if self.action in ('create', 'update', 'partial_update'):
        return RecipeCreateSerializer
    return RecipeSerializer
```

**Кастомные действия** (`@action`) — это эндпоинты, которых нет в стандартном
CRUD. Например, избранное:

```python
@action(methods=('post', 'delete'), detail=True,
        permission_classes=(IsAuthenticated,))
def favorite(self, request, pk=None):
    return self._toggle(request, self.get_object(), Favorite)
```

`detail=True` означает, что URL содержит `pk`:
`/api/recipes/{pk}/favorite/`. Метод `_toggle` реализует идемпотентную
логику добавления/удаления с проверкой дублей.

### 3.4 Действие без `pk`

Скачивание списка покупок — `detail=False`, потому что относится к
пользователю, а не к конкретному рецепту:

```python
@action(methods=('get',), detail=False,
        permission_classes=(IsAuthenticated,))
def download_shopping_cart(self, request):
    ...
```

URL: `/api/recipes/download_shopping_cart/`.

## 4. Права доступа

Логика «кто что может» вынесена в отдельный класс
[`IsAuthorAdminOrReadOnly`](../../backend/recipes/permissions.py:6):

```python
class IsAuthorAdminOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        return (request.method in SAFE_METHODS
                or obj.author == request.user
                or request.user.is_staff)
```

- `SAFE_METHODS` (GET/HEAD/OPTIONS) — читать могут все;
- изменять — только автор объекта или staff.

Права по действиям дополнительно настраиваются в `get_permissions()`
(создание/изменение/удаление требует авторизации).

## 5. Фильтрация

[`filter_recipes()`](../../backend/recipes/filters.py:4) — чистая функция:
принимает queryset, параметры запроса и пользователя.

```python
def filter_recipes(queryset, params, user):
    tags = params.getlist('tags')
    if tags:
        queryset = queryset.filter(tags__slug__in=tags).distinct()

    author = params.get('author')
    if author:
        queryset = queryset.filter(author__id=author)

    if user.is_authenticated:
        if params.get('is_favorited') == '1':
            queryset = queryset.filter(favorited_by__user=user)
        if params.get('is_in_shopping_cart') == '1':
            queryset = queryset.filter(in_carts__user=user)
    return queryset
```

Обратите внимание:

- `getlist('tags')` — параметр может повторяться (`?tags=a&tags=b`).
- `.distinct()` нужен, потому что фильтр по M2M может дать дубликаты.
- личные фильтры (`is_favorited`, `is_in_shopping_cart`) доступны только
  авторизованным — иначе фильтровать не по чему.

## 6. Сервисный слой

Бизнес-логику выносим из представлений в [`services.py`](../../backend/recipes/services.py:8):

```python
def build_shopping_cart(user):
    recipe_ids = user.shopping_cart.values('recipe')
    return (
        AmountIngredient.objects.filter(recipe_id__in=recipe_ids)
        .values(name=F('ingredient__name'),
                measurement_unit=F('ingredient__measurement_unit'))
        .annotate(total=Sum('amount'))
        .order_by('name')
    )
```

Здесь всё делается **одним SQL-запросом**: фильтрация, группировка
(`.values(...)`), суммирование (`.annotate(Sum(...))`), сортировка.
Это и быстрее, и чище, чем перебирать рецепты в Python.

## 7. Пагинация

Единый класс в [`backend/foodgram/pagination.py`](../../backend/foodgram/pagination.py:6):

```python
class CustomPageNumberPagination(PageNumberPagination):
    page_size = 6
    page_size_query_param = 'limit'
    max_page_size = 100
```

Ответ любой пагинированной ручки имеет вид:

```json
{
  "count": 42,
  "next": "http://.../api/recipes/?page=2&limit=6",
  "previous": null,
  "results": [ ... ]
}
```

## 8. Управляющие команды — загрузка справочников

Django-команды запускаются через `manage.py`. В проекте их три.

[`load_tags`](../../backend/recipes/management/commands/load_tags.py) создаёт
базовые теги:

```python
for tag_data in TAGS:
    Tag.objects.get_or_create(slug=tag_data['slug'], defaults=tag_data)
```

[`load_ingredients`](../../backend/recipes/management/commands/load_ingredients.py)
читает `data/ingredients.json` (или `.csv`) и наполняет справочник.

[`load_recipes`](../../backend/recipes/management/commands/load_recipes.py)
создаёт ~20 демонстрационных рецептов для тестирования. Картинки
**генерируются на лету** библиотекой Pillow (градиент + название блюда),
поэтому они не защищены авторским правом и не требуют доступа к сети.
Команда создаёт демо-пользователя `demo` и умеет пересоздавать данные
флагом `--clear`.

Во всех командах используется `get_or_create`, что делает их
**идемпотентными** — можно запускать повторно без создания дублей.

Запуск:

```bash
python manage.py load_tags
python manage.py load_ingredients
python manage.py load_recipes            # демо-рецепты для тестирования
python manage.py load_recipes --clear    # пересоздать демо-рецепты
```

## 9. Админка

Админка — бесплатный «пульт управления» для контент-менеджера. Пример
продуманной настройки — [`RecipeAdmin`](../../backend/recipes/admin.py:36):

- `inlines = (AmountIngredientInline,)` — состав редактируется прямо в карточке
  рецепта;
- аннотация `Count('favorited_by')` добавляет колонку «В избранном (раз)» —
  видно популярность рецепта без ручного подсчёта.

## 10. Маршрутизация

Корневой [`foodgram/urls.py`](../../backend/foodgram/urls.py:10) подключает:

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('recipes.urls')),        # recipes, tags, ingredients
    path('api/', include('users.urls')),          # users, subscriptions
    path('api/auth/', include('djoser.urls.authtoken')),  # token login/logout
    path('s/<int:recipe_id>/', RecipeShortLinkView.as_view(),
         name='recipe-short-link'),
]
```

Внутри приложений используется `DefaultRouter`, который сам генерирует URL
для всех действий ViewSet. Именно поэтому `/api/recipes/{id}/favorite/`
существует «бесплатно» — достаточно объявить `@action`.

## 11. Итог: путь запроса «создать рецепт»

1. Nginx `/api/` → `backend:8000/api/recipes/` (POST).
2. `DefaultRouter` направляет в `RecipeViewSet.create()`.
3. `get_serializer_class()` возвращает `RecipeCreateSerializer`.
4. Сериализатор валидирует: теги без дублей, ингредиенты без дублей,
   картинка обязательна, `cooking_time ≥ 1`.
5. `Base64ImageField` декодирует картинку в файл.
6. `perform_create()` подставляет `author=request.user`.
7. `create()` сохраняет рецепт, ставит теги, делает `bulk_create` состава.
8. `to_representation()` отдаёт ответ в формате чтения.
9. DRF возвращает `201 Created` с JSON.

## 12. Что почитать дальше

- [Справочник API](../api/api-reference.md) — точные контракты.
- [ADR](../adr/README.md) — почему приняты те или иные решения.
- [Локальный запуск](../development/local-setup.md) — как всё это поднять и
  проверить.
