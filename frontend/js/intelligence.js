/**
 * Campus Intelligence Dashboard — Multi-chart analytics powered by Python
 * (intelligence/analytics.py) and Chart.js.
 */

document.addEventListener("DOMContentLoaded", () => {
  const esc = window.Pulse.escapeHtml;
  const chartInstances = {};

  function destroyCharts() {
    Object.values(chartInstances).forEach((ch) => ch && ch.destroy());
  }

  function baseOptions(extra = {}) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: { color: "#aebad0", font: { family: "DM Sans", size: 11 }, boxWidth: 11, padding: 14 },
        },
        tooltip: {
          backgroundColor: "#1b2640",
          titleColor: "#fff",
          bodyColor: "#cbd5e1",
          borderColor: "rgba(148,163,184,0.22)",
          borderWidth: 1,
          padding: 10,
        },
      },
      ...extra,
    };
  }

  function renderCharts(charts) {
    destroyCharts();

    // 1. Category Doughnut
    chartInstances.cat = new Chart(document.getElementById("catChart"), {
      type: "doughnut",
      data: {
        labels: charts.categories.labels,
        datasets: [{
          data: charts.categories.values,
          backgroundColor: ["#f3e82b", "#f43f7f", "#f2f2ef", "#42d6a4", "#ff85b3", "#a0a0ad", "#d4c81e", "#c92b63"],
          borderColor: "#0b0b0e",
          borderWidth: 2.5,
        }],
      },
      options: baseOptions({
        cutout: "62%",
        plugins: {
          legend: { position: "right", labels: { color: "#aebad0", font: { size: 11 }, boxWidth: 10, padding: 12 } },
          tooltip: baseOptions().plugins.tooltip,
        },
      }),
    });

    // 2. Priority Bar Chart
    chartInstances.prio = new Chart(document.getElementById("prioChart"), {
      type: "bar",
      data: {
        labels: charts.priorities.labels,
        datasets: [{
          label: "Complaints",
          data: charts.priorities.values,
          backgroundColor: ["#f43f7f", "#f3e82b", "#f2f2ef", "#42d6a4"],
          borderRadius: 4,
          barThickness: 36,
        }],
      },
      options: baseOptions({
        plugins: { legend: { display: false }, tooltip: baseOptions().plugins.tooltip },
        scales: {
          x: { grid: { display: false }, ticks: { color: "#9aa7bd" }, border: { display: false } },
          y: { beginAtZero: true, ticks: { stepSize: 1, color: "#8390a9" }, grid: { color: "rgba(148,163,184,0.08)" }, border: { display: false } },
        },
      }),
    });

    // 3. Trend Line Chart
    chartInstances.trend = new Chart(document.getElementById("trendChart"), {
      type: "line",
      data: {
        labels: charts.trend.labels,
        datasets: [
          {
            label: "Reported",
            data: charts.trend.reported,
            borderColor: "#f43f7f",
            backgroundColor: "rgba(244, 63, 127, 0.16)",
            fill: true,
            tension: 0.35,
            borderWidth: 2.5,
          },
          {
            label: "Resolved",
            data: charts.trend.resolved,
            borderColor: "#f3e82b",
            backgroundColor: "rgba(243, 232, 43, 0.14)",
            fill: true,
            tension: 0.35,
            borderWidth: 2.5,
          },
        ],
      },
      options: baseOptions({
        scales: {
          x: { grid: { display: false }, ticks: { color: "#9aa7bd" }, border: { display: false } },
          y: { beginAtZero: true, ticks: { stepSize: 1, color: "#8390a9" }, grid: { color: "rgba(148,163,184,0.08)" }, border: { display: false } },
        },
      }),
    });

    // 4. Facility Usage Horizontal Bar
    chartInstances.usage = new Chart(document.getElementById("usageChart"), {
      type: "bar",
      data: {
        labels: charts.facility_usage.labels,
        datasets: [{
          label: "Utilization %",
          data: charts.facility_usage.scores,
          backgroundColor: "rgba(243, 232, 43, 0.85)",
          borderRadius: 4,
          barThickness: 20,
        }],
      },
      options: baseOptions({
        indexAxis: "y",
        plugins: { legend: { display: false }, tooltip: baseOptions().plugins.tooltip },
        scales: {
          x: { beginAtZero: true, max: 100, ticks: { color: "#8390a9" }, grid: { color: "rgba(148,163,184,0.08)" }, border: { display: false } },
          y: { grid: { display: false }, ticks: { color: "#cbd5e1", font: { size: 11 } }, border: { display: false } },
        },
      }),
    });
  }

  function renderInsights(insights) {
    const grid = document.getElementById("insightsGrid");
    const iconMap = {
      trend: { icon: "trending-up", bg: "var(--blue-soft)", color: "#8eaaff" },
      hotspot: { icon: "flame", bg: "var(--orange-soft)", color: "#ffc280" },
      alert: { icon: "shield-alert", bg: "var(--red-soft)", color: "#ff94a4" },
      success: { icon: "check-circle-2", bg: "var(--green-soft)", color: "#70e5b9" },
      usage: { icon: "gauge", bg: "var(--purple-soft)", color: "#c2adff" },
    };

    grid.innerHTML = insights.map((ins) => {
      const m = iconMap[ins.type] || iconMap.trend;
      return `
        <article class="insight-card">
          <div class="insight-icon" style="background:${m.bg};color:${m.color};"><i data-lucide="${m.icon}"></i></div>
          <div>
            <strong>${esc(ins.title)}</strong>
            <p>${esc(ins.detail)}</p>
          </div>
        </article>
      `;
    }).join("");
  }

  function renderHotspots(hotspots) {
    const body = document.getElementById("hotspotsTableBody");
    body.innerHTML = hotspots.map((h) => `
      <tr>
        <td><strong>${esc(h.location)}</strong></td>
        <td><span class="badge badge-blue">${esc(h.top_category)}</span></td>
        <td>${h.total}</td>
        <td><span class="badge ${h.open > 0 ? "badge-orange" : "badge-green"}">${h.open} open</span></td>
        <td><strong style="color:${h.max_urgency >= 85 ? "#ff94a4" : "#9eb7ff"};">${h.max_urgency}/100</strong></td>
      </tr>
    `).join("");
  }

  function renderDepartments(departments) {
    const body = document.getElementById("deptTableBody");
    body.innerHTML = departments.map((d) => `
      <tr>
        <td><strong>${esc(d.department)}</strong></td>
        <td>${d.total}</td>
        <td>${d.open}</td>
        <td>${d.avg_sla}h</td>
        <td style="min-width:130px;">
          <div style="display:flex;align-items:center;gap:8px;">
            <div class="progress-track" style="flex:1;"><div class="progress-fill ${d.rate >= 65 ? "green" : ""}" style="width:${d.rate}%"></div></div>
            <span style="font-size:11px;">${d.rate}%</span>
          </div>
        </td>
      </tr>
    `).join("");
  }

  async function loadAnalytics() {
    try {
      const data = await window.Pulse.api("/api/analytics");
      const k = data.kpis;
      document.getElementById("intTotal").textContent = k.total_complaints;
      document.getElementById("intOpen").textContent = k.open_complaints;
      document.getElementById("intRate").innerHTML = `${k.resolution_rate}<span>%</span>`;
      document.getElementById("intUrgency").textContent = `${k.avg_urgency_score}/100`;

      renderInsights(data.insights);
      renderCharts(data.charts);
      renderHotspots(data.hotspots);
      renderDepartments(data.departments);
      window.Pulse.refreshIcons();
    } catch (err) {
      window.Pulse.showToast("Failed to load intelligence metrics: " + err.message, true);
    }
  }

  document.getElementById("refreshAnalyticsBtn")?.addEventListener("click", () => {
    loadAnalytics();
    window.Pulse.showToast("Analytics refreshed from SQLite.");
  });

  // -------------------------------------------------------------------------
  // Admin Data Studio (Bulk CSV/JSON Import + Facilities & FAQ Manager)
  // -------------------------------------------------------------------------
  const studioLocked = document.getElementById("studioLockedNotice");
  const studioUnlocked = document.getElementById("studioUnlockedBody");
  const studioBadge = document.getElementById("studioRoleBadge");

  document.getElementById("jumpDataStudioBtn")?.addEventListener("click", () => {
    document.getElementById("adminDataStudio")?.scrollIntoView({ behavior: "smooth" });
  });

  document.getElementById("studioSignInBtn")?.addEventListener("click", () => {
    document.getElementById("topAuthBtn")?.click();
  });

  document.querySelectorAll("[data-studio-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-studio-tab]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const tab = btn.dataset.studioTab;
      document.getElementById("studioTabImport").style.display = tab === "import" ? "block" : "none";
      document.getElementById("studioTabFacilities").style.display = tab === "facilities" ? "block" : "none";
      document.getElementById("studioTabFaqs").style.display = tab === "faqs" ? "block" : "none";
    });
  });

  const importEntity = document.getElementById("importEntity");
  const downloadTemplateBtn = document.getElementById("downloadTemplateBtn");
  importEntity?.addEventListener("change", () => {
    downloadTemplateBtn.href = `/api/admin/import/template/${encodeURIComponent(importEntity.value)}`;
  });

  async function loadStudioFacilities() {
    const body = document.getElementById("studioFacilitiesBody");
    if (!body) return;
    const res = await window.Pulse.api("/api/facilities");
    body.innerHTML = res.facilities.map((f) => `
      <tr>
        <td><strong>${esc(f.code)}</strong></td>
        <td>${esc(f.name)}</td>
        <td>${esc(f.building)}, ${esc(f.floor)} (${esc(f.room_number)})</td>
        <td><span class="badge ${f.status === "Open" ? "badge-green" : "badge-orange"}">${esc(f.status)}</span></td>
        <td><button class="btn btn-danger btn-sm" data-del-fac="${f.id}" type="button">Delete</button></td>
      </tr>
    `).join("");

    body.querySelectorAll("[data-del-fac]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await window.Pulse.api(`/api/facilities/${btn.dataset.delFac}`, { method: "DELETE" });
          window.Pulse.showToast("Facility deleted.");
          loadStudioFacilities();
          loadAnalytics();
        } catch (err) {
          window.Pulse.showToast(err.message, true);
        }
      });
    });
  }

  async function loadStudioFaqs() {
    const body = document.getElementById("studioFaqsBody");
    if (!body) return;
    const res = await window.Pulse.api("/api/faqs");
    body.innerHTML = res.faqs.map((q) => `
      <tr>
        <td><strong>${esc(q.question)}</strong></td>
        <td><span class="badge badge-blue">${esc(q.category)}</span></td>
        <td style="font-size:11.5px;color:var(--muted);">${esc(q.keywords)}</td>
        <td><button class="btn btn-danger btn-sm" data-del-faq="${q.id}" type="button">Delete</button></td>
      </tr>
    `).join("");

    body.querySelectorAll("[data-del-faq]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await window.Pulse.api(`/api/faqs/${btn.dataset.delFaq}`, { method: "DELETE" });
          window.Pulse.showToast("FAQ deleted.");
          loadStudioFaqs();
        } catch (err) {
          window.Pulse.showToast(err.message, true);
        }
      });
    });
  }

  document.getElementById("bulkImportForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const entity = importEntity.value;
    const mode = document.getElementById("importMode").value;
    const fileInput = document.getElementById("importFile");
    const pasteText = document.getElementById("importPaste").value.trim();
    const resultEl = document.getElementById("importResultText");

    try {
      let data;
      if (fileInput.files && fileInput.files[0]) {
        const fd = new FormData();
        fd.append("entity", entity);
        fd.append("mode", mode);
        fd.append("file", fileInput.files[0]);
        const res = await fetch("/api/admin/import", {
          method: "POST",
          credentials: "same-origin",
          body: fd,
        });
        data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || "Import failed");
      } else if (pasteText) {
        data = await window.Pulse.api("/api/admin/import", {
          method: "POST",
          body: { entity, mode, data: pasteText },
        });
      } else {
        window.Pulse.showToast("Select a CSV/JSON file or paste data first.", true);
        return;
      }

      const s = data.summary;
      resultEl.textContent = `Done: ${s.inserted} inserted, ${s.updated} updated, ${s.skipped} skipped.`;
      if (s.errors?.length) {
        resultEl.textContent += ` First error: ${s.errors[0]}`;
      }
      window.Pulse.showToast(data.message);
      fileInput.value = "";
      document.getElementById("importPaste").value = "";
      loadAnalytics();
      loadStudioFacilities();
      loadStudioFaqs();
    } catch (err) {
      resultEl.textContent = err.message;
      window.Pulse.showToast(err.message, true);
    }
  });

  document.getElementById("addFacilityForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const payload = {
        code: document.getElementById("facCode").value,
        name: document.getElementById("facName").value,
        type: document.getElementById("facType").value,
        department: document.getElementById("facDept").value,
        building: document.getElementById("facBuilding").value,
        floor: document.getElementById("facFloor").value,
        room_number: document.getElementById("facRoom").value,
        zone: document.getElementById("facZone").value,
        map_x: document.getElementById("facX").value,
        map_y: document.getElementById("facY").value,
        timings: document.getElementById("facTimings").value,
        status: document.getElementById("facStatus").value,
      };
      const res = await window.Pulse.api("/api/facilities", { method: "POST", body: payload });
      window.Pulse.showToast(res.message);
      e.target.reset();
      loadStudioFacilities();
      loadAnalytics();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  });

  document.getElementById("addFaqForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const payload = {
        question: document.getElementById("faqQuestion").value,
        answer: document.getElementById("faqAnswer").value,
        keywords: document.getElementById("faqKeywords").value,
        category: document.getElementById("faqCategory").value,
      };
      const res = await window.Pulse.api("/api/faqs", { method: "POST", body: payload });
      window.Pulse.showToast(res.message);
      e.target.reset();
      loadStudioFaqs();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  });

  function syncStudioAuth() {
    const isAdmin = window.Pulse.isAdmin();
    if (studioLocked) studioLocked.style.display = isAdmin ? "none" : "flex";
    if (studioUnlocked) studioUnlocked.style.display = isAdmin ? "block" : "none";
    if (studioBadge) {
      studioBadge.textContent = isAdmin ? "Admin Unlocked" : "Admin Only";
      studioBadge.className = `badge ${isAdmin ? "badge-green" : "badge-purple"}`;
    }
    if (isAdmin) {
      loadStudioFacilities();
      loadStudioFaqs();
    }
    window.Pulse.refreshIcons();
  }

  window.Pulse.onAuthChange(syncStudioAuth);
  syncStudioAuth();
  loadAnalytics();
});
