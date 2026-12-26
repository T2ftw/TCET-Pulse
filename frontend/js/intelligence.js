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
          backgroundColor: ["#638cff", "#9a7bff", "#42d6a4", "#ffb86b", "#ff6b81", "#5ce1e6", "#7a95f8", "#a892ff"],
          borderColor: "#111a2d",
          borderWidth: 3,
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
          backgroundColor: ["#ff6b81", "#ffb86b", "#638cff", "#42d6a4"],
          borderRadius: 8,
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
            borderColor: "#638cff",
            backgroundColor: "rgba(99, 140, 255, 0.16)",
            fill: true,
            tension: 0.38,
            borderWidth: 2.5,
          },
          {
            label: "Resolved",
            data: charts.trend.resolved,
            borderColor: "#42d6a4",
            backgroundColor: "rgba(66, 214, 164, 0.14)",
            fill: true,
            tension: 0.38,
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
          backgroundColor: "rgba(154, 123, 255, 0.78)",
          borderRadius: 7,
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

  loadAnalytics();
});
