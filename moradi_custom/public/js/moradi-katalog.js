(() => {
  "use strict";

  const api = window.MoradiCatalogAPI;
  if (!api) return;

  const mode = document.body.dataset.userMode || "guest";
  const sellerMode = mode === "seller";
  const customerMode = mode === "customer";
  const orderMode = sellerMode || customerMode;
  const state = {
    search: "",
    item_group: "",
    brand: "",
    availability: "",
    sort: "name_asc",
    page: 1,
    page_size: 24,
  };

  const messages = {
    de: {
      skip_catalog: "Zum Katalog springen", home_aria: "Moradi Food Startseite",
      main_navigation: "Hauptnavigation", catalog: "Katalog", about: "Über uns",
      contact: "Kontakt", language: "Sprache", account: "Mein Konto", login: "Anmelden",
      order_mode: "Bestellmodus", seller_mode: "Verkäufermodus", customer_order: "Kundenbestellung",
      select_customer: "Kunde auswählen", customer_placeholder: "Kundenname oder Kundennummer",
      customer_order_hint: "Artikel auswählen und als unverbindlichen Auftragsentwurf senden.",
      cart: "Warenkorb", create_invoice: "Rechnung als Entwurf erstellen", submit_order: "Bestellung senden",
      search_products: "Produkte suchen", search_placeholder: "Art.-Nr., Produkt, Marke oder Kategorie",
      search: "Suchen", quick_categories: "Schnellauswahl Kategorien", show_filters: "Filter anzeigen",
      product_filters: "Produktfilter", filters: "Filter", close_filters: "Filter schließen",
      categories: "Kategorien", brand: "Marke", all_brands: "Alle Marken",
      availability: "Verfügbarkeit", all: "Alle", in_stock: "Auf Lager", out_of_stock: "Nicht verfügbar",
      reset_filters: "Filter zurücksetzen", products: "Produkte", product_catalog: "Produktkatalog",
      results: "Ergebnisse", sort: "Sortieren", sort_by: "Sortieren nach:", details: "Details",
      sort_name_asc: "Produktname A–Z", sort_name_desc: "Produktname Z–A", article_number: "Art.-Nr.",
      category: "Kategorie", loading: "Produkte werden geladen …", catalog_pages: "Katalogseiten",
      imprint: "Impressum", close_cart: "Warenkorb schließen", empty_cart: "Der Warenkorb ist leer.",
      subtotal: "Zwischensumme", invoice_calculation_note: "Steuern und Endsumme berechnet ERPNext im Rechnungsentwurf.",
      customer_price_note: "Preis, Steuern und Lieferbedingungen werden serverseitig im Auftragsentwurf berechnet.",
      stock_details: "Lagerdetails", uom: "Einheit", quantity: "Menge", add_to_cart: "Zum Warenkorb hinzufügen",
      all_categories: "Alle Kategorien", previous: "Zurück", next: "Weiter", no_results: "Keine Produkte entsprechen Ihrer Auswahl.",
      price_request: "Preis auf Anfrage", customer_price_policy: "Preis gemäß Auftragsbestätigung",
      select_customer_price: "Kunde für Preis wählen", loading_price: "Preis wird geladen …",
      no_valid_price: "Kein gültiger Preis", assortment_fallback: "Moradi Sortiment",
      description_fallback: "Weitere Produktinformationen erhalten Sie auf Anfrage.", available: "Verfügbar",
      choose_customer_first: "Bitte wählen Sie zuerst einen Kunden aus.", qty_positive: "Die Menge muss größer als null sein.",
      qty_whole: "Für diese Einheit ist nur eine ganze Menge erlaubt.", qty_decrease: "Menge verringern", qty_increase: "Menge erhöhen",
      customer_loading: "Kunden werden gesucht …", no_customer_found: "Kein Kunde gefunden.",
      customer_search_failed: "Die Kundensuche konnte nicht ausgeführt werden.", all_in_group: "Alle",
      product_search_failed: "Die Suche konnte nicht ausgeführt werden.", no_permission: "Sie haben keine Berechtigung.",
      no_customer: "Kein Kunde ausgewählt", customer_label: "Kunde", signed_customer: "Angemeldetes Kundenkonto",
      remove: "Entfernen", creating_invoice: "Entwurf wird erstellt …", creating_order: "Bestellung wird erstellt …",
      invoice_created: "Rechnungsentwurf {name} wurde erstellt.", order_created: "Auftragsentwurf {name} wurde sicher erstellt.",
      open_invoice: "Rechnung öffnen", server_unreachable: "Der Server ist derzeit nicht erreichbar.",
      customer_services: "Kundenservice", legal_navigation: "Rechtliche Hinweise", terms: "AGB",
      privacy: "Datenschutz", cookie_settings: "Cookie-Einstellungen", service_catalog: "Produktkatalog",
      service_catalog_text: "Unser breites Sortiment hochwertiger Lebensmittel entdecken.",
      service_orders: "Bestellungen & Rechnungen", service_orders_text: "Bestellungen, Rechnungen und Lieferstatus einsehen.",
      service_support: "Kontakt & Support", service_support_text: "Unser Team hilft Ihnen gerne weiter."
    },
    fa: {
      skip_catalog: "رفتن به کاتالوگ", home_aria: "صفحه اصلی مرادی فود",
      main_navigation: "ناوبری اصلی", catalog: "کاتالوگ", about: "درباره ما",
      contact: "تماس", language: "زبان", account: "حساب من", login: "ورود",
      order_mode: "حالت سفارش", seller_mode: "حالت فروشنده", customer_order: "سفارش مشتری",
      select_customer: "انتخاب مشتری", customer_placeholder: "نام یا شماره مشتری",
      customer_order_hint: "کالاها را انتخاب و درخواست را به‌صورت پیش‌نویس سفارش ثبت کنید.",
      cart: "سبد سفارش", create_invoice: "ایجاد پیش‌نویس فاکتور", submit_order: "ارسال سفارش",
      search_products: "جستجوی کالا", search_placeholder: "شماره کالا، محصول، برند یا دسته‌بندی",
      search: "جستجو", quick_categories: "دسته‌بندی‌های سریع", show_filters: "نمایش فیلترها",
      product_filters: "فیلتر محصولات", filters: "فیلترها", close_filters: "بستن فیلترها",
      categories: "دسته‌بندی‌ها", brand: "برند", all_brands: "همه برندها",
      availability: "موجودی", all: "همه", in_stock: "موجود", out_of_stock: "ناموجود",
      reset_filters: "پاک‌کردن فیلترها", products: "محصول", product_catalog: "کاتالوگ محصولات",
      results: "نتیجه", sort: "مرتب‌سازی", sort_by: "مرتب‌سازی بر اساس:", details: "جزئیات",
      sort_name_asc: "نام محصول الف–ی", sort_name_desc: "نام محصول ی–الف", article_number: "شماره کالا",
      category: "دسته‌بندی", loading: "در حال بارگذاری محصولات…", catalog_pages: "صفحه‌های کاتالوگ",
      imprint: "اطلاعات حقوقی", close_cart: "بستن سبد", empty_cart: "سبد سفارش خالی است.",
      subtotal: "جمع جزء", invoice_calculation_note: "مالیات و مبلغ نهایی را ERPNext در پیش‌نویس فاکتور محاسبه می‌کند.",
      customer_price_note: "قیمت، مالیات و شرایط تحویل در پیش‌نویس سفارش و سمت سرور محاسبه می‌شوند.",
      stock_details: "جزئیات انبار", uom: "واحد", quantity: "تعداد", add_to_cart: "افزودن به سبد",
      all_categories: "همه دسته‌بندی‌ها", previous: "قبلی", next: "بعدی", no_results: "محصولی مطابق انتخاب شما یافت نشد.",
      price_request: "قیمت با استعلام", customer_price_policy: "قیمت طبق تأیید سفارش",
      select_customer_price: "برای قیمت، مشتری را انتخاب کنید", loading_price: "در حال دریافت قیمت…",
      no_valid_price: "قیمت معتبر موجود نیست", assortment_fallback: "محصولات مرادی",
      description_fallback: "برای اطلاعات بیشتر محصول با ما تماس بگیرید.", available: "قابل فروش",
      choose_customer_first: "ابتدا مشتری را انتخاب کنید.", qty_positive: "تعداد باید بیشتر از صفر باشد.",
      qty_whole: "برای این واحد فقط مقدار صحیح مجاز است.", qty_decrease: "کاهش تعداد", qty_increase: "افزایش تعداد",
      customer_loading: "در حال جستجوی مشتری…", no_customer_found: "مشتری پیدا نشد.",
      customer_search_failed: "جستجوی مشتری انجام نشد.", all_in_group: "همه",
      product_search_failed: "جستجو انجام نشد.", no_permission: "شما مجوز دسترسی ندارید.",
      no_customer: "مشتری انتخاب نشده", customer_label: "مشتری", signed_customer: "حساب مشتری واردشده",
      remove: "حذف", creating_invoice: "در حال ایجاد پیش‌نویس…", creating_order: "در حال ثبت سفارش…",
      invoice_created: "پیش‌نویس فاکتور {name} ایجاد شد.", order_created: "پیش‌نویس سفارش {name} با موفقیت ایجاد شد.",
      open_invoice: "بازکردن فاکتور", server_unreachable: "سرور در دسترس نیست.",
      customer_services: "خدمات مشتریان", legal_navigation: "پیوندهای حقوقی", terms: "شرایط و ضوابط",
      privacy: "حریم خصوصی", cookie_settings: "تنظیمات کوکی", service_catalog: "کاتالوگ محصولات",
      service_catalog_text: "مجموعه گسترده محصولات غذایی باکیفیت ما را ببینید.",
      service_orders: "سفارش‌ها و فاکتورها", service_orders_text: "سفارش‌ها، فاکتورها و وضعیت تحویل را مشاهده کنید.",
      service_support: "تماس و پشتیبانی", service_support_text: "تیم ما با خوشحالی به شما کمک می‌کند."
    }
  };

  let language = "de";
  let items = [];
  let catalogFilters = null;
  let lastPayload = null;
  let catalogRequest = null;
  let catalogSequence = 0;
  let priceRequest = null;
  let customerRequest = null;
  let customer = null;
  let customerOptions = [];
  let currency = "EUR";
  let creating = false;
  let documentToken = null;
  const cart = new Map();
  const expandedGroups = new Set();
  let customerActiveIndex = -1;

  const grid = document.querySelector("[data-product-grid]");
  const status = document.querySelector("[data-status]");
  const count = document.querySelector("[data-result-count]");
  const pagination = document.querySelector("[data-pagination]");
  const overlay = document.querySelector("[data-overlay]");
  const filters = document.querySelector("#mk-filters");
  const cartDrawer = document.querySelector("#mk-cart-drawer");
  const searchInput = document.querySelector("#mk-search-input");

  const t = (key, values = {}) => {
    let value = messages[language][key] || messages.de[key] || key;
    for (const [name, replacement] of Object.entries(values)) value = value.replace(`{${name}}`, replacement);
    return value;
  };
  const localized = (german, persian) => language === "fa" && String(persian || "").trim() ? persian : german;
  const debounce = (fn, delay = 250) => {
    let timer;
    return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
  };
  const formatMoney = (value) => new Intl.NumberFormat(language === "fa" ? "fa-IR" : "de-AT", { style: "currency", currency: currency || "EUR" }).format(value);
  const formatQty = (value) => new Intl.NumberFormat(language === "fa" ? "fa-IR" : "de-AT", { maximumFractionDigits: 3 }).format(Number(value || 0));

  function translateTree(root = document) {
    root.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
    root.querySelectorAll("[data-i18n-placeholder]").forEach((node) => { node.placeholder = t(node.dataset.i18nPlaceholder); });
    root.querySelectorAll("[data-i18n-aria-label]").forEach((node) => { node.setAttribute("aria-label", t(node.dataset.i18nAriaLabel)); });
  }

  function applyLanguage() {
    document.documentElement.lang = language === "fa" ? "fa" : "de";
    document.documentElement.dir = language === "fa" ? "rtl" : "ltr";
    document.body.classList.toggle("mk-lang-fa", language === "fa");
    document.querySelectorAll("[data-language]").forEach((button) => {
      const active = button.dataset.language === language;
      button.setAttribute("aria-pressed", String(active));
    });
    translateTree();
    if (catalogFilters) renderFilters(catalogFilters);
    if (items.length) renderProducts();
    if (lastPayload) renderPagination(lastPayload);
    if (orderMode) renderCart();
    syncUrl();
  }

  function setStatus(message, type = "") {
    delete status.dataset.i18n;
    status.textContent = message || "";
    status.dataset.type = type;
    status.hidden = !message;
  }

  function setStatusKey(key, type = "") {
    status.dataset.i18n = key;
    status.textContent = t(key);
    status.dataset.type = type;
    status.hidden = false;
  }

  function showOverlay(show) {
    overlay.hidden = !show;
    document.body.classList.toggle("mk-no-scroll", show);
  }

  function closePanels() {
    filters?.classList.remove("is-open");
    if (cartDrawer) {
      cartDrawer.classList.remove("is-open");
      cartDrawer.setAttribute("aria-hidden", "true");
    }
    showOverlay(false);
  }

  function openFilters() { filters.classList.add("is-open"); showOverlay(true); }
  function openCart() {
    if (!cartDrawer) return;
    cartDrawer.classList.add("is-open");
    cartDrawer.setAttribute("aria-hidden", "false");
    showOverlay(true);
    cartDrawer.querySelector("[data-cart-close]")?.focus();
  }

  function catalogParams() { return Object.fromEntries(Object.entries(state).filter(([, value]) => value !== "")); }

  function syncUrl() {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(state)) {
      if (value && !(["page", "page_size"].includes(key) && Number(value) === (key === "page" ? 1 : 24))) params.set(key, value);
    }
    if (language === "fa") params.set("lang", "fa");
    history.replaceState(null, "", `${location.pathname}${params.size ? `?${params}` : ""}`);
  }

  function loadUrlState() {
    const params = new URLSearchParams(location.search);
    language = params.get("lang") === "fa" ? "fa" : "de";
    for (const key of Object.keys(state)) {
      if (params.has(key)) state[key] = ["page", "page_size"].includes(key) ? Math.max(1, Number(params.get(key))) : params.get(key);
    }
    searchInput.value = state.search;
    document.querySelector("[data-sort]").value = state.sort;
  }

  function selectCategory(name) {
    state.item_group = state.item_group === name ? "" : name;
    state.page = 1;
    loadCatalog();
    if (window.innerWidth <= 900) closePanels();
  }

  function categoryContainsSelection(node) {
    return node.name === state.item_group || (node.children || []).some(categoryContainsSelection);
  }

  function appendCategoryButton(container, node, { depth, subtree = false } = {}) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.group = node.name;
    button.style.setProperty("--depth", depth);
    button.classList.toggle("is-active", state.item_group === node.name);
    const marker = document.createElement("span");
    marker.className = "mk-filter-mark";
    marker.setAttribute("aria-hidden", "true");
    const label = document.createElement("span");
    label.textContent = subtree ? `${t("all_in_group")} · ${localized(node.label_de || node.name, node.label_fa)}` : localized(node.label_de || node.name, node.label_fa);
    const itemCount = document.createElement("span");
    itemCount.className = "mk-category-count";
    itemCount.textContent = String(node.count ?? 0);
    button.append(marker, label, itemCount);
    button.addEventListener("click", () => selectCategory(node.name));
    container.append(button);
  }

  function categoryIcon(name) {
    const key = String(name || "").toLocaleLowerCase("de");
    let type = "package";
    if (/getränk|saft|wasser|drink|kaffee|tee/.test(key)) type = "bottle";
    else if (/konserv|marmel|dose|eingelegt|fertiggericht/.test(key)) type = "jar";
    else if (/reis|getreide|mehl|grundnahr/.test(key)) type = "bowl";
    else if (/gewürz|kräuter|kraut|frisch/.test(key)) type = "herb";
    else if (/hülsen|bohn|erbse|linse|nüss|trockenfr/.test(key)) type = "bean";
    else if (/öl|essig|sauce|würz/.test(key)) type = "drop";
    else if (/süß|snack|backwar/.test(key)) type = "cookie";
    else if (/milch|kühl/.test(key)) type = "carton";
    else if (/tiefkühl|frost/.test(key)) type = "snow";
    else if (/spezial|ernährung/.test(key)) type = "heart";
    else if (/non.?food|verbrauch/.test(key)) type = "box";
    const paths = {
      bottle: '<path d="M9 3h6M10 3v4l-2 3v10h8V10l-2-3V3M9 13h6"/>',
      jar: '<path d="M7 5h10M8 5v3l-2 3v9h12v-9l-2-3V5M7 12h10M9 16h6"/>',
      bowl: '<path d="M4 11h16c-.5 5-3.5 8-8 8s-7.5-3-8-8ZM7 8c1-2 3-3 5-3s4 1 5 3M12 5V2"/>',
      herb: '<path d="M12 21V8M12 11C7 11 5 8 5 4c4 0 7 2 7 7Zm0 5c5 0 7-3 7-7-4 0-7 2-7 7Z"/>',
      bean: '<path d="M7 5c5-3 11 1 10 6-.6 4-5 7-9 6-5-1-5-9-1-12Zm1 1c1 4 4 7 8 8"/>',
      drop: '<path d="M12 3S6 10 6 15a6 6 0 0 0 12 0c0-5-6-12-6-12Z"/><path d="M9 16c.4 1.4 1.4 2.2 3 2.5"/>',
      cookie: '<circle cx="12" cy="12" r="8.5"/><path d="M9 8h.1M15 10h.1M10 15h.1M16 16h.1" stroke-width="2.4"/>',
      carton: '<path d="M7 7h10l2 4v10H5V11l2-4Zm0 0 2-4h6l2 4M5 11h14M9 3v4"/>',
      snow: '<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9M9 5l3 3 3-3M9 19l3-3 3 3"/>',
      heart: '<path d="M12 20S4 15.5 4 9.5C4 6.5 6 5 8.5 5c1.6 0 2.8.8 3.5 2 0 0 1.4-2 3.5-2C18 5 20 6.5 20 9.5c0 6-8 10.5-8 10.5Z"/>',
      box: '<path d="m4 8 8-4 8 4-8 4-8-4Zm0 0v9l8 4 8-4V8M12 12v9"/>',
      package: '<path d="M5 7.5 12 4l7 3.5v9L12 20l-7-3.5v-9ZM5 7.5l7 3.5 7-3.5M12 11v9"/>',
    };
    const icon = document.createElement("span");
    icon.className = "mk-category-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = `<svg viewBox="0 0 24 24">${paths[type]}</svg>`;
    return icon;
  }

  function quickCategories(nodes) {
    return [...(nodes || [])];
  }

  function renderChoiceOptions(key, entries, total) {
    const container = document.querySelector(`[data-filter-options="${key}"]`);
    if (!container) return;
    container.replaceChildren();
    const options = ["availability", "brand"].includes(key) ? [{ value: "", count: total }, ...(entries || [])] : (entries || []);
    for (const entry of options) {
      const value = entry.value ?? entry.name ?? "";
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.filter = key;
      button.dataset.value = value;
      button.setAttribute("role", "radio");
      button.setAttribute("aria-checked", String(state[key] === value));
      button.classList.toggle("is-active", state[key] === value);
      const marker = document.createElement("span");
      marker.className = "mk-filter-mark";
      marker.setAttribute("aria-hidden", "true");
      const label = document.createElement("span");
      if (key === "brand") label.textContent = value ? localized(entry.label_de || entry.name, entry.label_fa) : t("all_brands");
      else if (!value) label.textContent = t("all");
      else label.textContent = t(value);
      const optionCount = document.createElement("span");
      optionCount.className = "mk-filter-count";
      optionCount.textContent = String(entry.count ?? 0);
      button.append(marker, label, optionCount);
      button.addEventListener("click", () => {
        state[key] = key !== "availability" && state[key] === value ? "" : value;
        state.page = 1;
        loadCatalog();
      });
      container.append(button);
    }
  }

  function renderGroupNodes(nodes, container, depth = 1) {
    for (const node of nodes) {
      const item = document.createElement("div");
      item.className = "mk-category-node";
      item.setAttribute("role", "treeitem");
      item.setAttribute("aria-level", String(depth));
      const children = node.children || [];
      if (!children.length) {
        appendCategoryButton(item, node, { depth: depth - 1 });
        container.append(item);
        continue;
      }

      if (categoryContainsSelection(node)) expandedGroups.add(node.name);
      const expanded = expandedGroups.has(node.name);
      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "mk-category-toggle";
      toggle.style.setProperty("--depth", depth - 1);
      toggle.setAttribute("aria-expanded", String(expanded));
      const caret = document.createElement("span");
      caret.className = "mk-category-caret";
      caret.setAttribute("aria-hidden", "true");
      const label = document.createElement("span");
      label.textContent = localized(node.label_de || node.name, node.label_fa);
      const itemCount = document.createElement("span");
      itemCount.className = "mk-category-count";
      itemCount.textContent = String(node.count ?? 0);
      toggle.append(caret, label, itemCount);

      const childGroup = document.createElement("div");
      childGroup.className = "mk-category-children";
      childGroup.setAttribute("role", "group");
      childGroup.hidden = !expanded;
      appendCategoryButton(childGroup, node, { depth, subtree: true });
      renderGroupNodes(children, childGroup, depth + 1);
      const setExpanded = (value) => {
        if (value) expandedGroups.add(node.name); else expandedGroups.delete(node.name);
        toggle.setAttribute("aria-expanded", String(value));
        childGroup.hidden = !value;
      };
      toggle.addEventListener("click", () => setExpanded(toggle.getAttribute("aria-expanded") !== "true"));
      toggle.addEventListener("keydown", (event) => {
        if (event.key === "ArrowRight") { event.preventDefault(); setExpanded(true); }
        if (event.key === "ArrowLeft") { event.preventDefault(); setExpanded(false); }
      });
      item.append(toggle, childGroup);
      container.append(item);
    }
  }

  function renderFilters(filterData) {
    const tree = document.querySelector("[data-category-tree]");
    tree.replaceChildren();
    const all = document.createElement("button");
    all.type = "button";
    all.classList.toggle("is-active", !state.item_group);
    const allMarker = document.createElement("span");
    allMarker.className = "mk-filter-mark";
    allMarker.setAttribute("aria-hidden", "true");
    const allLabel = document.createElement("span");
    allLabel.textContent = t("all_categories");
    const allCount = document.createElement("span");
    allCount.className = "mk-category-count";
    allCount.textContent = String(filterData.total_count ?? (filterData.item_groups || []).reduce((sum, node) => sum + Number(node.count || 0), 0));
    all.append(allMarker, allLabel, allCount);
    all.addEventListener("click", () => { state.item_group = ""; state.page = 1; loadCatalog(); });
    tree.append(all);
    const roots = document.createElement("div");
    roots.setAttribute("role", "group");
    tree.append(roots);
    renderGroupNodes(filterData.item_groups || [], roots);

    const quick = document.querySelector("[data-quick-nav]");
    quick.replaceChildren();
    for (const node of quickCategories(filterData.item_groups)) {
      const button = document.createElement("button");
      button.type = "button";
      button.append(categoryIcon(node.label_de || node.name), document.createTextNode(localized(node.label_de || node.name, node.label_fa)));
      button.classList.toggle("is-active", state.item_group === node.name);
      button.addEventListener("click", () => selectCategory(node.name));
      quick.append(button);
    }

    renderChoiceOptions("brand", filterData.brands || [], filterData.total_count || 0);
    renderChoiceOptions("availability", filterData.availability || [], filterData.total_count || 0);
  }

  function renderPagination(payload) {
    pagination.replaceChildren();
    if (payload.page_count <= 1) return;
    const make = (label, page, disabled = false, current = false) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.disabled = disabled;
      if (current) button.setAttribute("aria-current", "page");
      button.addEventListener("click", () => {
        state.page = page;
        loadCatalog().then(() => grid.scrollIntoView({ behavior: "smooth", block: "start" }));
      });
      return button;
    };
    pagination.append(make(t("previous"), payload.page - 1, payload.page === 1));
    const first = Math.max(1, payload.page - 2);
    const last = Math.min(payload.page_count, first + 4);
    for (let page = first; page <= last; page += 1) pagination.append(make(String(page), page, false, page === payload.page));
    pagination.append(make(t("next"), payload.page + 1, payload.page === payload.page_count));
  }

  function uomKey(itemCode, uom) { return `${itemCode}\u0000${uom}`; }

  function renderProducts() {
    grid.replaceChildren();
    const template = document.querySelector("#mk-product-template");
    for (const [itemIndex, item] of items.entries()) {
      const fragment = template.content.cloneNode(true);
      translateTree(fragment);
      const card = fragment.querySelector(".mk-card");
      card.dataset.itemCode = item.item_code;
      const itemName = localized(item.item_name, item.item_name_fa);
      const image = card.querySelector("img");
      const placeholder = card.querySelector(".mk-placeholder");
      if (item.image) {
        image.src = item.image;
        image.alt = itemName;
        placeholder.hidden = true;
        image.addEventListener("error", () => { image.hidden = true; placeholder.hidden = false; }, { once: true });
      } else image.hidden = true;

      card.querySelector(".mk-card__brand").textContent = localized(item.brand, item.brand_name_fa) || localized(item.item_group, item.item_group_name_fa) || t("assortment_fallback");
      card.querySelector("h2").textContent = itemName;
      card.querySelector(".mk-card__code").textContent = `${t("article_number")}: ${item.item_code}`;
      card.querySelector(".mk-card__category").textContent = localized(item.item_group, item.item_group_name_fa);
      card.querySelector(".mk-card__description").textContent = item.description || t("description_fallback");
      card.querySelector(".mk-card__unit").textContent = item.stock_uom || "";
      card.querySelector(".mk-card__packaging").textContent = item.packaging;
      const availability = card.querySelector(".mk-card__availability");
      availability.querySelector("b").textContent = t(item.availability === "in_stock" ? "in_stock" : "out_of_stock");
      availability.classList.toggle("is-stocked", item.availability === "in_stock");
      const detailsPanel = card.querySelector(".mk-card__details");
      const detailsButton = card.querySelector("[data-card-details]");
      detailsPanel.id = `mk-card-details-${itemIndex}`;
      detailsButton.setAttribute("aria-controls", detailsPanel.id);
      detailsButton.setAttribute("aria-expanded", "false");
      detailsButton.addEventListener("click", () => {
        const expanded = detailsButton.getAttribute("aria-expanded") !== "true";
        detailsButton.setAttribute("aria-expanded", String(expanded));
        detailsPanel.hidden = !expanded;
        card.classList.toggle("is-details-open", expanded);
      });
      const price = card.querySelector(".mk-card__price");
      price.textContent = sellerMode ? (customer ? t("loading_price") : t("select_customer_price")) : customerMode ? t("customer_price_policy") : t("price_request");

      if (orderMode) {
        const controls = card.querySelector(".mk-card__order");
        controls.hidden = false;
        const uom = card.querySelector("[data-card-uom]");
        for (const option of item.uoms || []) {
          const factor = Number(option.conversion_factor || 1);
          const label = factor > 1 ? `${option.uom} (${formatQty(factor)} ${item.stock_uom})` : option.uom;
          const entry = new Option(label, option.uom);
          entry.dataset.wholeNumber = String(Boolean(option.whole_number));
          uom.add(entry);
        }
        const qtyInput = card.querySelector("[data-card-qty]");
        const configureQuantity = () => {
          const wholeNumber = uom.selectedOptions[0]?.dataset.wholeNumber === "true";
          qtyInput.step = wholeNumber ? "1" : "0.01";
          qtyInput.min = wholeNumber ? "1" : "0.01";
          if (wholeNumber && !Number.isInteger(Number(qtyInput.value))) qtyInput.value = "1";
        };
        uom.addEventListener("change", () => { configureQuantity(); if (sellerMode) priceCard(card, item); });
        qtyInput.setAttribute("aria-label", `${t("quantity")} ${itemName}`);
        card.querySelector("[data-qty-minus]").setAttribute("aria-label", `${t("qty_decrease")} ${itemName}`);
        card.querySelector("[data-qty-plus]").setAttribute("aria-label", `${t("qty_increase")} ${itemName}`);
        const stepQuantity = (direction) => {
          const step = Number(qtyInput.step || 1);
          const minimum = Number(qtyInput.min || step);
          const current = Number(qtyInput.value);
          const next = Math.max(minimum, (Number.isFinite(current) ? current : minimum) + direction * step);
          qtyInput.value = String(Number(next.toFixed(3)));
        };
        card.querySelector("[data-qty-minus]").addEventListener("click", () => stepQuantity(-1));
        card.querySelector("[data-qty-plus]").addEventListener("click", () => stepQuantity(1));
        configureQuantity();
        card.querySelector("[data-add-cart]").addEventListener("click", () => addToCart(card, item));

        if (sellerMode) {
          const exact = document.createElement("span");
          exact.className = "mk-exact-stock";
          exact.textContent = `${t("available")}: ${formatQty(item.available_stock)} ${item.stock_uom}`;
          card.querySelector(".mk-card__facts").append(exact);
          const details = card.querySelector(".mk-stock-details");
          details.hidden = false;
          for (const row of item.warehouses || []) {
            const line = document.createElement("p");
            line.textContent = `${row.warehouse}: ${formatQty(row.available)} ${row.uom}`;
            details.querySelector("div").append(line);
          }
        }
      }
      grid.append(fragment);
    }
  }

  async function loadCatalog() {
    const sequence = ++catalogSequence;
    catalogRequest?.abort();
    catalogRequest = new AbortController();
    grid.setAttribute("aria-busy", "true");
    setStatusKey("loading");
    syncUrl();
    try {
      const payload = await (sellerMode ? api.salesCatalog : api.publicCatalog)(catalogParams(), catalogRequest.signal);
      if (sequence !== catalogSequence) return;
      items = payload.items || [];
      catalogFilters = payload.filters || {};
      lastPayload = payload;
      state.page = payload.page;
      count.textContent = payload.total;
      renderFilters(catalogFilters);
      renderProducts();
      renderPagination(payload);
      if (items.length) setStatus(""); else setStatusKey("no_results", "empty");
      if (sellerMode && customer && items.length) loadVisiblePrices();
    } catch (error) {
      if (error.name !== "AbortError") setStatus(error.status === 403 ? t("no_permission") : t("product_search_failed"), "error");
    } finally {
      if (sequence === catalogSequence) grid.setAttribute("aria-busy", "false");
    }
  }

  function applyPrices(payload) {
    currency = payload.currency || currency;
    for (const row of payload.items || []) {
      const card = [...grid.querySelectorAll(".mk-card")].find((node) => node.dataset.itemCode === row.item_code && node.querySelector("[data-card-uom]")?.value === row.uom);
      if (card) card.querySelector(".mk-card__price").textContent = `${formatMoney(row.rate)} / ${row.uom}`;
      const cartRow = cart.get(uomKey(row.item_code, row.uom));
      if (cartRow) Object.assign(cartRow, { rate: row.rate, amount: row.amount });
    }
  }

  async function loadVisiblePrices() {
    if (!sellerMode || !customer || !items.length) return;
    priceRequest?.abort();
    priceRequest = new AbortController();
    const selections = items.map((item) => ({ item_code: item.item_code, uom: item.stock_uom, qty: 1 }));
    try { applyPrices(await api.prices(customer.name, selections, priceRequest.signal)); }
    catch (error) { if (error.name !== "AbortError") setStatus(error.message, "error"); }
  }

  async function priceCard(card, item) {
    const price = card.querySelector(".mk-card__price");
    if (!customer) { price.textContent = t("select_customer_price"); return; }
    price.textContent = t("loading_price");
    try {
      applyPrices(await api.prices(customer.name, [{ item_code: item.item_code, uom: card.querySelector("[data-card-uom]").value, qty: 1 }]));
    } catch (error) { price.textContent = t("no_valid_price"); setStatus(error.message, "error"); }
  }

  function addToCart(card, item) {
    if (sellerMode && !customer) {
      setStatus(t("choose_customer_first"), "error");
      document.querySelector("#mk-customer-search")?.focus();
      return;
    }
    const uom = card.querySelector("[data-card-uom]").value;
    const uomOption = card.querySelector("[data-card-uom]").selectedOptions[0];
    const qty = Number(card.querySelector("[data-card-qty]").value);
    if (!Number.isFinite(qty) || qty <= 0) { setStatus(t("qty_positive"), "error"); return; }
    if (uomOption?.dataset.wholeNumber === "true" && !Number.isInteger(qty)) { setStatus(t("qty_whole"), "error"); return; }
    const key = uomKey(item.item_code, uom);
    const existing = cart.get(key);
    cart.set(key, {
      item_code: item.item_code, item_name: item.item_name, item_name_fa: item.item_name_fa,
      uom, qty: (existing?.qty || 0) + qty, rate: existing?.rate, amount: existing?.amount,
    });
    documentToken = null;
    renderCart();
    if (sellerMode) refreshCartPrices();
    openCart();
  }

  function cartSelections() { return [...cart.values()].map(({ item_code, uom, qty }) => ({ item_code, uom, qty })); }

  function updateCreateButtons() {
    const enabled = cart.size && (!sellerMode || customer);
    document.querySelectorAll("[data-create-document]").forEach((button) => {
      button.disabled = creating || !enabled;
      button.textContent = creating ? t(sellerMode ? "creating_invoice" : "creating_order") : t(sellerMode ? "create_invoice" : "submit_order");
    });
  }

  function renderCart() {
    if (!orderMode) return;
    document.querySelectorAll("[data-cart-count]").forEach((node) => { node.textContent = cart.size; });
    document.querySelector("[data-cart-customer]").textContent = sellerMode ? (customer ? `${t("customer_label")}: ${customer.customer_name}` : t("no_customer")) : t("signed_customer");
    const list = document.querySelector("[data-cart-items]");
    list.replaceChildren();
    for (const [key, row] of cart) {
      const article = document.createElement("article");
      article.className = "mk-cart-row";
      const heading = document.createElement("h3");
      heading.textContent = localized(row.item_name, row.item_name_fa);
      const code = document.createElement("p");
      code.textContent = `${t("article_number")}: ${row.item_code} · ${row.uom}`;
      const controls = document.createElement("div");
      const input = document.createElement("input");
      input.type = "number"; input.min = "0.01"; input.step = "any"; input.value = row.qty;
      input.setAttribute("aria-label", `${t("quantity")} ${heading.textContent}`);
      input.addEventListener("change", () => {
        const qty = Number(input.value);
        if (qty > 0 && Number.isFinite(qty)) { row.qty = qty; documentToken = null; if (sellerMode) refreshCartPrices(); }
        else input.value = row.qty;
      });
      controls.append(input);
      if (sellerMode) {
        const total = document.createElement("strong");
        total.textContent = row.amount === undefined ? "—" : formatMoney(row.amount);
        controls.append(total);
      }
      const remove = document.createElement("button");
      remove.type = "button"; remove.textContent = t("remove");
      remove.addEventListener("click", () => { cart.delete(key); documentToken = null; renderCart(); if (sellerMode) refreshCartPrices(); });
      controls.append(remove);
      article.append(heading, code, controls);
      list.append(article);
    }
    document.querySelector("[data-cart-empty]").hidden = Boolean(cart.size);
    updateCreateButtons();
  }

  async function refreshCartPrices() {
    const subtotal = document.querySelector("[data-cart-subtotal]");
    if (!sellerMode || !customer || !cart.size) { if (subtotal) subtotal.textContent = "—"; renderCart(); return; }
    try {
      const payload = await api.prices(customer.name, cartSelections());
      applyPrices(payload);
      subtotal.textContent = formatMoney(payload.subtotal);
      renderCart();
    } catch (error) { setStatus(error.message, "error"); subtotal.textContent = "—"; }
  }

  function selectCustomer(option) {
    customer = option;
    documentToken = null;
    const input = document.querySelector("#mk-customer-search");
    if (input) input.value = customerLabel(option);
    closeCustomerOptions();
    document.querySelector("[data-order-result]").hidden = true;
    renderCart(); loadVisiblePrices(); refreshCartPrices();
  }

  function customerLabel(row) {
    const parts = [row.customer_name || row.name];
    if (row.customer_number) parts.push(row.customer_number);
    if (row.name && row.name !== row.customer_name) parts.push(row.name);
    return parts.join(" — ");
  }

  function closeCustomerOptions() {
    const input = document.querySelector("#mk-customer-search");
    const list = document.querySelector("#mk-customer-options");
    if (!input || !list) return;
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    customerActiveIndex = -1;
  }

  function activateCustomerOption(index) {
    const list = document.querySelector("#mk-customer-options");
    const options = [...list.querySelectorAll('[role="option"]')];
    if (!options.length) return;
    customerActiveIndex = (index + options.length) % options.length;
    options.forEach((option, optionIndex) => option.setAttribute("aria-selected", String(optionIndex === customerActiveIndex)));
    const active = options[customerActiveIndex];
    document.querySelector("#mk-customer-search").setAttribute("aria-activedescendant", active.id);
    active.scrollIntoView({ block: "nearest" });
  }

  function renderCustomerOptions(rows) {
    const input = document.querySelector("#mk-customer-search");
    const list = document.querySelector("#mk-customer-options");
    list.replaceChildren();
    customerOptions = rows || [];
    customerActiveIndex = -1;
    for (const [index, row] of customerOptions.entries()) {
      const option = document.createElement("li");
      option.id = `mk-customer-option-${index}`;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", "false");
      option.textContent = customerLabel(row);
      option.addEventListener("pointerdown", (event) => event.preventDefault());
      option.addEventListener("click", () => selectCustomer(row));
      list.append(option);
    }
    list.hidden = !customerOptions.length;
    input.setAttribute("aria-expanded", String(Boolean(customerOptions.length)));
  }

  async function searchCustomers(value) {
    customerRequest?.abort();
    customerRequest = new AbortController();
    const searchState = document.querySelector("[data-customer-search-state]");
    searchState.hidden = false;
    searchState.textContent = t("customer_loading");
    try {
      const rows = await api.customers(value.normalize("NFC").trim(), customerRequest.signal);
      renderCustomerOptions(rows);
      searchState.textContent = rows?.length ? "" : t("no_customer_found");
      searchState.hidden = Boolean(rows?.length);
    } catch (error) {
      if (error.name !== "AbortError") {
        renderCustomerOptions([]);
        searchState.textContent = error.status === 403 ? t("no_permission") : t("customer_search_failed");
        searchState.hidden = false;
      }
    }
  }

  async function createDocument() {
    if (creating) return;
    if (sellerMode && !customer) { setStatus(t("choose_customer_first"), "error"); return; }
    if (!cart.size) { setStatus(t("empty_cart"), "error"); return; }
    creating = true;
    documentToken ||= crypto.randomUUID?.() || `${Date.now()}_${Math.random().toString(36).slice(2)}_catalog`;
    updateCreateButtons();
    try {
      const result = sellerMode ? await api.createInvoice(customer.name, cartSelections(), documentToken) : await api.createOrder(cartSelections(), documentToken);
      const box = document.querySelector("[data-order-result]");
      box.replaceChildren();
      const message = document.createElement("p");
      message.textContent = t(sellerMode ? "invoice_created" : "order_created", { name: result.name });
      box.append(message);
      if (sellerMode) {
        const link = document.createElement("a"); link.href = result.route; link.textContent = t("open_invoice"); box.append(link);
      }
      box.hidden = false;
      cart.clear(); documentToken = null; renderCart();
      setStatus(message.textContent, "success"); openCart();
    } catch (error) { setStatus(error.message, "error"); }
    finally { creating = false; updateCreateButtons(); }
  }

  document.querySelector("[data-search-form]").addEventListener("submit", (event) => { event.preventDefault(); state.search = searchInput.value.normalize("NFC").trim(); state.page = 1; loadCatalog(); });
  searchInput.addEventListener("input", debounce(() => { state.search = searchInput.value.normalize("NFC").trim(); state.page = 1; loadCatalog(); }, 350));
  document.querySelector("[data-sort]").addEventListener("change", (event) => { state.sort = event.target.value; state.page = 1; loadCatalog(); });
  document.querySelector("[data-reset-filters]").addEventListener("click", () => {
    Object.assign(state, { search: "", item_group: "", brand: "", availability: "", page: 1 });
    searchInput.value = ""; loadCatalog();
  });
  document.querySelector("[data-filter-open]").addEventListener("click", openFilters);
  document.querySelector("[data-filter-close]").addEventListener("click", closePanels);
  overlay.addEventListener("click", closePanels);
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") { closePanels(); closeCustomerOptions(); } });
  document.querySelectorAll("[data-language]").forEach((button) => button.addEventListener("click", () => { language = button.dataset.language === "fa" ? "fa" : "de"; applyLanguage(); }));

  if (orderMode) {
    document.querySelectorAll("[data-cart-open]").forEach((button) => button.addEventListener("click", openCart));
    document.querySelector("[data-cart-close]").addEventListener("click", closePanels);
    document.querySelectorAll("[data-create-document]").forEach((button) => button.addEventListener("click", createDocument));
    if (sellerMode) {
      const customerInput = document.querySelector("#mk-customer-search");
      customerInput.addEventListener("focus", () => searchCustomers(customerInput.value));
      customerInput.addEventListener("input", debounce(() => {
        customer = null;
        renderCart();
        searchCustomers(customerInput.value);
      }, 300));
      customerInput.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown") { event.preventDefault(); activateCustomerOption(customerActiveIndex + 1); }
        if (event.key === "ArrowUp") { event.preventDefault(); activateCustomerOption(customerActiveIndex - 1); }
        if (event.key === "Enter" && customerActiveIndex >= 0) { event.preventDefault(); selectCustomer(customerOptions[customerActiveIndex]); }
        if (event.key === "Escape") { event.preventDefault(); closeCustomerOptions(); }
      });
      customerInput.addEventListener("blur", () => setTimeout(closeCustomerOptions, 150));
    }
  }

  loadUrlState();
  applyLanguage();
  if (orderMode) renderCart();
  loadCatalog();
})();
