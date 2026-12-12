(function () {
  var config = document.currentScript;
  if (!config || document.documentElement.dataset.idaraOrderAlertsReady === "true") return;
  document.documentElement.dataset.idaraOrderAlertsReady = "true";

  var pollUrl = config.dataset.pollUrl;
  var storageKey = "idara.admin.last-order-id.v1." + (config.dataset.userId || "staff");
  var cursor = null;
  var timer = null;
  var stack = document.createElement("section");
  stack.className = "idara-order-alert-stack";
  stack.setAttribute("aria-label", "New order alerts");
  stack.setAttribute("aria-live", "polite");
  stack.setAttribute("aria-relevant", "additions");
  document.body.appendChild(stack);

  try {
    var storedCursor = window.localStorage.getItem(storageKey);
    if (storedCursor !== null && /^\d+$/.test(storedCursor)) cursor = storedCursor;
  } catch (error) {
    // Keep alerts working for this page even when browser storage is disabled.
  }

  function saveCursor(value) {
    cursor = String(value || 0);
    try {
      window.localStorage.setItem(storageKey, cursor);
    } catch (error) {
      // The in-memory cursor still prevents duplicate alerts until this page closes.
    }
  }

  function showOrder(order) {
    var card = document.createElement("article");
    card.className = "idara-order-alert";

    var heading = document.createElement("div");
    heading.className = "idara-order-alert-heading";

    var title = document.createElement("strong");
    title.textContent = "New order #" + order.id;

    var dismiss = document.createElement("button");
    dismiss.type = "button";
    dismiss.className = "idara-order-alert-dismiss";
    dismiss.setAttribute("aria-label", "Dismiss new order alert");
    dismiss.textContent = "\u00d7";
    dismiss.addEventListener("click", function () {
      card.remove();
    });

    heading.appendChild(title);
    heading.appendChild(dismiss);

    var customer = document.createElement("p");
    customer.className = "idara-order-alert-customer";
    customer.textContent = order.customer || "Customer";

    var meta = document.createElement("p");
    meta.className = "idara-order-alert-meta";
    var amount = Number(order.amount);
    var formattedAmount = Number.isFinite(amount)
      ? new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(amount)
      : "\u20b9" + order.amount;
    meta.textContent = formattedAmount + " \u00b7 " + (order.paid ? "Paid" : "Payment pending");

    var footer = document.createElement("div");
    footer.className = "idara-order-alert-footer";

    var time = document.createElement("time");
    time.className = "idara-order-alert-time";
    var created = new Date(order.created_at);
    time.textContent = Number.isNaN(created.getTime())
      ? "Just now"
      : created.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

    var link = document.createElement("a");
    link.className = "idara-order-alert-link";
    link.href = order.url;
    link.textContent = "View order";

    footer.appendChild(time);
    footer.appendChild(link);
    card.appendChild(heading);
    card.appendChild(customer);
    card.appendChild(meta);
    card.appendChild(footer);
    stack.appendChild(card);

    while (stack.children.length > 5) stack.firstElementChild.remove();
  }

  function scheduleNextPoll() {
    window.clearTimeout(timer);
    timer = window.setTimeout(poll, 20000);
  }

  function poll() {
    if (document.visibilityState === "hidden") {
      scheduleNextPoll();
      return;
    }

    var url = new URL(pollUrl, window.location.origin);
    if (cursor !== null) url.searchParams.set("after_id", cursor);

    window.fetch(url.toString(), {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then(function (response) {
        if (!response.ok) throw new Error("Order alert poll failed.");
        return response.json();
      })
      .then(function (data) {
        if (cursor === null) {
          saveCursor(data.cursor);
          return;
        }

        (data.orders || []).forEach(showOrder);
        saveCursor(data.cursor);
      })
      .catch(function () {
        // Retry on the next interval; admin pages should remain usable if polling is unavailable.
      })
      .finally(scheduleNextPoll);
  }

  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") {
      window.clearTimeout(timer);
      poll();
    }
  });

  poll();
})();
