(() => {
  "use strict";

  const messages = {
    de: {
      skip_catalog: "Zum Katalog springen", skip_content: "Zum Inhalt springen",
      home_aria: "Moradi Food Startseite", main_navigation: "Hauptnavigation",
      catalog: "Katalog", about: "Über uns", contact: "Kontakt", language: "Sprache",
      login: "Anmelden", logout: "Abmelden", my_orders: "Meine Bestellungen",
      my_invoices: "Meine Rechnungen", desk: "Moradifood Desk",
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
      service_support: "Kontakt & Support", service_support_text: "Unser Team hilft Ihnen gerne weiter.",
      about_title: "Über uns", about_eyebrow: "Moradi Food e.U.",
      about_intro: "Lebensmittel für Gastronomie, Handel und Großverbraucher.",
      about_company_heading: "Über Moradi Food",
      about_company_text: "Moradi Food e.U. bietet ein breites Sortiment an Lebensmitteln für gewerbliche Kunden in Österreich. Unser Katalog verbindet aktuelle Produktinformationen mit einer direkten Bestellmöglichkeit für registrierte Kunden.",
      focus_heading: "Unser Fokus",
      focus_assortment_title: "Sortiment", focus_assortment_text: "Eine übersichtliche Auswahl hochwertiger Lebensmittel für den professionellen Bedarf.",
      focus_process_title: "Verlässliche Abläufe", focus_process_text: "Klare Produktinformationen und nachvollziehbare Bestellabläufe über ERPNext.",
      focus_contact_title: "Persönlicher Kontakt", focus_contact_text: "Bei Fragen zu Sortiment und Bestellung ist unser Team telefonisch erreichbar.",
      contact_heading: "Kontakt", phone_label: "Telefon", address_label: "Adresse",
      contact_note: "Wir helfen Ihnen gerne bei Fragen zu Produkten und Bestellungen.",
      about_meta: "Über Moradi Food e.U.: Lebensmittel für Gastronomie, Handel und Großverbraucher sowie Kontaktinformationen."
    },
    fa: {
      skip_catalog: "رفتن به کاتالوگ", skip_content: "رفتن به محتوای اصلی",
      home_aria: "صفحه اصلی مرادی فود", main_navigation: "ناوبری اصلی",
      catalog: "کاتالوگ", about: "درباره ما", contact: "تماس با ما", language: "زبان",
      login: "ورود", logout: "خروج", my_orders: "سفارش‌های من",
      my_invoices: "فاکتورهای من", desk: "Moradifood Desk",
      order_mode: "حالت سفارش", seller_mode: "حالت فروشنده", customer_order: "سفارش مشتری",
      select_customer: "انتخاب مشتری", customer_placeholder: "نام یا شماره مشتری",
      customer_order_hint: "انتخاب کالا و ارسال به‌صورت پیش‌نویس سفارش.",
      cart: "سبد خرید", create_invoice: "ایجاد پیش‌نویس فاکتور", submit_order: "ارسال سفارش",
      search_products: "جستجوی کالا", search_placeholder: "شماره کالا، محصول، برند یا دسته‌بندی",
      search: "جستجو", quick_categories: "دسته‌بندی‌های سریع", show_filters: "نمایش فیلترها",
      product_filters: "فیلتر محصولات", filters: "فیلترها", close_filters: "بستن فیلترها",
      categories: "دسته‌بندی‌ها", brand: "برند", all_brands: "همه برندها",
      availability: "موجودی", all: "همه", in_stock: "موجود", out_of_stock: "ناموجود",
      reset_filters: "بازنشانی فیلترها", products: "محصول", product_catalog: "کاتالوگ محصولات",
      results: "نتیجه", sort: "مرتب‌سازی", sort_by: "مرتب‌سازی بر اساس:", details: "جزئیات",
      sort_name_asc: "نام محصول الف تا ی", sort_name_desc: "نام محصول ی تا الف", article_number: "شماره کالا",
      category: "دسته‌بندی", loading: "در حال بارگذاری محصولات…", catalog_pages: "صفحه‌های کاتالوگ",
      imprint: "اطلاعات حقوقی", close_cart: "بستن سبد خرید", empty_cart: "سبد خرید خالی است.",
      subtotal: "جمع جزء", invoice_calculation_note: "مالیات و مبلغ نهایی را ERPNext در پیش‌نویس فاکتور محاسبه می‌کند.",
      customer_price_note: "قیمت، مالیات و شرایط تحویل در پیش‌نویس سفارش و سمت سرور محاسبه می‌شوند.",
      stock_details: "جزئیات انبار", uom: "واحد", quantity: "تعداد", add_to_cart: "افزودن به سبد خرید",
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
      service_catalog_text: "مجموعه متنوع محصولات غذایی باکیفیت ما را مشاهده کنید.",
      service_orders: "سفارش‌ها و فاکتورها", service_orders_text: "سفارش‌ها، فاکتورها و وضعیت ارسال را مشاهده کنید.",
      service_support: "تماس و پشتیبانی", service_support_text: "تیم ما با خوشحالی پاسخگوی شماست.",
      about_title: "درباره ما", about_eyebrow: "Moradi Food e.U.",
      about_intro: "محصولات غذایی برای رستوران‌ها، خرده‌فروشی‌ها و مصرف‌کنندگان عمده.",
      about_company_heading: "درباره Moradi Food",
      about_company_text: "Moradi Food e.U. مجموعه متنوعی از محصولات غذایی را برای مشتریان تجاری در اتریش عرضه می‌کند. کاتالوگ ما اطلاعات به‌روز محصولات را همراه با امکان ثبت مستقیم سفارش برای مشتریان ثبت‌شده ارائه می‌دهد.",
      focus_heading: "تمرکز ما",
      focus_assortment_title: "تنوع محصولات", focus_assortment_text: "مجموعه‌ای روشن و منظم از محصولات غذایی باکیفیت برای نیازهای حرفه‌ای.",
      focus_process_title: "فرایندهای قابل اعتماد", focus_process_text: "اطلاعات شفاف محصولات و روند قابل پیگیری سفارش‌ها از طریق ERPNext.",
      focus_contact_title: "ارتباط مستقیم", focus_contact_text: "تیم ما برای پاسخ به پرسش‌های مربوط به محصولات و سفارش‌ها از طریق تلفن در دسترس است.",
      contact_heading: "تماس با ما", phone_label: "تلفن", address_label: "نشانی",
      contact_note: "برای پرسش‌های مربوط به محصولات و سفارش‌ها با خوشحالی پاسخگوی شما هستیم.",
      about_meta: "درباره Moradi Food e.U.، محصولات غذایی برای مشتریان تجاری و اطلاعات تماس."
    }
  };

  function languageFromLocation() {
    return new URLSearchParams(window.location.search).get("lang") === "fa" ? "fa" : "de";
  }

  function localizedHref(href, language) {
    const url = new URL(href, window.location.origin);
    if (language === "fa") url.searchParams.set("lang", "fa");
    else url.searchParams.delete("lang");
    return `${url.pathname}${url.search}${url.hash}`;
  }

  function updateLocalizedLinks(language, root = document) {
    root.querySelectorAll("[data-localized-route]").forEach((link) => {
      const base = link.dataset.localizedRoute || link.getAttribute("href");
      link.setAttribute("href", localizedHref(base, language));
    });
    root.querySelectorAll("[data-language-field]").forEach((field) => {
      field.value = language === "fa" ? "fa" : "";
      field.disabled = language !== "fa";
    });
  }

  window.MoradiSiteI18n = { messages, languageFromLocation, updateLocalizedLinks };
})();
