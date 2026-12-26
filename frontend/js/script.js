/**
 * Shared App Shell interactions: sidebar drawer, live notifications popover,
 * auth triggers, and session hydration across all TCET Pulse pages.
 */

document.addEventListener("DOMContentLoaded", () => {
  window.Pulse.refreshIcons();
  window.showPulseToast = window.Pulse.showToast;

  const sidebar = document.getElementById("sidebar");
  const menuToggle = document.getElementById("menuToggle");

  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", (e) => {
      e.stopPropagation();
      sidebar.classList.toggle("open");
    });

    document.addEventListener("click", (event) => {
      if (
        window.innerWidth <= 900 &&
        sidebar.classList.contains("open") &&
        !sidebar.contains(event.target) &&
        !menuToggle.contains(event.target)
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // Wire auth modal triggers
  ["profileTrigger", "topAuthBtn"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("click", () => window.Pulse.openAuthModal());
  });

  // Notification popover backed by live urgent complaints & pinned announcements
  const notifBtn = document.getElementById("notificationButton");
  if (notifBtn) {
    let popover = document.getElementById("notifPopover");
    if (!popover) {
      popover = document.createElement("div");
      popover.id = "notifPopover";
      popover.className = "notif-popover";
      notifBtn.parentElement.classList.add("notif-wrapper");
      notifBtn.parentElement.appendChild(popover);
    }

    notifBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const willShow = !popover.classList.contains("show");
      popover.classList.toggle("show", willShow);
      if (willShow) {
        popover.innerHTML = `<div class="notif-item"><span>Loading live alerts...</span></div>`;
        try {
          const data = await window.Pulse.api("/api/dashboard?period=7d");
          const items = [
            ...(data.urgent_complaints || []).slice(0, 2).map((c) => `
              <a href="/grievance" class="notif-item">
                <strong>${window.Pulse.escapeHtml(c.priority)} · ${window.Pulse.escapeHtml(c.title)}</strong>
                <span>${window.Pulse.escapeHtml(c.location)} · ${window.Pulse.escapeHtml(c.status)}</span>
              </a>
            `),
            ...(data.announcements || []).slice(0, 2).map((a) => `
              <a href="/connect" class="notif-item">
                <strong>${window.Pulse.escapeHtml(a.title)}</strong>
                <span>${window.Pulse.escapeHtml(a.category)} · ${window.Pulse.escapeHtml(a.event_date)}</span>
              </a>
            `),
          ];
          popover.innerHTML = items.length
            ? `<div style="font-size:10px;font-weight:700;color:#93a9ff;letter-spacing:1px;padding:4px 8px 8px;">LIVE CAMPUS ALERTS</div>${items.join("")}`
            : `<div class="notif-item"><span>You're all caught up!</span></div>`;
        } catch {
          popover.innerHTML = `<div class="notif-item"><span>Unable to fetch notifications right now.</span></div>`;
        }
      }
    });

    document.addEventListener("click", (e) => {
      if (!popover.contains(e.target) && !notifBtn.contains(e.target)) {
        popover.classList.remove("show");
      }
    });
  }

  // Hydrate authenticated session on page load
  window.Pulse.loadSession();
});
