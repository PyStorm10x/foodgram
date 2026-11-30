"""Фильтрация рецептов по query-параметрам запроса."""


def filter_recipes(queryset, params, user):
    """Применяет фильтры списка рецептов.

    params — request.query_params, user — текущий пользователь
    (личные фильтры доступны только авторизованным).
    """
    tags = params.getlist('tags')
    if tags:
        queryset = queryset.filter(tags__slug__in=tags).distinct()

    author = params.get('author')
    if author:
        queryset = queryset.filter(author__id=author)

    if user.is_authenticated:
        if params.get('is_favorited') == '1':
            queryset = queryset.filter(favorited_by__user=user)
        if params.get('is_in_shopping_cart') == '1':
            queryset = queryset.filter(in_carts__user=user)

    return queryset
