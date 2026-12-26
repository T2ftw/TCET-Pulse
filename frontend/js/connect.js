/**
 * Campus Connect — Live announcements, searchable/filterable events,
 * SQLite-persisted RSVPs, and Admin publish/delete controls.
 */

document.addEventListener("DOMContentLoaded", () => {
  const esc = window.Pulse.escapeHtml;
  const announcementList = document.getElementById("announcementList");
  const eventList = document.getElementById("eventList");
  const eventSearch = document.getElementById("eventSearch");
  const eventFilters = document.getElementById("eventFilters");
  const eventModal = document.getElementById("eventModal");
  const adminBar = document.getElementById("connectAdminBar");
  const announceModal = document.getElementById("announceModal");
  const newEventModal = document.getElementById("newEventModal");

  let activeCategory = "All";
  let currentEvents = [];
  let selectedEventId = null;

  function renderAdminBar() {
    if (!adminBar) return;
    adminBar.style.display = window.Pulse.isAdmin() ? "flex" : "none";
  }

  async function loadAnnouncements() {
    try {
      const data = await window.Pulse.api("/api/announcements");
      const items = data.announcements || [];
      const countEl = document.getElementById("statAnnouncements");
      if (countEl) countEl.textContent = String(items.length).padStart(2, "0");

      if (!items.length) {
        announcementList.innerHTML = `<div class="empty-box">No announcements posted yet.</div>`;
        return;
      }

      const badgeMap = {
        Academic: "badge-blue",
        Campus: "badge-green",
        "Student Life": "badge-purple",
        Update: "badge-cyan",
        Notice: "badge-orange",
        General: "badge-muted",
      };

      announcementList.innerHTML = items.map((item) => `
        <article class="module-card">
          <div class="card-top-row">
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <span class="badge ${badgeMap[item.category] || "badge-blue"}">${esc(item.category)}</span>
              ${item.is_pinned ? `<span class="badge badge-orange">Pinned</span>` : ""}
              ${item.priority === "High" ? `<span class="badge badge-red">Important</span>` : ""}
            </div>
            ${window.Pulse.isAdmin()
              ? `<button class="btn btn-danger btn-sm" data-del-ann="${item.id}" title="Delete announcement"><i data-lucide="trash-2"></i></button>`
              : `<span style="font-size:11px;color:var(--muted);">${esc(item.event_date)}</span>`}
          </div>
          <h3>${esc(item.title)}</h3>
          <p>${esc(item.description)}</p>
          <div class="card-footer-row" style="font-size:11px;color:var(--muted);">
            <span><i data-lucide="calendar" style="width:12px;height:12px;vertical-align:-2px;"></i> Posted ${esc(item.event_date)}</span>
            <span style="color:#85a5ff;">Official Notice</span>
          </div>
        </article>
      `).join("");

      announcementList.querySelectorAll("[data-del-ann]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Remove this announcement?")) return;
          try {
            await window.Pulse.api(`/api/announcements/${btn.dataset.delAnn}`, { method: "DELETE" });
            window.Pulse.showToast("Announcement deleted.");
            loadAnnouncements();
          } catch (err) {
            window.Pulse.showToast(err.message, true);
          }
        });
      });

      window.Pulse.refreshIcons();
    } catch (err) {
      announcementList.innerHTML = `<div class="empty-box">${esc(err.message)}</div>`;
    }
  }

  async function loadEvents() {
    try {
      const q = encodeURIComponent(eventSearch.value.trim());
      const cat = encodeURIComponent(activeCategory);
      const data = await window.Pulse.api(`/api/events?category=${cat}&q=${q}`);
      currentEvents = data.events || [];

      const evCount = document.getElementById("statEvents");
      const regCount = document.getElementById("statRegistrations");
      if (evCount) evCount.textContent = String(currentEvents.length).padStart(2, "0");
      if (regCount) {
        const sum = currentEvents.reduce((acc, e) => acc + e.registrations_count, 0);
        regCount.textContent = String(sum);
      }

      if (!currentEvents.length) {
        eventList.innerHTML = `<div class="empty-box">No events match your current search or filter.</div>`;
        return;
      }

      const catTone = {
        Technical: "badge-blue",
        Cultural: "badge-purple",
        Sports: "badge-green",
        Academic: "badge-orange",
      };

      eventList.innerHTML = currentEvents.map((ev) => {
        const pct = Math.min(100, Math.round((ev.registrations_count / ev.capacity) * 100));
        return `
          <article class="module-card">
            <div class="card-top-row">
              <span class="badge ${catTone[ev.category] || "badge-blue"}">${esc(ev.category)}</span>
              ${ev.is_registered ? `<span class="badge badge-green"><i data-lucide="check" style="width:11px;height:11px;"></i> Registered</span>` : `<span style="font-size:11px;color:var(--muted);">${ev.seats_left} seats left</span>`}
            </div>
            <h3>${esc(ev.title)}</h3>
            <p>${esc(ev.description)}</p>
            <div class="card-meta">
              <span><i data-lucide="calendar-days"></i> ${esc(ev.event_date)} · ${esc(ev.event_time)}</span>
              <span><i data-lucide="map-pin"></i> ${esc(ev.venue)}</span>
              <span><i data-lucide="users"></i> By ${esc(ev.organizer)}</span>
            </div>
            <div>
              <div style="display:flex;justify-content:space-between;font-size:10.5px;color:var(--muted);margin-bottom:5px;">
                <span>Registration fill</span>
                <span>${ev.registrations_count} / ${ev.capacity} (${pct}%)</span>
              </div>
              <div class="progress-track"><div class="progress-fill ${pct > 85 ? "orange" : ""}" style="width:${pct}%"></div></div>
            </div>
            <div class="card-footer-row">
              <button class="btn btn-secondary btn-sm" data-view-event="${ev.id}">View Details</button>
              <button class="btn ${ev.is_registered ? "btn-success" : "btn-primary"} btn-sm" data-rsvp-event="${ev.id}">
                ${ev.is_registered ? "Registered ✓" : "Register Seat"}
              </button>
            </div>
          </article>
        `;
      }).join("");

      eventList.querySelectorAll("[data-view-event]").forEach((btn) => {
        btn.addEventListener("click", () => openEventModal(Number(btn.dataset.viewEvent)));
      });
      eventList.querySelectorAll("[data-rsvp-event]").forEach((btn) => {
        btn.addEventListener("click", () => toggleRegistration(Number(btn.dataset.rsvpEvent)));
      });

      window.Pulse.refreshIcons();
    } catch (err) {
      eventList.innerHTML = `<div class="empty-box">${esc(err.message)}</div>`;
    }
  }

  function openEventModal(eventId) {
    const ev = currentEvents.find((item) => item.id === eventId);
    if (!ev) return;
    selectedEventId = eventId;

    document.getElementById("modalTitle").textContent = ev.title;
    document.getElementById("modalCategory").textContent = ev.category;
    document.getElementById("modalDescription").textContent = ev.description;
    document.getElementById("modalMeta").innerHTML = `
      <span><i data-lucide="calendar-days"></i> ${esc(ev.event_date)} at ${esc(ev.event_time)}</span>
      <span><i data-lucide="map-pin"></i> ${esc(ev.venue)}</span>
      <span><i data-lucide="building-2"></i> Organized by ${esc(ev.organizer)}</span>
      <span><i data-lucide="users"></i> ${ev.registrations_count} of ${ev.capacity} seats filled (${ev.seats_left} remaining)</span>
    `;
    const regBtn = document.getElementById("registerBtn");
    regBtn.textContent = ev.is_registered ? "Cancel Registration" : "Confirm Registration";
    regBtn.className = `btn ${ev.is_registered ? "btn-danger" : "btn-primary"}`;
    eventModal.classList.add("show");
    window.Pulse.refreshIcons();
  }

  async function toggleRegistration(eventId) {
    if (!window.Pulse.getUser()) {
      window.Pulse.showToast("Please sign in to register your seat in SQLite.");
      window.Pulse.openAuthModal();
      return;
    }
    try {
      const res = await window.Pulse.api(`/api/events/${eventId}/register`, { method: "POST" });
      window.Pulse.showToast(res.message);
      await loadEvents();
      if (eventModal.classList.contains("show") && selectedEventId === eventId) {
        openEventModal(eventId);
      }
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  }

  document.getElementById("registerBtn").addEventListener("click", () => {
    if (selectedEventId) toggleRegistration(selectedEventId);
  });

  document.getElementById("modalClose").addEventListener("click", () => eventModal.classList.remove("show"));
  eventModal.addEventListener("click", (e) => {
    if (e.target === eventModal) eventModal.classList.remove("show");
  });

  eventFilters.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-filter]");
    if (!btn) return;
    activeCategory = btn.dataset.filter;
    eventFilters.querySelectorAll(".pill-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    loadEvents();
  });

  let searchTimer = null;
  eventSearch.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadEvents, 180);
  });

  // Admin modal controls
  const openAnnBtn = document.getElementById("openAnnounceModal");
  const openEvtBtn = document.getElementById("openNewEventModal");
  if (openAnnBtn) openAnnBtn.addEventListener("click", () => announceModal.classList.add("show"));
  if (openEvtBtn) openEvtBtn.addEventListener("click", () => newEventModal.classList.add("show"));

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById(btn.dataset.closeModal)?.classList.remove("show");
    });
  });

  document.getElementById("announceForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await window.Pulse.api("/api/announcements", {
        method: "POST",
        body: {
          title: document.getElementById("annTitle").value.trim(),
          category: document.getElementById("annCategory").value,
          priority: document.getElementById("annPriority").value,
          is_pinned: document.getElementById("annPinned").checked,
          description: document.getElementById("annDesc").value.trim(),
        },
      });
      e.target.reset();
      announceModal.classList.remove("show");
      window.Pulse.showToast("Announcement published live!");
      loadAnnouncements();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  });

  document.getElementById("newEventForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await window.Pulse.api("/api/events", {
        method: "POST",
        body: {
          title: document.getElementById("evTitle").value.trim(),
          category: document.getElementById("evCategory").value,
          event_date: document.getElementById("evDate").value,
          event_time: document.getElementById("evTime").value.trim(),
          venue: document.getElementById("evVenue").value.trim(),
          organizer: document.getElementById("evOrganizer").value.trim(),
          capacity: Number(document.getElementById("evCapacity").value || 100),
          description: document.getElementById("evDesc").value.trim(),
        },
      });
      e.target.reset();
      newEventModal.classList.remove("show");
      window.Pulse.showToast("New campus event published!");
      loadEvents();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  });

  window.Pulse.onAuthChange(() => {
    renderAdminBar();
    loadAnnouncements();
    loadEvents();
  });

  renderAdminBar();
  loadAnnouncements();
  loadEvents();
});
