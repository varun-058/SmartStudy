/* SmartStudy — Razorpay Checkout (test/live) + payment-status polling.
   Security model:
   - The amount, order id and public key come ONLY from the Django backend.
   - The browser never holds a secret and never decides that a payment succeeded:
     after Checkout's callback we send the three Razorpay fields to the backend, which verifies the signature.
   - If anything is uncertain (network loss, closed tab) we go to the result page, which asks the backend for the real status. */
(function () {
  'use strict';
  if (!window.SS) return;
  var doc = document;
  var $ = function (s, c) { return (c || doc).querySelector(s); };

  /* ---------- tiny JSON client that keeps error bodies ---------- */
  function api(url, method, body) {
    var opts = { method: method || 'GET', credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json' } };
    if (body !== undefined) { opts.headers['Content-Type'] = 'application/json'; opts.headers['X-CSRFToken'] = SS.csrf(); opts.body = JSON.stringify(body); }
    return fetch(url, opts).then(function (r) {
      return r.text().then(function (t) {
        var data = {}; try { data = t ? JSON.parse(t) : {}; } catch (e) { data = { status: 'error', message: 'Unexpected server response.' }; }
        return { ok: r.ok, code: r.status, data: data, redirected: r.redirected, url: r.url };
      });
    });
  }
  function fill(tpl, orderId) { return tpl.replace('ORDER_ID', encodeURIComponent(orderId)); }

  /* ================= Checkout page ================= */
  var root = $('[data-checkout]');
  if (root) (function () {
    var U = {
      create: root.getAttribute('data-create-url'), verify: root.getAttribute('data-verify-url'),
      cancel: root.getAttribute('data-cancel-url'), failed: root.getAttribute('data-failed-url'),
      result: root.getAttribute('data-result-url'), login: root.getAttribute('data-login-url'), course: root.getAttribute('data-course-url')
    };
    var slug = root.getAttribute('data-course-slug');
    var btn = $('#co-pay'), errBox = $('#co-error'), errText = $('#co-error-text'), stBox = $('#co-status'), stText = $('#co-status-text');
    if (!btn) return;
    var busy = false, finished = false, failedInfo = null, orderId = null;

    function showError(msg) { errText.textContent = msg; errBox.hidden = false; stBox.hidden = true; }
    function clearError() { errBox.hidden = true; }
    function showStatus(msg) { stText.textContent = msg; stBox.hidden = false; }
    function release() { busy = false; btn.disabled = false; btn.classList.remove('is-loading'); btn.innerHTML = '<i class="fa-solid fa-lock"></i> Proceed to Payment'; stBox.hidden = true; }
    function lock(label) { busy = true; btn.disabled = true; btn.classList.add('is-loading'); btn.innerHTML = '<span class="spinner"></span> ' + label; }
    function goResult(id) { window.location.href = fill(U.result, id || orderId); }

    function loadScript() {
      return new Promise(function (resolve, reject) {
        if (window.Razorpay) return resolve();
        var s = doc.createElement('script');
        s.src = 'https://checkout.razorpay.com/v1/checkout.js'; s.async = true;
        s.onload = function () { window.Razorpay ? resolve() : reject(new Error('missing')); };
        s.onerror = function () { reject(new Error('load')); };
        doc.head.appendChild(s);
      });
    }

    function onSuccess(resp) {
      finished = true;
      showStatus('Confirming your payment with SmartStudy… please don\u2019t close this page.');
      lock('Confirming…');
      api(U.verify, 'POST', {
        razorpay_order_id: resp.razorpay_order_id, razorpay_payment_id: resp.razorpay_payment_id, razorpay_signature: resp.razorpay_signature
      }).then(function (r) {
        // Only the backend's verified answer leads to the success view; the result page re-reads the real status either way.
        if (r.ok && r.data.status === 'success') window.location.href = r.data.redirect_url || fill(U.result, resp.razorpay_order_id);
        else goResult(resp.razorpay_order_id);
      }).catch(function () { goResult(resp.razorpay_order_id); }); // network problem: status is unknown, not failed
    }

    function onFailed(ev) {
      var e = (ev && ev.error) || {};
      failedInfo = { code: e.code || '', description: e.description || 'The payment could not be completed.', reason: e.reason || '' };
      showError(failedInfo.description + ' You can retry inside the payment window.');
      if (orderId) api(fill(U.failed, orderId), 'POST', failedInfo).catch(function () {});
    }

    function onDismiss() {
      if (finished) return;
      if (failedInfo) { goResult(); return; }
      showStatus('Closing checkout…');
      api(fill(U.cancel, orderId), 'POST', {}).then(function () { goResult(); }).catch(function () {
        release(); showError('Checkout was closed. If you were charged, your payment will be confirmed automatically — check My Payments before trying again.');
      });
    }

    function openSimulated(d) {
      stBox.hidden = true;
      var dlg = document.createElement('dialog');
      dlg.className = 'card';
      dlg.style.cssText = 'max-width:420px;width:92%;padding:1.5rem;border:1px solid var(--border,#e2e8f0);border-radius:12px;box-shadow:0 20px 45px rgba(0,0,0,.25);';
      var amountInr = ((Number(d.amount) || 0) / 100).toFixed(2);
      dlg.innerHTML =
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.75rem">' +
          '<strong>SmartStudy Test Checkout</strong>' +
          '<span class="badge">Simulated Mode</span>' +
        '</div>' +
        '<p class="muted" style="margin:.25rem 0 1rem;font-size:.92rem">' +
          'Razorpay placeholder keys are active, so no real charge or external API call is made.' +
        '</p>' +
        '<div style="padding:.75rem;border-radius:8px;background:var(--surface-2,#f8fafc);margin-bottom:1rem;font-size:.92rem">' +
          '<div style="font-weight:600" data-sim-course></div>' +
          '<div class="muted" style="margin-top:.25rem">Amount: ₹' + amountInr + ' (' + (d.currency || 'INR') + ')</div>' +
        '</div>' +
        '<div style="display:flex;flex-direction:column;gap:.5rem">' +
          '<button type="button" class="btn btn-primary" data-sim-ok>Simulate Payment Success</button>' +
          '<button type="button" class="btn btn-ghost" data-sim-fail>Simulate Payment Failure</button>' +
          '<button type="button" class="btn btn-ghost" data-sim-cancel>Cancel</button>' +
        '</div>';
      $('[data-sim-course]', dlg).textContent = d.course_name || d.description || 'Course Purchase';
      document.body.appendChild(dlg);

      function cleanup() {
        if (dlg.open) dlg.close();
        dlg.remove();
      }

      $('[data-sim-ok]', dlg).addEventListener('click', function () {
        cleanup();
        onSuccess({
          razorpay_order_id: d.order_id,
          razorpay_payment_id: 'pay_sim_' + Date.now(),
          razorpay_signature: 'simulated_test_signature'
        });
      });
      $('[data-sim-fail]', dlg).addEventListener('click', function () {
        cleanup();
        onFailed({ error: { code: 'SIMULATED_FAILURE', description: 'Simulated test payment failure.', reason: 'test_failure' } });
        goResult(d.order_id);
      });
      $('[data-sim-cancel]', dlg).addEventListener('click', function () {
        cleanup();
        onDismiss();
      });
      dlg.addEventListener('cancel', function (ev) {
        ev.preventDefault();
        cleanup();
        onDismiss();
      });
      dlg.showModal();
    }

    function open(d) {
      orderId = d.order_id;
      if (d.simulated_mode || !d.key_id || d.key_id.indexOf('placeholder') !== -1) {
        openSimulated(d);
        return Promise.resolve();
      }
      return loadScript().then(function () {
        var rz = new window.Razorpay({
          key: d.key_id,                       // public key id from the backend
          amount: d.amount,                    // paise, decided by the backend
          currency: d.currency,
          name: 'SmartStudy',
          description: d.description || d.course_name,
          order_id: d.order_id,
          prefill: d.prefill || {},
          theme: { color: (SS.cssVar('--primary') || '#5b4bf5') },
          modal: { ondismiss: onDismiss, confirm_close: true, escape: true },
          handler: onSuccess
        });
        rz.on('payment.failed', onFailed);
        stBox.hidden = true;
        rz.open();
      });
    }

    btn.addEventListener('click', function () {
      if (busy) return;                        // prevents duplicate orders from double-clicks
      clearError(); failedInfo = null; finished = false;
      lock('Preparing secure checkout…'); showStatus('Creating your secure order…');
      api(U.create, 'POST', { course_slug: slug }).then(function (r) {
        if (r.redirected && /login/.test(r.url)) { window.location.href = U.login; return; }
        if (r.code === 401) { window.location.href = U.login; return; }
        if (r.ok && r.data.status === 'success') return open(r.data);
        release();
        var m = r.data.message || 'We could not start the payment. Please try again.';
        if (r.data.code === 'already_enrolled') { m = 'You already own this course.'; setTimeout(function () { window.location.href = U.course; }, 1200); }
        showError(m);
      }).catch(function (e) {
        release();
        showError(e && e.message === 'load'
          ? 'Could not load Razorpay. Check your internet connection and try again.'
          : 'Network problem — nothing was charged. Please check your connection and try again.');
      });
    });
  })();

  /* ================= Payment result page: poll the backend while status is unknown ================= */
  var res = $('[data-payment-result]');
  if (res && res.getAttribute('data-pending') === '1') (function () {
    var url = res.getAttribute('data-status-url'), tries = 0, max = 20;
    var checking = $('[data-checking]', res), stuck = $('[data-stuck]', res), again = $('[data-check-again]', res);
    function poll() {
      tries++;
      api(url, 'GET').then(function (r) {
        var p = r.data && r.data.payment;
        if (r.ok && p && ['CREATED', 'PENDING'].indexOf(p.status) === -1) { window.location.reload(); return; }
        next();
      }).catch(next);
    }
    function next() {
      if (tries >= max) { if (checking) checking.hidden = true; if (stuck) stuck.hidden = false; return; }
      setTimeout(poll, 3000);
    }
    if (again) again.addEventListener('click', function () { tries = 0; if (stuck) stuck.hidden = true; if (checking) checking.hidden = false; poll(); });
    setTimeout(poll, 1500);
  })();
})();
