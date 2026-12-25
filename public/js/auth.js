/* Native Narrative - Authentication Flow (Login / Signup) */

(function () {
  const { setSession, detectBackend, request, getDemoStore, saveDemoStore, showToast } = window.NN;

  let mode = "login";

  function redirectByRole(user) {
    if (user.role === "admin") location.href = "admin.html";
    else if (user.role === "guide") location.href = "guide.html";
    else location.href = "index.html";
  }

  function showAlert(msg, isSuccess) {
    const box = document.getElementById("auth-alert");
    if (!box) return;
    box.textContent = msg;
    box.className = "alert-msg show" + (isSuccess ? " success" : "");
  }

  function setMode(next) {
    mode = next;
    const isSignup = mode === "signup";
    document.getElementById("auth-subtitle").textContent = isSignup
      ? "Create your traveler or local guide account"
      : "Sign in to your account";
    document.getElementById("signup-fields").style.display = isSignup ? "block" : "none";
    document.getElementById("auth-submit-btn").textContent = isSignup ? "Create Account" : "Sign In";
    document.getElementById("auth-switch-text").textContent = isSignup
      ? "Already have an account?"
      : "Don't have an account?";
    document.getElementById("auth-switch-btn").textContent = isSignup ? "Sign In" : "Sign Up";
    document.getElementById("auth-alert").className = "alert-msg";
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("auth-switch-btn")?.addEventListener("click", () => {
      setMode(mode === "login" ? "signup" : "login");
    });

    document.querySelectorAll("[data-demo-email]").forEach((btn) => {
      btn.addEventListener("click", () => {
        setMode("login");
        document.getElementById("auth-email").value = btn.dataset.demoEmail;
        document.getElementById("auth-password").value = btn.dataset.demoPass;
      });
    });

    document.getElementById("auth-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("auth-email").value.trim().toLowerCase();
      const password = document.getElementById("auth-password").value;
      const name = document.getElementById("auth-name")?.value.trim() || "";
      const role = document.getElementById("auth-role")?.value || "user";

      if (!email || !password || (mode === "signup" && !name)) {
        showAlert("Please fill out all required fields.");
        return;
      }

      try {
        const live = await detectBackend();
        if (live) {
          const endpoint = mode === "signup" ? "/api/auth/signup" : "/api/auth/login";
          const payload = mode === "signup" ? { name, email, password, role } : { email, password };
          const res = await request(endpoint, { method: "POST", body: JSON.stringify(payload) });
          setSession(res.token, res.user);
          showAlert("Success! Redirecting...", true);
          setTimeout(() => redirectByRole(res.user), 350);
        } else {
          // Local interactive preview auth
          const store = getDemoStore();
          let user = store.users.find((u) => u.email.toLowerCase() === email);
          if (mode === "signup") {
            if (user) {
              showAlert("An account with this email already exists.");
              return;
            }
            user = {
              id: Date.now(),
              name,
              email,
              role: role === "guide" ? "guide" : "user",
              interests: "heritage,culture",
              budget_level: "moderate",
              travel_type: "cultural",
            };
            store.users.push(user);
            saveDemoStore(store);
          } else if (!user) {
            user = { id: Date.now(), name: email.split("@")[0], email, role: "user" };
            showToast("Signed in using Preview Mode.");
          }
          setSession("preview-token-" + user.id, user);
          showAlert("Signed in (Preview Mode). Redirecting...", true);
          setTimeout(() => redirectByRole(user), 350);
        }
      } catch (err) {
        showAlert(err.message || "Authentication failed.");
      }
    });
  });
})();
