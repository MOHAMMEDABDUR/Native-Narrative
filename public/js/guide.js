/* Native Narrative - Local Guide Dashboard */

(function () {
  const { escapeHtml, getUser, clearSession, detectBackend, request, getDemoStore, saveDemoStore, showToast } = window.NN;

  function renderTable(tours, guideName) {
    const body = document.getElementById("guide-tours-body");
    const totalEl = document.getElementById("stat-total");
    const bookedEl = document.getElementById("stat-booked");
    const doneEl = document.getElementById("stat-completed");

    const bookedCount = tours.filter((t) => t.status === "Booked" || t.status === "Pending").length;
    const doneCount = tours.filter((t) => t.status === "Completed").length;
    if (totalEl) totalEl.textContent = tours.length;
    if (bookedEl) bookedEl.textContent = bookedCount;
    if (doneEl) doneEl.textContent = doneCount;

    if (!tours.length) {
      body.innerHTML = `<tr><td colspan="5" style="text-align:center;color:#cbd5e1;padding:2rem;">No mini-tours assigned to ${escapeHtml(guideName)} yet.</td></tr>`;
      return;
    }

    body.innerHTML = tours.map((t) => {
      const cls = String(t.status || "Pending").toLowerCase();
      const canComplete = t.status !== "Completed";
      return `
        <tr>
          <td><strong>${escapeHtml(t.location)}</strong></td>
          <td>${escapeHtml(t.user_name || "Traveler")}</td>
          <td><span class="badge ${cls}">${escapeHtml(t.status)}</span></td>
          <td>${escapeHtml(t.created_at || "Recent")}</td>
          <td>
            ${canComplete
              ? `<button class="action-btn emerald" data-complete-id="${escapeHtml(t.id)}">Mark Completed</button>`
              : `<span style="color:#34d399;font-size:0.82rem;">Done</span>`}
          </td>
        </tr>`;
    }).join("");

    body.querySelectorAll("[data-complete-id]").forEach((btn) => {
      btn.addEventListener("click", () => markCompleted(Number(btn.dataset.completeId)));
    });
  }

  let currentGuide = null;

  async function loadTours() {
    const live = await detectBackend();
    if (live) {
      try {
        const tours = await request("/api/guide/tours");
        renderTable(tours, currentGuide.name);
      } catch (err) {
        showToast(err.message || "Could not load assigned tours.", true);
      }
    } else {
      const tours = getDemoStore().tours.filter(
        (t) => String(t.guide_name || "").toLowerCase() === String(currentGuide.name || "").toLowerCase()
      );
      renderTable(tours, currentGuide.name);
    }
  }

  async function markCompleted(tourId) {
    const live = await detectBackend();
    if (live) {
      try {
        await request(`/api/guide/tours/${tourId}/status`, {
          method: "PATCH",
          body: JSON.stringify({ status: "Completed" }),
        });
        showToast("Tour marked Completed!");
        loadTours();
      } catch (err) {
        showToast(err.message, true);
      }
    } else {
      const store = getDemoStore();
      const row = store.tours.find((t) => Number(t.id) === tourId);
      if (row) row.status = "Completed";
      saveDemoStore(store);
      showToast("Tour marked Completed (Preview Mode)!");
      loadTours();
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const live = await detectBackend();
    let user = getUser();

    if (live && (!user || user.role !== "guide")) {
      showToast("Please sign in with a Guide account.", true);
      location.href = "auth.html";
      return;
    }
    if (!user) {
      user = { name: "Zubair", email: "zubair@tour.com", role: "guide" };
    }
    currentGuide = user;

    document.getElementById("guide-welcome").textContent = `Welcome, ${user.name}!`;
    document.getElementById("guide-avatar").textContent = (user.name || "G")[0].toUpperCase();
    document.getElementById("logout-btn")?.addEventListener("click", () => {
      clearSession();
      location.href = "auth.html";
    });

    loadTours();
  });
})();
