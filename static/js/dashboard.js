document.addEventListener("DOMContentLoaded", function () {
  const navLinks = document.querySelectorAll(".nav-link");

  navLinks.forEach((link) => {
    link.addEventListener("click", function (e) {
      // Remove active class from all links
      navLinks.forEach((l) => l.classList.remove("active"));

      // Add active class to clicked link
      this.classList.add("active");

      // You can add AJAX calls here to load content dynamically
      const page = this.getAttribute("data-page");
      console.log("Loading page:", page);
    });
  });

  // Auto-hide messages after 5 seconds
  const messages = document.querySelectorAll(".alert");
  messages.forEach((message) => {
    setTimeout(() => {
      message.style.opacity = "0";
      setTimeout(() => message.remove(), 300);
    }, 5000);
  });
});
