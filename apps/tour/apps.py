from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class TourConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tour"
    label = "tour"
    verbose_name = _("3D tour")
