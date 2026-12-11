# Foodgram — «Продуктовый помощник»

[![Сайт Foodgram](https://img.shields.io/badge/🌐_Сайт_проекта-foodgramdev.duckdns.org-336633?style=for-the-badge&logo=googlechrome&logoColor=white)](https://foodgramdev.duckdns.org/)

[![Backend tests](https://github.com/PyStorm10x/foodgram/actions/workflows/main.yml/badge.svg)](https://github.com/PyStorm10x/foodgram/actions)

[![Python](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/)
[![Django](https://img.shields.io/badge/django-5.1-green)](https://www.djangoproject.com/)

Foodgram — сервис для публикации рецептов. Пользователи делятся рецептами,
подписываются на любимых авторов, добавляют рецепты в избранное и список
покупок, а сервис сам собирает список ингредиентов по выбранным рецептам —
суммирует количества и скачивается одним текстовым файлом.

## Возможности

- Регистрация и авторизация (токен-аутентификация DRF, Djoser).
- Публикация рецептов с тегами, ингредиентами, временем приготовления и фото.
- Подписки на других пользователей с лентой «Мои подписки».
- Избранное и список покупок: добавление, удаление, защита от дублей.
- Скачивание списка покупок с суммарным количеством ингредиентов.
- Фильтрация рецептов по тегам, автору, вхождению в избранное и корзину.
- Быстрый поиск ингредиентов по началу названия.
- Короткая ссылка на каждый рецепт (`/s/<id>/`).

## Документация

Полный пакет документации — в каталоге [`docs/`](docs/README.md). Он разбит
по аудиториям:

| Раздел | Для кого | Ссылка |
|--------|----------|--------|
| Архитектурный обзор | разработчики, аналитики | [`docs/architecture/overview.md`](docs/architecture/overview.md) |
| Модель данных (ER) | разработчики, аналитики, DBA | [`docs/architecture/data-model.md`](docs/architecture/data-model.md) |
| Внутреннее устройство бэкенда | junior-разработчики | [`docs/architecture/backend-internals.md`](docs/architecture/backend-internals.md) |
| Справочник API | фронтендеры, интеграторы, QA | [`docs/api/api-reference.md`](docs/api/api-reference.md) |
| Пользовательская инструкция | пользователи, сотрудники | [`docs/user-guide/user-guide.md`](docs/user-guide/user-guide.md) |
| ADR — журнал решений | команда | [`docs/adr/README.md`](docs/adr/README.md) |
| Локальный запуск и разработка | разработчики | [`docs/development/local-setup.md`](docs/development/local-setup.md) |

## Стек

**Backend:** Python 3.12, Django 5.1, Django REST Framework, Djoser,
PostgreSQL, Gunicorn.

**Frontend:** React, сервис собирается в Docker-образ.

**Инфраструктура:** Docker Compose, Nginx (gateway), GitHub Actions —
тестирование, сборка и публикация образов в Docker Hub, деплой на сервер
по SSH и уведомления в Telegram.

## API

Основные эндпоинты (`/api/`):

| Метод   | Путь                          | Назначение                             |
|---------|-------------------------------|----------------------------------------|
| GET     | `/api/recipes/`               | Список рецептов с фильтрацией          |
| POST    | `/api/recipes/`               | Создание рецепта (авторизован)         |
| GET     | `/api/recipes/{id}/`          | Страница рецепта                       |
| PUT     | `/api/recipes/{id}/`          | Полное обновление рецепта (автор/админ)|
| DELETE  | `/api/recipes/{id}/`          | Удаление рецепта (автор/админ)         |
| POST    | `/api/recipes/{id}/favorite/` | Добавить рецепт в избранное            |
| DELETE  | `/api/recipes/{id}/favorite/` | Убрать рецепт из избранного            |
| POST    | `/api/recipes/{id}/shopping_cart/` | Добавить в список покупок         |
| GET     | `/api/recipes/download_shopping_cart/` | Скачать список покупок (.txt) |
| GET     | `/api/recipes/{id}/get-link/` | Короткая ссылка на рецепт              |
| GET     | `/api/ingredients/`           | Список ингредиентов (?name= — поиск)   |
| GET     | `/api/tags/`                  | Список тегов                           |
| GET     | `/api/users/me/`              | Профиль текущего пользователя          |
| PUT     | `/api/users/me/avatar/`       | Загрузить аватар                       |
| DELETE  | `/api/users/me/avatar/`       | Удалить аватар                         |
| GET     | `/api/users/subscriptions/`   | Мои подписки (с ?recipes_limit=)       |
| POST    | `/api/users/{id}/subscribe/`  | Подписаться на автора                  |

Полная документация API доступна после запуска:
`http://127.0.0.1:7000/api/docs/` (ReDoc). Подробный справочник методов — в
[`docs/api/api-reference.md`](docs/api/api-reference.md).

## Запуск проекта локально

Требуется установленный Docker и Docker Compose.

1. Клонируйте репозиторий:

```bash
git clone https://github.com/PyStorm10x/foodgram.git
cd foodgram
```

2. Создайте файл `.env` в корне проекта (см. шаблон ниже).

3. Поднимите контейнеры. Для сборки из исходников используйте
   [`infra/docker-compose.yml`](infra/docker-compose.yml):

```bash
docker compose -f infra/docker-compose.yml --project-directory . up -d --build
```

> Альтернатива — готовые образы из Docker Hub
> ([`infra/docker-compose.production.yml`](infra/docker-compose.production.yml)):
> `docker compose -f infra/docker-compose.production.yml up -d`.

4. Выполните миграции и соберите статику:

```bash
docker compose -f infra/docker-compose.yml exec backend python manage.py migrate
docker compose -f infra/docker-compose.yml exec backend python manage.py collectstatic --noinput
```

5. Загрузите справочники, демо-рецепты и создайте суперпользователя:

```bash
docker compose -f infra/docker-compose.yml exec backend python manage.py load_tags
docker compose -f infra/docker-compose.yml exec backend python manage.py load_ingredients
docker compose -f infra/docker-compose.yml exec backend python manage.py load_recipes
docker compose -f infra/docker-compose.yml exec backend python manage.py createsuperuser
```

> `load_recipes` создаёт ~20 демонстрационных рецептов с генерируемыми
> изображениями (свободны от авторских прав) и демо-пользователя `demo`
> (пароль `demo12345`) — удобно для тестирования. Команда идемпотентна,
> а флаг `--clear` пересоздаёт демо-рецепты.

Проект будет доступен на `http://127.0.0.1:7000/` (SPA), API — на
`http://127.0.0.1:7000/api/`, админка — на `http://127.0.0.1:7000/admin/`.

### Шаблон .env

```env
SECRET_KEY=your-django-secret-key
DEBUG=false
ALLOWED_HOSTS=127.0.0.1,localhost,your-domain.com
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:7000
POSTGRES_DB=foodgram
POSTGRES_USER=foodgram_user
POSTGRES_PASSWORD=change-me
DB_HOST=db
DB_PORT=5432
```

## Деплой на сервер

- Подготовьте сервер: Docker, Docker Compose, nginx на 80/443 порту.
- Добавьте секреты в репозиторий GitHub (Settings → Secrets):

| Секрет             | Назначение                          |
|--------------------|-------------------------------------|
| `DOCKER_USERNAME`  | Логин Docker Hub                    |
| `DOCKER_PASSWORD`  | Токен доступа Docker Hub            |
| `HOST`             | IP-адрес сервера                    |
| `USER`             | Пользователь для подключения по SSH |
| `SSH_KEY`          | Приватный SSH-ключ                  |
| `TELEGRAM_TO`      | ID чата для уведомлений             |
| `TELEGRAM_TOKEN`   | Токен Telegram-бота                 |

- Пуш в ветку `main` запускает пайплайн: тесты → сборка трёх образов →
  копирование [`infra/docker-compose.production.yml`](infra/docker-compose.production.yml)
  на сервер → перезапуск контейнеров, миграции и сборка статики → сообщение
  в Telegram.

## Запуск тестов

```bash
pip install -r backend/requirements.txt
pytest tests/ -qq
```

Линтер стиля:

```bash
python -m flake8 backend/
```

## Автор

[PyStorm10x](https://github.com/PyStorm10x) — учебный проект
Яндекс Практикума.
