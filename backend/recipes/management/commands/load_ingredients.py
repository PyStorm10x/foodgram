import csv
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from recipes.models import Ingredient


class Command(BaseCommand):
    help = 'Загрузка ингредиентов из data/ (CSV или JSON)'

    def handle(self, *args, **options):
        # data лежит в корне репозитория — на уровень выше backend/
        data_dir = Path(settings.BASE_DIR).parent / 'data'

        json_path = data_dir / 'ingredients.json'
        csv_path = data_dir / 'ingredients.csv'

        if json_path.exists():
            ingredients = self.read_json(json_path)
        elif csv_path.exists():
            ingredients = self.read_csv(csv_path)
        else:
            raise CommandError(
                f'Не найдено ни ingredients.json, ни ingredients.csv в {
                    data_dir
                }'
            )

        created, updated = self.save(ingredients)
        self.stdout.write(self.style.SUCCESS(
            f'Готово: создано {created}, обновлено {updated} ингредиентов'))

    def read_json(self, path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)

    def read_csv(self, path):
        items = []
        with open(path, encoding='utf-8') as f:
            sample = f.read(2048)
            f.seek(0)
            # пробуем определить разделитель: запятая или точка с запятой
            delimiter = ';' if sample.count(';') > sample.count(',') else ','
            reader = csv.reader(f, delimiter=delimiter)
            rows = list(reader)
        # если первая строка — заголовок, пропускаем её
        first = rows[0] if rows else []
        header_like = any(cell.strip().lower() in
                          ('name', 'measurement_unit', 'название',
                           'единица измерения')
                          for cell in first)
        for row in rows[1:] if header_like else rows:
            if len(row) < 2:
                continue
            items.append({'name': row[0].strip(),
                          'measurement_unit': row[1].strip()})
        return items

    def save(self, items):
        created = updated = 0
        for item in items:
            name = item.get('name', '').strip()
            unit = item.get('measurement_unit', '').strip()
            if not name or not unit:
                continue
            obj, was_created = Ingredient.objects.get_or_create(
                name=name, measurement_unit=unit)
            if was_created:
                created += 1
            else:
                updated += 1
        return created, updated
