from datetime import timedelta
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Car, Owner, Ownership, DriverLicense


class RegistryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.first = Owner.objects.create_superuser(
            username='staff', first_name='Вера', last_name='Павлова', password='Testpass!67',
            passport_number='DEMO-777', address='Примерск, 7', nationality='русская')
        cls.other = Owner.objects.create_user(username='other', first_name='Антон', last_name='Лебедев')
        cls.car = Car.objects.create(brand='Toyota', model='Camry', plate='Т123ТТ')
        cls.start = timezone.now() - timedelta(days=10)
        cls.end = timezone.now() - timedelta(days=1)
        Ownership.objects.create(owner=cls.first, car=cls.car, start=cls.start, end=cls.end)

    def test_owner_detail_and_not_found(self):
        self.assertContains(self.client.get(reverse('owner', args=[self.first.pk])), 'Toyota')
        self.assertEqual(self.client.get('/owner/99999').status_code, 404)

    def test_personal_data_private(self):
        path = reverse('owner', args=[self.first.pk])
        for viewer in (None, self.other, self.first):
            if viewer:
                self.client.force_login(viewer)
            response = self.client.get(path)
            for value in ('DEMO-777', 'Примерск, 7', 'русская'):
                if viewer == self.first:
                    self.assertContains(response, value)
                else:
                    self.assertNotContains(response, value)

    def test_owner_registration(self):
        data = dict(username='owner', first_name='Анна', last_name='Тестова', nationality='русская',
                    address='Примерск, 5', passport_number='DEMO-123',
                    password1='TestPass!678', password2='TestPass!678')
        response = self.client.post('/register/', data, follow=True)
        person = Owner.objects.get(username='owner')
        self.assertTrue(person.check_password(data['password1']))
        self.assertFalse(person.is_staff)
        self.assertContains(response, 'DEMO-123')
        self.assertContains(self.client.get('/owners/'), 'Тестова')
        self.assertEqual(self.client.post('/register/', dict(data, username='dup')).status_code, 200)
        self.assertFalse(Owner.objects.filter(username='dup').exists())

    def test_admin_extra_fields(self):
        self.client.force_login(self.first)
        for name, args in [('add', []), ('change', [self.other.pk])]:
            response = self.client.get(reverse('admin:project_first_app_owner_' + name, args=args))
            for field in ('passport_number', 'address', 'nationality'):
                self.assertContains(response, f'name="{field}"')

    def test_car_history_and_current_owner(self):
        self.assertContains(self.client.get('/'), 'Не указан')
        Ownership.objects.create(owner=self.other, car=self.car, start=self.end)
        self.assertContains(self.client.get('/?q=Toyota'), 'Лебедев')
        self.assertNotContains(self.client.get('/?q=Volvo'), 'Toyota')
        response = self.client.get(reverse('car', args=[self.car.pk]))
        for surname in ('Лебедев', 'Павлова'):
            self.assertContains(response, surname)
        self.assertCountEqual(self.car.owners.all(), [self.first, self.other])

    def test_invalid_and_overlapping_periods(self):
        for start, end in [(self.end, self.start), (self.start, None), (self.start, self.end)]:
            obj = Ownership(car=self.car, owner=self.other, start=start, end=end)
            with self.assertRaises(ValidationError):
                obj.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ownership.objects.create(car=self.car, owner=self.other, start=self.start)

    def test_car_write_permissions(self):
        paths = ['/car/new/', f'/car/{self.car.pk}/edit/', f'/car/{self.car.pk}/delete/']
        for path in paths:
            self.assertEqual(self.client.post(path).status_code, 302)
        self.client.force_login(self.other)
        for path in paths:
            self.assertEqual(self.client.post(path).status_code, 403)
        self.assertEqual(Car.objects.count(), 1)

    def test_car_crud(self):
        self.client.force_login(self.first)
        data = dict(brand='Skoda', model='Octavia', plate='в123 вв', color='Белый')
        self.assertContains(self.client.post('/car/new/', data, follow=True), 'В123ВВ')
        car = Car.objects.get(brand='Skoda')
        path = reverse('car', args=[car.pk])
        self.assertContains(self.client.post(path + 'edit/', dict(data, color='Чёрный'), follow=True), 'Чёрный')
        self.assertContains(self.client.get(path + 'delete/'), 'Удалить автомобиль')
        self.assertRedirects(self.client.post(path + 'delete/'), '/')
        self.assertEqual(self.client.get(path).status_code, 404)


@override_settings(SHOW_DEMO=True)
class DemoTests(TestCase):
    def test_seed_forms_and_counts(self):
        for _ in range(2):
            call_command('seed_demo', stdout=StringIO())
        self.assertEqual(Owner.objects.count(), 9)
        self.assertEqual(Car.objects.count(), 10)
        self.assertEqual(Ownership.objects.count(), 30)
        self.assertEqual(DriverLicense.objects.count(), 9)
        self.assertFalse(Owner.objects.annotate(n=Count('cars', distinct=True)).filter(n__lt=3).exists())
        self.assertTrue(self.client.login(username='owner2', password='Garage!2026'))
        self.assertContains(self.client.get('/'), 'Автомобили')
