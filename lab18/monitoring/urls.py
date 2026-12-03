from django.urls import path

from . import views

app_name = "monitoring"

urlpatterns = [
    path("", views.device_list, name="list"),
    path("devices/<int:pk>/", views.device_detail, name="detail"),
    path("devices/<int:pk>/delete/", views.device_delete, name="delete"),
    path("measurements/new/", views.measurement_create, name="measurement_new"),
]
