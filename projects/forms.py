from urllib.parse import urlparse

from django import forms

from .models import Project


def _validate_github_url(url: str) -> str:
    """Raise ValidationError if the URL is not a valid github.com link."""
    if not url:
        return url
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            raise forms.ValidationError("Введите корректную ссылку (http/https)")
        netloc = parsed.netloc.lower().lstrip("www.")
        if not (netloc == "github.com" or netloc.endswith(".github.com")):
            raise forms.ValidationError("Ссылка должна вести на GitHub")
    except forms.ValidationError:
        raise
    except Exception:
        raise forms.ValidationError("Введите корректную ссылку")
    return url


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "github_url", "status"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
        }

    def clean_github_url(self):
        return _validate_github_url(self.cleaned_data.get("github_url", "").strip())
