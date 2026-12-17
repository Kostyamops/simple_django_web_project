from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class Owner(AbstractUser):
    first_name = models.CharField('Имя', max_length=30)
    last_name = models.CharField('Фамилия', max_length=30)
    birth_date = models.DateField('Дата рождения', blank=True, null=True)
    passport_number = models.CharField('Номер паспорта', max_length=24, unique=True, null=True, blank=True)
    address = models.CharField('Домашний адрес', max_length=250, blank=True)
    nationality = models.CharField('Национальность', max_length=80, blank=True)

    class Meta:
        verbose_name = 'владелец'
        verbose_name_plural = 'Владельцы'
        ordering = ['last_name', 'first_name', 'id']

    def clean(self):
        super().clean()
        if self.birth_date and self.birth_date > timezone.localdate():
            raise ValidationError({'birth_date': 'Дата рождения не может быть в будущем.'})

    def __str__(self):
        return f'{self.last_name} {self.first_name}'.strip() or self.username


class Car(models.Model):
    plate = models.CharField('Госномер', max_length=15, unique=True)
    brand = models.CharField('Марка', max_length=20)
    model = models.CharField('Модель', max_length=20)
    color = models.CharField('Цвет', max_length=30, blank=True)
    owners = models.ManyToManyField(Owner, through='Ownership', related_name='cars')

    class Meta:
        verbose_name = 'автомобиль'
        verbose_name_plural = 'Автомобили'
        ordering = ['brand', 'model', 'plate']

    def clean(self):
        self.plate = ''.join(self.plate.split()).upper()

    def __str__(self):
        return f'{self.brand} {self.model} · {self.plate}'


class Ownership(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name='periods', verbose_name='Владелец')
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='periods', verbose_name='Автомобиль')
    start = models.DateTimeField('Начало владения')
    end = models.DateTimeField('Конец владения', blank=True, null=True)

    class Meta:
        verbose_name = 'период владения'
        verbose_name_plural = 'История владения'
        ordering = ['-start']
        constraints = [
            models.CheckConstraint(check=Q(end__isnull=True) | Q(end__gt=F('start')), name='positive_period'),
            ExclusionConstraint(name='one_owner_at_a_time', expressions=[
                ('car', RangeOperators.EQUAL),
                (models.Func('start', 'end', function='TSTZRANGE', output_field=DateTimeRangeField()),
                 RangeOperators.OVERLAPS),
            ]),
        ]

    def clean(self):
        if not self.car_id or not self.start:
            return
        if self.end and self.end <= self.start:
            raise ValidationError({'end': 'Окончание должно быть позже начала.'})
        others = Ownership.objects.filter(car_id=self.car_id).exclude(pk=self.pk)
        if self.end:
            others = others.filter(start__lt=self.end)
        if others.filter(Q(end__isnull=True) | Q(end__gt=self.start)).exists():
            raise ValidationError('В этот период у автомобиля уже есть владелец.')

    def __str__(self):
        return f'{self.car} — {self.owner}'


class DriverLicense(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name='licenses', verbose_name='Владелец')
    number = models.CharField('Номер удостоверения', max_length=10, unique=True)
    category = models.CharField('Категория', max_length=10, choices=[(x, x) for x in
                                ('A', 'A1', 'B', 'B1', 'C', 'C1', 'D', 'D1', 'BE', 'CE', 'DE', 'M')])
    issued_at = models.DateTimeField('Дата выдачи')

    class Meta:
        verbose_name = 'водительское удостоверение'
        verbose_name_plural = 'Водительские удостоверения'

    def __str__(self):
        return f'{self.number} · {self.category}'
