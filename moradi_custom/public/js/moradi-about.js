(() => {
  "use strict";

  const siteI18n = window.MoradiSiteI18n;
  if (!siteI18n) return;
  let language = siteI18n.languageFromLocation();

  function t(key) {
    return siteI18n.messages[language][key] || siteI18n.messages.de[key] || key;
  }

  function applyLanguage({ replaceHistory = false } = {}) {
    document.documentElement.lang = language === "fa" ? "fa" : "de";
    document.documentElement.dir = language === "fa" ? "rtl" : "ltr";
    document.body.classList.toggle("mk-lang-fa", language === "fa");
    document.querySelectorAll("[data-language]").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.language === language));
    });
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      node.textContent = t(node.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
      node.placeholder = t(node.dataset.i18nPlaceholder);
    });
    document.querySelectorAll("[data-i18n-aria-label]").forEach((node) => {
      node.setAttribute("aria-label", t(node.dataset.i18nAriaLabel));
    });
    document.title = `${t("about_title")} | Moradi Food`;
    document.querySelector('meta[name="description"]').content = t("about_meta");
    siteI18n.updateLocalizedLinks(language);

    if (replaceHistory) {
      const url = new URL(window.location.href);
      if (language === "fa") url.searchParams.set("lang", "fa");
      else url.searchParams.delete("lang");
      history.replaceState(null, "", `${url.pathname}${url.search}${url.hash}`);
    }
  }

  document.querySelectorAll("[data-language]").forEach((button) => {
    button.addEventListener("click", () => {
      language = button.dataset.language === "fa" ? "fa" : "de";
      applyLanguage({ replaceHistory: true });
    });
  });

  applyLanguage();
})();
