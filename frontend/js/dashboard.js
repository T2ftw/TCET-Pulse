/**
 * Unified Dashboard — Hydrated live from GET /api/dashboard
 */

document.addEventListener("DOMContentLoaded", () => {
  const dateElement = document.getElementById("currentDate");
  if (dateElement) {
    dateElement.textContent = new Intl.DateTimeFormat("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    }).format(new Date());
  }

  let activityChart = null;
  const periods = [
    { key: "7d", label: "Last 7 days" },
    { key: "4w", label: "Last 4 weeks" },
    { key: "6m", label: "Last 6 months" },
  ];
  let periodIdx = 0;

  function renderChart(activity) {
    const canvas = document.getElementById("activityChart");
    if (!canvas || !window.Chart) return;
    const ctx = canvas.getContext("2d");

    if (activityChart) {
      activityChart.data.labels = activity.labels;
      activityChart.data.datasets[0].data = activity.events;
      activityChart.data.datasets[1].data = activity.engagement;
      activityChart.update();
      return;
    }

    const yellowGradient = ctx.createLinearGradient(0, 0, 0, 230);
    yellowGradient.addColorStop(0, "rgba(243, 232, 43, 0.28)");
    yellowGradient.addColorStop(1, "rgba(243, 232, 43, 0.00)");

    const inkGradient = ctx.createLinearGradient(0, 0, 0, 230);
    inkGradient.addColorStop(0, "rgba(160, 160, 173, 0.20)");
    inkGradient.addColorStop(1, "rgba(160, 160, 173, 0.00)");

    activityChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: activity.labels,
        datasets: [
          {
            label: "Campus Activity",
            data: activity.events,
            borderColor: "#f3e82b",
            backgroundColor: yellowGradient,
            fill: true,
            tension: 0.35,
            borderWidth: 2.5,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: "#f3e82b",
            pointBorderColor: "#0b0b0e",
            pointBorderWidth: 1.5,
          },
          {
            label: "Engagement Index",
            data: activity.engagement,
            borderColor: "#9e9ea8",
            backgroundColor: inkGradient,
            fill: true,
            tension: 0.35,
            borderWidth: 2.5,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: "#9e9ea8",
            pointBorderColor: "#0b0b0e",
            pointBorderWidth: 1.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { intersect: false, mode: "index" },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#15151a",
            titleColor: "#f3e82b",
            bodyColor: "#f2f2ef",
            borderColor: "#f3e82b",
            borderWidth: 1.5,
            padding: 11,
          },
        },
        scales: {
          x: {
            grid: { display: false },
            border: { display: false },
            ticks: { color: "#8390a9", font: { family: "DM Sans", size: 10 } },
          },
          y: {
            beginAtZero: true,
            border: { display: false },
            grid: { color: "rgba(148,163,184,0.09)", drawTicks: false },
            ticks: { color: "#8390a9", padding: 10, font: { family: "DM Sans", size: 10 } },
          },
        },
      },
    });
  }

  function renderAnnouncements(list) {
    const container = document.getElementById("dashAnnouncements");
    if (!container) return;
    const tones = ["announcement-blue", "announcement-purple", "announcement-green"];
    const icons = ["megaphone", "calendar-days", "sparkles"];
    container.innerHTML = list.slice(0, 3).map((item, i) => `
      <a href="/connect" class="announcement-item">
        <div class="announcement-icon ${tones[i % tones.length]}"><i data-lucide="${icons[i % icons.length]}"></i></div>
        <div class="announcement-copy">
          <div class="announcement-meta">
            <span class="announcement-category">${window.Pulse.escapeHtml(item.category.toUpperCase())}</span>
            <span>${window.Pulse.escapeHtml(item.event_date)}</span>
            ${item.is_pinned ? `<span class="badge badge-orange" style="padding:1px 6px;font-size:8px;">PINNED</span>` : ""}
          </div>
          <strong>${window.Pulse.escapeHtml(item.title)}</strong>
          <p>${window.Pulse.escapeHtml(item.description)}</p>
        </div>
      </a>
    `).join("");
  }

  function renderEvents(events) {
    const container = document.getElementById("dashEvents");
    if (!container) return;
    const dateClasses = ["", "purple-date", "orange-date"];
    const typeClasses = ["", "purple-type", "orange-type"];
    const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

    container.innerHTML = events.slice(0, 3).map((ev, i) => {
      const d = new Date(ev.event_date + "T00:00:00");
      const day = Number.isNaN(d.getTime()) ? "--" : String(d.getDate()).padStart(2, "0");
      const mon = Number.isNaN(d.getTime()) ? "EVT" : months[d.getMonth()];
      return `
        <a href="/connect" class="event-row">
          <div class="event-date ${dateClasses[i % 3]}"><strong>${day}</strong><span>${mon}</span></div>
          <div class="event-details">
            <strong>${window.Pulse.escapeHtml(ev.title)}</strong>
            <span><i data-lucide="map-pin"></i> ${window.Pulse.escapeHtml(ev.venue)} · ${ev.registrations_count}/${ev.capacity} registered</span>
          </div>
          <span class="event-type ${typeClasses[i % 3]}">${window.Pulse.escapeHtml(ev.category.toUpperCase())}</span>
        </a>
      `;
    }).join("");
  }

  function renderUrgent(complaints) {
    const container = document.getElementById("dashUrgentList");
    if (!container) return;
    if (!complaints.length) {
      container.innerHTML = `<div class="empty-box" style="padding:18px;">All campus grievances are currently resolved!</div>`;
      return;
    }
    container.innerHTML = complaints.slice(0, 3).map((c) => `
      <a href="/grievance" class="event-row">
        <div class="event-details" style="flex:1;">
          <strong>${window.Pulse.escapeHtml(c.tracking_code)} · ${window.Pulse.escapeHtml(c.title)}</strong>
          <span><i data-lucide="map-pin"></i> ${window.Pulse.escapeHtml(c.location)} · ${window.Pulse.escapeHtml(c.category)}</span>
        </div>
        <span class="badge ${window.Pulse.priorityBadgeClass(c.priority)}">${window.Pulse.escapeHtml(c.priority)}</span>
      </a>
    `).join("");
  }

  async function loadDashboard() {
    try {
      const period = periods[periodIdx].key;
      const data = await window.Pulse.api(`/api/dashboard?period=${period}`);
      const k = data.kpis;

      const setText = (id, html) => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = html;
      };

      setText("kpiRegistrations", `${k.total_event_registrations}<span>+</span>`);
      setText("kpiEvents", String(k.total_events).padStart(2, "0"));
      setText("kpiOpen", String(k.open_complaints).padStart(2, "0"));
      setText("kpiResolution", `${Math.round(k.resolution_rate)}<span>%</span>`);
      setText("kpiOpenFoot", `${k.critical_high_count} high/critical priority`);
      setText("kpiFillFoot", `${k.event_fill_rate}% avg seat fill rate`);

      const greetingName = document.getElementById("greetingName");
      if (greetingName) {
        greetingName.textContent = data.user ? `${data.user.name.split(" ")[0]}.` : "Student.";
      }

      renderChart(data.activity);
      renderAnnouncements(data.announcements);
      renderEvents(data.upcoming_events);
      renderUrgent(data.urgent_complaints);
      window.Pulse.refreshIcons();
    } catch (err) {
      window.Pulse.showToast("Failed to load dashboard data: " + err.message, true);
    }
  }

  const periodBtn = document.getElementById("periodSelect");
  if (periodBtn) {
    periodBtn.addEventListener("click", () => {
      periodIdx = (periodIdx + 1) % periods.length;
      periodBtn.innerHTML = `${periods[periodIdx].label} <i data-lucide="chevron-down"></i>`;
      window.Pulse.refreshIcons();
      loadDashboard();
    });
  }

  window.Pulse.onAuthChange(() => loadDashboard());
  loadDashboard();
});
