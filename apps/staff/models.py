from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.images import image_extension_validator, shrink_image, validate_image_size
from apps.core.models import ContactLinksMixin
from apps.core.translation import TranslatedMixin


class StaffMemberQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class StaffMember(TranslatedMixin, ContactLinksMixin):
    """Do'kon xodimi: ism, lavozim va aloqa havolalari."""

    full_name = models.CharField(_("Full name"), max_length=120)
    position_uz = models.CharField(_("Position (Uzbek)"), max_length=120)
    position_en = models.CharField(_("Position (English)"), max_length=120, blank=True)
    position_ru = models.CharField(_("Position (Russian)"), max_length=120, blank=True)
    photo = models.ImageField(
        _("Photo"),
        upload_to="staff/",
        blank=True,
        validators=[image_extension_validator, validate_image_size],
    )
    order = models.PositiveIntegerField(_("Order"), default=0)
    is_active = models.BooleanField(_("Visible on site"), default=True)

    objects = StaffMemberQuerySet.as_manager()

    class Meta:
        verbose_name = _("Staff member")
        verbose_name_plural = _("Staff members")
        ordering = ["order", "full_name"]

    def __str__(self):
        return self.full_name

    @property
    def position(self) -> str:
        return self.tr("position")

    @property
    def initials(self) -> str:
        parts = [p for p in self.full_name.split() if p]
        return "".join(p[0] for p in parts[:2]).upper()

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        shrink_image(self.photo, max_side=800)
