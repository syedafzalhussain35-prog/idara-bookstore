(function () {
  function classifyStatus(text) {
    var value = (text || '').trim().toLowerCase();
    if (!value) return 'isc-info';

    var positive = ['active', 'paid', 'published', 'yes', 'delivered', 'processing', 'packed', 'shipped', 'connected', 'completed'];
    var negative = ['inactive', 'unpaid', 'unpublished', 'no', 'cancelled', 'canceled', 'failed', 'error', 'missing', 'blocked'];
    var warn = ['pending', 'partial', 'partially allocated, waiting for stock', 'warning'];

    if (positive.indexOf(value) >= 0) return 'isc-positive';
    if (negative.indexOf(value) >= 0) return 'isc-negative';
    if (warn.indexOf(value) >= 0) return 'isc-warn';
    return 'isc-info';
  }

  function enhanceSidebar() {
    var modules = document.querySelectorAll('#nav-sidebar .module');
    modules.forEach(function (module, index) {
      var caption = module.querySelector('caption');
      if (!caption || caption.querySelector('.isc-app-toggle')) return;

      var current = module.classList.contains('current-app') || module.querySelector('.current-model');
      var key = 'idara.sidebar.module.' + index;
      var stored = localStorage.getItem(key);
      var collapsed = stored === null ? !current : stored === '1';

      var toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.className = 'isc-app-toggle';
      toggle.textContent = collapsed ? 'Show' : 'Hide';
      toggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');

      toggle.addEventListener('click', function () {
        module.classList.toggle('isc-collapsed');
        var nowCollapsed = module.classList.contains('isc-collapsed');
        toggle.textContent = nowCollapsed ? 'Show' : 'Hide';
        toggle.setAttribute('aria-expanded', nowCollapsed ? 'false' : 'true');
        localStorage.setItem(key, nowCollapsed ? '1' : '0');
      });

      caption.appendChild(toggle);

      if (collapsed) {
        module.classList.add('isc-collapsed');
      }
    });
  }

  function decorateStatusCells() {
    var selector = [
      '#result_list td.field-status',
      '#result_list td.field-is_active',
      '#result_list td.field-is_paid',
      '#result_list td.field-coin_status'
    ].join(',');

    var cells = document.querySelectorAll(selector);
    cells.forEach(function (cell) {
      if (cell.querySelector('.isc-status-pill')) return;
      if (cell.querySelector('img.boolean-icon')) return;
      if (cell.querySelector('a')) return;

      var text = (cell.textContent || '').trim();
      if (!text || text === '-') return;

      var pill = document.createElement('span');
      pill.className = 'isc-status-pill ' + classifyStatus(text);
      pill.textContent = text;

      cell.textContent = '';
      cell.appendChild(pill);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    enhanceSidebar();
    decorateStatusCells();
    var adminMenus = Array.prototype.slice.call(document.querySelectorAll('.idara-admin-menu'));
    adminMenus.forEach(function (menu) {
      menu.addEventListener('toggle', function () {
        if (!menu.open) return;
        adminMenus.forEach(function (other) {
          if (other !== menu) other.open = false;
        });
      });
    });
    document.addEventListener('click', function (event) {
      if (!event.target.closest('.idara-admin-menu')) {
        adminMenus.forEach(function (menu) { menu.open = false; });
      }
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') adminMenus.forEach(function (menu) { menu.open = false; });
    });

    var bookToolMenus = Array.prototype.slice.call(document.querySelectorAll('.book-tool-menu'));
    bookToolMenus.forEach(function (menu) {
      var trigger = menu.querySelector('.book-tool-trigger');
      var panel = menu.querySelector('.book-tool-menu-panel');
      if (!trigger || !panel) return;
      trigger.addEventListener('click', function () {
        var willOpen = panel.hidden;
        bookToolMenus.forEach(function (otherMenu) {
          var otherTrigger = otherMenu.querySelector('.book-tool-trigger');
          var otherPanel = otherMenu.querySelector('.book-tool-menu-panel');
          if (!otherTrigger || !otherPanel) return;
          otherPanel.hidden = true;
          otherPanel.classList.remove('is-open');
          otherTrigger.setAttribute('aria-expanded', 'false');
        });
        panel.hidden = !willOpen;
        panel.classList.toggle('is-open', willOpen);
        trigger.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
      });
    });
    document.addEventListener('click', function (event) {
      if (event.target.closest('.book-tool-menu')) return;
      bookToolMenus.forEach(function (menu) {
        var trigger = menu.querySelector('.book-tool-trigger');
        var panel = menu.querySelector('.book-tool-menu-panel');
        if (!trigger || !panel) return;
        panel.hidden = true;
        panel.classList.remove('is-open');
        trigger.setAttribute('aria-expanded', 'false');
      });
    });
    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape') return;
      bookToolMenus.forEach(function (menu) {
        var trigger = menu.querySelector('.book-tool-trigger');
        var panel = menu.querySelector('.book-tool-menu-panel');
        if (!trigger || !panel) return;
        panel.hidden = true;
        panel.classList.remove('is-open');
        trigger.setAttribute('aria-expanded', 'false');
        trigger.focus();
      });
    });
  });
})();
