# FRONTEND_AUDIT.md — SmartStudy frontend

Last updated: 2026-11-15 (end of Sprint 8 pass).

> **Read this first.** The frontend developer works through a file-system connection and **cannot run `manage.py`, a browser, or tests**. Everything below was verified by reading the code (templates ↔ views ↔ models ↔ services). **Nothing has been executed.** Section 7 is the checklist to run on your PC; expect a few template typos or wrong assumptions to surface there.

## 1. What exists

| Area | Pages (URL name) |
|---|---|
| Public | Home / marketing (`learner:home`), Explore + filters + pagination (`course_catalog`), Course detail (`course_detail`), Login, Register, Instructor register, Forgot / reset password (4 pages + email), Certificate verification |
| Learner | Personalised home, My Courses, Wishlist, Learning player, Daily Revision (+ flip-card session), Flashcard manager, Topic Mastery (+ history), Practice History, My Progress (goals, streak, level/XP, achievements), Study Planner (+ study timer), My Analytics, Notifications (+ bell), Leaderboard, Study Groups, Discussions, Peer Review, Bookmarks, My Certificates, Portfolio (projects, skills, privacy), Profile, Change password |
| Instructor | Studio overview, 8-step course journey (create / edit wizard), Curriculum with drag-and-drop ordering, Lesson editor (uploads), Exercise editor (all types), Assessment editor, Learner submissions + grading, Course analytics, Portfolio analytics, Profile |
| Admin | Dashboard (charts), Users, Instructor applications, Courses (publish / request changes), Course history, Categories, Reports, Moderation queue + review, Audit logs, Settings, Certificate revocation |

Shared: design system (`ss-core.css`, `ss-pages.css`), 3 base layouts (`base.html`, `base_studio.html`, `base_admin.html`), components in `templates/components/`, read-only helpers in `learner_app/templatetags/ss_tags.py`, per-page JS in `static/js/`.

## 2. Sprint coverage

| Sprint | Status |
|---|---|
| 1 Foundation | Done |
| 2 Course management | Done. Missing: instructor-side lesson/exercise *edit* UI is whatever Antigravity built; video/resource upload works through the lesson form (chunked-upload API not used). |
| 3 Learning & practice | Done: prediction + follow-up, all activity types incl. matching/ordering/MCQ, progressive hints, test-case results, rubric breakdown, retries, practice history, code workspace (uses the backend sandbox). **Not built:** learner-facing module assessments and assignment submission (no learner URL exists). |
| 4 Revision & memory | Done: revision center, flashcard session, flashcard manager (create/edit/delete), topic mastery + history. **Not built:** quick-quiz / short-answer / "previously incorrect" revision sessions (`api_revision_session_*` exist, no page). |
| 5 Goals & motivation | Done: goals, streak calendar, level/XP, achievements, planner, notifications, leaderboard. **Not built:** custom milestones UI (API exists). |
| 6 Analytics & recommendations | Learner analytics page is Antigravity's. Recommendations on the home page use frontend tags (reasons are not shown). `api_personalized_recommendations` (with explanations) is **not wired into any page**. |
| 7 Community / portfolio | Done: discussions (votes, accepted answers, report), study groups, peer review, portfolio + projects + privacy, certificates + verification + printable page. **Not built:** edit/delete own posts, threaded replies, peer-review assignment creation for instructors, actually removing reported content. |
| 8 Integration | This document + README. Live testing pending (see §7). |

## 3. Backend endpoints used

All names are in `learner_app/urls.py` / `instructor_app/urls.py` / `admin_app/urls.py`. Newly added by the frontend (file `learner_app/page_views.py`): `notifications`, `planner`, `leaderboard`, `flashcards`, `mastery`, `certificates`, `peer_review`, `practice_history` pages and `api_flashcard_update`, `api_flashcard_delete`, `api_flashcard_deck_delete`.

## 4. Backend problems found (for Antigravity)

Fixed by the frontend developer (small edits, please review): enrollment checks on lesson/exercise/bookmark/review/discussion/study-group endpoints; role escalation at sign-up; open redirect after login; bookmark note deleting the bookmark; `submit_course_for_review` GET + any-status; lesson-create ignoring uploads; missing `LearnerProfile` for instructors on My Progress.

Still open:

- Notification `action_url` for peer review points to routes that do not exist (frontend rewrites them to `/peer-review/`; fix at the source).
- `api_planner_task_toggle` creates a new `StudySession` every time a task is completed → toggling inflates study time and XP.
- `submit_peer_work` assigns the same first N enrolled learners as reviewers every time.
- `api_certificate_issue` and `user_logout` change state on GET.
- Many `int(request.…)` conversions (`level`, `days`, `limit`, `content_id`) raise 500 on junk input.
- Moderation "Resolve" only changes the report status; content is never removed.
- Uploaded file type is trusted from the browser's `Content-Type`.
- `api_reorder_curriculum` assumes well-formed JSON keys.

## 5. Security notes

- All user text is rendered through Django autoescaping or the `md` filter (escapes first). Client-side DOM building uses `textContent`. The one XSS found (review form `innerHTML`) is fixed.
- CSRF: every POST form has `{% csrf_token %}`; fetch calls send `X-CSRFToken` from a meta tag.
- Destructive actions use a confirmation dialog.
- External links from user content use `rel="noopener nofollow ugc"`.
- Local-only settings (`DEBUG`, `SECRET_KEY`) are not hardened — fine for local use, do not expose this server.

## 6. Accessibility / performance / theme

- Skip link, landmarks, labelled form fields, `aria-current` on navigation, `aria-live` on feedback and toasts, native `<dialog>` modals, keyboard reordering, keyboard-operable tabs/dropdowns, visible focus ring, `prefers-reduced-motion` honoured.
- Colour contrast follows the token palette in both themes but has **not** been measured with a tool.
- Performance: no build step, two small CSS files, deferred-by-position JS, lazy images, Chart.js loaded only on chart pages. Template tags run a few queries per page (e.g. `course_meta` per card) — fine locally; cache or annotate if catalogs grow.
- Theme is applied before first paint and persisted in `localStorage`.

## 7. Verification checklist to run locally

1. `python manage.py makemigrations --check` then `migrate`, `check`, `test`.
2. Log in as each seeded role and open every sidebar/menu link; confirm no 404/500.
3. Learner: register → enroll → open lesson → prediction → follow-up → each activity type (matching and ordering especially) → mark complete → certificate (My Certificates → Print).
4. Instructor: create course (wizard) → module → lesson with video/resource upload → exercise of each type → drag-and-drop reorder → submit; confirm the notification bell shows "awaiting review".
5. Admin: publish / request changes, moderation report (use the Report button on a discussion), revoke a certificate.
6. Browser console: should be empty. Resize to 375 px wide and check the tab bar, player and tables.
7. Toggle dark mode on each page type.
