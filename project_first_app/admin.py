from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import OwnerChangeForm, OwnerForm
from .models import Car, DriverLicense, Owner, Ownership

admin.site.site_header = 'Автореестр'
admin.site.site_title = 'Автореестр'
admin.site.index_title = 'Управление данными'
admin.site.enable_nav_sidebar = False


@admin.register(Owner)
class OwnerAdmin(UserAdmin):
    form = OwnerChangeForm
    add_form = OwnerForm
    list_display = ('username', 'last_name', 'first_name', 'birth_date', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Данные владельца', {'fields': ('birth_date', 'passport_number', 'address', 'nationality')}),
    )
    add_fieldsets = ((None, {'fields': (*OwnerForm.Meta.fields, 'password1', 'password2')}),)


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ('plate', 'brand', 'model', 'color')
    search_fields = ('plate', 'brand', 'model')


@admin.register(Ownership)
class OwnershipAdmin(admin.ModelAdmin):
    list_display = ('car', 'owner', 'start', 'end')
    list_select_related = ('car', 'owner')
    search_fields = ('owner__last_name', 'car__plate')


@admin.register(DriverLicense)
class LicenseAdmin(admin.ModelAdmin):
    list_display = ('number', 'owner', 'category', 'issued_at')
    list_filter = ('category',)
