"""Пагинация для всех списков API проекта."""

from rest_framework.pagination import PageNumberPagination


class CustomPageNumberPagination(PageNumberPagination):
    """Постраничный вывод списков с управлением размером страницы.

    По умолчанию 6 объектов, размер меняется через query-параметр `limit`
    с ограничением сверху в 100 объектов.
    """

    page_size = 6
    page_size_query_param = 'limit'
    max_page_size = 100
