from django.urls import path
from . import views

urlpatterns = [
    path('', views.CarList.as_view(), name='cars'),
    path('car/new/', views.CarCreate.as_view(), name='car_new'),
    path('car/<int:pk>/', views.CarDetail.as_view(), name='car'),
    path('car/<int:pk>/edit/', views.CarUpdate.as_view(), name='car_edit'),
    path('car/<int:pk>/delete/', views.CarDelete.as_view(), name='car_delete'),
    path('owners/', views.owners, name='owners'),
    path('owner/<int:pk>', views.owner, name='owner'),
    path('owner/<int:pk>/', views.owner),
    path('register/', views.register, name='register'),
    path('login/', views.SignIn.as_view(), name='login'),
    path('logout/', views.sign_out, name='logout'),
]
