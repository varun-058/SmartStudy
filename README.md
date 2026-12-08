# SmartStudy — Advanced Local EdTech & Active Learning Platform

SmartStudy is an advanced online learning marketplace and EdTech platform built with **Python 3.14** and **Django 6.1**.

> **IMPORTANT**: This project is strictly designed and configured for **LOCAL DEVELOPMENT on Windows PC**. There are **no cloud dependencies, no Docker containers, and no deployment configurations**. All media files, static assets, user sessions, and database entries run 100% locally on your machine.

---

## 1. Local Architecture

SmartStudy strictly enforces the 3-application architecture:

1. **`admin_app`**: Platform governance, user accounts lifecycle, instructor application reviews, course publication approvals, category taxonomy, moderation queue, platform-level analytics reports, and security audit trail.
2. **`instructor_app`**: Creator workspace, course authoring studio, module and lesson structuring, interactive exercise builder (code labs, predict-output, find-error, MCQs, rubric-evaluated explain-concept), course analytics diagnostics, and student submissions grading.
3. **`learner_app`**: Course discovery marketplace, interactive learning player with intuition-first prediction challenges, isolated subprocess code execution sandbox, SuperMemo-2 (SM-2) Spaced Revision Center, habit streak tracking, milestone achievements, personal analytics, and verifiable credentials.

---

## 2. Core Interactive Engines

- **Engine 1: The Learning Engine (Active Understanding)**
  - *Learn by Trying*: Submit initial intuition/prediction before lesson explanation; evaluate understanding improvement delta.
  - *Sandboxed Python Runner*: Executes user code locally in isolated subprocesses with timeouts and security blocklists.
  - *Progressive 5-Tier Guided Hints*: General direction $\rightarrow$ Key concept $\rightarrow$ Likely mistake $\rightarrow$ Worked example $\rightarrow$ Complete explanation.
  - *Rubric Evaluator*: Automated, deterministic evaluation of concept explanations.
- **Engine 2: The Memory Engine (Spaced Revision)**
  - *SuperMemo-2 (SM-2) Algorithm*: Dynamically schedules review intervals and updates ease factors ($EF$) based on student recall quality (Again, Hard, Good, Easy).
  - *Daily Revision Center*: Organizes due, overdue, and upcoming concept reviews with automatic flashcard generation.
- **Engine 3: Motivation & Habits Engine**
  - *Verified Learning Streaks*: Daily activity logs prevent artificial inflation; streaks advance only on genuine learning events.
  - *Server-Side Levels & XP*: Non-linear mastery curve ($Threshold(L) = 100 \times (L - 1)^{1.5}$).
  - *Study Planner*: Daily & weekly study tasks, duration tracking, and goal progress.
- **Engine 4: Learning Analytics & Personalized Recommendations**
  - Comprehensive learner, course, instructor, and admin analytics.
  - Multi-factor topic mastery diagnostics.
  - Next lesson, weak-topic exercise, and revision recommendations with transparent explanations.
- **Engine 5: Community, Peer Learning & Portfolio**
  - Course discussions with threaded replies, upvotes, and accepted answers.
  - Peer review assignments with self-review prevention.
  - Study groups with messaging and member caps.
  - Public/private learner portfolio and cryptographic certificate verification.

---

## 3. Local Installation & Setup Guide (Windows PC)

### Step 1: Open Terminal in Project Directory

Open **PowerShell** or **Command Prompt** in `SmartStudy`:

```powershell
cd "d:\anitigravity IDE\SmartStudy"
```

### Step 2: Activate the Virtual Environment

Activate the pre-configured Windows virtual environment:

```powershell
# PowerShell:
.\.venv\Scripts\Activate.ps1

# Or Command Prompt (cmd.exe):
.\.venv\Scripts\activate.bat
```

*(If Python dependencies need to be re-installed locally)*:

```powershell
pip install -r requirements.txt
```

### Step 3: Run Database Migrations

Create and update the local SQLite database schema:

```powershell
python manage.py migrate
```

### Step 4: Populate Realistic Seed Data

Populate realistic courses, lessons, interactive exercises, flashcards, and test accounts:

```powershell
python manage.py seed_smartstudy
```

### Step 5: Start the Local Development Server

```powershell
python manage.py runserver 127.0.0.1:8000
```

Open your web browser and navigate to: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

---

## 4. Default Local Accounts (from Seed Data)

| Role | Username | Password | Access URL |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin1234` | `http://127.0.0.1:8000/admin-portal/` |
| **Instructor** | `alex_instructor` | `instructor1234` | `http://127.0.0.1:8000/instructor/` |
| **Learner** | `student_sam` | `learner1234` | `http://127.0.0.1:8000/` |

---

## 5. Local Automated Testing Suite

SmartStudy includes 49 automated unit and regression tests covering permissions, security sandboxes, SM-2 algorithms, analytics, peer review, and moderation:

```powershell
python manage.py test
```

To run a Django system health check:

```powershell
python manage.py check
```

---

## 6. Local Media and Static Assets Handling

- **Static Assets** (CSS, JS, Fonts): Located in `static/` and served automatically by Django in development (`DEBUG = True`).
- **Media Uploads** (Thumbnails, Video files, Lesson resources, Avatars): Stored locally in `media/` on your Windows drive and served through Django's local static media handler in `config/urls.py`.

---

## 7. Frontend Notes (templates, CSS, JavaScript)

- **No build step.** The UI is Django templates + `static/css/ss-core.css`, `static/css/ss-pages.css`, `static/js/smartstudy.js`, `static/js/player.js`, `static/js/pages.js`. Nothing to `npm install`.
- **Internet access for three CDNs.** Google Fonts, Font Awesome icons and Chart.js (admin/analytics charts) are loaded from CDNs. Offline, the app still works but falls back to system fonts, loses icons and charts. To run fully offline, download those files into `static/vendor/` and change the three `<link>`/`<script>` tags in `templates/components/_head_assets.html` and the Chart.js tags in the analytics/admin dashboard templates.
- **Password-reset emails** are printed in the terminal running `runserver` (console email backend). Copy the link from there. Set `EMAIL_BACKEND`/`EMAIL_HOST*` environment variables for real delivery.
- **Theme** (light/dark) is saved in the browser (`localStorage`, key `ss-theme`).
- **Learner pages:** Home, Explore, Course detail, My Courses, Learning player, Daily Revision, Flashcards, Topic Mastery, Practice History, My Progress (goals, streak, level), Study Planner, My Analytics, Notifications, Leaderboard, Study Groups, Discussions, Peer Review, Bookmarks, Certificates, Portfolio, Profile.
- **Instructor pages:** Studio overview, Create/Edit course, Curriculum (drag-and-drop ordering), Lesson / Exercise / Assessment editors, Learner submissions, Course analytics, Portfolio analytics, Profile.
- **Admin pages:** Dashboard, Users, Instructor applications, Courses (approve / request changes), Categories, Reports, Moderation, Audit logs, Settings, Certificate revocation.
- See `FRONTEND_AUDIT.md` for what was verified, what could not be verified without a browser, and known gaps.

---

## 8. Note for Email Recipients (`SmartStudy_email.zip`)

If you received this project as `SmartStudy_email.zip` via email, `.py`, `.js`, and dummy `.zip` files were suffixed with `.txt` so Gmail would allow the attachment.

1. **Restore `.py`, `.js`, and `.zip` files**
   After extracting the zip, run this PowerShell command from the `SmartStudy` root folder:

   ```powershell
   Get-ChildItem -Recurse -File -Filter *.txt | Where-Object { $_.Name -match '\.(py|js|zip)\.txt$' } | Rename-Item -NewName { $_.Name -replace '\.txt$', '' }
   ```

2. **Create a new virtual environment (`.venv` was excluded)**
   Create a fresh `.venv` and install the dependencies before running the server:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver 127.0.0.1:8000
   ```
