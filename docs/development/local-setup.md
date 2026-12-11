# Локальный запуск и разработка

> Аудитория: разработчики, новички.
> Цель: поднять проект с нуля, наполнить данными, запустить тесты и линтер.

## 1. Что понадобится

- **Docker** и **Docker Compose** (рекомендуемый способ запуска).
- **Git**.
- *(опционально)* Python 3.12 и Node.js 21 — для запуска без Docker.

## 2. Получение кода

```bash
git clone https://github.com/PyStorm10x/foodgram.git
cd foodgram
```

## 3. Файл окружения `.env`

Создайте файл `.env` в каталоге, из которого будете запускать Compose
(обычно — корень проекта). Шаблон:

```env
SECRET_KEY=change-me-to-a-long-random-string
DEBUG=False
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:7000

POSTGRES_DB=foodgram
POSTGRES_USER=foodgram_user
POSTGRES_PASSWORD=change-me
DB_HOST=db
DB_PORT=5432
```

> Настройки читаются в [`backend/foodgram/settings.py`](../../backend/foodgram/settings.py)
> через `os.environ`. Для локальной разработки удобно поставить `DEBUG=True`.

## 4. Запуск в Docker

### Вариант А — готовые образы (как в продакшне)

Используется [`infra/docker-compose.production.yml`](../../infra/docker-compose.production.yml):
образы тянутся из Docker Hub, секция `build` отсутствует.

```bash
docker compose -f infra/docker-compose.production.yml pull
docker compose -f infra/docker-compose.production.yml up -d
```

### Вариант Б — сборка из исходников

Используется [`infra/docker-compose.yml`](../../infra/docker-compose.yml):
образы собираются локально из `backend/`, `frontend/`, `infra/`.

```bash
docker compose -f infra/docker-compose.yml --project-directory . up -d --build
```

> Флаг `--project-directory .` нужен, чтобы относительные пути сборки
> (`./backend/`, `./frontend/`, `./infra/`) разрешались от корня репозитория.

### Состав сервисов

| Сервис | Что делает |
|--------|------------|
| `db` | PostgreSQL 13.10, данные в томе `pg_data` |
| `backend` | Django + Gunicorn на `:8000` |
| `frontend` | Сборка React и копирование статики в том `static` |
| `gateway` | Nginx на порту **7000** (единственная внешняя точка) |

## 5. Первичная настройка бэкенда

Выполните команды **внутри контейнера `backend`**:

```bash
# 1. Применить миграции
docker compose -f infra/docker-compose.production.yml \
  exec backend python manage.py migrate

# 2. Собрать статику (админка/DRF)
docker compose -f infra/docker-compose.production.yml \
  exec backend python manage.py collectstatic --noinput

# 3. Создать суперпользователя (для /admin/)
docker compose -f infra/docker-compose.production.yml \
  exec backend python manage.py createsuperuser

# 4. Загрузить базовые теги
docker compose -f infra/docker-compose.production.yml \
  exec backend python manage.py load_tags

# 5. Загрузить справочник ингредиентов (data/ingredients.json)
docker compose -f infra/docker-compose.production.yml \
  exec backend python manage.py load_ingredients

# 6. (опционально) ~20 демо-рецептов для тестирования
docker compose -f infra/docker-compose.production.yml \
  exec backend python manage.py load_recipes
```

Команды `load_tags`, `load_ingredients` и `load_recipes` идемпотентны —
повторный запуск не создаёт дублей. Команда `load_recipes` генерирует
изображения через Pillow (свободны от авторских прав) и создаёт
демо-пользователя `demo` (пароль `demo12345`); флаг `--clear` пересоздаёт
демо-рецепты.

## 6. Точки доступа

| Что | Адрес |
|-----|-------|
| Сайт (SPA) | `http://127.0.0.1:7000/` |
| API | `http://127.0.0.1:7000/api/` |
| ReDoc-документация | `http://127.0.0.1:7000/api/docs/` |
| Админка Django | `http://127.0.0.1:7000/admin/` |

## 7. Тесты и линтер

Тесты структуры и деплоя лежат в [`tests/`](../../tests/) и запускаются
`pytest` (см. [`foodgram_workflow.yml`](../../foodgram_workflow.yml)).

```bash
# установить зависимости (лучше в виртуальном окружении)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

# запустить тесты
pytest tests/ -qq

# проверить стиль кода
python -m flake8 backend/
```

Настройки линтера — в [`setup.cfg`](../../setup.cfg): `max-line-length = 79`,
игнорируется `W503`, проверяется docstring-стиль (часть правил отключена).

## 8. Запуск бэкенда без Docker (для отладки)

Иногда удобно запустить Django напрямую, например с SQLite.

1. В [`backend/foodgram/settings.py`](../../backend/foodgram/settings.py:76)
   временно переключите БД на SQLite и включите `DEBUG = True`.
2. Выполните:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Бэкенд будет доступен на `http://127.0.0.1:8000/`. Такой режим удобен для
работы с коллекцией Postman (см.
[`postman_collection/README.md`](../../postman_collection/README.md)).

## 9. Разработка фронтенда

Фронтенд — React-приложение (`react-scripts`). Прокси на бэкенд задан в
[`frontend/package.json`](../../frontend/package.json) (`"proxy": "http://web:8000/"`).

```bash
cd frontend
npm install
npm start      # дев-сервер с горячей перезагрузкой
npm run build  # прод-сборка в папку build/
```

Клиент API сосредоточен в
[`frontend/src/api/index.js`](../../frontend/src/api/index.js): базовый URL
берётся из `process.env.API_URL`, токен хранится в `localStorage` и
подставляется в заголовок `Authorization: Token ...`.

## 10. CI/CD

Пайплайн описан в [`foodgram_workflow.yml`](../../foodgram_workflow.yml) и
запускается при пуше в `main`:

1. **backend_tests** — установка зависимостей, `flake8 backend/`,
   `pytest tests/ -qq`.
2. **build_*_and_push_to_docker_hub** — сборка и публикация трёх образов:
   `backend`, `frontend`, `gateway`.
3. **deploy** — копирование `infra/docker-compose.production.yml` на сервер по
   SSH, `pull` → `down` → `up -d`, миграции, `collectstatic`.
4. **send_message** — уведомление в Telegram.

Необходимые секреты GitHub описаны в основном
[`README.md`](../../README.md).

## 11. Частые проблемы

| Симптом | Причина и решение |
|---------|-------------------|
| `build` не находит `./backend/` | Запускайте локальный compose из корня с `--project-directory .` |
| Nginx не отдаёт статику/медиа | Проверьте общие тома `static` и `media` в compose |
| `OperationalError` при старте | БД ещё поднимается; подождите и перезапустите `backend` |
| `403 CSRF` | Заполните `CSRF_TRUSTED_ORIGINS` в `.env` |
| Фото не загружается | base64-строка больше лимита Nginx (`client_max_body_size 10M`) |
| Пустой `/api/recipes/` | Не загружены теги/ингредиенты или не созданы рецепты |

## 12. Полезные ссылки

- [Архитектурный обзор](../architecture/overview.md)
- [Внутреннее устройство бэкенда](../architecture/backend-internals.md)
- [Справочник API](../api/api-reference.md)
- [ADR](../adr/README.md)
