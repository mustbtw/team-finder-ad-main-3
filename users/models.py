import random
import uuid
from io import BytesIO
from pathlib import Path

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models


AVATAR_PALETTE = [
    ("#FDE68A", "#7C5800"),  # amber
    ("#FCA5A5", "#7A1E1E"),  # red
    ("#FCD34D", "#7A5200"),  # yellow
    ("#A7F3D0", "#065F46"),  # emerald
    ("#93C5FD", "#1E3A8A"),  # blue
    ("#C4B5FD", "#4C1D95"),  # violet
    ("#F9A8D4", "#831843"),  # pink
    ("#FDBA74", "#7C2D12"),  # orange
    ("#5EEAD4", "#134E4A"),  # teal
    ("#BEF264", "#365314"),  # lime
]


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Email обязателен для создания пользователя")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("name", "Admin")
        extra_fields.setdefault("surname", "Admin")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True")

        return self._create_user(email, password, **extra_fields)


def avatar_upload_path(instance, filename):
    return f"avatars/{uuid.uuid4()}.png"


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email", unique=True)
    name = models.CharField("имя", max_length=124)
    surname = models.CharField("фамилия", max_length=124)
    avatar = models.ImageField("аватар", upload_to=avatar_upload_path)
    # phone is blank by default (registration form doesn't collect it);
    # uniqueness is enforced in ProfileEditForm.clean_phone().
    phone = models.CharField("телефон", max_length=12, blank=True)
    github_url = models.URLField("ссылка на GitHub", blank=True)
    about = models.TextField("о себе", max_length=256, blank=True)

    is_active = models.BooleanField("активный пользователь", default=True)
    is_staff = models.BooleanField("администратор", default=False)

    date_joined = models.DateTimeField("дата регистрации", auto_now_add=True)

    # Skills the user has (displayed on and managed from their profile page).
    skills = models.ManyToManyField(
        "projects.Skill",
        verbose_name="навыки",
        related_name="users",
        blank=True,
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ["id"]
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return f"{self.name} {self.surname} <{self.email}>"

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self):
        return self.name

    def _generate_avatar(self):
        from PIL import Image, ImageDraw, ImageFont

        letter = (self.name or self.email or "?").strip()[:1].upper() or "?"
        bg_color, text_color = random.choice(AVATAR_PALETTE)

        size = 512
        image = Image.new("RGB", (size, size), bg_color)
        draw = ImageDraw.Draw(image)

        font = None
        font_path = (
            Path(__file__).resolve().parent.parent
            / "static" / "fonts"
            / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
        )
        try:
            font = ImageFont.truetype(str(font_path), size=int(size * 0.5))
        except Exception:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), letter, font=font)
        position = (
            (size - (bbox[2] - bbox[0])) / 2 - bbox[0],
            (size - (bbox[3] - bbox[1])) / 2 - bbox[1],
        )
        draw.text(position, letter, fill=text_color, font=font)

        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return ContentFile(buffer.getvalue())

    def save(self, *args, **kwargs):
        if not self.avatar:
            generated = self._generate_avatar()
            self.avatar.save(f"{uuid.uuid4()}.png", generated, save=False)
        super().save(*args, **kwargs)
