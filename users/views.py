import json

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.http import HttpResponseBadRequest, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from projects.models import Skill

from .forms import EmailLoginForm, ProfileEditForm, RegisterForm
from .models import User


def _parse_json_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def register(request):
    if request.user.is_authenticated:
        return redirect("projects:list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("projects:list")
    else:
        form = RegisterForm()

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("projects:list")

    if request.method == "POST":
        form = EmailLoginForm(request=request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("projects:list")
    else:
        form = EmailLoginForm(request=request)

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    """Handles GET /users/logout/ — logs out and redirects to the main page."""
    logout(request)
    return redirect("projects:list")


# ---------------------------------------------------------------------------
# User pages
# ---------------------------------------------------------------------------

def user_list(request):
    participants = User.objects.all().order_by("id")
    return render(request, "users/participants.html", {"participants": participants})


def user_detail(request, pk):
    profile_user = get_object_or_404(User, pk=pk)
    return render(request, "users/user-details.html", {"user": profile_user})


@login_required
def edit_profile(request):
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("users:detail", pk=request.user.pk)
    else:
        form = ProfileEditForm(instance=request.user)

    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            return redirect("users:detail", pk=request.user.pk)
    else:
        form = PasswordChangeForm(user=request.user)

    return render(request, "users/change_password.html", {"form": form})


# ---------------------------------------------------------------------------
# User skill endpoints (profile page AJAX)
# ---------------------------------------------------------------------------

def user_skill_autocomplete(request):
    """GET /users/skills/?q=<prefix> — returns up to 10 matching skills."""
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.all()
    if query:
        skills = skills.filter(name__istartswith=query)
    skills = skills.order_by("name")[:10]
    return JsonResponse(list(skills.values("id", "name")), safe=False)


@login_required
def user_skill_add(request, pk):
    """POST /users/<pk>/skills/add/ — add a skill to the user's profile."""
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    profile_user = get_object_or_404(User, pk=pk)
    if profile_user.pk != request.user.pk:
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
    if not profile_user.skills.filter(pk=skill.pk).exists():
        profile_user.skills.add(skill)
        added = True

    return JsonResponse({
        "skill_id": skill.id,
        "name": skill.name,
        "created": created,
        "added": added,
    })


@login_required
def user_skill_remove(request, pk, skill_id):
    """POST /users/<pk>/skills/<skill_id>/remove/ — remove a skill from the user's profile."""
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    profile_user = get_object_or_404(User, pk=pk)
    if profile_user.pk != request.user.pk:
        return JsonResponse({"status": "error", "detail": "Forbidden"}, status=403)

    skill = get_object_or_404(Skill, pk=skill_id)
    if not profile_user.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"status": "error", "detail": "Навык не найден в профиле"}, status=404)

    profile_user.skills.remove(skill)
    # Skill itself stays in the DB for other users / projects.
    return JsonResponse({"status": "ok"})
