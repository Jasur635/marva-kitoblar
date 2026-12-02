from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.images import image_extension_validator, shrink_image, validate_image_size
from apps.core.text import unique_slug
from apps.core.translation import TranslatedMixin


class Category(TranslatedMixin, models.Model):
    """Katalog bo'limi. Bo'limlar ichma-ich bo'lishi mumkin: Kitoblar → Badiiy adabiyot."""

    parent = models.ForeignKey(
        "self",
        verbose_name=_("Parent category"),
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
    )
    name_uz = models.CharField(_("Name (Uzbek)"), max_length=120)
    name_en = models.CharField(_("Name (English)"), max_length=120, blank=True)
    name_ru = models.CharField(_("Name (Russian)"), max_length=120, blank=True)
    slug = models.SlugField(_("Link name"), max_length=190, unique=True, blank=True,
                            help_text=_("Filled in automatically if left empty."))
    order = models.PositiveIntegerField(_("Order"), default=0)
    is_active = models.BooleanField(_("Visible on site"), default=True)

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["order", "name_uz"]

    def __str__(self):
        if self.parent_id:
            return f"{self.parent} › {self.name_uz}"
        return self.name_uz

    @property
    def name(self) -> str:
        return self.tr("name")

    def clean(self):
        super().clean()
        # Bo'lim o'zining ichiga (yoki avlodiga) joylashtirilmasin
        node, seen = self.parent, set()
        while node is not None:
            if node.pk == self.pk and self.pk is not None:
                raise ValidationError({"parent": _("A category cannot be placed inside itself.")})
            if node.pk in seen:
                break
            seen.add(node.pk)
            node = node.parent

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name_uz)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:category", kwargs={"slug": self.slug})

    def descendant_ids(self) -> list[int]:
        """O'zi va barcha ichki bo'limlarining id lari."""
        ids, frontier = [self.pk], [self.pk]
        while frontier:
            frontier = list(
                Category.objects.filter(parent_id__in=frontier).values_list("pk", flat=True)
            )
            frontier = [pk for pk in frontier if pk not in ids]
            ids.extend(frontier)
        return ids

    def ancestors(self) -> list["Category"]:
        chain, node = [], self.parent
        while node is not None and node not in chain:
            chain.insert(0, node)
            node = node.parent
        return chain


class ProductQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True, category__is_active=True)

    def with_comment_count(self):
        return self.annotate(
            comment_count=models.Count("comments", filter=models.Q(comments__is_visible=True))
        )


class Product(TranslatedMixin, models.Model):
    """Kitob yoki kanselyariya mahsuloti."""

    class Kind(models.TextChoices):
        BOOK = "book", _("Book")
        STATIONERY = "stationery", _("Stationery")

    class Status(models.TextChoices):
        AVAILABLE = "available", _("In stock")
        SOLD = "sold", _("Sold")
        OUT_OF_STOCK = "out_of_stock", _("Out of stock")

    kind = models.CharField(_("Type"), max_length=20, choices=Kind.choices, default=Kind.BOOK)
    category = models.ForeignKey(
        Category, verbose_name=_("Category"), on_delete=models.PROTECT, related_name="products"
    )
    title_uz = models.CharField(_("Title (Uzbek)"), max_length=200)
    title_en = models.CharField(_("Title (English)"), max_length=200, blank=True)
    title_ru = models.CharField(_("Title (Russian)"), max_length=200, blank=True)
    author = models.CharField(_("Author"), max_length=200, blank=True,
                              help_text=_("For books. Leave empty for stationery."))
    description_uz = models.TextField(_("Description (Uzbek)"), blank=True)
    description_en = models.TextField(_("Description (English)"), blank=True)
    description_ru = models.TextField(_("Description (Russian)"), blank=True)
    image = models.ImageField(
        _("Image"),
        upload_to="products/%Y/%m/",
        blank=True,
        validators=[image_extension_validator, validate_image_size],
    )
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    is_published = models.BooleanField(_("Visible on site"), default=True)
    slug = models.SlugField(_("Link name"), max_length=190, unique=True, blank=True,
                            help_text=_("Filled in automatically if left empty."))
    created_at = models.DateTimeField(_("Added"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated"), auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_published", "kind", "-created_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return self.title_uz

    @property
    def title(self) -> str:
        return self.tr("title")

    @property
    def description(self) -> str:
        return self.tr("description")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.title_uz)
        super().save(*args, **kwargs)
        shrink_image(self.image)

    def get_absolute_url(self):
        return reverse("catalog:product", kwargs={"slug": self.slug})


class Comment(models.Model):
    """Foydalanuvchining mahsulotga (asosan kitobga) yozgan izohi."""

    product = models.ForeignKey(
        Product, verbose_name=_("Product"), on_delete=models.CASCADE, related_name="comments"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("User"), on_delete=models.CASCADE, related_name="comments"
    )
    text = models.TextField(_("Comment"), max_length=1000)
    is_visible = models.BooleanField(_("Visible on site"), default=True)
    created_at = models.DateTimeField(_("Written"), auto_now_add=True)

    class Meta:
        verbose_name = _("Comment")
        verbose_name_plural = _("Comments")
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["product", "is_visible", "-created_at"])]

    def __str__(self):
        short = self.text if len(self.text) <= 60 else self.text[:57] + "..."
        return f"{self.user} — {short}"
