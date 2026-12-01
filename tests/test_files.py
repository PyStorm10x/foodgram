"""Проверка структуры проекта: файлы инфраструктуры и деплоя.

Файл содержит тесты, которые убеждаются в наличии и корректности
ключевых файлов проекта: конфигурации nginx, Dockerfile бэкенда,
docker-compose для продакшена, workflow и файла с данными деплоя.
"""

from pathlib import Path
from typing import Union

import yaml


def test_infra_files_exist(nginx_dir_info: tuple[Path, str],
                           expected_nginx_files: set[str]):
    """Тест наличия файлов инфраструктуры в директории nginx.

    Убеждается, что в директории nginx присутствуют все ожидаемые файлы:
    конфигурация nginx и Dockerfile для образа gateway.
    """
    path, dir_name = nginx_dir_info
    nginx_dir_content = {obj.name for obj in path.glob('*') if obj.is_file()}
    missing_files = expected_nginx_files - nginx_dir_content
    action = 'создан файл' if len(missing_files) < 2 else 'созданы файлы'
    assert not missing_files, (
        f'Убедитесь, что в директории `{dir_name}/` {action} '
        f'`{"`, `".join(missing_files)}`.'
    )


def test_deploy_info_file_content(
        deploy_file_info: tuple[Path, str],
        deploy_info_file_content: dict[str, str],
        expected_deploy_info_file_content: dict[str, str]
):
    """Тест полноты данных в файле с информацией о деплое.

    Убеждается, что в файле присутствуют все обязательные ключи:
    идентификатор ресурса, имя пользователя Docker Hub, ссылка на проект.
    """
    _, relative_path = deploy_file_info
    missing_content = {
        key: value for key, value in expected_deploy_info_file_content.items()
        if key not in deploy_info_file_content
    }
    action = 'содержится' if len(missing_content) < 2 else 'содержатся'
    key_word_form = 'ключ' if len(missing_content) < 2 else 'ключи'
    assert not missing_content, (
        f'Убедитесь, что в файле `{relative_path}` {action} '
        f'{", ".join(missing_content.values())}. Для вывода этой '
        f'информации необходимо использовать {key_word_form} '
        f'`{"`, `".join(missing_content.keys())}`.'
    )


def test_backend_dockerfile_exists(backend_dir_info: tuple[Path, str],
                                   dockerfile_name: str):
    """Тест наличия Dockerfile в директории бэкенда.

    Убеждается, что в директории backend создан файл с инструкциями
    для сборки образа.
    """
    path, relative_path = backend_dir_info
    assert (path / dockerfile_name).is_file(), (
        f'Убедитесь, что в директории `{relative_path}/` создан файл '
        f'`{dockerfile_name}.'
    )


def test_backend_dockerfile_content(backend_dir_info: tuple[Path, str],
                                    dockerfile_name: str):
    """Тест содержимого Dockerfile бэкенда.

    Убеждается, что в Dockerfile присутствуют ключевые инструкции:
    базовый образ, команды установки зависимостей и запуска приложения.
    """
    path, _ = backend_dir_info
    with open(path / dockerfile_name, encoding='utf-8', errors='ignore') as f:
        dockerfile_content = f.read()
    expected_keywords = (
        'from', 'run',
        'cmd' if 'cmd' in dockerfile_content.lower() else 'entrypoint'
    )
    for keyword in expected_keywords:
        assert keyword in dockerfile_content.lower(), (
            f'Убедитесь, что настроили {dockerfile_name} для образа '
            '`foodgram_backend`.'
        )


def safely_load_yaml_file(path_to_file: Path) -> dict[str, Union[dict, str]]:
    """Читает YAML-файл и возвращает его содержимое в виде словаря.

    При некорректном YAML-синтаксисе AssertionError содержит подсказку
    с описанием возникшего исключения.
    """
    with open(path_to_file, 'r', encoding='utf-8', errors='ignore') as stream:
        try:
            file_content = yaml.safe_load(stream)
        except yaml.YAMLError as exc:
            raise AssertionError(
                f'Убедитесь, что в файле `{path_to_file}` используется '
                'корректный YAML-синтаксис. При попытке чтения файла '
                'возникло исключение:\n'
                f'{exc.__class__.__name__}: {exc}'
            )
    return file_content


def test_workflow_file(base_dir: Path, workflow_file_name: str):
    """Тест наличия и содержимого файла workflow в корне проекта.

    Убеждается, что в корневой директории существует файл с описанием
    workflow проекта и что он содержит корректный YAML.
    """
    path_to_file = base_dir / workflow_file_name
    assert path_to_file.is_file(), (
        f'Убедитесь, что корневая директория проекта содержит файл '
        f'`{workflow_file_name}`, в котором описан workflow для Foodgram.'
    )
    workflow = safely_load_yaml_file(path_to_file)
    assert workflow, (
        f'Убедитесь, что файл `{workflow_file_name}` в корневой директории '
        'проекта содержит настройку workflow проекта.'
    )


def test_requirements_location(backend_dir_info: tuple[Path, str]):
    """Тест расположения файла зависимостей бэкенда.

    Убеждается, что в директории backend существует файл
    `requirements.txt` со списком зависимостей проекта.
    """
    backend_path, relative_backend_path = backend_dir_info
    requirements_file_name = 'requirements.txt'
    path_to_file = backend_path / requirements_file_name
    assert path_to_file.is_file(), (
        f'Убедитесь, что директория {relative_backend_path} содержит файл '
        f'зависимостей `{requirements_file_name}`.'
    )


def has_forbidden_keyword(file_content: dict[str, Union[dict, str]],
                          forbidden_keyword: str) -> bool:
    """Рекурсивно ищет запрещённое ключевое слово в ключах словаря.

    Обходит вложенные словари и возвращает True, если ключ с указанным
    названием найден на любом уровне вложенности.
    """
    is_forbidden_keyword_used = False
    for key, value in file_content.items():
        if isinstance(value, dict):
            if has_forbidden_keyword(value, forbidden_keyword):
                is_forbidden_keyword_used = True
        if key == forbidden_keyword:
            return True
    return is_forbidden_keyword_used


def test_docker_compose_prod_file_exists(base_dir: Path,
                                         docker_compose_prod_file_name: str):
    """Тест наличия и содержимого файла docker-compose для продакшена.

    Убеждается, что файл существует, содержит корректный YAML-конфиг
    запуска проекта и не использует инструкцию `build`: продакшен-конфиг
    должен работать только с готовыми образами из Docker Hub.
    """
    path_to_file = base_dir / 'infra' / docker_compose_prod_file_name
    assert path_to_file.is_file(), (
        f'Убедитесь, что корневая директория проекта содержит файл '
        f'`{docker_compose_prod_file_name}`.'
    )
    compose = safely_load_yaml_file(path_to_file)
    assert compose, (
        f'Убедитесь, что файл `{docker_compose_prod_file_name}` в корневой '
        'директории проекта содержит конфигурацию запуска проекта.'
    )
    assert not has_forbidden_keyword(compose, 'build'), (
        f'Убедитесь, что файл `{docker_compose_prod_file_name}` не содержит '
        'инструкции `build`.'
    )


def test_edu_provisioning_id(deploy_file_info: tuple[Path, str],
                             deploy_info_file_content: dict[str, str]):
    """Тест наличия корректного идентификатора выделенного ресурса.

    Убеждается, что ключ `EDU_PROVISIONING_ID` присутствует в файле
    деплоя, начинается с буквы `s` и не равен значению из примера.
    """
    _, relative_path = deploy_file_info
    provisioning_id_key = 'EDU_PROVISIONING_ID'
    assert provisioning_id_key in deploy_info_file_content, (
        f'Убедитесь, что файл `{relative_path}` содержит ключ '
        f'`{provisioning_id_key}`.'
    )

    provisioning_id = deploy_info_file_content[provisioning_id_key]
    assert provisioning_id.startswith('s') and len(provisioning_id) > 1, (
        f'Убедитесь, что в ключе `{provisioning_id_key}` файла '
        f'`{relative_path}` указан идентификатор выделенного ресурса: '
        'значение должно начинаться с `s` и содержать идентификатор '
        'после неё.'
    )
    assert provisioning_id != 's000000', (
        f'Убедитесь, что в ключе `{provisioning_id_key}` файла '
        f'`{relative_path}` указан идентификатор вашего выделенного '
        'ресурса, а не значение `s000000` из примера.'
    )
