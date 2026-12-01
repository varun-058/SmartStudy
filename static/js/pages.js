/* SmartStudy — page modules for planner, leaderboard, flashcards, peer review.
   Every module activates only when its root element exists. All data comes from the Django JSON APIs. */
(function () {
  'use strict';
  if (!window.SS) return;
  var doc = document;
  var $ = function (s, c) { return (c || doc).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || doc).querySelectorAll(s)); };

  function getJSON(url) {
    return fetch(url, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }
  function el(tag, cls, text) { var n = doc.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function withId(tpl, id) { return tpl.replace('/0/', '/' + id + '/'); }

  /* ================= Planner ================= */
  var pp = $('[data-page="planner"]');
  if (pp) (function () {
    var U = {
      weekly: pp.getAttribute('data-weekly-url'),
      daily: pp.getAttribute('data-daily-url'),
      create: pp.getAttribute('data-create-url'),
      update: pp.getAttribute('data-update-url'),
      toggle: pp.getAttribute('data-toggle-url'),
      del: pp.getAttribute('data-delete-url'),
      goalGet: pp.getAttribute('data-goal-get-url'),
      goalSet: pp.getAttribute('data-goal-set-url'),
      sessionStatus: pp.getAttribute('data-session-status-url'),
      sessionStart: pp.getAttribute('data-session-start-url'),
      sessionPause: pp.getAttribute('data-session-pause-url'),
      sessionResume: pp.getAttribute('data-session-resume-url'),
      sessionEnd: pp.getAttribute('data-session-end-url'),
      log: pp.getAttribute('data-log-url'),
      flashcardStats: pp.getAttribute('data-flashcard-stats-url'),
      createRevTask: pp.getAttribute('data-create-revision-task-url')
    };
    function pad(n) { return (n < 10 ? '0' : '') + n; }
    function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
    function parse(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
    function fmtTime(s) {
      var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
      if (h > 0) return pad(h) + ':' + pad(m) + ':' + pad(sec);
      return pad(m) + ':' + pad(sec);
    }

    var todayIso = iso(new Date());
    var anchor = new Date(), selected = iso(new Date());
    var weekEl = $('#pl-week'), err = $('#pl-error');
    if ($('#pl-date')) $('#pl-date').value = selected;

    var currentStatusFilter = 'ALL';
    var currentSortBy = 'DUE_DATE';
    var rawTasks = [];

    function loadWeek() {
      err.hidden = true;
      getJSON(U.weekly + '?start_date=' + iso(anchor)).then(function (d) {
        var w = d.weekly_plan || d.plan || d;
        $('#pl-range').textContent = parse(w.week_start).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }) + ' – ' + parse(w.week_end).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
        weekEl.textContent = '';
        w.days.forEach(function (day) {
          var b = el('button', 'plan-day' + (day.is_today ? ' is-today' : '') + (day.date === selected ? ' is-selected' : ''));
          b.type = 'button'; b.setAttribute('role', 'listitem');
          b.setAttribute('aria-pressed', day.date === selected);
          b.appendChild(el('span', 'plan-day__name', day.day_name));
          b.appendChild(el('span', 'plan-day__num', String(parse(day.date).getDate())));
          var meta = el('span', 'plan-day__meta', day.task_count ? day.completed_count + '/' + day.task_count + ' done' : 'free');
          b.appendChild(meta);
          var bar = el('span', 'plan-day__bar'); var f = el('span');
          f.style.width = (day.task_count ? Math.round(100 * day.completed_count / day.task_count) : 0) + '%';
          bar.appendChild(f); b.appendChild(bar);
          b.addEventListener('click', function () {
            selected = day.date;
            if ($('#pl-date')) $('#pl-date').value = selected;
            loadWeek();
          });
          weekEl.appendChild(b);
        });
        loadDay();
      }).catch(function () { weekEl.textContent = ''; err.hidden = false; });
    }

    var TYPE_ICON = { LESSON: 'lightbulb', PRACTICE: 'flask', REVISION: 'rotate', ASSIGNMENT: 'file-pen', READING: 'book-open', CUSTOM: 'star' };

    function renderTasks() {
      var box = $('#pl-tasks');
      if (!box) return;
      box.textContent = '';

      var filtered = rawTasks.filter(function (t) {
        if (currentStatusFilter === 'PENDING') return !t.is_completed;
        if (currentStatusFilter === 'COMPLETED') return t.is_completed;
        return true;
      });

      var priorityRank = { HIGH: 3, MEDIUM: 2, LOW: 1 };
      filtered.sort(function (a, b) {
        if (currentSortBy === 'PRIORITY') {
          var prA = priorityRank[a.priority] || 2, prB = priorityRank[b.priority] || 2;
          if (prB !== prA) return prB - prA;
          return (a.due_date || '9999').localeCompare(b.due_date || '9999');
        } else {
          var dComp = (a.due_date || '9999').localeCompare(b.due_date || '9999');
          if (dComp !== 0) return dComp;
          return (priorityRank[b.priority] || 2) - (priorityRank[a.priority] || 2);
        }
      });

      var emptyEl = $('#pl-empty');
      if (emptyEl) emptyEl.hidden = filtered.length > 0;

      filtered.forEach(function (t) {
        var row = el('div', 'todo' + (t.is_completed ? ' is-done' : ''));
        row.style.cssText = 'cursor:default;align-items:flex-start;gap:.75rem;padding:.75rem';

        var cb = el('input'); cb.type = 'checkbox'; cb.checked = t.is_completed;
        cb.setAttribute('aria-label', 'Mark "' + t.title + '" complete');
        cb.style.cssText = 'width:20px;height:20px;accent-color:var(--primary);flex:none;margin-top:2px';
        cb.addEventListener('change', function () {
          cb.disabled = true;
          SS.post(withId(U.toggle, t.id), {}).then(function (r) {
            if (r.is_completed) SS.toast('Task complete — nice work!', 'success');
            loadWeek();
          }).catch(function () {
            cb.disabled = false; cb.checked = !cb.checked;
            SS.toast('Could not update the task.', 'error');
          });
        });

        var icon = el('i', 'fa-solid fa-' + (TYPE_ICON[t.task_type] || 'star') + ' muted');
        icon.style.marginTop = '4px';

        var info = el('span', 'grow');
        var topRow = el('div', 'row row--wrap', null);
        topRow.style.cssText = 'gap:.5rem;align-items:center';

        var title = el('strong', 'todo__title', t.title);
        topRow.appendChild(title);

        var pCls = t.priority === 'HIGH' ? 'badge--danger' : (t.priority === 'LOW' ? 'badge--info' : 'badge--warning');
        var pBadge = el('span', 'badge badge--sm ' + pCls, t.priority ? t.priority.charAt(0) + t.priority.slice(1).toLowerCase() : 'Medium');
        topRow.appendChild(pBadge);

        if (t.due_date) {
          var isOverdue = !t.is_completed && t.due_date < todayIso;
          var dueBadge = el('span', 'xs ' + (isOverdue ? 'badge badge--sm badge--danger' : 'muted'),
            (isOverdue ? 'Overdue: ' : 'Due: ') + t.due_date);
          topRow.appendChild(dueBadge);
        }
        info.appendChild(topRow);

        if (t.description) {
          var desc = el('div', 'small muted mt-1', t.description);
          info.appendChild(desc);
        }

        var metaParts = [t.task_type_display || t.task_type, (t.estimated_minutes || 20) + ' min'];
        if (t.course_title) metaParts.push(t.course_title);
        var sub = el('div', 'xs muted mt-1', metaParts.join(' · '));
        info.appendChild(sub);

        // Action buttons: Edit and Delete
        var actions = el('div', 'row', null);
        actions.style.cssText = 'gap:.25rem;flex:none;align-items:center';

        var editBtn = el('button', 'btn btn--icon btn--ghost');
        editBtn.type = 'button'; editBtn.style.cssText = 'width:32px;min-height:32px;padding:0';
        editBtn.setAttribute('aria-label', 'Edit "' + t.title + '"');
        editBtn.appendChild(el('i', 'fa-solid fa-pen-to-square'));
        editBtn.addEventListener('click', function () { openEditTask(t); });

        var del = el('button', 'btn btn--icon btn--ghost');
        del.type = 'button'; del.style.cssText = 'width:32px;min-height:32px;padding:0';
        del.setAttribute('aria-label', 'Delete "' + t.title + '"');
        del.appendChild(el('i', 'fa-solid fa-trash'));
        del.addEventListener('click', function () {
          SS.confirm('Delete "' + t.title + '"?', 'Delete task', 'Delete').then(function (ok) {
            if (ok) SS.post(withId(U.del, t.id), {}).then(loadWeek).catch(function () { SS.toast('Could not delete.', 'error'); });
          });
        });

        actions.appendChild(editBtn);
        actions.appendChild(del);

        row.appendChild(cb);
        row.appendChild(icon);
        row.appendChild(info);
        row.appendChild(actions);
        box.appendChild(row);
      });
    }

    function loadDay() {
      getJSON(U.daily + '?date=' + selected).then(function (d) {
        var p = d.plan || d.daily_plan || d;
        rawTasks = p.tasks || [];

        $('#pl-day-label').textContent = parse(selected).toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric' });
        $('#pl-day-count').textContent = p.completed_tasks + ' / ' + p.total_tasks;
        var pr = $('#pl-day-progress');
        if (pr) {
          pr.setAttribute('aria-valuenow', Math.round(p.completion_percentage || 0));
          var barSpan = $('span', pr);
          if (barSpan) barSpan.style.setProperty('--w', (p.completion_percentage || 0) + '%');
        }

        renderTasks();

        // Daily Goals Progress Display
        var g = p.goal_progress;
        if (g) {
          var targetMin = g.target_study_minutes != null ? g.target_study_minutes : (g.target_minutes != null ? g.target_minutes : 30);
          var actualMin = g.actual_study_minutes != null ? g.actual_study_minutes : (g.actual_minutes != null ? g.actual_minutes : 0);
          var targetLessons = g.target_lessons != null ? g.target_lessons : 1;
          var actualLessons = g.actual_lessons != null ? g.actual_lessons : 0;
          var isMet = g.all_targets_met != null ? g.all_targets_met : g.is_goal_met;
          var timePct = g.study_time_percentage != null ? g.study_time_percentage : Math.min(100, Math.round(100 * actualMin / (targetMin || 1)));
          var lessonPct = g.lessons_percentage != null ? g.lessons_percentage : Math.min(100, Math.round(100 * actualLessons / (targetLessons || 1)));

          if ($('#pl-goal-date-label')) $('#pl-goal-date-label').textContent = '(' + parse(selected).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }) + ')';
          if ($('#pl-goal-time-stat')) $('#pl-goal-time-stat').textContent = actualMin + ' / ' + targetMin + ' min';
          if ($('#pl-goal-time-bar')) {
            $('#pl-goal-time-bar').setAttribute('aria-valuenow', timePct);
            var sp = $('span', $('#pl-goal-time-bar'));
            if (sp) sp.style.setProperty('--w', timePct + '%');
          }
          if ($('#pl-goal-time-hint')) $('#pl-goal-time-hint').textContent = timePct + '% of daily study time target reached';

          if ($('#pl-goal-lessons-stat')) $('#pl-goal-lessons-stat').textContent = actualLessons + ' / ' + targetLessons + ' lesson' + (targetLessons === 1 ? '' : 's');
          if ($('#pl-goal-lessons-bar')) {
            $('#pl-goal-lessons-bar').setAttribute('aria-valuenow', lessonPct);
            var spL = $('span', $('#pl-goal-lessons-bar'));
            if (spL) spL.style.setProperty('--w', lessonPct + '%');
          }
          if ($('#pl-goal-lessons-hint')) $('#pl-goal-lessons-hint').textContent = lessonPct + '% of daily lessons target reached';

          var gBadge = $('#pl-goal-badge');
          if (gBadge) {
            if (isMet) {
              gBadge.className = 'badge badge--success badge--sm';
              gBadge.innerHTML = '<i class="fa-solid fa-check"></i> Goal Achieved!';
            } else {
              gBadge.className = 'badge badge--secondary badge--sm';
              gBadge.textContent = 'In Progress';
            }
          }

          if ($('#pl-target-min')) $('#pl-target-min').value = targetMin;
          if ($('#pl-target-lessons')) $('#pl-target-lessons').value = targetLessons;
        }
      }).catch(function () { err.hidden = false; });
    }

    // Filter status buttons
    $$('.pl-filter-status').forEach(function (btn) {
      btn.addEventListener('click', function () {
        $$('.pl-filter-status').forEach(function (b) {
          b.classList.remove('is-active', 'btn--soft');
          b.classList.add('btn--ghost');
        });
        btn.classList.add('is-active', 'btn--soft');
        btn.classList.remove('btn--ghost');
        currentStatusFilter = btn.getAttribute('data-status');
        renderTasks();
      });
    });

    // Sort select
    var sortSel = $('#pl-sort-select');
    if (sortSel) {
      sortSel.addEventListener('change', function () {
        currentSortBy = sortSel.value;
        renderTasks();
      });
    }

    // Goal Form toggle & submit
    var goalForm = $('#pl-goal-form');
    var goalEditBtn = $('#pl-goal-edit-btn');
    var goalCancelBtn = $('#pl-goal-cancel-btn');
    if (goalEditBtn && goalForm) {
      goalEditBtn.addEventListener('click', function () {
        goalForm.style.display = goalForm.style.display === 'none' ? 'block' : 'none';
      });
    }
    if (goalCancelBtn && goalForm) {
      goalCancelBtn.addEventListener('click', function () {
        goalForm.style.display = 'none';
      });
    }
    if (goalForm) {
      goalForm.addEventListener('submit', function (e) {
        e.preventDefault();
        var targetMin = parseInt($('#pl-target-min').value, 10) || 30;
        var targetLessons = parseInt($('#pl-target-lessons').value, 10) || 1;
        SS.postJSON(U.goalSet, {
          date: selected,
          target_study_minutes: targetMin,
          target_lessons: targetLessons
        }).then(function (r) {
          if (r.status === 'success') {
            SS.toast('Daily study goal updated!', 'success');
            goalForm.style.display = 'none';
            loadDay();
          } else {
            SS.toast(r.message || 'Could not update daily goal.', 'error');
          }
        }).catch(function () {
          SS.toast('Error updating daily goal.', 'error');
        });
      });
    }

    // Edit Task Dialog
    var editDialog = $('#pl-edit-dialog');
    var editForm = $('#pl-edit-form');
    function openEditTask(t) {
      if (!editDialog) return;
      $('#pl-edit-id').value = t.id;
      $('#pl-edit-title').value = t.title || '';
      $('#pl-edit-desc').value = t.description || '';
      $('#pl-edit-priority').value = t.priority || 'MEDIUM';
      $('#pl-edit-due').value = t.due_date || '';
      $('#pl-edit-type').value = t.task_type || 'LESSON';
      $('#pl-edit-min').value = t.estimated_minutes || 20;
      if ($('#pl-edit-course')) $('#pl-edit-course').value = t.course_id || '';
      if (typeof editDialog.showModal === 'function') {
        editDialog.showModal();
      } else {
        editDialog.setAttribute('open', '');
      }
    }
    function closeEditTask() {
      if (!editDialog) return;
      if (typeof editDialog.close === 'function') {
        editDialog.close();
      } else {
        editDialog.removeAttribute('open');
      }
    }
    if ($('#pl-edit-close')) $('#pl-edit-close').addEventListener('click', closeEditTask);
    if ($('#pl-edit-cancel')) $('#pl-edit-cancel').addEventListener('click', closeEditTask);
    if (editForm) {
      editForm.addEventListener('submit', function (e) {
        e.preventDefault();
        var id = $('#pl-edit-id').value;
        var data = {
          title: $('#pl-edit-title').value.trim(),
          description: $('#pl-edit-desc').value.trim(),
          priority: $('#pl-edit-priority').value,
          due_date: $('#pl-edit-due').value || null,
          task_type: $('#pl-edit-type').value,
          estimated_minutes: parseInt($('#pl-edit-min').value, 10) || 20,
          course_id: $('#pl-edit-course').value || null
        };
        if (!data.title) {
          SS.toast('Task title is required.', 'warning');
          return;
        }
        SS.postJSON(withId(U.update, id), data).then(function (r) {
          if (r.status === 'success') {
            closeEditTask();
            SS.toast('Task updated successfully.', 'success');
            loadWeek();
          } else {
            SS.toast(r.message || 'Could not update task.', 'error');
          }
        }).catch(function () {
          SS.toast('Error saving task edits.', 'error');
        });
      });
    }

    // Week navigation buttons
    $('#pl-prev').addEventListener('click', function () { anchor.setDate(anchor.getDate() - 7); loadWeek(); });
    $('#pl-next').addEventListener('click', function () { anchor.setDate(anchor.getDate() + 7); loadWeek(); });
    $('#pl-today').addEventListener('click', function () { anchor = new Date(); selected = iso(anchor); if ($('#pl-date')) $('#pl-date').value = selected; loadWeek(); });
    $('#pl-retry').addEventListener('click', loadWeek);

    // Create Task form
    $('#pl-form').addEventListener('submit', function (e) {
      e.preventDefault();
      var title = $('#pl-title').value.trim();
      if (!title) { $('#pl-title').focus(); SS.toast('Give the task a title.', 'warning'); return; }
      var desc = $('#pl-desc') ? $('#pl-desc').value.trim() : '';
      var prio = $('#pl-priority') ? $('#pl-priority').value : 'MEDIUM';
      var due = $('#pl-due') ? $('#pl-due').value : '';
      var taskType = $('#pl-type') ? $('#pl-type').value : 'LESSON';
      var mins = $('#pl-min') ? $('#pl-min').value : 25;
      var courseId = $('#pl-course') ? $('#pl-course').value : null;

      SS.postJSON(U.create, {
        title: title,
        description: desc,
        priority: prio,
        due_date: due || null,
        task_type: taskType,
        estimated_minutes: mins,
        scheduled_date: selected,
        course_id: courseId || null
      }).then(function (r) {
        if (r.status !== 'success') throw new Error(r.message || 'Failed');
        $('#pl-title').value = '';
        if ($('#pl-desc')) $('#pl-desc').value = '';
        SS.toast('Task added.', 'success');
        loadWeek();
      }).catch(function (err) {
        SS.toast(err.message || 'Could not add the task.', 'error');
      });
    });

    /* ================= Study Timer (Backend Session State Machine) ================= */
    var activeSessionId = null;
    var timerElapsedSeconds = 0;
    var timerInterval = null;
    var tmDisplay = $('#tm-display');
    var tmBadge = $('#tm-status-badge');
    var tmCourseWrap = $('#tm-course-wrap');
    var tmStart = $('#tm-start');
    var tmPause = $('#tm-pause');
    var tmResume = $('#tm-resume');
    var tmStop = $('#tm-stop');
    var tmTodayTotal = $('#tm-today-total');
    var tmActiveCourseLabel = $('#tm-active-course-label');

    function updateTimerUI(status, elapsed, courseTitle, todayMins) {
      if (tmDisplay) tmDisplay.textContent = fmtTime(elapsed || 0);
      if (tmTodayTotal) tmTodayTotal.textContent = (todayMins || 0) + ' min';

      if (status === 'ACTIVE') {
        if (tmBadge) { tmBadge.className = 'badge badge--primary badge--dot'; tmBadge.textContent = 'Active'; }
        if (tmStart) tmStart.style.display = 'none';
        if (tmPause) tmPause.style.display = 'inline-flex';
        if (tmResume) tmResume.style.display = 'none';
        if (tmStop) tmStop.style.display = 'inline-flex';
        if (tmCourseWrap) tmCourseWrap.style.display = 'none';
        if (tmActiveCourseLabel) tmActiveCourseLabel.textContent = courseTitle ? 'Studying: ' + courseTitle : 'General Study';
      } else if (status === 'PAUSED') {
        if (tmBadge) { tmBadge.className = 'badge badge--warning badge--dot'; tmBadge.textContent = 'Paused'; }
        if (tmStart) tmStart.style.display = 'none';
        if (tmPause) tmPause.style.display = 'none';
        if (tmResume) tmResume.style.display = 'inline-flex';
        if (tmStop) tmStop.style.display = 'inline-flex';
        if (tmCourseWrap) tmCourseWrap.style.display = 'none';
        if (tmActiveCourseLabel) tmActiveCourseLabel.textContent = courseTitle ? 'Paused: ' + courseTitle : 'Paused';
      } else {
        if (tmBadge) { tmBadge.className = 'badge badge--secondary badge--dot'; tmBadge.textContent = 'Idle'; }
        if (tmStart) tmStart.style.display = 'inline-flex';
        if (tmPause) tmPause.style.display = 'none';
        if (tmResume) tmResume.style.display = 'none';
        if (tmStop) tmStop.style.display = 'none';
        if (tmCourseWrap) tmCourseWrap.style.display = 'block';
        if (tmActiveCourseLabel) tmActiveCourseLabel.textContent = '';
      }
    }

    function syncSessionStatus() {
      getJSON(U.sessionStatus).then(function (d) {
        if (d.has_active_session && d.session) {
          activeSessionId = d.session.id;
          timerElapsedSeconds = d.session.elapsed_seconds || 0;
          var status = d.session.status;
          updateTimerUI(status, timerElapsedSeconds, d.session.course_title, d.today_study_minutes);

          clearInterval(timerInterval);
          if (status === 'ACTIVE') {
            timerInterval = setInterval(function () {
              timerElapsedSeconds++;
              if (tmDisplay) tmDisplay.textContent = fmtTime(timerElapsedSeconds);
            }, 1000);
          }
        } else {
          activeSessionId = null;
          timerElapsedSeconds = 0;
          clearInterval(timerInterval);
          updateTimerUI('IDLE', 0, '', d.today_study_minutes);
        }
      }).catch(function () { });
    }

    if (tmStart) {
      tmStart.addEventListener('click', function () {
        var courseId = $('#tm-course') ? $('#tm-course').value : null;
        SS.postJSON(U.sessionStart, { course_id: courseId || null }).then(function (r) {
          if (r.status === 'success') {
            SS.toast('Study timer started!', 'success');
            syncSessionStatus();
          } else {
            SS.toast(r.message || 'Could not start session.', 'error');
          }
        }).catch(function () {
          SS.toast('Error starting session.', 'error');
        });
      });
    }

    if (tmPause) {
      tmPause.addEventListener('click', function () {
        SS.postJSON(U.sessionPause, { session_id: activeSessionId }).then(function (r) {
          if (r.status === 'success') {
            SS.toast('Session paused.', 'info');
            syncSessionStatus();
          } else {
            SS.toast(r.message || 'Could not pause session.', 'error');
          }
        }).catch(function () {
          SS.toast('Error pausing session.', 'error');
        });
      });
    }

    if (tmResume) {
      tmResume.addEventListener('click', function () {
        SS.postJSON(U.sessionResume, { session_id: activeSessionId }).then(function (r) {
          if (r.status === 'success') {
            SS.toast('Session resumed!', 'success');
            syncSessionStatus();
          } else {
            SS.toast(r.message || 'Could not resume session.', 'error');
          }
        }).catch(function () {
          SS.toast('Error resuming session.', 'error');
        });
      });
    }

    if (tmStop) {
      tmStop.addEventListener('click', function () {
        SS.confirm('End and record your study session?', 'End Session', 'End & Save').then(function (ok) {
          if (ok) {
            SS.postJSON(U.sessionEnd, { session_id: activeSessionId }).then(function (r) {
              if (r.status === 'success') {
                clearInterval(timerInterval);
                SS.toast('Study session recorded! Logged ' + r.duration_minutes + ' minutes.', 'success');
                syncSessionStatus();
                loadDay();
              } else {
                SS.toast(r.message || 'Could not end session.', 'error');
              }
            }).catch(function () {
              SS.toast('Error ending session.', 'error');
            });
          }
        });
      });
    }

    function loadFlashcardRevisionStats() {
      if (!U.flashcardStats) return;
      getJSON(U.flashcardStats).then(function (d) {
        var countEl = $('#pl-rev-count');
        if (countEl && d.status === 'success') {
          var count = d.due_today_count || 0;
          countEl.textContent = count;
        }
      }).catch(function () { });
    }

    var addRevTaskBtn = $('#pl-add-rev-task-btn');
    if (addRevTaskBtn && U.createRevTask) {
      addRevTaskBtn.addEventListener('click', function () {
        addRevTaskBtn.disabled = true;
        SS.postJSON(U.createRevTask, {}).then(function (res) {
          addRevTaskBtn.disabled = false;
          if (res.status === 'success') {
            SS.toast(res.message, 'success');
            loadDay(selected);
            loadWeek();
            loadFlashcardRevisionStats();
          } else {
            SS.toast(res.message || 'Could not add task', 'error');
          }
        }).catch(function () {
          addRevTaskBtn.disabled = false;
          SS.toast('Network error adding revision task', 'error');
        });
      });
    }

    loadWeek();
    syncSessionStatus();
    loadFlashcardRevisionStats();
  })();

  /* ================= Leaderboard ================= */
  var lb = $('[data-page="leaderboard"]');
  if (lb) (function () {
    var me = lb.getAttribute('data-me'), base = lb.getAttribute('data-portfolio-base');
    var urls = { weekly: lb.getAttribute('data-weekly-url'), consistency: lb.getAttribute('data-consistency-url'), achievements: lb.getAttribute('data-achievements-url') };
    function draw(box, rows) {
      box.textContent = '';
      if (!rows.length) { var e = el('div', 'empty'); e.style.padding = '1.5rem'; e.appendChild(el('p', 'mb-0', 'No one has earned a place here yet. Be the first!')); box.appendChild(e); return; }
      rows.forEach(function (r) {
        var row = el('div', 'lb-row' + (r.username === me ? ' is-me' : ''));
        row.appendChild(el('span', 'lb-rank' + (r.rank <= 3 ? ' top' : ''), String(r.rank)));
        var av = el('span', 'avatar', (r.display_name || r.username).slice(0, 2)); row.appendChild(av);
        var info = el('span', 'grow'); var a = el('a', null, r.display_name); a.href = base.replace('USERNAME', encodeURIComponent(r.username)); a.style.fontWeight = '700'; info.appendChild(a);
        if (r.username === me) info.appendChild(el('span', 'badge badge--primary', 'You')); info.lastChild.style.marginLeft = '.5rem';
        info.appendChild(el('div', 'xs muted', 'Level ' + r.level + ' · ' + r.metric_label)); row.appendChild(info);
        row.appendChild(el('strong', 'stat__value', String(r.score))); box.appendChild(row);
      });
    }
    $$('[data-board]', lb).forEach(function (box) {
      getJSON(urls[box.getAttribute('data-board')] + '?limit=20').then(function (d) { draw(box, d.leaderboard || []); })
        .catch(function () { box.textContent = 'Could not load this leaderboard.'; });
    });
    var opt = $('#lb-optin');
    if (opt) opt.addEventListener('change', function () {
      SS.post(lb.getAttribute('data-toggle-url'), {}).then(function (d) {
        opt.checked = d.opt_in_leaderboard; $('#lb-optin-text').textContent = d.opt_in_leaderboard ? "You're visible to other learners." : "You're hidden from leaderboards.";
        SS.toast(d.opt_in_leaderboard ? 'You are now on the leaderboards.' : 'You are hidden from leaderboards.', 'success');
        setTimeout(function () { location.reload(); }, 600);
      }).catch(function () { opt.checked = !opt.checked; SS.toast('Could not update.', 'error'); });
    });
  })();

  /* ================= Flashcard manager ================= */
  var fp = $('[data-page="flashcards"]');
  if (fp) (function () {
    var U = {
      deck: fp.getAttribute('data-deck-create-url'),
      add: fp.getAttribute('data-card-add-url'),
      upd: fp.getAttribute('data-card-update-url'),
      del: fp.getAttribute('data-card-delete-url'),
      delDeck: fp.getAttribute('data-deck-delete-url'),
      personalCreate: fp.getAttribute('data-personal-card-create-url')
    };
    var cardDlg = $('#card-dialog'), deckDlg = $('#deck-dialog'), pcdDlg = $('#personal-card-dialog');
    function reload() { location.reload(); }
    function fail(m) { SS.toast(m || 'Something went wrong. Please try again.', 'error'); }

    // Reset personal card modal when opened fresh
    var openPersonalBtn = $('[data-modal-open="personal-card-dialog"]');
    if (openPersonalBtn) {
      openPersonalBtn.addEventListener('click', function () {
        if ($('#pcd-card-id')) $('#pcd-card-id').value = '';
        if ($('#pcd-t')) $('#pcd-t').textContent = 'New Personal Flashcard';
        if ($('#pcd-front')) $('#pcd-front').value = '';
        if ($('#pcd-back')) $('#pcd-back').value = '';
        if ($('#pcd-topic')) $('#pcd-topic').value = '';
        if ($('#pcd-code')) $('#pcd-code').value = '';
        if ($('#pcd-hint')) $('#pcd-hint').value = '';
      });
    }

    var personalForm = $('#personal-card-form');
    if (personalForm) {
      personalForm.addEventListener('submit', function (e) {
        e.preventDefault();
        var front = $('#pcd-front').value.trim();
        var back = $('#pcd-back').value.trim();
        if (!front || !back) {
          SS.toast('Question and Answer are required.', 'warning');
          return;
        }
        var btn = $('#pcd-save-btn');
        btn.disabled = true;
        var cardId = $('#pcd-card-id').value;
        var url = cardId ? withId(U.upd, cardId) : U.personalCreate;
        var payload = {
          front: front,
          back: back,
          course_id: $('#pcd-course').value || null,
          topic: $('#pcd-topic').value.trim(),
          code_snippet: $('#pcd-code').value.trim(),
          hint: $('#pcd-hint').value.trim()
        };
        SS.postJSON(url, payload).then(function (r) {
          if (r.status === 'success') {
            SS.toast(cardId ? 'Flashcard updated!' : 'Personal flashcard created!', 'success');
            reload();
          } else {
            btn.disabled = false;
            fail(r.message);
          }
        }).catch(function () {
          btn.disabled = false;
          fail();
        });
      });
    }

    $('#deck-form').addEventListener('submit', function (e) {
      e.preventDefault();
      var t = $('#dk-title').value.trim(); if (!t) { $('#dk-title').focus(); return; }
      SS.postJSON(U.deck, { title: t, description: $('#dk-desc').value, course_id: $('#dk-course').value || null, is_public: $('#dk-public').checked })
        .then(function (r) { if (r.status === 'success') { SS.toast('Deck created.', 'success'); reload(); } else fail(r.message); }).catch(function () { fail(); });
    });
    function openCard(deckId, card) {
      $('#cd-deck').value = deckId || ''; $('#cd-card').value = card ? card.id : '';
      $('#cd-t').textContent = card ? 'Edit card' : 'Add card';
      $('#cd-front').value = card ? card.front : ''; $('#cd-back').value = card ? card.back : ''; $('#cd-code').value = card ? card.code : ''; $('#cd-hint').value = card ? card.hint : '';
      cardDlg.showModal(); $('#cd-front').focus();
    }
    doc.addEventListener('click', function (e) {
      var add = e.target.closest('[data-add-card]'); if (add) { openCard(add.getAttribute('data-add-card'), null); return; }
      var edit = e.target.closest('[data-edit-card]');
      if (edit) {
        var c = edit.closest('[data-card]');
        var cardId = c.getAttribute('data-card');
        var front = c.getAttribute('data-front') || '';
        var back = c.getAttribute('data-back') || '';
        var topic = c.getAttribute('data-topic') || '';
        var code = c.getAttribute('data-code') || '';
        var hint = c.getAttribute('data-hint') || '';

        if (pcdDlg) {
          $('#pcd-card-id').value = cardId;
          $('#pcd-t').textContent = 'Edit Personal Flashcard';
          $('#pcd-front').value = front;
          $('#pcd-back').value = back;
          $('#pcd-topic').value = topic;
          $('#pcd-code').value = code;
          $('#pcd-hint').value = hint;
          pcdDlg.showModal();
          $('#pcd-front').focus();
          return;
        }

        openCard(null, { id: cardId, front: front, back: back, code: code, hint: hint });
        return;
      }
      var dc = e.target.closest('[data-delete-card]');
      if (dc) { SS.confirm('Delete this card? It will also be removed from your revision schedule.', 'Delete card', 'Delete').then(function (ok) { if (ok) SS.postJSON(withId(U.del, dc.getAttribute('data-delete-card')), {}).then(reload).catch(function () { fail(); }); }); return; }
      var dd = e.target.closest('[data-delete-deck]');
      if (dd) { SS.confirm('Delete the deck "' + dd.getAttribute('data-name') + '" and all of its cards?', 'Delete deck', 'Delete').then(function (ok) { if (ok) SS.postJSON(withId(U.delDeck, dd.getAttribute('data-delete-deck')), {}).then(reload).catch(function () { fail(); }); }); }
    });
    if ($('#card-form')) {
      $('#card-form').addEventListener('submit', function (e) {
        e.preventDefault();
        var front = $('#cd-front').value.trim(), back = $('#cd-back').value.trim();
        if (!front || !back) { SS.toast('Both the front and the back are required.', 'warning'); return; }
        var payload = { front: front, back: back, code_snippet: $('#cd-code').value, hint: $('#cd-hint').value };
        var id = $('#cd-card').value, url = id ? withId(U.upd, id) : withId(U.add, $('#cd-deck').value);
        var btn = $('#cd-save'); btn.disabled = true;
        SS.postJSON(url, payload).then(function (r) { if (r.status === 'success') { SS.toast('Card saved.', 'success'); reload(); } else { btn.disabled = false; fail(r.message); } })
          .catch(function () { btn.disabled = false; fail(); });
      });
    }
  })();

  /* ================= Peer review ================= */
  var pr = $('[data-page="peer-review"]');
  if (pr) (function () {
    function showErr(form, msg) { var b = $('[data-error]', form); b.textContent = msg; b.hidden = !msg; }
    $$('[data-peer-submit]', pr).forEach(function (f) {
      f.addEventListener('submit', function (e) {
        e.preventDefault(); showErr(f, '');
        var content = f.content.value.trim(); if (!content) { showErr(f, 'Write your submission first.'); return; }
        var btn = $('button[type="submit"]', f); btn.disabled = true;
        SS.postJSON(f.getAttribute('data-url'), { content: content, attachment_url: f.attachment_url.value.trim() }).then(function (r) { SS.toast(r.message || 'Submitted.', 'success'); setTimeout(function () { location.reload(); }, 700); })
          .catch(function () { btn.disabled = false; showErr(f, 'Could not submit. Make sure your work meets the minimum length.'); });
      });
    });
    $$('[data-peer-eval]', pr).forEach(function (f) {
      f.addEventListener('submit', function (e) {
        e.preventDefault(); showErr(f, '');
        var fb = f.feedback.value.trim(); if (!fb) { showErr(f, 'Feedback is required.'); return; }
        var rubric = {}, sum = 0, max = 0;
        $$('[data-crit]', f).forEach(function (i) { var v = Math.max(0, Math.min(+i.getAttribute('data-max'), +i.value || 0)); rubric[i.getAttribute('data-crit')] = v; sum += v; max += +i.getAttribute('data-max'); });
        var overall = $('[data-overall]', f);
        var score = overall ? Math.max(0, Math.min(100, +overall.value || 0)) : (max ? Math.round(100 * sum / max) : 0);
        var btn = $('button[type="submit"]', f); btn.disabled = true;
        SS.postJSON(f.getAttribute('data-url'), { score: score, feedback: fb, rubric_scores: rubric }).then(function (r) { SS.toast(r.message || 'Review submitted.', 'success'); setTimeout(function () { location.reload(); }, 700); })
          .catch(function () { btn.disabled = false; showErr(f, 'Could not submit your review.'); });
      });
    });
  })();
})();

/* certificate claiming, report-content and voting helpers (any page) */
(function () {
  'use strict';
  if (!window.SS) return;
  document.addEventListener('click', function (e) {
    var claim = e.target.closest('[data-claim]');
    if (claim) {
      claim.disabled = true;
      SS.post(claim.getAttribute('data-claim'), {})
        .then(function (d) { if (d.status === 'success') { SS.toast('Certificate issued!', 'success'); SS.celebrate(); setTimeout(function () { location.reload(); }, 900); } else { claim.disabled = false; SS.toast(d.message || 'Could not issue the certificate.', 'error'); } })
        .catch(function () { claim.disabled = false; SS.toast('Could not issue the certificate.', 'error'); });
      return;
    }
    var vote = e.target.closest('[data-vote-url]');
    if (vote) {
      vote.disabled = true;
      SS.post(vote.getAttribute('data-vote-url'), {}).then(function (d) {
        vote.classList.toggle('btn--soft', !!d.voted);
        var c = vote.querySelector('[data-count]'); if (c) c.textContent = d.upvotes;
        vote.setAttribute('aria-pressed', !!d.voted);
      }).catch(function () { SS.toast('Could not register your vote.', 'error'); }).then(function () { vote.disabled = false; });
      return;
    }
    var acc = e.target.closest('[data-accept-url]');
    if (acc) {
      SS.post(acc.getAttribute('data-accept-url'), {}).then(function () { SS.toast('Marked as the accepted answer.', 'success'); setTimeout(function () { location.reload(); }, 600); })
        .catch(function () { SS.toast('Only the question author or instructor can accept an answer.', 'error'); });
      return;
    }
    var rep = e.target.closest('[data-report-type]');
    if (rep) {
      var dlg = document.getElementById('report-dialog'); if (!dlg) return;
      dlg.querySelector('[name="content_type_name"]').value = rep.getAttribute('data-report-type');
      dlg.querySelector('[name="content_id"]').value = rep.getAttribute('data-report-id');
      dlg.querySelector('[name="reason"]').value = '';
      dlg.showModal();
    }
  });
  var form = document.getElementById('report-form');
  if (form) form.addEventListener('submit', function (e) {
    e.preventDefault();
    var reason = form.reason.value.trim(); if (reason.length < 5) { SS.toast('Please describe the problem.', 'warning'); return; }
    SS.postJSON(form.getAttribute('data-url'), { content_type_name: form.content_type_name.value, content_id: form.content_id.value, reason: reason })
      .then(function (d) { SS.toast(d.message || 'Report sent.', 'success'); document.getElementById('report-dialog').close(); })
      .catch(function () { SS.toast('Could not send the report.', 'error'); });
  });
})();

/* ---- "Recommended next": shows the reason the backend gives for each suggestion ---- */
(function () {
  'use strict';
  var box = document.querySelector('[data-recs]');
  if (!box) return;
  var list = box.querySelector('[data-recs-list]');
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function safeLink(u) { return typeof u === 'string' && u.charAt(0) === '/' && u.charAt(1) !== '/' && u.indexOf('/api/') !== 0 ? u : null; }
  var ICON = { REVISION: 'rotate', LESSON: 'lightbulb', PRACTICE: 'flask' };
  fetch(box.getAttribute('data-url'), { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (d) {
      var rec = d.recommendations || d.data || d;
      var items = rec.priority_action_stream || [];
      if (!items.length) return;                 // nothing real to recommend: keep the card hidden
      items.slice(0, 3).forEach(function (it) {
        var href = safeLink(it.action_url);
        var row = el(href ? 'a' : 'div', 'todo');
        if (href) row.href = href; else row.style.cursor = 'default';
        var ic = el('span', 'icon-tile'); ic.appendChild(el('i', 'fa-solid fa-' + (ICON[it.type] || 'star')));
        var body = el('span', 'grow');
        body.appendChild(el('span', 'todo__title', it.title));
        body.appendChild(el('div', 'xs muted', it.reason));
        row.appendChild(ic); row.appendChild(body);
        if (href) row.appendChild(el('i', 'fa-solid fa-chevron-right muted'));
        list.appendChild(row);
      });
      box.hidden = false;
    })
    .catch(function () { /* optional widget: stay hidden on any error */ });
})();

/* ---- Custom Milestones (goals.html) ---- */
(function () {
  'use strict';
  var root = document.querySelector('[data-milestones]');
  if (!root) return;
  var listUrl = root.getAttribute('data-list-url');
  var createUrl = root.getAttribute('data-create-url');
  var listEl = root.querySelector('[data-ms-list]');
  var form = root.querySelector('[data-ms-form]');
  var toggleBtn = root.querySelector('[data-ms-toggle]');
  var cancelBtn = root.querySelector('[data-ms-cancel]');

  var METRIC_LABELS = {
    LESSONS_COMPLETED: 'Lessons Completed',
    EXERCISES_SOLVED: 'Exercises Solved',
    STREAK_DAYS: 'Streak Days',
    HOURS_STUDIED: 'Hours Studied',
    REVISIONS_DONE: 'Revisions Done',
    COURSES_COMPLETED: 'Courses Completed'
  };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function render(items) {
    listEl.innerHTML = '';
    if (!items || !items.length) {
      listEl.appendChild(el('p', 'small muted mb-0', 'No custom milestones yet. Click "New Milestone" to set your first target.'));
      return;
    }
    items.forEach(function (m) {
      var pct = m.target_value ? Math.min(100, Math.round((m.current_value / m.target_value) * 100)) : 0;
      var card = el('div', 'card card--subtle');
      card.style.padding = '.9rem 1rem';

      var head = el('div', 'row row--between mb-1');
      var title = el('strong', 'small', m.title);
      var badge = el('span', m.is_completed ? 'badge badge--success' : 'badge badge--soft', m.is_completed ? 'Completed' : (m.current_value + ' / ' + m.target_value));
      head.appendChild(title);
      head.appendChild(badge);

      var prog = el('div', 'progress progress--sm mb-1');
      var bar = el('span');
      bar.style.setProperty('--w', pct + '%');
      prog.appendChild(bar);

      var meta = el('div', 'xs muted row row--between');
      meta.appendChild(el('span', '', METRIC_LABELS[m.target_metric] || m.target_metric));
      meta.appendChild(el('span', '', m.deadline ? ('Due ' + m.deadline) : (pct + '% complete')));

      card.appendChild(head);
      card.appendChild(prog);
      card.appendChild(meta);
      listEl.appendChild(card);
    });
  }

  function load() {
    fetch(listUrl, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      .then(function (r) { return r.json(); })
      .then(function (d) { render(d.milestones || []); })
      .catch(function () { listEl.innerHTML = '<p class="small muted mb-0">Could not load milestones.</p>'; });
  }

  if (toggleBtn && form) toggleBtn.addEventListener('click', function () { form.hidden = !form.hidden; });
  if (cancelBtn && form) cancelBtn.addEventListener('click', function () { form.hidden = true; });
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var payload = {
        title: form.title.value.trim(),
        target_metric: form.target_metric.value,
        target_value: parseInt(form.target_value.value, 10) || 10,
        deadline: form.deadline.value || null
      };
      if (!payload.title) { SS.toast('Please enter a milestone title.', 'warning'); return; }
      SS.postJSON(createUrl, payload)
        .then(function (d) {
          if (d.status === 'success') {
            SS.toast('Milestone created!', 'success');
            form.reset();
            form.hidden = true;
            load();
          } else {
            SS.toast(d.message || 'Could not create milestone.', 'error');
          }
        })
        .catch(function () { SS.toast('Could not create milestone.', 'error'); });
    });
  }

  load();
})();

/* ---- Interactive Revision Sessions (revision_center.html) ---- */
(function () {
  'use strict';
  var box = document.querySelector('[data-rev-modes]');
  if (!box) return;
  var startUrl = box.getAttribute('data-start-url');
  var reviewTpl = box.getAttribute('data-review-tpl');
  var completeTpl = box.getAttribute('data-complete-tpl');

  var runner = box.querySelector('[data-rev-runner]');
  var badgeEl = box.querySelector('[data-rev-badge]');
  var counterEl = box.querySelector('[data-rev-counter]');
  var titleEl = box.querySelector('[data-rev-title]');
  var promptEl = box.querySelector('[data-rev-prompt]');
  var codeEl = box.querySelector('[data-rev-code]');
  var optsEl = box.querySelector('[data-rev-options]');
  var shortEl = box.querySelector('[data-rev-short]');
  var inputEl = box.querySelector('[data-rev-input]');
  var fbEl = box.querySelector('[data-rev-feedback]');
  var nextBtn = box.querySelector('[data-rev-next]');
  var closeBtn = box.querySelector('[data-rev-close]');
  var rateBtns = box.querySelectorAll('[data-rev-rate]');

  var sessionId = null;
  var currentItem = null;
  var pendingNext = null;
  var startedAt = 0;
  var selectedOption = '';

  function showItem(wrap) {
    currentItem = wrap;
    pendingNext = null;
    selectedOption = '';
    startedAt = Date.now();
    fbEl.hidden = true;
    fbEl.innerHTML = '';
    nextBtn.hidden = true;
    rateBtns.forEach(function (b) { b.hidden = false; b.disabled = false; });

    var item = wrap.item || {};
    counterEl.textContent = (wrap.queue_position || 1) + ' / ' + (wrap.total_in_session || 1);
    titleEl.textContent = item.title || item.topic_tag || 'Practice Item';
    promptEl.textContent = item.prompt || '';

    if (item.code_snippet) {
      codeEl.hidden = false;
      codeEl.querySelector('code').textContent = item.code_snippet;
    } else {
      codeEl.hidden = true;
    }

    optsEl.innerHTML = '';
    if (Array.isArray(item.options) && item.options.length) {
      optsEl.hidden = false;
      item.options.forEach(function (opt) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'btn btn--soft btn--sm';
        b.style.justifyContent = 'flex-start';
        b.textContent = typeof opt === 'string' ? opt : (opt.text || opt.label || JSON.stringify(opt));
        b.addEventListener('click', function () {
          selectedOption = b.textContent;
          Array.prototype.forEach.call(optsEl.children, function (c) { c.classList.remove('btn--primary'); c.classList.add('btn--soft'); });
          b.classList.remove('btn--soft');
          b.classList.add('btn--primary');
        });
        optsEl.appendChild(b);
      });
    } else {
      optsEl.hidden = true;
    }

    if (item.item_type === 'SHORT_ANSWER' || (!optsEl.children.length && item.item_type === 'QUICK_QUIZ')) {
      shortEl.hidden = false;
      inputEl.value = '';
    } else {
      shortEl.hidden = true;
    }

    runner.hidden = false;
    runner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function finishSession(stats) {
    rateBtns.forEach(function (b) { b.hidden = true; });
    nextBtn.hidden = true;
    optsEl.hidden = true;
    shortEl.hidden = true;
    codeEl.hidden = true;
    titleEl.textContent = 'Session Complete!';
    promptEl.textContent = 'Great recall practice — your spaced-repetition intervals have been updated.';
    fbEl.hidden = false;
    var acc = stats && stats.accuracy != null ? stats.accuracy + '%' : '—';
    fbEl.innerHTML = '<strong>Completed:</strong> ' + ((stats && stats.items_completed) || 0) + ' items · <strong>Accuracy:</strong> ' + acc;
  }

  box.querySelectorAll('[data-start-session]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var mode = btn.getAttribute('data-start-session');
      var limit = parseInt(btn.getAttribute('data-limit') || '10', 10);
      var courseSel = document.getElementById('course');
      var payload = { session_type: mode, limit: limit };
      if (courseSel && courseSel.value) payload.course_id = parseInt(courseSel.value, 10);

      SS.postJSON(startUrl, payload).then(function (d) {
        if (!d.first_item) {
          SS.toast('No revision items available yet. Complete a lesson or generate flashcards first!', 'info');
          return;
        }
        sessionId = d.session_id;
        badgeEl.textContent = mode.replace(/_/g, ' ');
        showItem(d.first_item);
      }).catch(function () {
        SS.toast('Could not start revision session.', 'error');
      });
    });
  });

  rateBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!sessionId || !currentItem) return;
      var rating = btn.getAttribute('data-rev-rate');
      var elapsed = Math.max(1, Math.round((Date.now() - startedAt) / 1000));
      var provided = selectedOption || (shortEl.hidden ? '' : inputEl.value.trim());
      rateBtns.forEach(function (b) { b.disabled = true; });

      SS.postJSON(reviewTpl.replace('__ID__', sessionId), {
        schedule_id: currentItem.schedule_id,
        rating: rating,
        response_time_seconds: elapsed,
        provided_answer: provided
      }).then(function (d) {
        fbEl.hidden = false;
        fbEl.innerHTML = '';
        var ansRow = document.createElement('div');
        var ansLbl = document.createElement('strong');
        ansLbl.textContent = 'Answer: ';
        ansRow.appendChild(ansLbl);
        ansRow.appendChild(document.createTextNode(d.canonical_answer || 'Recorded'));
        fbEl.appendChild(ansRow);
        if (d.canonical_explanation) {
          var expRow = document.createElement('div');
          expRow.className = 'xs muted mt-1';
          expRow.textContent = d.canonical_explanation;
          fbEl.appendChild(expRow);
        }
        var nxtRow = document.createElement('div');
        nxtRow.className = 'xs muted mt-1';
        nxtRow.textContent = 'Next review: ' + (d.next_review_date || 'scheduled');
        fbEl.appendChild(nxtRow);

        if (d.is_session_completed) {
          finishSession(d.session_stats);
        } else if (d.next_item) {
          pendingNext = d.next_item;
          rateBtns.forEach(function (b) { b.hidden = true; });
          nextBtn.hidden = false;
        } else {
          SS.postJSON(completeTpl.replace('__ID__', sessionId), {}).then(function (c) {
            finishSession(c.stats);
          });
        }
      }).catch(function () {
        rateBtns.forEach(function (b) { b.disabled = false; });
        SS.toast('Could not submit answer.', 'error');
      });
    });
  });

  if (nextBtn) nextBtn.addEventListener('click', function () {
    if (pendingNext) showItem(pendingNext);
  });

  if (closeBtn) closeBtn.addEventListener('click', function () {
    runner.hidden = true;
    sessionId = null;
    currentItem = null;
  });
})();
