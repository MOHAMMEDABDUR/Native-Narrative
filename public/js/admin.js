/* Native Narrative - Admin Dashboard (Stats, Tours, Destinations CRUD, Users, Inquiries, Analytics, CSV Export) */

(function () {
  const { escapeHtml, getUser, clearSession, detectBackend, request, getDemoStore, saveDemoStore, showToast } = window.NN;

  let cachedDestinations = [];
  let cachedTours = [];

  function initTabs() {
    const titles = {
      overview: "Overview",
      destinations: "Destinations & Stories",
      tours: "Mini-Tours",
      users: "Users & Guides",
      inquiries: "Contact Inquiries",
      analytics: "Analytics",
    };
    const items = document.querySelectorAll(".nav-item[data-tab]");
    const sections = document.querySelectorAll(".tab-section");
    const heading = document.getElementById("admin-page-title");
    items.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        items.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        sections.forEach((s) => s.classList.toggle("active", s.id === "tab-" + target));
        if (heading && titles[target]) heading.textContent = titles[target];
      });
    });
  }

  function renderStats(stats) {
    document.getElementById("st-plans").textContent = stats.totalPlans ?? 0;
    document.getElementById("st-dests").textContent = stats.activePackages ?? 0;
    document.getElementById("st-gems").textContent = `${stats.hiddenGems ?? 0} hidden gems`;
    document.getElementById("st-inquiries").textContent = stats.totalInquiries ?? 0;
    document.getElementById("st-revenue").textContent = stats.revenue ?? "Rs 0";
  }

  function renderTours(tours) {
    cachedTours = tours;
    const html = tours.length
      ? tours.map((t) => `
        <tr>
          <td><strong>${escapeHtml(t.location)}</strong></td>
          <td>${escapeHtml(t.user_name || "Traveler")}</td>
          <td>${escapeHtml(t.guide_name || "—")}</td>
          <td><span class="badge ${escapeHtml(String(t.status || "Pending").toLowerCase())}">${escapeHtml(t.status)}</span></td>
          <td>${escapeHtml(t.created_at || "Recent")}</td>
        </tr>`).join("")
      : `<tr><td colspan="5" style="text-align:center;color:#cbd5e1;padding:1.5rem;">No tours yet.</td></tr>`;
    document.getElementById("recent-tours-body").innerHTML = html;
    document.getElementById("all-tours-body").innerHTML = html;
  }

  function renderDestinations(dests) {
    cachedDestinations = dests;
    const body = document.getElementById("admin-dest-body");
    body.innerHTML = dests.map((d) => `
      <tr>
        <td><strong>${escapeHtml(d.name)}</strong></td>
        <td>${escapeHtml(d.city)}, ${escapeHtml(d.state)}</td>
        <td>${escapeHtml(d.category)}</td>
        <td>${d.is_hidden_gem ? `<span class="badge gem">Hidden Gem</span>` : `<span class="badge">Classic</span>`}</td>
        <td>${Number(d.rating || 4.5).toFixed(1)} ★</td>
        <td>
          <button class="action-btn danger" data-del-id="${escapeHtml(d.id)}">Delete</button>
        </td>
      </tr>`).join("");

    body.querySelectorAll("[data-del-id]").forEach((btn) => {
      btn.addEventListener("click", () => deleteDestination(Number(btn.dataset.delId)));
    });
    renderAnalytics(dests);
  }

  function renderUsers(users) {
    document.getElementById("admin-users-body").innerHTML = users.map((u) => `
      <tr>
        <td><strong>${escapeHtml(u.name)}</strong></td>
        <td>${escapeHtml(u.email)}</td>
        <td><span class="badge assigned">${escapeHtml(u.role)}</span></td>
        <td>${escapeHtml(u.interests || "—")}</td>
      </tr>`).join("");
  }

  function renderContacts(contacts) {
    const body = document.getElementById("admin-contacts-body");
    body.innerHTML = contacts.length
      ? contacts.map((c) => `
        <tr>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td>${escapeHtml(c.email)}</td>
          <td>${escapeHtml(c.subject || "—")}</td>
          <td>${escapeHtml(c.message)}</td>
          <td>${escapeHtml(c.created_at || "Recent")}</td>
        </tr>`).join("")
      : `<tr><td colspan="5" style="text-align:center;color:#cbd5e1;padding:1.5rem;">No contact inquiries submitted yet.</td></tr>`;
  }

  function renderAnalytics(dests) {
    const counts = {};
    dests.forEach((d) => {
      const k = String(d.category || "other").toLowerCase();
      counts[k] = (counts[k] || 0) + 1;
    });
    const max = Math.max(1, ...Object.values(counts));
    document.getElementById("analytics-bars").innerHTML = Object.entries(counts)
      .sort((a, b) => b[1] - a[1])
      .map(([cat, count]) => `
        <div class="bar-row">
          <span style="text-transform:capitalize;">${escapeHtml(cat)}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.round((count / max) * 100)}%"></div></div>
          <strong>${count}</strong>
        </div>`).join("");
  }

  async function loadAll() {
    const live = await detectBackend();
    if (live) {
      try {
        const [stats, tours, dests, users, contacts] = await Promise.all([
          request("/api/admin/stats"),
          request("/api/admin/recent-tours"),
          request("/api/destinations"),
          request("/api/admin/users"),
          request("/api/admin/contacts"),
        ]);
        renderStats(stats);
        renderTours(tours);
        renderDestinations(dests);
        renderUsers(users);
        renderContacts(contacts);
      } catch (err) {
        showToast(err.message || "Admin data load failed.", true);
      }
    } else {
      const store = getDemoStore();
      const booked = store.tours.filter((t) => t.status === "Booked" || t.status === "Completed").length;
      renderStats({
        totalPlans: store.tours.length,
        activePackages: store.destinations.length,
        hiddenGems: store.destinations.filter((d) => d.is_hidden_gem).length,
        totalInquiries: store.contacts.length,
        revenue: `Rs ${(booked * 1499).toLocaleString()}`,
      });
      renderTours(store.tours);
      renderDestinations(store.destinations);
      renderUsers(store.users);
      renderContacts(store.contacts);
    }
  }

  async function deleteDestination(id) {
    const live = await detectBackend();
    if (live) {
      try {
        await request(`/api/admin/destinations/${id}`, { method: "DELETE" });
        showToast("Destination deleted.");
        loadAll();
      } catch (err) {
        showToast(err.message, true);
      }
    } else {
      const store = getDemoStore();
      store.destinations = store.destinations.filter((d) => Number(d.id) !== id);
      saveDemoStore(store);
      showToast("Destination deleted (Preview Mode).");
      loadAll();
    }
  }

  function initCreateDestination() {
    const form = document.getElementById("add-dest-form");
    form?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        name: form.dname.value.trim(),
        city: form.dcity.value.trim(),
        state: form.dstate.value.trim(),
        category: form.dcategory.value,
        budget_level: form.dbudget.value,
        is_hidden_gem: form.dgem.checked,
        description: form.ddesc.value.trim(),
        cultural_story: form.dstory.value.trim(),
        image_url: "images/img-5.jpg",
      };
      if (!payload.name || !payload.city || !payload.state || !payload.description || !payload.cultural_story) {
        showToast("Please complete all required destination fields.", true);
        return;
      }

      const live = await detectBackend();
      if (live) {
        try {
          await request("/api/admin/destinations", { method: "POST", body: JSON.stringify(payload) });
          form.reset();
          showToast("New destination & narrative added!");
          loadAll();
        } catch (err) {
          showToast(err.message, true);
        }
      } else {
        const store = getDemoStore();
        store.destinations.unshift(Object.assign({ id: Date.now(), rating: 4.8, min_budget: 1200, max_budget: 4500, best_season: "winter", duration_hours: 3, tags: `${payload.city} ${payload.state} ${payload.category}` }, payload));
        saveDemoStore(store);
        form.reset();
        showToast("Destination added (Preview Mode)!");
        loadAll();
      }
    });
  }

  function initExport() {
    document.getElementById("export-csv-btn")?.addEventListener("click", async () => {
      const csvRows = [["ID", "Location", "Traveler", "Guide", "Status", "Created At"]];
      cachedTours.forEach((t) => {
        const safe = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
        csvRows.push([safe(t.id), safe(t.location), safe(t.user_name), safe(t.guide_name), safe(t.status), safe(t.created_at)]);
      });
      const blob = new Blob([csvRows.map((r) => r.join(",")).join("\n")], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "native-narrative-tours.csv";
      a.click();
      URL.revokeObjectURL(url);
      showToast("Exported tours CSV.");
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const live = await detectBackend();
    const user = getUser();
    if (live && (!user || user.role !== "admin")) {
      showToast("Please sign in with an Admin account.", true);
      location.href = "auth.html";
      return;
    }
    initTabs();
    initCreateDestination();
    initExport();
    document.getElementById("logout-btn")?.addEventListener("click", () => {
      clearSession();
      location.href = "auth.html";
    });
    loadAll();
  });
})();
