/**
 * Smart Grievance System — Real-time Python NLP preview, SQLite submission,
 * filtering, tracking ledger, and Admin status/resolution management.
 */

document.addEventListener("DOMContentLoaded", () => {
  const esc = window.Pulse.escapeHtml;
  const form = document.getElementById("grievanceForm");
  const titleInput = document.getElementById("compTitle");
  const descInput = document.getElementById("compDesc");
  const locInput = document.getElementById("compLocation");
  const previewBody = document.getElementById("nlpPreviewBody");
  const listBody = document.getElementById("complaintsTableBody");
  const statusFilter = document.getElementById("filterStatus");
  const priorityFilter = document.getElementById("filterPriority");
  const searchInput = document.getElementById("complaintSearch");
  const editModal = document.getElementById("adminComplaintModal");

  let classifyTimer = null;
  let allComplaints = [];
  let editingId = null;

  // Pre-fill location if routed from Campus Navigator
  const urlLoc = new URLSearchParams(window.location.search).get("location");
  if (urlLoc && locInput) {
    locInput.value = urlLoc;
  }

  function renderPrediction(pred) {
    if (!pred) {
      previewBody.innerHTML = `
        <p style="color:#b8c0de;font-size:12.5px;line-height:1.6;">
          Start typing your issue title or description. Our Python classifier (<code style="color:#9eb8ff;">intelligence/classifier.py</code>)
          will instantly predict the category, urgency score, priority level, target department, and SLA response time.
        </p>
      `;
      return;
    }

    const keywordsHtml = pred.matched_keywords.length
      ? pred.matched_keywords.map((k) => `<span class="badge badge-purple">${esc(k)}</span>`).join("")
      : `<span class="badge badge-muted">General fallback</span>`;

    const barTone =
      pred.urgency_score >= 88 ? "red" :
      pred.urgency_score >= 70 ? "orange" :
      pred.urgency_score >= 50 ? "" : "green";

    previewBody.innerHTML = `
      <div class="ai-metric-grid">
        <div class="ai-metric-box">
          <span>Predicted Category</span>
          <strong>${esc(pred.category)}</strong>
        </div>
        <div class="ai-metric-box">
          <span>Priority Level</span>
          <strong><span class="badge ${window.Pulse.priorityBadgeClass(pred.priority)}">${esc(pred.priority)}</span></strong>
        </div>
        <div class="ai-metric-box">
          <span>Routed Department</span>
          <strong style="font-size:12.5px;">${esc(pred.assigned_department)}</strong>
        </div>
        <div class="ai-metric-box">
          <span>Target SLA</span>
          <strong>${pred.sla_hours} hours</strong>
        </div>
      </div>

      <div>
        <div style="display:flex;justify-content:space-between;font-size:11px;color:#c2c9e2;margin-bottom:6px;">
          <span>Urgency Score</span>
          <strong>${pred.urgency_score} / 100 · ${pred.confidence}% confidence</strong>
        </div>
        <div class="progress-track"><div class="progress-fill ${barTone}" style="width:${pred.urgency_score}%"></div></div>
      </div>

      <div>
        <span style="display:block;font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:7px;">Detected NLP Keywords</span>
        <div class="keyword-chips">${keywordsHtml}</div>
      </div>

      <p style="font-size:12px;color:#c7d0eb;line-height:1.55;padding:11px 12px;border-radius:9px;background:rgba(9,14,27,0.45);border:1px solid rgba(255,255,255,0.06);">
        ${esc(pred.reasoning)}
      </p>
    `;
  }

  async function runLiveClassify() {
    const title = titleInput.value.trim();
    const description = descInput.value.trim();
    const location = locInput.value.trim();
    if (title.length < 3 && description.length < 5) {
      renderPrediction(null);
      return;
    }
    try {
      const data = await window.Pulse.api("/api/complaints/classify", {
        method: "POST",
        body: { title, description, location },
      });
      renderPrediction(data.prediction);
    } catch {
      // Quietly skip preview errors while typing
    }
  }

  [titleInput, descInput, locInput].forEach((input) => {
    input.addEventListener("input", () => {
      clearTimeout(classifyTimer);
      classifyTimer = setTimeout(runLiveClassify, 280);
    });
  });

  // Sample quick-fill chips for easy demos
  document.querySelectorAll("[data-sample-issue]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const samples = {
        projector: {
          title: "Projector flickering in Seminar Hall A",
          location: "Seminar Hall A (Room 114)",
          description: "The ceiling projector HDMI signal keeps dropping every 2 minutes before our practical exam presentation.",
        },
        safety: {
          title: "Electrical socket spark in Lab 204",
          location: "Full-Stack Lab 204",
          description: "There is an urgent burning smell and visible spark near the side power switchboard. Unsafe for students.",
        },
        wifi: {
          title: "Wi-Fi disconnecting in Central Library",
          location: "Central Library (302)",
          description: "Campus internet keeps going offline every few minutes making it impossible to submit online lab assignments.",
        },
      };
      const s = samples[btn.dataset.sampleIssue];
      if (!s) return;
      titleInput.value = s.title;
      locInput.value = s.location;
      descInput.value = s.description;
      runLiveClassify();
    });
  });

  async function loadComplaints() {
    try {
      const params = new URLSearchParams({
        status: statusFilter.value,
        priority: priorityFilter.value,
        q: searchInput.value.trim(),
      });
      const data = await window.Pulse.api(`/api/complaints?${params.toString()}`);
      allComplaints = data.complaints || [];

      const countEl = document.getElementById("complaintCountLabel");
      if (countEl) countEl.textContent = `${allComplaints.length} ticket(s)`;

      const adminHeader = document.getElementById("adminActionHeader");
      if (adminHeader) adminHeader.style.display = window.Pulse.isAdmin() ? "" : "none";

      if (!allComplaints.length) {
        listBody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:32px;">No grievances match your filters.</td></tr>`;
        return;
      }

      listBody.innerHTML = allComplaints.map((c) => `
        <tr>
          <td>
            <strong style="color:#9db4ff;">${esc(c.tracking_code)}</strong>
            <div style="font-size:10px;color:var(--muted);margin-top:3px;">${esc(c.created_at.slice(0, 10))}</div>
          </td>
          <td style="min-width:230px;">
            <strong style="display:block;margin-bottom:3px;">${esc(c.title)}</strong>
            <span style="color:var(--muted);font-size:11.5px;display:block;line-height:1.45;">${esc(c.description)}</span>
            ${c.resolution_note ? `<div style="margin-top:6px;padding:6px 9px;border-radius:7px;background:rgba(66,214,164,0.09);color:#8be9c7;font-size:11px;"><strong>Resolution:</strong> ${esc(c.resolution_note)}</div>` : ""}
          </td>
          <td>
            <span style="font-size:12px;">${esc(c.location)}</span>
            <div style="font-size:10.5px;color:var(--muted);margin-top:3px;">By ${esc(c.reporter_name)}</div>
          </td>
          <td>
            <span class="badge badge-blue">${esc(c.category)}</span>
            <div style="font-size:10px;color:var(--muted);margin-top:4px;">${esc(c.assigned_department)}</div>
          </td>
          <td>
            <span class="badge ${window.Pulse.priorityBadgeClass(c.priority)}">${esc(c.priority)}</span>
            <div style="font-size:10px;color:var(--muted);margin-top:4px;">Score ${c.urgency_score} · ${c.sla_hours}h SLA</div>
          </td>
          <td>
            <span class="badge ${window.Pulse.statusBadgeClass(c.status)}">${esc(c.status)}</span>
          </td>
          ${window.Pulse.isAdmin() ? `
            <td>
              <div style="display:flex;gap:6px;">
                <button class="btn btn-secondary btn-sm" data-manage-id="${c.id}"><i data-lucide="edit-3"></i></button>
                <button class="btn btn-danger btn-sm" data-delete-id="${c.id}"><i data-lucide="trash-2"></i></button>
              </div>
            </td>
          ` : ""}
        </tr>
      `).join("");

      listBody.querySelectorAll("[data-manage-id]").forEach((btn) => {
        btn.addEventListener("click", () => openAdminModal(Number(btn.dataset.manageId)));
      });
      listBody.querySelectorAll("[data-delete-id]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Delete this complaint permanently?")) return;
          try {
            await window.Pulse.api(`/api/complaints/${btn.dataset.deleteId}`, { method: "DELETE" });
            window.Pulse.showToast("Complaint removed.");
            loadComplaints();
          } catch (err) {
            window.Pulse.showToast(err.message, true);
          }
        });
      });

      window.Pulse.refreshIcons();
    } catch (err) {
      listBody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:#ff94a4;padding:28px;">${esc(err.message)}</td></tr>`;
    }
  }

  function openAdminModal(id) {
    const c = allComplaints.find((item) => item.id === id);
    if (!c) return;
    editingId = id;
    document.getElementById("editModalTitle").textContent = `Manage ${c.tracking_code}`;
    document.getElementById("editModalSub").textContent = c.title;
    document.getElementById("editStatus").value = c.status;
    document.getElementById("editPriority").value = c.priority;
    document.getElementById("editNote").value = c.resolution_note || "";
    editModal.classList.add("show");
  }

  document.getElementById("closeEditModal")?.addEventListener("click", () => editModal.classList.remove("show"));
  document.getElementById("adminUpdateForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!editingId) return;
    try {
      const res = await window.Pulse.api(`/api/complaints/${editingId}`, {
        method: "PATCH",
        body: {
          status: document.getElementById("editStatus").value,
          priority: document.getElementById("editPriority").value,
          resolution_note: document.getElementById("editNote").value.trim(),
        },
      });
      editModal.classList.remove("show");
      window.Pulse.showToast(res.message);
      loadComplaints();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = document.getElementById("submitGrievanceBtn");
    submitBtn.disabled = true;
    try {
      const res = await window.Pulse.api("/api/complaints", {
        method: "POST",
        body: {
          title: titleInput.value.trim(),
          location: locInput.value.trim(),
          description: descInput.value.trim(),
          reporter_name: document.getElementById("compReporter")?.value.trim() || "",
        },
      });
      window.Pulse.showToast(res.message);
      form.reset();
      renderPrediction(res.prediction);
      loadComplaints();
    } catch (err) {
      window.Pulse.showToast(err.message, true);
    } finally {
      submitBtn.disabled = false;
    }
  });

  statusFilter.addEventListener("change", loadComplaints);
  priorityFilter.addEventListener("change", loadComplaints);
  let searchTimer = null;
  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadComplaints, 180);
  });

  window.Pulse.onAuthChange(() => {
    const adminBanner = document.getElementById("adminHintBanner");
    if (adminBanner) adminBanner.style.display = window.Pulse.isAdmin() ? "none" : "flex";
    loadComplaints();
  });

  loadComplaints();
});
