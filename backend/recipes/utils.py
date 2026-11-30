"""Вспомогательные утилиты сериализаторов."""

import base64
import uuid

from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    """Принимает картинку в base64 (data:image/...;base64,XXXX)."""

    def to_internal_value(self, data):
        """Декодирует base64-строку в файл с сгенерированным именем.

        Обычные URL и загруженные файлы передает стандартной обработке
        родительского поля.
        """
        if isinstance(data, str) and data.startswith('data:image'):
            format_, img_str = data.split(';base64,')
            ext = format_.split('/')[-1]
            data = ContentFile(base64.b64decode(img_str),
                               name=f'{uuid.uuid4()}.{ext}')
        return super().to_internal_value(data)
