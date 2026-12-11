# Архитектурный обзор Foodgram

> Аудитория: разработчики, аналитики, тимлиды.
> Цель: за 10–15 минут понять, из чего состоит система и как проходит запрос.

## 1. Что делает система

**Foodgram** — сервис публикации кулинарных рецептов. Пользователь может:

- зарегистрироваться и войти (авторизация по токену);
- публиковать рецепты с фото, тегами, составом и временем готовки;
- подписываться на других авторов и видеть их рецепты;
- добавлять рецепты в **избранное**;
- складывать рецепты в **список покупок** и скачивать его одним
  текстовым файлом (ингредиенты суммируются);
- фильтровать рецепты по тегам, автору, избранному и корзине;
- получать короткую ссылку на рецепт.

## 2. Высокоуровневая архитектура

Система — это классическое **разделение фронтенда и бэкенда** (SPA + REST API),
развёрнутое в четырёх контейнерах под управлением Docker Compose.

```mermaid
flowchart LR
    User([Пользователь / браузер])

    subgraph Host["Хост-машина (или сервер)"]
        GW["gateway\nNginx :80\n(порт 7000 наружу)"]
        BE["backend\nDjango + DRF\nGunicorn :8000"]
        FE["frontend\nReact build\n(сборка в статику)"]
        DB[("db\nPostgreSQL 13.10")]
    end

    User -->|HTTP :7000| GW
    GW -->|"/api/, /admin/, /s/"| BE
    GW -->|"статика React (/, /static/)"| FE
    GW -->|"/media/"| BE
    BE -->|SQL| DB
```

Компоненты:

| Сервис | Образ / сборка | Роль |
|--------|----------------|------|
| `gateway` | [`infra/Dockerfile`](../../infra/Dockerfile), Nginx 1.22.1 | Точка входа, маршрутизация, отдача статики и медиа |
| `backend` | [`backend/Dockerfile`](../../backend/Dockerfile), Python 3.12 | REST API, бизнес-логика, работа с БД |
| `frontend` | [`frontend/Dockerfile`](../../frontend/Dockerfile), Node 21 | Сборка React-приложения в статичные файлы |
| `db` | `postgres:13.10` | Хранение данных |

Определение сервисов — в [`infra/docker-compose.yml`](../../infra/docker-compose.yml)
(локальная разработка) и [`infra/docker-compose.production.yml`](../../infra/docker-compose.production.yml)
(продакшн, образы тянутся из Docker Hub).

> Подробнее о выборе такого состава — см. [ADR-0007](../adr/0007-docker-nginx-gateway.md).

## 3. Поток запроса (request flow)

Разберём путь типичного запроса «получить список рецептов»:

```mermaid
sequenceDiagram
    participant B as Браузер (React)
    participant N as Nginx (gateway)
    participant D as Django/DRF (backend)
    participant P as PostgreSQL

    B->>N: GET /api/recipes/?page=1&limit=6
    N->>D: proxy_pass http://backend:8000/api/recipes/...
    D->>D: Router → RecipeViewSet.list()
    D->>P: SELECT рецептов (+ join автора, тегов, состава)
    P-->>D: строки
    D->>D: RecipeSerializer + пагинация
    D-->>N: JSON {count, next, previous, results}
    N-->>B: 200 OK JSON
```

Ключевые точки маршрутизации Nginx (файл [`infra/nginx.conf`](../../infra/nginx.conf)):

| Location | Назначение |
|----------|------------|
| `/api/docs/` | Отдаёт ReDoc (`docs/redoc.html`) |
| `/api/` | Проксирует на `backend:8000/api/` |
| `/s/` | Проксирует короткие ссылки на `backend:8000/s/` |
| `/admin/` | Проксирует админку Django |
| `/media/` | Отдаёт загруженные файлы (фото, аватары) |
| `/static/` | Отдаёт собранную статику (в т.ч. админки/DRF) |
| `/` | SPA-роутинг: `try_files … /index.html` |

## 4. Структура репозитория

```
foodgram/
├── backend/              # Django-проект
│   ├── foodgram/         # Конфигурация проекта (settings, urls, wsgi)
│   ├── recipes/          # Приложение рецептов
│   ├── users/            # Приложение пользователей
│   ├── requirements.txt  # Python-зависимости
│   └── Dockerfile
├── frontend/             # React-приложение (SPA)
│   └── src/
│       ├── api/          # Клиент REST API
│       ├── components/   # Переиспользуемые UI-компоненты
│       ├── contexts/     # React Context (auth, user, recipes)
│       └── pages/        # Экраны приложения
├── infra/                # Docker Compose, Nginx, Dockerfile шлюза
├── data/                 # Справочники (ingredients.csv/json)
├── docs/                 # ← вы здесь
├── postman_collection/   # Коллекция запросов для Postman
├── tests/                # Тесты структуры и деплоя
└── foodgram_workflow.yml # CI/CD-пайплайн GitHub Actions
```

## 5. Бэкенд: слоистая архитектура

Бэкенд разделён на **два Django-приложения** по предметным областям:

- **`users`** — пользователи, подписки, авторизация, аватар.
- **`recipes`** — теги, ингредиенты, рецепты, избранное, список покупок.

Каждое приложение построено по слоям с чёткой ответственностью:

```mermaid
flowchart TD
    URL["urls.py\nмаршрутизация"] --> VIEW["views.py\nконтроллеры (ViewSet)"]
    VIEW --> PERM["permissions.py\nправа доступа"]
    VIEW --> FILT["filters.py\nфильтрация query-параметров"]
    VIEW --> SER["serializers.py\nпреобразование JSON ↔ модель"]
    SER --> VAL["validators.py\nпереиспользуемые валидации"]
    SER --> UTIL["utils.py\nвспомогательные поля"]
    VIEW --> SVC["services.py\nбизнес-логика"]
    SVC --> MOD["models.py\nORM-модели"]
    SER --> MOD
    MOD --> DB[("PostgreSQL")]
```

| Слой | Файл | Ответственность |
|------|------|-----------------|
| Маршрутизация | [`backend/recipes/urls.py`](../../backend/recipes/urls.py), [`backend/users/urls.py`](../../backend/users/urls.py) | Связывает URL с ViewSet через `DefaultRouter` |
| Представления | [`backend/recipes/views.py`](../../backend/recipes/views.py), [`backend/users/views.py`](../../backend/users/views.py) | Обрабатывают HTTP, вызывают сериализаторы и сервисы |
| Права | [`backend/recipes/permissions.py`](../../backend/recipes/permissions.py) | Кто что может делать |
| Фильтры | [`backend/recipes/filters.py`](../../backend/recipes/filters.py) | Фильтрация списка рецептов |
| Сериализаторы | [`backend/recipes/serializers.py`](../../backend/recipes/serializers.py), [`backend/users/serializers.py`](../../backend/users/serializers.py) | Валидация входа, формирование выхода |
| Валидаторы | [`backend/recipes/validators.py`](../../backend/recipes/validators.py) | Общие правила (нет дублей) |
| Утилиты | [`backend/recipes/utils.py`](../../backend/recipes/utils.py) | Поле для приёма картинок в base64 |
| Сервисы | [`backend/recipes/services.py`](../../backend/recipes/services.py) | Агрегация списка покупок |
| Модели | [`backend/recipes/models.py`](../../backend/recipes/models.py), [`backend/users/models.py`](../../backend/users/models.py) | Структура данных и связи |

Принцип: **«тонкие» представления и «толстые» модели/сервисы**. Представление
занимается только HTTP-логикой, а вычисления уходят в сервисный слой или в
менеджеры моделей. Подробнее — в [ADR-0004](../adr/0004-thin-views-service-layer.md).

Пошаговый разбор каждого слоя — в [Внутреннем устройстве бэкенда](backend-internals.md).

## 6. Технологический стек

| Слой | Технологии |
|------|------------|
| Backend | Python 3.12, Django 5.1, Django REST Framework 3.15, Djoser 2.3 |
| Аутентификация | DRF TokenAuthentication (`rest_framework.authtoken`) |
| БД | PostgreSQL 13.10 |
| WSGI-сервер | Gunicorn |
| Frontend | React 17, React Router 5, react-scripts |
| Инфраструктура | Docker, Docker Compose, Nginx |
| CI/CD | GitHub Actions (тесты → сборка образов → деплой) |

Полный список Python-зависимостей — [`backend/requirements.txt`](../../backend/requirements.txt),
фронтенд — [`frontend/package.json`](../../frontend/package.json).

## 7. Конфигурация и секреты

Все секреты и параметры окружения читаются из переменных окружения в
[`backend/foodgram/settings.py`](../../backend/foodgram/settings.py) через
`os.environ`. Локально поддерживается загрузка из файла `.env` (библиотека
`python-dotenv`).

Ключевые настройки:

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`;
- параметры подключения к БД (`POSTGRES_DB`, `POSTGRES_USER`,
  `POSTGRES_PASSWORD`, `DB_HOST`, `DB_PORT`);
- `AUTH_USER_MODEL = 'users.CustomUser'` — кастомная модель пользователя;
- настройки DRF (аутентификация, права, пагинация);
- настройки Djoser (вход по email, кастомные сериализаторы и права).

Шаблон `.env` и команды запуска — в [Локальном запуске](../development/local-setup.md).

## 8. Нефункциональные аспекты

- **Производительность.** В [`RecipeViewSet.get_queryset()`](../../backend/recipes/views.py:49)
  используется `select_related('author')` и
  `prefetch_related('tags', 'recipe_ingredients__ingredient')`, чтобы избежать
  проблемы N+1. Список покупок агрегируется в БД (`Sum`), а не в Python.
- **Идемпотентность и защита от дублей.** На уровне БД стоят `UniqueConstraint`
  (подписки, избранное, корзина, состав рецепта, ингредиенты). На уровне
  сериализаторов — проверка повторов тегов и ингредиентов.
- **Пагинация.** Единый класс
  [`CustomPageNumberPagination`](../../backend/foodgram/pagination.py:6):
  6 объектов по умолчанию, параметр `limit`, максимум 100.
- **Безопасность.** Токен-аутентификация; запись в рецепты — только автор или
  staff; короткие ссылки и справочники — публичные.

## 9. Куда идти дальше

1. [Модель данных](data-model.md) — что и как хранится.
2. [Внутреннее устройство бэкенда](backend-internals.md) — как это написано в коде.
3. [Справочник API](../api/api-reference.md) — контракты эндпоинтов.
4. [ADR](../adr/README.md) — почему выбраны именно эти решения.
