import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import (
    HttpResponseBadRequest,
    HttpResponseNotAllowed,
    JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProjectForm
from .models import Project, Skill


def _parse_json_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}


def project_list(request):
    projects = Project.objects.select_related("owner").order_by("-created_at")

    active_skill = None
    skill_name = request.GET.get("skill")
    if skill_name:
        active_skill = Skill.objects.filter(name=skill_name).first()
        if active_skill:
            projects = projects.filter(skills=active_skill).distinct()
        else:
            projects = projects.none()

    all_skills = Skill.objects.all().order_by("name")

    context = {
        "projects": projects,
        "all_skills": all_skills,
        "active_skill": active_skill,
    }
    return render(request, "projects/project_list.html", context)


def project_detail(request, pk):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related(
            "participants", "skills"
        ),
        pk=pk,
    )
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            # Spec: "текущий пользователь проставляется в автора и в участники проекта"
            project.participants.add(request.user)
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectForm()

    return render(request, "projects/create-project.html", {"form": form, "is_edit": False})


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        raise PermissionDenied("Редактировать проект может только его автор")

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectForm(instance=project)

    return render(request, "projects/create-project.html", {"form": form, "is_edit": True, "project": project})


@login_required
def project_complete(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        return JsonResponse({"status": "error", "detail": "Forbidden"}, status=403)

    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok"})


@login_required
def project_toggle_participate(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)
    if project.owner_id == request.user.id:
        return JsonResponse(
            {"status": "error", "detail": "Автор проекта не может стать его участником"},
            status=400,
        )

    if project.participants.filter(pk=request.user.id).exists():
        project.participants.remove(request.user)
        is_participant = False
    else:
        project.participants.add(request.user)
        is_participant = True

    return JsonResponse({"status": "ok", "participant": is_participant})


@login_required
def project_toggle_favorite(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)

    if project.favorited_by.filter(pk=request.user.id).exists():
        project.favorited_by.remove(request.user)
        is_favorite = False
    else:
        project.favorited_by.add(request.user)
        is_favorite = True

    return JsonResponse({"status": "ok", "favorite": is_favorite})


@login_required
def favorite_projects(request):
    projects = request.user.favorite_projects.select_related("owner").order_by("-created_at")
    return render(request, "projects/favorite_projects.html", {"projects": projects})


def skill_autocomplete(request):
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.all()
    if query:
        skills = skills.filter(name__istartswith=query)
    skills = skills.order_by("name")[:10]
    data = list(skills.values("id", "name"))
    return JsonResponse(data, safe=False)


@login_required
def skill_add(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        return JsonResponse({"status": "error", "detail": "Forbidden"}, status=403)

    payload = _parse_json_body(request)
    skill_id = payload.get("skill_id")
    name = (payload.get("name") or "").strip()

    created = False
    if skill_id:
        skill = get_object_or_404(Skill, pk=skill_id)
    elif name:
        skill, created = Skill.objects.get_or_create(name=name)
    else:
        return HttpResponseBadRequest("Передайте skill_id или name")

    added = False
    if not project.skills.filter(pk=skill.pk).exists():
        project.skills.add(skill)
        added = True

    return JsonResponse(
        {
            "skill_id": skill.id,
            "name": skill.name,
            "created": created,
            "added": added,
        }
    )


@login_required
def skill_remove(request, pk, skill_id):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        return JsonResponse({"status": "error", "detail": "Forbidden"}, status=403)

    skill = get_object_or_404(Skill, pk=skill_id)
    if not project.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"status": "error", "detail": "Навык не добавлен в проект"}, status=404)

    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
