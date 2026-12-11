"""Загрузка демонстрационных рецептов для тестирования.

Команда создаёт около 20 рецептов от имени демо-пользователя. Изображения
генерируются на лету библиотекой Pillow (градиент + название блюда),
поэтому они не зависят от сети и не защищены авторским правом.

Команда идемпотентна: повторный запуск не создаёт дублей — рецепт
определяется по паре «название + автор».
"""

import io

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from recipes.models import AmountIngredient, Ingredient, Recipe, Tag

CustomUser = get_user_model()

DEFAULT_AUTHOR = 'demo'
DEFAULT_PASSWORD = 'demo12345'

# Теги: (slug, название). Создаются, если отсутствуют.
TAGS = [
    ('breakfast', 'Завтрак'),
    ('lunch', 'Обед'),
    ('dinner', 'Ужин'),
    ('soup', 'Суп'),
    ('salad', 'Салат'),
    ('dessert', 'Десерт'),
    ('baking', 'Выпечка'),
    ('drink', 'Напиток'),
]

# Палитра для генерации фонов изображений.
PALETTE = [
    (255, 111, 97), (255, 167, 38), (124, 179, 66), (38, 166, 154),
    (66, 165, 245), (126, 87, 194), (236, 64, 122), (141, 110, 99),
    (255, 138, 101), (102, 187, 106), (41, 182, 246), (171, 71, 188),
    (255, 202, 40), (77, 182, 172), (255, 112, 67), (92, 107, 192),
    (139, 195, 74), (0, 172, 193), (255, 143, 0), (216, 27, 96),
]

# Демонстрационные рецепты.
# ingredients: список кортежей (название, единица измерения, количество).
RECIPES = [
    {
        'name': 'Овсяная каша с ягодами',
        'text': '1. Залейте хлопья молоком и доведите до кипения.\n'
                '2. Варите 5 минут, помешивая.\n'
                '3. Добавьте мёд и ягоды перед подачей.',
        'cooking_time': 15,
        'tags': ['breakfast'],
        'ingredients': [
            ('овсяные хлопья', 'г', 80),
            ('молоко', 'мл', 200),
            ('ягоды', 'г', 50),
            ('мёд', 'г', 20),
        ],
    },
    {
        'name': 'Омлет с помидорами',
        'text': '1. Взбейте яйца с молоком и солью.\n'
                '2. Обжарьте нарезанные помидоры на масле.\n'
                '3. Залейте яичной смесью и готовьте под крышкой 5 минут.',
        'cooking_time': 10,
        'tags': ['breakfast'],
        'ingredients': [
            ('яйцо', 'шт.', 3),
            ('помидор', 'г', 100),
            ('молоко', 'мл', 50),
            ('соль', 'г', 2),
            ('масло растительное', 'мл', 10),
        ],
    },
    {
        'name': 'Сырники',
        'text': '1. Смешайте творог, яйцо, сахар и муку.\n'
                '2. Сформируйте лепёшки.\n'
                '3. Обжарьте до золотистой корочки с двух сторон.',
        'cooking_time': 25,
        'tags': ['breakfast', 'dessert'],
        'ingredients': [
            ('творог', 'г', 300),
            ('яйцо', 'шт.', 1),
            ('мука', 'г', 60),
            ('сахар', 'г', 40),
            ('соль', 'г', 2),
        ],
    },
    {
        'name': 'Борщ',
        'text': '1. Сварите бульон из говядины.\n'
                '2. Добавьте натёртую свёклу, морковь, лук и капусту.\n'
                '3. Варите до готовности, посолите и дайте настояться.',
        'cooking_time': 120,
        'tags': ['lunch', 'dinner', 'soup'],
        'ingredients': [
            ('свёкла', 'г', 200),
            ('капуста', 'г', 200),
            ('картофель', 'г', 200),
            ('морковь', 'г', 100),
            ('лук', 'г', 80),
            ('говядина', 'г', 400),
            ('соль', 'г', 5),
        ],
    },
    {
        'name': 'Солянка',
        'text': '1. Обжарьте лук с томатной пастой.\n'
                '2. Добавьте бульон, колбасу и солёные огурцы.\n'
                '3. В конце положите оливки и ломтик лимона.',
        'cooking_time': 90,
        'tags': ['lunch', 'soup'],
        'ingredients': [
            ('колбаса', 'г', 200),
            ('огурцы солёные', 'г', 150),
            ('лук', 'г', 80),
            ('оливки', 'г', 50),
            ('лимон', 'г', 30),
            ('томатная паста', 'г', 40),
        ],
    },
    {
        'name': 'Грибной суп',
        'text': '1. Обжарьте лук и морковь.\n'
                '2. Добавьте нарезанные шампиньоны и картофель.\n'
                '3. Залейте водой и варите 30 минут, заправьте сметаной.',
        'cooking_time': 60,
        'tags': ['lunch', 'soup'],
        'ingredients': [
            ('шампиньоны', 'г', 300),
            ('картофель', 'г', 200),
            ('лук', 'г', 80),
            ('морковь', 'г', 80),
            ('сметана', 'г', 50),
        ],
    },
    {
        'name': 'Салат «Цезарь»',
        'text': '1. Обжарьте куриное филе и нарежьте полосками.\n'
                '2. Смешайте листья салата, черри и сухарики.\n'
                '3. Заправьте соусом и посыпьте пармезаном.',
        'cooking_time': 30,
        'tags': ['lunch', 'salad'],
        'ingredients': [
            ('куриное филе', 'г', 300),
            ('салат романо', 'г', 150),
            ('помидоры черри', 'г', 100),
            ('сухарики', 'г', 60),
            ('сыр пармезан', 'г', 40),
            ('соус цезарь', 'мл', 60),
        ],
    },
    {
        'name': 'Греческий салат',
        'text': '1. Нарежьте огурцы, помидоры и перец крупными кубиками.\n'
                '2. Добавьте фету и оливки.\n'
                '3. Заправьте оливковым маслом.',
        'cooking_time': 15,
        'tags': ['lunch', 'salad'],
        'ingredients': [
            ('огурцы', 'г', 200),
            ('помидоры', 'г', 200),
            ('перец болгарский', 'г', 150),
            ('сыр фета', 'г', 100),
            ('оливки', 'г', 60),
            ('масло оливковое', 'мл', 30),
        ],
    },
    {
        'name': 'Винегрет',
        'text': '1. Отварите и нарежьте свёклу, картофель и морковь.\n'
                '2. Добавьте солёные огурцы и горошек.\n'
                '3. Заправьте растительным маслом.',
        'cooking_time': 40,
        'tags': ['lunch', 'salad'],
        'ingredients': [
            ('свёкла', 'г', 200),
            ('картофель', 'г', 200),
            ('морковь', 'г', 150),
            ('огурцы солёные', 'г', 100),
            ('горошек', 'г', 100),
            ('масло растительное', 'мл', 30),
        ],
    },
    {
        'name': 'Паста карбонара',
        'text': '1. Отварите спагетти до состояния аль денте.\n'
                '2. Обжарьте бекон с чесноком.\n'
                '3. Смешайте с яйцами и пармезаном, прогрейте, '
                'не доводя до кипения.',
        'cooking_time': 25,
        'tags': ['dinner'],
        'ingredients': [
            ('спагетти', 'г', 300),
            ('бекон', 'г', 150),
            ('яйцо', 'шт.', 2),
            ('сыр пармезан', 'г', 60),
            ('чеснок', 'г', 10),
        ],
    },
    {
        'name': 'Плов',
        'text': '1. Обжарьте мясо с луком и морковью.\n'
                '2. Добавьте рис и воду в пропорции 1:2.\n'
                '3. Готовьте под крышкой, в конце положите чеснок.',
        'cooking_time': 90,
        'tags': ['lunch', 'dinner'],
        'ingredients': [
            ('рис', 'г', 400),
            ('говядина', 'г', 500),
            ('морковь', 'г', 200),
            ('лук', 'г', 150),
            ('масло растительное', 'мл', 50),
            ('чеснок', 'г', 20),
        ],
    },
    {
        'name': 'Куриные котлеты',
        'text': '1. Смешайте фарш, яйцо, тёртый лук и размоченный хлеб.\n'
                '2. Посолите и вымешайте.\n'
                '3. Обжарьте котлеты до готовности.',
        'cooking_time': 40,
        'tags': ['dinner'],
        'ingredients': [
            ('куриный фарш', 'г', 500),
            ('яйцо', 'шт.', 1),
            ('лук', 'г', 100),
            ('хлеб белый', 'г', 80),
            ('соль', 'г', 5),
        ],
    },
    {
        'name': 'Запечённая курица с картофелем',
        'text': '1. Натрите курицу маслом, чесноком и розмарином.\n'
                '2. Выложите на противень вместе с картофелем.\n'
                '3. Запекайте при 200 °C около 70 минут.',
        'cooking_time': 100,
        'tags': ['dinner'],
        'ingredients': [
            ('курица', 'г', 1200),
            ('картофель', 'г', 800),
            ('розмарин', 'г', 5),
            ('чеснок', 'г', 20),
            ('масло оливковое', 'мл', 40),
        ],
    },
    {
        'name': 'Тушёные овощи',
        'text': '1. Нарежьте кабачок, баклажан и перец.\n'
                '2. Обжарьте лук, добавьте овощи и помидоры.\n'
                '3. Тушите под крышкой 30 минут.',
        'cooking_time': 50,
        'tags': ['dinner'],
        'ingredients': [
            ('кабачок', 'г', 300),
            ('баклажан', 'г', 300),
            ('перец болгарский', 'г', 200),
            ('помидоры', 'г', 200),
            ('лук', 'г', 100),
        ],
    },
    {
        'name': 'Шарлотка с яблоками',
        'text': '1. Взбейте яйца с сахаром до пышной массы.\n'
                '2. Вмешайте муку и нарезанные яблоки.\n'
                '3. Выпекайте при 180 °C около 40 минут.',
        'cooking_time': 60,
        'tags': ['dessert', 'baking'],
        'ingredients': [
            ('яблоки', 'г', 500),
            ('яйцо', 'шт.', 4),
            ('мука', 'г', 200),
            ('сахар', 'г', 180),
        ],
    },
    {
        'name': 'Панкейки',
        'text': '1. Смешайте муку, сахар и разрыхлитель.\n'
                '2. Влейте молоко и яйца, размешайте до однородности.\n'
                '3. Жарьте небольшие оладьи на сухой сковороде.',
        'cooking_time': 20,
        'tags': ['breakfast', 'dessert'],
        'ingredients': [
            ('мука', 'г', 200),
            ('молоко', 'мл', 250),
            ('яйцо', 'шт.', 2),
            ('сахар', 'г', 30),
            ('разрыхлитель', 'г', 10),
        ],
    },
    {
        'name': 'Овсяное печенье',
        'text': '1. Разотрите масло с сахаром и яйцом.\n'
                '2. Добавьте хлопья и муку.\n'
                '3. Выпекайте при 180 °C 15 минут.',
        'cooking_time': 30,
        'tags': ['dessert', 'baking'],
        'ingredients': [
            ('овсяные хлопья', 'г', 150),
            ('мука', 'г', 100),
            ('масло сливочное', 'г', 100),
            ('сахар', 'г', 100),
            ('яйцо', 'шт.', 1),
        ],
    },
    {
        'name': 'Домашний лимонад',
        'text': '1. Растворите сахар в холодной воде.\n'
                '2. Добавьте сок лимона и ломтики лимона.\n'
                '3. Положите мяту и охладите.',
        'cooking_time': 10,
        'tags': ['drink'],
        'ingredients': [
            ('лимон', 'г', 200),
            ('сахар', 'г', 100),
            ('вода', 'мл', 1000),
            ('мята', 'г', 20),
        ],
    },
    {
        'name': 'Компот из ягод',
        'text': '1. Доведите воду с сахаром до кипения.\n'
                '2. Добавьте ягоды и варите 5 минут.\n'
                '3. Дайте напитку настояться и остыть.',
        'cooking_time': 25,
        'tags': ['drink'],
        'ingredients': [
            ('ягоды', 'г', 300),
            ('сахар', 'г', 100),
            ('вода', 'мл', 1500),
        ],
    },
    {
        'name': 'Банановый смузи',
        'text': '1. Нарежьте банан.\n'
                '2. Сложите в блендер с молоком, йогуртом и мёдом.\n'
                '3. Взбейте до однородности и подавайте охлаждённым.',
        'cooking_time': 5,
        'tags': ['drink', 'breakfast'],
        'ingredients': [
            ('банан', 'г', 200),
            ('молоко', 'мл', 200),
            ('мёд', 'г', 20),
            ('йогурт', 'г', 100),
        ],
    },
]


def _load_font(size):
    """Подбирает доступный TTF-шрифт или возвращает стандартный."""
    candidates = (
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
        'C:/Windows/Fonts/arialbd.ttf',
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap_text(draw, text, font, max_width):
    """Разбивает строку на строки, помещающиеся в заданную ширину."""
    lines = []
    current = ''
    for word in text.split():
        candidate = f'{current} {word}'.strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def build_image(title, index):
    """Генерирует изображение-заглушку с названием блюда.

    Фон — вертикальный градиент из палитры, поверх — название рецепта.
    Изображение генерируется программно, поэтому не защищено авторским
    правом и не требует доступа к сети.
    """
    width, height = 800, 600
    top = PALETTE[index % len(PALETTE)]
    bottom = tuple(max(0, channel - 90) for channel in top)

    image = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(image)

    for y in range(height):
        ratio = y / height
        color = tuple(
            int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)

    font = _load_font(56)
    lines = _wrap_text(draw, title, font, width - 120)
    line_height = getattr(font, 'size', 24) + 12
    y = (height - line_height * len(lines)) / 2
    for line in lines:
        line_width = draw.textlength(line, font=font)
        draw.text(((width - line_width) / 2, y), line, font=font,
                  fill=(255, 255, 255))
        y += line_height

    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', quality=85)
    return ContentFile(buffer.getvalue(),
                       name=f'recipe_{index + 1:02d}.jpg')


class Command(BaseCommand):
    """Создаёт демонстрационные рецепты для тестирования."""

    help = ('Загружает ~20 демонстрационных рецептов с генерируемыми '
            'изображениями (Pillow) для тестирования проекта.')

    def add_arguments(self, parser):
        parser.add_argument(
            '--author', default=DEFAULT_AUTHOR,
            help=f'Имя пользователя-автора рецептов (по умолчанию '
                 f'{DEFAULT_AUTHOR}).')
        parser.add_argument(
            '--clear', action='store_true',
            help='Удалить все рецепты указанного автора перед загрузкой.')

    def handle(self, *args, **options):
        author = self.get_author(options['author'])

        if options['clear']:
            deleted, _ = Recipe.objects.filter(author=author).delete()
            self.stdout.write(self.style.WARNING(
                f'Удалено объектов: {deleted}'))

        tags = self.get_tags()

        created = skipped = 0
        for index, data in enumerate(RECIPES):
            exists = Recipe.objects.filter(
                name=data['name'], author=author).exists()
            if exists:
                skipped += 1
                continue

            recipe = Recipe.objects.create(
                author=author,
                name=data['name'],
                text=data['text'],
                cooking_time=data['cooking_time'],
                image=build_image(data['name'], index),
            )
            recipe.tags.set(tags[slug] for slug in data['tags'])
            self.add_ingredients(recipe, data['ingredients'])
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Готово: создано рецептов {created}, пропущено {skipped} '
            f'(всего в базе: {Recipe.objects.count()}).'))

    def get_author(self, username):
        """Возвращает (создаёт при необходимости) демо-пользователя."""
        email = f'{username}@foodgram.local'
        user, was_created = CustomUser.objects.get_or_create(
            username=username,
            defaults={
                'email': email,
                'first_name': 'Демо',
                'last_name': 'Автор',
            },
        )
        if was_created:
            user.set_password(DEFAULT_PASSWORD)
            user.save(update_fields=['password'])
            self.stdout.write(self.style.WARNING(
                f'Создан демо-пользователь: {username} / {DEFAULT_PASSWORD}'))
        return user

    def get_tags(self):
        """Создаёт базовые теги и возвращает их по слагам."""
        tags = {}
        for slug, name in TAGS:
            tag, _ = Tag.objects.get_or_create(
                slug=slug, defaults={'name': name})
            tags[slug] = tag
        return tags

    def add_ingredients(self, recipe, ingredients):
        """Добавляет состав рецепта, создавая ингредиенты при необходимости."""
        for name, unit, amount in ingredients:
            ingredient, _ = Ingredient.objects.get_or_create(
                name=name, measurement_unit=unit)
            AmountIngredient.objects.create(
                recipe=recipe, ingredient=ingredient, amount=amount)
