# SmartStudy - System Architecture & Engineering Specifications

## 1. Overview

SmartStudy is a production-ready, highly interactive online learning marketplace and EdTech platform built on Django. Unlike passive video-watching platforms (Udemy/Coursera), SmartStudy introduces three proprietary learning engines:

1. **Learning Engine**: "Learn by Trying", interactive multi-type practice activities, isolated code execution sandbox, progressive guided hints, deterministic rubric-based "Explain Your Answer" concept assessment, and continuous performance analytics.
2. **Memory Engine**: Spaced Repetition System based on the established SuperMemo-2 (SM-2) algorithm, daily revision center (due, overdue, upcoming, mastered), micro-challenges (1-3 min multi-concept recall), and retention/mastery tracking.
3. **Motivation Engine**: Custom study goals & schedules, verified daily streak system (measuring meaningful learning events), automated achievement/badge engine, community Q&A forums, peer-review workflows, and public/private verifiable portfolio and cryptographic certificate verification.

---

## 2. Django Application Structure (Strict 3 Apps)

In accordance with system requirements, the platform is strictly divided into three applications:

### `admin_app`

- **Responsibilities**: Platform governance, user account state management (activation, suspension, role assignment), instructor application review & approval workflows, course curation & publishing approval, category/tag taxonomy management, audit logging, platform-wide settings, certificate template management, and aggregate business analytics.
- **Key Models**:
  - `User`: Custom User model extending `AbstractUser` with role-based attributes (`role`: ADMIN, INSTRUCTOR, LEARNER), avatar, email verification, bio, phone.
  - `PlatformSettings`: Global dynamic system settings (maintenance mode, enrollment toggles, file size limits).
  - `Category`, `Subcategory`, & `Tag`: Hierarchical course taxonomy with safe deletion rules and visibility toggles.
  - `AuditLog`: Security and administrative action auditing with IP, user agent, actor, action verb, and timestamp.
  - `CertificateTemplate`: Configurable visual/signature templates for issued credentials.
  - `ContentModerationReport`: Moderation queue for discussions, reviews, and community content.
  - Discussion Moderation (`admin_app:discussion_list`): Platform-wide oversight of discussions and replies with AuditLog logging upon moderation deletion.

### `instructor_app`

- **Responsibilities**: Instructor onboarding with dedicated registration & application workflow, course authoring studio (modules, lessons, rich content), exercise builder (coding challenges, MCQs, predict-output, bug-hunt, fill-blanks, matching, order-steps, explain-concept), test case management, course announcements, assessment grading/feedback, and instructor-level analytics.
- **Server-Side Authorization**:
  - `is_instructor` and `@instructor_required` enforce that an instructor account must have an approved application (`status=APPROVED`) and verified profile (`is_verified=True`) before accessing any studio functionality.
  - Unapproved or pending instructors are gated and redirected to the application status tracker (`/instructor/apply/`).
- **Key Models**:
  - `InstructorProfile`: Qualifications, headline, bio, experience, skills, verified status, social/portfolio links.
  - `InstructorApplication`: Onboarding verification requests with review notes, timestamps, and status (`PENDING`, `APPROVED`, `REJECTED`).
  - `Course`: Course metadata, difficulty, status (`DRAFT`, `SUBMITTED`, `CHANGES_REQUESTED`, `PUBLISHED`, `REJECTED`, `ARCHIVED`), rejection reason, pricing, language, access type (`FREE`, `PAID`, `INVITE_ONLY`), target audience, estimated hours, outcomes, prerequisites, promotional video files/URLs.
  - `CourseModule`: Sequenced modules within courses.
  - `ModuleAssessment`: End-of-section evaluation with passing percentage, time limits, and instructions.
  - `Lesson`: Polymorphic lesson content (types: `INTERACTIVE_CONCEPT`, `TEXT`, `PDF`, `PRESENTATION`, `DOWNLOADABLE`, `QUIZ`, `ASSIGNMENT`, `VIDEO_EXPLANATION`). Includes `is_published` toggle allowing draft lessons to be safely excluded from learner curriculum and course progress calculations.
  - `LessonResource`: Reusable downloadable assets with size/type validation and download tracking.
  - `Exercise`: Interactive practice activities linked to lessons or modules. Types: `CODE`, `PREDICT_OUTPUT`, `DEBUG_ERROR`, `MCQ`, `FILL_BLANKS`, `MATCHING`, `ORDER_STEPS`, `EXPLAIN_CONCEPT`.
  - `ExerciseTestCase`: Input/output assertions, hidden/public flags, execution timeout limits.
  - `CourseReviewHistory`: Editorial revision history log tracking actions (`SUBMITTED`, `PUBLISHED`, `CHANGES_REQUESTED`, `REJECTED`, `UNPUBLISHED`, `ARCHIVED`), reviewer notes, and timestamps.
  - `CourseAnnouncement`: Broadcast messages to enrolled students.
  - `Quiz`: Course-bound or lesson-bound assessments with title, description, pass percentage, retake toggle, and published status.
  - `QuizQuestion`: Question model supporting MCQ (4 options with single correct key) and True/False (2 options with single correct key), marks, and explanations.
  - `Assignment`: Course-bound or lesson-bound assignments with title, instructions/description, total marks, optional deadline, and published status.
  - Course Q&A Studio (`instructor_app:discussion_list`): Dedicated Q&A management for authored courses with unanswered filter, course isolation, and direct instructor reply creation.

### `learner_app`

- **Responsibilities**: Learner profiles, course discovery/marketplace, enrollment, interactive lesson player with progress tracking, interactive exercise submissions & sandbox evaluation, "Explain Your Answer" rubric grading, SM-2 Spaced Repetition engine, Daily Revision Center, study goals, streak tracking, achievements, Q&A discussions, peer reviews, verifiable certificates, and notifications.
- **Key Models**:
  - `LearnerProfile`: Preferences, daily learning target minutes, public portfolio visibility.
  - `Enrollment`: Student enrollment status, completion percentage (`progress_percentage = (completed / total_published) * 100`), completed boolean and timestamp, `last_accessed_lesson` pointer for Continue Learning, and enrolled timestamp.
  - `LessonProgress`: State per lesson (completed boolean, `completed_at`, `last_accessed_at`, last watched video position, bookmarks, notes). Enforces one record per learner and lesson (`unique_together = ('learner', 'lesson')`). Automatically recalculates course progress on completion toggle.
  - `ExerciseAttempt` & `LearnByTryingAttempt`: Practice attempts, initial predictions vs follow-up responses, rubric breakdowns.
  - `RevisionItem`: Universal recall unit originating from lessons, exercises, quizzes, or flashcards.
  - `RevisionSchedule`: Personalized spaced repetition schedule enforcing SM-2 4-button response model (`Again`, `Hard`, `Good`, `Easy`).
  - `RevisionSession`: Active study session tracking (daily reviews, micro-challenges, topic practice).
  - `RevisionAttempt`: Granular attempt log tracking intervals before/after, ease factor before/after, response time.
  - `TopicMastery`: Statistical topic learning indicator (weighted recency, confidence scaling, estimated decay).
  - `FlashcardDeck` & `Flashcard`: Instructor or learner-authored flashcard collections.
  - `RevisionCard`: Legacy flashcard model preserved for backward compatibility.
  - `StudyGoal`: Target daily minutes, weekly days, course target completion date.
  - `LearningStreak`: Consecutive active days, longest streak, last active date.
  - `Achievement` & `LearnerAchievement`: System badges with unlocking triggers.
  - `Certificate`: Unique completion certificate model (`learner`, `course`, `certificate_code` in `SS-XXXX` format, `issued_at`, `grade_percentage`, `is_revoked`, `revoked_at`, `revocation_reason`). Properties: `certificate_number`, `status`. Method: `revoke()`.
  - `CertificatePdfService` (`learner_app/services/certificate_pdf_service.py`): Generates print-ready landscape A4 PDF certificates via ReportLab with double borders, official seal, signature lines, verification URL, and revocation watermark.
  - `CommunityService.issue_course_certificate()`: Idempotent backend verification and automatic certificate creation upon 100% completion of published lessons.
  - `CommunityService.verify_certificate()`: Public verification registry service returning authenticity status and safe recipient details.
  - `Discussion` & `DiscussionReply`: Q&A threads per course/lesson with upvotes, instructor-answered tags, `updated_at` tracking, `replies_count`, `is_unanswered`, `has_accepted_answer`, single accepted answer guarantee, and `can_edit(user)` / `can_delete(user)` permissions.
  - `Bookmark`: Notes and bookmarks per lesson.
  - `StudyGroup` & `StudyGroupMessage`: Collaborative peer study groups.
  - `Wishlist`: Saved courses for future enrollment.
  - `QuizAttempt`: Server-side calculated score tracking (`marks_obtained`, `total_marks`, `percentage`, `passed`, `correct_count`, `incorrect_count`, timestamps).
  - `QuizAnswer`: Individual answer record linked to attempt and question, storing selected option, correctness, and marks awarded.
  - `AssignmentSubmission`: Learner submissions tracking text response, document file upload, status (`Not Submitted`, `Submitted`, `Reviewed`), marks, and instructor feedback.

---

## 3. Technology & Architecture Strategy

- **Python Code Execution Sandbox (`learner_app/services/code_sandbox.py`)**:
  - Dual-layer security:
    1. Static Analysis Layer (`SecurityASTValidator`): Parses Python AST to disallow dangerous module imports (`os`, `sys`, `subprocess`, `socket`, `shutil`, `pty`, `ctypes`, `threading`, etc.) and dangerous builtins (`open`, `eval`, `exec`, `__import__`).
    2. Subprocess Isolation Layer (`execute_python_code_safely`): Spawns separate subprocess running with isolated flags (`-I`, `-B`), in an ephemeral isolated working directory, stripped environment variables (zero access to Django settings or database credentials), strict CPU execution timeouts (`DEFAULT_TIMEOUT_SECONDS`), and memory bounds. Returns explicit `SANDBOX_UNCONFIGURED` if disabled.
- **Interactive Practice Engine (`learner_app/services/practice_evaluator.py`)**:
  - `PracticeEvaluator.evaluate_submission` supports 13 distinct activity types: `INITIAL_CHALLENGE`, `MCQ`, `TRUE_FALSE`, `SHORT_ANSWER`, `FILL_BLANKS`, `MATCHING`, `ORDER_STEPS`, `PREDICT_OUTPUT`, `DEBUG_ERROR`, `CODE`, `SCENARIO`, `EXPLAIN_ANSWER`, and `CASE_STUDY`.
  - Implements hint penalty deductions and automated scoring with feedback.
- **Explain Your Answer Rubric Evaluator (`learner_app/services/rubric_evaluator.py`)**:
  - Evaluates student explanations along 5 weighted dimensions: Accuracy, Concept understanding, Clarity, Mistake identification, Quality of correction.
  - Transparent notices indicate heuristic formative feedback while preserving submissions for instructor review.
- **Adaptive Learning Engine (`learner_app/services/adaptive_learning.py`)**:
  - `AdaptiveLearningService.recommend_next_activity` processes multi-signal inputs: accuracy rate, consecutive error counts, response time, hint consumption, and topic mastery.
  - Strict rule: Never demotes or changes difficulty on a single mistake alone (requires multiple consecutive failures or multi-attempt trends).
- **Spaced Revision & Memory Engine (`learner_app/services/spaced_revision.py`, `revision_generator.py`, `revision_session_service.py`, `topic_mastery_service.py`, `revision_recommendations.py`)**:
  - Deterministic SuperMemo-2 (SM-2) algorithm adapted for 4 response ratings:
    - **Again**: Repetitions reset to 0, interval 1 day, $EF' = \max(1.30, EF - 0.20)$, state `LEARNING`.
    - **Hard**: Repetitions advances by 1, conservative interval $I' = \max(1, \text{round}(I \times 1.2))$, $EF' = \max(1.30, EF - 0.15)$, state `REVIEW`.
    - **Good**: Repetitions advances by 1, interval progression ($I(1)=1, I(2)=6, I(n)=\text{round}(I(n-1) \times EF)$), $EF$ unchanged, state `REVIEW`/`MASTERED`.
    - **Easy**: Repetitions advances by 1, accelerated interval ($I(1)=4, I(2)=8, I(n)=\text{round}(I(n-1) \times EF \times 1.3)$), $EF' = EF + 0.10$, state `REVIEW`/`MASTERED`.
  - **Automated Revision Generator**: Extracts structured revision items upon lesson completion from concept objectives and eligible exercises; avoids arbitrary file ingestion; enforces duplicate prevention.
  - **Interactive Revision Sessions**: Session lifecycle (start, get next safe item, submit review, auto-complete, calculate session stats) supporting flashcards, MCQs, code prediction, and concept explanations.
  - **Topic Mastery Indicator**: Statistical composite learning indicator:
    $$\text{Blended Accuracy} = 0.60 \times \text{Recent Accuracy (last 5)} + 0.40 \times \text{Historical Accuracy}$$
    $$\text{Confidence} = 1 - e^{-\text{total\_attempts} / 4.0}$$
    $$\text{Mastery Score} = \text{Blended Accuracy} \times (0.35 + 0.65 \times \text{Confidence})$$
    Includes knowledge decay forecast date without claiming permanent mastery.
  - **Intelligent Recommendations**: High-yield, capped recommendations (urgent overdues, struggling topics, forgotten concepts, 3-minute micro-challenge) avoiding learner cognitive overload.
- **Frontend Architecture**: Clean, responsive, modern semantic HTML5 + CSS3 + Vanilla JavaScript + Chart.js, organized with standard reusable partials (`navbar`, `sidebar`, `footer`, `alerts`, `modals`).

---

## Frontend architecture (added by the frontend developer)

**Stack:** Django templates + vanilla CSS/JS. No build step, no React/Next. External assets: Google Fonts (Plus Jakarta Sans, Space Grotesk, JetBrains Mono), Font Awesome 6 (CDN), Chart.js 4 (CDN, admin dashboard only).

### Templates

```text
templates/
  base.html            learner + public shell (top nav, mobile tab bar, footer)
  base_studio.html     instructor workspace shell (sidebar + course context)
  base_admin.html      admin shell (sidebar, pending-count badges)
  components/          _head_assets, _messages (toasts), _footer, _course_card
  learner_app/         home (+ partials/_home_marketing, _home_dashboard), course_catalog,
                       course_detail, login, register, learning_player, revision_center,
                       revision_session, goals, portfolio, certificate_verify
  instructor_app/      dashboard, course_form (4-step wizard), course_curriculum,
                       lesson_form, exercise_form, apply
  admin_app/           dashboard, user_list, instructor_applications, course_list,
                       categories, audit_logs, settings
```

Unused legacy files left in place (no delete access): `components/_empty.html`, `components/_theme_toggle.html`, `learner_app/partials/_dashboard.html`, `learner_app/partials/_marketing.html`, `static/css/style.css`. Safe to delete.

### Static

- `static/css/ss-core.css` – tokens, light/dark themes, base, components.
- `static/css/ss-pages.css` – page/layout styles for learner, player, studio, admin.
- `static/js/smartstudy.js` – theme (localStorage `ss-theme`, applied pre-paint in `_head_assets.html`), dropdowns, tabs, native `<dialog>` modals, confirm dialogs (`data-confirm`), toasts, reveal-on-scroll, counters, sortable/filterable/paginated tables (`table[data-table]`), CSRF `SS.post()` helper, confetti. Honors `prefers-reduced-motion`.
- `static/js/player.js` – Learn by Trying, activities, progressive hints, mark-complete.

### `learner_app/templatetags/ss_tags.py` (frontend-owned, READ-ONLY)

Lives inside the existing `learner_app` (no new Django app). Provides presentation filters (`md` safe markdown renderer, `fa_icon`, `lesson_icon`, `activity_icon`, `json_list`, `get_item`, `embed_url`, …) and read-only data tags (`learner_snapshot`, `weekly_activity`, `activity_calendar`, `performance_summary`, `revision_by_course`, `course_meta`, `course_analytics`, `instructor_overview`, `platform_series`, `admin_pending`, …). It never writes to the DB and defines no models, URLs or views. It exists so pages can show real data (progress, streaks, charts) without changing Antigravity's views.

### Design system

Indigo/violet primary, electric-blue secondary, cyan accent. Each app gets its own identity through `body[data-app="learner|studio|admin"]` (studio shifts to blue primary). Dark mode is a separately designed palette, not an inversion.

---

## 4. Learner Profile and Learning Portfolio Subsystem

### 4.1 Data Models & Relationships

- **`LearnerProfile`** (`learner_app.models`): Extends `User` with location, education, area of interest, skills, portfolio social URLs (Website, GitHub, LinkedIn), and a ManyToMany relationship `featured_courses` to `Course`. Privacy default is private (`is_portfolio_public = False`).
- **`InstructorProfile`** (`instructor_app.models`): Enhanced with `areas_of_expertise` and helper methods to query authored and published courses for public landing display.

### 4.2 Security, Privacy & Moderation Model

- **Privacy Gating**: Portfolio route `/portfolio/<username>/` checks visibility. Unauthenticated or non-owner requests return `Http404` when private. Authenticated owners may view and preview their own portfolio with an owner badge.
- **Admin Governance**: Staff users and administrators can inspect any user's profile and learning portfolio at `/admin-portal/users/<user_id>/profile/`, toggle visibility status (`set_private` / `set_public`), and clear inappropriate bios with audit logging in `AuditLog`.
- **Validation**: Strict avatar validation (allowed formats: JPG, PNG, WEBP, GIF; maximum size: 5MB) and URL validation via Django's `URLValidator`.

---

## 5. Personal Learning Notes Subsystem

### 5.1 Personal Note Architecture

- **`PersonalNote`** (`learner_app.models`): Captures personal thoughts, code notes, and questions during course study. Links to `learner` (User) and `course` (Course), with an optional nullable foreign key to `lesson` (Lesson).
- **Relational Integrity**: Enforces that linked lessons strictly belong to the specified course via `clean()` validation (`lesson.module.course_id == course_id`).
- **Enrollment Validation**: Learners can only create notes for courses they are actively enrolled in.

### 5.2 Strict Privacy & Zero-Knowledge Isolation

- **Learner Isolation**: Note viewing, editing, and deletion queries strictly enforce `learner=request.user`. Attempts by unauthorized users raise `Http404` to protect note privacy and prevent existence enumeration.
- **Instructor Isolation**: Course instructors cannot read learner notes under any circumstances.
- **Admin Restrictions**: No bulk review or monitoring dashboard is exposed in the admin portal for private learner notes.

### 5.3 Active Recall & Learning Player Integration

- **Flashcard Conversion**: Learners can convert any note takeaway directly into an active recall flashcard (`note_to_flashcard`), creating an entry in the existing `Flashcard` table.
- **Player Integration**: The lesson player displays an integrated notes section alongside lesson media and exercises, backed by the asynchronous `/api/lessons/<lesson_id>/notes/` API.

## 6. Course Lifecycle, Preview, and Publishing Engine

### 6.1 Publishing Validation Engine & Checklist

- **`CurriculumService.get_publishing_checklist(course)`**: Centralized verification engine evaluating 7 core criteria:
  1. Title present and non-empty.
  2. Description present and non-empty.
  3. Thumbnail image uploaded.
  4. Category assigned.
  5. At least one module created.
  6. At least one lesson created.
  7. All lessons contain learning materials (written content or video).
- **Client & Backend Dual Validation**: The curriculum studio displays dynamic checkmark/warning indicators for each requirement. The backend blocks POST requests to `course_publish` if any criteria are unmet.

### 6.2 Learner Perspective Course & Player Preview

- **Zero Side-Effects Preview**: Instructors and platform administrators can preview draft courses and lessons via `course_preview`, `course_detail`, and `learning_player` without enrolling, paying, creating dummy database rows, or altering learner progress metrics.
- **Gating & Security Isolation**: Ordinary learners and unaffiliated instructors attempting to access unpublished draft courses or player lessons receive `Http404` responses.
- **UI Indicators**: Preview mode clearly renders dedicated warning alerts and badges indicating preview status with quick-return navigation back to the studio.

### 6.3 Publishing Action, Reversion to Draft, and Audit Logging

- **Direct Publishing**: Instructors publish their courses directly from the curriculum view once all checklist criteria are satisfied (`instructor_app:course_publish`), updating `status` to `PUBLISHED` and setting `published_at`.
- **Safe Unpublishing**: Instructors can retract a published course back to `DRAFT` status at any time (`instructor_app:course_unpublish`). The course is immediately excluded from marketplace discovery while strictly preserving all existing learner enrollments, payment transactions, and learning history.
- **Audit & Review History**: Every status transition generates an immutable `CourseReviewHistory` record and writes to `admin_app.AuditLog` for transparency and administrative compliance.

## 7. Course Performance and Learning Analytics Subsystem

### 7.1 Architecture of PerformanceReportService

- **`PerformanceReportService`** (`instructor_app.services.performance_report_service`): Centralized service that derives comprehensive performance metrics strictly from real database records (zero hardcoded or mock figures).
- **Core Report Categories**:
  - **Overview**: Active enrollment counts, course completion totals, overall completion percentage, average rating from approved reviews, and review counts.
  - **Enrollment Analysis**: Free vs paid enrollment segregation (pending and failed transactions are strictly excluded), current month enrollments, and 6-month historical monthly trend.
  - **Progress Breakdown**: Precise tri-state learner classification (Not Started: 0% progress; In Progress: >0% and incomplete; Completed: 100% or completed flag), plus top 5 highest and lowest completed lessons.
  - **Assessments**: Aggregated Quiz attempts, scores (average, highest, lowest), unique participant counts, and per-quiz breakdowns. Assignment submissions, reviewed count, pending review count, and average marks for reviewed submissions.
  - **Feedback & Ratings**: Average rating calculated exclusively from `is_approved=True` reviews, 1-to-5 star distribution, and recent reviews stream. Instructors cannot edit or delete learner reviews.

### 7.2 Data Sources & Strict Isolation Rules

- **Course Ownership Enforcement**: In all instructor views, access to course performance reports requires `instructor=request.user`. Attempting to access another instructor's report returns `Http404`.
- **Administrative Access**: Platform administrators (`is_staff` or `User.Role.ADMIN`) can inspect performance reports for any course across the marketplace.
- **Privacy Controls**: No private learner payment information, passwords, or personal credentials are exposed in report views or serialized payloads.

### 7.3 Visual Analytics & Chart Rendering Strategy

- **Visual Analytics**: Interactive `Chart.js` line charts (monthly enrollment trends), doughnut charts (progress distribution), and bar charts (star rating distribution) conform to SmartStudy theme tokens via `SS.chartDefaults()`.
- **Progressive Enhancement**: When JavaScript or external scripts are unavailable, semantic HTML progress bars and tables render all database metrics with zero layout shift.

## 8. Course Resource Library and Download Manager Subsystem

### 8.1 Resource Models and Hierarchical Scoping

- **`LessonResource` Model** (`instructor_app.models`): Stores learning materials with direct foreign key to `Course`, optional nullable foreign keys to `CourseModule` and `Lesson` (`on_delete=models.SET_NULL`), `title`, `description`, `file`, `file_name`, `file_type`, `file_size_bytes`, `download_count`, and automated timestamps.
- **Hierarchical Scoping**:
  - **Course-wide Resource**: `module = None`, `lesson = None`. Available globally across all modules and general resource tabs.
  - **Module Resource**: `module` specified, `lesson = None`. Associated with a specific section or module.
  - **Lesson Resource**: `lesson` specified (automatically synchronizes `module` and `course`). Associated with a specific lesson within the curriculum.
- **Model Validation**: `clean()` validates that whenever a lesson is linked, it strictly belongs to the associated module and course.

### 8.2 Security, Storage, and Protected File Access

- **`ResourceService` & `MediaService`**:
  - **Format Whitelist**: Strictly allows educational document types (`.pdf`, `.ppt`, `.pptx`, `.doc`, `.docx`, `.txt`, `.xls`, `.xlsx`, `.zip`, `.tar`, `.gz`, `.md`, `.csv`, `.json`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.svg`).
  - **Malware & Executable Blocking**: Rejects dangerous extensions (`.exe`, `.sh`, `.bat`, `.cmd`, `.msi`, `.dll`, `.js`, `.php`, `.vbs`, `.py`, `.bin`, `.cgi`, etc.) and dangerous MIME types (`application/x-dosexec`, `application/x-sh`, etc.).
  - **Path Traversal Protection**: Enforces sanitized filenames and blocks path traversal attempts (`../`, `\`, null bytes).
  - **File Size Caps**: 50 MB maximum per resource file.
- **Safe File Storage**: Files are stored under `lesson_resources/<uuid4>.ext` preventing collisions and directory traversal. Original human-readable names are preserved in `file_name`.
- **Protected Download & Preview Endpoints**: All downloads and previews route through authenticated views (`learner:resource_download`, `learner:resource_preview`, `instructor_app:download_lesson_resource`). Access requires course enrollment, course instructor ownership, or platform administrator status. Direct unauthenticated access is blocked (HTTP 404).

### 8.3 Browser-Native Preview and File Replacement Engine

- **Browser Preview**: Supported formats (PDF, PNG, JPG, WEBP, SVG, TXT, MD, CSV, JSON) are streamed with `Content-Disposition: inline` and proper MIME content-type for native browser rendering.
- **Automatic Download Fallback**: Unsupported browser formats (e.g., DOCX, PPTX, XLSX, ZIP) gracefully fallback to attachment downloads.
- **Safe File Replacement**: When an instructor replaces a resource file, `ResourceService.update_resource()` verifies the new file and safely purges the orphaned old file from disk.
- **Disk Cleanup**: `post_delete` signal ensures physical file deletion whenever a `LessonResource` record is removed.

## 9. Course Prerequisites and Learning Requirements Subsystem

### 9.1 Data Representation & Clean Serialization

- **Course Model Fields**:
  - `prerequisites` (`TextField`): Newline-delimited list of prior knowledge, tools, or dependencies.
  - `learning_outcomes` (`TextField`): Newline-delimited list of tangible skills, projects, and competencies acquired.
  - `target_audience` (`TextField`): Newline-delimited list of target student personas and career levels.
- **Programmatic Helpers**:
  - `get_outcomes_list()` / `set_outcomes_list()`: Parses and serializes cleaned outcome lists.
  - `get_prerequisites_list()` / `set_prerequisites_list()`: Parses and serializes prerequisite strings.
  - `get_target_audience_list()` / `set_target_audience_list()`: Parses and serializes audience personas.
  - `has_prerequisites`: Intelligent boolean property detecting whether meaningful requirements exist or if the course is beginner-friendly.
  - Item modifiers: `add_prerequisite()`, `remove_prerequisite()`, `add_outcome()`, `remove_outcome()`, `add_audience()`, `remove_audience()`.

### 9.2 Studio Requirements Management & Interactive Editor

- **Course Creation & Editing Wizard (`course_form.html`)**: Wizard Pane 4 upgraded to dynamic item management allowing instructors to add, edit inline, or remove individual items with live synchronization to form fields.
- **Dedicated Requirements Workspace (`instructor_app:course_requirements`)**: Full-page management interface with item cards, bulk save, and quick action API (`instructor_app:api_course_requirement_action`).
- **Security & Authorization**: Course ownership strictly validated against `request.user`. Unauthorized instructors receive HTTP 404 or HTTP 403.

### 9.3 Learner Experience & Beginner-Friendly Fallback

- **Structured Overview Presentation**: On `course_detail.html`, separate visual cards display What You Will Learn (with checkmarks), Prerequisites, and Who This Course Is For.
- **Beginner-Friendly Experience**: Courses with no prerequisites automatically render a reassuring "No Prior Knowledge or Experience Required" banner.
- **Administrative Governance**: `CourseAdmin` includes dedicated fieldsets and search capabilities for inspecting and modifying requirements across the platform.

## 10. Course Categories and Subcategories Management Subsystem

### 10.1 Relational Architecture & Taxonomy Hierarchy

- **`Category` Model (`admin_app.models`)**:
  - Top-level domain classifications (`name`, `slug`, `description`, `icon_name`, `is_active`, `created_at`).
  - Slug auto-generation with collision avoidance.
  - Metrics: `published_course_count()` and `total_course_count()`.
- **`Subcategory` Model (`admin_app.models`)**:
  - Sub-topic classification with Foreign Key to `Category` (`on_delete=models.CASCADE`, `related_name='subcategories'`).
  - Fields: `name`, `slug`, `description`, `is_active`, `created_at`.
  - Uniqueness: `unique_together = ('category', 'name')` ensuring unambiguous subject taxonomies.
  - Metrics: `published_course_count()` and `total_course_count()`.
- **`Course` Model Linking & Validation (`instructor_app.models`)**:
  - `category`: `models.ForeignKey('admin_app.Category', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')`.
  - `subcategory`: `models.ForeignKey('admin_app.Subcategory', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')`.
  - `clean()` Validation: Validates that when `subcategory` is populated, `subcategory.category_id == category_id`. Prevents mismatched category-subcategory assignments.

### 10.2 Administrative Governance & Safe Deletion Enforcement

- **Safe Deletion Policy**:
  - **Category Deletion Gate**: Categories cannot be deleted if they contain subcategories (`subcategories.exists()`) or assigned courses (`courses.exists()`). Rejection flashes an explicit error message prompting the administrator to reassign or deactivate instead.
  - **Subcategory Deletion Gate**: Subcategories cannot be deleted if assigned to courses (`courses.exists()`).
  - **Soft Visibility Controls**: Active status toggle (`is_active`) on both categories and subcategories allows platform operators to hide inactive branches without impacting existing courses or learner enrollments.
- **Audit Trails**: All taxonomy creations, updates, deactivations, and deletions are permanently logged to `AuditLog`.

### 10.3 Studio Authoring & Marketplace Discovery

- **Instructor Course Studio**: Dynamic dependent dropdowns in `course_form.html` filter subcategories in real-time based on selected category, preventing invalid pairings.
- **Marketplace Browsing**: `learner_app:course_catalog` supports filtering by `category=<slug>` and `subcategory=<slug>`, dynamically surfacing subcategory filter chips when a parent category is selected. Inactive items are excluded from catalog views and public filters.
- **Breadcrumb Navigation**: Course cards and details display full taxonomy hierarchy (`Category › Subcategory`).

## 11. Course Difficulty Level and Estimated Duration Subsystem

### 11.1 Difficulty Level Classification & Guidelines

- **Tri-Level Architecture**: Structured into three distinct learner tiers:
  - `BEGINNER`: Designed for learners with little or no prior knowledge.
  - `INTERMEDIATE`: Designed for learners with foundational understanding ready for deeper workflows.
  - `ADVANCED`: Designed for experienced practitioners mastering complex topics.
- **Explanatory Guidelines**: Exposed via `course.get_difficulty_explanation()` across student-facing UI and studio forms.

### 11.2 Granular Duration Modeling & Distinction from Video Playback

- **Duration Storage (`instructor_app.Course`)**:
  - `estimated_duration_hours` (`PositiveIntegerField`, default 2): Total estimated learning hours.
  - `estimated_duration_minutes` (`PositiveIntegerField`, default 0): Additional minutes (0-59).
  - `estimated_hours` (`DecimalField`): Maintained for backwards compatibility and synchronized in `clean()` and `save()`.
- **Validation Gates (`Course.clean()`)**:
  - Enforces `hours >= 0`, `0 <= minutes < 60`, and `hours * 60 + minutes > 0`.
  - Rejects zero-duration or negative values.
  - Upper cap set at 500 hours to prevent unrealistic outliers.
- **Video Runtime Disambiguation**:
  - `total_published_modules()`: Counts distinct modules with published lessons.
  - `total_published_lessons()`: Counts total published lessons.
  - `total_video_duration_minutes()`: Aggregates runtime only for lessons of type `VIDEO`.
  - `get_formatted_video_duration()`: Formats video runtime (e.g., "20 mins"), keeping video playback strictly separate from total expected learning time (reading, labs, exercises, and quizzes).

### 11.3 UI Integration & Marketplace Discovery

- **Course Studio Wizard**: Pane 3 features difficulty selection with real-time explanatory text, hours/minutes duration inputs, and live preview badge formatting.
- **Learner Course Details**: Hero and Overview tab display structured course specs, difficulty badge, estimated learning time, module/lesson counts, and video runtime.
- **Marketplace Catalog & Cards**: Sidebar provides Beginner, Intermediate, and Advanced difficulty filter radios while preserving category, subcategory, search, rating, and pagination filters. Course cards display difficulty level and compact duration meta tags (`8h 30m`).

## 12. Learner Course Learning Interface Subsystem

### 12.1 Distraction-Free Player Architecture & Focus Mode

- **Focus Mode Engine**: Toggle button (`#focus-mode-btn`) dynamically hides the curriculum sidebar, expands the main content viewport up to 960px, and persists learner preferences across sessions via `localStorage` (`smartstudy_player_focus`).
- **Responsive Layout**: Adapts from dual-pane sticky layout on desktop to off-canvas slide-in curriculum drawer with touch-friendly backdrops on mobile and tablet devices.
- **Reading Typography**: Polished typography adhering to `--font-body`, syntax-highlighted code blocks, responsive aspect-ratio containers, and highlighted key takeaways callouts.

### 12.2 Multi-Format Media Delivery & Native Viewers

- **Video Lecture Player**: Automatically detects uploaded HTML5 video files (`lesson.video_file`) or external video URLs (`lesson.video_url`), rendering embedded responsive 16:9 players with playback controls.
- **Browser-Native PDF Viewer**: Integrates with `LessonResource` attachments of type PDF, embedding a high-fidelity inline PDF viewer card (`.pdf-viewer-card`) with direct "Open in Tab" preview and secure "Download" endpoints.
- **Learn by Trying**: Introductory prediction challenge prompts with starter code and feedback gates, followed by detailed markdown explanations and follow-up reflection challenges.

### 12.3 Interactive Curriculum Sidebar & Search

- **Module Accordion**: Groups course lessons under expandable `<details class="side-mod">` accordions, automatically expanding the active module (`is_active_module`) and displaying module-level completion counters (`mod.completed_count / mod.total_count`).
- **Lesson States & Metadata**: Distinct visual markers for completed lessons (`.mark.is-done`), pending lessons (`.mark.is-pending`), currently active lesson (`.is-current`), duration pills, and FontAwesome type icons.
- **Curriculum Filter**: Dynamic client-side lesson search input (`.side-search`) filtering lessons across modules with automatic matching accordion expansion.

### 12.4 Real-Time Completion Synchronization & Navigation

- **Bidirectional Navigation**: Bottom sticky navigation bar linking to previous/next lessons with truncated title labels, gracefully transitioning to "Course Overview" at the start and "Complete Course" at the end.
- **AJAX Progress Synchronization**: Form submission (`[data-complete-form]`) and button clicks toggle completion asynchronously via `lesson_toggle_complete` or `api_lesson_complete`, updating progress bars, hero badges, sidebar markers, and celebratory completion fireworks (`SS.celebrate()`) without full page reloads.

### 12.5 Integrated 5-Tool Learning Hub

- **Unified Tool Tabs**: 5 segmented panels integrated directly beneath the lesson content:
  - **Notes**: Private learner reflections with inline markdown editor, list of notes for the current lesson, and quick link to all course notes.
  - **Resources**: Files attached to the lesson with size badges, download counters, browser preview, and download links.
  - **Assignments**: Details requirements, deadlines, and submission status (Submitted, Graded, or Under Review) with instructor feedback.
  - **Quizzes**: Associated quizzes, passing thresholds, past attempt scores, and direct test links.
  - **Q&A Discussions**: Filtered question threads for the lesson with quick inline question posting.

## 13. Course Overview and Enrollment Architecture

### 13.1 Course Presentation & Overview Architecture

- **Course Overview Page (`templates/learner_app/course_detail.html`)**:
  - Structured hero banner displaying title, subtitle, thumbnail, instructor avatar/bio, category/subcategory hierarchy, difficulty level, and duration.
  - Clear sections for "What You Will Learn", "About This Course", "Prerequisites", and "Who This Course Is For", with graceful empty states.
- **Curriculum Preview & Expandable Modules**:
  - Collapsible module accordion sections with "Expand All" and "Collapse All" controls.
  - Granular lesson rows displaying type icons, titles, and duration.
  - Distinction between preview lessons (`is_preview=True`) with a clickable green "Sample Preview" badge and restricted lessons with a "Locked" icon.

### 13.2 Preview Lesson Access Control

- **Learning Player Access Gate (`learner_app/views.py` `learning_player`)**:
  - Non-enrolled prospective learners are permitted access if and only if `lesson.is_preview and lesson.is_published`.
  - Non-preview lessons remain strictly restricted with HTTP 404 for non-enrolled learners.

### 13.3 Payment & Secure Enrollment Engine

- **Payment Model (`learner_app.Payment`)**:
  - Manages Razorpay order details (`razorpay_order_id`, `razorpay_payment_id`, `razorpay_signature`), amounts in paise, status choices (`CREATED`, `PENDING`, `PAID`, `FAILED`, `CANCELLED`, `REFUNDED`), and unique receipt numbers (`SS-XXXXXXXX`).
- **Free vs Paid Enrollment Flows**:
  - Free courses (`is_free=True` or `price=0`): Direct enrollment via `course_enroll`, creating `Enrollment(status=ACTIVE, payment_status=FREE)`.
  - Paid courses (`access_type == PAID` and `price > 0`): `enroll_course` blocks direct enrollment and redirects to `checkout`.
  - Checkout order creation (`POST /api/payments/create-order/`): Server calculates price in paise and provides key id.
  - Server-side signature verification (`POST /api/payments/verify/`): Verifies HMAC-SHA256 signature, sets payment `PAID`, and activates `Enrollment(status=ACTIVE, payment_status=PAID)`.

### 13.4 Dedicated Enrolled Learner Experience

- **Interactive Sidebar Card**:
  - Replaces "Enroll" button with a primary "Continue Learning" action button linking to `course_continue`.
  - Displays dynamic progress bar, percentage completed, and completed vs remaining lessons counters.
  - Direct links to course revision flashcards, course resource library, and certificates if completed.

## 14. Learner Video and Lesson Experience Subsystem

### 14.1 Responsive Video Player & Multi-Speed Engine

- **Player Container (`.video-container-card` & `.video-frame`)**: Responsive 16:9 aspect ratio player hosting HTML5 video or external embeds, ensuring play, pause, volume, seeking, and fullscreen support.
- **Controls Toolbar (`.video-controls-bar`)**: Real-time duration display (`#v-cur-time` and `#v-dur-time`) in `mm:ss` format.
- **Speed Selector**: 6-speed selector (`0.75x`, `1x`, `1.25x`, `1.5x`, `1.75x`, `2x`) with active button styling (`.btn-speed.is-active`), client-side storage (`smartstudy_video_speed`), and instant rate updates.
- **Error Overlay (`.video-error-overlay`)**: Unobtrusive overlay that informs the learner if a video file or stream is unavailable without breaking page layout.

### 14.2 Playback Position Synchronization & Resuming

- **State Model Integration (`LessonProgress.last_video_position_seconds`)**: Stores learner playback position in seconds, tied directly to the learner and lesson.
- **Periodic Sync Endpoint (`POST /api/lessons/<id>/video-progress/`)**: Lightweight JSON endpoint receiving playback position updates every 5 seconds during playback, as well as on pause, ended, or page unload.
- **One-Click Resume**: Displays a resume button (`#btn-resume-video`) when a saved position (> 5s) exists, smoothly seeking the player to the previous timestamp upon user interaction.
- **Separation from Completion**: Video playback tracking is strictly separated from manual lesson completion, ensuring lessons are never marked complete unintentionally.

### 14.3 Lesson Materials & Typography Architecture

- **PDF & Downloadable Files**: Browser-embedded PDF iframe viewer in `.pdf-viewer-card`, accompanied by direct download and new-tab links. Non-previewable resources (PPT, PPTX, DOC, DOCX, ZIP) display a distinct "Download to View" badge.
- **Typography Standards (`.lesson-body`)**: Readable line-height (1.8), optimal content width (880px / 960px in focus mode), headings, lists, and syntax-highlighted code blocks.
- **Responsive Navigation & Mobile Drawer**: Sticky header navigation, previous/next lesson buttons, manual completion toggle, and collapsible curriculum sidebar sliding into an off-canvas drawer on mobile devices (`body.side-open`).

## 15. Learner Gamification & Rewards Subsystem (Virtual Coins, Daily Streaks, and Milestone Rewards)

### 15.1 Virtual Coin Economics & Transaction Ledger

- **Virtual Coin Balance (`LearnerProfile.coin_balance`)**: Non-negative integer field representing earned study coins. Pure virtual points with zero cash value, non-transferable, and non-redeemable.
- **Configurable Centralized Economics (`COIN_REWARDS`)**: Centralized reward schedule in `learner_app/services/reward_service.py`:
  - Complete Lesson: 5 coins
  - Complete Quiz: 10 coins
  - Pass Quiz: 5 bonus coins
  - Submit Assignment: 10 coins
  - Complete Daily Study Goal: 10 coins
  - Graduate / Complete Course: 50 coins
- **Atomic Ledger & Auditing (`CoinTransaction`)**: Every balance update executes under `transaction.atomic()` with `select_for_update()`, recording `amount`, `transaction_type`, `description`, `reference_type`, `reference_id`, `balance_after`, and timestamp.
- **Fair Play & Duplicate Prevention**: Queries `CoinTransaction.objects.filter(learner=learner, reference_type=ref_type, reference_id=ref_id)`. Toggling an activity incomplete and complete again never awards duplicate coins.

### 15.2 Consecutive Calendar Day Streak Engine

- **Meaningful Activity Logging (`StreakActivityLog`)**: Records timestamped events for genuine study actions (completing a lesson, quiz, assignment, or daily study goal).
- **Streak Calculation Rules (`LearningStreak`)**:
  - Same-day repeat protection maintains current streak without incrementing.
  - Active yesterday (`last_active_date == today - timedelta(days=1)`) increments `current_streak_days` by 1.
  - Missed calendar day (`(today - last_active_date).days > 1`) resets `current_streak_days` to 1 upon the next qualifying activity, while keeping `longest_streak_days` intact.
- **Streak Display Logic**: Properties `is_active_today` and `display_streak` indicate whether today is completed, expires tonight, or is broken.

### 15.3 Milestone Progression & Bonus Reward Rules

- **Milestone Ladder (`STREAK_MILESTONES`)**: 3 days (+15 coins), 7 days (+30 coins), 14 days (+50 coins), 30 days (+100 coins), 60 days (+200 coins), and 100 days (+500 coins).
- **One-Time Milestone Awards (`StreakMilestoneAward`)**: Enforced at the database level with `unique_together = ('learner', 'milestone_days')`.
- **Learner Rewards Interface (`templates/learner_app/rewards.html`)**: Interactive dashboard with coin card, streak meter, next milestone progress bar, 30-day activity calendar heatmap, rules guide, and audit ledger.

### 15.4 Administrative Governance & Audit Logging

- **Platform Oversight (`/admin-portal/coins/`)**: Real-time aggregation of circulating coins, active streaks, and milestone counts.
- **Auditable Adjustments**: Platform administrators can credit or debit coins with a mandatory audit reason. Validates that balance cannot drop below zero and creates an entry in `admin_app.AuditLog`.

## 16. Learner Achievements & Badges Subsystem

### 16.1 Categorized Achievement Engine & Definitions

- **Four Core Achievement Categories**:
  - **Learning Achievements**: Recognize volume of lesson content completed (`FIRST_LESSON` [1], `GETTING_STARTED` [10], `KNOWLEDGE_SEEKER` [25], `DEDICATED_LEARNER` [50], `LEARNING_CHAMPION` [100]).
  - **Quiz Achievements**: Recognize quiz participation and mastery (`FIRST_QUIZ` [1], `QUIZ_EXPLORER` [5], `QUIZ_MASTER` [10 passed], `PERFECT_SCORE` [100% on a quiz attempt]).
  - **Course Achievements**: Recognize full course graduation (`FIRST_COURSE` [1], `COURSE_EXPLORER` [3], `COURSE_EXPERT` [5]).
  - **Consistency Achievements**: Recognize sustained daily learning habits (`STREAK_3` [3 days], `STREAK_7` [7 days], `STREAK_30` [30 days], `STREAK_100` [100 days]).
- **Achievement Definition Model (`learner_app.models.Achievement`)**:
  - `code` (CharField, unique identifier)
  - `title` & `description` (Human-readable text)
  - `category` (Choices: LEARNING, QUIZ, COURSE, CONSISTENCY, OTHER)
  - `badge_icon` & `badge_color` (FontAwesome icon and hex color)
  - `unlock_requirement` (Human-readable unlock instruction)
  - `target_metric` & `target_value` (Verifiable metric key and threshold)
  - `coin_reward` & `points_reward` (Gamification coin and XP incentives)
  - `is_active` & `order` (Governance and sort sequence)

### 16.2 Verification Rules & Atomic Award Integrity

- **Server-Side Metric Aggregation (`AchievementService.get_learner_metrics`)**:
  - Metric calculations derive strictly from authenticated backend tables (`LessonProgress`, `QuizAttempt`, `Enrollment`, `LearningStreak`).
  - Frontend spoofing and artificial milestone injection are strictly prevented.
- **Atomic Single-Award Protection (`LearnerAchievement`)**:
  - Unique constraint `unique_together = ('learner', 'achievement')` enforces that a learner can unlock each achievement exactly once.
  - Evaluation executed inside `@transaction.atomic`.
  - Retroactive recognition guarantees existing learners automatically receive earned achievements upon evaluation.
- **Virtual Coins Integration**:
  - Unlocked achievements trigger `RewardService.award_coins` with `reference_type='ACHIEVEMENT'` and `reference_id=achievement.code`.
  - Guaranteed single credit preventing duplicate rewards.
- **Zero Notifications & Competitive Isolation**:
  - Strictly no notifications of any kind are generated.
  - Badges reflect personal mastery with no public competitive leaderboards or social feeds.

### 16.3 Learner Experience & Dashboard Presentation

- **Dedicated Achievements Gallery (`/achievements/`, `templates/learner_app/achievements.html`)**:
  - Hero summary banner showing total earned badges, available badges, collection completion percentage, recently unlocked badges, and next target milestone.
  - Categorized card grid with distinct unlocked states (color, icon, date earned, badge pill) and locked states (progress bar, percentage, requirement, coin incentive).
- **Dashboard Milestone Integration**:
  - Compact widget in `templates/learner_app/partials/_dashboard.html` and `_home_dashboard.html`.
  - Displays total badges earned, recently earned badge, and next target milestone with visual progress bar.
- **Header Navigation**:
  - Direct navigation link to Achievements in `templates/base.html`.
- **API Endpoint**:
  - `/api/achievements/summary/` returning structured JSON for frontend components and async widgets.

### 16.4 Administrative Governance Portal (`admin_app`)

- **Achievement Management Hub (`/admin-portal/achievements/`)**:
  - Platform KPI cards showing total definitions, active count, total badges awarded, and category distribution.
  - Filterable definition table with category and status filters.
- **CRUD & Status Controls**:
  - Create (`achievement_form.html`) and edit definitions with live icon/color preview.
  - Active toggle action to enable or disable evaluation of individual badges.
- **Earners Inspection (`achievement_earners.html`)**:
  - Paginated table showing all learners who unlocked a specific badge, award timestamps, and coins credited.
- **Audit Logging**:
  - Every create, edit, and toggle action generates an immutable `AuditLog` entry.

## 17. Learner Coins Redemption & Virtual Perks Subsystem

### 17.1 Perk Categories & Customization Slots

- **Three Core Perk Categories**:
  - **Profile Customization (`PROFILE`)**: Avatar frames, portfolio header mesh backgrounds, and special badges.
  - **Interface Themes (`THEME`)**: Alternative accent themes (`--primary` and related shades) and modern glass dashboard card styling.
  - **Learning Experience Perks (`EXPERIENCE`)**: Custom study timer skins (Ruby Red, Matrix Green), animated progress card styles, and reusable study energy flairs.
- **Mutually Exclusive Customization Slots (`Perk.CustomizationSlot`)**:
  - Slots: `AVATAR_FRAME`, `PROFILE_BG`, `PROFILE_BADGE`, `ACCENT_THEME`, `DASHBOARD_STYLE`, `TIMER_SKIN`, `CARD_STYLE`.
  - Enforces that only one perk per slot can be active at a time for any given learner.
  - Equipping an item in a slot automatically un-equips any other active perk in the same slot.

### 17.2 Models & Ownership Ledger

- **Perk Model (`learner_app.models.Perk`)**: Defines code, name, description, category, perk_type (permanent vs reusable), customization_slot, coin_price, icon_class, image, preview_css, accent_color, and is_active.
- **LearnerPerk Model (`learner_app.models.LearnerPerk`)**: Tracks ownership, `is_active` equipped status, `purchase_count`, `coins_spent`, and timestamps. Unique constraint `unique_together = ('learner', 'perk')` enforces single ownership for permanent perks.
- **Coin Ledger Integration (`CoinTransaction`)**: Perk redemptions record transaction type `PERK_REDEMPTION` with negative amounts, reference type `PERK_REDEMPTION`, and updated balance.

### 17.3 Backend Verification & Atomic Redemption

- **Atomic Validation (`PerkService.redeem_perk`)**:
  - Evaluates under `@transaction.atomic` with `select_for_update()`.
  - Verifies perk active state and learner balance.
  - Permanent perks reject duplicate purchases; reusable perks increment `purchase_count`.
  - Non-negative balance boundary strictly enforced.
- **Zero Academic Advantage**: Perks provide strictly cosmetic and visual upgrades. No paid access to quiz answers, course content, or test bypasses.

### 17.4 Frontend Styling & Customization Pipeline

- **Global Context Injection (`admin_app.context_processors.platform_context`)**: Exposes `active_perks` dictionary to all templates.
- **Dynamic Head CSS Injector (`_head_assets.html`)**: Injects scoped CSS rules for active avatar frames, portfolio headers, and accent theme variables (`--primary`), seamlessly respecting light and dark mode modes.
- **Catalogue & Management Interface (`templates/learner_app/perks.html`)**: Interactive tabs, live balance header, unlock confirmation modals, and "My Unlocked Perks" table.
- **Admin Governance (`admin_app`)**: Complete catalogue CRUD, active purchasing toggles, and earners audit table.

---

## 18. Learner Daily & Weekly Learning Challenges Subsystem

### 18.1 Overview & Architecture

The Learning Challenges Subsystem provides structured, time-bounded habits and goals to motivate consistent learning engagement without external gimmicks. It introduces:

1. **Daily Challenges**: Rapid, high-frequency learning activities (completing 2 lessons, 30 minutes study timer, 1 quiz, reviewing 3 flashcards, completing 1 study task).
2. **Weekly Challenges**: Sustained milestones (10 lessons, 3 hours study timer, 3 quizzes, 5-day streak, 5 study tasks).
3. **Idempotent Period Assignments**: Automated assignment per period (day/week) preventing duplicates via composite database constraints.
4. **Verifiable Activity Evaluation**: Progress calculated directly from genuine database entities (`LessonProgress`, `StudySession`, `QuizAttempt`, `FlashcardReview`, `StudyTask`, `StreakActivityLog`).
5. **Reward Ledger & Fair-Play**: Configurable virtual coin rewards credited atomically via `CoinTransaction` with `CHALLENGE_REWARD` transaction type.

### 18.2 Data Models & Schema

- **`LearningChallenge` (`learner_app.models.LearningChallenge`)**:
  - `code` (`CharField(max_length=64, unique=True)`): Immutable system code.
  - `title` (`CharField(max_length=150)`): Learner-facing title.
  - `description` (`TextField`): Clear completion guidance.
  - `frequency` (`CharField`): `DAILY` vs `WEEKLY`.
  - `target_metric` (`CharField`): Supported values include `LESSONS_COMPLETED`, `STUDY_MINUTES`, `QUIZZES_COMPLETED`, `FLASHCARDS_REVIEWED`, `TASKS_COMPLETED`, `STREAK_MAINTAINED`.
  - `target_value` (`PositiveIntegerField`): Numeric completion threshold.
  - `coin_reward` (`PositiveIntegerField`): SmartStudy coins awarded upon completion.
  - `icon_class` & `accent_color`: Visual badges for cards.
  - `is_active` (`BooleanField`): Administrative availability toggle.
  - `order` (`PositiveIntegerField`): Presentation ordering.

- **`LearnerChallengeProgress` (`learner_app.models.LearnerChallengeProgress`)**:
  - `learner` (`ForeignKey(User)`): Learner owning this progress slice.
  - `challenge` (`ForeignKey(LearningChallenge)`): Target challenge definition.
  - `period_start` (`DateField`): Period start date (e.g. today or Monday).
  - `period_end` (`DateField`): Period end date (e.g. today or Sunday).
  - `current_progress` (`PositiveIntegerField`): Verified progress achieved in period.
  - `status` (`CharField`): `PENDING`, `IN_PROGRESS`, `COMPLETED`.
  - `is_rewarded` (`BooleanField`): Prevents multiple payouts for the same period.
  - `completed_at` (`DateTimeField`): Completion timestamp.
  - `coins_awarded` (`PositiveIntegerField`): Coins credited.
  - `unique_together = ('learner', 'challenge', 'period_start')`: Hard database boundary guaranteeing zero duplicate assignments per period.

### 18.3 Verification & Evaluation Engine

- **Service Layer (`ChallengeService`)**:
  - `get_period_dates(frequency, now_date)`: Calculates exact daily (`[today, today]`) and weekly (`[Monday, Sunday]`) calendar boundaries.
  - `assign_challenges_for_learner(learner, now_date)`: Idempotently creates pending period progress records.
  - `calculate_metric_progress(learner, target_metric, start_date, end_date)`: Executes focused, index-backed aggregate queries against trusted database models:
    - `LESSONS_COMPLETED`: `LessonProgress.objects.filter(is_completed=True)` within period timestamps.
    - `STUDY_MINUTES`: `StudySession.objects.filter()` summing `get_duration_seconds() // 60`.
    - `QUIZZES_COMPLETED`: `QuizAttempt.objects.filter()` within period timestamps.
    - `FLASHCARDS_REVIEWED`: `FlashcardReview.objects.filter()` within period timestamps.
    - `TASKS_COMPLETED`: `StudyTask.objects.filter(is_completed=True)` within period timestamps.
    - `STREAK_MAINTAINED`: Distinct active study dates in `StreakActivityLog` within period bounds.
  - `evaluate_and_update_challenges(learner, now_date)`: Evaluates targets under `@transaction.atomic`. When progress meets or exceeds `target_value`, switches status to `COMPLETED` and invokes `RewardService.award_coins(transaction_type=CHALLENGE_REWARD)`.

### 18.4 Learner Frontend & Dashboard Integration

- **Dedicated Challenges Page (`templates/learner_app/challenges.html`)**:
  - Route `/challenges/` displaying active Today's Challenges, Weekly Milestones, progress bars, percentage indicators, coin badges, and past completion history table.
- **Async JSON APIs**:
  - `GET /api/challenges/summary/`: Returns serialized challenges state, daily/weekly counts, and coin balances.
  - `POST /api/challenges/evaluate/`: Triggers re-evaluation and returns newly completed awards.
- **Dashboard Quick Card (`_dashboard.html`, `_home_dashboard.html`)**:
  - Rendered via template tag `{% learner_challenges_compact as chal_summary %}`.
  - Compact widget showing today's progress bars and completion status.
- **Navigation Integration**: Link in user dropdown menu in `templates/base.html`.

### 18.5 Administrator Governance (`admin_app`)

- **Challenges Directory (`/admin-portal/challenges/`)**: Lists all challenges with frequency badges, target metrics, coin rewards, total completions, and total assignments.
- **CRUD Operations**: Admin wizard to create and edit challenges with full field validation.
- **Active Toggling**: Safe one-click toggle to disable/enable challenges with immutable `AuditLog` records.
- **Learners & Completion Ledger (`/admin-portal/challenges/<id>/earners/`)**: Paginated table listing learner progress, completion timestamps, and coins awarded.

---

## 19. Dynamic Course Carousel Subsystem

### 19.1 Architectural Overview & Core Goals

The Dynamic Course Carousel Subsystem brings modern, interactive, learner-controlled horizontal exploration to the SmartStudy homepage without introducing external frontend dependencies or heavy JavaScript frameworks.

Core design principles:

1. **Real Data Exclusivity**: Queries exclusively from live published courses (`status=PUBLISHED`).
2. **Zero Fake Content**: No hardcoded courses, mockup cards, or fake reviews.
3. **Suppression of Empty Sections**: Carousels only render when matching course records exist in the database.
4. **Cross-Section Deduplication**: Disjoint query sets guarantee that a course appearing in the Featured section will not be redundantly duplicated in Popular, Top Rated, or Recently Added sections.
5. **No Auto-Sliding**: Learner remains in full control; navigation is entirely user-driven through arrow buttons, touch/swipe gestures, desktop mouse dragging, or keyboard navigation.

### 19.2 Homepage Carousel Sections

- **Featured Courses**: Published courses explicitly marked `is_featured=True`, falling back to the highest-enrolled published courses if none are flagged.
- **Popular Courses**: Published courses ordered by `total_enrollments` and `average_rating`, excluding already featured courses.
- **Top Rated Courses**: Published courses with `average_rating > 0`, ordered by highest average rating and review count, excluding prior courses.
- **Recently Added Courses**: Published courses ordered by `created_at` descending, excluding prior courses.
- **Continue Learning**: Rendered specifically for authenticated learners with active (`completed=False`) enrollments, sorted by `last_accessed_at` and `enrolled_at`, displaying the learner's live progress percentage.

### 19.3 Reusable Carousel Component (`templates/components/_course_carousel.html`)

- **Component Inputs**: `carousel_id`, `title`, `eyebrow`, `subtitle`, `courses`, `enrolled`, `see_all_url`.
- **Semantic Structure**: `<section class="section carousel-section" data-carousel-id="..." aria-labelledby="...">`.
- **Navigation Controls**: Left and right circular buttons (`.carousel-btn--prev`, `.carousel-btn--next`) with `aria-label`, `aria-controls`, and dynamic disabled states at boundary limits.
- **Scroll Track**: Viewport container with `.carousel-track`, `role="region"`, `tabindex="0"`, and `aria-label`.
- **Cards**: Reuses `components/_course_card.html` with thumbnail, category badge, difficulty level, instructor name, duration, star rating & review count, price/Free label, and live progress bar for enrolled learners.

### 19.4 Design System & Vanilla JS Controller

- **CSS Architecture (`static/css/ss-pages.css`)**:
  - CSS scroll snap: `scroll-snap-type: x mandatory; scroll-snap-align: start;`.
  - Responsive sizing:
    - Mobile (< 640px): 85% width (`max-width: 320px`) with a peek of the next card to signal scrollability.
    - Tablet (640px - 959px): 50% width (2 cards visible).
    - Desktop (960px - 1279px): 33.333% width (3 cards visible).
    - Wide Desktop (>= 1280px): 25% width (4 cards visible).
  - Clean hidden scrollbars across WebKit, Gecko, and Trident engines.
  - Full light/dark theme adaptation using SmartStudy CSS variables.
- **JS Controller (`initCourseCarousels` in `static/js/smartstudy.js`)**:
  - Previous/Next button smooth scrolling by step width.
  - Active boundary state detection updating `disabled` attribute on scroll and resize.
  - Keyboard navigation: Left and Right arrow keys scroll the focused track.
  - Desktop mouse drag-to-scroll with pointer events and a 5px drag threshold so clicks on course cards function normally.
  - Native touch/swipe momentum scrolling on iOS and Android devices.

---

## 20. Admin Dropdown Menu Vertical Scrolling Subsystem

### 20.1 Architectural Overview & Overflow Prevention

The Admin Dropdown Menu in the primary navigation bar (`templates/base.html`) aggregates personal, learner, instructor, and administrative navigation links (23 items in total). Prior to vertical scroll integration, the expanded menu rendered to over 900px in height, extending beyond the visible bottom of typical viewports.

Core principles:

1. **Vertical Bounds**: Capped at `max-height: min(70vh, 500px);` ensuring the dropdown never overflows the viewport on desktop, tablet, or mobile displays.
2. **Dynamic Height Calculation**: JavaScript controller computes exact available distance from the toggle button to the viewport bottom (`window.innerHeight - rect.bottom - 16`), adapting dynamically on window resize or device orientation change.
3. **Scroll Containment**: `overscroll-behavior: contain;` prevents scroll chaining to the outer page when reaching top/bottom bounds.
4. **Stable Layout**: `scrollbar-gutter: stable;` and `overflow-x: hidden;` eliminate horizontal shift when the vertical scrollbar appears.
5. **Aesthetic Theming**: Subtle 6px custom WebKit scrollbar matching design tokens (`var(--border-strong)` and `var(--text-3)`), operating cleanly in both light and dark themes.
6. **Open State Preservation**: Scrolling via mouse wheel or touch gesture does not close the dropdown; clicking/dragging the scrollbar thumb remains scoped inside the dropdown container.

## 21. Instructor Studio Application Architecture

The `instructor_app` provides a centralized, secure teaching and course management suite for educators:

### 21.1 Core Modules & Services

- **`instructor_app.views`**: Enforces `@instructor_required` access gating against `is_verified` or approved `InstructorApplication`.
- **`CurriculumService`**: Validates course readiness against the publishing checklist before allowing publication.
- **`ResourceService` & `MediaService`**: Validates file types, extensions, and file sizes across uploads; manages lifecycle signals.
- **`PerformanceReportService` & `LearningAnalyticsService`**: Aggregates verified student performance, quiz attempts, completion rates, and bottlenecks.

### 21.2 Navigation & Workspaces

- **Overview & Courses**: Authentic metrics (courses, published, drafts, enrolled learners, completion rate, gross verified sales).
- **Course Studio**: Creation, editing, autosaving, curriculum reordering, and publishing checklist evaluation.
- **Assessment Management**: Quiz creation (MCQ & True/False) and Assignment management with rubric-based review.
- **Learner Management**: Per-course learner progress, completed lessons, and certificates.
- **Course Q&A & Reviews**: Moderation of course questions and read-only inspection of verified learner reviews.
- **Verified Sales & Payments**: Integration with `Payment` model records to report successful Razorpay transactions.

## 22. Platform Admin Application Architecture

The `admin_app` serves as the centralized governance, moderation, and finance management portal for platform administrators:

### 22.1 Authentication & Gating

- Accessible only via `@login_required` and `@user_passes_test(is_platform_admin)`.
- Enforces strict role checks (`User.Role.ADMIN` or `is_superuser`). Regular learners and instructors are redirected.

### 22.2 Core Management Workspaces

- **Overview & Governance**: Real-time KPI aggregation from database models (Users, Enrollments, Courses, Verified Revenue in INR).
- **User & Instructor Management**: User activation/deactivation, role filtering, and instructor application review (`InstructorApplication`).
- **Course & Category Administration**: Platform-wide course approval/rejection/publishing, categories, and subcategories.
- **Content & Assessment Moderation**: Review moderation (`CourseReview.is_approved`), Quiz/Assignment inspection, Discussion moderation, and Certificate revocation.
- **Finance & Audits**: Verified Razorpay transaction inspection, payment status filtering, and comprehensive immutable `AuditLog` tracking.
