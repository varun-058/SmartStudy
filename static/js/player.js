/* SmartStudy learning player — Learn by Trying (prediction + follow-up), activities, hints, completion */
(function () {
  'use strict';
  var root = document.querySelector('[data-player]');
  if (!root || !window.SS) return;
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  function node(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }

  /* ---------- Learn by Trying: prediction ---------- */
  var intro = $('[data-intro]');
  var lock = $('[data-lock]');
  function unlock(scroll) {
    if (!lock) return;
    lock.classList.remove('is-locked');
    if (scroll) lock.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  if (intro) {
    var form = $('[data-intro-form]', intro), res = $('[data-intro-result]', intro);
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var btn = $('button[type="submit"]', form); btn.disabled = true;
      SS.post(intro.getAttribute('data-url'), { prediction: form.prediction.value }).then(function (d) {
        form.hidden = true;
        res.classList.remove('feedback--ok', 'feedback--bad', 'feedback--info');
        res.classList.add('is-on', d.is_match ? 'feedback--ok' : 'feedback--info');
        $('i', res).className = 'fa-solid ' + (d.is_match ? 'fa-circle-check' : 'fa-circle-info');
        $('[data-intro-title]', res).textContent = d.is_match ? 'Nice — your prediction matches.' : 'Prediction saved.';
        $('[data-intro-text]', res).textContent = d.feedback || 'Now read the explanation and compare it with what you expected.';
        unlock(true);
      }).catch(function () { btn.disabled = false; SS.toast('Could not save your prediction. Please try again.', 'error'); });
    });
    var skip = $('[data-intro-skip]', intro);
    if (skip) skip.addEventListener('click', function () { unlock(true); });
  }

  /* ---------- Learn by Trying: follow-up after the explanation ---------- */
  var fu = $('[data-followup]');
  if (fu) {
    var fuForm = $('form', fu), fuRes = $('[data-followup-result]', fu);
    fuForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var v = fuForm.followup_answer.value.trim(); if (!v) { fuForm.followup_answer.focus(); return; }
      var btn = $('button[type="submit"]', fuForm); btn.disabled = true;
      SS.post(fu.getAttribute('data-url'), { followup_answer: v }).then(function (d) {
        fuRes.className = 'feedback is-on ' + (d.is_correct ? 'feedback--ok' : 'feedback--info');
        $('i', fuRes).className = 'fa-solid ' + (d.is_correct ? 'fa-circle-check' : 'fa-circle-info');
        $('b', fuRes).textContent = d.understanding_improved ? 'Your thinking improved' : (d.is_correct ? 'Correct' : 'Keep going');
        $('p', fuRes).textContent = d.feedback + (d.initial_prediction ? '\nBefore: "' + d.initial_prediction + '"  →  Now: "' + d.followup_answer + '"' : '');
        btn.disabled = false; btn.textContent = 'Update my answer';
      }).catch(function () { btn.disabled = false; SS.toast('Could not save your answer.', 'error'); });
    });
  }

  /* ---------- Activities ---------- */
  $$('[data-activity]').forEach(function (act) {
    var type = act.getAttribute('data-type');
    var isCode = type === 'CODE' || type === 'CODE_RUN';
    var hintBtn = $('[data-hint-btn]', act), submitBtn = $('[data-submit]', act);
    if (!submitBtn) return;
    var fb = $('[data-feedback]', act), term = $('[data-terminal]', act), extra = $('[data-extra]', act);
    var hintsBox = $('[data-hints]', act), hintList = $('[data-hint-list]', act), steps = $$('.hint-steps i', act);
    var hintsUsed = 0, hintBusy = false, startedAt = Date.now();
    var code = $('[data-code]', act);

    if (code) {
      code.addEventListener('keydown', function (e) {
        if (e.key === 'Tab') {
          e.preventDefault();
          var s = code.selectionStart, en = code.selectionEnd;
          code.value = code.value.substring(0, s) + '    ' + code.value.substring(en);
          code.selectionStart = code.selectionEnd = s + 4;
        }
      });
      var reset = $('[data-reset]', act);
      if (reset) reset.addEventListener('click', function () { code.value = code.getAttribute('data-initial') || ''; term.hidden = true; });
    }

    hintBtn.addEventListener('click', function () {
      if (hintBusy || hintsUsed >= 5) return;
      hintBusy = true;
      var level = hintsUsed + 1;
      SS.post(act.getAttribute('data-hint-url'), { level: level }).then(function (d) {
        hintsUsed = level;
        hintsBox.hidden = false;
        steps.forEach(function (s, i) { s.classList.toggle('on', i < hintsUsed); });
        var item = node('div', 'hint-item'); item.appendChild(node('b', null, d.level_title)); item.appendChild(document.createTextNode(d.hint));
        hintList.appendChild(item);
        if (hintsUsed >= 5) { hintBtn.disabled = true; hintBtn.textContent = 'No more hints'; }
        else hintBtn.innerHTML = '<i class="fa-regular fa-lightbulb"></i> Another hint (' + hintsUsed + '/5 used)';
      }).catch(function () { SS.toast('Could not load a hint right now.', 'error'); }).then(function () { hintBusy = false; });
    });

    function showFeedback(kind, title, text) {
      fb.className = 'feedback is-on feedback--' + kind;
      $('i', fb).className = 'fa-solid ' + (kind === 'ok' ? 'fa-circle-check' : 'fa-circle-xmark');
      $('b', fb).textContent = title;
      $('p', fb).textContent = text || '';
    }

    /* test cases, rubric, explanation and suggestion returned by the backend */
    function renderExtra(d) {
      if (!extra) return;
      extra.textContent = '';
      var any = false;
      var tcs = d.test_case_results || [];
      if (tcs.length) {
        any = true;
        var pass = tcs.filter(function (t) { return t.passed === true || t.is_passed === true || t.success === true; }).length;
        extra.appendChild(node('div', 'small', 'Test cases: ' + pass + ' of ' + tcs.length + ' passed')).style.fontWeight = '700';
        tcs.forEach(function (t, i) {
          var ok = t.passed === true || t.is_passed === true || t.success === true;
          var row = node('div', 'tc-row ' + (ok ? 'is-ok' : 'is-bad'));
          row.appendChild(node('i', 'fa-solid ' + (ok ? 'fa-circle-check' : 'fa-circle-xmark')));
          var label = t.name || t.label || ('Test ' + (i + 1)) + (t.is_hidden ? ' (hidden)' : '');
          row.appendChild(node('span', 'grow', label));
          var detail = t.message || t.error || '';
          if (!ok && !t.is_hidden && t.expected !== undefined) detail = 'expected ' + JSON.stringify(t.expected) + (t.actual !== undefined ? ', got ' + JSON.stringify(t.actual) : '');
          if (detail) row.appendChild(node('span', 'xs muted', String(detail).slice(0, 140)));
          extra.appendChild(row);
        });
      }
      var rb = d.rubric_breakdown || {};
      var keys = Object.keys(rb);
      if (keys.length) {
        any = true;
        var wrap = node('div', 'row row--wrap'); wrap.style.gap = '.4rem'; wrap.appendChild(node('span', 'small', 'Rubric:')).style.fontWeight = '700';
        keys.forEach(function (k) { var v = rb[k]; wrap.appendChild(node('span', 'badge', k.replace(/_/g, ' ') + ': ' + (typeof v === 'object' ? JSON.stringify(v) : v))); });
        extra.appendChild(wrap);
      }
      if (d.complete_explanation) {
        any = true;
        var det = node('details'); det.open = true; det.appendChild(node('summary', 'small', 'Full explanation'));
        var p = node('p', 'small mb-0 mt-1', d.complete_explanation); p.style.whiteSpace = 'pre-wrap'; det.appendChild(p); extra.appendChild(det);
      }
      var rec = d.adaptive_recommendation;
      var recText = rec && (typeof rec === 'string' ? rec : (rec.message || rec.reason || rec.recommendation || rec.explanation));
      if (recText) { any = true; var r = node('div', 'small muted'); r.appendChild(node('i', 'fa-solid fa-wand-magic-sparkles')); r.appendChild(document.createTextNode(' ' + recText)); extra.appendChild(r); }
      if (d.attempt_number) { any = true; extra.appendChild(node('div', 'xs muted', 'Attempt #' + d.attempt_number + (d.is_retry ? ' (retry)' : ''))); }
      extra.hidden = !any;
    }

    // Ordering steps: drag-and-drop (mouse) + arrow buttons (keyboard / touch)
    if (type === 'ORDER_STEPS') {
      var orderList = $('.order-list', act);
      if (orderList) {
        var dragItem = null;
        $$('.order-item', orderList).forEach(function (item) {
          item.addEventListener('dragstart', function (e) {
            dragItem = item;
            e.dataTransfer.effectAllowed = 'move';
            try { e.dataTransfer.setData('text/plain', item.getAttribute('data-step')); } catch (err) { }
            item.classList.add('is-dragging');
          });
          item.addEventListener('dragend', function () { item.classList.remove('is-dragging'); dragItem = null; });
          item.addEventListener('dragover', function (e) {
            if (!dragItem || dragItem === item) return;
            e.preventDefault();
            var rect = item.getBoundingClientRect();
            var next = (e.clientY - rect.top) / (rect.bottom - rect.top) > 0.5;
            orderList.insertBefore(dragItem, next ? item.nextSibling : item);
          });
        });
        orderList.addEventListener('click', function (e) {
          var b = e.target.closest('[data-move]'); if (!b) return;
          var li = b.closest('.order-item'), up = b.getAttribute('data-move') === 'up';
          var sib = up ? li.previousElementSibling : li.nextElementSibling;
          if (!sib) return;
          orderList.insertBefore(li, up ? sib : sib.nextSibling);
          b.focus();
        });
      }
    }

    function collect() {
      var data = { hints_viewed: hintsUsed, response_time: Math.round((Date.now() - startedAt) / 1000) };
      if (isCode) { data.code = code.value; return data; }
      if (type === 'MATCHING') {
        var matchObj = {};
        $$('.matching-select', act).forEach(function (sel) { matchObj[sel.getAttribute('data-left')] = sel.value; });
        data.answer = JSON.stringify(matchObj);
        return data;
      }
      if (type === 'ORDER_STEPS') {
        data.answer = JSON.stringify($$('.order-item', act).map(function (it) { return it.getAttribute('data-step'); }));
        return data;
      }
      var radio = $('input[type="radio"]:checked', act);
      var field = $('[name="answer"]', act);
      data.answer = radio ? radio.value : (field ? field.value : '');
      return data;
    }

    submitBtn.addEventListener('click', function () {
      if (type === 'MATCHING' && $$('.matching-select', act).some(function (s) { return !s.value; })) {
        showFeedback('bad', 'Match every item', 'Choose a partner for each item, then check your answer.');
        return;
      }
      var data = collect();
      if (!isCode && !String(data.answer || '').trim()) { showFeedback('bad', 'Add an answer first', 'Choose an option or type your answer, then check it.'); return; }
      if (isCode && !String(data.code || '').trim()) { showFeedback('bad', 'Nothing to run', 'Write some code first.'); return; }
      var label = submitBtn.innerHTML;
      submitBtn.disabled = true; submitBtn.innerHTML = '<span class="spinner"></span> ' + (isCode ? 'Running…' : 'Checking…');
      if (isCode) { term.hidden = false; term.innerHTML = '<div class="skeleton skeleton--line" style="width:60%"></div><div class="skeleton skeleton--line" style="width:40%"></div>'; }
      SS.post(act.getAttribute('data-submit-url'), data).then(function (d) {
        if (isCode) {
          term.textContent = '';
          var any = false;
          if (d.stdout) { term.appendChild(node('div', 'out', d.stdout)); any = true; }
          if (d.stderr) { term.appendChild(node('div', 'err', d.stderr)); any = true; }
          if (!any) term.textContent = '(no output)';
        }
        if (d.is_correct) {
          showFeedback('ok', 'Correct' + (d.score ? ' · +' + d.score + ' pts' : ''), d.feedback);
          act.classList.add('is-solved');
          submitBtn.innerHTML = '<i class="fa-solid fa-rotate-right"></i> ' + (isCode ? 'Run again' : 'Check again');
        } else {
          showFeedback('bad', 'Not yet' + (d.score ? ' · ' + d.score + ' pts' : ''), d.feedback);
          fb.classList.remove('shake'); void fb.offsetWidth; fb.classList.add('shake');
          submitBtn.innerHTML = '<i class="fa-solid fa-rotate-right"></i> Try again';
        }
        renderExtra(d);
      }).catch(function () {
        submitBtn.innerHTML = label;
        showFeedback('bad', 'Something went wrong', 'We could not check that. Please try again.');
        if (term) term.hidden = true;
      }).then(function () { submitBtn.disabled = false; });
    });
  });

  /* ---------- Focus Mode (Distraction-Free Learning) ---------- */
  var focusBtn = document.getElementById('focus-mode-btn');
  if (focusBtn) {
    try {
      if (localStorage.getItem('smartstudy_player_focus') === '1') {
        root.classList.add('is-focus-mode');
        focusBtn.classList.add('is-active');
        focusBtn.innerHTML = '<i class="fa-solid fa-compress"></i>';
      }
    } catch (e) { }

    focusBtn.addEventListener('click', function () {
      var isFocus = root.classList.toggle('is-focus-mode');
      focusBtn.classList.toggle('is-active', isFocus);
      focusBtn.innerHTML = '<i class="fa-solid ' + (isFocus ? 'fa-compress' : 'fa-expand') + '"></i>';
      try {
        localStorage.setItem('smartstudy_player_focus', isFocus ? '1' : '0');
      } catch (e) { }
      SS.toast(isFocus ? 'Focus mode enabled (sidebar hidden).' : 'Focus mode disabled.', 'info');
    });
  }

  /* ---------- Curriculum Sidebar Lesson Search Filter ---------- */
  var sideSearch = $('.side-search');
  if (sideSearch) {
    sideSearch.addEventListener('input', function () {
      var q = sideSearch.value.trim().toLowerCase();
      var details = $$('details.side-mod');
      details.forEach(function (det) {
        var lessons = $$('.side-lesson', det);
        var matchCount = 0;
        lessons.forEach(function (l) {
          var title = (l.textContent || '').toLowerCase();
          var matches = !q || title.indexOf(q) !== -1;
          l.style.display = matches ? 'flex' : 'none';
          if (matches) matchCount++;
        });
        if (q) {
          det.open = matchCount > 0;
          det.style.display = matchCount > 0 ? '' : 'none';
        } else {
          det.style.display = '';
          det.open = det.hasAttribute('data-active-module');
        }
      });
    });
  }

  /* ---------- Learning Tools Tab Switching ---------- */
  var toolTabs = $$('[data-tool-tab]');
  var toolPanels = $$('[data-tool-panel]');
  toolTabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      var target = tab.getAttribute('data-tool-tab');
      toolTabs.forEach(function (t) { t.classList.toggle('is-active', t === tab); });
      toolPanels.forEach(function (p) {
        p.classList.toggle('is-active', p.getAttribute('data-tool-panel') === target);
      });
    });
  });

  /* ---------- Auto-scroll current lesson into view in sidebar ---------- */
  var curLesson = $('.side-lesson.is-current');
  if (curLesson) {
    setTimeout(function () {
      try {
        curLesson.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      } catch (e) { }
    }, 200);
  }

  /* ---------- Lesson Completion Toggle (AJAX + graceful fallback) ---------- */
  var completeForm = $('[data-complete-form]');
  if (completeForm) {
    completeForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var btn = $('button[type="submit"]', completeForm);
      if (!btn || btn.disabled) return;
      var actionInput = $('input[name="action"]', completeForm);
      var currentAction = actionInput ? actionInput.value : 'toggle';
      btn.disabled = true;
      var originalHtml = btn.innerHTML;
      btn.innerHTML = '<span class="spinner"></span> Saving…';

      var toggleUrl = completeForm.getAttribute('action');
      SS.post(toggleUrl, { action: currentAction }).then(function (d) {
        var isDone = d.is_completed;
        if (actionInput) actionInput.value = isDone ? 'incomplete' : 'complete';
        if (isDone) {
          btn.className = 'btn btn--soft';
          btn.innerHTML = '<i class="fa-solid fa-circle-check mr-1" style="color:var(--success)"></i> Completed <span class="xs opacity-75">(Mark Incomplete)</span>';
          btn.title = 'Click to mark incomplete';
        } else {
          btn.className = 'btn btn--success';
          btn.innerHTML = '<i class="fa-solid fa-check mr-1"></i> Mark as Complete';
          btn.title = 'Click to mark complete';
        }

        var pct = Math.round(d.progress_percentage || 0);
        $$('[data-progress-bar]').forEach(function (b) { b.style.setProperty('--w', pct + '%'); });
        $$('[data-progress-text]').forEach(function (t) { t.textContent = pct + '%'; });

        $$('[data-completed-count]').forEach(function (el) { el.textContent = d.completed_lessons != null ? d.completed_lessons : '0'; });
        $$('[data-remaining-count]').forEach(function (el) {
          var rem = (d.total_lessons || 0) - (d.completed_lessons || 0);
          el.textContent = Math.max(0, rem);
        });

        var lessonId = root.getAttribute('data-lesson-id');
        var sideLink = $('[data-lesson-link="' + lessonId + '"]');
        if (sideLink) {
          sideLink.classList.toggle('is-done', isDone);
          var mark = $('.mark', sideLink);
          if (mark) {
            mark.className = 'mark ' + (isDone ? 'is-done' : 'is-pending');
            mark.innerHTML = isDone ? '<i class="fa-solid fa-check"></i>' : '<i class="fa-regular fa-circle"></i>';
          }
        }

        var badge = $('[data-done-badge]');
        if (badge) badge.hidden = !isDone;

        if (d.course_completed) {
          SS.celebrate();
          SS.toast('Congratulations! Course completed! Your certificate is ready.', 'success');
        } else {
          SS.toast(isDone ? 'Lesson marked as complete! Progress updated.' : 'Lesson marked as incomplete.', isDone ? 'success' : 'info');
        }
      }).catch(function () {
        SS.toast('Could not update lesson progress.', 'error');
        btn.innerHTML = originalHtml;
      }).then(function () {
        btn.disabled = false;
      });
    });
  }

  /* Legacy data-complete support */
  var completeBtn = $('[data-complete]');
  if (completeBtn && !completeForm) completeBtn.addEventListener('click', function () {
    completeBtn.disabled = true;
    var old = completeBtn.innerHTML;
    completeBtn.innerHTML = '<span class="spinner"></span> Saving…';
    SS.post(root.getAttribute('data-complete-url'), {}).then(function (d) {
      completeBtn.classList.remove('btn--success'); completeBtn.classList.add('btn--soft');
      completeBtn.innerHTML = '<i class="fa-solid fa-check"></i> Completed';
      var link = $('[data-lesson-link="' + root.getAttribute('data-lesson-id') + '"]'); if (link) link.classList.add('is-done');
      var badge = $('[data-done-badge]'); if (badge) badge.hidden = false;
      var pct = Math.round(d.progress_percentage || 0);
      var bar = $('[data-progress-bar]'); if (bar) bar.style.setProperty('--w', pct + '%');
      var txt = $('[data-progress-text]'); if (txt) txt.textContent = pct + '%';
      if (d.course_completed) { SS.celebrate(); SS.toast('Course complete! Your certificate is ready under My Certificates.', 'success'); }
      else { SS.toast('Lesson complete — nice work.', 'success'); }
      var next = root.getAttribute('data-next-url');
      if (next && !d.course_completed) setTimeout(function () { window.location = next; }, 1100);
    }).catch(function () {
      completeBtn.disabled = false; completeBtn.innerHTML = old;
      SS.toast('Could not save your progress. Please try again.', 'error');
    });
  });

  /* ---------- Video Player: Position Tracking, Resuming, Speed Controls & Error Handling ---------- */
  var video = document.getElementById('lesson-video');
  if (video) (function () {
    var videoProgressUrl = root.getAttribute('data-video-progress-url');
    var initialPosition = parseInt(root.getAttribute('data-initial-position') || '0', 10);
    var resumeBtn = document.getElementById('btn-resume-video');
    var curTimeEl = document.getElementById('v-cur-time');
    var durTimeEl = document.getElementById('v-dur-time');
    var errorOverlay = document.getElementById('video-error');
    var speedBtns = $$('.btn-speed');

    function formatTime(secs) {
      if (isNaN(secs) || secs < 0) return '0:00';
      var m = Math.floor(secs / 60);
      var s = Math.floor(secs % 60);
      return m + ':' + (s < 10 ? '0' : '') + s;
    }

    // Restore saved playback speed
    try {
      var savedSpeed = localStorage.getItem('smartstudy_video_speed');
      if (savedSpeed) {
        var rate = parseFloat(savedSpeed);
        if (rate >= 0.5 && rate <= 2.5) {
          video.playbackRate = rate;
          speedBtns.forEach(function (b) {
            b.classList.toggle('is-active', parseFloat(b.getAttribute('data-speed')) === rate);
          });
        }
      }
    } catch (e) { }

    // Speed button handlers
    speedBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        var rate = parseFloat(b.getAttribute('data-speed'));
        if (isNaN(rate)) return;
        video.playbackRate = rate;
        speedBtns.forEach(function (btn) { btn.classList.toggle('is-active', btn === b); });
        try {
          localStorage.setItem('smartstudy_video_speed', rate.toString());
        } catch (e) { }
        SS.toast('Playback speed: ' + rate + 'x', 'info');
      });
    });

    // Time & duration updates
    video.addEventListener('loadedmetadata', function () {
      if (durTimeEl && video.duration) {
        durTimeEl.textContent = formatTime(video.duration);
      }
      // If position > 5s and user has not resumed yet, prompt / resume
      if (initialPosition > 5 && video.duration && initialPosition < video.duration - 5) {
        if (resumeBtn) {
          resumeBtn.addEventListener('click', function () {
            video.currentTime = initialPosition;
            video.play();
            resumeBtn.hidden = true;
            SS.toast('Resumed video from ' + formatTime(initialPosition), 'info');
          });
        }
      } else if (resumeBtn) {
        resumeBtn.hidden = true;
      }
    });

    video.addEventListener('timeupdate', function () {
      if (curTimeEl) curTimeEl.textContent = formatTime(video.currentTime);
      if (durTimeEl && video.duration && durTimeEl.textContent === '--:--') {
        durTimeEl.textContent = formatTime(video.duration);
      }
    });

    // Error handling
    video.addEventListener('error', function () {
      if (errorOverlay) errorOverlay.hidden = false;
    });

    // Periodic position sync to Django backend (every 5 seconds while playing)
    var lastSavedPos = initialPosition;
    var syncTimer = null;

    function savePosition() {
      if (!videoProgressUrl) return;
      var curPos = Math.floor(video.currentTime);
      if (Math.abs(curPos - lastSavedPos) < 3) return; // Skip trivial delta
      lastSavedPos = curPos;

      SS.post(videoProgressUrl, { position: curPos }).catch(function () { });
    }

    video.addEventListener('play', function () {
      if (syncTimer) clearInterval(syncTimer);
      syncTimer = setInterval(savePosition, 5000);
      if (resumeBtn) resumeBtn.hidden = true;
    });

    video.addEventListener('pause', function () {
      if (syncTimer) clearInterval(syncTimer);
      savePosition();
    });

    video.addEventListener('ended', function () {
      if (syncTimer) clearInterval(syncTimer);
      savePosition();
    });

    window.addEventListener('beforeunload', function () {
      savePosition();
    });
  })();

})();
