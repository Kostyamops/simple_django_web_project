from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db.models import Count, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CarForm, OwnerForm
from .models import Car, Owner, Ownership


class SignIn(LoginView):
    extra_context = {'demo': settings.SHOW_DEMO}


@require_POST
def sign_out(request):
    logout(request)
    return redirect('cars')


def owners(request):
    query = request.GET.get('q', '').strip()
    rows = Owner.objects.filter(is_active=True).annotate(car_count=Count('cars', distinct=True))
    if query:
        rows = rows.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query))
    return render(request, 'owners.html', {'owners': rows, 'q': query})


def owner(request, pk):
    person = get_object_or_404(Owner, pk=pk, is_active=True)
    return render(request, 'owner.html', {
        'person': person, 'private': request.user.is_staff or request.user.pk == person.pk,
        'periods': person.periods.select_related('car'),
    })


def register(request):
    form = OwnerForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        person = form.save()
        if not request.user.is_authenticated:
            login(request, person)
        return redirect('owner', pk=person.pk)
    return render(request, 'form.html', {'form': form, 'title': 'Новый владелец', 'cancel': 'owners'})


class CarList(ListView):
    model = Car
    template_name = 'cars.html'
    context_object_name = 'cars'

    def get_queryset(self):
        query = self.request.GET.get('q', '').strip()
        now = timezone.now()
        current = Ownership.objects.filter(car_id=OuterRef('pk'), start__lte=now).filter(
            Q(end__isnull=True) | Q(end__gt=now))
        rows = Car.objects.annotate(current_owner=current.values('owner_id')[:1],
                                    surname=current.values('owner__last_name')[:1],
                                    given=current.values('owner__first_name')[:1])
        if query:
            rows = rows.filter(Q(brand__icontains=query) | Q(model__icontains=query) | Q(plate__icontains=query))
        return rows


class CarDetail(DetailView):
    model = Car
    template_name = 'car.html'

    def get_context_data(self, **kwargs):
        return super().get_context_data(periods=self.object.periods.select_related('owner'), **kwargs)


class StaffOnly(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff


class CarEditor(StaffOnly):
    model = Car
    form_class = CarForm
    template_name = 'form.html'

    def get_success_url(self):
        return reverse_lazy('car', kwargs={'pk': self.object.pk})


class CarCreate(CarEditor, CreateView):
    extra_context = {'title': 'Новый автомобиль', 'cancel': 'cars'}


class CarUpdate(CarEditor, UpdateView):
    extra_context = {'title': 'Изменить автомобиль', 'cancel': 'cars'}


class CarDelete(StaffOnly, DeleteView):
    model = Car
    template_name = 'delete.html'
    success_url = reverse_lazy('cars')
    http_method_names = ['get', 'post', 'head', 'options']
