/**
 * Campus Navigator — Interactive SVG Campus Map, Searchable Facilities Directory,
 * and Python-powered Step-by-Step Directions Finder.
 */

document.addEventListener("DOMContentLoaded", () => {
  const esc = window.Pulse.escapeHtml;
  const mapPinsLayer = document.getElementById("mapPinsLayer");
  const routeLineLayer = document.getElementById("routeLineLayer");
  const directoryGrid = document.getElementById("facilityDirectory");
  const searchInput = document.getElementById("facilitySearch");
  const typeFilters = document.getElementById("facilityTypeFilters");
  const floorSelect = document.getElementById("floorFilter");
  const fromSelect = document.getElementById("routeFrom");
  const toSelect = document.getElementById("routeTo");
  const routeResult = document.getElementById("routeResult");
  const selectedPanel = document.getElementById("selectedFacilityPanel");

  let allFacilities = [];
  let activeType = "All";
  let selectedCode = null;

  const pinColor = {
    Department: "#638cff",
    Lab: "#9a7bff",
    Hall: "#ffb86b",
    Office: "#5ce1e6",
    Amenity: "#42d6a4",
    Sports: "#ff6b81",
  };

  function statusBadge(status) {
    if (status === "Open") return "badge-green";
    if (status === "Busy") return "badge-orange";
    return "badge-red";
  }

  function renderSelectedDetails(fac) {
    if (!fac) return;
    selectedCode = fac.code;
    selectedPanel.innerHTML = `
      <div class="card-top-row">
        <span class="badge badge-blue">${esc(fac.type)}</span>
        <span class="badge ${statusBadge(fac.status)}">${esc(fac.status)}</span>
      </div>
      <h3 style="font-family:var(--heading);font-size:18px;margin-top:4px;">${esc(fac.name)}</h3>
      <p style="color:var(--muted);font-size:12.5px;line-height:1.55;">${esc(fac.description)}</p>
      <div class="card-meta" style="margin-top:4px;">
        <span><i data-lucide="building-2"></i> ${esc(fac.building)} · ${esc(fac.zone)}</span>
        <span><i data-lucide="layers"></i> ${esc(fac.floor)} · Room ${esc(fac.room_number)}</span>
        <span><i data-lucide="clock"></i> ${esc(fac.timings)}</span>
        <span><i data-lucide="users"></i> Capacity ~${fac.capacity} · Dept: ${esc(fac.department)}</span>
      </div>
      <div style="margin-top:8px;">
        <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--muted);margin-bottom:5px;">
          <span>Current Utilization</span>
          <strong>${fac.usage_score}%</strong>
        </div>
        <div class="progress-track">
          <div class="progress-fill ${fac.usage_score > 85 ? "orange" : "green"}" style="width:${fac.usage_score}%"></div>
        </div>
      </div>
      <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;">
        <button class="btn btn-primary btn-sm" id="btnNavigateHere"><i data-lucide="navigation"></i> Route Here</button>
        <a class="btn btn-secondary btn-sm" href="/grievance?location=${encodeURIComponent(`${fac.name} (${fac.room_number})`)}"><i data-lucide="message-square-warning"></i> Report Issue</a>
      </div>
    `;

    document.getElementById("btnNavigateHere")?.addEventListener("click", () => {
      toSelect.value = fac.code;
      computeDirections();
    });

    highlightActivePin();
    window.Pulse.refreshIcons();
  }

  function highlightActivePin() {
    mapPinsLayer.querySelectorAll(".map-pin").forEach((pin) => {
      pin.classList.toggle("active", pin.dataset.code === selectedCode);
    });
  }

  function renderMapPins(items) {
    mapPinsLayer.innerHTML = items.map((fac) => {
      const color = pinColor[fac.type] || "#638cff";
      const isSelected = fac.code === selectedCode;
      return `
        <g class="map-pin ${isSelected ? "active" : ""}" data-code="${esc(fac.code)}" transform="translate(${fac.map_x}, ${fac.map_y})">
          <circle class="pin-ring" r="16" fill="${color}" fill-opacity="0.22" stroke="${color}" stroke-width="1.5" opacity="${isSelected ? 1 : 0}" />
          <circle class="pin-dot" r="8" fill="${color}" stroke="#090e1b" stroke-width="2" />
          <title>${esc(fac.name)} (${esc(fac.floor)}, Room ${esc(fac.room_number)})</title>
        </g>
      `;
    }).join("");

    mapPinsLayer.querySelectorAll(".map-pin").forEach((g) => {
      g.addEventListener("click", () => {
        const fac = allFacilities.find((f) => f.code === g.dataset.code);
        if (fac) renderSelectedDetails(fac);
      });
    });
  }

  function renderDirectory(items) {
    if (!items.length) {
      directoryGrid.innerHTML = `<div class="empty-box">No facilities match your search filters.</div>`;
      return;
    }

    directoryGrid.innerHTML = items.map((fac) => `
      <article class="module-card">
        <div class="card-top-row">
          <span class="badge badge-blue">${esc(fac.type)}</span>
          <span class="badge ${statusBadge(fac.status)}">${esc(fac.status)}</span>
        </div>
        <h3>${esc(fac.name)}</h3>
        <p>${esc(fac.description)}</p>
        <div class="card-meta">
          <span><i data-lucide="map-pin"></i> ${esc(fac.building)} · ${esc(fac.floor)} · Room ${esc(fac.room_number)}</span>
          <span><i data-lucide="clock"></i> ${esc(fac.timings)}</span>
        </div>
        <div class="card-footer-row">
          <span style="font-size:11px;color:var(--muted);">${esc(fac.department)}</span>
          <button class="btn btn-secondary btn-sm" data-focus-code="${esc(fac.code)}"><i data-lucide="locate-fixed"></i> Highlight</button>
        </div>
      </article>
    `).join("");

    directoryGrid.querySelectorAll("[data-focus-code]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const fac = allFacilities.find((f) => f.code === btn.dataset.focusCode);
        if (fac) {
          renderSelectedDetails(fac);
          window.scrollTo({ top: 0, behavior: "smooth" });
        }
      });
    });
    window.Pulse.refreshIcons();
  }

  function populateRouteSelectors(items) {
    const options = items.map((f) => `<option value="${esc(f.code)}">${esc(f.name)} (${esc(f.room_number)})</option>`).join("");
    fromSelect.innerHTML = options;
    toSelect.innerHTML = options;
    if (items.length > 1) {
      fromSelect.value = items[0].code;
      toSelect.value = items.find((f) => f.code === "INNOV-402")?.code || items[1].code;
    }
  }

  async function computeDirections() {
    const from = fromSelect.value;
    const to = toSelect.value;
    if (!from || !to) return;

    try {
      const data = await window.Pulse.api(`/api/facilities/directions?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`);
      const r = data.route;

      routeLineLayer.innerHTML = `
        <line x1="${r.from.map_x}" y1="${r.from.map_y}" x2="${r.to.map_x}" y2="${r.to.map_y}"
              stroke="#42d6a4" stroke-width="3" stroke-dasharray="7 6" stroke-linecap="round" />
      `;

      routeResult.innerHTML = `
        <div style="display:flex;align-items:center;justify-content:space-between;margin-top:12px;padding:10px 12px;border-radius:9px;background:rgba(66,214,164,0.1);border:1px solid rgba(66,214,164,0.22);font-size:12px;">
          <strong style="color:#7cebc2;">Est. ${r.estimated_minutes} min walk</strong>
          <span style="color:#a7d9c6;">~${r.distance_meters} meters</span>
        </div>
        <div class="route-steps">
          ${r.steps.map((s, idx) => `
            <div class="route-step">
              <div class="route-step-num">${idx + 1}</div>
              <div>${esc(s)}</div>
            </div>
          `).join("")}
        </div>
      `;
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  }

  async function loadFacilities(initial = false) {
    try {
      const q = encodeURIComponent(searchInput.value.trim());
      const t = encodeURIComponent(activeType);
      const fl = encodeURIComponent(floorSelect.value);
      const data = await window.Pulse.api(`/api/facilities?q=${q}&type=${t}&floor=${fl}`);
      const items = data.facilities || [];

      if (initial) {
        allFacilities = items;
        populateRouteSelectors(items);
        const focusParam = new URLSearchParams(window.location.search).get("focus");
        const initialFac = items.find((f) => f.code === focusParam) || items.find((f) => f.code === "COMP-101") || items[0];
        renderMapPins(items);
        if (initialFac) renderSelectedDetails(initialFac);
      } else {
        renderMapPins(items);
      }

      renderDirectory(items);
      const countEl = document.getElementById("facilityCountLabel");
      if (countEl) countEl.textContent = `${items.length} location(s) shown`;
    } catch (err) {
      directoryGrid.innerHTML = `<div class="empty-box">${esc(err.message)}</div>`;
    }
  }

  typeFilters.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-type]");
    if (!btn) return;
    activeType = btn.dataset.type;
    typeFilters.querySelectorAll(".pill-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    loadFacilities(false);
  });

  floorSelect.addEventListener("change", () => loadFacilities(false));

  let searchTimer = null;
  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => loadFacilities(false), 180);
  });

  document.getElementById("findRouteBtn").addEventListener("click", computeDirections);

  loadFacilities(true);
});
