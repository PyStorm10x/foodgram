"""Проверка публикации образов Foodgram на Docker Hub.

Файл содержит утилиту для получения имени пользователя Docker Hub
из файла с данными деплоя и тест, который убеждается, что в аккаунте
опубликованы все образы проекта: backend, frontend и gateway.
"""

from http import HTTPStatus
from pathlib import Path

import requests


def _get_dockerhub_username(
        deploy_file_info: tuple[Path, str],
        deploy_info_file_content: dict[str, str],
        dockerhub_username_key: str) -> str:
    """Возвращает имя пользователя Docker Hub из файла с данными деплоя.

    Проверяет наличие ключа `dockerhub_username_key` в файле. При
    отсутствии ключа AssertionError с подсказкой, что файл должен
    содержать этот ключ.
    """
    _, relative_path = deploy_file_info
    assert dockerhub_username_key in deploy_info_file_content, (
        f'Убедитесь, что файл `{relative_path}` содержит ключ '
        f'`{dockerhub_username_key}`.'
    )
    return deploy_info_file_content[dockerhub_username_key]


def test_dockerhub_images_exist(
        deploy_file_info: tuple[Path, str],
        deploy_info_file_content: dict[str, str],
        dockerhub_username_key: str
) -> None:
    """Тест наличия образов Foodgram в аккаунте Docker Hub.

    Убеждается, что в аккаунте пользователя `dockerhub_username` опубликованы
    публичные образы `foodgram_backend`, `foodgram_frontend` и
    `foodgram_gateway`. Для каждого образа выполняется запрос к публичному
    API Docker Hub и проверяется статус 200.
    """
    common_part_of_link_to_docker_hub = (
        'https://hub.docker.com/v2/namespaces/{username}/repositories/'
        '{image}/'
    )
    expected_docker_images = (
        'foodgram_backend', 'foodgram_frontend', 'foodgram_gateway'
    )
    docker_hub_username = _get_dockerhub_username(
        deploy_file_info, deploy_info_file_content, dockerhub_username_key
    )
    expected_status_code = HTTPStatus.OK
    for image in expected_docker_images:
        link = common_part_of_link_to_docker_hub.format(
            username=docker_hub_username,
            image=image
        )
        response = requests.get(link)
        assert response.status_code == expected_status_code, (
            'Убедитесь, что в вашем DockerHub-аккаунте доступен образ '
            f'`{image}`. Образ должен быть публичным.'
        )
