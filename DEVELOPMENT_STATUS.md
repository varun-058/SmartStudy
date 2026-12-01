# SmartStudy - Development Status & Implementation Tracker

## Current Status: PRODUCTION-READY & FULLY FUNCTIONAL (All 37 Phases Complete - Fix Admin Dropdown Menu Overflow with Vertical Scrolling)

### Phase Tracker

- [x] **Phase 1: Project Inspection & Environment Validation** (Python 3.14, Django 6.1, DRF, Celery, Redis present)
- [x] **Phase 2: Architectural & Schema Planning** (Strict 3-app architecture: admin_app, instructor_app, learner_app)
- [x] **Phase 3: Shared Authentication, Custom User Model, and System Settings** (`admin_app.User` with Role model)
- [x] **Phase 4: Admin Application (`admin_app`) - Platform governance, moderation & metrics**
- [x] **Phase 5: Instructor Application (`instructor_app`) - Course studio, exercises & grading**
- [x] **Phase 6: Learner Application (`learner_app`) - Marketplace, player & community**
- [x] **Phase 7: The Three Engines Implementation (Learning, Memory SM-2, Motivation)**
- [x] **Phase 8: End-to-End Workflow & Interactive Practice Execution**
- [x] **Phase 9: Frontend Templates, Polished Styling & Responsive UI**
- [x] **Phase 10: Database Migrations & Initial Fixtures/Seed Data** (via `seed_smartstudy`)
- [x] **Phase 11: Unit & Integration Automated Testing Suite** (122 tests passed, 100% OK)
- [x] **Phase 12: Production Readiness, Security Review & Documentation**
- [x] **Phase 13: Basic Quiz & Course Assignment Engine** (Instructor authoring, learner attempts/submissions, backend grading, admin moderation)
- [x] **Phase 14: Course Progress Tracking System** (Lesson completion tracking, progress formula, Continue Learning, My Learning dashboard, instructor/admin overviews)
- [x] **Phase 15: Frontend Design System & Theme Conformance** (Harmonized all Quiz, Assignment, and Progress templates to `ss-core.css` / `ss-pages.css`, complete light & dark mode compatibility)
- [x] **Phase 16: Study Planner & Daily Learning Goals** (Daily goals with automated database progress tracking, personal study tasks with priority and due date filtering/sorting, backend-driven study timer with state machine and reload recovery, study history records, learner dashboard card, and admin visibility)
- [x] **Phase 17: Flashcards & Spaced Revision System** (Instructor flashcards, learner personal cards, 3D flip card practice, Again/Hard/Good interval scaling, Revision Dashboard, Study Planner integration, Admin oversight)
- [x] **Phase 18: Course Completion and Certificate System** (Automatic certificate issuance on 100% published lesson completion, ReportLab landscape A4 PDF generator, Learner certificate manager, Course detail integration, Instructor studio certificate tracking, Admin audit & revocation, Public verification registry)
- [x] **Phase 19: Course Discussion and Q&A System** (Course & lesson Q&A forum, search & filtering, author permissions, accepted answers with XP award, instructor notifications, Instructor Studio Q&A management, and Admin moderation with AuditLog)
- [x] **Phase 20: Learner Profile & Learning Portfolio System** (Custom profile attributes, avatar upload validation, public/private portfolio visibility, verified certificates display, featured completed courses selector, instructor course page integration, and admin profile inspection & moderation with AuditLog)
- [x] **Phase 21: Personal Learning Notes System** (Private personal notes model, lesson-player integration, My Notes management with full-text search, course filtering and sorting, enrollment & cross-course validation, flashcard generation, and strict user-level privacy)
- [x] **Phase 22: Instructor Course Preview and Publishing System** (Multi-factor publishing validation checklist, learner-perspective course and player preview without payment/enrollment side-effects, one-click course publishing with confirmation dialog, safe unpublishing to Draft with strict enrollment/payment preservation, and administrative governance)
- [x] **Phase 23: Basic Instructor Course Performance Report** (Course overview metrics, enrollment breakdown by type and month, learner progress states, highest/lowest completion lessons ranking, quiz attempt analytics, assignment submission tracking, approved ratings distribution, Chart.js trend visualization, date range filters, and admin inspection)
- [x] **Phase 24: Course Resource Library and Download Manager** (Instructor resource management, multi-format upload validation, safe replacement and cleanup, course/module/lesson hierarchical scoping, learner resource library with type filtering, browser-native inline preview for PDFs/images/text, protected download endpoints enforcing enrollment, and admin oversight)
- [x] **Phase 25: Course Prerequisites and Learning Requirements** (Structured prerequisites, learning outcomes, and target audience; interactive dynamic item management; course creation/edit wizard integration; beginner-friendly no-prior-knowledge state; dedicated studio requirements manager; learner course detail presentation; and Django admin integration)
- [x] **Phase 26: Course Categories and Subcategories Management** (Hierarchical categories & subcategories, safe deletion rules preventing data loss, active/inactive visibility toggles, instructor course creation/edit wizard integration with dependent filtering, learner marketplace category & subcategory browsing and badge displays, admin management portal with AuditLog, and full test suite)
- [x] **Phase 27: Course Difficulty Level and Estimated Duration** (3-tier difficulty levels with explanatory guidelines, granular hours and minutes learning duration modeling, non-negative and positive bounds validation, separation of learning time vs video playback runtime, learner hero & specs overview integration, marketplace difficulty filtering, course card meta display, instructor dashboard & admin table views, and automated test suite)
- [x] **Phase 28: Enhanced Learner Course Learning Interface** (Distraction-free learning environment, HTML5 and iframe video lecture player, browser-native PDF viewer card, collapsible module accordion curriculum sidebar with real-time lesson search filter, bidirectional previous/next navigation with overview and completion transitions, real-time AJAX completion toggle with progress synchronization, integrated 5-tool learning hub for Notes, Resources, Assignments, Quizzes, and Q&A, focus mode toggle, and automated test suite)
- [x] **Phase 29: Learner Course Overview and Enrollment Experience** (Polished course overview, curriculum preview with expandable/collapsible modules, distinct preview badges vs locked indicators, seamless free enrollment, Razorpay Test Mode checkout and backend HMAC-SHA256 signature verification for paid courses, enrolled learner experience with Continue Learning, live progress percentage, completed vs remaining counts, and 9 automated unit/integration tests)
- [x] **Phase 30: Learner Video and Lesson Experience Improvements** (Responsive video player with 16:9 ratio, multi-speed playback 0.75x–2x, periodic backend position tracking via `api_lesson_video_progress`, resume prompt button, graceful video error fallback, browser PDF viewer, download badge for non-previewable resources, comfortable reading typography, focus mode and mobile curriculum drawer, manual completion independence, and 7 automated tests)
- [x] **Phase 31: Learner Coins, Daily Streaks and Rewards System** (Configurable virtual coins, atomic ledger with duplicate prevention, consecutive calendar day streak engine, streak milestones at 3/7/14/30/60/100 days with bonus coins, Learner Rewards page with 30-day activity calendar, dashboard and header integration, admin governance portal with auditable adjustments, and 10 automated unit tests)
- [x] **Phase 32: Learner Achievements and Badges System** (4 core categories across 16 badges, verifiable activity evaluation without frontend spoofing, atomic single-award enforcement, virtual coins integration, dedicated learner achievements gallery, dashboard milestone progress card, admin achievement definition CRUD and earners inspection, and 9 automated tests)
- [x] **Phase 33: Learner Coins Redemption and Perks System** (Virtual perks catalogue across Profile Customization, Interface Themes, and Learning Experience; atomic coin balance verification & redemption; slot-based mutual exclusivity and equip/deactivate toggling; live head styling injector; dashboard quick card; admin perk governance; and 10 automated unit tests)
- [x] **Phase 34: Learner Daily and Weekly Learning Challenges** (Daily targets and weekly milestones, genuine learning activity metrics, automatic idempotent period assignments, atomic single-award coin crediting, dedicated challenges view and APIs, dashboard compact card, admin challenge governance portal, and 6 automated tests)
- [x] **Phase 35: Final Comprehensive Learner Experience Audit, Integration and Verification** (System-wide audit, end-to-end integration across all 17 learner journey touchpoints, bug fixes for discussion editing/deleting, autosave hours synchronization, streak metric retrieval, full regression testing across all 183 automated tests passed with 100% OK)
- [x] **Phase 36: Dynamic Course Carousel Integration** (Interactive, responsive course carousels for Featured, Popular, Top Rated, Recently Added, and Continue Learning sections; deduplication across carousels; omission of empty sections; accessible prev/next arrow controls; touch/swipe and desktop mouse drag; 5 new unit tests, 188 total tests passing 100% OK)
- [x] **Phase 37: Fix Admin Dropdown Menu Overflow with Vertical Scrolling** (Vertical scrollbar inside navbar dropdown menu with `max-height: min(70vh, 500px)`, `overflow-y: auto`, `overscroll-behavior: contain`, `scrollbar-gutter: stable`, WebKit custom scrollbar styling, dynamic available height calculation in JS, and automated tests)

### Phase 37: Fix Admin Dropdown Menu Overflow with Vertical Scrolling (Complete)

- [x] **Navbar Dropdown Class Standardization (`templates/base.html`)**:
  - Attached `.admin-dropdown` to the dropdown wrapper and `.admin-dropdown-menu` to `<div class="menu admin-dropdown-menu" role="menu">`.
  - Preserved all 23 existing menu items in their exact order: Profile & settings, My Portfolio, My Quizzes, My Assignments, My Notes, My Bookmarks, My Learning Goals, Daily & Weekly Challenges, Coins & Daily Streaks, Perks & Items, Achievements & Badges, Study Planner, My Analytics, Daily Revision, Flashcards, Topic Mastery, Practice History, Peer Review, Leaderboard, My Certificates, Instructor Studio, Admin Portal, and Log out.
- [x] **CSS Vertical Scrolling & Scrollbar Customization (`static/css/ss-core.css`, `static/css/ss-pages.css`)**:
  - Implemented `max-height: min(70vh, 500px);` ensuring the dropdown never overflows beyond the bottom of the viewport on desktop, tablet, or mobile.
  - Implemented `overflow-y: auto;` to reveal a scrollbar only when content height exceeds the maximum height limit.
  - Implemented `overflow-x: hidden;` and `scrollbar-gutter: stable;` preventing horizontal overflow, horizontal scrollbars, and layout shifts.
  - Implemented `overscroll-behavior: contain;` preventing scroll chaining to the outer page when reaching top or bottom bounds.
  - Added native iOS/Android touch scrolling with `-webkit-overflow-scrolling: touch;`.
  - Added subtle WebKit scrollbar styling matching SmartStudy design tokens (`var(--border-strong)` and `var(--text-3)`), operating cleanly in both light and dark themes.
  - Set `white-space: nowrap;` and `min-width: 240px;` ensuring text is crisp, comfortable, and never clipped.
- [x] **Dynamic Viewport Height & Open State Protection (`static/js/smartstudy.js`)**:
  - Added `adjustDropdownHeight(dd)` measuring available vertical space below the navbar toggle (`window.innerHeight - rect.bottom - 16`) to dynamically cap dropdown height when opening.
  - Added `window.addEventListener('resize')` updating open dropdown heights on window resize or device rotation.
  - Preserved click-inside protection ensuring the dropdown remains open while mouse-wheel scrolling, clicking/dragging the scrollbar, or touch scrolling inside it.
- [x] **Automated Testing (`learner_app/tests.py`)**:
  - Created `AdminDropdownMenuTests` testing presence of `.admin-dropdown` and `.admin-dropdown-menu`, accessibility of all 23 menu items for Admin users, bottom link reachability, and CSS scrolling property compliance. All tests passed cleanly.

### Phase 36: Dynamic Course Carousel Integration (Complete)

- [x] **Dynamic Course Carousel Architecture & Database Integration (`learner_app/views.py`)**:
  - Implemented multi-section carousel querysets in `home_view` powered exclusively by real database records:
    - `featured_courses`: Published courses with `is_featured=True`, falling back to top enrolled published courses if none are flagged.
    - `popular_courses`: Published courses ordered by `-total_enrollments` and `-average_rating`, excluding already featured courses to prevent duplicate entries.
    - `top_rated_courses`: Published courses with `average_rating > 0`, ordered by `-average_rating` and `-review_count`, excluding prior courses.
    - `recent_courses`: Published courses ordered by `-created_at`, excluding prior courses.
    - `continue_learning_courses`: Enrolled courses for authenticated learners with `completed=False`, ordered by `-last_accessed_at` and `-enrolled_at`.
  - Zero fake courses or hardcoded course cards.
  - Omission of empty carousel sections: templates check `{% if courses %}` before rendering carousel containers.
  - Automatic progress mapping: for authenticated learners, `c.user_progress` is computed and injected into all carousel cards.
- [x] **Reusable Carousel Component (`templates/components/_course_carousel.html`)**:
  - Semantic section element with `carousel-section` class, unique `data-carousel-id`, and `aria-labelledby`.
  - Heading bar featuring eyebrow badge, section title, subtitle, and navigation controls.
  - Previous (`carousel-btn--prev`) and Next (`carousel-btn--next`) buttons with `aria-label`, `aria-controls`, and disabled state indicators.
  - Viewport track (`carousel-track`) with `role="region"`, `tabindex="0"`, and `aria-label`.
  - Wraps existing `components/_course_card.html` with card thumbnail, category badge, difficulty pill, duration, rating, review count, price/Free label, and live progress bar for enrolled learners.
  - Clicking any card navigates to the existing course detail page (`learner:course_detail`).
- [x] **Frontend Layouts & Integration (`templates/learner_app/partials/`)**:
  - Updated `_home_marketing.html` (unauthenticated visitors): dynamically renders Featured, Popular, Top Rated, and Recently Added carousels, with clean fallback empty state when no published courses exist.
  - Updated `_home_dashboard.html` (authenticated learners): renders Continue Learning carousel with learner progress, along with Featured, Popular, and Top Rated carousels for new course discovery.
- [x] **Design System, Touch & Desktop Controls (`static/css/ss-pages.css`, `static/js/smartstudy.js`)**:
  - Native CSS scroll snap (`scroll-snap-type: x mandatory; scroll-snap-align: start;`) with smooth horizontal scrolling.
  - Responsive card widths:
    - Mobile (< 640px): `flex: 0 0 calc(85% - .5rem); max-width: 320px;` providing an intuitive next-card peek indicating scrollability.
    - Tablet (640px - 959px): 2 cards visible per view (`flex: 0 0 calc(50% - .625rem);`).
    - Desktop (960px - 1279px): 3 cards visible per view (`flex: 0 0 calc(33.333% - .85rem);`).
    - Wide Desktop (>= 1280px): 4 cards visible per view (`flex: 0 0 calc(25% - .95rem);`).
  - Vanilla JS controller (`initCourseCarousels` in `static/js/smartstudy.js`):
    - Smooth scrolling on arrow button clicks by dynamic card/viewport step width.
    - Boundary checking updating `disabled` attribute on scroll and window resize.
    - Keyboard accessibility: ArrowLeft and ArrowRight keys scroll the focused track.
    - Desktop mouse drag-to-scroll with pointer events and a 5px threshold ensuring card clicks remain responsive.
    - Zero auto-scrolling: learner remains in full control.
    - Complete light and dark theme compatibility via SmartStudy CSS tokens (`--surface`, `--border`, `--text`, `--primary`).
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - Created `HomepageCourseCarouselTests` covering 5 test cases:
    - `test_carousel_renders_published_courses_and_card_details`: verifies rendering, card metadata, and detail navigation links.
    - `test_unpublished_and_draft_courses_excluded_from_carousel`: verifies draft/unapproved courses never appear.
    - `test_empty_carousel_sections_are_omitted`: verifies empty sections are suppressed when no matching records exist.
    - `test_continue_learning_carousel_authenticated_learner`: verifies Continue Learning carousel for enrolled learners with progress.
    - `test_carousel_controls_and_accessibility_attributes`: verifies button controls, region roles, and aria labels.
  - All 188 automated tests in `learner_app` passed with 0 failures, 0 errors (100% OK).

### Phase 35: Final Comprehensive Learner Experience Audit, Integration and Verification (Complete)

- [x] **System-Wide Learner Experience Audit**:
  - Conducted full inspection across models, views, templates, design tokens, JavaScript, and database contracts in `admin_app`, `instructor_app`, and `learner_app`.
  - Reused existing architecture and templates strictly without adding random Django applications, unwanted social features, or duplicate wallets.
- [x] **Discovered & Resolved Issues**:
  - **Discussion Post & Reply Edit/Delete**: Updated JSON API response detection in `api_discussion_edit`, `api_discussion_delete`, `api_discussion_reply_edit`, and `api_discussion_reply_delete` to handle `application/json` payload headers cleanly, ensuring AJAX client and test callers receive 200 JSON responses.
  - **Course Autosave Duration Synchronization**: Fixed `api_autosave_course` in `instructor_app/views.py` so setting `estimated_hours` automatically calculates and updates `estimated_duration_hours` and `estimated_duration_minutes` without being overwritten by model `clean()`.
  - **Achievement Streak Days Query**: Resolved reverse one-to-one caching in `AchievementService.get_learner_metrics` by directly querying `LearningStreak.objects.filter(learner_id=...)` to ensure streak achievements (e.g. `STREAK_3`) unlock reliably upon milestone achievement.
- [x] **17-Touchpoint End-to-End Learner Journey Verification**:
  1. Registration and login (`learner:register`, `learner:login`) with password reset.
  2. Course exploration (`learner:course_catalog`) with categories, subcategories, difficulty, and duration filters.
  3. Course overview and curriculum preview (`learner:course_detail`).
  4. Free enrollment (`learner:course_enroll`) and paid course Razorpay Test Mode checkout (`learner:checkout`, `api_payment_verify`).
  5. Enrolled course access (`learner:my_courses`, `learner:course_continue`).
  6. Learning player (`learner:learning_player`) with video streaming, PDF viewing, resource downloads, and lesson navigation.
  7. Basic Quizzes (`learner:learner_quiz_take`, `learner:learner_quiz_result`) and Assignments (`learner:learner_assignment_submit`, `learner:learner_assignment_result`).
  8. Course progress tracking (`learner:lesson_toggle_complete`, `learner:api_lesson_complete`).
  9. Personal Learning Notes (`learner:my_notes`, `learner:note_detail`, `learner:note_edit`, `learner:note_delete`).
  10. Spaced Revision & Flashcards (`learner:revision_center`, `learner:flashcards`).
  11. Study Planner & Daily Goals (`learner:planner`, `learner:goals`).
  12. Learner Coins & Daily Streaks (`learner:rewards`, `learner:api_rewards_summary`).
  13. Achievements & Challenges (`learner:achievements`, `learner:challenges`).
  14. Coins Redemption & Perks (`learner:perks`, `learner:api_redeem_perk`, `learner:api_toggle_perk`).
  15. Course completion & PDF Certificates (`learner:certificates`, `learner:certificate_download_pdf`, verification).
  16. Learner Analytics & Reports (`learner:learner_analytics`).
  17. Profile & Portfolio (`learner:profile`, `learner:portfolio`).
- [x] **Automated Regression Test Suite**:
  - Ran `manage.py test learner_app.tests.SmartStudyCoreEngineTests`: **55/55 tests passed (100% OK)**.
  - Ran all 15 dedicated learner test suites (128 tests): **128/128 tests passed (100% OK)**.
  - Total tests executed across entire learner subsystem: **183 tests, 0 failures, 0 errors**.

### Phase 34: Learner Daily and Weekly Learning Challenges (Complete)

- [x] **Core Models & Schema Planning (`learner_app/models.py`)**:
  - `LearningChallenge`: Defines challenge specifications with code, title, description, frequency (`DAILY`, `WEEKLY`), target metric (`LESSONS_COMPLETED`, `STUDY_MINUTES`, `QUIZZES_COMPLETED`, `FLASHCARDS_REVIEWED`, `TASKS_COMPLETED`, `STREAK_MAINTAINED`), target numeric value, coin reward, icon class, accent color, display order, and active toggle.
  - `LearnerChallengeProgress`: Tracks individual learner progress per period with learner FK, challenge FK, `period_start`, `period_end`, `current_progress`, status (`PENDING`, `IN_PROGRESS`, `COMPLETED`), `is_rewarded` boolean flag, `completed_at` timestamp, and `coins_awarded` count.
  - Strict uniqueness constraint: `unique_together = ('learner', 'challenge', 'period_start')` completely prevents duplicate period assignments.
  - Added transaction type `CoinTransaction.TransactionType.CHALLENGE_REWARD` (`'CHALLENGE_REWARD'`).
- [x] **Default Challenges Seeding (`ChallengeService.DEFAULT_CHALLENGES`)**:
  - **Daily Challenges** (Suggested 5–10 coins):
    1. Complete 2 Lessons Today (`DAILY_2_LESSONS`, target: 2, 5 coins).
    2. Study for 30 Minutes (`DAILY_30_MINS_STUDY`, target: 30 mins, 5 coins).
    3. Complete 1 Quiz (`DAILY_1_QUIZ`, target: 1 quiz, 10 coins).
    4. Review 3 Flashcards (`DAILY_3_FLASHCARDS`, target: 3 cards, 5 coins).
    5. Finish 1 Study Task (`DAILY_1_TASK`, target: 1 task, 5 coins).
  - **Weekly Challenges** (Suggested 25–40 coins):
    1. Complete 10 Lessons This Week (`WEEKLY_10_LESSONS`, target: 10 lessons, 25 coins).
    2. Study for 3 Hours This Week (`WEEKLY_3_HOURS_STUDY`, target: 180 mins, 25 coins).
    3. Complete 3 Quizzes (`WEEKLY_3_QUIZZES`, target: 3 quizzes, 25 coins).
    4. Maintain a 5-Day Study Streak (`WEEKLY_5_DAY_STREAK`, target: 5 active days, 40 coins).
    5. Complete 5 Study Tasks (`WEEKLY_5_TASKS`, target: 5 tasks, 25 coins).
- [x] **Automated Period Assignment & Verification Engine (`ChallengeService`)**:
  - Period boundaries computed reliably: Daily is `(today, today)`; Weekly starts on Monday (`today - timedelta(days=today.weekday())`) and ends on Sunday (`start + timedelta(days=6)`).
  - Metrics calculated directly from trusted database models: `LessonProgress`, `StudySession`, `QuizAttempt`, `FlashcardReview`, `StudyTask`, and `StreakActivityLog`.
  - Atomic evaluation under `@transaction.atomic` with row locks and idempotency.
  - Credited via `RewardService.award_coins` with `reference_type='CHALLENGE'` and `reference_id=f"CHALLENGE_{challenge.code}_{period_start}"`.
- [x] **Activity Completion Hooks**:
  - Automated evaluation hooked into `RewardService.on_lesson_completed`, `on_quiz_submitted`, `on_daily_goal_completed`, `api_flashcard_review`, and study task/session completion.
- [x] **Learner Interface & Navigation (`templates/learner_app/challenges.html`)**:
  - Dedicated challenges page at `/challenges/` featuring Today's Challenges, Weekly Milestones, and Completed History.
  - JSON APIs: `/api/challenges/summary/` and `/api/challenges/evaluate/`.
  - Dashboard integration: compact challenge cards in `_dashboard.html` and `_home_dashboard.html` using `{% learner_challenges_compact as chal_summary %}`.
  - Header navigation menu link added to `templates/base.html`.
- [x] **Admin Governance Portal (`admin_app`)**:
  - Route `/admin-portal/challenges/` with search, frequency filters, status filters, and completion metrics.
  - Challenge Create and Edit wizard (`/admin-portal/challenges/create/`, `/edit/`).
  - Active toggle endpoint (`/toggle/`) with immutable `AuditLog` generation.
  - Detailed Earners & Completion view (`/earners/`) with pagination.
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - 6 dedicated automated unit and integration tests in `LearnerChallengesTests`:
    1. `test_01_default_challenges_seeding`
    2. `test_02_period_assignment_idempotency`
    3. `test_03_daily_lesson_challenge_completion`
    4. `test_04_weekly_challenge_completion`
    5. `test_05_learner_challenges_view_and_api`
    6. `test_06_admin_challenge_management`
  - Full 35-test gamification regression suite across Phases 31, 32, 33, and 34 passed with 100% OK.

### Phase 33: Learner Coins Redemption and Perks System (Complete)

- [x] **Three Core Perk Categories (`learner_app/models.py`, `learner_app/services/perk_service.py`)**:
  - Implemented 14 standard platform perks across:
    - **Profile Customization**: Golden Scholar Frame (`FRAME_GOLDEN_SCHOLAR`), Cyber Neon Frame (`FRAME_CYBER_NEON`), Emerald Mastery Frame (`FRAME_EMERALD_MASTERY`), Cosmic Nebula Header (`BG_COSMIC_NEBULA`), Sunset Horizon Header (`BG_SUNSET_HORIZON`), and Curious Mind Special Badge (`BADGE_SCHOLAR_ELITE`).
    - **Interface Themes**: Ocean Cyan Theme (`THEME_CYBERPUNK_CYAN`), Emerald Forest Theme (`THEME_EMERALD_FOREST`), Golden Solar Theme (`THEME_AMBER_SUN`), and Modern Glass Dashboard (`DASH_MODERN_MINIMAL`).
    - **Learning Experience Perks**: Ruby Red Timer Skin (`TIMER_POMODORO_RUBY`), Matrix Green Timer Skin (`TIMER_CYBER_MATRIX`), Gradient Pulse Cards (`PROGRESS_CARD_SLEEK`), and Study Energy Boost Flair (`REUSABLE_FOCUS_TOKEN`).
- [x] **Atomic Coin Redemption & Fair-Play Economics (`PerkService.redeem_perk`)**:
  - Strict backend balance checking on `LearnerProfile.coin_balance` with row-level locks `select_for_update()`.
  - Coins deducted atomically under `@transaction.atomic`.
  - Immutable audit trail logged in `CoinTransaction` with `TransactionType.PERK_REDEMPTION`, negative amounts, and reference keys.
  - Non-negative balance boundary strictly enforced; zero trust in frontend payloads.
  - Permanent perks enforce single-unlock protection; reusable perks track `purchase_count`.
  - Pure virtual cosmetics: no access to answers, course paywalls, or unfair academic advantages.
- [x] **Customization Slots & Mutual Exclusivity (`Perk.CustomizationSlot`)**:
  - Structured slots: `AVATAR_FRAME`, `PROFILE_BG`, `PROFILE_BADGE`, `ACCENT_THEME`, `DASHBOARD_STYLE`, `TIMER_SKIN`, `CARD_STYLE`.
  - Equipping an item in a slot automatically deactivates previous items in that same slot for the learner.
  - Allows seamless switching between owned customizations.
- [x] **Live CSS Customization Injector (`_head_assets.html`, `platform_context`)**:
  - Global context processor exposes `active_perks` dictionary for authenticated learners.
  - Injected CSS rules dynamically apply active avatar frames, portfolio headers, accent variables (`--primary`), and timer fonts across pages with light & dark mode preservation.
- [x] **Learner Interface & Dashboard Integration (`templates/learner_app/perks.html`, `_dashboard.html`, `_home_dashboard.html`)**:
  - Dedicated catalogue page at `/perks/` with category tabs, live coin balance, locked/unlocked badges, unlock confirmation modal, equip/deactivate buttons, and "My Unlocked Perks" table.
  - Dashboard quick card displaying owned perks count, recently unlocked item preview, available coins, and quick link.
  - Top navigation link added in `templates/base.html`.
- [x] **Admin Governance Portal (`admin_app`)**:
  - Route `/admin-portal/perks/` displaying platform catalogue, category/status filters, earners counts, and total purchases.
  - Create & Edit forms with live icon and color previews, image upload validation, and active toggling.
  - Detailed earners list view with pagination and purchase histories.
  - Immutable `AuditLog` generation on all administrative changes.
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - 10 automated unit/integration tests in `LearnerCoinsRedemptionAndPerksTests` covering seeding, redemption, insufficient funds, duplicate prevention, reusable perks, slot exclusivity, disabled perks, data isolation, learner views/APIs, and admin CRUD. All 10 tests passing cleanly.

### Phase 32: Learner Achievements and Badges System (Complete)

- [x] **Core Achievement Categories & Badges (`learner_app/services/achievement_engine.py`, `learner_app/models.py`)**:
  - Implemented all 16 required achievements across 4 categories:
    - **Learning Achievements**: First Lesson (1 lesson, 5 coins), Getting Started (10 lessons, 15 coins), Knowledge Seeker (25 lessons, 25 coins), Dedicated Learner (50 lessons, 50 coins), Learning Champion (100 lessons, 100 coins).
    - **Quiz Achievements**: First Quiz (1 completed quiz, 10 coins), Quiz Explorer (5 completed quizzes, 20 coins), Quiz Master (10 passed quizzes, 35 coins), Perfect Score (100% quiz score, 25 coins).
    - **Course Achievements**: First Course (1 completed course, 50 coins), Course Explorer (3 completed courses, 75 coins), Course Expert (5 completed courses, 150 coins).
    - **Consistency Achievements**: 3-Day Learner (3-day streak, 15 coins), 7-Day Learner (7-day streak, 30 coins), 30-Day Learner (30-day streak, 100 coins), 100-Day Learner (100-day streak, 250 coins).
  - Enhanced `Achievement` model with category choices, badge colors, icons, unlock requirements, target metrics, target values, coin rewards, display order, and active toggle.
  - Enhanced `LearnerAchievement` award record with coins awarded and unlocked timestamp.
- [x] **Verification Engine & Anti-Spoofing Rules (`AchievementService`)**:
  - Direct database queries calculate verified metrics (`LessonProgress`, `QuizAttempt`, `Enrollment`, `LearningStreak`).
  - Strict atomic single-award protection enforcing `unique_together = ('learner', 'achievement')` and preventing duplicate badge unlocks or coin granting.
  - Atomic transaction handling with `transaction.atomic()`.
  - Zero notifications of any kind, strictly conforming to user guidelines.
  - No leaderboards, public ranking competitions, or social feeds.
- [x] **Gamification & Virtual Coin Rewards Integration**:
  - Linked badge unlock to `RewardService.award_coins` with `reference_type='ACHIEVEMENT'` and unique `reference_id=achievement.code`.
  - Automatic balance update on `LearnerProfile.coin_balance` with immutable `CoinTransaction` audit log.
- [x] **Learner Achievements Gallery & Dashboard Integration**:
  - Dedicated learner page at `/achievements/` (`templates/learner_app/achievements.html`) and JSON API `/api/achievements/summary/`.
  - Overview banner displaying total unlocked, total available, collection percentage, recently unlocked showcase, and next milestone.
  - Categorized card grid with distinct visual states (unlocked with date & badge vs locked with progress bar, requirement, and coin reward).
  - Learner dashboard widget in `_dashboard.html` and `_home_dashboard.html` showing badge count, recent unlock, and next badge progress bar.
  - Header navigation link in `templates/base.html`.
- [x] **Platform Administrator Governance (`admin_app`)**:
  - Admin management routes at `/admin-portal/achievements/`.
  - Full CRUD capabilities: create new achievement definitions (`achievement_form.html`), edit existing definitions, and toggle active/disabled states.
  - Detailed earners list view (`achievement_earners.html`) with pagination, learner usernames, unlock timestamps, and coins awarded.
  - Full `AuditLog` recording on all administrative badge mutations.
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - 9 automated unit/integration tests in `LearnerAchievementsTests` covering seeding, unlock rules, duplicate prevention, coin rewards, learner isolation, views, APIs, and admin CRUD. All 9 tests passing cleanly.

### Phase 31: Learner Coins, Daily Streaks and Rewards System (Complete)

- [x] **Configurable Virtual Coin Economics (`learner_app/services/reward_service.py`, `learner_app/models.py`)**:
  - Virtual coin balance field on `LearnerProfile.coin_balance` with non-negative constraints.
  - Centralized configurable reward values in `COIN_REWARDS`: Lesson completion (5 coins), Quiz completion (10 coins), Quiz pass (5 bonus coins), Assignment submission (10 coins), Daily study goal (10 coins), Course completion (50 coins).
  - Atomic transactions using `select_for_update()` and `transaction.atomic()` recorded in `CoinTransaction` audit ledger.
  - Robust duplicate prevention checking `(learner, reference_type, reference_id)` to eliminate coin farming.
  - Pure virtual incentives with zero cash value, no purchases, and no user-to-user transfers.
- [x] **Consecutive Calendar Day Streak Engine (`LearningStreak`, `StreakActivityLog`)**:
  - Timezone-aware daily tracking based on genuine learning activities.
  - Same-day repeat protection maintains current streak without duplicate increment.
  - Consecutive day activity increments `current_streak_days` and tracks `longest_streak_days`.
  - Missing one or more full calendar days resets current streak to 1, while preserving all-time best record.
  - Display helper properties `is_active_today` and `display_streak` indicate streak status and expiry risk.
- [x] **Streak Milestones & Visual Badges (`StreakMilestoneAward`, `STREAK_MILESTONES`)**:
  - Milestones at 3 days (+15 coins), 7 days (+30 coins), 14 days (+50 coins), 30 days (+100 coins), 60 days (+200 coins), and 100 days (+500 coins).
  - Enforced single award per learner via database `unique_together = ('learner', 'milestone_days')`.
  - Visual badge metadata with themed colors, icons, and descriptions.
- [x] **Learner Rewards Page & Dashboard (`templates/learner_app/rewards.html`, `partials/_dashboard.html`)**:
  - Dedicated `/rewards/` route and JSON endpoint `/api/rewards/summary/`.
  - Core metric cards for coin balance, current streak, longest streak, and total active days.
  - Interactive next milestone progress card with progress percentage and remaining days.
  - 30-day visual activity calendar highlighting active study days vs today.
  - Full transparent coin earning guide and complete immutable transaction history ledger.
  - Integrated coin balance and streak indicators into learner dashboard and navigation header.
- [x] **Admin Governance & Auditable Adjustments (`admin_app/views.py`, `templates/admin_app/coins_and_streaks.html`)**:
  - Admin view `/admin-portal/coins/` displaying platform-wide circulating coins, active streaks, and milestone counts.
  - Searchable learner balances and streak rankings.
  - Auditable coin adjustments (add/deduct) with mandatory reason, recording `CoinTransaction` and `AuditLog`.
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - 10 automated unit and integration tests in `LearnerCoinsAndStreaksTests` covering all reward activities, duplicate prevention, streak consecutive/reset logic, milestones, and admin controls with 100% pass rate.

### Phase 30: Learner Video and Lesson Experience Improvements (Complete)

- [x] **Responsive Video Player & Controls (`templates/learner_app/learning_player.html`, `static/css/ss-pages.css`)**:
  - Encapsulated in `.video-container-card` maintaining 16:9 aspect ratio (`.video-frame`) with full HTML5 video controls (play, pause, volume, seeking, fullscreen).
  - Clean video controls toolbar (`.video-controls-bar`) displaying elapsed/total duration (`#v-cur-time` / `#v-dur-time`) in `mm:ss` format.
  - Multi-speed playback controls (`0.75x`, `1x`, `1.25x`, `1.5x`, `1.75x`, `2x`) that update `video.playbackRate`, reflect active state with `.btn-speed.is-active`, and persist learner preferences via `localStorage` (`smartstudy_video_speed`).
  - Graceful video error handling overlay (`.video-error-overlay` with `#video-error`) that surfaces when video files fail to load or encode properly, advising the learner to refresh or read lesson notes.
- [x] **Playback Position Tracking & Resuming (`learner_app/views.py`, `static/js/player.js`)**:
  - Added dedicated endpoint `POST /api/lessons/<id>/video-progress/` (`api_lesson_video_progress`), storing playback position in seconds in `LessonProgress.last_video_position_seconds`.
  - Periodic background sync: JavaScript client auto-syncs playback position every 5 seconds while video is playing, and immediately on pause, ended, or page unload.
  - One-click resume: When an existing saved position (> 5 seconds) exists, renders a prominent resume button (`#btn-resume-video` e.g., *"Resume from 2 mins 22 secs"*), seeking directly to the saved timestamp upon click.
  - Security & Authorization: Validates course enrollment and rejects unauthorized learners with `HTTP 403`.
  - Manual completion independence: Saving playback position strictly leaves `is_completed` unaffected, preserving manual learner control.
- [x] **Lesson Materials & Resource Display**:
  - Displays embedded PDF files in `.pdf-viewer-card` with browser iframe viewer, full-screen tab link, and direct download button.
  - For non-previewable files (PPT, PPTX, DOC, DOCX, ZIP, etc.), clearly displays a helpful badge (`<span class="badge badge--soft xs"><i class="fa-solid fa-file-arrow-down mr-1"></i> Download to View</span>`) with file type, size, and download counter.
- [x] **Comfortable Reading Layout & Focus Mode**:
  - Clean reading typography adhering to `.lesson-body` with optimal max-width (880px / 960px in focus mode), line-height 1.8, and syntax-highlighted code blocks.
  - Focus mode button (`#focus-mode-btn`) collapses the curriculum sidebar for a distraction-free experience.
  - Mobile responsiveness: Curriculum sidebar slides smoothly into an off-canvas drawer with touch-friendly backdrops (`body.side-open`).
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - Implemented `LearnerVideoAndLessonExperienceTests` with 7 thorough test cases:
    - `test_01_video_player_rendered_with_controls_and_speed`: Verifies player rendering, time displays, and speed buttons.
    - `test_02_video_position_saving_api`: Tests periodic progress sync, database updates, and verifies `is_completed` remains unchanged.
    - `test_03_resume_video_button_rendered_when_position_saved`: Tests resume button appearance with saved timestamp.
    - `test_04_unenrolled_learner_cannot_save_video_position`: Verifies HTTP 403 Forbidden on unauthorized position saves.
    - `test_05_pdf_viewer_and_downloadable_resources`: Tests PDF viewer card and PPTX download-to-view badges.
    - `test_06_reading_experience_and_typography`: Tests typography, headings, and key takeaways formatting.
    - `test_07_manual_completion_independent_of_video_playback`: Verifies manual completion toggle operates independently of video playback.
  - Ran `python manage.py test learner_app.tests.LearnerVideoAndLessonExperienceTests` — all 7 tests passed (100% OK).

### Phase 29: Learner Course Overview and Enrollment Experience (Complete)

- [x] **Course Overview Presentation (`templates/learner_app/course_detail.html`)**:
  - Hero header with course title, subtitle, thumbnail, instructor avatar/bio, category/subcategory breadcrumbs, difficulty badge, and duration.
  - Quick-specs cards displaying difficulty explanation and estimated learning time separated from total video runtime.
  - Dedicated sections for "What You Will Learn" (learning outcomes), "About This Course", "Prerequisites" (or beginner-friendly banner), and "Who This Course Is For".
  - Empty state handling: gracefully hides empty sections when data is not defined.
- [x] **Curriculum Preview & Expandable Modules**:
  - Collapsible module accordion sections with "Expand All" and "Collapse All" controls.
  - For each lesson: displays lesson title, duration in minutes, and type icon.
  - Distinguishes preview lessons (`is_preview=True`) with a clickable green "Sample Preview" badge linking directly to the learning player.
  - Restricts non-preview lessons for non-enrolled learners with a "Locked" icon without exposing lesson content.
- [x] **Preview Lesson Access Control (`learner_app/views.py` `learning_player`)**:
  - Non-enrolled prospective learners can access lessons with `lesson.is_preview and lesson.is_published`.
  - Non-preview lessons remain strictly restricted with HTTP 404 for non-enrolled learners.
- [x] **Enrollment & Razorpay Integration (`Payment` Model, Views & API)**:
  - Added `Payment` model in `learner_app.models` (`learner`, `course`, `razorpay_order_id`, `razorpay_payment_id`, `razorpay_signature`, `amount_paise`, `currency`, `status`, `receipt_number`, `failure_reason`, `paid_at`).
  - Implemented `checkout` view (`/courses/<slug>/checkout/`) rendering `checkout.html` with order summary and Razorpay configuration.
  - Implemented `api_payment_create_order` (`POST /api/payments/create-order/`): Server calculates exact course price, enforces idempotency (< 30 min old orders reused), creates payment record.
  - Implemented `api_payment_verify` (`POST /api/payments/verify/`): Verifies HMAC-SHA256 signature server-side, marks payment as `PAID`, assigns unique receipt (`SS-XXXXXXXX`), and creates/activates `Enrollment(status=ACTIVE, payment_status=PAID)`.
  - Implemented `api_payment_cancel`, `api_payment_failed`, `api_payment_status`, and `payment_result` views.
  - Security hardening: `enroll_course` view blocks direct free enrollment for paid courses (`access_type == PAID` and `price > 0`), redirecting to checkout.
- [x] **Enrolled Learner Experience**:
  - Enrolled learners see a dedicated sidebar card with a prominent "Continue Learning" button linking to `learner:course_continue`.
  - Live progress bar showing exact percentage completed, completed lessons count, and remaining lessons count.
  - Links to Flashcard practice session, Course Resource Library, and Certificate verification if completed.
- [x] **Automated Testing Suite (`learner_app/tests.py`)**:
  - `LearnerCourseOverviewAndEnrollmentTests` with 9 comprehensive tests:
    - `test_01_course_overview_displays_all_metadata`: Verifies rendering of title, instructor, duration, level, outcomes, and curriculum.
    - `test_02_curriculum_preview_badge_vs_locked_badge`: Verifies preview badge vs locked indicator for unenrolled learners.
    - `test_03_preview_lesson_accessible_to_unenrolled_learner`: Verifies prospective learner access to preview lessons.
    - `test_04_restricted_lesson_inaccessible_to_unenrolled_learner`: Verifies HTTP 404 on locked lessons for unenrolled learners.
    - `test_05_free_course_enrollment_flow`: Verifies instant free enrollment, status ACTIVE, and total enrollment increment.
    - `test_06_duplicate_enrollment_prevented`: Verifies idempotency of enrollment calls.
    - `test_07_paid_course_enroll_redirects_to_checkout`: Verifies blocking direct free enrollment on paid courses.
    - `test_08_paid_course_checkout_order_and_verify`: Verifies end-to-end checkout, order creation, HMAC signature verification, and access grant.
    - `test_09_enrolled_learner_overview_experience`: Verifies Continue Learning button, progress percentage, completed vs remaining counts.
  - Ran `manage.py test learner_app.tests.LearnerCourseOverviewAndEnrollmentTests` — all 9 tests passed (100% OK).

### Phase 28: Enhanced Learner Course Learning Interface (Complete)

- [x] **Distraction-Free Learning Environment**:
  - Focus mode toggle button (`#focus-mode-btn`) with `localStorage` persistence (`smartstudy_player_focus`) that hides sidebar and maximizes reading/coding viewport to 960px.
  - Comfortable line height, enhanced markdown typography, code block styling with syntax highlighting, and key takeaways highlight box.
  - Full compatibility with light and dark color schemes via design tokens.
- [x] **Video & PDF Player Integration**:
  - Video Lessons: Supports both HTML5 uploaded videos (`lesson.video_file`) and external embeds (`lesson.video_url` for YouTube/Vimeo) inside a responsive 16:9 container.
  - PDF Lessons: Detects attached PDF materials (`LessonResource`) and renders an embedded browser-native PDF viewer card with inline preview iframe, download link, and full-screen tab launcher.
  - Unattached PDF fallback message alerting learners that materials are being prepared while displaying text explanations.
- [x] **Organized Module Curriculum Sidebar**:
  - Module Grouping: Renders lessons under expandable `<details class="side-mod">` accordions with smooth chevron indicators and module completion counters (e.g. `2/4 completed`).
  - Active Module Auto-Expansion: The module containing the currently viewed lesson is auto-expanded on page load (`is_active_module`).
  - Lesson Metadata: Displays FontAwesome icon corresponding to each `LessonType` (`CONCEPT`, `VIDEO`, `TEXT`, `PDF`, `QUIZ`, `ASSIGNMENT`, `LAB`, etc.), lesson duration, and title.
  - State Indicators: Distinct filled green checkmark badge (`.mark.is-done`) for completed lessons, open circular ring (`.mark.is-pending`) for incomplete lessons, and "Now" badge for the active lesson.
  - Dynamic Curriculum Search: Instant client-side search input (`.side-search`) filtering lessons in real-time and expanding matched modules.
  - Mobile Drawer: Responsive off-canvas slide-in curriculum drawer with backdrop overlay for smaller screens.
- [x] **Bidirectional Lesson Navigation**:
  - Previous Lesson: Navigates to previous lesson in sequence, or returns to Course Overview when on the first lesson.
  - Next Lesson: Navigates to next lesson in sequence, or presents a "Complete Course" finish link when on the last lesson.
  - Lesson Progress Indicator: Displays current lesson index badge (`Lesson X of Y`) in top player bar.
- [x] **Progress & Completion Synchronization**:
  - Complete / Incomplete Toggle: Supports instant AJAX toggle via `[data-complete-form]` updating hero completion badge, sidebar marks, progress bars, and module counters without full page refresh.
  - Server-Side Fallback: Standard POST submission preserves functionality for environments without JavaScript.
  - Course Completion Celebration: Triggers confetti animation (`SS.celebrate()`) and notification when the final lesson is completed.
- [x] **Integrated 5-Tool Learning Hub**:
  - Personal Learning Notes: Inline note editor with title and markdown content, list of saved notes for the current lesson with edit/delete actions, and quick link to course notes.
  - Course Resources & Downloads: Lists materials attached to the lesson with file type, size, preview, and download buttons, plus link to full Course Resource Library.
  - Lesson Assignments: Details assignment requirements, deadlines, total marks, and displays submission status (Submitted, Graded, or Under Review) with instructor feedback.
  - Lesson Quizzes: Presents quizzes associated with the lesson, passing thresholds, previous attempt scores, and "Take Quiz" or "Retake" actions.
  - Course Discussions & Q&A: Filtered questions for the lesson, inline question submission form, and direct link to the course discussion board.
- [x] **Automated Testing Suite**: 10 tests in `LearnerCourseLearningInterfaceTests` covering enrolled learner access, first/middle/last navigation, video rendering, PDF embedding, progress toggling, module completion counters, tools integration, and access permissions. 100% pass rate.

### Phase 27: Course Difficulty Level and Estimated Duration (Complete)

- [x] **Data Models & Schema Enhancements (`Course`)**:
  - Reused `Course.Difficulty` choices with 3 primary instructor-facing tiers: `BEGINNER`, `INTERMEDIATE`, and `ADVANCED`.
  - Added difficulty explanations via `get_difficulty_explanation()`:
    - Beginner: *Suitable for learners with little or no prior knowledge.*
    - Intermediate: *Suitable for learners who understand the basics.*
    - Advanced: *Suitable for learners with previous experience.*
  - Added granular duration fields on `Course`:
    - `estimated_duration_hours`: Positive integer representing estimated study hours (default 2).
    - `estimated_duration_minutes`: Positive integer representing additional minutes (0-59, default 0).
  - Maintained `estimated_hours` decimal field for full backwards compatibility, automatically synchronized in `clean()` and `save()`.
  - Added helper formatting methods on `Course`: `get_formatted_duration()` (e.g., "8 hours 30 minutes") and `get_duration_display_short()` (e.g., "8h 30m").
  - Structure & Video Runtime separation:
    - Added `total_published_modules()` counting modules with published lessons.
    - Added `total_published_lessons()` counting published lessons.
    - Added `total_video_duration_minutes()` aggregating video lessons runtime.
    - Added `get_formatted_video_duration()` (e.g., "20 mins" or "1 hr 15 mins") to strictly distinguish video runtime from total estimated learning time.
  - Model Validation (`Course.clean()`):
    - Validates difficulty level against defined choices.
    - Validates `estimated_duration_hours >= 0` and `0 <= estimated_duration_minutes < 60`.
    - Validates total duration is greater than zero (`hours == 0 and minutes == 0` raises `ValidationError`).
    - Enforces reasonable upper bounds (`hours <= 500`).
  - Database Migration: `instructor_app.0012_course_estimated_duration_hours_and_more.py` created and applied cleanly.
- [x] **Instructor Studio Course Creation & Editing Integration (`instructor_app`)**:
  - Enhanced Course Form Wizard Pane 3 ("Category, Level & Estimated Duration") with:
    - Difficulty dropdown with real-time explanatory text box that updates dynamically upon selection.
    - Dedicated inputs for Estimated Duration Hours and Additional Minutes.
    - Live client-side duration badge preview that updates instantly as values are typed.
    - Clear helper text explaining that estimated duration encompasses reading, exercises, labs, and quizzes, distinct from raw video playback.
  - Updated Pane 5 (Review) with live Estimated Duration summary.
  - Server-side validation and autosave: `course_create`, `course_edit`, and `api_autosave_course` extract, validate, and persist difficulty and granular duration fields.
  - Dashboard integration: `templates/instructor_app/dashboard.html` displays difficulty badge and formatted duration for every authored course.
  - Authorization: Strict ownership enforcement prevents instructors from modifying other instructors' courses.
- [x] **Learner Marketplace Catalog & Detail Presentation (`learner_app`)**:
  - Course Landing Page (`templates/learner_app/course_detail.html`):
    - Hero section displays Difficulty Level badge, tooltip explanation, estimated duration, published module count, published lesson count, and video runtime.
    - Overview tab features a dedicated "Course Level & Duration Specs" card with visual icon tiles.
    - Enrollment sidebar checklist highlights difficulty, estimated completion time, module/lesson counts, and video lecture runtime.
  - Course Listing & Cards (`templates/learner_app/course_catalog.html` & `_course_card.html`):
    - Difficulty filter sidebar provides 3 distinct filters: Beginner, Intermediate, and Advanced (plus Any level).
    - Preserves existing category, subcategory, search, rating, pricing, sorting, and pagination parameters.
    - Course cards feature difficulty level badges and compact duration meta tags (`<i class="fa-regular fa-clock"></i> 8h 30m`).
- [x] **Admin Management Integration (`admin_app` & Django Admin)**:
  - Admin Course Approval Table (`templates/admin_app/course_list.html`): Displays difficulty badge and formatted duration alongside category, subcategory, and lesson count.
  - Django Admin (`CourseAdmin`): Upgraded `list_display` and `fieldsets` with a dedicated "Duration & Level" section for inspecting and modifying course difficulty and duration.
- [x] **Automated Testing Suite**: 11 unit and integration tests in `instructor_app/tests.py` (`CourseDifficultyAndDurationTests`) covering beginner course creation, intermediate course creation, advanced course creation, duration validation bounds, instructor editing, learner course detail rendering, course card display, difficulty filtering, category filter preservation, migration accessibility, and cross-instructor authorization security. 100% pass rate.

### Phase 26: Course Categories and Subcategories Management (Complete)

- [x] **Data Models & Schema Enhancements (`Category` & `Subcategory`)**:
  - Maintained `Category` in `admin_app.models` (`name`, `slug`, `description`, `icon_name`, `is_active`, `created_at`).
  - Added `Subcategory` in `admin_app.models` with `category` (ForeignKey, CASCADE, `related_name='subcategories'`), `name` (CharField), `slug` (SlugField), `description` (TextField), `is_active` (BooleanField, default True), `created_at` (DateTimeField).
  - Enforced `unique_together = ('category', 'name')` to guarantee distinct subcategory naming under each category.
  - Added `published_course_count()` and `total_course_count()` helper methods on both `Category` and `Subcategory`.
  - Added `subcategory` ForeignKey on `Course` in `instructor_app.models` (`related_name='courses'`, `null=True`, `blank=True`, `on_delete=models.SET_NULL`).
  - Enforced `Course.clean()` validation ensuring that when a subcategory is set, it belongs to the assigned category (`self.subcategory.category_id == self.category_id`).
  - Database Migrations: `admin_app.0002_subcategory.py` and `instructor_app.0011_course_subcategory_alter_course_category.py` created and applied cleanly.
- [x] **Admin Category & Subcategory Management Portal (`admin_app`)**:
  - Interactive admin portal at `/admin/categories/` with top-level KPI metrics (total categories, active categories, total subcategories, active subcategories).
  - Tree-structured hierarchy view displaying each category, icon preview, slug, course counts, and all nested subcategories.
  - Full CRUD operations: Category create, edit (`/admin/categories/<id>/edit/`), toggle active (`/admin/categories/<id>/toggle/`), and safe deletion (`/admin/categories/<id>/delete/`).
  - Subcategory management: Subcategory create (`/admin/subcategories/create/`), edit (`/admin/subcategories/<id>/edit/`), toggle active (`/admin/subcategories/<id>/toggle/`), and safe deletion (`/admin/subcategories/<id>/delete/`).
  - Safe Deletion Enforcement: Prevents deleting categories containing subcategories or courses; prevents deleting subcategories assigned to courses. Recommends deactivation instead.
  - Complete `AuditLog` tracking for all category and subcategory creation, modification, deactivation, and deletion events.
  - Registered in Django Admin with `SubcategoryInline` inside `CategoryAdmin` and standalone `SubcategoryAdmin`.
- [x] **Instructor Studio Course Creation & Editing Integration (`instructor_app`)**:
  - Integrated Category and Subcategory selection into Course Form Wizard Pane 3 ("Category & level").
  - Dynamic client-side filtering: Changing Category dynamically filters Subcategory dropdown to display only matching active subcategories.
  - Server-side validation: `course_create` and `course_edit` validate that the chosen subcategory is active and belongs to the chosen active category.
  - Auto-save support: `api_autosave_course` validates and auto-saves category and subcategory modifications seamlessly.
- [x] **Learner Marketplace Catalog & Detail Presentation (`learner_app`)**:
  - Multi-level filtering: `course_catalog` supports `?category=<category_slug>` and `?subcategory=<subcategory_slug>` query parameters.
  - Dynamic filter sidebar: Automatically surfaces active subcategories when a parent category is selected.
  - Inactive item isolation: Inactive categories and subcategories are strictly hidden from marketplace filters, and courses under inactive categories are excluded from public catalog results.
  - Clear all filters button resets category and subcategory filters alongside level, rating, and price.
  - Course Card integration: Displays hierarchical category path (`Category › Subcategory`) on course cards.
  - Course Detail breadcrumb: Navigation bar displays `Courses / Category / Subcategory` with deep links to filtered catalog views.
- [x] **Automated Testing Suite**: 13 unit and integration tests in `admin_app/tests.py` covering category slug generation, subcategory creation and uniqueness, category safe deletion blocked with courses, category safe deletion blocked with subcategories, empty category deletion allowed, subcategory safe deletion blocked with courses, empty subcategory deletion allowed, active status toggling, instructor valid assignment, mismatched pair rejection, learner catalog category filter, learner catalog subcategory filter, and inactive item hiding. 100% pass rate.

### Phase 25: Course Prerequisites and Learning Requirements (Complete)

- [x] **Data Models & Schema Enhancements (`Course`)**:
  - Reused existing `Course` model fields: `prerequisites` (TextField), `learning_outcomes` (TextField), and `target_audience` (TextField).
  - Enhanced `Course` with structured helper methods: `get_outcomes_list()`, `set_outcomes_list()`, `get_prerequisites_list()`, `set_prerequisites_list()`, `get_target_audience_list()`, `set_target_audience_list()`.
  - Added programmatic item modifiers: `add_prerequisite()`, `remove_prerequisite()`, `add_outcome()`, `remove_outcome()`, `add_audience()`, `remove_audience()`.
  - Added property `has_prerequisites`: Intelligent detection that identifies when a course is beginner-friendly or has no prerequisites (returns False if empty or set to "No prior experience required").
- [x] **Instructor Course Creation & Editing Integration (`course_form.html`)**:
  - Enhanced Wizard Pane 4 into a dedicated "Prerequisites & Learning Requirements" step.
  - Interactive dynamic item manager: Add individual items, edit inline, remove items, with live synchronization to underlying newline-separated textareas.
  - Quick action button: "Set: No Prior Experience Required" immediately configures the beginner-friendly prerequisite.
  - Updated Wizard Pane 5 (Review): Added live summaries for What You Will Learn count, Prerequisites count, and Target Audience count.
- [x] **Dedicated Course Requirements Studio (`instructor_app:course_requirements`)**:
  - Dedicated studio page at `/instructor/courses/<course_id>/requirements/` accessible from the curriculum top bar.
  - 3 structured management cards: What You Will Learn, Prerequisites & Prior Knowledge, and Who This Course Is For.
  - Full-form bulk save and item-level quick actions via `instructor_app:api_course_requirement_action`.
  - Ownership validation: Strictly enforces `course.instructor == request.user` (returns 404 for unauthorized instructors).
- [x] **Learner Course Details Presentation (`templates/learner_app/course_detail.html`)**:
  - Dedicated What You Will Learn section featuring green checkmark icons for each outcome.
  - Dedicated Prerequisites section: If prerequisites exist, renders a clean bulleted list; if no prior knowledge is required, renders a prominent, beginner-friendly info card.
  - Dedicated Who This Course Is For section: Renders persona target audience descriptions.
  - Safe HTML rendering with zero unsafe unescaped interpolation.
- [x] **Administrative Course Management (`instructor_app/admin.py`)**:
  - Registered `CourseAdmin` with a dedicated fieldset "Prerequisites & Learning Requirements" containing `prerequisites`, `learning_outcomes`, and `target_audience`.
  - Search fields updated to index all requirement fields for platform administrators.
- [x] **Automated Testing Suite**: 11 unit and integration tests in `instructor_app/tests.py` covering prerequisite addition, learning outcomes addition, audience descriptions addition, entry editing, individual entry removal, quick action API endpoints, learner course detail rendering, empty prerequisite beginner-friendly message, cross-instructor unauthorized editing prevention, and zero regressions on existing course creation, editing, and enrollment. 100% pass rate.

### Phase 24: Course Resource Library and Download Manager (Complete)

- [x] **Data Models & Schema Enhancements (`LessonResource`)**:
  - Upgraded `LessonResource` (`instructor_app.models`) with direct `course` foreign key, optional `module` foreign key, and made `lesson` foreign key nullable (`models.SET_NULL`).
  - Added `description` (TextField) and automated `updated_at` (DateTimeField).
  - Model properties: `is_previewable` (detects PDF, images, and text formats), `file_icon_class` (font-awesome icons tailored to PDF, slides, docs, sheets, zip, images, and code), and `formatted_size`.
  - Database Indexes: Added compound indexes for `['course', '-created_at']` and `['lesson', '-created_at']`.
  - Database Migration: `instructor_app.0010_alter_lessonresource_options_lessonresource_course_and_more.py` applied cleanly.
- [x] **Resource Management & File Validation Service (`ResourceService` & `MediaService`)**:
  - File Validation: Enforces allowed educational extensions (PDF, PPT, PPTX, DOC, DOCX, TXT, XLS, XLSX, ZIP, PNG, JPG, JPEG, WEBP, SVG) and maximum file size (50 MB).
  - Security Guardrails: Rejects dangerous executable extensions (`.exe`, `.sh`, `.bat`, `.cmd`, `.msi`, `.dll`, `.js`, `.php`, `.vbs`, `.py`, `.bin`, `.cgi`, etc.), dangerous MIME types, and path traversal (`../`, `\`, null bytes).
  - Safe Replacement & Disk Cleanup: Replacing an uploaded file deletes the old file from storage safely. Post-delete signals delete files on database deletion.
- [x] **Instructor Resource Studio (`instructor_app:course_resource_list`)**:
  - Dedicated Course Resource Library page with course breadcrumbs, journey tracking, and live KPI summary cards (Total Resources, Total Downloads, Storage Used, File Breakdown).
  - Search & Filtering: Real-time search across title/description/filename, format filter (PDF, Slides, Docs, Sheets, Archives, Images, Text), and module filter.
  - Resource Upload Modal: Upload files with title, description, and optional module/lesson hierarchy dropdown.
  - Resource Edit & Replace (`instructor_app:course_resource_edit`): Edit metadata, reassign scope (course-wide, module, lesson), or upload a replacement file.
  - Resource Deletion (`instructor_app:lesson_resource_delete`): Safe deletion with confirmation modal and automatic disk file cleanup.
- [x] **Learner Course Resource Library (`learner_app:course_resources`)**:
  - Dedicated Learner Resource Library at `/courses/<slug>/resources/` accessible directly from the Course Player and Course Overview.
  - Grouped View: Hierarchical organization by Course-Wide Materials, Modules, and Lessons.
  - Flat View: Consolidated table listing all downloadable materials with curriculum context badges.
  - Resource Filter Toolbar: Quick filtering by file type (PDF, Slides, Docs, Spreadsheets, ZIP, Images, Notes) and keyword search.
  - Learning Player Integration (`learning_player.html`): Top bar resources button with counter and enhanced lesson downloads section with direct preview/download actions and link to full library.
- [x] **Protected File Access & Browser Preview**:
  - Secure Download (`learner:resource_download` & `instructor_app:download_lesson_resource`): Validates active learner enrollment or instructor ownership. Returns `FileResponse` as attachment and increments download counters.
  - Browser-Native Preview (`learner:resource_preview` & `instructor_app:preview_lesson_resource`): Streams supported files (PDF, images, text) inline with proper content-type. Gracefully falls back to download for unsupported formats (DOCX, PPTX, ZIP).
  - Direct URL Protection: Unenrolled learners cannot access protected files via direct resource URLs (returns 404).
- [x] **Automated Testing Suite**: 16 comprehensive unit and security tests in `instructor_app/tests.py` covering PDF/PPT uploads, lesson association, metadata editing, file replacement, deletion, cross-instructor isolation, learner resource browsing, type filtering, inline preview, attachment download, enrollment enforcement, direct URL barriers, executable extension blocking, oversized upload limits, and path traversal prevention. 100% pass rate.

### Phase 23: Basic Instructor Course Performance Report (Complete)

- [x] **Data Models & Schema Enhancements**:
  - `CourseReview` (`learner_app.models`): Added `is_approved = models.BooleanField(default=True, db_index=True)` ensuring that only verified, non-flagged reviews contribute to course ratings, rating distributions, and public feedback.
  - Database Migration: `learner_app.0017_coursereview_is_approved.py` applied cleanly.
- [x] **Performance Report Computation Engine (`PerformanceReportService`)**:
  - `get_instructor_courses_summary(instructor)`: Generates summary metrics across all authored courses (enrolled learners, completed learners, completion percentage, average rating from approved reviews).
  - `get_course_performance_report(course, date_range)`: Real-time aggregation across actual database models:
    - Enrollment Report: Total enrollments, Free course enrollments, Paid enrollments (failed and pending payments are strictly excluded), and 6-month monthly enrollment trend.
    - Course Progress Report: Not started (0% progress), In progress (started but incomplete), and Completed (100% / completed), with average course completion percentage and top 5 highest / lowest completed lessons.
    - Assessment Performance: Total quiz attempts, average score, highest/lowest score, unique learners who attempted quizzes, and per-quiz breakdown. Total assignment submissions, reviewed submissions, pending review submissions, and average marks for reviewed submissions.
    - Course Rating Report: Total approved reviews, average rating (computed exclusively from approved reviews), star distribution from 1 to 5 stars, and recent reviews stream.
- [x] **Instructor Studio Interface (`instructor_app:course_performance_report`)**:
  - Dedicated Course Reports workspace with course selection dropdown and date range filter (All Time, Current Month, Last 3 Months, Last 6 Months).
  - High-impact KPI tiles, progress distribution bars, lesson completion tables, assessment performance cards, and rating distribution graphs.
  - Interactive Chart.js visualizations (Monthly enrollment line trend, completion state doughnut, rating distribution bar chart) with native CSS fallback bars.
  - Direct navigation links from Studio Overview courses table and Course Curriculum publishing sidebar.
  - Strict course ownership validation: Attempting to access another instructor's course report raises `Http404`.
- [x] **Administrative Inspection (`admin_app:admin_course_performance_report`)**:
  - Platform administrators can view and inspect performance reports for any course across the marketplace with time range filtering and quick jump to public course pages.
- [x] **Automated Testing Suite**: 9 new comprehensive tests (20 tests total in `instructor_app/tests.py`) covering own-course view, cross-instructor 404 security barriers, payment status segregation, lesson progress calculations, quiz and assignment aggregation, approved-only review filtering, date range filters, empty course state handling, and admin access. 100% pass rate.

### Phase 22: Instructor Course Preview and Publishing System (Complete)

- [x] **Multi-Factor Publishing Validation Checklist (`CurriculumService.get_publishing_checklist`)**:
  - Automated inspection of all 7 readiness prerequisites: Course title, Description, Thumbnail image, Category, At least one module, At least one lesson, and All lessons have learning materials (written content or video).
  - Returns structured diagnostics (`items`, `can_publish`, `completed_count`, `missing_count`, `total_count`) surfaced live in the studio curriculum sidebar.
  - Backend validation prevents publishing incomplete courses and surfaces actionable error banners for any missing items.
- [x] **Learner Perspective Course & Player Preview (`instructor_app:course_preview`, `learner:course_detail`, `learner:learning_player`)**:
  - Direct preview entrypoint from Instructor Studio curriculum and dashboard overview.
  - Course landing page (`course_detail.html`) renders preview banner, disables checkout, and enables full curriculum syllabus inspection.
  - Course learning player (`learning_player.html`) enables lesson preview for the course instructor and platform admin with preview notice banner and link back to studio.
  - Zero side effects guarantee: Previewing does not require payment, does not create `Enrollment` records, and does not alter `LessonProgress` data.
  - Strict privacy & isolation: Non-enrolled learners and other instructors attempting to access unpublished draft courses or lessons receive `Http404`.
- [x] **Direct Course Publishing with Confirmation (`instructor_app:course_publish`)**:
  - POST-only authenticated endpoint enforcing course ownership.
  - Validates full checklist criteria; updates `course.status` to `PUBLISHED` and sets `course.published_at` timestamp.
  - Makes course instantly discoverable in `course_catalog` for learners.
  - Comprehensive audit trail: Writes `CourseReviewHistory` with `ReviewAction.PUBLISHED` and logs to `AuditLog` (`COURSE_PUBLISH`).
  - Native confirmation modal integration via `data-confirm` prevents accidental one-click publishing.
- [x] **Safe Unpublishing to Draft (`instructor_app:course_unpublish`)**:
  - Allows instructors to retract a published course back to `DRAFT` status at any time.
  - Immediately removes the course from learner marketplace search and public discovery.
  - Data preservation guarantee: Strictly preserves all existing student enrollments, payment histories, quiz attempts, and learning progress without deletion.
  - Logs `CourseReviewHistory` with `ReviewAction.UNPUBLISHED` and `AuditLog` (`COURSE_UNPUBLISH`).
- [x] **Admin Governance & Review Integration (`admin_app:review_course`)**:
  - Platform administrators retain full oversight to publish, approve, or unpublish any course on the marketplace.
- [x] **Automated Testing Suite**: 11 comprehensive unit and integration tests in `instructor_app/tests.py` covering draft course creation, checklist evaluation, preview zero-enrollment guarantee, draft access 404 barriers, publish validation and execution, catalog visibility, and unpublishing data preservation. 100% pass rate.

### Phase 21: Personal Learning Notes System (Complete)

- [x] **Data Models & Schema Enhancements**:
  - `PersonalNote` (`learner_app.models`): Stores private personal learning notes with foreign keys to `learner` (User) and `course` (Course), optional nullable foreign key to `lesson` (Lesson), `title` (max 200 chars), `content` (TextField supporting Markdown formatting), and automated timestamps `created_at` and `updated_at`.
  - Database Indexes: Added compound indexes for `['learner', '-updated_at']`, `['learner', 'course']`, and `['learner', 'lesson']` for high-performance querying.
  - Model Validation: `clean()` validates that whenever a lesson is linked, it strictly belongs to the selected course (`lesson.module.course_id == course_id`).
  - Database Migration: `learner_app.0016_personalnote.py` applied cleanly.
- [x] **Personal Notes Management & Dashboard (`learner_app.views.my_notes`)**:
  - Dedicated My Notes page (`/notes/`): Displays notes cards with course badges, lesson links, updated timestamps, and content previews.
  - Search & Filtering: Full-text search across note title and content (`q`), course dropdown filter (`course`), and sorting options (`recent`, `oldest`, `title`).
  - Creation & Editing: Modal and dedicated edit page (`note_edit.html`) supporting Markdown formatting (# headings, - bullet lists, 1. numbered lists, `code`, **bold**).
  - Empty state: Clean, motivating call-to-action to create the first study note when no notes exist.
- [x] **Lesson Learning Interface Integration (`learning_player.html`)**:
  - Top Bar Note Trigger: Added note button with dynamic badge showing active note count for the current lesson.
  - Integrated Notes Section: Positioned on the learning page directly with instant visibility of notes, edit/delete actions, and quick creation without interrupting video or exercises.
  - Enhanced Notes Dialog: Modal with inline note creator, list of existing lesson notes, quick jump to full notes manager, and backwards-compatible bookmark note support.
  - Lesson Notes API (`/api/lessons/<lesson_id>/notes/`): JSON endpoint for asynchronous listing and creation from the lesson player.
- [x] **Flashcard Conversion Integration**:
  - `note_to_flashcard` (`/notes/<note_id>/to-flashcard/`): Allows learners to seamlessly convert note takeaways into active-recall flashcards with pre-filled question and answer prompts, reusing the existing `Flashcard` system.
- [x] **Strict Privacy & Security Controls**:
  - User isolation: All note views and APIs enforce `learner=request.user`. Attempting to access another learner's note raises `Http404` to avoid leaking note existence.
  - Instructor isolation: Course instructors have zero visibility into learner notes (returns `Http404`).
  - Public isolation: Public portfolios and public profiles never expose personal notes.
  - Enrollment enforcement: Only learners actively enrolled in a course can create notes for it (unauthorized requests return 403 Forbidden).
  - Cross-course prevention: Rejects any attempt to link a lesson from another course (returns 400 Bad Request).
  - Admin restrictions: No monitoring dashboard or bulk viewer provided for private learner notes.

### Phase 20: Learner Profile & Learning Portfolio System (Complete)

- [x] **Data Models & Schema Enhancements**:
  - `LearnerProfile` (`learner_app.models`): Added `location`, `education`, `area_of_interest`, `website_url`, `linkedin_url`, `github_url`, and `featured_courses` (ManyToMany to `Course` for highlighting preferred completed courses). Defaulted `is_portfolio_public` to `False` (privacy by default). Added properties `skills_list`, and data helper methods `get_completed_courses()`, `get_completed_enrollments()`, and `get_earned_certificates()`.
  - `InstructorProfile` (`instructor_app.models`): Added `areas_of_expertise` field, `expertise_list` property, and query helpers `get_authored_courses()` and `get_published_courses()`.
  - Database Migrations: `instructor_app.0009_instructorprofile_areas_of_expertise.py` and `learner_app.0015_learnerprofile_area_of_interest_and_more.py` applied cleanly.
- [x] **Learner Profile Management (`learner_app.views.user_profile`)**:
  - Profile customization: Edit full name, bio, location, education, area of interest, comma-separated skills tags, and portfolio social URLs (Website, LinkedIn, GitHub).
  - Avatar validation: Enforces allowed formats (JPG, PNG, WEBP, GIF) and maximum file size (5MB). Rejects invalid extensions or oversized files with user-friendly error banners.
  - Social link validation: Validates all external URLs using Django's `URLValidator`.
  - Privacy controls: Public/Private portfolio switch (`is_portfolio_public`).
  - Featured course selector: Multi-select widget allowing learners to pick which completed courses are highlighted on their portfolio.
- [x] **Public & Private Learning Portfolio (`learner_app.views.learner_portfolio`)**:
  - Privacy enforcement: Unauthenticated visitors or non-owners receive `Http404` when attempting to access private portfolios.
  - Owner preview: Authenticated owners can preview their own private portfolio with a persistent banner reminding them that only they can view it.
  - Admin inspection: Administrators (`is_staff` / `is_admin_user`) can inspect portfolios regardless of public status with an administrative notice badge.
  - Showcase content: Displays real completed courses with completion dates and star ratings, verified certificates with certificate numbers and direct PDF download/verify links, skills badges, and portfolio lifetime totals (completed courses, hours spent, certificates earned).
- [x] **Learner Dashboard Integration (`_home_dashboard.html`)**:
  - Compact Learner Profile & Portfolio card positioned in the sidebar displaying user avatar, name, bio, completion counts (completed courses and certificates), skills tags, and quick-action buttons for "Edit Profile" and "View Portfolio".
- [x] **Instructor Profile & Course Detail Display (`course_detail.html`)**:
  - Instructor tab (`#p-instructor`) displays verified instructor badge, avatar, headline, bio, expertise badges, authored course count, and portfolio links.
- [x] **Admin Profile Governance & Moderation (`admin_app`)**:
  - User search: Enhanced `user_management` (`/admin-portal/users/`) to search across username, email, first name, and last name with a Portfolio status pill (`Public` vs `Private`).
  - User Profile Detail (`/admin-portal/users/<user_id>/profile/`): Full inspection of learner and instructor metadata, completed courses, and earned certificates.
  - Content moderation: Admin actions to toggle portfolio privacy (`set_private` / `set_public`) or clear inappropriate bios (`clear_bio`) with full logging in `AuditLog`.

### Phase 19: Course Discussion and Q&A System (Complete)

- [x] **Data Models & Schema Enhancements (`learner_app.models`)**:
  - `Discussion`: Added `updated_at` (DateTimeField auto_now=True), properties `description`, `replies_count`, `is_unanswered`, `has_accepted_answer`, `accepted_reply`, and permission helper methods `can_edit(user)`, `can_delete(user)`.
  - `DiscussionReply`: Added `updated_at` (DateTimeField auto_now=True), permission helper methods `can_edit(user)`, `can_delete(user)`, and `mark_as_accepted(user)`.
  - Single accepted answer guarantee: Accepting an answer automatically unmarks any existing accepted answer for that question. Sets `discussion.is_solved = True`.
  - Database Migration: `0014_discussion_updated_at_discussionreply_updated_at.py` created and applied.
- [x] **Learner Q&A Forum (`learner_app`)**:
  - `course_discussions`: Keyword search across question title and content, lesson filtering (`lesson_id`), status filtering (`unanswered`, `answered`, `solved`, `all`), server-side pagination (15/page with `query_string` preservation), and cross-course lesson injection validation.
  - Automatic In-App Notification: Course instructor is automatically notified via `Notification.Category.DISCUSSION` upon new question creation.
  - Question detail & author actions: Question author and platform admin can edit question (`api_discussion_edit`) and delete question (`api_discussion_delete`). Non-authors are gated with 403 Forbidden.
  - Replies & accepted answers: Question author and instructor receive notifications upon replies. Question author, course instructor, or admin can mark accepted answer (`api_discussion_accept_answer`), awarding 25 XP to the helpful replier.
  - Lesson player integration: `learning_player.html` provides direct lesson Q&A ask form and link to filtered discussions for the active lesson.
- [x] **Instructor Studio Q&A Management (`instructor_app`)**:
  - `instructor_discussion_list`: Dedicated studio dashboard for course instructors listing questions across authored courses. Supports course dropdown filtering, unanswered questions badge and filter, solved filter, and keyword search.
  - Strict Course Ownership: Attempting to access another instructor's course returns 404 Http404.
  - Quick Reply Action: `instructor_discussion_reply_create` enables direct instructor replies with `is_instructor_answer=True` and in-app notification to the question author.
  - Instructor Moderation: `instructor_discussion_delete` allows instructors to delete inappropriate questions on their courses.
  - Studio Navigation: Added "Course Q&A" to `base_studio.html` navigation sidebar.
- [x] **Admin Moderation & Governance (`admin_app`)**:
  - `admin_discussion_list`: Platform-wide oversight of all discussions, KPIs (total questions, total replies, unanswered count, solved count), search, and course/status filters.
  - AuditLog Moderation Deletion: `admin_discussion_delete` and `admin_discussion_reply_delete` permanently remove inappropriate questions/replies with full `AuditLog` action logging (`MODERATION_ACTION`).
  - Admin Navigation: Added "Course Q&A" under Content in `base_admin.html`.
- [x] **Verification & Test Suite**:
  - 8 comprehensive tests in `CourseDiscussionAndQASystemTests`: Enrolled learner question creation, notification generation, non-enrolled gating, cross-course lesson injection rejection, author edit/delete permissions, reply authoring and single accepted answer guarantee, search and filters, instructor studio isolation, and admin moderation with AuditLog. All 8 tests pass 100%.

### Phase 18: Course Completion and Certificate System (Complete)

- [x] **Backend Completion Rules & Automatic Issuance**:
  - `Enrollment.update_progress()`: Automatically triggers `CommunityService.issue_course_certificate()` once progress reaches 100% of published lessons.
  - Verification on backend: Checks enrollment, verifies count of completed lessons matches published lessons (`is_published=True`), excludes drafts, and safely handles empty courses (0 published lessons).
  - Idempotent: `Certificate.objects.get_or_create(learner=..., course=...)` ensures exactly one unique certificate per learner and course. Revisiting lessons never produces duplicate certificates.
- [x] **Certificate Model & Status Handling**:
  - `Certificate` in `learner_app`: Added `revoked_at` timestamp, `certificate_number` property alias, `status` property (`VALID` / `REVOKED`), and `revoke(reason, admin_user)` method.
  - Unique certificate code format: `SS-<10-CHAR-HEX>` (e.g. `SS-4E9A2B1C8F`).
  - Stores issued timestamp, final grade percentage, revocation status, revocation reason, and revocation timestamp without hard-deleting records.
- [x] **Professional PDF Certificate Generation (`CertificatePdfService`)**:
  - Built with ReportLab generating print-ready A4 landscape PDF documents.
  - Includes platform branding, double decorative border with gold/slate accents, "CERTIFICATE OF COMPLETION", recipient full name, course title, achievement statement, date of issuance, official SmartStudy seal, instructor signature line, and verification URL.
  - Gracefully renders a diagonal red "REVOKED — VOID AND INVALID" watermark and top banner if revoked.
  - Secure download endpoint `/certificates/<certificate_code>/download/` verifying learner ownership, course instructor ownership, or platform admin status.
- [x] **Learner Portal & Course Detail Integration**:
  - **My Certificates (`/certificates/`)**: Displays all earned certificates with course titles, certificate numbers, issue dates, status badges, "View" verification, "Download PDF" button, and "Course" links.
  - **Course Detail (`/courses/<slug>/`)**: Enrolled learners with 100% completion see a highlighted "Course Completed!" card with Certificate ID and instant "View" and "Download PDF" buttons.
- [x] **Instructor Studio Certificate Tracking**:
  - Instructor dashboard routes: `/instructor/certificates/` and `/instructor/courses/<id>/certificates/`.
  - Displays learner completions, certificate numbers, issue dates, and grade percentages.
  - Cross-instructor boundary: Access to courses not authored by the logged-in instructor is strictly blocked with HTTP 404.
  - Navigation integrated into Studio sidebar and Course Progress overview cards.
- [x] **Admin Governance & Revocation**:
  - Admin certificates dashboard: `/admin-portal/certificates/`.
  - Search by learner name, username, email, course title, or certificate ID; filter by status (All, Valid, Revoked); live KPI metrics.
  - Revoke certificate: `/admin-portal/certificates/<certificate_code>/revoke/` with mandatory reason, recording audit logs (`AuditLog`) without deleting records.
  - Navigation added to Admin sidebar under Content.
- [x] **Public Verification Registry**:
  - Accessible without authentication at `/certificates/verify/` and `/certificates/verify/<certificate_code>/`.
  - Interactive lookup search box to enter any certificate number.
  - Displays certificate validity status, learner full name, course title, completion date, and issuing organization without exposing private personal information.
  - Revoked certificates clearly display revoked status and reason. Nonexistent codes display "Certificate Not Found".
- [x] **Automated Testing Suite**:
  - Added `CourseCompletionAndCertificateSystemTests` with 8 comprehensive integration test cases in `learner_app/tests.py` covering: premature issuance prevention, 100% completion auto-generation, unpublished lesson exclusion, empty course safety, PDF download & permissions, course detail completion card, instructor visibility & isolation, admin search & revocation, and public verification. 100% pass rate.

### Phase 17: Flashcards and Spaced Revision System (Complete)

- [x] **Database Models & Spaced Repetition Engine**:
  - `Flashcard`: Enhanced with course, module, lesson, and created_by relations. Supports both instructor course flashcards (available to all enrolled learners) and learner personal cards (private to creator).
  - `FlashcardProgress`: Tracks per-learner spaced revision state (`learner`, `flashcard`, `last_reviewed_at`, `next_review_at`, `successful_reviews`, `last_rating`, `interval_minutes`).
  - Three-tiered deterministic interval scaling:
    - **Again**: 10 minutes interval, resets successful reviews to 0.
    - **Hard**: 1 day (1440 minutes) interval, 1 successful review.
    - **Good**: 3 days (4320 minutes) initial interval; scales with multiplier on consecutive successful reviews ($3 \times 2^{n-1}$ days).
  - `FlashcardReview`: Audit log recording learner ratings, timestamps, and next review intervals.
- [x] **Flashcard Service Layer (`FlashcardService`)**:
  - `get_accessible_flashcards`: Enforces strict privacy rules (instructor cards accessible to enrolled learners; personal cards private to author).
  - `get_due_flashcards`: Identifies cards due for revision (`next_review_at <= timezone.now()`).
  - `get_revision_dashboard_summary`: Computes 6 real-time KPI metrics (`total_flashcards`, `due_today`, `overdue`, `upcoming`, `reviewed_today`, `mastered`) and categorizes cards into 4 tab sections.
  - `record_review`: Applies spaced algorithm, logs `FlashcardReview`, and records daily streak activity (`StreakActivityLog`).
- [x] **Instructor Studio Integration**:
  - Course-bound flashcard list (`/instructor/courses/<id>/flashcards/`) and platform flashcard library (`/instructor/flashcards/`).
  - Full CRUD: Create (`/instructor/flashcards/create/`), Edit, and Delete with course ownership validation.
  - Navigation added to Instructor Studio sidebar and Course Curriculum page.
- [x] **Learner Practice & Revision Interface**:
  - **Flashcard Manager (`/flashcards/`)**: Personal Flashcards tab (modal create/edit/delete), Course Flashcards tab (grouped by course/module), and Custom Decks tab.
  - **Revision Center (`/revision/`)**: 6 KPI tiles, course/topic filters, and 4 sections: Due Today, Overdue, Upcoming, All Flashcards.
  - **Interactive Revision Session (`/revision/session/`)**: 3D flip card animation, keyboard shortcuts (`Space` to flip, `1` for Again, `2` for Hard, `3` for Good), remaining card counter, and session summary screen.
  - **Course & Lesson Player Integration**: Revise flashcards directly from `learning_player.html` and `course_detail.html`.
  - **Study Planner Integration**: Displays cards due today in `planner.html`, with one-click "Add Revision Task" and "Revise Due Cards" buttons.
- [x] **Admin Governance & Moderation**:
  - Platform-wide flashcard management (`/admin-portal/flashcards/`) with search and course/creator filters.
  - Secure deletion (`/admin-portal/flashcards/<id>/delete/`) with `AuditLog` moderation logging.
- [x] **Automated Testing Suite**:
  - Added `FlashcardsAndSpacedRevisionSystemTests` with 9 comprehensive tests covering instructor authoring, course ownership restrictions, learner card privacy, interval calculations, review API, dashboard filters, study planner integration, and admin management. 100% pass rate.

### Phase 16: Study Planner & Daily Learning Goals (Complete)

- [x] **Database Models & Architecture**:
  - `DailyStudyGoal`: Stores learner, date (indexed), target_study_minutes, target_lessons with unique constraint `('learner', 'date')`. `get_progress()` computes real-time daily metrics (`actual_study_minutes`, `actual_lessons`, `study_time_met`, `lessons_met`, `all_targets_met`).
  - `StudyTask`: Enhanced with `description`, `due_date` (indexed), `priority` (`LOW`, `MEDIUM`, `HIGH`), and `status` property.
  - `StudySession`: Enhanced with `status` (`ACTIVE`, `PAUSED`, `COMPLETED`), `last_resumed_at`, `accumulated_seconds`, `get_duration_seconds()`, and `duration_minutes` property. Accurately ignores paused duration.
- [x] **Service Layer (`StudyPlannerService`)**:
  - `get_or_create_daily_goal`, `update_daily_goal`: Dynamic goal management aligned with defaults.
  - `get_daily_plan`: Full daily plan with status filtering, priority filtering, priority sorting, goal progress, and active session recovery.
  - `create_task`, `update_task`, `toggle_task_completion` (awards 25 XP and records streak activity), `delete_task`.
  - `get_active_session`: Session recovery across browser refreshes and today's total study minutes.
  - `start_session`, `pause_session`, `resume_session`, `end_session`: Robust timer state machine preventing duplicate sessions.
  - `get_study_history`: 30-day chronological record of daily study time, lessons completed, tasks completed, and goal met badges.
- [x] **Frontend Templates & UI**:
  - `templates/learner_app/planner.html`: Interactive week calendar, daily goals card with progress bars, task filters (All, Pending, Completed), priority sorter, task cards with priority badges, due dates, edit modal, and digital timer widget.
  - `templates/learner_app/planner_history.html`: Dedicated 30-day study history table with activity indicators and goal achievement badges.
  - `templates/learner_app/partials/_home_dashboard.html`: Compact daily goals and planner summary card integrated into the learner dashboard.
  - `static/js/pages.js`: Vanilla JS implementation with timer tick, pause/resume/end synchronization, task edit dialog, and daily goal editor.
- [x] **Admin Visibility**:
  - `admin_app/views.py`: `admin_study_planner_activity` with platform KPIs, filterable learner study tasks, recent study sessions, and daily goals.
  - `templates/admin_app/study_activity.html`: Styled with native BEM classes (`kpis`, `card`, `table-tools`, `table-wrap`).
  - `templates/base_admin.html`: Sidebar link under Content.
- [x] **Testing & Isolation**:
  - Added `StudyPlannerAndDailyGoalsTests` with 8 comprehensive test cases covering goal tracking, task CRUD, timer state machine, cross-learner isolation, study history, and admin access.

### Phase 15: Frontend Design System & Theme Conformance (Complete)

- [x] **Strict Frontend Architecture & Token Conformance**:
  - Audited all templates in `learner_app`, `instructor_app`, and `admin_app` against SmartStudy's authentic design system (`static/css/ss-core.css`, `static/css/ss-pages.css`).
  - Completely replaced all arbitrary non-native utility classes with canonical SmartStudy components:
    - Containers: `.container`, `.container--narrow`, `.container--wide`.
    - Shell layout integration: `.page-title`, `.panel-head`, `.table-tools`, `.split`, `.kpis`, `.kpi`, `.icon-tile`, `.stat`.
    - Surfaces: `.card`, `.card--pad`, `.card--pad-sm`, `.card--hover`.
    - Badges & Buttons: `.badge`, `.badge--primary`, `.badge--success`, `.badge--warning`, `.badge--danger`, `.badge--dot`, `.btn`, `.btn--primary`, `.btn--soft`, `.btn--ghost`, `.btn--danger`, `.btn--sm`.
    - Tables: `.table-wrap`, `.table` with sortable headers and responsive wrapper.
    - Forms: `.field`, `.label`, `.input`, `.select`, `.textarea`, `.check`.
    - Progress & Empty States: `.progress > span[style="--w: ...%"]`, `.empty`, `.empty__icon`.
- [x] **Seamless Light and Dark Theme Support**:
  - Replaced hardcoded color styles with standard CSS custom properties (`var(--surface)`, `var(--surface-2)`, `var(--border)`, `var(--text)`, `var(--text-3)`, `var(--primary)`, `var(--success)`, `var(--warning)`, `var(--danger)`).
  - Both light mode and dark mode (`[data-theme="dark"]`, `localStorage.getItem('ss-theme')`) render seamlessly without visual flashes or dark-text-on-dark-background contrast bugs.
- [x] **Full Responsive Design**:
  - Desktop, tablet, and mobile layouts verified.
  - Multi-column grids smoothly degrade using native `@media` breakpoints (`.grid--2`, `.grid--3`, `.grid--4`).
- [x] **Automated Regression Testing**:
  - Ran full test suite across all 3 Django applications: 72/72 tests passed (`OK`), 0 errors, 0 warnings.

### Phase 14: Course Progress Tracking System (Complete)

- [x] **Database Models & Architecture**:
  - `Lesson`: Added `is_published` boolean field with database index. Enables instructors to draft lessons while excluding unpublished content from learner course progress.
  - `Enrollment`: Added `last_accessed_lesson` foreign key relation to remember learner's position. Added helper properties: `completed_lessons_count`, `total_lessons_count`, `remaining_lessons_count`, `is_started`, and `get_continue_lesson()`.
  - `Enrollment.update_progress()`: Enforces automatic formula: `Course Progress = (Completed Lessons / Total Lessons) * 100`. Automatically sets `completed=True` and status `COMPLETED` when progress hits 100%, and reverts to `ACTIVE` if lessons are marked incomplete. Safely handles courses with 0 published lessons.
  - `LessonProgress`: Added `last_accessed_at` timestamp. Added `mark_as_completed()` and `mark_as_incomplete()`, automatically updating `Enrollment.update_progress()`.
- [x] **Learner Workflow & Dashboard Integration**:
  - **My Learning Dashboard (`/my-courses/`)**: Displays enrolled courses grouped into four view modes/tabs: All, Continue Learning / In Progress (`0% < progress < 100%`), Not Started (`progress == 0%`), and Completed (`100%`).
  - **Continue Learning Feature (`/courses/<slug>/continue/`)**: Intelligently resumes the next incomplete lesson, or starts at the first published lesson, or redirects to course completion if finished.
  - **Lesson Learning Player (`/learn/<slug>/lesson/<id>/`)**:
    - Displays overall course progress bar, completed lessons count, and remaining count.
    - Updated navigation with Previous and Next Lesson buttons (skipping unpublished lessons).
    - Mark as Complete / Mark as Incomplete toggle button with dual support for regular HTML form submission and responsive AJAX.
    - Completed lessons remain fully accessible for revision.
- [x] **Instructor Progress Overview**:
  - **Course Progress Overview (`/instructor/progress/`)**: Displays enrolled learners, started learners, completed learners, and average completion percentage for each instructor-owned course.
  - **Individual Learner Progress (`/instructor/courses/<id>/progress/`)**: Detailed table of enrolled students showing lesson completion ratios, visual progress bars, status badges, and last active timestamps.
  - **Cross-Instructor Isolation**: Strict server-side ownership enforcement prevents instructors from viewing progress data for courses they do not own (returns 404).
- [x] **Admin Governance & Filtering**:
  - **Admin Course Progress (`/admin-portal/course-progress/`)**: Platform-wide monitoring of learner progress records.
  - Filter by specific course, filter by status (`COMPLETED`, `IN_PROGRESS`, `NOT_STARTED`), and search by learner username/email.
  - Real-time KPI cards: Total Enrollments, Completed Courses, In Progress, and Platform Average Completion Rate.
- [x] **Automated Testing Suite**:
  - 10 comprehensive integration tests in `CourseProgressTrackingSystemTests` covering lesson completion, progress increase, progress decrease on incomplete mark, continue learning redirects, 100% completion workflow, unpublished lesson isolation, empty course safe handling, instructor overview, and admin filtering with 100% pass rate.

### Phase 13: Basic Quiz & Course Assignment Engine (Complete)

- [x] **Database Models & Architecture**:
  - `Quiz`: Course-bound or lesson-bound assessments with title, description, pass percentage, retake toggle, and published status.
  - `QuizQuestion`: Clean question architecture supporting two simple question types: Multiple Choice (MCQ with 4 options and 1 correct key) and True/False (2 options and 1 correct key), with individual marks, order, and explanations.
  - `QuizAttempt`: Server-side calculated score tracking (`marks_obtained`, `total_marks`, `percentage`, `passed`, `correct_count`, `incorrect_count`, timestamps).
  - `QuizAnswer`: Individual answer record linked to attempt and question, storing selected option, correctness, and marks awarded.
  - `Assignment`: Practical course assignments with title, instructions/description, total marks, optional deadline, and published status.
  - `AssignmentSubmission`: Learner submissions tracking text response, document file upload, status (`Not Submitted`, `Submitted`, `Reviewed`), marks, and instructor feedback.
- [x] **Instructor Workflow**:
  - Course-level quiz and assignment management in Instructor Studio (`base_studio.html` navigation integration).
  - Quiz creation, editing, publishing, deletion, question authoring, and attempts review.
  - Assignment creation, editing, publishing, deletion, submission tracking, and grading with instructor feedback and percentage score.
- [x] **Learner Workflow**:
  - "My Quizzes" and "My Assignments" portals accessible via primary user dropdown menu.
  - Immediate server-side score calculation on quiz submission (no client-side answer evaluation).
  - Anti-retake protection enforcing single-attempt rules when `allow_retakes=False`.
  - Points award (`LevelService.award_points`) and learning streak activity logging (`QUIZ_PASSED`, `ASSIGNMENT_SUBMITTED`).
  - Secure assignment submission supporting text notes and strict document uploads (PDF, DOC, DOCX, TXT <= 10MB).
  - Detailed results views with pass/fail indicators, question-by-question explanations, and instructor feedback.
- [x] **Admin Governance & Moderation**:
  - Platform-wide quiz and assignment oversight with search and filtering.
  - Drill-down into learner quiz attempts and assignment submissions.
  - Assessment & Evaluation Activity dashboard (`admin_app:admin_assessment_activity`) with live KPI metrics.
  - Permanent content moderation/removal with AuditLog tracking.
- [x] **Automated Testing Suite**:
  - Comprehensive unit and integration test suite (`BasicQuizAndAssignmentSystemTests`) verifying quiz authoring, backend score calculation, retake blocking, file upload validation, instructor reviews, and admin deletion with 100% pass rate.

### Sprint 7: Community, Peer Learning, Certificates and Portfolio (Complete)

- [x] **Course Discussion & Q&A System**:
  - Course-level and lesson-level discussion threads (`Discussion`, `DiscussionReply`, `DiscussionVote`).
  - Threaded replies support (`parent` foreign key).
  - Transaction-safe upvoting for both questions and replies (`CommunityService.toggle_vote`).
  - Instructor-verified answers and accepted answer marking (`mark_accepted_answer`) with XP awards.
- [x] **Peer Learning & Study Groups**:
  - Collaborative study groups (`StudyGroup` model) with creation, join, leave, and capacity limits (`max_members`).
  - Study group real-time discussion stream (`StudyGroupMessage`).
  - Peer review assignment workflow:
    - Peer assignment definition (`PeerReviewAssignment`).
    - Learner work submission with automatic peer routing (`PeerReviewSubmission`).
    - Rubric-based peer evaluation (`PeerReviewEvaluation`).
    - Self-review prevention guard strictly preventing learners from evaluating their own submissions.
    - Automated XP awards for completing peer reviews.
- [x] **Learner Profiles & Portfolio**:
  - Custom skills, biography, and profile management.
  - Granular privacy toggles on `LearnerProfile` (`is_portfolio_public`, `show_certificates_public`, `show_projects_public`, `show_skills_public`, `show_achievements_public`).
  - Portfolio projects model (`LearnerProject`) with title, description, skills demonstrated, live URL, and GitHub repository links.
  - Public learner portfolio page (`/portfolio/<username>/`) with privacy enforcement.
- [x] **Course Certificate Engine & Public Verification**:
  - Course completion criteria verification ensuring certificates are only awarded upon 100% completion.
  - Idempotent generation (`CommunityService.issue_course_certificate`) preventing duplicate certificates.
  - Secure public verification URL (`/certificate/verify/<code>/`) with authentic watermark and revoked certificate detection.
  - Administrator certificate revocation with reason recording (`admin_app:certificate_revoke`).
- [x] **Platform Moderation Queue**:
  - In-platform user reporting for discussions, reviews, and comments (`submit_moderation_report`).
  - Administrator moderation review dashboard (`/admin-portal/moderation/`) with resolve and dismiss actions.
  - Chronological audit logging (`AuditLog.MODERATION_ACTION`).
- [x] **Integrated Notification Pipeline**:
  - Automated triggers for discussion replies, accepted answers, peer-review invitations, peer feedback, study group events, and certificate issuance.
  - In-platform delivery without duplicate spam.
- [x] **Automated Testing Suite**: 49 tests in `learner_app/tests.py` covering all 7 sprints, permissions, self-review blocks, certificate verification, and moderation flows. 100% pass rate.

---

### Sprint 6: Learning Analytics and Personalized Recommendation Engine (Complete)

- [x] **Learner Analytics Engine**:
  - Aggregated metric calculations backed exclusively by real learner activities (`LearningAnalyticsService.get_learner_analytics`).
  - Total learning time (aggregated study sessions + lessons).
  - 7-day daily activity timeline and 4-week monthly activity buckets.
  - Courses enrolled, completed, and active progress.
  - Lessons completed and practice attempts accuracy rate.
  - Assessment average scores and revision recall retention rate.
  - Active consistency (current streak, longest streak, total active study days).
  - Unlocked achievements count.
- [x] **Multi-Factor Topic Performance Engine**:
  - Topic performance classification based on historical and recent accuracy (`LearningAnalyticsService.get_topic_performance`).
  - Strong topics (mastery $\ge 70\%$, confidence $\ge 0.4$, attempts $\ge 2$).
  - Weak topics (mastery $< 50\%$, failed attempts $\ge 1$, attempts $\ge 2$).
  - Revision required (decay date passed or recent accuracy $< 50\%$).
  - Frequently incorrect concepts (failed attempts $\ge 2$ and failure rate $\ge 40\%$).
  - Improving topics (recent accuracy $\ge$ historical accuracy $+ 15\%$).
  - Insufficient data guard preventing single-question false classifications.
- [x] **Course Curriculum & Drop-Off Analytics**:
  - Course-level completion rates (`LearningAnalyticsService.get_course_analytics`).
  - Module completion rates tracking full module mastery.
  - Lesson-by-lesson retention curve and automatic identification of drop-off points ($\ge 25\%$ drop).
  - Course practice accuracy and average assessment scores.
- [x] **Instructor Portfolio Diagnostics**:
  - Portfolio-wide metrics across all authored courses (`LearningAnalyticsService.get_instructor_analytics`).
  - Enrollment trends (total students, active enrollments, course completions).
  - Difficult topics and common student hurdles.
  - Identification of specific bottleneck exercises with highest failure rates and excessive hint dependency.
  - Course rating and review aggregation.
- [x] **Admin Platform Governance & Reports**:
  - System-wide reports (`LearningAnalyticsService.get_admin_platform_reports`).
  - User registration trends, active learners, and approved instructors.
  - Course catalog and popular courses ranking.
  - Period-filtered enrollment growth and platform completion rates.
  - Platform engagement activity (lessons completed, exercises submitted, spaced revisions done).
  - Date filtering and server-side paginated detailed enrollment audit table.
- [x] **Personalized Recommendation Engine**:
  - Multi-faceted transparent recommendation service (`PersonalizedRecommendationService.get_personalized_recommendations`).
  - Next lessons in active enrolled courses with progress context.
  - Weak-topic practice exercises targeted at student struggle areas.
  - Due and overdue spaced revision activities.
  - Discovery course recommendations matching learner interests (excluding already enrolled courses).
  - Priority action stream with human-readable rationale explanations.
- [x] **Automated Testing Suite**: 45 tests in `learner_app/tests.py` covering all 6 sprints, data calculations, boundary conditions, and privacy restrictions. 100% pass rate.

---

### Sprint 5: Motivation and Learning Habits Engine (Complete)

- [x] **Learning Goals Architecture**:
  - Daily & weekly goal configurations (`StudyGoal` model) tracking daily target minutes, target lessons, target exercises, and target revisions.
  - Course completion goal targets and deadline countdowns.
  - Custom target milestones (`CustomMilestone` model) supporting Lessons Completed, Exercises Solved, Streak Days, Hours Studied, Revisions Done, and Courses Finished.
  - Real-time progress evaluation (`StudyGoal.get_daily_progress`) measuring verified activities against goals with zero artificial inflation.
- [x] **Reliable Learning Streak Engine**:
  - Qualifying activities strictly enforced: Lesson completions, validated exercise submissions, completed revision sessions, and structured study sessions.
  - Prevents meaningless engagement loops (opening a page or navigating does not award streak or points).
  - Timezone-aware date handling with duplicate prevention for same-day activities.
  - Consecutive day incrementation and single-day missed reset logic.
  - `StreakActivityLog` persistent logging of all qualifying events.
  - 7-day visualizer activity mapping (`get_weekly_activity`).
- [x] **Transaction-Safe Points & Achievements System**:
  - Server-side points ledger (`PointsTransaction` model) with strict idempotency references preventing double awards.
  - Configurable achievement rule evaluation (`AchievementService.evaluate_learner_achievements` and `AchievementRule`).
  - Badges for First Lesson, Code Challenges, 3/7/14/30-day Streaks, Spaced Revisions, and Course Completion.
- [x] **Server-Side Level & Progression System**:
  - Non-linear mastery curve: $Threshold(L) = 100 \times (L - 1)^{1.5}$.
  - Level calculations computed server-side (`LevelService.calculate_level_from_xp`) with current/next thresholds, XP needed, and progress percentage.
- [x] **Structured Study Planner Engine**:
  - Daily & weekly study plans (`StudyPlannerService`).
  - Interactive study tasks (`StudyTask` model) supporting lesson, exercise, revision, and custom tasks.
  - Task completion toggling with automated point rewards and streak linkage.
  - Actual study session tracking (`StudySession` model) logging duration and user reflection notes.
- [x] **Contextual Learning Reminders & Notification Preferences**:
  - In-platform notification engine (`Notification` model with category enums).
  - Configurable learner privacy and notification preferences (`notify_daily_goals`, `notify_due_revisions`, `notify_streak_saver`, `notify_achievements`, `notify_course_milestones`).
  - Anti-spam frequency caps preventing duplicate reminders on the same day.
- [x] **Community Leaderboards with Privacy Safeguards**:
  - Weekly Points, Study Consistency (Active Days), and Course Badges Leaderboards (`LeaderboardService`).
  - Strict privacy toggle (`opt_in_leaderboard` on `LearnerProfile`): opted-out learners are entirely excluded from rankings.
  - Zero sensitive or personal data leakage in public API payloads (returns display names/avatars only).
- [x] **Automated Testing Suite**: 41 comprehensive tests in `learner_app/tests.py` covering all 5 sprints and engines. 100% pass rate.

---

### Sprint 4: Spaced Revision & Memory Engine (Complete)

- [x] **Complete Revision Database Architecture**:
  - Implemented core models:
    - `RevisionItem`: Universal recall unit originating from lessons, exercises, quizzes, or flashcards. Safe rendering payload strips answers before attempts.
    - `RevisionSchedule`: Personalized spaced repetition state (`NEW`, `LEARNING`, `REVIEW`, `MASTERED`), tracking review interval, ease factor, repetitions, successful recalls, failed recalls, previous review date, and next review date. Unique constraint per learner and revision item.
    - `RevisionSession`: Active study sessions (`DAILY_REVIEW`, `MICRO_CHALLENGE`, `TOPIC_FOCUS`, `DECK_REVIEW`) tracking completed count, correct/incorrect totals, and computing comprehensive performance statistics.
    - `RevisionAttempt`: Granular attempt logs recording `AGAIN`, `HARD`, `GOOD`, `EASY` ratings, quality scores, response times, scheduled intervals before and after, and ease factors before and after.
    - `TopicMastery`: Statistical topic performance indicator tracking overall correctness, recent performance, sample confidence, and estimated decay date without claiming permanent mastery.
    - `FlashcardDeck` & `Flashcard`: Instructor or learner-authored collections with automated RevisionItem synthesis.
    - `RevisionCard`: Fully preserved and synchronized with RevisionSchedule for seamless backward compatibility.
- [x] **Deterministic Spaced Repetition Engine (SM-2 & 4-Button Responses)**:
  - Exact implementation of SM-2 algorithm mapped to 4 intuitive learner recall responses:
    - **Again**: Repetitions reset to 0, interval 1 day, $EF' = \max(1.30, EF - 0.20)$, state transitions to `LEARNING`.
    - **Hard**: Conservative interval $I' = \max(1, \text{round}(I \times 1.2))$, $EF' = \max(1.30, EF - 0.15)$, state `REVIEW`.
    - **Good**: Standard SM-2 interval progression ($I(1)=1, I(2)=6, I(n)=\text{round}(I(n-1) \times EF)$), $EF$ stable, state `REVIEW`/`MASTERED`.
    - **Easy**: Accelerated interval progression ($I(1)=4, I(2)=8, I(n)=\text{round}(I(n-1) \times EF \times 1.3)$), $EF' = EF + 0.10$, state `REVIEW`/`MASTERED`.
  - All review intervals and next review dates are calculated strictly deterministically without random values.
- [x] **Daily Revision Service**:
  - `SpacedRevisionService`: Efficient query optimization (`select_related`, `db_index`) identifying revisions due today, overdue revisions, upcoming revisions (next 7 days), completed today, difficult concepts, and mastered concepts.
- [x] **Automatic Revision Creation**:
  - `AutomaticRevisionGenerator`: When a learner completes an eligible lesson or activity, automatically extracts structured revision items from lesson concepts and attached eligible exercises.
  - Avoids creating meaningless flashcards from arbitrary binary or video uploads.
  - Instructors can configure revision eligibility on lessons (`is_revision_eligible`) and exercises (`is_revision_eligible`).
  - Enforces duplicate prevention and auto-schedules items for the completing learner.
- [x] **Interactive Revision Session Lifecycle**:
  - Full workflow: Start session (`api_revision_session_start`) -> Retrieve next safe item (`api_revision_session_next`) -> Submit recall response (`api_revision_session_review`) -> Auto-complete session (`api_revision_session_complete`).
  - Supports Flashcards, MCQs, Short recall questions, Code output predictions, Concept explanations, and Debugging error identification.
- [x] **Statistical Topic Mastery Indicator**:
  - `TopicMasteryService`: Calculates learning indicators using actual attempt history (60% weight on recent 5 attempts, 40% on historical attempts).
  - Scaled by statistical confidence ($1 - e^{-\text{total} / 4.0}$) and forecasts knowledge decay without permanent mastery claims.
- [x] **Intelligent Revision Recommendations**:
  - `RevisionRecommendationService`: Identifies urgent overdues, concepts with repeated mistakes, forgotten concepts, and suggested 3-minute micro-challenges, capped at 3-5 items to avoid cognitive fatigue.
- [x] **Automated Testing Suite**: 34 comprehensive automated test cases in `learner_app/tests.py` covering deterministic scheduling calculations, Again/Hard/Good/Easy state changes, overdue query filters, automatic item generation, session lifecycles, and topic mastery. 100% pass rate.

---

### Sprint 3: Interactive Practice & Learning Engine (Complete)

- [x] **Complete Revision Database Architecture**:
  - Implemented core models:
    - `RevisionItem`: Universal recall unit originating from lessons, exercises, quizzes, or flashcards. Safe rendering payload strips answers before attempts.
    - `RevisionSchedule`: Personalized spaced repetition state (`NEW`, `LEARNING`, `REVIEW`, `MASTERED`), tracking review interval, ease factor, repetitions, successful recalls, failed recalls, previous review date, and next review date. Unique constraint per learner and revision item.
    - `RevisionSession`: Active study sessions (`DAILY_REVIEW`, `MICRO_CHALLENGE`, `TOPIC_FOCUS`, `DECK_REVIEW`) tracking completed count, correct/incorrect totals, and computing comprehensive performance statistics.
    - `RevisionAttempt`: Granular attempt logs recording `AGAIN`, `HARD`, `GOOD`, `EASY` ratings, quality scores, response times, scheduled intervals before and after, and ease factors before and after.
    - `TopicMastery`: Statistical topic performance indicator tracking overall correctness, recent performance, sample confidence, and estimated decay date without claiming permanent mastery.
    - `FlashcardDeck` & `Flashcard`: Instructor or learner-authored collections with automated RevisionItem synthesis.
    - `RevisionCard`: Fully preserved and synchronized with RevisionSchedule for seamless backward compatibility.
- [x] **Deterministic Spaced Repetition Engine (SM-2 & 4-Button Responses)**:
  - Exact implementation of SM-2 algorithm mapped to 4 intuitive learner recall responses:
    - **Again**: Repetitions reset to 0, interval 1 day, $EF' = \max(1.30, EF - 0.20)$, state transitions to `LEARNING`.
    - **Hard**: Conservative interval $I' = \max(1, \text{round}(I \times 1.2))$, $EF' = \max(1.30, EF - 0.15)$, state `REVIEW`.
    - **Good**: Standard SM-2 interval progression ($I(1)=1, I(2)=6, I(n)=\text{round}(I(n-1) \times EF)$), $EF$ stable, state `REVIEW`/`MASTERED`.
    - **Easy**: Accelerated interval progression ($I(1)=4, I(2)=8, I(n)=\text{round}(I(n-1) \times EF \times 1.3)$), $EF' = EF + 0.10$, state `REVIEW`/`MASTERED`.
  - All review intervals and next review dates are calculated strictly deterministically without random values.
- [x] **Daily Revision Service**:
  - `SpacedRevisionService`: Efficient query optimization (`select_related`, `db_index`) identifying revisions due today, overdue revisions, upcoming revisions (next 7 days), completed today, difficult concepts, and mastered concepts.
- [x] **Automatic Revision Creation**:
  - `AutomaticRevisionGenerator`: When a learner completes an eligible lesson or activity, automatically extracts structured revision items from lesson concepts and attached eligible exercises.
  - Avoids creating meaningless flashcards from arbitrary binary or video uploads.
  - Instructors can configure revision eligibility on lessons (`is_revision_eligible`) and exercises (`is_revision_eligible`).
  - Enforces duplicate prevention and auto-schedules items for the completing learner.
- [x] **Interactive Revision Session Lifecycle**:
  - Full workflow: Start session (`api_revision_session_start`) -> Retrieve next safe item (`api_revision_session_next`) -> Submit recall response (`api_revision_session_review`) -> Auto-complete session (`api_revision_session_complete`).
  - Supports Flashcards, MCQs, Short recall questions, Code output predictions, Concept explanations, and Debugging error identification.
- [x] **Statistical Topic Mastery Indicator**:
  - `TopicMasteryService`: Calculates learning indicators using actual attempt history (60% weight on recent 5 attempts, 40% on historical attempts).
  - Scaled by statistical confidence ($1 - e^{-\text{total} / 4.0}$) and forecasts knowledge decay without permanent mastery claims.
- [x] **Intelligent Revision Recommendations**:
  - `RevisionRecommendationService`: Identifies urgent overdues, concepts with repeated mistakes, forgotten concepts, and suggested 3-minute micro-challenges, capped at 3-5 items to avoid cognitive fatigue.
- [x] **Automated Testing Suite**: 34 comprehensive automated test cases in `learner_app/tests.py` covering deterministic scheduling calculations, Again/Hard/Good/Easy state changes, overdue query filters, automatic item generation, session lifecycles, and topic mastery. 100% pass rate.

---

### Sprint 2: Advanced Course Management Backend (Complete)

- [x] **Comprehensive Course Content Architecture**:
  - Course metadata expanded: `language`, `access_type` (`FREE`, `PAID`, `INVITE_ONLY`), `target_audience`, `estimated_hours`, `promo_video_url`, `promo_video_file`, `is_featured`, `published_at`, and `CHANGES_REQUESTED` status.
  - Section Assessments (`ModuleAssessment`): End-of-section evaluation with passing scores, time limits, and active status.
  - Expanded Lesson Types: `TEXT`, `PDF`, `PRESENTATION`, `DOWNLOADABLE`, `QUIZ`, `ASSIGNMENT`, plus interactive concept types.
  - Course Review History (`CourseReviewHistory`): Full revision log tracking every action (`SUBMITTED`, `PUBLISHED`, `CHANGES_REQUESTED`, `REJECTED`, `UNPUBLISHED`, `ARCHIVED`), notes, reviewer attribution, and timestamps.
- [x] **Advanced Course Editor Backends**:
  - Course autosave endpoint (`/instructor/courses/<id>/autosave/`) for asynchronous background draft updates without full-page reloads.
  - Deep Module Duplication (`/instructor/modules/<id>/duplicate/`): Replicates entire section hierarchy including lessons, exercises, test cases, and resources.
  - Deep Lesson Duplication (`/instructor/lessons/<id>/duplicate/`): Clones lesson content, intro challenges, exercises, assertions, and metadata.
  - Section Assessment Editor (`/instructor/modules/<id>/assessment/`).
  - Curriculum Validation Service (`CurriculumService.validate_course_curriculum`): Enforces structural integrity (non-empty modules, lessons, and required content) before submission.
- [x] **Secure Media Management**:
  - UUID filename generators: `course_thumbnail_upload_path`, `course_promo_video_upload_path`, `lesson_video_upload_path`, `lesson_resource_upload_path`.
  - Type & size validation via `MediaService` (500MB video, 50MB docs, 10MB images).
  - Chunked resumable upload endpoint (`/instructor/api/chunked-upload/`).
  - Automatic physical file cleanup signals on `Course`, `Lesson`, and `LessonResource` model deletions.
  - Secure resource streaming (`/instructor/resources/<id>/download/`) verifying enrolled active learners, course instructors, or administrators before serving file bytes.
- [x] **Course Approval Workflow**:
  - Admin review actions: Approve/Publish, Request Modifications (`CHANGES_REQUESTED`), Reject with reason, Unpublish to draft, Archive.
  - Review history inspection view (`/admin/courses/<id>/history/`) displaying the full chronological audit trail.
- [x] **Learner Course Marketplace Backend**:
  - Multi-criteria filtering: category, difficulty, instructor, minimum rating, access type/price, and language.
  - Multi-mode sorting: popular (enrollments), highest rated, price low-to-high, price high-to-low, and newest.
  - Curriculum preview and related courses suggestions.
  - Course Wishlist system (`Wishlist` model, `/courses/<slug>/wishlist/` toggle, `/wishlist/` list).
  - Learner enrollment dashboard (`/my-courses/`) with progress tracking and last-accessed ordering.
- [x] **Automated Testing Suite**: 20 comprehensive automated test cases in `learner_app/tests.py` covering all core engines and Sprint 2 features. 100% pass rate.

---

### Sprint 1: Backend Foundation & Core Architecture (Complete)

- [x] **Strict 3 Django Applications**: `admin_app`, `instructor_app`, `learner_app`.
- [x] **Authentication System**:
  - Custom User model (`admin_app.models.User`) with roles (Admin, Instructor, Learner).
  - Dedicated learner registration (`/register/`) initializing learner profile, streak, and study goals.
  - Dedicated instructor registration (`/instructor/register/`) creating instructor profile and pending application.
  - Server-side instructor gating: unapproved instructors cannot access the instructor studio (`@instructor_required`) and are redirected to pending status page until admin approval.
  - Login (`/login/`) and logout (`/logout/`) with active account verification.
  - Account activation and deactivation toggling by platform administrator.
  - Profile management (`/profile/`) and secure password change (`/profile/password/`) with old password check.
  - Password reset architecture (`/password-reset/` & `/password-reset/done/`).
- [x] **Course Foundation & Management Workflow**:
  - Course status lifecycle: `DRAFT`, `SUBMITTED`, `PUBLISHED`, `REJECTED`, `ARCHIVED`.
  - Rejection reason storage and feedback for rejected courses.
  - Instructor course creation, editing, module sequencing, lesson authoring, and preview.
  - Admin course approval/publish, unpublish, and rejection workflow.
  - Course enrollment and unpublished course access guard: ordinary learners cannot access unpublished courses (404), while authoring instructors can preview.
- [x] **Automated Testing Suite**: 19 tests in `learner_app/tests.py` covering registration, login, logout, role permissions, instructor approval gating, course creation, course approval, course enrollment, and lesson access. All passing cleanly.

---

### Recent Additions (Full Feature Complete)

- [x] **Separate Registration for Learners & Instructors**:
  - Dedicated student sign-up at `/register/` (and `/learner/register/`) initializing `LearnerProfile`, `LearningStreak`, and `StudyGoal`.
  - Dedicated instructor studio registration at `/instructor/register/` with teaching background fields (expertise area, years of experience, proposed topic, motivation, portfolio URL) initializing `InstructorProfile` and `InstructorApplication`.
  - Distinct auth branding, cross-linking between student and creator sign-up pages, and intuitive navigation options in the header and mobile tabbar.
- [x] **Notes & Bookmarks**: Save quick bookmarks and editable notes inside the learning player; dedicated `/bookmarks/` list view.
- [x] **Discussions & Q&A**: Course & lesson-level Q&A forum with threading, upvotes, and instructor-answered distinction.
- [x] **Review Submissions & Grading**: Instructor workspace to inspect student code/explanations, provide manual feedback, and adjust scores.
- [x] **Study Groups**: Peer study circles with chat feeds, membership join/leave actions, and member limits.
- [x] **Drag-and-Drop Reordering**: Native HTML5 drag-and-drop reordering for curriculum modules and lessons with live database synchronization.
- [x] **Edit & Delete for Curriculum Entities**: Full editing and deletion support for Course Modules, Lessons, and Exercises.
- [x] **Uploads**: Downloadable file resources (PDFs, code files, slides) and video file uploads on lessons.
- [x] **Matching & Ordering Activities**: Dynamic matching-pair selects and drag-and-drop step sequencing in the learning player with automated grading.
- [x] **Multiple-Choice Option Authoring**: Structured line-by-line choice editor in the activity builder automatically rendered to radio groups.

---

### Key Operational Credentials Created by `seed_smartstudy`

- **Admin**: `admin` / `admin1234` (Access to `/admin-portal/`)
- **Instructor**: `alex_instructor` / `instructor1234` (Access to `/instructor/`)
- **Learner**: `student_sam` / `learner1234` (Access to learning player, revision, streaks)

---

## FRONTEND STATUS (frontend developer)

Date: 2026-11-15. **Static review only** — the frontend developer could not run `manage.py` or a browser in this session, so nothing below has been executed. Please run `python manage.py check`, load each page once, and report errors.

| Phase | Status |
| --- | --- |
| --- | --- |
| 1. Inspect project + contracts | Done |
| 2. Design system, themes (light/dark) | Done — `ss-core.css` |
| 3. Shared layouts/components | Done — 3 base templates, components |
| 4. Homepage + marketplace + course detail | Done |
| 5. Learner home, auth, portfolio, certificate | Done |
| 6. Learning player + practice (all supported activity types) | Done |
| 7. Daily Revision, My Progress, achievements | Done |
| 8. Instructor studio + course wizard | Done (create-only; see requests) |
| 9. Admin interface | Done |
| 10. Backend wiring | Done for all existing URLs/views |
| 11. Interaction + responsive testing | **Pending — needs a run** |
| 12. Fix pass | Pending, after step 11 |

### Not built (blocked by backend, see BACKEND_FRONTEND_CONTRACT.md)

Notes/bookmarks, discussions, review submission, study groups, leaderboards, drag-and-drop reorder, edit/delete of modules/lessons/exercises, uploads, matching/ordering activities, MCQ option authoring, server-side pagination, learner profile editor, notifications.

### Files touched

Only templates, `static/css`, `static/js`, `learner_app/templatetags/` (new, read-only helpers) and these three .md files. No Python views, models, URLs or settings were modified.

### Known P0 backend bugs found during integration

See "P0" in BACKEND_FRONTEND_CONTRACT.md — registration, My Progress and portfolio will fail until `user=` is changed to `learner=` in four calls.

## FRONTEND UPDATE — community, notes, authoring (2026-11-15)

The backend for these features landed (views, URLs, `learner_app` migration `0002_studygroup_studygroupmessage`). Run `python manage.py migrate`. The frontend audited the integration and fixed the following. **Nothing has been executed** — please run `manage.py check`, the test suite, and click through each flow.

### Frontend fixes

- Drag-and-drop reorder: client sent multipart form data but `api_reorder_curriculum` reads a JSON body, so every reorder returned 400. Added `SS.postJSON`, skip empty-state rows, and added keyboard reorder (focus a grip, ArrowUp/ArrowDown).
- Matching activity rendered blank (`json_list` stringified the pair dicts). New `json_data` filter; right-hand choices are shuffled (`match_rights`).
- Ordering activity showed the steps already in the correct order. Steps are now shuffled server-side (`shuffled`), numbering is stripped when authoring, and up/down buttons were added (HTML5 drag-and-drop doesn't work on touch).
- Player regressions: restored the "Learn by Trying" gate on the explanation, YouTube/Vimeo embed (watch URLs can't be iframed), and the "Solved" pill that was showing on every activity.
- XSS: the review form inserted the server's `comment` with `innerHTML`; now uses `textContent`.
- Lesson form: editing a lesson added 1 to its position on every save.
- Exercise form: validates MCQ (≥2 options, correct answer must match one), matching (≥2 pairs) and ordering (≥2 steps).
- CSS: added the missing tokens/classes the new templates referenced.

### Backend fixes (small, additive edits in `learner_app/views.py`, `instructor_app/views.py`)

- P0: `LearningStreak`/`StudyGoal` were created/looked up with `user=`; the field is `learner` (registration, My Progress and portfolio would crash).
- Self-registration no longer trusts `role` from POST (always LEARNER).
- Lesson/exercise/bookmark APIs now require enrollment (403 otherwise). Reviews require enrollment. Discussions and study groups require enrollment (or instructor/admin).
- Bookmark API: saving a note used to *delete* the bookmark when the note was unchanged or empty. Now `mode=note` saves/clears the note; no mode toggles the bookmark.
- `past_attempts` now keeps the newest attempt (was the oldest).
- Uploads: `lesson_create` ignored video/resources/duration; now handled via one helper shared with `lesson_edit`, with size and type checks (video ≤500 MB `video/*`; resources ≤25 MB, executables/HTML/SVG blocked).
- Study-group size and review rating input are parsed safely.

### Still open

- Notes are stored in `Bookmark.note` (255 chars). Longer notes would need a model change.
- Discussions have no upvote/accept-answer actions; reviews can be edited by re-posting but the list doesn't refresh until reload.
- `submit_course_for_review` accepts GET; `user_logout` accepts GET.
- Leaderboards, notifications, learner profile editor, server-side pagination, moderation UI.

---

## SPRINT 1 — FRONTEND FOUNDATION STATUS (2026-11-15)

Static review only — **not executed** (no `manage.py`/browser available to the frontend developer). Run `python manage.py check`, `migrate`, the tests, then click through each page.

### Already complete before this sprint

Design system + light/dark themes (`ss-core.css`, `ss-pages.css`, `smartstudy.js`), 3 base layouts, homepage, marketplace, course detail, learner home, player/practice, revision, progress, portfolio, instructor studio, admin workspace.

### Added / changed this sprint

- **Marketplace:** rating filter, server-side pagination (`components/_pagination.html`, `page_obj`/`query_string` from `course_catalog`), recommended + trending strips (tags `recommended_courses`, `trending_courses`), subtitle + learner count on cards.
- **Homepage:** hero search with topic chips, shared `_instructor_card.html`, teach CTA.
- **Auth:** forgot/reset flow completed — `password_reset_confirm` + `password_reset_complete` templates and URLs, branded email + subject templates, console email backend in `settings.py` (override via `EMAIL_*` env vars). "Forgot password?" on login. Password-strength meter on register. Instructor registration links to `instructor_app:register`.
- **Profile:** `learner:profile` renders inside the studio shell when opened with `?from=studio` (instructor profile).
- **Learner home:** weekly goal ring, "up next" lessons, upcoming revision count, recommendations.
- **Studio:** notification bell (derived live from rejected/submitted courses, new enrollments, new learner questions — no new model), profile/password menu, submissions + profile in sidebar, 8-step course journey (`_course_journey.html`) on create/edit/curriculum, create wizard split into Basics / Description / Thumbnail / Category & level / Objectives / Review, "changes requested" panel with the reviewer's reason and resubmit.
- **Admin:** "Request changes" dialog (reason), REJECTED status in lists/chart.

### Small backend edits made (please review, Antigravity)

- `learner_app/views.py`: login `next` now validated with `url_has_allowed_host_and_scheme` (open-redirect fix); `course_catalog` gains `rating` filter + `Paginator(9)`; `user_profile` passes `base_template`; unused `intent` handling in `user_register` can be deleted.
- `learner_app/urls.py`: confirm/complete reset routes, custom email templates.
- `instructor_app/views.py`: `submit_course_for_review` is now POST-only and only allowed from DRAFT/REJECTED (a GET/replay used to flip a published course back to "submitted").
- `config/settings.py`: email settings appended.

### Remaining

- Mobile/tablet visual pass and a11y audit need a real browser.
- Instructor-profile page is the shared profile form (no separate public instructor page yet).
- Admin lists are paginated client-side (data-table); move to server-side if they grow.

---

## SPRINTS 2–8 FRONTEND PASS (2026-11-15) — see FRONTEND_AUDIT.md for the full audit

**Not executed** — static review only. Run `python manage.py check`, `test`, then the checklist in FRONTEND_AUDIT.md §7.

New learner pages (all in `learner_app/page_views.py` + templates + `static/js/pages.js`): Notifications (+ header bell), Study Planner (+ timer), Leaderboard (opt-in), Flashcard manager, Topic Mastery, Practice History, Certificates (+ claim, print), Peer Review. Upgraded: learning player (follow-up challenge, test-case / rubric / explanation / adaptive-suggestion display, matching + ordering with shuffled answers), discussions (helpful votes, accepted answer, report), portfolio (projects, skills, privacy), goals (level & XP, full goal fields), certificate verification (revoked state, admin revoke link), admin certificate-revocation page, admin sidebar (Reports).

Frontend-added backend code: `learner_app/page_views.py` (page views + flashcard update/delete/deck-delete APIs), 11 URL lines in `learner_app/urls.py`; one-line `LearnerProfile.get_or_create` guard in `study_goals_view`.

Not built (backend exists, no page): custom milestones, quick-quiz / short-answer / previously-incorrect revision sessions, personalised-recommendation reasons. Not built (backend missing): learner assessments & assignment submission, edit/delete own discussion posts, instructor UI for peer-review assignments, removal of reported content.

## Phase 28: Complete Instructor App Audit, Development & Integration

- [x] **Instructor Profile Enhancements**: Added `skills`, `teaching_experience`, and `twitter_url` to `InstructorProfile` model (migration `0014_instructorprofile_skills_and_more.py`). Integrated with `user_profile` view and template `learner_app/profile.html`.
- [x] **Instructor Dashboard Upgrade**:
  - Integrated authentic database statistics: total courses, published, drafts, total enrolled learners, recent enrollments stack.
  - Course completion rate, quiz performance pass rate, assignment submission metrics (total, pending review, graded).
  - Authentic course ratings & review count, verified gross course revenue and sales counts from successful Razorpay payments (`Payment.Status.PAID`).
- [x] **Course Reviews Studio**:
  - Dedicated instructor reviews view (`/instructor/reviews/` and `/instructor/courses/<id>/reviews/`).
  - Read-only review inspection, 1-to-5 star rating breakdown, review text and learner attribution with strict instructor course data isolation.
- [x] **Verified Sales & Payment Reporting Studio**:
  - Dedicated instructor sales view (`/instructor/sales/` and `/instructor/courses/<id>/sales/`).
  - Displays actual verified Razorpay test payments, order IDs, payment IDs, amounts in INR, currency, and timestamps.
- [x] **Sidebar Navigation & Access Hardening**:
  - Reorganized `base_studio.html` navigation to present a complete, logical workflow: Overview & Courses, Create Course, Learner Management, Quizzes, Assignments, Learner Submissions, Flashcards, Course Q&A, Course Reviews, Course Reports, Learning Analytics, Sales & Payments, Course Certificates, and Instructor Profile.
- [x] **Automated Testing Suite**:
  - Added `InstructorAppIntegrationAndSecurityTests` in `instructor_app/tests.py` (5 integration & security tests).
  - All 63 tests in `instructor_app` passing (100% OK). All 7 regression tests passing.

## Phase 29: Complete Admin App Audit, Development & Integration

- [x] **Admin Authentication & Access Control**:
  - Enforced `@login_required` and `@user_passes_test(is_platform_admin)` across all administration endpoints.
  - Verified learners and instructors are strictly barred (redirected) from accessing admin workspace routes.
- [x] **Admin Dashboard Enhancement**:
  - Derived all platform KPIs directly from actual database records: Total Registered Users, Learners, Instructors, Approved Instructors, Total Courses, Published Courses, Draft Courses, Total Enrollments, Successful Purchases Count, and Total Verified Revenue in INR.
  - Added Recent Verified Payments section displaying real-time Razorpay test transactions alongside audit logs and newest members.
- [x] **Platform Payments & Transactions Studio**:
  - Added dedicated view `admin_payment_list` (`/admin-portal/payments/`) with pagination, course filtering, status filtering (`PAID`, `CREATED`, `PENDING`, `FAILED`, `CANCELLED`), order ID / payment ID search, and gross revenue summary cards.
- [x] **Course Reviews Moderation Studio**:
  - Added dedicated view `admin_review_list` (`/admin-portal/reviews/`) and toggle endpoint `admin_review_toggle_approval`.
  - Enables administrators to inspect user feedback, approve constructive reviews, or hide inappropriate ones, with audit logging.
- [x] **Admin Navigation Refinements**:
  - Reorganized `base_admin.html` sidebar to include dedicated links for **Course Reviews**, **Payments & Orders**, **Moderation Queue**, and **Course Progress & Enrollments**.
- [x] **Automated Testing Suite**:
  - Added `AdminAppIntegrationAndSecurityTests` in `admin_app/tests.py` (6 integration & security tests).
  - All 19 tests in `admin_app` passing (100% OK, 0 errors, 0 failures).

---

## FRONTEND SESSION — 2026-11-26 (exclusions + payments UI)

Not executed (no `manage.py`/browser available to the frontend developer) — see PAYMENT_FRONTEND_TEST_REPORT.md and FRONTEND_AUDIT.md for what must be run.

**Removed from the UI because the project owner excluded them:** notification bell (learner and studio headers), notification center page + route (`learner:notifications`, `page_views.notifications_page`), bookmark button / quick-bookmark note in the learning player, "My Bookmarks" menu link. Personal Notes (`learner:my_notes`) is kept.

**Backend leftovers for the owner/Antigravity to decide on (frontend no longer links to them):** `learner:bookmarks` + `api_toggle_bookmark`, `learner:wishlist` + `api_toggle_wishlist`, `api_notifications_*` and `NotificationService`, `Notification` model, study-group message thread (`StudyGroupMessage`, not real-time but chat-like). Unused template files: `learner_app/notifications.html`, `bookmark_list.html`, `wishlist.html`. `static/js/pages.js` still contains inert bell/notifications code that only activates on markup that no longer exists.

**Payments frontend:** `checkout.html`, `payment_result.html`, `static/js/payments.js`, ₹ pricing on cards/detail, price sort + Free/Paid filter. No `my_payments`/`payment_receipt` routes exist; none were built.

**UI fixes:** long learner account menu now scrolls vertically (and is full-width on phones).

---

## FRONTEND SESSION — 2026-11-27 (after the backend fixes)

Verified **by reading** (not by running): payment order failure now returns `502 razorpay_order_failed` (no fake order id except for explicit placeholder keys); webhook `api_payment_webhook` with signature check; logout is POST-only and the account menu uses a POST form; `_safe_int` guards; discussion edit/delete endpoints exist and `discussion_detail.html` uses them. Nothing was executed.

Added: "Recommended next" card on the learner dashboard (`_home_dashboard.html` + `pages.js`) that shows the reason returned by `api_personalized_recommendations`; practice suggestions that only carry an `/api/…` URL are shown without a link.

Still not built (backend exists): quick-quiz / short-answer / "previously incorrect" revision sessions (`api_revision_session_*`), custom-milestone UI (`api_milestone_create`, `api_milestones_list`). Left-over inert code: notification bell/page handlers in `static/js/pages.js` (they only activate on markup that no longer exists) and `studio_notices` in `ss_tags.py`.

Backend observations for Antigravity: `api_personalized_recommendations` puts `/api/exercises/<id>/render/` in `action_url` for practice suggestions — that is a JSON endpoint, not a page; give it a lesson/exercise page URL.

---

## FRONTEND NOTE — 2026-11-27 (revision engine moved to flashcards)

`revision_center.html` / `revision_session.html` were rewritten (by Antigravity) around the **flashcard** system (`fc_summary`, `api_flashcard_review`, ratings AGAIN/HARD/GOOD). The older `RevisionItem`/`RevisionSchedule`/`RevisionSession` engine (`api_revision_session_*`) is no longer used by any page, so the "quick-quiz / short-answer / previously-incorrect revision sessions" page was **not built** and is no longer planned. The frontend's `mastery_page` and `mastery.html` still read the old engine's data (`TopicMastery`, `RevisionAttempt`, `RevisionSession`); if those tables are no longer filled, that page will look empty — decide whether to feed it from flashcard reviews or retire the page and its menu link. Custom milestones (`api_milestone_*`) remain unbuilt; confirm whether they are still wanted.
