"""Проверка доступности задеплоенного проекта Foodgram.

Файл содержит утилиты для валидации ссылки на задеплоенный проект
и тесты, которые убеждаются в доступности статики и API.
"""

import json
import re
from http import HTTPStatus
from pathlib import Path

import requests


def test_short_link_redirects_without_trailing_slash(client, recipe):
    """Проверка на битую ссылку, лишний слэш по типу /recipes/14//edit."""
    response = client.get(f'/s/{recipe.id}/')
    assert response.status_code == 302
    assert response['Location'] == f'/recipes/{recipe.id}'


def _get_validated_link(
        deploy_file_info: tuple[Path, str],
        deploy_info_file_content: dict[str, str],
        link_key: str
) -> str:
    """Валидирует ссылку проекта из файла с данными деплоя.

    Проверяет наличие ключа `link_key`, префикс `https` и соответствие
    ссылки общепринятому формату URL. Возвращает ссылку без слэша на конце.
    """
    _, path_to_deploy_info_file = deploy_file_info
    assert link_key in deploy_info_file_content, (
        f'Убедитесь, что файл `{path_to_deploy_info_file}` содержит ключ '
        f'`{link_key}`.'
    )
    link: str = deploy_info_file_content[link_key]
    assert link.startswith('https'), (
        f'Убедитесь, что ключ `{link_key}` в файле '
        f'`{path_to_deploy_info_file}` содержит ссылку, которая '
        'начинается с префикса `https`.'
    )
    link_pattern = re.compile(
        r'^https:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.'
        r'[a-zA-Z0-9()]{1,63}\b([-a-zA-Z0-9()@:%_\+.~#?&\/=]*)$'
    )
    assert link_pattern.match(link), (
        f'Убедитесь, что ключ `{link_key}` в файле '
        f'`{path_to_deploy_info_file}` содержит корректную ссылку.'
    )
    return link.rstrip('/')


def _make_safe_request(link: str) -> requests.Response:
    """Выполняет GET-запрос к ссылке и проверяет ответ на корректность.

    При недоступности сертификата или соединения AssertionError содержит
    понятную подсказку. Возвращает ответ со статусом 200.
    """
    try:
        response = requests.get(link, timeout=15)
    except requests.exceptions.SSLError:
        raise AssertionError(
            f'Убедитесь, что настроили шифрование для `{link}`.'
        )
    except requests.exceptions.ConnectionError:
        raise AssertionError(
            f'Убедитесь, что URL `{link}` доступен.'
        )
    expected_status = HTTPStatus.OK
    assert response.status_code == expected_status, (
        f'Убедитесь, что GET-запрос к `{link}` возвращает ответ со '
        f'статусом {int(expected_status)}.'
    )
    return response


def test_foodgram_static_is_available(
        deploy_file_info: tuple[Path, str],
        deploy_info_file_content: dict[str, str],
        foodgram_link_key: str
) -> None:
    """Тест доступности статических файлов Foodgram.

    Убеждается, что страница проекта содержит ссылку на JavaScript-файл
    и этот файл доступен по указанной ссылке.
    """
    link = _get_validated_link(deploy_file_info, deploy_info_file_content,
                               foodgram_link_key)
    response = _make_safe_request(link)

    js_link_pattern = re.compile(r'static/js/[^"]+')
    search_result = re.search(js_link_pattern, response.text)
    js_link = search_result.group(0) if search_result else None
    assert js_link, (
        'Проверьте, что проект `Foodgram` настроен корректно. '
        f'В ответе на запрос к `{link}` не обнаружена ссылка на '
        'JavaScript-файл.'
    )

    assert_msg = 'Убедитесь, что статические файлы для `Foodgram` доступны.'
    js_link_response = requests.get(f'{link}/{js_link}')
    expected_status = HTTPStatus.OK
    assert js_link_response.status_code == expected_status, assert_msg


def test_foodgram_api_available(
        deploy_file_info: tuple[Path, str],
        deploy_info_file_content: dict[str, str],
        foodgram_link_key: str
) -> None:
    """Тест доступности API проекта Foodgram.

    Отправляет POST-запрос к эндпоинту регистрации с некорректными
    данными и убеждается, что API возвращает статус 400 и JSON с описанием
    ошибки о поле `password`.
    """
    link = _get_validated_link(deploy_file_info, deploy_info_file_content,
                               foodgram_link_key)
    signup_link = f'{link}/api/users/'
    form_data = {
        'email': 'user@example.com',
        'username': 'newuser',
        'password': ''
    }
    assert_msg = (
        'Убедитесь, что API проекта `Foodgram` доступен по ссылке формата '
        f'`{link}/api/...`.'
    )
    try:
        response = requests.post(signup_link, data=form_data, timeout=15)
    except requests.exceptions.SSLError:
        raise AssertionError(
            f'Убедитесь, что настроили шифрование для `{link}`.'
        )
    except requests.ConnectionError:
        raise AssertionError(assert_msg)
    expected_status = HTTPStatus.BAD_REQUEST
    assert response.status_code == expected_status, assert_msg
    try:
        response_data = response.json()
    except json.JSONDecodeError:
        raise AssertionError(
            f'Убедитесь, что ответ на запрос к `{signup_link}` содержит '
            'данные в формате JSON.'
        )
    assert 'password' in response_data, assert_msg
