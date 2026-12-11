# Справочник API Foodgram

> Аудитория: фронтенд-разработчики, интеграторы, тестировщики (QA).
> Цель: зафиксировать методы, параметры, тела запросов и ответы.

## 1. Общие сведения

- **Базовый URL (локально):** `http://127.0.0.1:7000`
- **Префикс API:** `/api/`
- **Формат:** JSON (`Content-Type: application/json`).
- **Кодировка:** UTF-8.
- **Интерактивная документация (ReDoc):** `http://127.0.0.1:7000/api/docs/`
- **Машинная схема:** [`docs/openapi-schema.yml`](../openapi-schema.yml)

## 2. Аутентификация

Используется **токен-аутентификация** DRF.

1. Пользователь отправляет email и пароль на `POST /api/auth/token/login/`.
2. Сервер возвращает `auth_token`.
3. Все защищённые запросы шлют заголовок:

```
Authorization: Token <auth_token>
```

Выход — `POST /api/auth/token/logout/` (удаляет токен на сервере).

Почему именно токен, а не JWT/сессии — см.
[ADR-0001](../adr/0001-token-authentication.md).

### Уровни доступа

| Уровень | Кто | Примеры эндпоинтов |
|---------|-----|--------------------|
| Публичный | любой | `GET /api/recipes/`, `GET /api/tags/`, `GET /api/ingredients/`, регистрация, вход |
| Требует авторизации | вошедший пользователь | избранное, корзина, подписки, создание рецепта, аватар |
| Только автор/staff | владелец объекта | изменение и удаление рецепта |

## 3. Пагинация

Все списочные эндпоинты (кроме тегов и ингредиентов) пагинированы.

Query-параметры:

| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `page` | int | 1 | Номер страницы |
| `limit` | int | 6 | Размер страницы (максимум 100) |

Формат ответа:

```json
{
  "count": 42,
  "next": "http://127.0.0.1:7000/api/recipes/?page=2&limit=6",
  "previous": null,
  "results": [ /* ... */ ]
}
```

## 4. Форматы ошибок

**Ошибки валидации полей** — словарь «поле → список сообщений»:

```json
{ "ingredients": ["Ингредиенты не должны повторяться."] }
```

**Бизнес-ошибки** (кастомные действия) — ключ `errors`:

```json
{ "errors": "Рецепт уже добавлен." }
```

Основные коды:

| Код | Когда |
|-----|-------|
| 200 | Успешный GET/PUT/PATCH |
| 201 | Создано |
| 204 | Успех без тела (DELETE, смена пароля) |
| 400 | Ошибка валидации или бизнес-правила |
| 401 | Не авторизован |
| 403 | Нет прав на объект |
| 404 | Объект не найден |

---

## 5. Пользователи и авторизация

### 5.1 Регистрация — `POST /api/users/`

Доступ: публичный. **Не требует** токена.

Тело запроса:

| Поле | Тип | Обязательное |
|------|-----|--------------|
| `email` | string | да |
| `username` | string | да |
| `first_name` | string | да |
| `last_name` | string | да |
| `password` | string | да |

```bash
curl -X POST http://127.0.0.1:7000/api/users/ \
  -H "Content-Type: application/json" \
  -d '{"email":"cook@example.com","username":"cook","first_name":"Иван",
       "last_name":"Повар","password":"StrongPass123"}'
```

Ответ `201`:

```json
{
  "email": "cook@example.com",
  "id": 1,
  "username": "cook",
  "first_name": "Иван",
  "last_name": "Повар"
}
```

### 5.2 Вход — `POST /api/auth/token/login/`

Доступ: публичный.

| Поле | Тип | Обязательное |
|------|-----|--------------|
| `email` | string | да |
| `password` | string | да |

Ответ `200`:

```json
{ "auth_token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b" }
```

### 5.3 Выход — `POST /api/auth/token/logout/`

Доступ: авторизованный. Заголовок `Authorization: Token <token>`.
Ответ `204` без тела.

### 5.4 Профиль текущего пользователя — `GET /api/users/me/`

Доступ: авторизованный.

Ответ `200`:

```json
{
  "email": "cook@example.com",
  "id": 1,
  "username": "cook",
  "first_name": "Иван",
  "last_name": "Повар",
  "is_subscribed": false,
  "avatar": "http://127.0.0.1:7000/media/users/avatars/ava.png"
}
```

`avatar` может быть `null`.

### 5.5 Профиль пользователя — `GET /api/users/{id}/`

Доступ: публичный. Поля те же, что у `me`. Поле `is_subscribed` показывает,
подписан ли **текущий** пользователь на этого.

### 5.6 Список пользователей — `GET /api/users/`

Доступ: публичный. Пагинированный список профилей (формат `User`).

### 5.7 Смена пароля — `POST /api/users/set_password/`

Доступ: авторизованный.

| Поле | Тип | Обязательное |
|------|-----|--------------|
| `current_password` | string | да |
| `new_password` | string | да |

Ответ `204`.

### 5.8 Сброс пароля — `POST /api/users/reset_password/`

Доступ: публичный.

| Поле | Тип |
|------|-----|
| `email` | string |

Ответ `204`. (Отправка письма зависит от настройки почты Djoser.)

### 5.9 Аватар — `PUT /api/users/me/avatar/`

Доступ: авторизованный. Картинка передаётся в base64.

| Поле | Тип | Описание |
|------|-----|----------|
| `avatar` | string | `data:image/png;base64,....` |

Ответ `200`:

```json
{ "avatar": "http://127.0.0.1:7000/media/users/avatars/xxx.png" }
```

Удаление — `DELETE /api/users/me/avatar/` → `204`.

### 5.10 Мои подписки — `GET /api/users/subscriptions/`

Доступ: авторизованный. Пагинированный список авторов с их рецептами.

Query-параметры:

| Параметр | Описание |
|----------|----------|
| `page`, `limit` | пагинация |
| `recipes_limit` | сколько рецептов автора показать (целое число) |

Элемент списка — `UserWithRecipes`:

```json
{
  "email": "chef@example.com",
  "id": 2,
  "username": "chef",
  "first_name": "Пётр",
  "last_name": "Шеф",
  "is_subscribed": true,
  "avatar": null,
  "recipes": [
    {"id": 10, "name": "Борщ", "image": "...", "cooking_time": 90}
  ],
  "recipes_count": 5
}
```

Если `recipes_limit` не целое число — `400`
`{"recipes_limit": ["Должно быть целым числом"]}`.

### 5.11 Подписка — `POST /api/users/{id}/subscribe/`

Доступ: авторизованный. Ответ `201` — объект `UserWithRecipes` автора.

Ошибки:

- `400` `{"errors": "Нельзя подписаться на себя"}`
- `400` `{"errors": "Вы уже подписаны на этого автора"}`

### 5.12 Отписка — `DELETE /api/users/{id}/subscribe/`

Доступ: авторизованный. Ответ `204`.

Ошибка: `400` `{"errors": "Вы не были подписаны на этого автора"}`.

---

## 6. Теги

### 6.1 Список тегов — `GET /api/tags/`

Доступ: публичный. **Без пагинации** — массив целиком.

```json
[
  {"id": 1, "name": "Завтрак", "slug": "breakfast"},
  {"id": 2, "name": "Обед", "slug": "lunch"}
]
```

### 6.2 Тег — `GET /api/tags/{id}/`

Доступ: публичный. Один объект `Tag`.

---

## 7. Ингредиенты

### 7.1 Список ингредиентов — `GET /api/ingredients/`

Доступ: публичный. **Без пагинации.**

Query-параметры:

| Параметр | Описание |
|----------|----------|
| `name` | Фильтр по началу названия (без учёта регистра) |

```bash
curl "http://127.0.0.1:7000/api/ingredients/?name=сахар"
```

```json
[
  {"id": 5, "name": "сахар", "measurement_unit": "г"},
  {"id": 6, "name": "сахарная пудра", "measurement_unit": "г"}
]
```

### 7.2 Ингредиент — `GET /api/ingredients/{id}/`

Доступ: публичный. Один объект `Ingredient`.

---

## 8. Рецепты

### 8.1 Список рецептов — `GET /api/recipes/`

Доступ: публичный (личные фильтры требуют авторизации).

Query-параметры:

| Параметр | Тип | Описание |
|----------|-----|----------|
| `page` | int | Номер страницы |
| `limit` | int | Размер страницы |
| `tags` | string (можно повторять) | Фильтр по слагам тегов |
| `author` | int | Фильтр по id автора |
| `is_favorited` | 0/1 | Только избранное текущего пользователя |
| `is_in_shopping_cart` | 0/1 | Только корзина текущего пользователя |

```bash
curl "http://127.0.0.1:7000/api/recipes/?tags=breakfast&tags=lunch&limit=6"
```

Элемент списка — `Recipe` (см. схему ниже).

### 8.2 Создание рецепта — `POST /api/recipes/`

Доступ: авторизованный. Автор подставляется автоматически.

Тело запроса:

| Поле | Тип | Обязательное | Примечание |
|------|-----|--------------|------------|
| `name` | string | да | Название |
| `image` | string | да | `data:image/...;base64,...` |
| `text` | string | да | Описание |
| `cooking_time` | int ≥ 1 | да | Минуты |
| `tags` | int[] | да, непустой | id тегов |
| `ingredients` | object[] | да, непустой | `[{"id": 1, "amount": 100}]` |

```bash
curl -X POST http://127.0.0.1:7000/api/recipes/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token <token>" \
  -d '{
        "name": "Омлет",
        "image": "data:image/png;base64,iVBORw0KGgo...",
        "text": "Взбить и пожарить",
        "cooking_time": 10,
        "tags": [1],
        "ingredients": [{"id": 5, "amount": 2}, {"id": 7, "amount": 50}]
      }'
```

Ответ `201` — объект `Recipe`.

Ошибки валидации:

- `{"tags": ["Теги не должны повторяться."]}`
- `{"ingredients": ["Ингредиенты не должны повторяться."]}`
- `{"image": ["Загрузите изображение рецепта."]}`

### 8.3 Рецепт — `GET /api/recipes/{id}/`

Доступ: публичный. Объект `Recipe`.

### 8.4 Обновление рецепта — `PUT /api/recipes/{id}/`

Доступ: автор или staff. Тело — как при создании.

> ⚠️ `PATCH` работает **как** `PUT` (частичное обновление отключено намеренно),
> см. [ADR-0004](../adr/0004-thin-views-service-layer.md). Присылайте полное
> тело. `image` при обновлении можно не передавать — прежняя картинка
> сохранится.

### 8.5 Удаление рецепта — `DELETE /api/recipes/{id}/`

Доступ: автор или staff. Ответ `204`.

### 8.6 Избранное — `POST` / `DELETE /api/recipes/{id}/favorite/`

Доступ: авторизованный.

- `POST` → `201` с короткой карточкой рецепта;
- `DELETE` → `204`.

Ошибки: `400` `{"errors": "Рецепт уже добавлен."}` /
`{"errors": "Рецепта нет в списке."}`.

### 8.7 Список покупок — `POST` / `DELETE /api/recipes/{id}/shopping_cart/`

Доступ: авторизованный. Логика и коды — как у избранного.

### 8.8 Скачать список покупок — `GET /api/recipes/download_shopping_cart/`

Доступ: авторизованный. Возвращает **текстовый файл**
(`text/plain; charset=utf-8`, `Content-Disposition: attachment`).

```
Список покупок

1. сахар — 250 г
2. соль — 5 г
```

Если корзина пуста — строка `Корзина пуста.`

### 8.9 Короткая ссылка — `GET /api/recipes/{id}/get-link/`

Доступ: публичный.

```json
{ "short-link": "http://127.0.0.1:7000/s/10/" }
```

Переход по `/s/{id}/` делает редирект на страницу рецепта
`/recipes/{id}` (см. [`RecipeShortLinkView`](../../backend/recipes/views.py:140)).

---

## 9. Схемы объектов (components)

### 9.1 `Tag`

| Поле | Тип |
|------|-----|
| `id` | int |
| `name` | string |
| `slug` | string |

### 9.2 `Ingredient`

| Поле | Тип |
|------|-----|
| `id` | int |
| `name` | string |
| `measurement_unit` | string |

### 9.3 `User`

| Поле | Тип |
|------|-----|
| `email` | string |
| `id` | int |
| `username` | string |
| `first_name` | string |
| `last_name` | string |
| `is_subscribed` | bool |
| `avatar` | string \| null |

### 9.4 `UserWithRecipes`

`User` + поля `recipes` (массив `RecipeShort`) и `recipes_count` (int).

### 9.5 `RecipeShort`

| Поле | Тип |
|------|-----|
| `id` | int |
| `name` | string |
| `image` | string |
| `cooking_time` | int |

### 9.6 `Recipe`

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | int | |
| `tags` | `Tag[]` | Теги |
| `author` | `User` | Автор |
| `ingredients` | `RecipeIngredient[]` | Состав |
| `name` | string | Название |
| `image` | string | URL картинки |
| `text` | string | Описание |
| `cooking_time` | int | Минуты |
| `is_favorited` | bool | В избранном у текущего пользователя |
| `is_in_shopping_cart` | bool | В корзине у текущего пользователя |

### 9.7 `RecipeIngredient`

| Поле | Тип |
|------|-----|
| `id` | int (id ингредиента) |
| `name` | string |
| `measurement_unit` | string |
| `amount` | int |

---

## 10. Полная таблица эндпоинтов

| Метод | Путь | Доступ | Назначение |
|-------|------|--------|------------|
| POST | `/api/users/` | публичный | Регистрация |
| GET | `/api/users/` | публичный | Список пользователей |
| GET | `/api/users/{id}/` | публичный | Профиль пользователя |
| GET | `/api/users/me/` | авторизованный | Свой профиль |
| POST | `/api/users/set_password/` | авторизованный | Смена пароля |
| POST | `/api/users/reset_password/` | публичный | Сброс пароля |
| PUT | `/api/users/me/avatar/` | авторизованный | Загрузить аватар |
| DELETE | `/api/users/me/avatar/` | авторизованный | Удалить аватар |
| GET | `/api/users/subscriptions/` | авторизованный | Мои подписки |
| POST | `/api/users/{id}/subscribe/` | авторизованный | Подписаться |
| DELETE | `/api/users/{id}/subscribe/` | авторизованный | Отписаться |
| POST | `/api/auth/token/login/` | публичный | Получить токен |
| POST | `/api/auth/token/logout/` | авторизованный | Выйти |
| GET | `/api/tags/` | публичный | Список тегов |
| GET | `/api/tags/{id}/` | публичный | Тег |
| GET | `/api/ingredients/` | публичный | Список ингредиентов |
| GET | `/api/ingredients/{id}/` | публичный | Ингредиент |
| GET | `/api/recipes/` | публичный | Список рецептов |
| POST | `/api/recipes/` | авторизованный | Создать рецепт |
| GET | `/api/recipes/{id}/` | публичный | Рецепт |
| PUT | `/api/recipes/{id}/` | автор/staff | Обновить рецепт |
| PATCH | `/api/recipes/{id}/` | автор/staff | Обновить (как PUT) |
| DELETE | `/api/recipes/{id}/` | автор/staff | Удалить рецепт |
| POST | `/api/recipes/{id}/favorite/` | авторизованный | В избранное |
| DELETE | `/api/recipes/{id}/favorite/` | авторизованный | Из избранного |
| POST | `/api/recipes/{id}/shopping_cart/` | авторизованный | В корзину |
| DELETE | `/api/recipes/{id}/shopping_cart/` | авторизованный | Из корзины |
| GET | `/api/recipes/download_shopping_cart/` | авторизованный | Скачать список покупок |
| GET | `/api/recipes/{id}/get-link/` | публичный | Короткая ссылка |
| GET | `/s/{id}/` | публичный | Редирект на рецепт |
| GET | `/api/docs/` | публичный | ReDoc-документация |

## 11. Проверка через Postman

Готовая коллекция лежит в
[`postman_collection/foodgram.postman_collection.json`](../../postman_collection/foodgram.postman_collection.json).
Инструкция — в
[`postman_collection/README.md`](../../postman_collection/README.md).
