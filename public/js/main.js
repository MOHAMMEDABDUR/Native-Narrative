/* Native Narrative - Main Page Interactions (Navbar, Search, AI Planner + Map, Contact) */

(function () {
  const { escapeHtml, sanitizeHtml, showToast, getUser, clearSession, detectBackend, request, generateLocalTour, getDemoStore, saveDemoStore, renderModeBanner } = window.NN;

  let mapInstance = null;
  let mapLayer = null;
  let currentTourId = null;

  function initHeader() {
    const header = document.querySelector(".header");
    const navbar = document.querySelector(".navbar");
    const menuBtn = document.getElementById("menu-btn");
    const navClose = document.getElementById("nav-close");

    menuBtn?.addEventListener("click", () => navbar?.classList.add("active"));
    navClose?.addEventListener("click", () => navbar?.classList.remove("active"));
    navbar?.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => navbar.classList.remove("active"));
    });

    const onScroll = () => {
      if (!header) return;
      header.classList.toggle("active", window.scrollY > 40);
    };
    window.addEventListener("scroll", onScroll);
    onScroll();

    // Update Auth / Role button in navbar
    const authLink = document.getElementById("nav-auth-link");
    const user = getUser();
    if (authLink && user) {
      if (user.role === "admin") {
        authLink.href = "admin.html";
        authLink.textContent = "Admin Panel";
        authLink.className = "nav-role";
      } else if (user.role === "guide") {
        authLink.href = "guide.html";
        authLink.textContent = `Guide: ${user.name}`;
        authLink.className = "nav-role";
      } else {
        authLink.href = "#";
        authLink.textContent = `Logout (${user.name.split(" ")[0]})`;
        authLink.className = "nav-role";
        authLink.addEventListener("click", (e) => {
          e.preventDefault();
          clearSession();
          showToast("Signed out.");
          setTimeout(() => location.reload(), 400);
        });
      }
    }
  }

  function initSearch() {
    const openBtn = document.getElementById("search-btn");
    const closeBtn = document.getElementById("close-search");
    const overlay = document.getElementById("search-overlay");
    const input = document.getElementById("search-box");
    const results = document.getElementById("search-results");
    if (!openBtn || !overlay) return;

    const close = () => overlay.classList.remove("active");
    openBtn.addEventListener("click", () => {
      overlay.classList.add("active");
      setTimeout(() => input?.focus(), 60);
      renderSearch("");
    });
    closeBtn?.addEventListener("click", close);
    overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });

    async function renderSearch(term) {
      const q = term.trim().toLowerCase();
      let list = [];
      const live = await detectBackend();
      if (live) {
        try {
          list = await request(`/api/destinations?q=${encodeURIComponent(q)}`);
        } catch (_) {}
      } else {
        list = getDemoStore().destinations.filter((d) =>
          !q || `${d.name} ${d.city} ${d.state} ${d.category} ${d.tags}`.toLowerCase().includes(q)
        );
      }
      if (!results) return;
      if (!list.length) {
        results.innerHTML = `<div class="search-item"><div><h4>No matching destinations</h4><p>Try searching Hyderabad, Odisha, Hampi, or Hidden Gem.</p></div></div>`;
        return;
      }
      results.innerHTML = list.slice(0, 6).map((d) => `
        <div class="search-item" data-id="${escapeHtml(d.id)}">
          <img src="${escapeHtml(d.image_url)}" alt="${escapeHtml(d.name)}">
          <div>
            <h4>${escapeHtml(d.name)}</h4>
            <p>${escapeHtml(d.city)}, ${escapeHtml(d.state)} · ${escapeHtml(d.category)}${d.is_hidden_gem ? " · Hidden Gem" : ""}</p>
          </div>
        </div>`).join("");
      results.querySelectorAll("[data-id]").forEach((el) => {
        el.addEventListener("click", () => {
          close();
          if (typeof window.openStoryModal === "function") {
            window.openStoryModal(Number(el.dataset.id));
          }
        });
      });
    }

    input?.addEventListener("input", () => renderSearch(input.value));
  }

  function renderMap(waypoints) {
    const mapEl = document.getElementById("tour-map");
    if (!mapEl || !Array.isArray(waypoints) || !waypoints.length) return;

    if (typeof window.L !== "undefined") {
      try {
        if (!mapInstance) {
          mapInstance = window.L.map("tour-map");
          window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "&copy; OpenStreetMap contributors",
            maxZoom: 18,
          }).addTo(mapInstance);
          mapLayer = window.L.layerGroup().addTo(mapInstance);
        } else {
          mapLayer.clearLayers();
        }
        const latLngs = waypoints.map((w) => [Number(w.lat), Number(w.lng)]);
        waypoints.forEach((w, idx) => {
          window.L.marker([Number(w.lat), Number(w.lng)])
            .bindPopup(`<strong>${idx + 1}. ${escapeHtml(w.name)}</strong>`)
            .addTo(mapLayer);
        });
        if (latLngs.length > 1) {
          window.L.polyline(latLngs, { color: "#16a34a", weight: 4 }).addTo(mapLayer);
        }
        mapInstance.fitBounds(window.L.latLngBounds(latLngs).pad(0.3));
        setTimeout(() => mapInstance.invalidateSize(), 120);
        return;
      } catch (_) {}
    }

    // Fallback clean route summary if Leaflet CDN is unavailable offline
    mapEl.innerHTML = `<div style="padding:2rem;height:100%;display:flex;flex-direction:column;justify-content:center;gap:1rem;background:#eef6f1;">
      <strong style="font-size:1.5rem;color:#0f241d;">Planned Route Waypoints</strong>
      ${waypoints.map((w, i) => `<div style="font-size:1.35rem;color:#1e293b;"><span style="display:inline-block;width:2.2rem;height:2.2rem;line-height:2.2rem;text-align:center;border-radius:50%;background:#16a34a;color:#fff;margin-right:0.8rem;font-weight:700;">${i + 1}</span>${escapeHtml(w.name)}</div>`).join("")}
    </div>`;
  }

  function initPlanner() {
    const planBtn = document.getElementById("plan-btn");
    const input = document.getElementById("tour-location");
    const placeholder = document.getElementById("planner-placeholder");
    const outputWrap = document.getElementById("planner-output");
    const resultEl = document.getElementById("tour-result");
    const guideNameEl = document.getElementById("assigned-guide-name");
    const bookBtn = document.getElementById("book-tour-btn");
    const sourceEl = document.getElementById("planner-source");
    if (!planBtn || !input) return;

    document.querySelectorAll("[data-quick-city]").forEach((btn) => {
      btn.addEventListener("click", () => {
        input.value = btn.dataset.quickCity;
        planBtn.click();
      });
    });

    planBtn.addEventListener("click", async () => {
      const loc = input.value.trim();
      if (!loc) {
        showToast("Please enter a city or region first.", true);
        return;
      }

      planBtn.disabled = true;
      planBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Planning...`;

      try {
        const live = await detectBackend();
        let data;
        if (live) {
          if (!getUser()) {
            showToast("Sign in first to save your tour and connect with a local guide.", true);
            setTimeout(() => { location.href = "auth.html"; }, 900);
            return;
          }
          data = await request("/api/generate-tour", {
            method: "POST",
            body: JSON.stringify({ location: loc }),
          });
        } else {
          data = generateLocalTour(loc);
        }

        currentTourId = data.tour_id;
        placeholder.style.display = "none";
        outputWrap.style.display = "grid";
        resultEl.innerHTML = sanitizeHtml(data.html);
        guideNameEl.textContent = data.guideAssigned || "Local Guide";
        if (sourceEl) {
          sourceEl.textContent = data.source === "gemini"
            ? "Powered by Gemini AI"
            : "Native Narrative Storytelling Engine";
        }
        bookBtn.disabled = false;
        bookBtn.innerHTML = `<i class="fas fa-calendar-check"></i> Book Guide`;
        renderMap(data.waypoints || []);
        showToast(`Mini-tour created! Assigned guide: ${data.guideAssigned}`);
      } catch (err) {
        showToast(err.message || "Could not generate tour plan.", true);
      } finally {
        planBtn.disabled = false;
        planBtn.innerHTML = `<i class="fas fa-wand-magic-sparkles"></i> Generate Plan`;
      }
    });

    bookBtn?.addEventListener("click", async () => {
      if (!currentTourId) return;
      try {
        const live = await detectBackend();
        if (live) {
          await request("/api/tour/book", {
            method: "POST",
            body: JSON.stringify({ tour_id: currentTourId }),
          });
        } else {
          const store = getDemoStore();
          const t = store.tours.find((row) => row.id === currentTourId);
          if (t) t.status = "Booked";
          saveDemoStore(store);
        }
        bookBtn.disabled = true;
        bookBtn.innerHTML = `<i class="fas fa-check-circle"></i> Guide Booked`;
        showToast("Tour booked! Your local guide can now see it on their dashboard.");
      } catch (err) {
        showToast(err.message || "Could not book tour.", true);
      }
    });
  }

  function initContactForm() {
    const form = document.getElementById("contact-form");
    if (!form) return;

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        name: form.name.value.trim(),
        email: form.email.value.trim(),
        phone: form.phone.value.trim(),
        subject: form.subject.value.trim(),
        message: form.message.value.trim(),
      };
      if (!payload.name || !payload.email || !payload.message) {
        showToast("Please complete name, email, and message.", true);
        return;
      }

      try {
        const live = await detectBackend();
        if (live) {
          const res = await request("/api/contact", {
            method: "POST",
            body: JSON.stringify(payload),
          });
          showToast(res.message || "Thank you! We will contact you soon.");
        } else {
          const store = getDemoStore();
          store.contacts.unshift(Object.assign({ id: Date.now(), created_at: new Date().toISOString().slice(0, 19).replace("T", " ") }, payload));
          saveDemoStore(store);
          showToast("Message saved in Preview Mode! We will contact you soon.");
        }
        form.reset();
      } catch (err) {
        showToast(err.message || "Failed to send message.", true);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initHeader();
    initSearch();
    initPlanner();
    initContactForm();
    renderModeBanner();
  });
})();
