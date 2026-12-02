from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

username_validator = RegexValidator(
    regex=r"^[A-Za-z0-9_]{3,20}$",
    message=_("Username must be 3–20 characters: Latin letters, digits and underscore (_)."),
)


class MarvaUserManager(UserManager):
    def get_by_natural_key(self, username):
        # Kirishda katta-kichik harf farqlanmaydi: "Ali" == "ali"
        return self.get(**{f"{self.model.USERNAME_FIELD}__iexact": username})


class User(AbstractUser):
    """Sayt foydalanuvchisi: faqat username va parol. Telefon va email talab qilinmaydi."""

    username = models.CharField(
        _("Username"),
        max_length=20,
        unique=True,
        validators=[username_validator],
        help_text=_("3–20 characters: Latin letters, digits and underscore (_)."),
        error_messages={"unique": _("This username is already taken. Please choose another one.")},
    )

    objects = MarvaUserManager()

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        constraints = [
            models.UniqueConstraint(
                Lower("username"),
                name="accounts_user_username_ci_unique",
                violation_error_message=_("This username is already taken. Please choose another one."),
            ),
        ]

    def __str__(self):
        return self.username
