from django.conf import settings
from django.db import models


class Skill(models.Model):
    """A skill/technology a project might require.

    Shared across all projects - looked up via the autocomplete endpoint and
    created on the fly the first time someone types a new skill name.
    """

    name = models.CharField("название", max_length=124, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "навык"
        verbose_name_plural = "навыки"
        indexes = [
            # Speeds up the `?q=` autocomplete (name__istartswith) and the
            # `?skill=<name>` filter on the project list page.
            models.Index(fields=["name"], name="skill_name_idx"),
        ]

    def __str__(self):
        return self.name


class Project(models.Model):
    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_CLOSED, "Closed"),
    ]

    name = models.CharField("название", max_length=200)
    description = models.TextField("описание", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="автор",
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    created_at = models.DateTimeField("дата создания", auto_now_add=True)
    github_url = models.URLField("ссылка на GitHub", blank=True)
    status = models.CharField(
        "статус",
        max_length=6,
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="участники",
        related_name="participated_projects",
        blank=True,
    )
    skills = models.ManyToManyField(
        Skill,
        verbose_name="необходимые навыки",
        related_name="projects",
        blank=True,
    )
    # Bonus feature wired up by the provided front-end (favorite_projects.html
    # / project-fav-toggle.js): lets a user bookmark projects they're
    # interested in without becoming a participant.
    favorited_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="в избранном у",
        related_name="favorite_projects",
        blank=True,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "проект"
        verbose_name_plural = "проекты"
        indexes = [
            # The project list is always sorted by created_at, and frequently
            # narrowed down by status (open/closed) - index both.
            models.Index(fields=["-created_at"], name="project_created_idx"),
            models.Index(fields=["status"], name="project_status_idx"),
        ]

    def __str__(self):
        return self.name
