(() => {
  "use strict";

  const METHOD_ROOT = "/api/method/moradi_custom.catalog.api.";
  const csrfToken = document.querySelector('meta[name="x-frappe-csrf-token"]')?.content || "";

  function serverMessage(payload, fallback) {
    if (payload?.message && typeof payload.message === "string") return payload.message;
    try {
      const messages = JSON.parse(payload?._server_messages || "[]");
      if (messages.length) {
        const parsed = JSON.parse(messages[0]);
        return parsed.message || fallback;
      }
    } catch (_error) {
      // Frappe may return no structured message for rejected requests.
    }
    return fallback;
  }

  async function request(method, { params = {}, post = false, signal } = {}) {
    const clean = Object.fromEntries(
      Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== "")
    );
    const options = { method: post ? "POST" : "GET", credentials: "same-origin", signal };
    let url = `${METHOD_ROOT}${method}`;
    if (post) {
      options.headers = {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Frappe-CSRF-Token": csrfToken,
      };
      options.body = new URLSearchParams(clean);
    } else {
      const query = new URLSearchParams(clean).toString();
      if (query) url += `?${query}`;
    }

    let response;
    try {
      response = await fetch(url, options);
    } catch (error) {
      if (error.name === "AbortError") throw error;
      throw new Error("Der Server ist derzeit nicht erreichbar.");
    }

    let payload = {};
    try {
      payload = await response.json();
    } catch (_error) {
      throw new Error("Die Serverantwort konnte nicht verarbeitet werden.");
    }
    if (!response.ok || payload.exc_type) {
      const error = new Error(serverMessage(payload, "Die Anfrage konnte nicht ausgeführt werden."));
      error.status = response.status;
      error.excType = payload.exc_type || "";
      throw error;
    }
    return payload.message;
  }

  window.MoradiCatalogAPI = Object.freeze({
    publicCatalog: (params, signal) => request("get_public_catalog", { params, signal }),
    salesCatalog: (params, signal) => request("get_sales_catalog", { params, signal }),
    customers: (search, signal) => request("search_customers", { params: { search }, signal }),
    prices: (customer, items, signal) =>
      request("get_sales_prices", {
        post: true,
        params: { customer, items: JSON.stringify(items) },
        signal,
      }),
    createInvoice: (customer, items, idempotencyToken) =>
      request("create_draft_sales_invoice", {
        post: true,
        params: {
          customer,
          items: JSON.stringify(items),
          idempotency_token: idempotencyToken,
        },
      }),
    createOrder: (items, idempotencyToken) =>
      request("create_draft_sales_order", {
        post: true,
        params: {
          items: JSON.stringify(items),
          idempotency_token: idempotencyToken,
        },
      }),
  });
})();
