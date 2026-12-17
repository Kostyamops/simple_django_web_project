from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import Car, Owner


class OwnerForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Owner
        fields = ('username', 'first_name', 'last_name', 'birth_date',
                  'passport_number', 'address', 'nationality')
        widgets = {'birth_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in ('passport_number', 'address', 'nationality'):
            self.fields[field].required = True


class OwnerChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Owner


class CarForm(forms.ModelForm):
    class Meta:
        model = Car
        fields = ('brand', 'model', 'plate', 'color')
