"""Переиспользуемые валидации для сериализаторов рецептов."""

from rest_framework import serializers


def _get_item_id(item):
    return item.id


def validate_no_duplicates(items, entity_name, key_func=None):
    """Проверяет, что в списке нет повторяющихся объектов.

    key_func — как извлечь уникальный ключ из элемента списка:
    по умолчанию item.id (список объектов),
    для списков словарей передайте key_func=lambda item: item['id'].
    """
    if key_func is None:
        key_func = _get_item_id
    keys = {key_func(item) for item in items}
    if len(items) != len(keys):
        raise serializers.ValidationError(
            f'{entity_name} не должны повторяться.')
    return items
