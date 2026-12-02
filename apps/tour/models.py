from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.catalog.models import Category
from apps.core.images import image_extension_validator, shrink_image, validate_panorama_size
from apps.core.translation import TranslatedMixin

# Ko'p telefon va kompyuterlar 8192 pikseldan katta rasmni 3D'da ko'rsata olmaydi
PANORAMA_MAX_SIDE = 8192


class TourSceneQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class TourScene(TranslatedMixin, models.Model):
    """3D sayrdagi bitta nuqta: shu joydan olingan panorama surat."""

    class Orientation(models.TextChoices):
        HORIZONTAL = "horizontal", _("Horizontal (look around)")
        VERTICAL = "vertical", _("Vertical (shelf → ceiling → shelf)")

    title_uz = models.CharField(_("Title (Uzbek)"), max_length=120)
    title_en = models.CharField(_("Title (English)"), max_length=120, blank=True)
    title_ru = models.CharField(_("Title (Russian)"), max_length=120, blank=True)
    image = models.ImageField(
        _("Panorama"),
        upload_to="tour/",
        validators=[image_extension_validator, validate_panorama_size],
        help_text=_("A panorama taken with the phone's Panorama mode. Very large images are reduced automatically."),
    )
    orientation = models.CharField(
        _("Panorama type"), max_length=12, choices=Orientation.choices, default=Orientation.HORIZONTAL
    )
    coverage = models.PositiveSmallIntegerField(
        _("Coverage (degrees)"),
        default=360,
        validators=[MinValueValidator(60), MaxValueValidator(360)],
        help_text=_("How many degrees the panorama covers: 360 = a full circle, 180 = half. If the picture looks stretched or squeezed, adjust this number."),
    )
    initial_yaw = models.FloatField(
        _("Start direction (yaw)"), default=0,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        help_text=_("0 = the middle of the photo. Negative = left, positive = right."),
    )
    initial_pitch = models.FloatField(
        _("Start tilt (pitch)"), default=0,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        help_text=_("0 = straight ahead. Positive = up, negative = down."),
    )
    order = models.PositiveIntegerField(_("Order"), default=0, help_text=_("The tour starts from the first point."))
    is_active = models.BooleanField(_("Visible on site"), default=True)

    objects = TourSceneQuerySet.as_manager()

    class Meta:
        verbose_name = _("Tour point")
        verbose_name_plural = _("Tour points")
        ordering = ["order", "pk"]

    def __str__(self):
        return self.title_uz

    @property
    def title(self) -> str:
        return self.tr("title")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        shrink_image(self.image, max_side=PANORAMA_MAX_SIDE)


class TourHotspot(TranslatedMixin, models.Model):
    """Panorama ustidagi belgi: boshqa nuqtaga o'tish yoki katalog/sahifani ochish."""

    class Kind(models.TextChoices):
        SCENE = "scene", _("Go to another point")
        CATEGORY = "category", _("Open a catalog category")
        LINK = "link", _("Open a page")

    scene = models.ForeignKey(TourScene, verbose_name=_("Tour point"), on_delete=models.CASCADE, related_name="hotspots")
    kind = models.CharField(_("Type"), max_length=12, choices=Kind.choices, default=Kind.SCENE)
    target_scene = models.ForeignKey(
        TourScene, verbose_name=_("Go to point"), null=True, blank=True,
        on_delete=models.CASCADE, related_name="incoming_hotspots",
    )
    category = models.ForeignKey(
        Category, verbose_name=_("Category"), null=True, blank=True, on_delete=models.CASCADE, related_name="+",
    )
    url = models.CharField(
        _("Page link"), max_length=300, blank=True,
        help_text=_("A page of this site, e.g. /#contact or /catalog/"),
    )
    label_uz = models.CharField(_("Label (Uzbek)"), max_length=80, blank=True)
    label_en = models.CharField(_("Label (English)"), max_length=80, blank=True)
    label_ru = models.CharField(_("Label (Russian)"), max_length=80, blank=True)
    yaw = models.FloatField(_("Direction (yaw)"), default=0, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    pitch = models.FloatField(_("Height (pitch)"), default=0, validators=[MinValueValidator(-90), MaxValueValidator(90)])

    class Meta:
        verbose_name = _("Tour sign")
        verbose_name_plural = _("Tour signs")
        ordering = ["pk"]

    def __str__(self):
        return self.label_uz or self.get_kind_display()

    @property
    def label(self) -> str:
        return self.tr("label")

    def clean(self):
        super().clean()
        errors = {}
        if self.kind == self.Kind.SCENE:
            if not self.target_scene_id:
                errors["target_scene"] = _("Choose the point to go to.")
            elif self.target_scene_id == self.scene_id:
                errors["target_scene"] = _("A sign cannot lead to the same point.")
        elif self.kind == self.Kind.CATEGORY and not self.category_id:
            errors["category"] = _("Choose a category.")
        elif self.kind == self.Kind.LINK:
            if not self.url.startswith("/") or self.url.startswith("//"):
                errors["url"] = _("Enter a link to a page of this site, starting with /")
        if errors:
            raise ValidationError(errors)

    def target_url(self) -> str:
        if self.kind == self.Kind.CATEGORY and self.category_id:
            return self.category.get_absolute_url()
        if self.kind == self.Kind.LINK:
            return self.url
        return ""
