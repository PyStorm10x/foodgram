# ADR-0002. Кастомная модель пользователя со входом по email

- **Статус:** Accepted
- **Дата:** 2026

## Контекст

Требование ТЗ: пользователь регистрируется и входит по **email**, а также
обязательно указывает имя, фамилию и username. Стандартная модель `User`
Django использует `username` как логин и не содержит полей `avatar`.

## Решение

Создать модель `CustomUser`, наследующую `AbstractUser`, с `email` как
`USERNAME_FIELD`. Модель объявлена в
[`backend/users/models.py`](../../backend/users/models.py:9) и указана как
`AUTH_USER_MODEL` в [`settings.py`](../../backend/foodgram/settings.py:30):

```python
AUTH_USER_MODEL = 'users.CustomUser'
```

```python
class CustomUser(AbstractUser):
    email = models.EmailField('Адрес электронной почты', unique=True)
    avatar = models.ImageField('Аватар', upload_to='users/avatars/',
                               blank=True, null=True)
    first_name = models.CharField('Имя', max_length=150)
    last_name = models.CharField('Фамилия', max_length=150)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']
```

## Обоснование

- `AbstractUser` уже даёт всю инфраструктуру (пароль, права, даты) — не нужно
  писать её заново.
- `USERNAME_FIELD = 'email'` делает email логином «из коробки»: так работают
  Djoser, токен-аутентификация и админка.
- `REQUIRED_FIELDS` перечисляет обязательные поля для `createsuperuser`.
- Дополнительное поле `avatar` нужно для функциональности аватаров.

## Последствия

- ✅ Вход по email — как требует ТЗ.
- ✅ Есть поля для аватара и полного имени.
- ⚠️ **Критично:** кастомную модель пользователя нужно объявлять **до первой
  миграции**. Если уже применены миграции на стандартной `User`, смена модели
  потребует пересоздания БД.
- ⚠️ Поле `username` остаётся уникальным и обязательным, хотя логин — email.

## Рассмотренные альтернативы

- **Стандартный `User` + профиль в отдельной модели** — пришлось бы делать
  лишний join и связывать вход по email костылями.
- **`AbstractBaseUser` с нуля** — больше контроля, но существенно больше кода
  (менеджер, права, админка) без выгоды для этой задачи.
