(() => {
  "use strict";

  const csrfToken = document.querySelector('meta[name="x-frappe-csrf-token"]')?.content || "";

  document.querySelectorAll("[data-logout]").forEach((link) => {
    link.addEventListener("click", async (event) => {
      event.preventDefault();
      if (link.getAttribute("aria-disabled") === "true") return;
      link.setAttribute("aria-disabled", "true");

      try {
        const response = await fetch("/api/method/logout", {
          method: "POST",
          credentials: "same-origin",
          headers: {
            Accept: "application/json",
            "X-Frappe-CSRF-Token": csrfToken,
          },
        });
        if (!response.ok) throw new Error("Logout failed");
        window.location.replace("/");
      } catch (_error) {
        window.location.assign("/logout");
      }
    });
  });
})();
