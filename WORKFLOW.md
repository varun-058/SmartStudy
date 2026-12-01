# SmartStudy — System & User Workflows

This document maps the end-to-end workflows across SmartStudy's three Django applications (`learner_app`, `instructor_app`, and `admin_app`) routed from [config/urls.py](config/urls.py).

## 1. High-Level Platform Architecture

```mermaid
flowchart TD
    Entry["Visitor / User hits /"] --> Auth{"Authenticated?"}
    Auth -- "No" --> Marketing["Public Marketing Home & Catalog (/courses/)"]
    Auth -- "Yes" --> Role{"User Role"}
    Role -- "LEARNER" --> LHome["Learner Home Dashboard (/)"]
    Role -- "INSTRUCTOR" --> IHome["Instructor Dashboard (/instructor/)"]
    Role -- "ADMIN" --> AHome["Admin Portal (/admin-portal/)"]
```

## 2. Learner Workflow

### 2.1 Discovery, Enrollment & Razorpay Checkout

```mermaid
flowchart TD
    Catalog["Browse Catalog (/courses/)"] --> Detail["Course Detail (/courses/<slug>/)"]
    Detail --> FreeCheck{"Free or Paid?"}
    FreeCheck -- "Free" --> FreeEnroll["Enroll Directly (POST /courses/<slug>/enroll/)"]
    FreeCheck -- "Paid" --> Checkout["Checkout Page (/courses/<slug>/checkout/)"]
    Checkout --> CreateOrder["POST /api/payments/create-order/"]
    CreateOrder --> KeyMode{"Placeholder or Real Razorpay Keys?"}
    KeyMode -- "Placeholder" --> SimModal["In-App Simulated Test Checkout"]
    KeyMode -- "Real Keys" --> RzpModal["Razorpay Checkout Modal"]
    SimModal --> Verify["POST /api/payments/verify/"]
    RzpModal --> Verify
    RzpModal -. "Async backup" .-> Webhook["POST /api/payments/webhook/ (X-Razorpay-Signature)"]
    Verify --> ActiveEnroll["Payment PAID + Active Enrollment"]
    Webhook --> ActiveEnroll
    ActiveEnroll --> Result["Payment Result & Receipt (/payments/<order_id>/receipt/)"]
    FreeEnroll --> Player["Learning Player (/courses/<slug>/learn/<lesson_id>/)"]
    ActiveEnroll --> Player
```

### 2.2 Learning Player, Assessments & Certificates

```mermaid
flowchart LR
    Player["Learning Player"] --> LessonComplete["Mark as Complete"]
    Player --> Practice["Interactive Exercises (Predict / Code / Explain)"]
    Player --> Notes["Personal Notes & Lesson Discussions"]
    Player --> Quizzes["Quizzes & Assignments"]
    Player --> PeerWork["Peer-Review Submissions"]
    LessonComplete --> Progress["Update Enrollment Progress + Streak + XP + Coins"]
    Quizzes --> Progress
    Progress --> CertCheck{"100% Complete?"}
    CertCheck -- "Yes" --> Cert["Issue Verified Certificate (/certificate/verify/<code>/)"]
```

### 2.3 Spaced Revision, Planner & Gamification

- **Spaced Revision (`/revision/`, `/revision/session/`)**: Due/overdue flashcards and interactive sessions (`DAILY_REVIEW`, `MICRO_CHALLENGE`, `TOPIC_FOCUS`) via `/api/revision/session/start/`, `/review/`, and `/complete/`.
- **Study Planner (`/planner/`)**: Daily study timer, task checklist, and planner history (`/planner/history/`).
- **Goals & Custom Milestones (`/goals/`)**: Daily/weekly targets, activity heatmap, and custom milestones via `/api/goals/milestones/` and `/api/goals/milestones/create/`.
- **Gamification & Portfolio**: Streaks, Coins, Challenges (`/challenges/`), Perks Shop (`/perks/`), Achievements (`/achievements/`), Leaderboard (`/leaderboard/`), and Public Portfolio (`/portfolio/<username>/`).

## 3. Instructor Workflow

```mermaid
flowchart TD
    Apply["Instructor Application (/instructor/apply/)"] --> Approved["Admin Approves Instructor"]
    Approved --> CreateCourse["Create Course (/instructor/courses/create/)"]
    CreateCourse --> Curriculum["Build Modules, Lessons, Resources & Exercises"]
    Curriculum --> Assessments["Add Quizzes, Assignments & Peer Reviews"]
    Assessments --> SubmitReview["Submit for Admin Review (/instructor/courses/<id>/submit/)"]
    SubmitReview --> ReviewState{"Admin Decision"}
    ReviewState -- "Changes Requested" --> Curriculum
    ReviewState -- "Published" --> Live["Course Live in Catalog"]
    Live --> Grading["Grade Submissions & View Analytics (/instructor/analytics/)"]
```

## 4. Admin Portal Workflow (`/admin-portal/`)

- **Instructor & Course Governance**: Review instructor applications, approve/reject/unpublish submitted courses, and manage categories & subcategories.
- **Content Moderation & Quality**: Review moderation reports (`/admin-portal/moderation/`), manage discussions, reviews, certificates (including revocation), and platform settings (`/admin-portal/settings/`).
- **Engagement & Operations**: Monitor payments (`/admin-portal/payments/`), audit logs (`/admin-portal/audit-logs/`), coins/streaks, achievements, perks, and challenges.
