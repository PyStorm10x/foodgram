# ADR-0006. Загрузка изображений в base64

- **Статус:** Accepted
- **Дата:** 2026

## Контекст

Фронтенд (React) загружает фото рецепта и аватар. Обычные способы передачи
файлов — `multipart/form-data` (форма с файлом) или JSON с base64-строкой.
Готовый фронтенд проекта отправляет изображения строкой вида
`data:image/png;base64,...` в JSON-теле.

## Решение

Принимать изображения в **base64** через кастомное поле
`Base64ImageField` в [`recipes/utils.py`](../../backend/recipes/utils.py:10):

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

Поле используется в [`RecipeCreateSerializer`](../../backend/recipes/serializers.py:98)
и [`SetAvatarSerializer`](../../backend/users/serializers.py:47).

## Обоснование

- **Совместимость с фронтендом.** Клиент уже шлёт base64 — сервер просто
  принимает этот формат.
- **Единый JSON-контракт.** Все запросы — `application/json`, без смешивания
  с `multipart`.
- **Уникальные имена файлов.** `uuid4()` исключает коллизии и перезапись.
- **Расширение берётся из data-URI** (`png`, `jpeg` и т. п.).

## Последствия

- ✅ Простой клиент и единый формат запросов.
- ✅ Автоматическая генерация безопасного имени файла.
- ✅ Поле прозрачно переиспользуется и для рецептов, и для аватаров.
- ⚠️ base64 увеличивает размер тела примерно на **33 %** относительно
  бинарных данных.
- ⚠️ Nginx ограничивает размер тела (`client_max_body_size 10M` в
  [`infra/nginx.conf`](../../infra/nginx.conf:3)) — очень большие фото не пройдут.
- ⚠️ Нет валидации формата/размера картинки на уровне поля — стоит помнить.

## Рассмотренные альтернативы

- **`multipart/form-data`** — эффективнее по размеру, но требует другой
  обработки на клиенте и разного Content-Type на разные эндпоинты.
- **Прямая загрузка в объектное хранилище (S3)** — правильно для больших
  проектов, но избыточно для учебного.
