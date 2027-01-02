/**
 * Campus Navigator — Interactive SVG Campus Map, Searchable Facilities Directory,
 * and Python-powered Step-by-Step Directions Finder.
 */

document.addEventListener("DOMContentLoaded", () => {
  const esc = window.Pulse.escapeHtml;
  const mapPinsLayer = document.getElementById("mapPinsLayer");
  const routeLineLayer = document.getElementById("routeLineLayer");
  const hazardLayer = document.getElementById("hazardLayer");
  const exitPinsLayer = document.getElementById("exitPinsLayer");
  const simAgentsLayer = document.getElementById("simAgentsLayer");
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
    const hazSelect = document.getElementById("hazardLocationSelect");
    if (hazSelect) hazSelect.innerHTML = options;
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

  // -------------------------------------------------------------------------
  // SafeRoute Emergency Evacuation Controls
  // -------------------------------------------------------------------------
  async function loadSafeRouteStatus() {
    try {
      const data = await window.Pulse.api("/api/saferoute/status");
      const hazards = data.hazards || [];
      const exits = data.exits || [];

      if (exitPinsLayer) {
        exitPinsLayer.innerHTML = exits.map((ex) => `
          <g transform="translate(${ex.map_x}, ${ex.map_y})">
            <rect x="-11" y="-11" width="22" height="22" rx="6" fill="#22c55e" stroke="#090e1b" stroke-width="2"/>
            <text x="0" y="4" text-anchor="middle" fill="#052e16" font-size="10" font-weight="800">E</text>
            <title>SAFE EXIT: ${esc(ex.name)} (${esc(ex.zone)})</title>
          </g>
        `).join("");
      }

      if (hazardLayer) {
        hazardLayer.innerHTML = hazards.map((h) => `
          <g transform="translate(${h.map_x}, ${h.map_y})">
            <circle r="${h.radius}" fill="#ef4444" fill-opacity="0.16" stroke="#ef4444" stroke-width="2" stroke-dasharray="5 4"/>
            <circle r="10" fill="#ef4444" stroke="#090e1b" stroke-width="2"/>
            <title>HAZARD: ${esc(h.title)} (${esc(h.hazard_type)})</title>
          </g>
        `).join("");
      }

      const badge = document.getElementById("safeRouteStatusBadge");
      if (badge) {
        badge.textContent = hazards.length ? `${hazards.length} Active Hazard(s)` : "All Clear";
        badge.className = `badge ${hazards.length ? "badge-red" : "badge-green"}`;
      }

      const list = document.getElementById("activeHazardsList");
      if (list) {
        const isAdmin = window.Pulse.isAdmin();
        list.innerHTML = hazards.length
          ? hazards.map((h) => `
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;border-radius:8px;background:rgba(239,68,68,0.12);border:1px solid rgba(239,68,68,0.3);font-size:12px;">
                <div>
                  <strong style="color:#fca5a5;">${esc(h.title)}</strong>
                  <span style="display:block;font-size:11px;color:var(--muted);">${esc(h.zone_or_code)} · ${esc(h.hazard_type)}</span>
                </div>
                ${isAdmin ? `<button class="btn btn-secondary btn-sm" data-clear-hazard="${h.id}" type="button">Clear</button>` : ""}
              </div>
            `).join("")
          : `<span style="font-size:12px;color:var(--muted);">No active hazards reported. Campus corridors are clear.</span>`;

        list.querySelectorAll("[data-clear-hazard]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            try {
              await window.Pulse.api(`/api/saferoute/hazards/${btn.dataset.clearHazard}`, { method: "DELETE" });
              window.Pulse.showToast("Hazard cleared.");
              loadSafeRouteStatus();
            } catch (err) {
              window.Pulse.showToast(err.message, true);
            }
          });
        });
      }
    } catch {
      // SafeRoute status optional
    }
  }

  async function computeSafeEvacuation() {
    const from = selectedCode || fromSelect.value;
    if (!from) return;
    try {
      const data = await window.Pulse.api(`/api/saferoute/evacuate?from=${encodeURIComponent(from)}`);
      const ev = data.evacuation;
      const pts = ev.waypoints.map((w) => `${w.x},${w.y}`).join(" ");
      routeLineLayer.innerHTML = `
        <polyline points="${pts}" fill="none" stroke="#22c55e" stroke-width="4" stroke-dasharray="8 5" stroke-linecap="round" stroke-linejoin="round"/>
      `;

      routeResult.innerHTML = `
        <div style="display:flex;align-items:center;justify-content:space-between;margin-top:12px;padding:10px 12px;border-radius:9px;background:rgba(34,197,94,0.12);border:1px solid rgba(34,197,94,0.3);font-size:12px;">
          <strong style="color:#86efac;">SAFEROUTE → ${esc(ev.exit.name)}</strong>
          <span style="color:#bbf7d0;">~${ev.distance_meters}m (${ev.estimated_seconds}s)</span>
        </div>
        <div class="route-steps">
          ${ev.steps.map((s, idx) => `
            <div class="route-step">
              <div class="route-step-num" style="background:rgba(34,197,94,0.2);color:#86efac;">${idx + 1}</div>
              <div>${esc(s)}</div>
            </div>
          `).join("")}
        </div>
      `;
      window.Pulse.showToast(`Safest exit: ${ev.exit.name}`);
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  }

  document.getElementById("findSafeExitBtn")?.addEventListener("click", computeSafeEvacuation);
  document.getElementById("heroEvacuateBtn")?.addEventListener("click", computeSafeEvacuation);

  // -------------------------------------------------------------------------
  // Crowd Evacuation Simulation Mode (All Dots Move Along SafeRoutes)
  // -------------------------------------------------------------------------
  let simRafId = null;
  let simRunning = false;
  const runSimBtn = document.getElementById("runSimulationBtn");
  const simCounterBadge = document.getElementById("simCounterBadge");

  function stopSimulation() {
    simRunning = false;
    if (simRafId) cancelAnimationFrame(simRafId);
    simRafId = null;
    if (simAgentsLayer) simAgentsLayer.innerHTML = "";
    if (runSimBtn) runSimBtn.innerHTML = `<i data-lucide="play"></i> Run Simulation`;
    if (simCounterBadge) simCounterBadge.style.display = "none";
    window.Pulse.refreshIcons();
  }

  async function startSimulation() {
    if (simRunning) {
      stopSimulation();
      return;
    }
    try {
      const data = await window.Pulse.api("/api/saferoute/evacuate-all");
      const routes = data.routes || [];
      if (!routes.length) return;

      // Draw subtle all-route guide lines
      routeLineLayer.innerHTML = routes
        .map((r) => {
          const pts = r.waypoints.map((w) => `${w.x},${w.y}`).join(" ");
          return `<polyline points="${pts}" fill="none" stroke="rgba(0, 230, 118, 0.25)" stroke-width="2" stroke-dasharray="5 5" stroke-linecap="round"/>`;
        })
        .join("");

      // Build animated crowd agents (2 agents per mapped location)
      const agents = [];
      routes.forEach((r) => {
        if (r.waypoints.length < 2) return;
        const segLens = [];
        let totalLen = 0;
        for (let i = 0; i < r.waypoints.length - 1; i++) {
          const len = Math.hypot(
            r.waypoints[i + 1].x - r.waypoints[i].x,
            r.waypoints[i + 1].y - r.waypoints[i].y
          );
          segLens.push(len);
          totalLen += len;
        }
        for (let k = 0; k < 2; k++) {
          agents.push({
            waypoints: r.waypoints,
            segLens,
            totalLen: Math.max(1, totalLen),
            progress: -k * 0.14 - Math.random() * 0.08,
            speed: 0.0042 + Math.random() * 0.0018,
            color: k === 0 ? "#f3e82b" : "#00e676",
            jitterX: (Math.random() - 0.5) * 6,
            jitterY: (Math.random() - 0.5) * 6,
            done: false,
          });
        }
      });

      simRunning = true;
      if (runSimBtn) runSimBtn.innerHTML = `<i data-lucide="square"></i> Stop Simulation`;
      if (simCounterBadge) {
        simCounterBadge.style.display = "inline-flex";
        simCounterBadge.textContent = `0 / ${agents.length} evacuated`;
      }
      window.Pulse.refreshIcons();
      window.Pulse.showToast(`Simulating ${agents.length} people evacuating via SafeRoute!`);

      function step() {
        if (!simRunning) return;
        let evacuated = 0;
        const circles = [];

        for (const a of agents) {
          a.progress += a.speed;
          if (a.progress >= 1) {
            a.progress = 1;
            a.done = true;
            evacuated++;
            continue;
          }
          const t = Math.max(0, a.progress);
          let targetDist = t * a.totalLen;
          let x = a.waypoints[0].x;
          let y = a.waypoints[0].y;
          for (let i = 0; i < a.segLens.length; i++) {
            if (targetDist <= a.segLens[i] || i === a.segLens.length - 1) {
              const frac = a.segLens[i] > 0 ? targetDist / a.segLens[i] : 1;
              x = a.waypoints[i].x + (a.waypoints[i + 1].x - a.waypoints[i].x) * frac;
              y = a.waypoints[i].y + (a.waypoints[i + 1].y - a.waypoints[i].y) * frac;
              break;
            }
            targetDist -= a.segLens[i];
          }
          circles.push(
            `<circle cx="${(x + a.jitterX).toFixed(1)}" cy="${(y + a.jitterY).toFixed(1)}" r="4.5" fill="${a.color}" stroke="#0b0b0e" stroke-width="1.2"/>`
          );
        }

        if (simAgentsLayer) simAgentsLayer.innerHTML = circles.join("");
        if (simCounterBadge) simCounterBadge.textContent = `${evacuated} / ${agents.length} evacuated`;

        if (evacuated < agents.length) {
          simRafId = requestAnimationFrame(step);
        } else {
          window.Pulse.showToast(`Simulation complete: all ${agents.length} evacuated safely!`);
          if (runSimBtn) runSimBtn.innerHTML = `<i data-lucide="rotate-ccw"></i> Replay Simulation`;
          simRunning = false;
          window.Pulse.refreshIcons();
        }
      }

      simRafId = requestAnimationFrame(step);
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  }

  runSimBtn?.addEventListener("click", startSimulation);

  document.getElementById("triggerHazardForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const payload = {
        zone_or_code: document.getElementById("hazardLocationSelect").value,
        title: document.getElementById("hazardTitleInput").value,
        hazard_type: document.getElementById("hazardTypeSelect").value,
        severity: "Critical",
      };
      const res = await window.Pulse.api("/api/saferoute/hazards", { method: "POST", body: payload });
      window.Pulse.showToast(res.message);
      document.getElementById("hazardTitleInput").value = "";
      await loadSafeRouteStatus();
      await computeSafeEvacuation();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  });

  function syncSafeRouteAdmin() {
    const box = document.getElementById("adminHazardBox");
    if (box) box.style.display = window.Pulse.isAdmin() ? "block" : "none";
    loadSafeRouteStatus();
  }

  window.Pulse.onAuthChange(syncSafeRouteAdmin);
  loadFacilities(true).then(() => {
    syncSafeRouteAdmin();
    if (new URLSearchParams(window.location.search).get("evacuate") === "1") {
      computeSafeEvacuation();
    }
  });
});
