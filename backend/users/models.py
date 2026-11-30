"""Модели приложения users: пользователь и подписки на авторов."""

from django.contrib.auth.models import AbstractUser
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models
from django.db.models import UniqueConstraint


class CustomUser(AbstractUser):
    """Пользователь с входом по email и обязательным полным именем."""

    email = models.EmailField('Адрес электронной почты', unique=True)
    avatar = models.ImageField(
        'Аватар', upload_to='users/avatars/', blank=True, null=True)
    username = models.CharField(
        'Имя пользователя', max_length=150, unique=True,
        validators=[UnicodeUsernameValidator()])
    first_name = models.CharField('Имя', max_length=150)
    last_name = models.CharField('Фамилия', max_length=150)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'


class Subscription(models.Model):
    """Связь «подписчик — автор» в ленте подписок."""

    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE,
        related_name='subscriptions', verbose_name='Подписчик')
    author = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE,
        related_name='subscribers', verbose_name='Автор')

    class Meta:
        verbose_name = 'Подписка'
        verbose_name_plural = 'Подписки'
        constraints = [
            UniqueConstraint(fields=['user', 'author'],
                             name='unique_subscription'),
        ]
