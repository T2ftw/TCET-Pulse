
const announcements = [
  { tag: "Academic", title: "Semester Examination Update", description: "Students are advised to check the academic portal for the latest examination schedule and notices.", date: "Demo announcement" },
  { tag: "Campus", title: "Library Hours Extended", description: "The library schedule has been updated for the upcoming study period. Check official notices for confirmed timings.", date: "Demo announcement" },
  { tag: "Student Life", title: "Club Recruitment Open", description: "Explore student communities and discover opportunities to participate in campus activities.", date: "Demo announcement" }
];

const events = [
  { id: 1, category: "Technical", title: "CodeSprint Hackathon", date: "Coming soon", venue: "Innovation Lab", description: "A team-based coding challenge focused on building creative technology solutions." },
  { id: 2, category: "Cultural", title: "Campus Cultural Fest", date: "Coming soon", venue: "Main Auditorium", description: "A celebration of music, dance, creativity, and student talent." },
  { id: 3, category: "Sports", title: "Inter-Department Tournament", date: "Coming soon", venue: "Sports Ground", description: "Bring your department together for a friendly sporting competition." },
  { id: 4, category: "Technical", title: "AI Innovation Workshop", date: "Coming soon", venue: "Seminar Hall", description: "Explore practical applications of artificial intelligence through interactive sessions." },
  { id: 5, category: "Cultural", title: "Open Mic Evening", date: "Coming soon", venue: "Student Activity Area", description: "Showcase poetry, music, comedy, and other creative performances." },
  { id: 6, category: "Sports", title: "Chess Championship", date: "Coming soon", venue: "Activity Room", description: "Put your strategy to the test in a campus chess competition." }
];

const announcementList = document.getElementById("announcementList");
const eventList = document.getElementById("eventList");
const eventSearch = document.getElementById("eventSearch");
const eventModal = document.getElementById("eventModal");

announcementList.innerHTML = announcements.map(item => `
  <article class="announcement-card">
    <span class="card-tag">${item.tag}</span>
    <h3>${item.title}</h3>
    <p>${item.description}</p>
    <div class="card-date">${item.date}</div>
  </article>
`).join("");

let activeFilter = "All";
let selectedEvent = null;

function renderEvents() {
  const query = eventSearch.value.toLowerCase();

  const filtered = events.filter(event => {
    const matchesCategory = activeFilter === "All" || event.category === activeFilter;
    const matchesSearch = `${event.title} ${event.description} ${event.venue}`.toLowerCase().includes(query);
    return matchesCategory && matchesSearch;
  });

  eventList.innerHTML = filtered.length ? filtered.map(event => `
    <article class="event-card">
      <div>
        <span class="card-tag">${event.category}</span>
        <h3>${event.title}</h3>
        <p>${event.description}</p>
        <div class="event-meta">📅 ${event.date}<br>📍 ${event.venue}</div>
      </div>
      <div class="event-bottom">
        <button onclick="openEvent(${event.id})">View Details</button>
      </div>
    </article>
  `).join("") : `<p class="empty-state">No events match your search.</p>`;
}

document.getElementById("eventFilters").addEventListener("click", event => {
  const button = event.target.closest("[data-filter]");
  if (!button) return;

  activeFilter = button.dataset.filter;
  document.querySelectorAll(".filter").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  renderEvents();
});

eventSearch.addEventListener("input", renderEvents);

window.openEvent = function(id) {
  selectedEvent = events.find(event => event.id === id);
  if (!selectedEvent) return;

  document.getElementById("modalTitle").textContent = selectedEvent.title;
  document.getElementById("modalDescription").textContent = selectedEvent.description;
  document.getElementById("modalMeta").textContent = `${selectedEvent.category} · ${selectedEvent.date} · ${selectedEvent.venue}`;
  document.getElementById("modalNote").textContent = "Demo interaction. Registration is not yet connected to a database.";
  document.getElementById("registerBtn").textContent = "Register Interest";
  eventModal.classList.add("show");
};

document.getElementById("modalClose").addEventListener("click", () => {
  eventModal.classList.remove("show");
});

eventModal.addEventListener("click", event => {
  if (event.target === eventModal) eventModal.classList.remove("show");
});

document.getElementById("registerBtn").addEventListener("click", () => {
  if (!selectedEvent) return;
  document.getElementById("registerBtn").textContent = "Interest Recorded ✓";
  document.getElementById("modalNote").textContent = "Your interest was recorded in this demo session only. No data has been saved.";
});

renderEvents();
