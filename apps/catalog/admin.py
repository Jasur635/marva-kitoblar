from django.contrib import admin, messages
from django.db.models import Count, Q
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from .models import Category, Comment, Product


def thumbnail(image, size=48):
    if not image:
        return "—"
    return format_html(
        '<img src="{}" alt="" style="width:{}px;height:{}px;object-fit:cover;'
        'border-radius:{}px {}px 3px 3px;border:1px solid #D9C6A3">',
        image.url, size, int(size * 1.33), size, size,
    )


class ChildCategoryInline(admin.TabularInline):
    model = Category
    fk_name = "parent"
    fields = ("name_uz", "name_en", "name_ru", "order", "is_active")
    extra = 0
    verbose_name = _("Subcategory")
    verbose_name_plural = _("Subcategories")
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("__str__", "name_en", "name_ru", "product_count", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("is_active", ("parent", admin.RelatedOnlyFieldListFilter))
    search_fields = ("name_uz", "name_en", "name_ru")
    autocomplete_fields = ("parent",)
    inlines = [ChildCategoryInline]
    fieldsets = (
        (None, {"fields": ("parent", "order", "is_active")}),
        (_("Name"), {"fields": ("name_uz", "name_en", "name_ru")}),
        (_("Advanced"), {"classes": ("collapse",), "fields": ("slug",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("parent").annotate(_product_count=Count("products"))

    @admin.display(description=_("Products"), ordering="_product_count")
    def product_count(self, obj):
        return obj._product_count


class CommentInline(admin.TabularInline):
    model = Comment
    fields = ("user", "text", "is_visible", "created_at")
    readonly_fields = ("user", "text", "created_at")
    extra = 0
    can_delete = True
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "cover", "title_uz", "author", "kind", "category", "status", "is_published",
        "comment_count", "created_at",
    )
    list_display_links = ("cover", "title_uz")
    list_editable = ("status", "is_published")
    list_filter = ("kind", "status", "is_published", ("category", admin.RelatedOnlyFieldListFilter), "created_at")
    search_fields = ("title_uz", "title_en", "title_ru", "author", "slug")
    autocomplete_fields = ("category",)
    readonly_fields = ("cover_preview", "created_at", "updated_at")
    list_per_page = 30
    date_hierarchy = "created_at"
    inlines = [CommentInline]
    actions = ["mark_available", "mark_sold", "mark_out_of_stock", "publish", "unpublish"]
    fieldsets = (
        (None, {"fields": ("kind", "category", "status", "is_published")}),
        (_("Uzbek"), {"fields": ("title_uz", "author", "description_uz")}),
        (_("English"), {"classes": ("collapse",), "fields": ("title_en", "description_en")}),
        (_("Russian"), {"classes": ("collapse",), "fields": ("title_ru", "description_ru")}),
        (_("Image"), {"fields": ("image", "cover_preview")}),
        (_("Advanced"), {"classes": ("collapse",), "fields": ("slug", "created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("category", "category__parent").annotate(
            _comment_count=Count("comments", filter=Q(comments__is_visible=True))
        )

    @admin.display(description=_("Image"))
    def cover(self, obj):
        return thumbnail(obj.image)

    @admin.display(description=_("Preview"))
    def cover_preview(self, obj):
        return thumbnail(obj.image, size=180) if obj and obj.image else _("No image uploaded yet.")

    @admin.display(description=_("Comments"), ordering="_comment_count")
    def comment_count(self, obj):
        return obj._comment_count

    def _set_status(self, request, queryset, status):
        updated = queryset.update(status=status)
        self.message_user(request, ngettext(
            "%(count)d product updated.", "%(count)d products updated.", updated
        ) % {"count": updated}, messages.SUCCESS)

    @admin.action(description=_("Mark as in stock"))
    def mark_available(self, request, queryset):
        self._set_status(request, queryset, Product.Status.AVAILABLE)

    @admin.action(description=_("Mark as sold"))
    def mark_sold(self, request, queryset):
        self._set_status(request, queryset, Product.Status.SOLD)

    @admin.action(description=_("Mark as out of stock"))
    def mark_out_of_stock(self, request, queryset):
        self._set_status(request, queryset, Product.Status.OUT_OF_STOCK)

    @admin.action(description=_("Show on site"))
    def publish(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description=_("Hide from site"))
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("short_text", "product", "user", "created_at", "is_visible")
    list_editable = ("is_visible",)
    list_filter = ("is_visible", "created_at")
    search_fields = ("text", "user__username", "product__title_uz")
    autocomplete_fields = ("product", "user")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    actions = ["hide", "show"]
    list_select_related = ("product", "user")

    @admin.display(description=_("Comment"))
    def short_text(self, obj):
        return obj.text if len(obj.text) <= 80 else obj.text[:77] + "..."

    @admin.action(description=_("Hide selected comments"))
    def hide(self, request, queryset):
        queryset.update(is_visible=False)

    @admin.action(description=_("Show selected comments"))
    def show(self, request, queryset):
        queryset.update(is_visible=True)
