import re
from urllib.parse import urlparse

from django import forms
from django.contrib.auth import authenticate

from .models import User

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

PHONE_RE = re.compile(r"^(\+7|8)\d{10}$")


def validate_github_url(url: str) -> str:
    """Raise ValidationError if *url* is not a valid github.com link."""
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


# ---------------------------------------------------------------------------
# Forms
# ---------------------------------------------------------------------------


class RegisterForm(forms.ModelForm):
    """Registration form: name, surname, email, password."""

    password = forms.CharField(label="Пароль", widget=forms.PasswordInput, min_length=8)

    class Meta:
        model = User
        fields = ["name", "surname", "email", "password"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже зарегистрирован")
        return email

    def save(self, commit=True):
        user = User(
            email=self.cleaned_data["email"],
            name=self.cleaned_data["name"],
            surname=self.cleaned_data["surname"],
        )
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class EmailLoginForm(forms.Form):
    """Login form: email, password."""

    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")

        if email and password:
            self.user_cache = authenticate(self.request, username=email, password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Неверный имейл или пароль")
            if not self.user_cache.is_active:
                raise forms.ValidationError("Этот аккаунт деактивирован")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class ProfileEditForm(forms.ModelForm):
    """Edit-profile form: avatar, name, surname, about, phone, github_url."""

    class Meta:
        model = User
        fields = ["avatar", "name", "surname", "about", "phone", "github_url"]
        widgets = {
            "avatar": forms.FileInput(attrs={"id": "id_avatar", "class": "hidden-input"}),
            "about": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if not phone:
            return phone

        if not PHONE_RE.match(phone):
            raise forms.ValidationError(
                "Введите номер в формате 8XXXXXXXXXX или +7XXXXXXXXXX"
            )

        # Normalize: 8... → +7...
        if phone.startswith("8"):
            phone = "+7" + phone[1:]

        # Uniqueness check (excluding current user)
        qs = User.objects.filter(phone=phone)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(
                "Пользователь с таким номером телефона уже зарегистрирован"
            )

        return phone

    def clean_github_url(self):
        return validate_github_url(self.cleaned_data.get("github_url", "").strip())
