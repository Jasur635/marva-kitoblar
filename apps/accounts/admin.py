from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.db.models import Count
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from .forms import AdminUserChangeForm, AdminUserCreationForm
from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    form = AdminUserChangeForm
    add_form = AdminUserCreationForm

    list_display = ("username", "is_active", "is_staff", "comment_count", "date_joined", "last_login")
    list_filter = ("is_active", "is_staff", "is_superuser", "date_joined")
    search_fields = ("username",)
    ordering = ("-date_joined",)
    actions = ["block_users", "unblock_users"]

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (_("Status"), {"fields": ("is_active", "is_staff", "is_superuser")}),
        (_("Admin permissions"), {"classes": ("collapse",), "fields": ("groups", "user_permissions")}),
        (_("Dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "password1", "password2")}),
    )
    readonly_fields = ("last_login", "date_joined")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_comment_count=Count("comments"))

    @admin.display(description=_("Comments"), ordering="_comment_count")
    def comment_count(self, obj):
        return obj._comment_count

    @admin.action(description=_("Block selected users"))
    def block_users(self, request, queryset):
        updated = queryset.exclude(pk=request.user.pk).exclude(is_superuser=True).update(is_active=False)
        self.message_user(request, ngettext(
            "%(count)d user blocked.", "%(count)d users blocked.", updated
        ) % {"count": updated}, messages.SUCCESS)

    @admin.action(description=_("Unblock selected users"))
    def unblock_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, ngettext(
            "%(count)d user unblocked.", "%(count)d users unblocked.", updated
        ) % {"count": updated}, messages.SUCCESS)
