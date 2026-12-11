# Модель данных Foodgram

> Аудитория: разработчики, аналитики, DBA.
> Цель: понять, какие сущности есть в системе, как они связаны и какие
> ограничения целостности действуют.

## 1. Диаграмма «сущность–связь»

```mermaid
erDiagram
    CUSTOMUSER ||--o{ RECIPE : "автор"
    CUSTOMUSER ||--o{ SUBSCRIPTION : "подписчик"
    CUSTOMUSER ||--o{ SUBSCRIPTION : "автор"
    CUSTOMUSER ||--o{ FAVORITE : "добавляет"
    CUSTOMUSER ||--o{ SHOPPINGCART : "добавляет"

    RECIPE ||--o{ AMOUNTINGREDIENT : "состав"
    INGREDIENT ||--o{ AMOUNTINGREDIENT : "входит в"

    RECIPE }o--o{ TAG : "теги"
    RECIPE ||--o{ FAVORITE : "в избранном"
    RECIPE ||--o{ SHOPPINGCART : "в корзине"

    CUSTOMUSER {
        bigint id PK
        varchar email UK
        varchar username UK
        varchar first_name
        varchar last_name
        varchar avatar
        varchar password
        bool is_staff
        bool is_active
    }
    SUBSCRIPTION {
        bigint id PK
        bigint user_id FK "подписчик"
        bigint author_id FK "автор"
    }
    RECIPE {
        bigint id PK
        bigint author_id FK
        varchar name
        varchar image
        text text
        smallint cooking_time
        datetime pub_date
    }
    TAG {
        bigint id PK
        varchar name UK
        varchar slug UK
    }
    INGREDIENT {
        bigint id PK
        varchar name
        varchar measurement_unit
    }
    AMOUNTINGREDIENT {
        bigint id PK
        bigint recipe_id FK
        bigint ingredient_id FK
        smallint amount
    }
    FAVORITE {
        bigint id PK
        bigint user_id FK
        bigint recipe_id FK
    }
    SHOPPINGCART {
        bigint id PK
        bigint user_id FK
        bigint recipe_id FK
    }
```

## 2. Сущности

### 2.1 `CustomUser` — пользователь

Определена в [`backend/users/models.py`](../../backend/users/models.py:9),
наследует `AbstractUser`.

| Поле | Тип | Ограничения | Описание |
|------|-----|-------------|----------|
| `id` | BigAutoField | PK | Идентификатор |
| `email` | EmailField | **unique** | Логин пользователя |
| `username` | CharField(150) | unique, валидатор | Имя пользователя |
| `first_name` | CharField(150) | обязательное | Имя |
| `last_name` | CharField(150) | обязательное | Фамилия |
| `avatar` | ImageField | null/blank | Аватар (`users/avatars/`) |
| `password` | — | — | Хеш пароля (из `AbstractUser`) |
| `is_staff`, `is_active`, `is_superuser` | — | — | Стандартные флаги Django |

Особенности:

- `USERNAME_FIELD = 'email'` — вход выполняется по email.
- `REQUIRED_FIELDS = ['username', 'first_name', 'last_name']` — обязательны
  при создании суперпользователя.
- Настроена как `AUTH_USER_MODEL` в [`settings.py`](../../backend/foodgram/settings.py:30).

Почему вход по email — см. [ADR-0002](../adr/0002-custom-user-email-login.md).

### 2.2 `Subscription` — подписка

Связь «много-ко-многим» пользователей сами с собой: кто на кого подписан.

| Поле | Тип | Описание |
|------|-----|----------|
| `user` | FK → CustomUser | Подписчик (`related_name='subscriptions'`) |
| `author` | FK → CustomUser | Автор (`related_name='subscribers'`) |

Ограничение: `UniqueConstraint(user, author)` — нельзя подписаться дважды.

### 2.3 `Tag` — тег

Определена в [`backend/recipes/models.py`](../../backend/recipes/models.py:8).

| Поле | Тип | Ограничения |
|------|-----|-------------|
| `name` | CharField(200) | **unique** |
| `slug` | SlugField(200) | **unique** |

Базовые теги («Завтрак», «Обед», «Ужин») создаются командой
[`load_tags`](../../backend/recipes/management/commands/load_tags.py).

### 2.4 `Ingredient` — ингредиент

| Поле | Тип | Описание |
|------|-----|----------|
| `name` | CharField(200) | Название |
| `measurement_unit` | CharField(200) | Единица измерения (г, мл, шт.) |

Ограничения: `UniqueConstraint(name, measurement_unit)` — пары
«название + единица» уникальны. Сортировка по `name`.
Справочник загружается командой
[`load_ingredients`](../../backend/recipes/management/commands/load_ingredients.py).

### 2.5 `Recipe` — рецепт

Центральная сущность.

| Поле | Тип | Описание |
|------|-----|----------|
| `author` | FK → CustomUser | Автор (`related_name='recipes'`) |
| `name` | CharField(200) | Название |
| `image` | ImageField | Картинка (`recipes/`) |
| `text` | TextField | Описание/шаги приготовления |
| `cooking_time` | PositiveSmallIntegerField | Время в минутах |
| `tags` | M2M → Tag | Теги |
| `ingredients` | M2M → Ingredient (через `AmountIngredient`) | Состав |
| `pub_date` | DateTimeField(auto_now_add) | Дата публикации |

Сортировка по умолчанию — `-pub_date` (новые сверху).

### 2.6 `AmountIngredient` — ингредиент в рецепте

Промежуточная модель связи `Recipe ↔ Ingredient` с дополнительным полем
«количество».

| Поле | Тип | Описание |
|------|-----|----------|
| `recipe` | FK → Recipe | `related_name='recipe_ingredients'` |
| `ingredient` | FK → Ingredient | Ингредиент |
| `amount` | PositiveSmallIntegerField | Количество |

Ограничение: `UniqueConstraint(recipe, ingredient)` — ингредиент в одном
рецепте указывается один раз. Именно через эту модель работает агрегация
списка покупок.

### 2.7 `Favorite` — избранное

| Поле | Тип | Описание |
|------|-----|----------|
| `user` | FK → CustomUser | `related_name='favorites'` |
| `recipe` | FK → Recipe | `related_name='favorited_by'` |

Ограничение: `UniqueConstraint(user, recipe)`.

### 2.8 `ShoppingCart` — список покупок

| Поле | Тип | Описание |
|------|-----|----------|
| `user` | FK → CustomUser | `related_name='shopping_cart'` |
| `recipe` | FK → Recipe | `related_name='in_carts'` |

Ограничение: `UniqueConstraint(user, recipe)`.

## 3. Ограничения целостности (сводно)

| Ограничение | Где | Смысл |
|-------------|-----|-------|
| `unique_ingredient` | `Ingredient` | Нет двух «соль, г» |
| `unique_recipe_ingredient` | `AmountIngredient` | Ингредиент в рецепте один раз |
| `unique_favorite` | `Favorite` | Рецепт в избранном один раз |
| `unique_shopping_cart` | `ShoppingCart` | Рецепт в корзине один раз |
| `unique_subscription` | `Subscription` | Подписка на автора один раз |
| `email` unique | `CustomUser` | Один аккаунт — один email |
| `username` unique | `CustomUser` | Уникальный юзернейм |

Поведение при удалении: все внешние ключи используют `on_delete=CASCADE` —
удаление пользователя каскадно удаляет его рецепты, подписки, избранное и
корзину; удаление рецепта каскадно удаляет записи состава и связи.

## 4. Индексы и производительность

- `ordering = ('name',)` у `Ingredient` — ускоряет и упорядочивает вывод
  справочника.
- `ordering = ('-pub_date',)` у `Recipe` — свежие рецепты первыми.
- В [`RecipeViewSet.get_queryset()`](../../backend/recipes/views.py:49)
  применяются `select_related` и `prefetch_related` для устранения N+1.
- Список покупок агрегируется в БД запросом с `Sum` в
  [`build_shopping_cart()`](../../backend/recipes/services.py:8).

## 5. Миграции

Миграции лежат в:

- [`backend/users/migrations/`](../../backend/users/migrations/) — пользователи
  и подписки;
- [`backend/recipes/migrations/`](../../backend/recipes/migrations/) — теги,
  ингредиенты, рецепты и связи.

Применить миграции:

```bash
docker compose -f infra/docker-compose.production.yml exec backend \
  python manage.py migrate
```

## 6. Пример: как строится список покупок

```mermaid
flowchart LR
    A["ShoppingCart\n(пользователь → рецепты)"] --> B["AmountIngredient\n(состав этих рецептов)"]
    B --> C["GROUP BY ингредиент\nSUM(amount)"]
    C --> D["Список:\nназвание — сумма единица"]
```

Реализация — [`build_shopping_cart()`](../../backend/recipes/services.py:8):
берём рецепты из корзины пользователя, фильтруем состав, группируем по
названию и единице измерения и суммируем количества. Результат отдаётся
текстовым файлом из
[`download_shopping_cart()`](../../backend/recipes/views.py:114).

Почему агрегация делается в БД — см.
[ADR-0005](../adr/0005-shopping-cart-db-aggregation.md).
