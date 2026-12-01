
from django.core.management.base import BaseCommand

from recipes.models import Tag

TAGS = [
    {'name': 'Завтрак', 'slug': 'breakfast'},
    {'name': 'Обед', 'slug': 'lunch'},
    {'name': 'Ужин', 'slug': 'dinner'},
]


class Command(BaseCommand):
    help = 'Создаёт базовые теги (Завтрак, Обед, Ужин)'

    def handle(self, *args, **options):
        created = 0
        for tag_data in TAGS:
            obj, is_created = Tag.objects.get_or_create(
                slug=tag_data['slug'],
                defaults=tag_data,
            )
            created += is_created
        self.stdout.write(self.style.SUCCESS(
            f'Создано тегов: {created}, всего в базе: {Tag.objects.count()}'
        ))
