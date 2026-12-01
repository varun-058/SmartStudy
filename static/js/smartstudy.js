/* SmartStudy — shared frontend behaviour (vanilla JS, no dependencies) */
(function () {
  'use strict';

  var doc = document;
  var root = doc.documentElement;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (sel, ctx) { return (ctx || doc).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); };

  var SS = window.SS = window.SS || {};

  /* ---------- CSRF + fetch helper ---------- */
  SS.csrf = function () {
    var m = $('meta[name="csrf-token"]');
    if (m && m.content) return m.content;
    var c = doc.cookie.match(/csrftoken=([^;]+)/);
    return c ? decodeURIComponent(c[1]) : '';
  };
  SS.post = function (url, data) {
    var body;
    if (data instanceof FormData) body = data;
    else { body = new FormData(); Object.keys(data || {}).forEach(function (k) { body.append(k, data[k]); }); }
    return fetch(url, { method: 'POST', headers: { 'X-CSRFToken': SS.csrf(), 'X-Requested-With': 'XMLHttpRequest' }, body: body, credentials: 'same-origin' })
      .then(function (r) {
        if (r.redirected && /login/.test(r.url)) { window.location = r.url; throw new Error('auth'); }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      });
  };

  SS.postJSON = function (url, obj) {
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': SS.csrf(), 'X-Requested-With': 'XMLHttpRequest' }, body: JSON.stringify(obj || {}), credentials: 'same-origin' })
      .then(function (r) {
        if (r.redirected && /login/.test(r.url)) { window.location = r.url; throw new Error('auth'); }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      });
  };

  /* ---------- Theme ---------- */
  function currentTheme() { return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'; }
  function applyTheme(t, persist) {
    root.setAttribute('data-theme', t);
    if (persist) { try { localStorage.setItem('ss-theme', t); } catch (e) {} }
    var meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', t === 'dark' ? '#090a17' : '#f5f6fb');
    $$('[data-theme-toggle]').forEach(function (b) { b.setAttribute('aria-pressed', t === 'dark'); b.setAttribute('aria-label', t === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'); });
    window.dispatchEvent(new CustomEvent('ss:theme', { detail: t }));
  }
  SS.theme = currentTheme;
  doc.addEventListener('click', function (e) {
    var b = e.target.closest('[data-theme-toggle]');
    if (!b) return;
    root.classList.add('theme-fade');
    applyTheme(currentTheme() === 'dark' ? 'light' : 'dark', true);
  });
  if (window.matchMedia) {
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) {
      var saved = null; try { saved = localStorage.getItem('ss-theme'); } catch (err) {}
      if (!saved) applyTheme(e.matches ? 'dark' : 'light', false);
    });
  }

  /* ---------- Off-canvas side (player curriculum, studio/admin nav) ---------- */
  doc.addEventListener('click', function (e) {
    var t = e.target.closest('[data-side-toggle]');
    if (t) { doc.body.classList.toggle('side-open'); return; }
    if (doc.body.classList.contains('side-open') && !e.target.closest('.player__side, .shell__side')) doc.body.classList.remove('side-open');
  });
  doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') doc.body.classList.remove('side-open'); });

  /* ---------- Dropdowns ---------- */
  function adjustDropdownHeight(dd) {
    var menu = $('.menu, .admin-dropdown-menu', dd);
    if (!menu) return;
    var rect = dd.getBoundingClientRect();
    var spaceBelow = window.innerHeight - rect.bottom - 16;
    if (spaceBelow > 180) {
      menu.style.maxHeight = Math.min(spaceBelow, 500) + 'px';
    } else {
      menu.style.maxHeight = 'min(70vh, 500px)';
    }
  }

  function closeDropdowns(except) {
    $$('.dropdown.is-open').forEach(function (d) {
      if (d === except) return;
      d.classList.remove('is-open');
      var t = $('[data-dropdown-toggle]', d); if (t) t.setAttribute('aria-expanded', 'false');
    });
  }
  doc.addEventListener('click', function (e) {
    var toggle = e.target.closest('[data-dropdown-toggle]');
    if (toggle) {
      var dd = toggle.closest('.dropdown');
      var open = !dd.classList.contains('is-open');
      closeDropdowns(dd);
      dd.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', open);
      if (open) adjustDropdownHeight(dd);
      return;
    }
    if (!e.target.closest('.dropdown')) closeDropdowns();
  });
  doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeDropdowns(); });
  window.addEventListener('resize', function () {
    $$('.dropdown.is-open').forEach(adjustDropdownHeight);
  });

  /* ---------- Tabs ---------- */
  $$('[data-tabs]').forEach(function (wrap) {
    var tabs = $$('[role="tab"]', wrap);
    var panels = $$('[role="tabpanel"]', wrap.parentNode);
    function select(tab) {
      tabs.forEach(function (t) { t.setAttribute('aria-selected', t === tab); t.tabIndex = t === tab ? 0 : -1; });
      panels.forEach(function (p) { p.hidden = p.id !== tab.getAttribute('aria-controls'); });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (e) {
        var n = null;
        if (e.key === 'ArrowRight') n = tabs[(i + 1) % tabs.length];
        if (e.key === 'ArrowLeft') n = tabs[(i - 1 + tabs.length) % tabs.length];
        if (n) { n.focus(); select(n); e.preventDefault(); }
      });
    });
  });

  /* ---------- Modals (native <dialog>) ---------- */
  doc.addEventListener('click', function (e) {
    var open = e.target.closest('[data-modal-open]');
    if (open) { var m = doc.getElementById(open.getAttribute('data-modal-open')); if (m && m.showModal) m.showModal(); return; }
    var close = e.target.closest('[data-modal-close]');
    if (close) { var d = close.closest('dialog'); if (d) d.close(); return; }
    if (e.target.tagName === 'DIALOG' && e.target.classList.contains('modal')) e.target.close();
  });

  /* ---------- Confirmation dialog for destructive / irreversible actions ---------- */
  var confirmDialog = null;
  function ensureConfirm() {
    if (confirmDialog) return confirmDialog;
    confirmDialog = doc.createElement('dialog');
    confirmDialog.className = 'modal';
    confirmDialog.setAttribute('aria-labelledby', 'ss-confirm-title');
    confirmDialog.innerHTML = '<div class="modal__head"><h3 id="ss-confirm-title">Please confirm</h3></div>' +
      '<div class="modal__body"><p id="ss-confirm-msg" class="mb-0"></p></div>' +
      '<div class="modal__foot"><button type="button" class="btn btn--ghost" data-c="no">Cancel</button><button type="button" class="btn btn--primary" data-c="yes">Confirm</button></div>';
    doc.body.appendChild(confirmDialog);
    return confirmDialog;
  }
  SS.confirm = function (msg, title, okLabel) {
    return new Promise(function (resolve) {
      var d = ensureConfirm();
      $('#ss-confirm-msg', d).textContent = msg;
      $('#ss-confirm-title', d).textContent = title || 'Please confirm';
      $('[data-c="yes"]', d).textContent = okLabel || 'Confirm';
      function done(v) { d.removeEventListener('click', onClick); d.removeEventListener('close', onClose); if (d.open) d.close(); resolve(v); }
      function onClick(e) { var c = e.target.getAttribute && e.target.getAttribute('data-c'); if (c) done(c === 'yes'); }
      function onClose() { done(false); }
      d.addEventListener('click', onClick); d.addEventListener('close', onClose);
      d.showModal();
    });
  };
  doc.addEventListener('click', function (e) {
    var el = e.target.closest('[data-confirm]');
    if (!el || el.__confirmed) return;
    e.preventDefault(); e.stopPropagation();
    SS.confirm(el.getAttribute('data-confirm'), el.getAttribute('data-confirm-title'), el.getAttribute('data-confirm-ok')).then(function (ok) {
      if (!ok) return;
      el.__confirmed = true;
      if (el.tagName === 'A') window.location = el.href;
      else if (el.form) { if (el.form.requestSubmit) el.form.requestSubmit(el); else el.form.submit(); }
      else el.click();
      setTimeout(function () { el.__confirmed = false; }, 50);
    });
  }, true);

  /* ---------- Toasts ---------- */
  var ICONS = { success: 'fa-circle-check', error: 'fa-circle-xmark', warning: 'fa-triangle-exclamation', info: 'fa-circle-info', debug: 'fa-circle-info' };
  function stack() {
    var s = $('.toast-stack');
    if (!s) { s = doc.createElement('div'); s.className = 'toast-stack'; s.setAttribute('aria-live', 'polite'); doc.body.appendChild(s); }
    return s;
  }
  function dismiss(t) { if (t.__gone) return; t.__gone = true; t.classList.add('is-leaving'); setTimeout(function () { t.remove(); }, 300); }
  SS.toast = function (msg, type) {
    type = type || 'info';
    var t = doc.createElement('div');
    t.className = 'toast toast--' + type; t.setAttribute('role', type === 'error' ? 'alert' : 'status');
    t.innerHTML = '<i class="fa-solid ' + (ICONS[type] || ICONS.info) + '"></i><span></span><button class="toast__close" aria-label="Dismiss">&times;</button>';
    t.children[1].textContent = msg;
    stack().appendChild(t);
    t.querySelector('.toast__close').addEventListener('click', function () { dismiss(t); });
    setTimeout(function () { dismiss(t); }, type === 'error' ? 8000 : 5000);
  };
  $$('.toast-stack .toast').forEach(function (t, i) {
    t.querySelector('.toast__close').addEventListener('click', function () { dismiss(t); });
    setTimeout(function () { dismiss(t); }, 5500 + i * 700);
  });

  /* ---------- Reveal on scroll ---------- */
  var reveals = $$('[data-reveal]');
  if (reveals.length) {
    if ('IntersectionObserver' in window && !reduceMotion) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('is-visible'); io.unobserve(en.target); } });
      }, { threshold: .12, rootMargin: '0px 0px -40px 0px' });
      reveals.forEach(function (r) { io.observe(r); });
    } else reveals.forEach(function (r) { r.classList.add('is-visible'); });
  }

  /* ---------- Animated counters ---------- */
  $$('[data-count]').forEach(function (el) {
    var target = parseFloat(el.getAttribute('data-count')) || 0;
    if (reduceMotion || target === 0) { el.textContent = el.getAttribute('data-count'); return; }
    var start = null, dur = 1100;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / dur, 1), eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased).toLocaleString();
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  });

  /* ---------- Form submit loading state (prevents double submit) ---------- */
  doc.addEventListener('submit', function (e) {
    var f = e.target;
    if (!f.matches || !f.matches('form[data-loading]') || e.defaultPrevented) return;
    var btn = e.submitter || $('button[type="submit"]', f);
    if (btn && !btn.classList.contains('is-loading')) {
      btn.classList.add('is-loading');
      btn.setAttribute('data-label', btn.innerHTML);
      btn.innerHTML = '<span class="spinner"></span> ' + (f.getAttribute('data-loading') || 'Working…');
    }
  });
  window.addEventListener('pageshow', function () {
    $$('.btn.is-loading[data-label]').forEach(function (b) { b.classList.remove('is-loading'); b.innerHTML = b.getAttribute('data-label'); });
  });

  /* ---------- Collapsible filters (mobile) ---------- */
  doc.addEventListener('click', function (e) {
    var t = e.target.closest('[data-toggle-class]');
    if (!t) return;
    var target = $(t.getAttribute('data-toggle-target'));
    if (target) { var open = target.classList.toggle(t.getAttribute('data-toggle-class')); t.setAttribute('aria-expanded', open); }
  });

  /* ---------- Copy to clipboard ---------- */
  doc.addEventListener('click', function (e) {
    var b = e.target.closest('[data-copy]');
    if (!b) return;
    var text = b.getAttribute('data-copy') === 'url' ? window.location.href : b.getAttribute('data-copy');
    (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(function () { SS.toast('Link copied to clipboard', 'success'); }, function () { SS.toast('Could not copy automatically — please copy from the address bar.', 'warning'); });
  });

  /* ---------- Data tables: sort, quick filter, client pagination ---------- */
  $$('table[data-table]').forEach(function (table) {
    var tbody = table.tBodies[0]; if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.rows);
    var size = parseInt(table.getAttribute('data-page-size'), 10) || 10;
    var page = 1, query = '';
    var wrap = table.closest('.table-wrap') || table;
    var bar = doc.createElement('div'); bar.className = 'pagination'; wrap.parentNode.insertBefore(bar, wrap.nextSibling);
    var filterInput = table.getAttribute('data-filter') ? $(table.getAttribute('data-filter')) : null;

    function visibleRows() { return rows.filter(function (r) { return !query || r.textContent.toLowerCase().indexOf(query) > -1; }); }
    function render() {
      var vis = visibleRows(), pages = Math.max(1, Math.ceil(vis.length / size));
      page = Math.min(page, pages);
      rows.forEach(function (r) { r.hidden = true; });
      vis.slice((page - 1) * size, page * size).forEach(function (r) { r.hidden = false; });
      var from = vis.length ? (page - 1) * size + 1 : 0, to = Math.min(page * size, vis.length);
      var html = '<span class="small muted">Showing ' + from + '–' + to + ' of ' + vis.length + '</span>';
      if (pages > 1) {
        html += '<div class="pagination__pages"><button class="page-btn" data-p="' + (page - 1) + '"' + (page === 1 ? ' disabled' : '') + ' aria-label="Previous page">&lsaquo;</button>';
        for (var i = 1; i <= pages; i++) html += '<button class="page-btn" data-p="' + i + '"' + (i === page ? ' aria-current="page"' : '') + '>' + i + '</button>';
        html += '<button class="page-btn" data-p="' + (page + 1) + '"' + (page === pages ? ' disabled' : '') + ' aria-label="Next page">&rsaquo;</button></div>';
      }
      bar.innerHTML = html;
    }
    bar.addEventListener('click', function (e) { var b = e.target.closest('[data-p]'); if (b && !b.disabled) { page = parseInt(b.getAttribute('data-p'), 10); render(); } });
    if (filterInput) filterInput.addEventListener('input', function () { query = filterInput.value.trim().toLowerCase(); page = 1; render(); });
    $$('th[data-sort]', table).forEach(function (th) {
      th.tabIndex = 0;
      function sort() {
        var idx = th.cellIndex, asc = th.getAttribute('aria-sort') !== 'ascending', num = th.getAttribute('data-sort') === 'num';
        $$('th', table).forEach(function (h) { h.removeAttribute('aria-sort'); });
        th.setAttribute('aria-sort', asc ? 'ascending' : 'descending');
        rows.sort(function (a, b) {
          var x = (a.cells[idx].getAttribute('data-v') || a.cells[idx].textContent).trim(), y = (b.cells[idx].getAttribute('data-v') || b.cells[idx].textContent).trim();
          if (num) { x = parseFloat(x) || 0; y = parseFloat(y) || 0; return asc ? x - y : y - x; }
          return asc ? x.localeCompare(y) : y.localeCompare(x);
        });
        rows.forEach(function (r) { tbody.appendChild(r); });
        page = 1; render();
      }
      th.addEventListener('click', sort);
      th.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sort(); } });
    });
    render();
  });

  /* ---------- Celebration (achievement / completion) ---------- */
  SS.celebrate = function () {
    if (reduceMotion) return;
    var box = doc.createElement('div'); box.className = 'confetti'; box.setAttribute('aria-hidden', 'true');
    var colors = ['#5b4bf5', '#2f6bff', '#0fb8d4', '#f5a623', '#ec4899', '#3ddc9e'];
    for (var i = 0; i < 70; i++) {
      var p = doc.createElement('i');
      p.style.left = Math.random() * 100 + '%';
      p.style.background = colors[i % colors.length];
      p.style.animationDuration = (1.8 + Math.random() * 1.8) + 's';
      p.style.animationDelay = (Math.random() * .5) + 's';
      p.style.transform = 'rotate(' + Math.random() * 360 + 'deg)';
      box.appendChild(p);
    }
    doc.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 4200);
  };

  /* ---------- Chart theming helper (Chart.js pages) ---------- */
  SS.cssVar = function (n) { return getComputedStyle(root).getPropertyValue(n).trim(); };
  SS.chartDefaults = function () {
    if (!window.Chart) return;
    Chart.defaults.font.family = SS.cssVar('--font-body') || 'sans-serif';
    Chart.defaults.color = SS.cssVar('--text-3');
    Chart.defaults.borderColor = SS.cssVar('--border');
  };
  window.addEventListener('ss:theme', function () {
    if (!window.Chart) return;
    SS.chartDefaults();
    Object.keys(Chart.instances).forEach(function (k) { var c = Chart.instances[k]; if (c.options && c.options.scales) { Object.keys(c.options.scales).forEach(function (s) { c.options.scales[s].grid = c.options.scales[s].grid || {}; c.options.scales[s].grid.color = SS.cssVar('--border'); }); } c.update(); });
  });

  /* ---------- Homepage "try it" mini challenge ---------- */
  var tryBox = $('[data-try]');
  if (tryBox) {
    var answer = tryBox.getAttribute('data-answer');
    $$('.try__opt', tryBox).forEach(function (b) {
      b.addEventListener('click', function () {
        $$('.try__opt', tryBox).forEach(function (o) { o.disabled = true; if (o.value === answer) o.classList.add('is-right'); });
        if (b.value !== answer) b.classList.add('is-wrong', 'shake');
        var rev = $('.try__reveal', tryBox); rev.classList.add('is-on');
        $('.try__verdict', tryBox).textContent = b.value === answer ? 'Nice — your instinct was right.' : 'Close — and that is exactly how learning sticks.';
      });
    });
  }

  /* ---------- Course Carousel Controller ---------- */
  function initCourseCarousels() {
    var carousels = $$('.carousel-section');
    carousels.forEach(function (section) {
      var track = $('.carousel-track', section);
      var prevBtn = $('.carousel-btn--prev', section);
      var nextBtn = $('.carousel-btn--next', section);
      if (!track) return;

      function updateButtons() {
        if (!prevBtn || !nextBtn) return;
        var maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
        if (maxScroll <= 5) {
          prevBtn.disabled = true;
          nextBtn.disabled = true;
          return;
        }
        prevBtn.disabled = track.scrollLeft <= 5;
        nextBtn.disabled = track.scrollLeft >= maxScroll - 5;
      }

      function scrollStep(dir) {
        var card = $('.carousel-item', track);
        var cardWidth = card ? card.offsetWidth + 20 : 300;
        var step = Math.max(cardWidth, Math.floor(track.clientWidth * 0.75));
        track.scrollBy({ left: dir * step, behavior: 'smooth' });
      }

      if (prevBtn) {
        prevBtn.addEventListener('click', function () { scrollStep(-1); });
      }
      if (nextBtn) {
        nextBtn.addEventListener('click', function () { scrollStep(1); });
      }

      // Keyboard navigation on track (Left and Right arrow keys)
      track.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowLeft') {
          e.preventDefault();
          scrollStep(-1);
        } else if (e.key === 'ArrowRight') {
          e.preventDefault();
          scrollStep(1);
        }
      });

      // Mouse drag-to-scroll support for desktop
      var isDown = false;
      var startX = 0;
      var scrollStart = 0;
      var moved = false;

      track.addEventListener('mousedown', function (e) {
        if (e.button !== 0) return;
        isDown = true;
        startX = e.pageX - track.offsetLeft;
        scrollStart = track.scrollLeft;
        moved = false;
      });

      window.addEventListener('mouseup', function () {
        if (!isDown) return;
        isDown = false;
        track.classList.remove('is-dragging');
      });

      track.addEventListener('mousemove', function (e) {
        if (!isDown) return;
        var x = e.pageX - track.offsetLeft;
        var walk = x - startX;
        if (Math.abs(walk) > 5) {
          moved = true;
          track.classList.add('is-dragging');
          track.scrollLeft = scrollStart - walk;
        }
      });

      // Prevent link clicks if user was dragging
      track.addEventListener('click', function (e) {
        if (moved) {
          e.preventDefault();
          e.stopPropagation();
          moved = false;
        }
      }, true);

      // Throttled scroll listener
      var scrollTicking = false;
      track.addEventListener('scroll', function () {
        if (!scrollTicking) {
          window.requestAnimationFrame(function () {
            updateButtons();
            scrollTicking = false;
          });
          scrollTicking = true;
        }
      }, { passive: true });

      // Initial check & resize listener
      updateButtons();
      window.addEventListener('resize', updateButtons);

      // Gentle auto-scroll for featured carousels when enabled
      if (section.getAttribute('data-auto-scroll') === 'true' &&
          !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches)) {
        var autoPaused = false;
        section.addEventListener('mouseenter', function () { autoPaused = true; });
        section.addEventListener('mouseleave', function () { autoPaused = false; });
        section.addEventListener('focusin', function () { autoPaused = true; });
        section.addEventListener('focusout', function () { autoPaused = false; });
        window.setInterval(function () {
          if (autoPaused || isDown || document.hidden) return;
          var maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
          if (maxScroll <= 5) return;
          if (track.scrollLeft >= maxScroll - 8) {
            track.scrollTo({ left: 0, behavior: 'smooth' });
          } else {
            scrollStep(1);
          }
        }, 6000);
      }
    });
  }

  /* ---------- Spotlight Highlights Carousel ---------- */
  function initSpotlightCarousels() {
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    $$('[data-spotlight-carousel]').forEach(function (rootEl) {
      var slides = $$('[data-spotlight-slide]', rootEl);
      var dotsWrap = $('.spotlight-dots', rootEl);
      var prevBtn = $('[data-spotlight-prev]', rootEl);
      var nextBtn = $('[data-spotlight-next]', rootEl);
      var bar = $('[data-spotlight-bar]', rootEl);
      if (!slides.length) return;

      var idx = 0;
      var paused = false;
      var timer = null;
      var dots = [];

      if (dotsWrap) {
        slides.forEach(function (_, i) {
          var d = document.createElement('button');
          d.type = 'button';
          d.className = 'spotlight-dot' + (i === 0 ? ' is-active' : '');
          d.setAttribute('aria-label', 'Go to slide ' + (i + 1));
          d.addEventListener('click', function () { goTo(i); });
          dotsWrap.appendChild(d);
          dots.push(d);
        });
      }

      function restartBar() {
        if (!bar || reduced) return;
        rootEl.classList.remove('is-playing');
        void bar.offsetWidth;
        rootEl.classList.add('is-playing');
      }

      function goTo(nextIndex) {
        idx = (nextIndex + slides.length) % slides.length;
        slides.forEach(function (s, i) { s.classList.toggle('is-active', i === idx); });
        dots.forEach(function (d, i) { d.classList.toggle('is-active', i === idx); });
        restartBar();
      }

      if (prevBtn) prevBtn.addEventListener('click', function () { goTo(idx - 1); });
      if (nextBtn) nextBtn.addEventListener('click', function () { goTo(idx + 1); });

      rootEl.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowLeft') goTo(idx - 1);
        else if (e.key === 'ArrowRight') goTo(idx + 1);
      });

      var touchX = 0;
      rootEl.addEventListener('touchstart', function (e) {
        touchX = e.touches && e.touches[0] ? e.touches[0].clientX : 0;
      }, { passive: true });
      rootEl.addEventListener('touchend', function (e) {
        if (!touchX || !e.changedTouches || !e.changedTouches[0]) return;
        var dx = e.changedTouches[0].clientX - touchX;
        if (Math.abs(dx) > 40) goTo(idx + (dx < 0 ? 1 : -1));
        touchX = 0;
      }, { passive: true });

      function setPaused(val) {
        paused = val;
        rootEl.classList.toggle('is-paused', val);
      }
      rootEl.addEventListener('mouseenter', function () { setPaused(true); });
      rootEl.addEventListener('mouseleave', function () { setPaused(false); });
      rootEl.addEventListener('focusin', function () { setPaused(true); });
      rootEl.addEventListener('focusout', function () { setPaused(false); });

      if (!reduced && slides.length > 1) {
        rootEl.classList.add('is-playing');
        timer = window.setInterval(function () {
          if (!paused && !document.hidden) goTo(idx + 1);
        }, 5500);
      }
    });
  }

  initCourseCarousels();
  initSpotlightCarousels();

  applyTheme(currentTheme(), false);
  root.classList.add('ss-ready');
})();
