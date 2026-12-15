
document.addEventListener("DOMContentLoaded", () => {
  // Activate Lucide icons
  if (window.lucide) {
    lucide.createIcons();
  }

  const sidebar = document.getElementById("sidebar");
  const menuToggle = document.getElementById("menuToggle");
  const toast = document.getElementById("toast");

  // Toast notification
  let toastTimer;

  function showToast(message) {
    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");

    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove("show");
    }, 2600);
  }

  // Mobile sidebar
  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", () => {
      sidebar.classList.toggle("open");
    });

    document.addEventListener("click", (event) => {
      const clickedInsideSidebar = sidebar.contains(event.target);
      const clickedMenu = menuToggle.contains(event.target);

      if (
        window.innerWidth <= 900 &&
        !clickedInsideSidebar &&
        !clickedMenu
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // Future sections
  document.querySelectorAll(".coming-soon").forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();

      const label = link.querySelector("span")?.textContent ||
        link.textContent.trim();

      showToast(`${label} is coming soon. Stay tuned!`);

      if (sidebar) {
        sidebar.classList.remove("open");
      }
    });
  });

  // Notification button
  const notificationButton = document.getElementById("notificationButton");

  if (notificationButton) {
    notificationButton.addEventListener("click", () => {
      showToast("You're all caught up! No new notifications.");
    });
  }

  // Expose toast function for other frontend scripts
  window.showPulseToast = showToast;
});
