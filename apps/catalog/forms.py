from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Comment


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        labels = {"text": _("Your comment")}
        widgets = {
            "text": forms.Textarea(attrs={
                "rows": 4,
                "maxlength": 1000,
                "placeholder": _("Share your opinion about this book..."),
            })
        }

    def clean_text(self):
        text = (self.cleaned_data.get("text") or "").strip()
        if len(text) < 2:
            raise forms.ValidationError(_("The comment is too short."))
        return text
