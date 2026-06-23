// Skills UI: works for both project-details and user-details pages.
// The container element carries either data-project-id or data-user-id,
// which determines which backend endpoints are called.
(function () {
  document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("skills-container");
    if (!container) return;

    const projectId = container.dataset.projectId || null;
    const userId    = container.dataset.userId    || null;

    if (!projectId && !userId) return;

    // Resolve URLs based on context
    const autocompleteUrl = projectId
      ? `/projects/skills/?q=`
      : `/users/skills/?q=`;

    const addUrl = projectId
      ? `/projects/${projectId}/skills/add/`
      : `/users/${userId}/skills/add/`;

    const removeUrl = (skillId) => projectId
      ? `/projects/${projectId}/skills/${skillId}/remove/`
      : `/users/${userId}/skills/${skillId}/remove/`;

    const addBtn       = document.getElementById("add-skill-btn");
    const inputWrapper = document.getElementById("skill-input-wrapper");
    const input        = document.getElementById("skill-input");
    const suggestions  = document.getElementById("skill-suggestions");

    if (!addBtn || !inputWrapper || !input || !suggestions) return;

    // Show input field
    addBtn.addEventListener("click", () => {
      addBtn.classList.add("hidden");
      inputWrapper.classList.remove("hidden");
      input.value = "";
      suggestions.innerHTML = "";
      suggestions.classList.add("hidden");
      input.focus();
    });

    // Autocomplete
    let debounceTimer = null;
    input.addEventListener("input", () => {
      const q = input.value.trim();
      clearTimeout(debounceTimer);
      if (!q) {
        suggestions.classList.add("hidden");
        suggestions.innerHTML = "";
        return;
      }
      debounceTimer = setTimeout(async () => {
        const res = await fetch(`${autocompleteUrl}${encodeURIComponent(q)}`);
        if (!res.ok) return;
        const data = await res.json();

        suggestions.innerHTML = "";
        data.forEach((s) => {
          const li = document.createElement("li");
          li.textContent = s.name;
          li.dataset.id = s.id;
          li.className = "suggestion-item";
          suggestions.appendChild(li);
        });

        const exact = data.some(
          (s) => s.name.toLowerCase() === q.toLowerCase()
        );
        if (!exact) {
          const liNew = document.createElement("li");
          liNew.textContent = `Создать «${q}»`;
          liNew.dataset.name = q;
          liNew.className = "create-new";
          suggestions.appendChild(liNew);
        }

        suggestions.classList.remove("hidden");
      }, 200);
    });

    // Pick from suggestions
    suggestions.addEventListener("mousedown", async (e) => {
      const li = e.target.closest("li");
      if (!li) return;
      if (li.classList.contains("create-new")) {
        await addSkillByName(li.dataset.name);
      } else if (li.dataset.id) {
        await addSkillById(li.dataset.id);
      }
      hideInput();
    });

    // Keyboard navigation
    input.addEventListener("keydown", async (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        const q = input.value.trim();
        if (!q) return;
        const first = suggestions.querySelector("li");
        if (first && first.dataset.id) {
          await addSkillById(first.dataset.id);
        } else {
          await addSkillByName(q);
        }
        hideInput();
      }
      if (e.key === "Escape") hideInput();
    });

    input.addEventListener("blur", () => setTimeout(hideInput, 120));

    // Remove skill chip
    container.addEventListener("click", async (e) => {
      if (e.target.classList.contains("remove-skill-btn")) {
        const chip = e.target.closest(".skill-chip");
        const skillId = chip.dataset.id;
        const res = await fetch(removeUrl(skillId), {
          method: "POST",
          headers: { "X-CSRFToken": getCookie("csrftoken") },
        });
        if (res.ok) chip.remove();
      }
    });

    // --- helpers ---

    function hideInput() {
      inputWrapper.classList.add("hidden");
      suggestions.classList.add("hidden");
      addBtn.classList.remove("hidden");
    }

    async function addSkillById(skillId) {
      const res = await fetch(addUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCookie("csrftoken"),
        },
        body: JSON.stringify({ skill_id: skillId }),
      });
      if (res.ok) {
        const skill = await res.json();
        appendChip(skill.skill_id, skill.name);
      }
    }

    async function addSkillByName(name) {
      const res = await fetch(addUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCookie("csrftoken"),
        },
        body: JSON.stringify({ name }),
      });
      if (res.ok) {
        const skill = await res.json();
        appendChip(skill.skill_id, skill.name);
      }
    }

    function appendChip(id, name) {
      if (container.querySelector(`.skill-chip[data-id="${id}"]`)) return;
      const chip = document.createElement("span");
      chip.className = "skill-chip";
      chip.dataset.id = id;
      chip.innerHTML = `${name} <button type="button" class="remove-skill-btn" aria-label="Удалить" title="Удалить">×</button>`;
      container.insertBefore(chip, addBtn);
      const empty = container.querySelector(".skill-empty");
      if (empty) empty.remove();
    }

    function getCookie(name) {
      let value = null;
      if (document.cookie) {
        for (const cookie of document.cookie.split(";")) {
          const c = cookie.trim();
          if (c.startsWith(name + "=")) {
            value = decodeURIComponent(c.slice(name.length + 1));
            break;
          }
        }
      }
      return value;
    }
  });
})();
