
lucide.createIcons();

const sidebar = document.getElementById("sidebar");
const menuToggle = document.getElementById("menu-toggle");

menuToggle.addEventListener("click", () => {
    sidebar.classList.toggle("open");
});

const navLinks = document.querySelectorAll(".nav-link");

navLinks.forEach(link => {

    link.addEventListener("click", (event) => {

        event.preventDefault();

        navLinks.forEach(item => {
            item.classList.remove("active");
        });

        link.classList.add("active");

        const page = link.dataset.page;

        const title = link.querySelector("span").textContent;

        document.getElementById("page-title").textContent = title;

        console.log("Selected page:", page);

        sidebar.classList.remove("open");
    });

});
