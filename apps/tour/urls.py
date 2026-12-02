from django.urls import path

from . import views

app_name = "tour"

urlpatterns = [
    path("", views.tour, name="index"),
]
