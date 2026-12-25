/* Native Narrative - Hybrid ML Recommender UI & Cultural Storytelling Modal */

(function () {
  const { escapeHtml, showToast, getUser, detectBackend, request, recommendLocal, getDemoStore, saveDemoStore } = window.NN;

  const state = {
    interests: new Set(["heritage", "culture"]),
    gps: null,
    activeDestId: null,
    rating: 5,
    lastResults: [],
  };

  function initChips() {
    document.querySelectorAll("#interest-chips .chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const val = chip.dataset.interest;
        if (state.interests.has(val)) {
          state.interests.delete(val);
          chip.classList.remove("active");
        } else {
          state.interests.add(val);
          chip.classList.add("active");
        }
      });
    });
  }

  function initGps() {
    const gpsBtn = document.getElementById("gps-btn");
    const gpsStatus = document.getElementById("gps-status");
    if (!gpsBtn) return;

    gpsBtn.addEventListener("click", () => {
      if (!navigator.geolocation) {
        showToast("Geolocation is not supported in this browser.", true);
        return;
      }
      gpsStatus.textContent = "Detecting coordinates...";
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          state.gps = {
            latitude: Math.round(pos.coords.latitude * 10000) / 10000,
            longitude: Math.round(pos.coords.longitude * 10000) / 10000,
          };
          gpsStatus.textContent = `GPS active (${state.gps.latitude}, ${state.gps.longitude})`;
          showToast("Location detected! Rankings will prioritize nearby gems.");
        },
        () => {
          gpsStatus.textContent = "GPS declined — enter city/state manually.";
          showToast("Could not read GPS location. Using manual input.", true);
        }
      );
    });
  }

  function renderCards(items) {
    const grid = document.getElementById("rec-results");
    if (!grid) return;
    state.lastResults = items || [];

    if (!items || !items.length) {
      grid.innerHTML = `<div class="planner-placeholder" style="grid-column:1/-1;">No destinations matched your filters. Try clearing location or selecting more interests.</div>`;
      return;
    }

    grid.innerHTML = items.map((d) => {
      const gemBadge = d.is_hidden_gem
        ? `<span class="pill-gem"><i class="fas fa-gem"></i> Hidden Gem</span>`
        : `<span class="pill-popular"><i class="fas fa-fire"></i> Classic Icon</span>`;
      const scoreBadge = d.match_score != null
        ? `<span class="pill-score">${escapeHtml(d.match_score)}% Match</span>`
        : "";
      const reasons = (d.reason_tags || []).map((r) => `<span class="reason-tag">${escapeHtml(r)}</span>`).join("");
      const metrics = [
        d.cosine_similarity != null ? `Cosine: ${d.cosine_similarity}` : null,
        d.distance_km != null ? `${d.distance_km} km away` : null,
        `Rating: ${Number(d.rating || 4.7).toFixed(1)} ★`,
      ].filter(Boolean).join(" · ");

      return `
        <article class="dest-card">
          <div class="dest-img-wrap">
            <img src="${escapeHtml(d.image_url)}" alt="${escapeHtml(d.name)}" loading="lazy">
            <div class="badge-row">${gemBadge}${scoreBadge}</div>
          </div>
          <div class="dest-body">
            <div class="dest-meta">
              <span>${escapeHtml(d.city)}, ${escapeHtml(d.state)}</span>
              <span>${escapeHtml(String(d.category).toUpperCase())}</span>
            </div>
            <h3>${escapeHtml(d.name)}</h3>
            <p class="dest-story-preview">${escapeHtml(d.description)}</p>
            <div class="dest-metrics">${escapeHtml(metrics)}</div>
            <div class="reason-tags">${reasons}</div>
            <div class="dest-foot">
              <span class="dest-price">Rs ${Number(d.min_budget || 1000).toLocaleString()} – ${Number(d.max_budget || 5000).toLocaleString()}</span>
              <button type="button" class="btn btn-primary btn-sm" data-open-story="${escapeHtml(d.id)}">
                <i class="fas fa-book-open"></i> Read Story
              </button>
            </div>
          </div>
        </article>`;
    }).join("");

    grid.querySelectorAll("[data-open-story]").forEach((btn) => {
      btn.addEventListener("click", () => openStoryModal(Number(btn.dataset.openStory)));
    });
  }

  async function runRecommendations() {
    const payload = {
      query: (document.getElementById("rec-query")?.value || "").trim(),
      location: (document.getElementById("rec-location")?.value || "").trim(),
      budget_level: document.getElementById("rec-budget")?.value || "",
      travel_type: document.getElementById("rec-travel-type")?.value || "",
      season: document.getElementById("rec-season")?.value || "",
      interests: Array.from(state.interests),
      prefer_hidden_gems: Boolean(document.getElementById("rec-hidden")?.checked),
      top_k: 6,
    };
    if (state.gps) {
      payload.latitude = state.gps.latitude;
      payload.longitude = state.gps.longitude;
    }

    const metaEl = document.getElementById("rec-algo-meta");
    try {
      const live = await detectBackend();
      if (live) {
        const res = await request("/api/recommend", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        renderCards(res.results);
        if (metaEl) metaEl.textContent = `Ranked ${res.count} destinations via Python TF-IDF + Cosine Similarity`;
      } else {
        const items = recommendLocal(payload);
        renderCards(items);
        if (metaEl) metaEl.textContent = `Ranked ${items.length} destinations via TF-IDF + Cosine Similarity (Preview Mode)`;
      }
    } catch (err) {
      showToast(err.message || "Could not load recommendations.", true);
    }
  }

  async function openStoryModal(destId) {
    const modal = document.getElementById("story-modal");
    if (!modal) return;

    let dest = state.lastResults.find((d) => Number(d.id) === destId);
    const live = await detectBackend();
    if (live) {
      try {
        dest = await request(`/api/destinations/${destId}`);
      } catch (_) {}
    } else if (!dest) {
      dest = getDemoStore().destinations.find((d) => Number(d.id) === destId);
    }
    if (!dest) return;

    state.activeDestId = Number(dest.id);
    document.getElementById("modal-img").src = dest.image_url;
    document.getElementById("modal-img").alt = dest.name;
    document.getElementById("modal-title").textContent = dest.name;
    document.getElementById("modal-meta").textContent =
      `${dest.city}, ${dest.state} · ${String(dest.category).toUpperCase()} · ${dest.best_season} · ~${dest.duration_hours || 3} hrs · ${dest.is_hidden_gem ? "Hidden Gem" : "Classic Icon"}`;
    document.getElementById("modal-story").textContent = dest.cultural_story || dest.description;
    document.getElementById("modal-history").textContent = dest.historical_significance || "Rich regional history preserved by local communities.";
    document.getElementById("modal-experience").textContent = dest.local_experience || "Explore with a verified Native Narrative storyteller.";
    document.getElementById("fb-comment").value = "";

    const planLink = document.getElementById("modal-plan-btn");
    if (planLink) {
      planLink.onclick = () => {
        closeStoryModal();
        const input = document.getElementById("tour-location");
        if (input) {
          input.value = dest.city || dest.state;
          document.getElementById("planner")?.scrollIntoView({ behavior: "smooth" });
        }
      };
    }

    modal.classList.add("active");
  }

  function closeStoryModal() {
    document.getElementById("story-modal")?.classList.remove("active");
  }

  function initModal() {
    const modal = document.getElementById("story-modal");
    if (!modal) return;

    document.getElementById("modal-close-btn")?.addEventListener("click", closeStoryModal);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeStoryModal();
    });

    const stars = modal.querySelectorAll("#star-picker button");
    const paintStars = (val) => {
      stars.forEach((b) => b.classList.toggle("active", Number(b.dataset.star) <= val));
    };
    paintStars(state.rating);
    stars.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.rating = Number(btn.dataset.star);
        paintStars(state.rating);
      });
    });

    document.getElementById("fb-submit-btn")?.addEventListener("click", async () => {
      const comment = (document.getElementById("fb-comment")?.value || "").trim();
      const live = await detectBackend();
      if (live) {
        if (!getUser()) {
          showToast("Please sign in to submit ratings that adapt your recommendations.", true);
          return;
        }
        try {
          const res = await request("/api/feedback", {
            method: "POST",
            body: JSON.stringify({
              destination_id: state.activeDestId,
              rating: state.rating,
              liked: state.rating >= 4,
              comment,
            }),
          });
          showToast(res.message || "Feedback saved!");
          closeStoryModal();
          runRecommendations();
        } catch (err) {
          showToast(err.message, true);
        }
      } else {
        const store = getDemoStore();
        store.feedback.push({ destination_id: state.activeDestId, rating: state.rating, comment });
        const target = store.destinations.find((d) => Number(d.id) === state.activeDestId);
        if (target) target.rating = Math.round(((target.rating + state.rating) / 2) * 10) / 10;
        saveDemoStore(store);
        showToast("Rating saved in Preview Mode!");
        closeStoryModal();
        runRecommendations();
      }
    });
  }

  window.openStoryModal = openStoryModal;

  document.addEventListener("DOMContentLoaded", () => {
    if (!document.getElementById("rec-results")) return;
    initChips();
    initGps();
    initModal();
    document.getElementById("rec-submit-btn")?.addEventListener("click", runRecommendations);
    runRecommendations();
  });
})();
