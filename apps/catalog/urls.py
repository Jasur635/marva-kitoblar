from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.product_list, name="list"),
    path("category/<slug:slug>/", views.product_list, name="category"),
    path("item/<slug:slug>/", views.product_detail, name="product"),
    path("comment/<int:pk>/delete/", views.comment_delete, name="comment_delete"),
]
