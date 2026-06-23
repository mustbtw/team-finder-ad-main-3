import json

from django.test import TestCase
from django.urls import reverse

from users.models import User

from .models import Project, Skill


def make_user(email, **extra):
    defaults = {"name": "Имя", "surname": "Фамилия", "phone": "+70000000000"}
    defaults.update(extra)
    return User.objects.create_user(email=email, password="strongpass123", **defaults)


class ProjectListViewTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner@example.com")
        self.django_skill = Skill.objects.create(name="Django")
        self.react_skill = Skill.objects.create(name="React")

        self.project_django = Project.objects.create(
            name="Backend project", owner=self.owner, status=Project.STATUS_OPEN
        )
        self.project_django.skills.add(self.django_skill)

        self.project_react = Project.objects.create(
            name="Frontend project", owner=self.owner, status=Project.STATUS_OPEN
        )
        self.project_react.skills.add(self.react_skill)

    def test_list_shows_all_projects_sorted_by_date(self):
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(response.status_code, 200)
        projects = list(response.context["projects"])
        self.assertEqual(projects[0], self.project_react)  # created last -> newest first
        self.assertEqual(projects[1], self.project_django)

    def test_filter_by_skill(self):
        response = self.client.get(reverse("projects:list"), {"skill": "Django"})
        projects = list(response.context["projects"])
        self.assertEqual(projects, [self.project_django])
        self.assertEqual(response.context["active_skill"], self.django_skill)

    def test_root_redirects_to_project_list(self):
        response = self.client.get("/")
        self.assertRedirects(response, reverse("projects:list"))


class ProjectCRUDTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner2@example.com")
        self.other = make_user("other2@example.com")

    def test_create_project_requires_login(self):
        response = self.client.get(reverse("projects:create"))
        self.assertEqual(response.status_code, 302)

    def test_create_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "New project",
                "description": "desc",
                "github_url": "",
                "status": Project.STATUS_OPEN,
            },
        )
        self.assertEqual(response.status_code, 302)
        project = Project.objects.get(name="New project")
        self.assertEqual(project.owner, self.owner)

    def test_only_owner_can_edit(self):
        project = Project.objects.create(name="P", owner=self.owner)
        self.client.force_login(self.other)
        response = self.client.get(reverse("projects:edit", args=[project.pk]))
        self.assertEqual(response.status_code, 403)

    def test_owner_can_complete_project(self):
        project = Project.objects.create(name="P", owner=self.owner, status=Project.STATUS_OPEN)
        self.client.force_login(self.owner)
        response = self.client.post(reverse("projects:complete", args=[project.pk]))
        self.assertEqual(response.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.status, Project.STATUS_CLOSED)

    def test_non_owner_cannot_complete_project(self):
        project = Project.objects.create(name="P", owner=self.owner, status=Project.STATUS_OPEN)
        self.client.force_login(self.other)
        response = self.client.post(reverse("projects:complete", args=[project.pk]))
        self.assertEqual(response.status_code, 403)


class ParticipationAndFavoriteTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner3@example.com")
        self.member = make_user("member3@example.com")
        self.project = Project.objects.create(name="P", owner=self.owner)

    def test_toggle_participate_adds_and_removes(self):
        self.client.force_login(self.member)
        url = reverse("projects:toggle-participate", args=[self.project.pk])

        response = self.client.post(url)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["participant"])
        self.assertIn(self.member, self.project.participants.all())

        response = self.client.post(url)
        data = response.json()
        self.assertFalse(data["participant"])
        self.assertNotIn(self.member, self.project.participants.all())

    def test_owner_cannot_participate_in_own_project(self):
        self.client.force_login(self.owner)
        url = reverse("projects:toggle-participate", args=[self.project.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 400)

    def test_toggle_favorite(self):
        self.client.force_login(self.member)
        url = reverse("projects:toggle-favorite", args=[self.project.pk])

        response = self.client.post(url)
        self.assertTrue(response.json()["favorite"])
        self.assertIn(self.member, self.project.favorited_by.all())

        response = self.client.post(url)
        self.assertFalse(response.json()["favorite"])


class SkillEndpointsTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner4@example.com")
        self.other = make_user("other4@example.com")
        self.project = Project.objects.create(name="P", owner=self.owner)
        Skill.objects.create(name="Django")
        Skill.objects.create(name="Docker")
        Skill.objects.create(name="React")

    def test_autocomplete_filters_by_prefix(self):
        response = self.client.get(reverse("projects:skill-autocomplete"), {"q": "Do"})
        names = [item["name"] for item in response.json()]
        self.assertEqual(sorted(names), ["Docker"])

    def test_autocomplete_limits_to_ten(self):
        for i in range(15):
            Skill.objects.create(name=f"Skill{i:02d}")
        response = self.client.get(reverse("projects:skill-autocomplete"), {"q": "Skill"})
        self.assertEqual(len(response.json()), 10)

    def test_owner_can_add_existing_skill(self):
        skill = Skill.objects.get(name="Django")
        self.client.force_login(self.owner)
        url = reverse("projects:skill-add", args=[self.project.pk])
        response = self.client.post(
            url,
            data=json.dumps({"skill_id": skill.id}),
            content_type="application/json",
        )
        data = response.json()
        self.assertEqual(data["skill_id"], skill.id)
        self.assertFalse(data["created"])
        self.assertTrue(data["added"])
        self.assertIn(skill, self.project.skills.all())

    def test_owner_can_add_new_skill_by_name(self):
        self.client.force_login(self.owner)
        url = reverse("projects:skill-add", args=[self.project.pk])
        response = self.client.post(
            url,
            data=json.dumps({"name": "Kubernetes"}),
            content_type="application/json",
        )
        data = response.json()
        self.assertTrue(data["created"])
        self.assertTrue(data["added"])
        self.assertTrue(Skill.objects.filter(name="Kubernetes").exists())

    def test_adding_same_skill_twice_does_not_duplicate(self):
        skill = Skill.objects.get(name="Django")
        self.client.force_login(self.owner)
        url = reverse("projects:skill-add", args=[self.project.pk])
        self.client.post(url, data=json.dumps({"skill_id": skill.id}), content_type="application/json")
        response = self.client.post(url, data=json.dumps({"skill_id": skill.id}), content_type="application/json")
        self.assertFalse(response.json()["added"])
        self.assertEqual(self.project.skills.count(), 1)

    def test_non_owner_cannot_add_skill(self):
        self.client.force_login(self.other)
        url = reverse("projects:skill-add", args=[self.project.pk])
        response = self.client.post(
            url, data=json.dumps({"name": "Go"}), content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)

    def test_owner_can_remove_skill(self):
        skill = Skill.objects.get(name="Django")
        self.project.skills.add(skill)
        self.client.force_login(self.owner)
        url = reverse("projects:skill-remove", args=[self.project.pk, skill.id])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(skill, self.project.skills.all())
        # The skill itself must still exist in the DB for other projects.
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())
