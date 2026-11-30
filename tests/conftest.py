"""Фикстуры и константы для проверки структуры и деплоя Foodgram.

Файл определяет ключевые имена директорий и файлов проекта, проверяет
наличие директорий проекта и предоставляет фикстуры для всех тестов:
пути к файлам, содержимое файла с данными деплоя и ожидаемые значения.
"""

import re
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR_NAME = 'backend'
FRONTEND_DIR_NAME = 'frontend'
NGINX_DIR_NAME = 'infra'
DEPLOY_INFO_FILE_NAME = 'tests.yml'
FOODGRAM_DOMAIN_KEY = 'foodgram_domain'
DOCKERFILE_NAME = 'Dockerfile'
DOCKERHUB_USERNAME_KEY = 'dockerhub_username'
EDU_PROVISIONING_ID_KEY = 'EDU_PROVISIONING_ID'
WORKFLOW_FILE = 'foodgram_workflow.yml'
DOCKER_COMPOSE_PROD_FILE_NAME = 'docker-compose.production.yml'

for dir_name in (BACKEND_DIR_NAME, FRONTEND_DIR_NAME, NGINX_DIR_NAME):
    path_to_dir = BASE_DIR / dir_name
    if not path_to_dir.is_dir():
        raise AssertionError(
            f'В директории `{BASE_DIR}` не найдена папка проекта '
            f'`{dir_name}/`. Убедитесь, что у вас верная структура проекта.'
        )


@pytest.fixture(scope='session')
def base_dir() -> Path:
    """Возвращает корневую директорию проекта."""
    return BASE_DIR


@pytest.fixture(scope='session')
def backend_dir_info() -> tuple[Path, str]:
    """Возвращает путь к директории бэкенда и её относительное имя."""
    return (BASE_DIR / BACKEND_DIR_NAME, BACKEND_DIR_NAME)


@pytest.fixture(scope='session')
def nginx_dir_info() -> tuple[Path, str]:
    """Возвращает путь к директории инфраструктуры и её относительное имя."""
    return (BASE_DIR / NGINX_DIR_NAME, NGINX_DIR_NAME)


@pytest.fixture(scope='session')
def expected_nginx_files() -> set[str]:
    """Возвращает набор файлов, ожидаемых в директории инфраструктуры."""
    return {'nginx.conf', 'Dockerfile'}


@pytest.fixture(scope='session')
def dockerfile_name() -> str:
    """Возвращает имя файла Dockerfile."""
    return DOCKERFILE_NAME


@pytest.fixture(scope='session')
def dockerhub_username_key() -> str:
    """Возвращает имя ключа с ником пользователя Docker Hub в tests.yml."""
    return DOCKERHUB_USERNAME_KEY


@pytest.fixture(scope='session')
def foodgram_link_key() -> str:
    """Возвращает имя ключа со ссылкой на проект Foodgram в tests.yml."""
    return FOODGRAM_DOMAIN_KEY


@pytest.fixture(scope='session')
def deploy_file_info() -> tuple[Path, str]:
    """Возвращает путь к файлу с данными деплоя и его относительное имя.

    Перед возвратом убеждается, что файл существует.
    """
    deploy_info_file = BASE_DIR / DEPLOY_INFO_FILE_NAME
    assert deploy_info_file.is_file(), (
        f'Убедитесь, что в корневой директории проекта создан файл '
        f'`{DEPLOY_INFO_FILE_NAME}`'
    )
    return (deploy_info_file, DEPLOY_INFO_FILE_NAME)


@pytest.fixture(scope='session')
def deploy_info_file_content(
        deploy_file_info: tuple[Path, str]
) -> dict[str, str]:
    """Читает файл с данными деплоя и возвращает его содержимое.

    Каждая непустая строка файла должна соответствовать шаблону
    `<ключ>: <значение>`. Возвращает словарь «ключ — значение».
    """
    path, relative_path = deploy_file_info
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        file_content = {}
        line_pattern = re.compile(r'[\w_]+: ?[^;]+')
        for line_num, line in enumerate(f.readlines(), 1):
            if not line.strip():
                continue
            assert line_pattern.match(line), (
                f'Убедитесь, что строка номер {line_num} файла '
                f'`{relative_path}` соответствует шаблону: '
                '`<ключ>: <значение>`. В названии ключа '
                'допустимы буквы и нижнее подчеркивание.'
            )
            line = line.strip().strip(';')
            key, value = line.split(':', maxsplit=1)
            file_content[key.strip()] = value.strip()
    return file_content


@pytest.fixture(scope='session')
def expected_deploy_info_file_content() -> dict[str, str]:
    """Возвращает обязательные ключи файла деплоя с описанием значений."""
    return {
        'repo_owner': 'ваше имя пользователя на GitHub',
        FOODGRAM_DOMAIN_KEY: 'ссылка для доступа к проекту Foodgram',
        'dockerhub_username': 'ваше имя пользователя на Docker Hub',
        EDU_PROVISIONING_ID_KEY: 'идентификатор выделенного ресурса',
    }


@pytest.fixture
def workflow_file_name() -> str:
    """Возвращает имя файла с описанием workflow в корне проекта."""
    return WORKFLOW_FILE


@pytest.fixture
def docker_compose_prod_file_name() -> str:
    """Возвращает имя файла docker-compose для продакшена."""
    return DOCKER_COMPOSE_PROD_FILE_NAME
