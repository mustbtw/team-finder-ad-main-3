from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project, Skill
from users.models import User

DEMO_USERS = [
    {
        "email": "anna@example.com",
        "name": "Анна",
        "surname": "Кузнецова",
        "phone": "+79991112233",
        "about": "Фронтенд-разработчик, люблю React и хорошие дизайн-системы.",
        "github_url": "https://github.com/anna-example",
        "skills": ["React", "TypeScript", "Figma"],
    },
    {
        "email": "ivan@example.com",
        "name": "Иван",
        "surname": "Петров",
        "phone": "+79992223344",
        "about": "Бэкенд на Django/PostgreSQL, интересуюсь архитектурой систем.",
        "github_url": "https://github.com/ivan-example",
        "skills": ["Django", "PostgreSQL", "Python"],
    },
    {
        "email": "maria@example.com",
        "name": "Мария",
        "surname": "Сидорова",
        "phone": "+79993334455",
        "about": "UX/UI-дизайнер, собираю команду для пет-проекта.",
        "github_url": "https://github.com/maria-example",
        "skills": ["Figma", "Mobile"],
    },
]

DEMO_PROJECTS = [
    {
        "owner_email": "anna@example.com",
        "name": "TeamFinder UI Kit",
        "description": "Библиотека переиспользуемых React-компонентов для TeamFinder.",
        "github_url": "https://github.com/anna-example/teamfinder-ui",
        "status": Project.STATUS_OPEN,
        "skills": ["React", "TypeScript", "Figma"],
    },
    {
        "owner_email": "ivan@example.com",
        "name": "TeamFinder API",
        "description": "Доработка REST API: пагинация, фильтрация и тесты.",
        "github_url": "https://github.com/ivan-example/teamfinder-api",
        "status": Project.STATUS_OPEN,
        "skills": ["Django", "PostgreSQL", "Python"],
    },
    {
        "owner_email": "maria@example.com",
        "name": "Дизайн-система для мобильного приложения",
        "description": "Нужны разработчики, готовые воплотить макеты Figma в коде.",
        "github_url": "",
        "status": Project.STATUS_CLOSED,
        "skills": ["Figma", "Mobile"],
    },
]


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей и проекты для ручного тестирования."

    @transaction.atomic
    def handle(self, *args, **options):
        users_by_email = {}

        # Create skills first so we can assign to users and projects
        all_skill_names = {
            s for u in DEMO_USERS for s in u["skills"]
        } | {
            s for p in DEMO_PROJECTS for s in p["skills"]
        }
        skills_map = {}
        for name in all_skill_names:
            skill, _ = Skill.objects.get_or_create(name=name)
            skills_map[name] = skill

        # Create users
        for data in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=data["email"],
                defaults={
                    "name": data["name"],
                    "surname": data["surname"],
                    "phone": data["phone"],
                    "about": data["about"],
                    "github_url": data["github_url"],
                },
            )
            if created:
                user.set_password("password123")
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Создан пользователь {user.email}"))
            else:
                self.stdout.write(f"Пользователь {user.email} уже существует, пропускаю")

            for skill_name in data["skills"]:
                user.skills.add(skills_map[skill_name])

            users_by_email[user.email] = user

        # Create projects
        for data in DEMO_PROJECTS:
            owner = users_by_email[data["owner_email"]]
            project, created = Project.objects.get_or_create(
                name=data["name"],
                owner=owner,
                defaults={
                    "description": data["description"],
                    "github_url": data["github_url"],
                    "status": data["status"],
                },
            )
            if created:
                for skill_name in data["skills"]:
                    project.skills.add(skills_map[skill_name])
                # Owner is also a participant (as per spec)
                project.participants.add(owner)
                self.stdout.write(
                    self.style.SUCCESS(f"Создан проект «{project.name}» (автор: {owner.email})")
                )
            else:
                self.stdout.write(f"Проект «{project.name}» уже существует, пропускаю")

        # Cross-participation: other users join each project as participants / favorites
        all_users = list(users_by_email.values())
        for project in Project.objects.all():
            for user in all_users:
                if user.id == project.owner_id:
                    continue
                project.participants.add(user)
                project.favorited_by.add(user)

        self.stdout.write(
            self.style.SUCCESS(
                "\nДемо-данные готовы.\n"
                "Пароль у всех демо-пользователей: password123\n"
                "  anna@example.com — навыки: React, TypeScript, Figma\n"
                "  ivan@example.com — навыки: Django, PostgreSQL, Python\n"
                "  maria@example.com — навыки: Figma, Mobile"
            )
        )
