/**
 * TCET Pulse — Shared API Client, Auth State, Auth Modal, Toast & Helpers.
 */

window.Pulse = (() => {
  let currentUser = null;
  const authListeners = new Set();
  let toastTimer = null;

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, isError = false) {
    let toast = document.getElementById("toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "toast";
      toast.className = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.style.borderColor = isError
      ? "rgba(255, 107, 129, 0.45)"
      : "rgba(135, 157, 255, 0.3)";
    toast.style.background = isError ? "#321928" : "#1f2b44";
    toast.classList.add("show");

    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove("show");
    }, 3200);
  }

  async function api(url, options = {}) {
    const config = {
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    };
    if (config.body && typeof config.body === "object") {
      config.body = JSON.stringify(config.body);
    }

    const res = await fetch(url, config);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.error || `Request failed (${res.status})`);
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function formatShortDate(dateStr) {
    if (!dateStr) return "";
    const parsed = new Date(dateStr.replace(" ", "T"));
    if (Number.isNaN(parsed.getTime())) return dateStr;
    return new Intl.DateTimeFormat("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    }).format(parsed);
  }

  function initials(name) {
    if (!name) return "ST";
    return name
      .split(/\s+/)
      .slice(0, 2)
      .map((p) => p[0]?.toUpperCase() || "")
      .join("") || "ST";
  }

  function priorityBadgeClass(priority) {
    return `priority-${String(priority || "medium").toLowerCase()}`;
  }

  function statusBadgeClass(status) {
    return `status-${String(status || "pending").toLowerCase().replace(/\s+/g, "-")}`;
  }

  function refreshIcons() {
    if (window.lucide) {
      window.lucide.createIcons();
    }
  }

  function onAuthChange(cb) {
    authListeners.add(cb);
  }

  function notifyAuthListeners() {
    renderAuthUI();
    authListeners.forEach((cb) => cb(currentUser));
  }

  async function loadSession() {
    try {
      const data = await api("/api/auth/me");
      currentUser = data.user || null;
    } catch {
      currentUser = null;
    }
    notifyAuthListeners();
    return currentUser;
  }

  function getUser() {
    return currentUser;
  }

  function isAdmin() {
    return Boolean(currentUser && currentUser.role === "admin");
  }

  function renderAuthUI() {
    const profileName = document.getElementById("sidebarUserName");
    const profileSub = document.getElementById("sidebarUserRole");
    const sidebarAvatar = document.getElementById("sidebarAvatar");
    const topAuthBtn = document.getElementById("topAuthBtn");

    if (currentUser) {
      const shortInit = initials(currentUser.name);
      if (profileName) profileName.textContent = currentUser.name;
      if (profileSub) profileSub.textContent = `${currentUser.role.toUpperCase()} · ${currentUser.department}`;
      if (sidebarAvatar) sidebarAvatar.textContent = shortInit;
      if (topAuthBtn) {
        topAuthBtn.innerHTML = `<span class="role-pill ${currentUser.role === "admin" ? "role-admin" : "role-student"}">${escapeHtml(currentUser.role)}</span> <span>${escapeHtml(currentUser.name.split(" ")[0])}</span>`;
      }
    } else {
      if (profileName) profileName.textContent = "Guest Student";
      if (profileSub) profileSub.textContent = "Click to sign in";
      if (sidebarAvatar) sidebarAvatar.textContent = "ST";
      if (topAuthBtn) {
        topAuthBtn.innerHTML = `<i data-lucide="log-in"></i> <span>Sign In</span>`;
      }
    }
    refreshIcons();
  }

  function ensureAuthModal() {
    if (document.getElementById("pulseAuthModal")) return;
    const modal = document.createElement("div");
    modal.id = "pulseAuthModal";
    modal.className = "modal-backdrop";
    modal.innerHTML = `
      <div class="modal-dialog" style="max-width:440px;">
        <button class="modal-close-btn" id="authModalClose" aria-label="Close"><i data-lucide="x"></i></button>
        <div class="eyebrow"><span class="eyebrow-line"></span> TCET PULSE ACCESS</div>
        <h2 id="authModalTitle">Sign in to TCET Pulse</h2>
        <p id="authModalDesc" style="color:var(--muted);font-size:12px;">Access event registrations, personal complaint tracking, and admin controls.</p>

        <div id="authSignedInView" style="display:none;margin-top:18px;">
          <div style="padding:14px;border-radius:6px;background:var(--surface-2);border:1.5px solid var(--border);margin-bottom:16px;color:var(--text);">
            <strong id="authCurrentName" style="display:block;font-size:15px;"></strong>
            <span id="authCurrentEmail" style="display:block;font-size:12px;color:var(--muted);margin-top:3px;"></span>
            <span id="authCurrentMeta" class="badge badge-blue" style="margin-top:10px;"></span>
          </div>
          <button class="btn btn-danger" id="authLogoutBtn" style="width:100%;"><i data-lucide="log-out"></i> Sign Out</button>
        </div>

        <div id="authFormsView">
          <div class="auth-tabs">
            <button type="button" class="auth-tab active" data-auth-tab="login">Sign In</button>
            <button type="button" class="auth-tab" data-auth-tab="register">Create Student Account</button>
          </div>

          <form id="pulseLoginForm" class="form-grid">
            <div class="form-group">
              <label for="loginEmail">Campus Email</label>
              <input class="input" id="loginEmail" type="email" placeholder="you@tcetpulse.edu" required>
            </div>
            <div class="form-group">
              <label for="loginPassword">Password</label>
              <input class="input" id="loginPassword" type="password" placeholder="Enter password" required>
            </div>
            <button class="btn btn-primary" type="submit" style="width:100%;">Sign In</button>
          </form>

          <form id="pulseRegisterForm" class="form-grid" style="display:none;">
            <div class="form-group">
              <label for="regName">Full Name</label>
              <input class="input" id="regName" type="text" placeholder="e.g. Rohan Kulkarni" required>
            </div>
            <div class="form-group">
              <label for="regEmail">Campus Email</label>
              <input class="input" id="regEmail" type="email" placeholder="rohan@tcetpulse.edu" required>
            </div>
            <div class="form-row-2">
              <div class="form-group">
                <label for="regDept">Department</label>
                <select class="select" id="regDept">
                  <option>Computer Engineering</option>
                  <option>IT</option>
                  <option>AI &amp; DS</option>
                  <option>EXTC</option>
                  <option>Mechanical</option>
                </select>
              </div>
              <div class="form-group">
                <label for="regYear">Year</label>
                <select class="select" id="regYear">
                  <option>FE</option>
                  <option selected>SE</option>
                  <option>TE</option>
                  <option>BE</option>
                </select>
              </div>
            </div>
            <div class="form-group">
              <label for="regPassword">Password (min 6 chars)</label>
              <input class="input" id="regPassword" type="password" minlength="6" placeholder="Create password" required>
            </div>
            <button class="btn btn-primary" type="submit" style="width:100%;">Create Account</button>
          </form>

          <div class="demo-creds">
            <div class="demo-creds-title">ONE-CLICK DEMO ACCOUNTS</div>
            <div class="demo-cred-buttons">
              <button type="button" class="btn btn-secondary btn-sm" id="fillDemoStudent"><i data-lucide="user"></i> Demo Student</button>
              <button type="button" class="btn btn-secondary btn-sm" id="fillDemoAdmin"><i data-lucide="shield-check"></i> Demo Admin</button>
            </div>
          </div>
        </div>
      </div>
    `;
    document.body.appendChild(modal);

    document.getElementById("authModalClose").addEventListener("click", () => modal.classList.remove("show"));
    modal.addEventListener("click", (e) => {
      if (e.target === modal) modal.classList.remove("show");
    });

    const loginForm = document.getElementById("pulseLoginForm");
    const registerForm = document.getElementById("pulseRegisterForm");

    modal.querySelectorAll("[data-auth-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        modal.querySelectorAll("[data-auth-tab]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const mode = btn.dataset.authTab;
        loginForm.style.display = mode === "login" ? "grid" : "none";
        registerForm.style.display = mode === "register" ? "grid" : "none";
      });
    });

    async function doLogin(email, password) {
      try {
        const res = await api("/api/auth/login", { method: "POST", body: { email, password } });
        currentUser = res.user;
        notifyAuthListeners();
        modal.classList.remove("show");
        showToast(res.message);
      } catch (err) {
        showToast(err.message, true);
      }
    }

    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      await doLogin(
        document.getElementById("loginEmail").value.trim(),
        document.getElementById("loginPassword").value
      );
    });

    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await api("/api/auth/register", {
          method: "POST",
          body: {
            name: document.getElementById("regName").value.trim(),
            email: document.getElementById("regEmail").value.trim(),
            department: document.getElementById("regDept").value,
            year: document.getElementById("regYear").value,
            password: document.getElementById("regPassword").value,
          },
        });
        currentUser = res.user;
        notifyAuthListeners();
        modal.classList.remove("show");
        showToast(res.message);
      } catch (err) {
        showToast(err.message, true);
      }
    });

    document.getElementById("fillDemoStudent").addEventListener("click", () => {
      document.getElementById("loginEmail").value = "student@tcetpulse.edu";
      document.getElementById("loginPassword").value = "Student@2026";
      doLogin("student@tcetpulse.edu", "Student@2026");
    });

    document.getElementById("fillDemoAdmin").addEventListener("click", () => {
      document.getElementById("loginEmail").value = "admin@tcetpulse.edu";
      document.getElementById("loginPassword").value = "Admin@2026";
      doLogin("admin@tcetpulse.edu", "Admin@2026");
    });

    document.getElementById("authLogoutBtn").addEventListener("click", async () => {
      try {
        await api("/api/auth/logout", { method: "POST" });
        currentUser = null;
        notifyAuthListeners();
        modal.classList.remove("show");
        showToast("Signed out successfully.");
      } catch (err) {
        showToast(err.message, true);
      }
    });

    refreshIcons();
  }

  function openAuthModal() {
    ensureAuthModal();
    const modal = document.getElementById("pulseAuthModal");
    const signedInView = document.getElementById("authSignedInView");
    const formsView = document.getElementById("authFormsView");
    const title = document.getElementById("authModalTitle");

    if (currentUser) {
      title.textContent = "Your Account";
      document.getElementById("authCurrentName").textContent = currentUser.name;
      document.getElementById("authCurrentEmail").textContent = currentUser.email;
      document.getElementById("authCurrentMeta").textContent = `${currentUser.role.toUpperCase()} · ${currentUser.department} (${currentUser.year})`;
      signedInView.style.display = "block";
      formsView.style.display = "none";
    } else {
      title.textContent = "Sign in to TCET Pulse";
      signedInView.style.display = "none";
      formsView.style.display = "block";
    }
    modal.classList.add("show");
    refreshIcons();
  }

  return {
    api,
    escapeHtml,
    showToast,
    formatShortDate,
    priorityBadgeClass,
    statusBadgeClass,
    refreshIcons,
    loadSession,
    getUser,
    isAdmin,
    onAuthChange,
    openAuthModal,
  };
})();
