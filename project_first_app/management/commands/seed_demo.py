"""Populate a fresh local demo using the same forms as a browser."""
from datetime import datetime
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from project_first_app.models import Car, DriverLicense, Owner, Ownership

PEOPLE = [
    ('Алексей', 'Воронов'), ('Мария', 'Орлова'), ('Антон', 'Миронов'),
    ('Вера', 'Павлова'), ('Олег', 'Соколов'), ('Анна', 'Смирнова'),
    ('Роман', 'Лебедев'), ('Алёна', 'Волкова'), ('Марк', 'Лазарев'),
]
CARS = [
    ('Toyota', 'Camry', 'Белый'), ('Kia', 'Rio', 'Синий'), ('Skoda', 'Octavia', 'Серый'),
    ('Volvo', 'XC60', 'Чёрный'), ('Lada', 'Vesta', 'Красный'), ('Mazda', 'CX-5', 'Белый'),
    ('Honda', 'Civic', 'Серебристый'), ('BMW', '320i', 'Синий'), ('Ford', 'Focus', 'Серый'),
    ('Audi', 'A4', 'Зелёный'),
]
PASSWORD = 'Garage!2026'


class Command(BaseCommand):
    help = 'Загрузить вымышленные данные через Django-admin и формы сайта в пустую демобазу'

    def submit(self, url, data):
        response = self.client.post(url, data)
        if response.status_code != 302 or response.url.startswith('/login/'):
            raise CommandError(f'Форма {url} не сохранена, HTTP {response.status_code}')

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.SHOW_DEMO:
            raise CommandError('Деморежим выключен. Для локальной базы задайте AUTO_DEMO=1.')
        if Owner.objects.exists() or Car.objects.exists():
            self.stdout.write('База уже содержит данные. Демозаписи не добавлены.')
            return

        self.client = Client(HTTP_HOST='localhost')
        people, cars = [], []
        for n, (first, last) in enumerate(PEOPLE, 1):
            data = dict(username='admin' if n == 1 else f'owner{n}', first_name=first, last_name=last,
                        passport_number=f'DEMO-{n:04}', address=f'г. Примерск, ул. Учебная, д. {n}',
                        nationality='русская' if first.endswith(('а', 'я')) else 'русский',
                        birth_date=f'199{n}-02-10')
            if n == 1:
                admin = Owner.objects.create_superuser(password=PASSWORD, **data)
                self.client.force_login(admin)
            else:
                url = 'admin:project_first_app_owner_add' if n <= 3 else 'register'
                self.submit(reverse(url), dict(data, password1=PASSWORD, password2=PASSWORD, _save='1'))
            people.append(Owner.objects.get(username=data['username']))
            DriverLicense.objects.create(owner=people[-1], number=f'DEMO{n:06}', category='B',
                                         issued_at=timezone.make_aware(datetime(2018, 1, n)))

        for n, (brand, model, color) in enumerate(CARS, 1):
            data = dict(brand=brand, model=model, plate=f'А{n:03}АА178', color=color, _save='1')
            self.submit(reverse('admin:project_first_app_car_add' if n <= 4 else 'car_new'), data)
            cars.append(Car.objects.get(plate=data['plate']))

        # Each row lists consecutive owners of one car. The last period stays open.
        history = [(2, 1, 4), (2, 3, 5), (3, 2, 6), (3, 1, 7), (4, 5, 8),
                   (5, 6, 9), (6, 7, 1), (7, 8, 2), (8, 9, 3), (9, 4, 6)]
        for car, chain in zip(cars, history):
            for i, owner in enumerate(chain):
                self.submit(reverse('admin:project_first_app_ownership_add'), {
                    'owner': people[owner-1].pk, 'car': car.pk,
                    'start_0': f'{2019 + 2*i}-01-01', 'start_1': '12:00:00',
                    'end_0': f'{2021 + 2*i}-01-01' if i < len(chain)-1 else '',
                    'end_1': '12:00:00' if i < len(chain)-1 else '', '_save': '1',
                })
        self.client.logout()
        self.stdout.write(f'Владельцев: {len(people)}, машин: {len(cars)}, периодов: {Ownership.objects.count()}')
