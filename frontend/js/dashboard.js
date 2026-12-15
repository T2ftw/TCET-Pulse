
document.addEventListener("DOMContentLoaded", () => {
  // Display today's date automatically
  const dateElement = document.getElementById("currentDate");

  if (dateElement) {
    dateElement.textContent = new Intl.DateTimeFormat("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric"
    }).format(new Date());
  }

  // Campus activity chart
  const canvas = document.getElementById("activityChart");

  if (!canvas || !window.Chart) return;

  const context = canvas.getContext("2d");

  const blueGradient = context.createLinearGradient(0, 0, 0, 230);
  blueGradient.addColorStop(0, "rgba(99, 140, 255, 0.28)");
  blueGradient.addColorStop(1, "rgba(99, 140, 255, 0.00)");

  const purpleGradient = context.createLinearGradient(0, 0, 0, 230);
  purpleGradient.addColorStop(0, "rgba(167, 139, 250, 0.20)");
  purpleGradient.addColorStop(1, "rgba(167, 139, 250, 0.00)");

  const activityChart = new Chart(context, {
    type: "line",

    data: {
      labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],

      datasets: [
        {
          label: "Events",
          data: [18, 26, 22, 35, 30, 42, 38],
          borderColor: "#7197ff",
          backgroundColor: blueGradient,
          fill: true,
          tension: 0.42,
          borderWidth: 2.5,
          pointRadius: 3,
          pointHoverRadius: 6,
          pointBackgroundColor: "#7197ff"
        },
        {
          label: "Engagement",
          data: [12, 19, 17, 25, 22, 32, 29],
          borderColor: "#aa91ff",
          backgroundColor: purpleGradient,
          fill: true,
          tension: 0.42,
          borderWidth: 2.5,
          pointRadius: 3,
          pointHoverRadius: 6,
          pointBackgroundColor: "#aa91ff"
        }
      ]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      interaction: {
        intersect: false,
        mode: "index"
      },

      plugins: {
        legend: {
          display: false
        },

        tooltip: {
          backgroundColor: "#202b43",
          titleColor: "#ffffff",
          bodyColor: "#cbd5e1",
          borderColor: "rgba(148,163,184,.2)",
          borderWidth: 1,
          padding: 11,
          displayColors: true
        }
      },

      scales: {
        x: {
          grid: {
            display: false
          },
          border: {
            display: false
          },
          ticks: {
            color: "#8390a9",
            font: {
              family: "DM Sans",
              size: 10
            }
          }
        },

        y: {
          beginAtZero: true,
          border: {
            display: false
          },
          grid: {
            color: "rgba(148,163,184,.09)",
            drawTicks: false
          },
          ticks: {
            color: "#8390a9",
            padding: 10,
            font: {
              family: "DM Sans",
              size: 10
            }
          }
        }
      }
    }
  });

  // Demo period selector
  const periodButton = document.getElementById("periodSelect");

  if (periodButton) {
    const periods = [
      {
        label: "Last 7 days",
        labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        events: [18, 26, 22, 35, 30, 42, 38],
        engagement: [12, 19, 17, 25, 22, 32, 29]
      },
      {
        label: "Last 4 weeks",
        labels: ["Week 1", "Week 2", "Week 3", "Week 4"],
        events: [65, 82, 76, 104],
        engagement: [45, 58, 62, 83]
      },
      {
        label: "Last 6 months",
        labels: ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        events: [55, 70, 64, 88, 96, 112],
        engagement: [40, 49, 58, 63, 75, 91]
      }
    ];

    let activePeriod = 0;

    periodButton.addEventListener("click", () => {
      activePeriod = (activePeriod + 1) % periods.length;

      const selected = periods[activePeriod];

      activityChart.data.labels = selected.labels;
      activityChart.data.datasets[0].data = selected.events;
      activityChart.data.datasets[1].data = selected.engagement;

      activityChart.update();

      periodButton.innerHTML =
        `${selected.label} <i data-lucide="chevron-down"></i>`;

      if (window.lucide) {
        lucide.createIcons();
      }
    });
  }
});
