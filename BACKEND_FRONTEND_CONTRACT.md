# SmartStudy - Backend & Frontend Integration Contract

This document specifies the contracts, URL route names, expected context variables, REST endpoints, and template conventions shared across SmartStudy.

---

## 1. Authentication & Roles

- **Roles**:
  - `ADMIN`: Has access to `/admin-portal/` and core platform operations.
  - `INSTRUCTOR`: Has access to `/instructor/` studio, course authoring, and grading once approved by an administrator.
  - `LEARNER`: Has access to marketplace, learning player, daily revision, goals, and portfolio.
- **Login URL**: `learner:login` (`/login/`)
- **Learner Register URL**: `learner:register` (`/register/`) and `learner:learner_register` (`/learner/register/`)
- **Instructor Register URL**: `instructor_app:register` (`/instructor/register/`)
- **Logout URL**: `learner:logout` (`/logout/`)
- **Profile URL**: `learner:profile` (`/profile/`) (GET/POST)
- **Password Change URL**: `learner:change_password` (`/profile/password/`) (GET/POST)
- **Password Reset URLs**:
  - `learner:password_reset` (`/password-reset/`)
  - `learner:password_reset_done` (`/password-reset/done/`)
- **Instructor Onboarding Rule**:
  - Direct instructor sign-up creates user with `role=INSTRUCTOR`, `InstructorProfile(is_verified=False)`, and `InstructorApplication(status='PENDING')`.
  - Unapproved instructors are gated server-side by `@instructor_required` and redirected to `/instructor/apply/` until an administrator approves them in `/admin-portal/instructors/<id>/review/`.
  - Upon admin approval, `is_verified` is set to `True`, `status` is set to `APPROVED`, and full studio access is unlocked.

---

## 2. Core URL Names & Routing Map

### `admin_app` (Namespace: `admin_app`)

- `/admin-portal/` -> `admin_app:dashboard` (Context: `stats`, `recent_users`, `pending_courses`, `pending_instructors`)
- `/admin-portal/users/` -> `admin_app:user_list` (Context: `users`, `role_filter`, `search_query`)
- `/admin-portal/users/<int:user_id>/toggle-status/` -> `admin_app:toggle_user_status` (POST)
- `/admin-portal/instructors/` -> `admin_app:instructor_applications` (Context: `applications`)
- `/admin-portal/instructors/<int:app_id>/review/` -> `admin_app:review_instructor` (POST: approve/reject)
- `/admin-portal/courses/` -> `admin_app:course_list` (Context: `courses`, `status_filter`)
- `/admin-portal/courses/<int:course_id>/review/` -> `admin_app:review_course` (POST: approve/reject/request_modifications/publish/unpublish/archive)
- `/admin-portal/courses/<int:course_id>/history/` -> `admin_app:course_history` (GET: full chronological audit trail)
- `/admin-portal/categories/` -> `admin_app:categories` (GET/POST)
- `/admin-portal/audit-logs/` -> `admin_app:audit_logs` (Context: `logs`)
- `/admin-portal/settings/` -> `admin_app:settings` (GET/POST)
- `/admin-portal/quizzes/` -> `admin_app:admin_quiz_list` (Context: `quizzes`, `search_query`)
- `/admin-portal/quizzes/<int:quiz_id>/attempts/` -> `admin_app:admin_quiz_attempts` (Context: `quiz`, `attempts`)
- `/admin-portal/quizzes/<int:quiz_id>/delete/` -> `admin_app:admin_quiz_delete` (POST)
- `/admin-portal/assignments/` -> `admin_app:admin_assignment_list` (Context: `assignments`, `search_query`)
- `/admin-portal/assignments/<int:assignment_id>/submissions/` -> `admin_app:admin_assignment_submissions` (Context: `assignment`, `submissions`)
- `/admin-portal/assignments/<int:assignment_id>/delete/` -> `admin_app:admin_assignment_delete` (POST)
- `/admin-portal/assessment-activity/` -> `admin_app:admin_assessment_activity` (Context: KPI summary, `recent_attempts`, `recent_submissions`)
- `/admin-portal/course-progress/` -> `admin_app:course_progress_list` (Context: `enrollments`, `all_courses`, KPI summary metrics, search & filter)
- `/admin-portal/study-activity/` -> `admin_app:admin_study_planner_activity` (Context: `total_tasks`, `completed_tasks`, `task_completion_rate`, `total_goals`, `today_goals`, `total_sessions`, `total_study_hours`, `recent_tasks`, `recent_sessions`, `recent_goals`, search & filter)

### `instructor_app` (Namespace: `instructor_app`)

- `/instructor/` -> `instructor_app:dashboard` (Context: `courses`, `total_students`, `total_revenue`, `analytics_summary`)
- `/instructor/apply/` -> `instructor_app:apply` (GET/POST: Application form)
- `/instructor/profile/` -> `instructor_app:profile` (GET/POST: Profile form)
- `/instructor/courses/` -> `instructor_app:course_list` (Context: `courses`)
- `/instructor/courses/create/` -> `instructor_app:course_create` (GET/POST)
- `/instructor/courses/<int:course_id>/edit/` -> `instructor_app:course_edit` (GET/POST)
- `/instructor/courses/<int:course_id>/autosave/` -> `instructor_app:api_autosave_course` (POST AJAX)
- `/instructor/courses/<int:course_id>/curriculum/` -> `instructor_app:course_curriculum` (GET: modules & lessons)
- `/instructor/courses/<int:course_id>/submit/` -> `instructor_app:submit_review` (POST/GET: validates curriculum and submits)
- `/instructor/courses/<int:course_id>/reorder/` -> `instructor_app:api_reorder_curriculum` (POST AJAX)
- `/instructor/courses/<int:course_id>/modules/create/` -> `instructor_app:module_create` (POST)
- `/instructor/modules/<int:module_id>/edit/` -> `instructor_app:module_edit` (GET/POST)
- `/instructor/modules/<int:module_id>/delete/` -> `instructor_app:module_delete` (POST)
- `/instructor/modules/<int:module_id>/duplicate/` -> `instructor_app:duplicate_module` (POST)
- `/instructor/modules/<int:module_id>/assessment/` -> `instructor_app:module_assessment_edit` (GET/POST)
- `/instructor/modules/<int:module_id>/lessons/create/` -> `instructor_app:lesson_create` (GET/POST)
- `/instructor/lessons/<int:lesson_id>/edit/` -> `instructor_app:lesson_edit` (GET/POST)
- `/instructor/lessons/<int:lesson_id>/delete/` -> `instructor_app:lesson_delete` (POST)
- `/instructor/lessons/<int:lesson_id>/duplicate/` -> `instructor_app:duplicate_lesson` (POST)
- `/instructor/resources/<int:resource_id>/download/` -> `instructor_app:download_lesson_resource` (GET: restricted FileResponse)
- `/instructor/resources/<int:resource_id>/delete/` -> `instructor_app:lesson_resource_delete` (POST)
- `/instructor/api/chunked-upload/` -> `instructor_app:api_chunked_upload` (POST AJAX: resumable upload)
- `/instructor/lessons/<int:lesson_id>/exercises/create/` -> `instructor_app:exercise_create` (GET/POST)
- `/instructor/exercises/<int:exercise_id>/edit/` -> `instructor_app:exercise_edit` (GET/POST)
- `/instructor/courses/<int:course_id>/analytics/` -> `instructor_app:course_analytics` (Context: `enrollments`, `dropoff_rate`, `lesson_stats`)
- `/instructor/submissions/` -> `instructor_app:submission_list` (Context: `submissions`)
- `/instructor/submissions/<int:submission_id>/grade/` -> `instructor_app:submission_grade` (GET/POST)
- `/instructor/quizzes/` -> `instructor_app:quiz_list` (Context: `quizzes`, `courses`)
- `/instructor/quizzes/create/` -> `instructor_app:quiz_create` (GET/POST)
- `/instructor/quizzes/<int:quiz_id>/edit/` -> `instructor_app:quiz_edit` (GET/POST)
- `/instructor/quizzes/<int:quiz_id>/delete/` -> `instructor_app:quiz_delete` (POST)
- `/instructor/quizzes/<int:quiz_id>/questions/` -> `instructor_app:quiz_question_manage` (Context: `quiz`, `questions`)
- `/instructor/quizzes/<int:quiz_id>/questions/create/` -> `instructor_app:quiz_question_create` (GET/POST)
- `/instructor/questions/<int:question_id>/edit/` -> `instructor_app:quiz_question_edit` (GET/POST)
- `/instructor/questions/<int:question_id>/delete/` -> `instructor_app:quiz_question_delete` (POST)
- `/instructor/quizzes/<int:quiz_id>/attempts/` -> `instructor_app:quiz_attempts_view` (Context: `quiz`, `attempts`)
- `/instructor/assignments/` -> `instructor_app:assignment_list` (Context: `assignments`, `courses`)
- `/instructor/assignments/create/` -> `instructor_app:assignment_create` (GET/POST)
- `/instructor/assignments/<int:assignment_id>/edit/` -> `instructor_app:assignment_edit` (GET/POST)
- `/instructor/assignments/<int:assignment_id>/delete/` -> `instructor_app:assignment_delete` (POST)
- `/instructor/assignments/<int:assignment_id>/submissions/` -> `instructor_app:assignment_submissions_view` (Context: `assignment`, `submissions`)
- `/instructor/submissions/<int:submission_id>/review/` -> `instructor_app:assignment_submission_review` (GET/POST)
- `/instructor/progress/` -> `instructor_app:course_progress_list` (Context: `course_progress_data` with enrolled, started, completed, avg completion)
- `/instructor/courses/<int:course_id>/progress/` -> `instructor_app:course_learner_progress` (Context: `course`, `enrollments`, individual learner progress metrics)

### `learner_app` (Namespace: `learner`)

- `/` -> `learner:home` (Course discovery, featured categories, popular courses)
- `/courses/` -> `learner:course_catalog` (Filters: category, difficulty, rating, sort, search)
- `/courses/<slug:slug>/` -> `learner:course_detail` (Curriculum overview, instructor bio, reviews, related courses, wishlist, enroll button)
- `/courses/<slug:slug>/enroll/` -> `learner:course_enroll` (POST)
- `/courses/<slug:slug>/wishlist/` -> `learner:api_toggle_wishlist` (POST AJAX)
- `/wishlist/` -> `learner:wishlist` (GET: wishlisted courses)
- `/my-courses/` -> `learner:my_courses` (GET: learner active/completed enrollments with tabs: All, In Progress, Not Started, Completed)
- `/courses/<slug:course_slug>/continue/` -> `learner:course_continue` (GET: continues next incomplete lesson or resumes last accessed lesson)
- `/learn/<slug:course_slug>/lesson/<int:lesson_id>/` -> `learner:learning_player` (The primary interactive learning interface with real-time course progress metrics)
- `/learn/<slug:course_slug>/lesson/<int:lesson_id>/toggle/` -> `learner:lesson_toggle_complete` (POST: toggles lesson complete/incomplete and updates course progress percentage)
- `/api/lessons/<int:lesson_id>/complete/` -> `learner:api_lesson_complete` (POST AJAX: supports complete/incomplete actions and returns updated course progress)
- `/api/lessons/<int:lesson_id>/intro-challenge/` -> `learner:api_intro_challenge_submit` (POST AJAX: Phase 1 Learn by Trying)
- `/api/lessons/<int:lesson_id>/followup-challenge/` -> `learner:api_followup_challenge_submit` (POST AJAX: Phase 2 Learn by Trying)
- `/api/lessons/<int:lesson_id>/learn-by-trying-comparison/` -> `learner:api_learn_by_trying_comparison` (GET AJAX: side-by-side comparison)
- `/api/exercises/<int:exercise_id>/render/` -> `learner:api_render_exercise` (GET AJAX: safe sanitized exercise data)
- `/api/exercises/<int:exercise_id>/submit/` -> `learner:api_exercise_submit` (POST AJAX: code / choice / explain with full evaluation & adaptive recommendation)
- `/api/exercises/<int:exercise_id>/hint/` -> `learner:api_exercise_hint` (POST AJAX: progressive 5-level hints)
- `/api/exercises/<int:exercise_id>/recommendation/` -> `learner:api_adaptive_recommendation` (GET AJAX: multi-signal adaptive next activity)
- `/api/learner/performance/` -> `learner:api_learner_performance` (GET AJAX: learner diagnostic analytics)
- `/revision/` -> `learner:revision_center` (Daily due, overdue, micro-challenges)
- `/revision/session/` -> `learner:revision_session` (Interactive SM-2 flashcard & micro-quiz player)
- `/api/revision/<int:card_id>/review/` -> `learner:api_card_review` (POST AJAX: rating 1-5)
- `/goals/` -> `learner:goals` (Daily/weekly study targets, streak calendar)
- `/portfolio/<str:username>/` -> `learner:portfolio` (Public verifiable certificates, completed courses, achievements)
- `/certificate/verify/<str:certificate_code>/` -> `learner:certificate_verify` (Public certificate authenticator)
- `/discussions/<slug:course_slug>/` -> `learner:discussions` (Q&A community)
- `/quizzes/` -> `learner:learner_quiz_list` (Context: `quizzes`, `enrolled_courses`)
- `/quizzes/<int:quiz_id>/` -> `learner:learner_quiz_detail` (Context: `quiz`, `course`, `attempts`, `latest_attempt`, `can_attempt`)
- `/quizzes/<int:quiz_id>/take/` -> `learner:learner_quiz_take` (GET/POST: radio button form, immediate server-side score calculation)
- `/quizzes/<int:quiz_id>/results/<int:attempt_id>/` -> `learner:learner_quiz_result` (Context: `quiz`, `attempt`, `answers`)
- `/assignments/` -> `learner:learner_assignment_list` (Context: `assignments`, `enrolled_courses`)
- `/assignments/<int:assignment_id>/` -> `learner:learner_assignment_detail` (Context: `assignment`, `course`, `submission`)
- `/assignments/<int:assignment_id>/submit/` -> `learner:learner_assignment_submit` (POST: text + PDF/DOC/DOCX/TXT upload)
- `/assignments/<int:assignment_id>/result/` -> `learner:learner_assignment_result` (Context: `assignment`, `submission`, `course`)
- `/planner/` -> `learner:planner` (Context: `courses`, `task_types`, `priorities`, `today`, `today_plan`, `daily_goal`, `active_session_data`)
- `/planner/history/` -> `learner:planner_history` (Context: `history`)
- `/api/planner/daily/` -> `learner:api_planner_daily` (GET AJAX: daily plan with tasks, goal progress, active session)
- `/api/planner/weekly/` -> `learner:api_planner_weekly` (GET AJAX: 7-day schedule map)
- `/api/planner/tasks/create/` -> `learner:api_planner_task_create` (POST AJAX: create personal study task)
- `/api/planner/tasks/<int:task_id>/update/` -> `learner:api_planner_task_update` (POST AJAX: update task title, description, priority, due date)
- `/api/planner/tasks/<int:task_id>/toggle/` -> `learner:api_planner_task_toggle` (POST AJAX: toggle complete, awards XP, logs session)
- `/api/planner/tasks/<int:task_id>/delete/` -> `learner:api_planner_task_delete` (POST AJAX: delete task)
- `/api/planner/goals/get/` -> `learner:api_planner_goal_get` (GET AJAX: retrieve daily goal targets & progress)
- `/api/planner/goals/set/` -> `learner:api_planner_goal_set` (POST AJAX: set target study minutes & target lessons)
- `/api/planner/sessions/status/` -> `learner:api_planner_session_status` (GET AJAX: retrieve active session state & elapsed seconds)
- `/api/planner/sessions/start/` -> `learner:api_planner_session_start` (POST AJAX: start or resume session, prevents duplicate active sessions)
- `/api/planner/sessions/pause/` -> `learner:api_planner_session_pause` (POST AJAX: pause active session, freeze accumulated seconds)
- `/api/planner/sessions/resume/` -> `learner:api_planner_session_resume` (POST AJAX: resume paused session)
- `/api/planner/sessions/end/` -> `learner:api_planner_session_end` (POST AJAX: complete and log study session duration)

---

## 3. Interactive Learning Engine Contracts (Sprint 3)

### Safe Exercise Rendering: `GET /api/exercises/<exercise_id>/render/`

- **Security Guarantee**: Correct answers (`correct_answer`, `solution_code`, `complete_explanation`) and hidden test cases are stripped out.
- **Response**:

```json
{
  "id": 12,
  "title": "Reverse String",
  "activity_type": "CODE",
  "difficulty": "EASY",
  "instructions": "Implement string reversal.",
  "starter_code": "def reverse_string(s):\\n    pass",
  "options": [],
  "matching_pairs": [],
  "ordering_items": [],
  "test_cases": [{"input_data": "abc", "expected_output": "cba", "is_hidden": false}],
  "flawed_solution": "",
  "points": 20
}
```

### Exercise Submission: `POST /api/exercises/<exercise_id>/submit/`

- **Request Parameters** (`application/json` or `FormData`):
  - `code` (string): For programming or debugging activities.
  - `answer` (string): For MCQ, True/False, Short Answer, Fill-in-the-blanks, Prediction.
  - `hints_viewed` (integer, default 0): Number of hints requested.
  - `response_time` (integer, default 0): Seconds taken on this attempt.
  - `mistake_identified` (string, optional): For explanation exercises.
  - `problem_explanation` (string, optional): For explanation exercises.
  - `corrected_solution` (string, optional): For explanation exercises.
- **Response**:

```json
{
  "is_correct": true,
  "score": 20,
  "feedback": "All test cases passed successfully!",
  "test_case_results": [{"case_index": 1, "passed": true, "actual": "cba"}],
  "rubric_breakdown": null,
  "adaptive_recommendation": {
    "direction": "ADVANCE",
    "recommended_difficulty": "MEDIUM",
    "reason": "High accuracy demonstrated."
  },
  "attempt_number": 1,
  "complete_explanation": "..."
}
```

### Progressive Hint Progression: `POST /api/exercises/<exercise_id>/hint/`

- **Request**: `{"level": 1}` (where level is between 1 and 5)
- **Response**:

```json
{
  "level": 1,
  "title": "Hint 1: General Direction",
  "content": "Consider slicing or iterating backwards.",
  "is_final": false,
  "points_penalty": 2
}
```

### Adaptive Recommendation: `GET /api/exercises/<exercise_id>/recommendation/`

- **Response**:

```json
{
  "recommended_difficulty": "MEDIUM",
  "direction": "ADVANCE",
  "reason": "Strong performance across recent attempts.",
  "next_exercise": {"id": 15, "title": "Palindrome Checker", "difficulty": "MEDIUM"}
}
```

### Learn by Trying (Two-Phase)

1. **Phase 1: `POST /api/lessons/<lesson_id>/intro-challenge/`**
   - **Request**: `{"prediction": "My initial hypothesis..."}`
   - **Response**: `{"status": "recorded", "feedback": "...", "explanation_unlocked": true}`
2. **Phase 2: `POST /api/lessons/<lesson_id>/followup-challenge/`**
   - **Request**: `{"answer": "My refined answer..."}`
   - **Response**: `{"status": "recorded", "understanding_improved": true, "comparison_notes": "..."}`
3. **Comparison: `GET /api/lessons/<lesson_id>/learn-by-trying-comparison/`**
   - **Response**:

```json
{
  "has_attempt": true,
  "initial_prediction": "...",
  "initial_feedback": "...",
  "followup_answer": "...",
  "understanding_improved": true,
  "comparison_notes": "..."
}
```

---

## 4. Spaced Revision & Memory Engine Contracts (Sprint 4)

### Models

- `RevisionItem`: Universal revision unit derived from lessons, exercises, quizzes, or custom flashcards.
  - Fields: `course`, `module`, `lesson`, `exercise`, `flashcard`, `creator`, `origin_type`, `item_type`, `title`, `prompt`, `answer`, `options_json`, `code_snippet`, `explanation`, `difficulty`, `topic_tag`, `is_active`.
- `RevisionSchedule`: Personalized spaced repetition schedule per learner.
  - Fields: `learner`, `revision_item`, `state` (`NEW`, `LEARNING`, `REVIEW`, `MASTERED`), `repetitions`, `interval_days`, `ease_factor`, `successful_recalls`, `failed_recalls`, `previous_review_date`, `next_review_date`, `last_reviewed_at`, `last_response` (`AGAIN`, `HARD`, `GOOD`, `EASY`).
  - Constraint: Unique `(learner, revision_item)`.
- `RevisionSession`: Active study session tracking.
  - Fields: `learner`, `session_type` (`DAILY_REVIEW`, `MICRO_CHALLENGE`, `TOPIC_FOCUS`, `DECK_REVIEW`), `course`, `items_total`, `items_completed`, `correct_count`, `incorrect_count`, `started_at`, `completed_at`, `is_completed`, `summary_stats_json`.
- `RevisionAttempt`: Granular review attempt audit log.
  - Fields: `schedule`, `learner`, `revision_item`, `session`, `response_rating`, `quality_score`, `is_correct`, `response_time_seconds`, `provided_answer`, `scheduled_interval_before`, `scheduled_interval_after`, `ease_factor_before`, `ease_factor_after`, `reviewed_at`.
- `TopicMastery`: Statistical topic-level learning indicator.
  - Fields: `learner`, `course`, `topic_name`, `mastery_score` (0-100%), `confidence_score` (0-1.0), `total_attempts`, `successful_attempts`, `failed_attempts`, `recent_accuracy`, `last_reviewed_at`, `estimated_decay_date`, `status_level` (`NOVICE`, `DEVELOPING`, `PROFICIENT`, `ADVANCED`).
- `FlashcardDeck` & `Flashcard`: Instructor or learner-authored flashcard bundles.

### API Endpoints

#### 1. Start Revision Session: `POST /api/revision/session/start/`

- **Request Body**:

```json
{
  "session_type": "DAILY_REVIEW",
  "course_id": 1,
  "limit": 10
}
```

- **Response**:

```json
{
  "status": "success",
  "session_id": 42,
  "session_type": "DAILY_REVIEW",
  "items_total": 5,
  "first_item": {
    "schedule_id": 101,
    "item": {
      "id": 15,
      "title": "Concept: Two-Sum Time Complexity",
      "origin_type": "LESSON",
      "item_type": "SHORT_ANSWER",
      "prompt": "Why does a hash table yield O(n) runtime in Two-Sum?",
      "options": [],
      "code_snippet": "",
      "difficulty": "MEDIUM",
      "topic_tag": "Hash Tables"
    },
    "interval_days": 1,
    "repetitions": 1,
    "ease_factor": 2.50,
    "state": "REVIEW",
    "queue_position": 1,
    "total_in_session": 5
  }
}
```

#### 2. Get Next Item in Session: `GET /api/revision/session/<session_id>/next/`

- **Response**: Same payload structure as `first_item` or `null` if session is completed.

#### 3. Submit Session Recall: `POST /api/revision/session/<session_id>/review/`

- **Request Body**:

```json
{
  "schedule_id": 101,
  "rating": "GOOD",
  "response_time_seconds": 4,
  "provided_answer": "Because lookup takes O(1) time."
}
```

- **Response**:

```json
{
  "status": "success",
  "response_rating": "GOOD",
  "is_correct": true,
  "new_interval_days": 6,
  "new_ease_factor": 2.50,
  "new_state": "REVIEW",
  "next_review_date": "2026-06-16",
  "canonical_answer": "Looking up the complement in a hash map takes O(1) amortized time.",
  "canonical_explanation": "...",
  "is_session_completed": false,
  "next_item": { ... }
}
```

#### 4. Complete Session: `POST /api/revision/session/<session_id>/complete/`

- **Response**:

```json
{
  "status": "success",
  "session_id": 42,
  "is_completed": true,
  "stats": {
    "items_completed": 5,
    "items_total": 5,
    "correct_count": 4,
    "incorrect_count": 1,
    "accuracy_percentage": 80.0,
    "duration_seconds": 124
  }
}
```

#### 5. Intelligent Recommendations: `GET /api/revision/recommendations/`

- **Response**:

```json
{
  "status": "success",
  "recommendations": {
    "urgent_reviews": [{"schedule_id": 10, "title": "...", "days_overdue": 2}],
    "struggling_concepts": [{"schedule_id": 14, "title": "...", "failed_count": 4}],
    "forgotten_concepts": [{"schedule_id": 19, "title": "...", "last_reviewed": "..."}],
    "suggested_micro_session": {
      "title": "3-Minute Daily Flash Recall",
      "target_item_count": 3,
      "estimated_minutes": 3,
      "session_type": "MICRO_CHALLENGE"
    },
    "recommended_items_count": 4
  }
}
```

#### 6. Topic Mastery Indicators: `GET /api/revision/mastery/<course_id>/`

- **Response**:

```json
{
  "status": "success",
  "course_id": 1,
  "course_title": "Python Engineering",
  "topic_masteries": [
    {
      "topic_name": "Dynamic Programming",
      "mastery_score": 82.4,
      "confidence_score": 0.75,
      "status_level": "PROFICIENT",
      "total_attempts": 8,
      "recent_accuracy": 85.0,
      "estimated_decay_date": "2026-06-30"
    }
  ]
}
```

#### 7. Lesson Revision Trigger: `POST /api/lessons/<lesson_id>/generate-revision/`

- Automatically extracts structured revision items and schedules them for enrolled learner.

#### 8. Flashcard Decks

- `POST /api/revision/decks/create/`: Create custom deck (`title`, `description`, `course_id`, `is_public`).
- `POST /api/revision/decks/<deck_id>/cards/add/`: Add card (`front`, `back`, `code_snippet`, `hint`).

---

## 5. Motivation and Learning Habits Engine (Sprint 5)

### 5.1 Learning Progression & Points Ledger

- **Endpoint**: `GET /api/progress/summary/`
- **URL Name**: `learner:api_progression_summary`
- **Response Format**:

```json
{
  "level": 3,
  "xp": 350,
  "current_threshold": 283,
  "next_threshold": 520,
  "xp_needed": 170,
  "progress_percentage": 28.3,
  "reputational_points": 100,
  "total_study_hours": 4.5,
  "streak_days": 5
}
```

### 5.2 Learning Goals & Custom Milestones

- **Update Goal**: `POST /api/goals/update/` (`learner:api_goal_update`)
  - Request JSON / Form: `{ "target_daily_minutes": 45, "target_daily_lessons": 2, "target_daily_exercises": 3, "target_daily_revisions": 5, "goal_type": "HABIT_BUILDING" }`
  - Response: `{ "status": "success", "goal": { ... } }`
- **Goal Progress**: `GET /api/goals/progress/?date=YYYY-MM-DD` (`learner:api_goal_progress`)
  - Response:

```json
{
  "date": "2026-11-16",
  "actual_minutes": 45,
  "target_minutes": 30,
  "actual_lessons": 2,
  "target_lessons": 1,
  "actual_exercises": 3,
  "target_exercises": 2,
  "actual_revisions": 5,
  "target_revisions": 5,
  "progress_percentage": 100.0,
  "is_goal_met": true
}
```

- **Custom Milestones**:
  - `GET /api/milestones/` (`learner:api_milestones_list`)
  - `POST /api/milestones/create/` (`learner:api_milestone_create`)
    - Payload: `{ "title": "Solve 20 Coding Challenges", "target_metric": "EXERCISES_SOLVED", "target_value": 20, "deadline": "2026-12-01" }`

### 5.3 Daily & Weekly Study Planner

- **Daily Plan**: `GET /api/planner/daily/?date=YYYY-MM-DD` (`learner:api_planner_daily`)
- **Weekly Plan**: `GET /api/planner/weekly/?start_date=YYYY-MM-DD` (`learner:api_planner_weekly`)
- **Create Task**: `POST /api/planner/tasks/create/` (`learner:api_planner_task_create`)
  - Payload: `{ "title": "Master Two-Pointer Algorithm", "task_type": "EXERCISE", "scheduled_date": "2026-11-16", "priority": "HIGH", "estimated_minutes": 25 }`
- **Toggle Task Completion**: `POST /api/planner/tasks/<int:task_id>/toggle/` (`learner:api_planner_task_toggle`)
  - Automatically awards 15 XP upon completion and logs transaction.
- **Delete Task**: `POST /api/planner/tasks/<int:task_id>/delete/` (`learner:api_planner_task_delete`)
- **Log Study Session**: `POST /api/planner/sessions/log/` (`learner:api_planner_session_log`)
  - Payload: `{ "duration_minutes": 45, "notes": "Deep focus on quicksort complexity", "course_id": 1 }`
  - Automatically updates study time seconds, logs qualifying streak activity, and awards 25 XP.

### 5.4 Contextual Notifications & User Privacy

- **Notifications List**: `GET /api/notifications/` (`learner:api_notifications_list`)
- **Mark Single Read**: `POST /api/notifications/<int:notification_id>/read/` (`learner:api_notification_mark_read`)
- **Mark All Read**: `POST /api/notifications/read-all/` (`learner:api_notifications_mark_all_read`)
- **Update Preferences**: `POST /api/notifications/preferences/` (`learner:api_notification_preferences_update`)
  - Payload: `{ "notify_daily_goals": true, "notify_due_revisions": true, "notify_streak_saver": true, "notify_achievements": true, "notify_course_milestones": true }`
- **Trigger Reminders Generator**: `POST /api/notifications/generate-reminders/` (`learner:api_generate_reminders`)

### 5.5 Community Leaderboards (Privacy-First)

- **Weekly Points**: `GET /api/leaderboard/weekly-points/?limit=10` (`learner:api_leaderboard_weekly_points`)
- **Consistency**: `GET /api/leaderboard/consistency/?limit=10` (`learner:api_leaderboard_consistency`)
- **Course Badges**: `GET /api/leaderboard/achievements/?course_id=1&limit=10` (`learner:api_leaderboard_achievements`)
- **Toggle Privacy Participation**: `POST /api/leaderboard/toggle-opt-in/` (`learner:api_leaderboard_toggle_opt_in`)
  - Switches `LearnerProfile.opt_in_leaderboard`. When false, learner is excluded from public rankings.
  - Payloads only return sanitized public fields (`username`, `display_name`, `avatar_url`, `score`, `rank`).

---

## 6. Learning Analytics & Personalized Recommendations Engine (Sprint 6)

### 6.1 Learner Analytics

- **Endpoint**: `GET /api/analytics/personal/?days=30`
- **URL Name**: `learner:api_learner_analytics`
- **Template View**: `GET /analytics/?days=30` (`learner:learner_analytics`)
- **Query Params**: `days` (integer: 7, 30, 90; default 30), `format=json`
- **Response Format**:

```json
{
  "status": "success",
  "analytics": {
    "total_study_hours": 12.5,
    "recent_study_hours": 3.8,
    "courses_enrolled": 3,
    "courses_completed": 1,
    "active_courses": 2,
    "lessons_completed": 18,
    "recent_lessons_completed": 6,
    "practice_attempts": 42,
    "practice_accuracy_pct": 85.7,
    "average_assessment_score": 88.5,
    "revision_sessions_count": 25,
    "revision_retention_pct": 92.0,
    "current_streak_days": 6,
    "longest_streak_days": 14,
    "total_active_days": 18,
    "unlocked_achievements_count": 5,
    "weekly_activity": [
      {
        "date": "2026-11-10",
        "day_name": "Tue",
        "activities_count": 3,
        "points_earned": 65,
        "is_active": true
      }
    ],
    "monthly_activity": [
      {
        "week_label": "W1 (Oct 26)",
        "start_date": "2026-10-26",
        "end_date": "2026-11-01",
        "active_events": 12
      }
    ]
  }
}
```

### 6.2 Topic Performance Analytics

- **Endpoint**: `GET /api/analytics/topics/?course_id=1`
- **URL Name**: `learner:api_topic_performance`
- **Query Params**: `course_id` (optional, scoped to course if passed)
- **Response Format**:

```json
{
  "status": "success",
  "topics": {
    "total_topics_tracked": 6,
    "strong_topics": [
      {
        "topic_name": "Binary Search",
        "mastery_score": 92.0,
        "confidence_score": 0.85,
        "status_level": "ADVANCED",
        "total_attempts": 8,
        "recent_accuracy": 100.0
      }
    ],
    "weak_topics": [
      {
        "topic_name": "Dynamic Programming",
        "mastery_score": 35.0,
        "failed_attempts": 3,
        "recent_accuracy": 25.0
      }
    ],
    "revision_required": [],
    "frequently_incorrect": [],
    "improving_topics": [
      {
        "topic_name": "Recursion",
        "improvement_delta": 20.0
      }
    ],
    "insufficient_data": [
      {
        "topic_name": "Graph Traversal",
        "total_attempts": 1
      }
    ]
  }
}
```

### 6.3 Course Curriculum & Drop-Off Analytics

- **Endpoint**: `GET /api/analytics/courses/<int:course_id>/`
- **URL Name**: `learner:api_course_analytics`
- **Permissions**: Enrolled learner, authoring instructor, or platform admin
- **Response Format**:

```json
{
  "status": "success",
  "course_analytics": {
    "course_id": 1,
    "course_title": "Applied Python Backend Engineering",
    "total_enrollments": 120,
    "completed_enrollments": 45,
    "completion_rate_pct": 37.5,
    "total_lessons": 12,
    "module_analytics": [
      {
        "module_id": 1,
        "module_title": "Core Foundations",
        "completion_rate_pct": 78.5
      }
    ],
    "lesson_analytics": [
      {
        "lesson_id": 1,
        "lesson_title": "Setting Up",
        "completions_count": 115,
        "completion_rate_pct": 95.8,
        "drop_off_count": 5,
        "drop_off_rate_pct": 4.2
      }
    ],
    "drop_off_points": [
      {
        "lesson_id": 4,
        "lesson_title": "Metaclasses & Descriptors",
        "drop_off_rate_pct": 32.5
      }
    ],
    "practice_attempts_count": 340,
    "practice_accuracy_pct": 74.2,
    "average_exercise_score": 78.0
  }
}
```

### 6.4 Instructor Portfolio Diagnostics

- **Endpoint**: `GET /instructor/analytics/` (HTML) or `GET /instructor/analytics/?format=json`
- **URL Name**: `instructor_app:portfolio_analytics`
- **Course-Level Diagnostics**: `GET /instructor/courses/<int:course_id>/analytics/` (`instructor_app:course_analytics`)
- **Response Format**:

```json
{
  "status": "success",
  "analytics": {
    "total_courses": 3,
    "published_courses": 2,
    "total_students": 140,
    "total_enrollments": 185,
    "average_completion_rate_pct": 42.1,
    "average_rating": 4.92,
    "total_reviews": 38,
    "struggling_exercises": [
      {
        "exercise_id": 12,
        "exercise_title": "Implement LRU Cache",
        "failure_rate_pct": 68.2,
        "avg_hints": 3.4
      }
    ],
    "difficult_topics": [
      {
        "topic_name": "Concurrency Locks",
        "total_fails": 24,
        "avg_mastery": 38.5
      }
    ],
    "courses": [
      {
        "id": 1,
        "title": "Applied Python Backend Engineering",
        "total_enrollments": 120,
        "completion_rate_pct": 37.5,
        "average_rating": 4.95
      }
    ]
  }
}
```

### 6.5 Admin Platform-Level Reports

- **Endpoint**: `GET /admin-portal/reports/` (HTML) or `GET /admin-portal/reports/?format=json`
- **URL Name**: `admin_app:platform_reports`
- **Query Params**: `date_from=YYYY-MM-DD`, `date_to=YYYY-MM-DD`, `page=1`
- **Response Format**:

```json
{
  "status": "success",
  "reports": {
    "date_from": "2026-10-17",
    "date_to": "2026-11-16",
    "total_users": 150,
    "total_learners": 135,
    "total_instructors": 12,
    "active_users": 148,
    "new_registrations_in_period": 28,
    "total_courses": 8,
    "published_courses": 6,
    "pending_review_courses": 1,
    "total_enrollments": 240,
    "period_enrollments": 42,
    "total_completions": 58,
    "platform_completion_rate_pct": 24.2,
    "popular_courses": [
      {
        "course_id": 1,
        "title": "Applied Python Backend Engineering",
        "instructor": "Alex Rivera",
        "enrollments": 120,
        "rating": 4.95
      }
    ],
    "engagement": {
      "lessons_completed": 165,
      "exercises_attempted": 420,
      "revisions_completed": 210
    },
    "detailed_records": {
      "records": [
        {
          "learner_username": "student_sam",
          "learner_email": "sam@smartstudy.edu",
          "course_title": "Applied Python Backend Engineering",
          "enrolled_at": "2026-11-12 10:30",
          "is_completed": false,
          "progress_pct": 65.0
        }
      ],
      "page": 1,
      "total_pages": 3,
      "total_count": 42,
      "has_next": true,
      "has_previous": false
    }
  }
}
```

### 6.6 Personalized Recommendations Engine

- **Endpoint**: `GET /api/recommendations/personalized/?limit=5`
- **URL Name**: `learner:api_personalized_recommendations`
- **Response Format**:

```json
{
  "status": "success",
  "recommendations": {
    "next_lessons": [
      {
        "lesson_id": 2,
        "lesson_title": "Lesson 2: Advanced Data Structures",
        "course_id": 1,
        "course_title": "Applied Python Backend Engineering",
        "module_title": "Module 1",
        "reason": "Continue 'Applied Python Backend Engineering' because you finished 1 lessons in Module 1.",
        "action_url": "/learn/applied-python-backend-engineering/lesson/2/"
      }
    ],
    "weak_topic_exercises": [
      {
        "exercise_id": 4,
        "exercise_title": "Optimize Matrix Multiplication",
        "topic_name": "Dynamic Programming",
        "difficulty": "MEDIUM",
        "current_mastery_score": 35.0,
        "failed_attempts_count": 3,
        "reason": "Practice 'Dynamic Programming' because your recent attempts show difficulty (Mastery: 35.0%).",
        "action_url": "/api/exercises/4/render/"
      }
    ],
    "revision_activities": [
      {
        "schedule_id": 12,
        "title": "Binary Tree Traversals",
        "topic": "Trees",
        "days_overdue": 1,
        "reason": "Revise 'Trees' because this spaced revision item is 1 day(s) overdue.",
        "action_url": "/revision/session/"
      }
    ],
    "recommended_courses": [
      {
        "course_id": 3,
        "title": "Distributed Systems & Concurrency",
        "category": "Computer Science & Algorithms",
        "difficulty": "ADVANCED",
        "instructor": "Alex Rivera",
        "rating": 4.98,
        "enrollments": 85,
        "reason": "Recommended based on your declared interest in 'Computer Science & Algorithms'.",
        "action_url": "/courses/distributed-systems-concurrency/"
      }
    ],
    "priority_action_stream": [
      {
        "type": "REVISION",
        "priority": "HIGH",
        "title": "Binary Tree Traversals",
        "reason": "Revise 'Trees' because this spaced revision item is 1 day(s) overdue.",
        "action_url": "/revision/session/"
      }
    ]
  }
}
```

---

## 7. Community, Peer Learning, Certificates and Portfolio (Sprint 7)

### 7.1 Course Discussion System

- **List & Filter Discussions**: `GET /courses/<slug:course_slug>/discussions/?lesson=2&q=query&status=unanswered`
  - URL Name: `learner:course_discussions`
  - Query Params: `q` (search keywords in title/content), `lesson` / `lesson_id` (filter by lesson), `status` (`all`, `unanswered`, `solved`, `answered`), `page` (pagination)
  - Context: `course`, `discussions` (Page), `page_obj`, `query_string`, `total_count`, `unanswered_count`, `solved_count`, `selected_lesson`, `status_filter`, `q`
- **Create Discussion Question**: `POST /courses/<slug:course_slug>/discussions/`
  - URL Name: `learner:course_discussions`
  - Fields: `title`, `content`, `lesson_id` (optional; validated to belong to course)
  - Actions: Saves question, dispatches in-app `Notification` to course instructor, redirects to discussion detail.
- **Discussion Detail & Threaded Replies**: `GET /courses/<slug:course_slug>/discussions/<int:discussion_id>/`
  - URL Name: `learner:discussion_detail`
  - Context: `course`, `discussion`, `can_edit`, `can_delete`
- **Post Reply**: `POST /courses/<slug:course_slug>/discussions/<int:discussion_id>/`
  - URL Name: `learner:discussion_detail`
  - Fields: `content`
  - Actions: Creates `DiscussionReply`, marks `is_instructor_answer=True` if instructor, dispatches in-app `Notification` to question author.
- **Edit / Delete Question**:
  - Edit: `POST /api/discussions/<int:discussion_id>/edit/` (`learner:api_discussion_edit`) - requires author or admin permission.
  - Delete: `POST /api/discussions/<int:discussion_id>/delete/` (`learner:api_discussion_delete`) - requires author or admin permission.
- **Edit / Delete Reply**:
  - Edit: `POST /api/discussions/replies/<int:reply_id>/edit/` (`learner:api_discussion_reply_edit`) - requires author or admin permission.
  - Delete: `POST /api/discussions/replies/<int:reply_id>/delete/` (`learner:api_discussion_reply_delete`) - requires author, course instructor, or admin permission.
- **Vote on Discussion Question**: `POST /api/discussions/<int:discussion_id>/vote/`
  - URL Name: `learner:api_discussion_vote`
  - Response: `{ "status": "success", "voted": true, "upvotes": 5 }`
- **Vote on Reply**: `POST /api/discussions/replies/<int:reply_id>/vote/`
  - URL Name: `learner:api_discussion_reply_vote`
  - Response: `{ "status": "success", "voted": true, "upvotes": 3 }`
- **Mark Accepted Answer**: `POST /api/discussions/replies/<int:reply_id>/accept/`
  - URL Name: `learner:api_discussion_accept_answer`
  - Permission: Discussion author, course instructor, or platform admin.
  - Guarantees single accepted answer per discussion (unmarks previous accepted answer if another reply is accepted).
  - Automatically awards +25 XP to reply author and marks discussion solved (`is_solved=True`).
- **Instructor Studio Q&A**:
  - List: `GET /instructor/discussions/` (`instructor_app:discussion_list`) and `GET /instructor/courses/<int:course_id>/discussions/` (`instructor_app:course_discussion_list`).
  - Studio Reply: `POST /instructor/discussions/<int:discussion_id>/reply/` (`instructor_app:discussion_reply_create`).
  - Studio Delete: `POST /instructor/discussions/<int:discussion_id>/delete/` (`instructor_app:discussion_delete`).
- **Admin Moderation & Audit**:
  - Platform Overview: `GET /admin/discussions/` (`admin_app:discussion_list`).
  - Delete Question: `POST /admin/discussions/<int:discussion_id>/delete/` (`admin_app:discussion_delete`) with `AuditLog`.
  - Delete Reply: `POST /admin/discussions/replies/<int:reply_id>/delete/` (`admin_app:discussion_reply_delete`) with `AuditLog`.

### 7.2 Peer Learning & Study Groups

- **Study Group List**: `GET /courses/<slug:course_slug>/study-groups/` (`learner:study_group_list`)
- **Study Group Detail & Real-Time Messages**: `GET /courses/<slug:course_slug>/study-groups/<int:group_id>/` (`learner:study_group_detail`)
  - Actions: Join group, Leave group, Post message.
  - Max member limit enforcement (`max_members`).
- **Peer Review Assignment Detail**: `GET /api/peer-review/assignments/<int:assignment_id>/`
  - URL Name: `learner:api_peer_review_assignment_detail`
  - Returns rubric criteria, submission status, and assigned review workload.
- **Submit Work for Peer Review**: `POST /api/peer-review/assignments/<int:assignment_id>/submit/`
  - URL Name: `learner:api_peer_review_submit`
  - Request JSON: `{ "content": "Detailed solution proof...", "attachment_url": "https://..." }`
  - Automatically matches and assigns eligible enrolled peers (excluding author).
- **Evaluate Peer Submission**: `POST /api/peer-review/submissions/<int:submission_id>/evaluate/`
  - URL Name: `learner:api_peer_review_evaluate`
  - Request JSON: `{ "score": 90, "feedback": "Great breakdown of recurrence trees.", "rubric_scores": { "rigor": 30, "clarity": 30, "correctness": 30 } }`
  - Strictly prevents learners from evaluating their own work.
  - Awards +20 XP to reviewer upon completion and notifies author.

### 7.3 Learner Profiles & Learning Portfolio

- **Public/Private Portfolio**: `GET /portfolio/<str:username>/`
  - URL Name: `learner:portfolio`
  - Context: `portfolio_user`, `profile`, `streak`, `certificates`, `completed_courses`, `achievements`, `projects`, `skills_list`, `is_owner`
  - Privacy enforcement: Raises 404 for unauthenticated/other users if `is_portfolio_public` is false.
- **Granular Privacy Controls**: `POST /api/profile/privacy/`
  - URL Name: `learner:api_learner_profile_privacy`
  - Request JSON:

```json
{
  "is_portfolio_public": true,
  "show_certificates_public": true,
  "show_projects_public": true,
  "show_skills_public": true,
  "show_achievements_public": true,
  "skills": "Python, Django, PostgreSQL, Algorithms, Redis"
}
```

- **Portfolio Projects CRUD**:
  - `GET /api/portfolio/projects/` (`learner:api_learner_projects`)
  - `POST /api/portfolio/projects/`
    - Request JSON: `{ "title": "Distributed KV Store", "description": "Raft consensus implementation in Python", "skills_demonstrated": "Python, Concurrency", "project_url": "https://...", "github_url": "https://..." }`
- **Admin Profile Detail & Moderation**: `GET|POST /admin-portal/users/<int:user_id>/profile/`
  - URL Name: `admin_app:user_profile_detail`
  - Actions: `set_private`, `set_public`, `clear_bio` with audit logging in `AuditLog`.

### 7.4 Certificate Issuance & Secure Verification

- **Learner Certificates Dashboard**: `GET /certificates/`
  - URL Name: `learner:certificates`
  - Displays earned certificates with course titles, certificate IDs, completion dates, valid/revoked badges, View link, and PDF download button.
- **Issue Certificate**: `POST /api/courses/<int:course_id>/certificate/issue/`
  - URL Name: `learner:api_certificate_issue`
  - Strictly verifies that course completion requirements are satisfied (100% published lessons completed).
  - Idempotent: returns existing certificate without duplicate issuance.
- **Download Certificate PDF**: `GET /certificates/<str:certificate_code>/download/`
  - URL Name: `learner:certificate_download_pdf`
  - Streams high-resolution landscape A4 PDF generated with ReportLab. Enforces ownership authorization (owner, course instructor, or platform admin).
- **Public Certificate Verification**: `GET /certificates/verify/` & `GET /certificates/verify/<str:certificate_code>/`
  - URL Name: `learner:certificate_verify_search`, `learner:certificate_verify`
  - Publicly validates certificate authenticity by code. Displays learner full name, course title, instructor, issue date, grade, and verified seal without exposing sensitive personal data.
  - Automatically flags revoked certificates with explanation and visual warning.
- **Instructor Course Certificates**: `GET /instructor/certificates/` & `GET /instructor/courses/<int:course_id>/certificates/`
  - URL Name: `instructor_app:certificate_list`, `instructor_app:course_certificate_list`
  - Allows instructors to monitor completions and issued certificates for their authored courses. Enforces strict cross-instructor isolation.
- **Admin Platform Certificates**: `GET /admin-portal/certificates/`
  - URL Name: `admin_app:certificate_list`
  - Searchable list by learner name, email, course title, or certificate ID. Filters by status (All, Valid, Revoked).
- **Admin Certificate Revocation**: `POST /admin-portal/certificates/<str:certificate_code>/revoke/`
  - URL Name: `admin_app:certificate_revoke`
  - Allows platform administrators to revoke invalid certificates with a required reason, recording an audit trail in `AuditLog` without hard deletion.

### 7.5 Content & User Moderation Queue

- **Submit Report**: `POST /api/reports/submit/`
  - URL Name: `learner:api_report_content`
  - Request JSON: `{ "content_type_name": "Discussion", "content_id": 42, "reason": "Spam or offensive language" }`
- **Admin Moderation List**: `GET /admin-portal/moderation/?status=PENDING`
  - URL Name: `admin_app:moderation_list`
- **Resolve Report**: `POST /admin-portal/moderation/<int:report_id>/review/`
  - URL Name: `admin_app:resolve_moderation_report`
  - Actions: `RESOLVE` (action taken) or `DISMISS` (no violation).

### 7.6 Personal Learning Notes Contracts

- **My Notes Dashboard**: `GET /notes/`
  - URL Name: `learner:my_notes`
  - Query Params: `q` (search keywords in title or content), `course` (filter by course ID or slug), `sort` (`recent`, `oldest`, `title`).
  - Context: `notes`, `enrolled_courses`, `selected_course`, `search_query`, `sort_by`, `total_notes_count`.
- **Note Detail View & API**: `GET /notes/<int:note_id>/`
  - URL Name: `learner:note_detail`
  - Security: Gated to authenticated note owner (`learner=request.user`); raises `Http404` for all other users.
  - Returns HTML template or JSON if requested via AJAX (`{ "status": "success", "note": { "id": 1, "title": "...", "content": "...", "course_id": 2, "course_title": "...", "lesson_id": 3, "lesson_title": "...", "created_at": "...", "updated_at": "..." } }`).
- **Create Personal Note**: `POST /notes/create/`
  - URL Name: `learner:note_create`
  - Form/JSON payload: `{ "course": 2, "lesson": 3, "title": "Key takeaway", "content": "..." }`
  - Validation: Requires active enrollment in course; validates that lesson belongs to the course.
- **Edit Personal Note**: `GET|POST /notes/<int:note_id>/edit/`
  - URL Name: `learner:note_edit`
  - Security: Gated to authenticated note owner (`learner=request.user`).
  - Form/JSON payload: `{ "title": "Updated title", "content": "Updated content..." }`
- **Delete Personal Note**: `POST /notes/<int:note_id>/delete/`
  - URL Name: `learner:note_delete`
  - Security: Gated to authenticated note owner (`learner=request.user`).
- **Convert Note to Flashcard**: `POST /notes/<int:note_id>/to-flashcard/`
  - URL Name: `learner:note_to_flashcard`
  - Form/JSON payload: `{ "front": "Question", "back": "Answer" }`
  - Integrates with the existing `Flashcard` model.
- **Lesson Player Notes API**: `GET|POST /api/lessons/<int:lesson_id>/notes/`
  - URL Name: `learner:api_lesson_notes`
  - GET: Returns JSON array of notes created by `request.user` for `lesson_id`.
  - POST: Quickly creates a note for the active lesson without leaving the player.

---

## FRONTEND → BACKEND REQUESTS (added by the frontend developer)

Templates only use URL names that exist in the three `urls.py` files today. Where this contract lists a URL/context variable that is not implemented, the frontend does **not** render a link to it. The items below are what is needed to unlock more UI. Priority order.

### P0 — bugs that crash existing pages (please fix first)

1. **`learner_app/views.py` uses `user=` on models whose field is `learner`.** `LearningStreak.learner` and `StudyGoal.learner` are the real fields, but:
   - `user_register`: `LearningStreak.objects.create(user=user)` and `StudyGoal.objects.create(user=user)` → registration raises an error.
   - `study_goals_view`: `LearningStreak.objects.get_or_create(user=request.user)` → My Progress page errors.
   - `learner_portfolio`: `LearningStreak.objects.get_or_create(user=target_user)` → portfolio page errors.
   Fix: change `user=` to `learner=` in those four calls.
2. **`learning_player`: `past_attempts`** dict comprehension iterates newest→oldest, so the *oldest* attempt wins. Iterate `reversed(...)` or use `.order_by('created_at')`.
3. **`api_lesson_complete` / `api_exercise_*` do not verify enrollment** (any logged-in user can complete any lesson id). Add an `Enrollment` check.
4. **`user_register` trusts `role` from POST** (a user can self-register as INSTRUCTOR and skip approval). The frontend no longer sends `role`; the backend should ignore it and force LEARNER.

### P1 — needed for requested features

| Feature | Needed |
| --- | --- |
| MCQ options | `exercise_create` must save `options_json` (JSON array of strings). The player already renders radio options from `options_json`. |
| Matching / Ordering activities | Evaluation branch in `api_exercise_submit` (currently falls through as incorrect). The player shows an "not available yet" notice for these types and the exercise form does not offer them. |
| Drag-and-drop ordering | Endpoint to persist module/lesson `order` (e.g. `POST /instructor/courses/<id>/reorder/` with ordered ids). |
| Edit/delete | `module_edit/delete`, `lesson_edit/delete`, `exercise_edit/delete` views. Currently the studio can only create. |
| Lesson uploads | `lesson_create` ignores `video_file`, `estimated_duration_minutes` and `LessonResource` uploads. |
| Notes & bookmarks | Endpoints for `Bookmark` (and a notes model). Player UI intentionally omitted until they exist. |
| Course reviews | POST endpoint (enrolled learners, once per course). Detail page shows reviews read-only. |
| Discussions | Views for `Discussion`/`DiscussionReply` (instructor + learner). |
| Pagination | `course_catalog`, admin `user_list`/`course_list`/`audit_logs`: use `Paginator` and pass `page_obj`. Tables currently paginate client-side. |
| Learner profile | Edit view (name, bio, avatar) and a toggle for `LearnerProfile.is_portfolio_public` (the portfolio template already enforces privacy). |
| Study groups / leaderboards | Models + views; not built. |
| Instructor pages | Learner submissions, assignment manager, quiz builder, instructor profile, analytics. Basic per-course analytics is already shown from read-only template tags. |
| Notifications | `Notification` model exists but nothing creates or lists them. |
| Moderation | `ContentModerationReport` has no views. |
| Category management | Edit / activate-deactivate. |

### Notes

- `revision_center` seeds cards on a GET request; consider moving to enrollment time.
- `user_logout` accepts GET (CSRF-able logout). The frontend links to it; switching to POST would need a form in the header menu — tell the frontend developer.
- Context variables the frontend relies on (verified against code): see each view in `learner_app/views.py`, `instructor_app/views.py`, `admin_app/views.py`. Extra data is read through `ss_tags`.

---

## FRONTEND → BACKEND REQUESTS (Sprints 2–8, 2026-11-15)

Endpoints added by the frontend in `learner_app/page_views.py` (JSON, login required, POST, CSRF): `api_flashcard_update` `POST /api/flashcards/<card_id>/update/` {front, back, code_snippet, hint}; `api_flashcard_delete` `POST /api/flashcards/<card_id>/delete/`; `api_flashcard_deck_delete` `POST /api/revision/decks/<deck_id>/delete/`. Permission: deck creator or admin. Errors: 400 missing fields, 403 permission, 404 not found.

Requested from the backend (**STATUS: FULLY IMPLEMENTED & VERIFIED**):

| Need | Suggested endpoint | Notes |
| --- | --- | --- |
| Take module assessments / submit assignments (learner) | `GET/POST /courses/<slug>/assessments/<id>/` | `module_assessment_edit` exists for instructors only |
| Edit / delete own discussion post or reply | `POST /api/discussions/<id>/edit or delete/`, `/api/discussions/replies/<id>/edit or delete/` | author or admin |
| Remove reported content | extend `resolve_moderation_report_view` with `action=REMOVE` | delete/hide target by `content_type_name` + `content_id` |
| Instructor creates peer-review assignments | `instructor_app` form for `PeerReviewAssignment` | rubric_criteria as list of {name, max_points, description} |
| Planner task completion double-counting | fix `api_planner_task_toggle` | create the `StudySession` only the first time |
| Correct peer-review notification URLs | `NotificationService` | `/peer-review/` is the only page that exists |
| `api_certificate_issue`, `user_logout` | make POST-only | currently GET changes state |
| `StudySession.__str__` | remove the second `__str__` returning `self.title` | breaks admin/str() |

Contract notes: `api_notifications_list` returns `{status, notifications:[{id, category, title, message, action_url, is_read, created_at}]}` (no unread count — the bell requests `?unread=1`). `api_exercise_submit` returns `is_correct, score, feedback, stdout, stderr, test_case_results, rubric_breakdown, attempt_number, complete_explanation, adaptive_recommendation`; the player renders all of them defensively.

---

## 💳 RAZORPAY PAYMENTS — BACKEND CONTRACT (status: **implemented & production-ready**)

**State:** Fully integrated in Phase 29. `Course` has `access_type` (`FREE`/`PAID`/`INVITE_ONLY`), `is_free`, and `price` (INR). `Enrollment` has `payment_status` (`FREE`, `PAID`, `PENDING`). `Payment` model tracks Razorpay orders, signatures, receipts, and statuses.

> **P0 SECURITY RESOLVED:** Direct POST to `/courses/<slug>/enroll/` for paid courses (`access_type == PAID` and `price > 0`) is strictly blocked and safely redirects to `/courses/<slug>/checkout/`. Enrollment is only granted after server-side HMAC-SHA256 signature verification or for genuinely free courses.

The frontend is written against the contract below. Every payment template reverses URLs with `{% url '…' as var %}`, so **nothing breaks while these routes are missing** — the Buy button simply shows "Payments are not enabled yet". Antigravity: if you choose different names/shapes, tell the frontend developer (or edit this section) and the templates/JS are small to adapt.

### Settings (never sent to the browser except the public key)

`RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` (optional) read from environment variables / `.env`. `RAZORPAY_TEST_MODE = KEY_ID.startswith('rzp_test_')`. Use the official `razorpay` Python package (add to `requirements.txt`).

### Suggested model `learner_app.Payment`

`learner` FK, `course` FK, `razorpay_order_id` (unique), `razorpay_payment_id` (blank), `razorpay_signature` (blank), `amount_paise` (int; server-calculated from `course.price`), `currency` (`INR`), `status` (`CREATED`, `PENDING`, `PAID`, `FAILED`, `CANCELLED`, `REFUNDED`), `receipt_number` (unique, e.g. `SS-000123`, set when PAID), `failure_reason`, `created_at`, `paid_at`. Property `amount` → rupees as `Decimal` (`amount_paise / 100`). Templates use: `payment.razorpay_order_id`, `razorpay_payment_id`, `receipt_number`, `amount`, `currency`, `status`, `get_status_display`, `failure_reason`, `created_at`, `paid_at`, `course`, `learner`.

### Learner endpoints (namespace `learner`, all login-required)

| Name | Method + URL | Contract |
| --- | --- | --- |
| `checkout` | `GET /courses/<slug>/checkout/` | Page. Redirects: not logged in → login `?next=`; course FREE → `course_enroll`; already enrolled → player/course. Context: `course`, `currency` (`INR`), `amount` (Decimal from DB), `test_mode` (bool), `razorpay_ready` (bool: keys configured). |
| `api_payment_create_order` | `POST /api/payments/create-order/` JSON `{"course_slug": "…"}` | **Server decides the amount.** Idempotent: if the learner already has a `CREATED` order for this course (< 30 min old) return it instead of creating another. Success `200`: `{"status":"success","payment_id":12,"order_id":"order_Abc","key_id":"rzp_test_…","amount":49900,"currency":"INR","course_name":"…","description":"…","prefill":{"name":"…","email":"…","contact":""},"test_mode":true}`. Errors `{"status":"error","code":"…","message":"…"}`: `401` not logged in, `403` not a learner, `404` unknown course, `409 already_enrolled`, `400 course_not_paid`, `503 payments_not_configured`. |
| `api_payment_verify` | `POST /api/payments/verify/` JSON `{"razorpay_order_id","razorpay_payment_id","razorpay_signature"}` | Verify HMAC-SHA256 server-side (`razorpay.utility.verify_payment_signature`), ensure the order belongs to the logged-in learner, mark `PAID`, create/activate the `Enrollment` (set `payment_status`), notify. Idempotent. Success `{"status":"success","payment":{…},"redirect_url":"/payments/result/order_Abc/"}`. Invalid signature `400 {"status":"error","code":"invalid_signature"}` (do **not** enroll). |
| `api_payment_cancel` | `POST /api/payments/<order_id>/cancel/` | Checkout dismissed by the user. Mark `CANCELLED` only if still `CREATED`; never downgrade `PAID`. Returns `{"status":"success","payment":{…}}`. |
| `api_payment_failed` | `POST /api/payments/<order_id>/failed/` JSON `{"code","description","reason"}` | From Checkout's `payment.failed` event. Mark `FAILED` (unless already `PAID`), store `failure_reason`. |
| `api_payment_status` | `GET /api/payments/<order_id>/status/` | Owner only. May reconcile with Razorpay's API when `CREATED`/`PENDING`. Returns `{"status":"success","payment":{"order_id","payment_id","status","status_display","amount","currency","receipt_number","paid_at","failure_reason","course_title","course_slug"}}`. |
| `payment_result` | `GET /payments/result/<order_id>/` | Page. Context: `payment`. Renders paid/failed/cancelled/pending; pending state polls `api_payment_status`. |
| `my_payments` | `GET /payments/?q=&status=&page=` | Page. Context: `payments` (Page of this learner's `Payment`, newest first, `select_related('course')`), `page_obj`, `query_string`, `selected_status`, `search_query`, `status_choices`, `total_paid` (Decimal). |
| `payment_receipt` | `GET /payments/<order_id>/receipt/` | Page, owner (or admin) only, only for `PAID` payments. Context: `payment`. |
| *(optional)* `razorpay_webhook` | `POST /api/payments/webhook/` | CSRF-exempt, verifies `X-Razorpay-Signature`; handles `payment.captured`, `payment.failed`, `refund.processed`. Strongly recommended so a closed browser tab can't lose a payment. |

### Admin (namespace `admin_app`)

`payment_list` — `GET /admin-portal/payments/?q=&status=&page=`. Context: `payments` (Page), `page_obj`, `query_string`, `search_query`, `selected_status`, `status_choices`, `stats` = `{"total_revenue": Decimal, "paid": int, "failed": int, "pending": int, "cancelled": int}`. Rows need `learner`, `course` (`select_related`).

### Instructor (namespace `instructor_app`)

`course_sales` — `GET /instructor/sales/`. Context: `totals` = `{"revenue": Decimal, "paid_enrollments": int}`, `course_sales` = list of `{"course", "paid_enrollments", "revenue"}` for the instructor's PAID courses only, `recent_payments` (≤ 20 `PAID` payments for the instructor's courses; the template shows learner username only). No payouts/bank details.

### Checks the frontend cannot do for you

Amount always from `Course.price` at order time; `PAID` only after signature verification (or verified webhook); duplicate `razorpay_payment_id` rejected; `enroll_course` blocked for PAID courses (see P0); refund state shown but not initiated from the UI.

---

## 8. Course Preview and Publishing System Contracts

### 8.1 Instructor Course Preview & Publishing Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `instructor_app:course_preview` | `GET /instructor/courses/<course_id>/preview/` | Redirects course owner to `learner:course_detail` in preview mode without creating any enrollment or payment. Non-owners receive 404. |
| `instructor_app:course_publish` | `POST /instructor/courses/<course_id>/publish/` | Validates all 7 criteria via `CurriculumService.get_publishing_checklist`. If valid, flips status to `PUBLISHED`, sets `published_at`, creates `CourseReviewHistory`, and writes `AuditLog`. If invalid, redirects with error messages. |
| `instructor_app:course_unpublish` | `POST /instructor/courses/<course_id>/unpublish/` | Flips status to `DRAFT`, removes course from marketplace discovery. Strictly preserves all existing enrollments, payments, and progress. Writes `CourseReviewHistory` and `AuditLog`. |

### 8.2 Learner-Facing Preview Contracts

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_detail` | `GET /courses/<slug>/` | When course is not published, only accessible to course owner or admin (`is_preview=True`). Disables enrollment/checkout, renders preview alert banner, allows syllabus lesson preview. Unauthorized visitors receive 404. |
| `learner:learning_player` | `GET /courses/<slug>/lessons/<lesson_id>/` | When accessed in preview mode (`is_preview=True`), displays lesson content without requiring enrollment or creating `LessonProgress`. Non-owners receive 404. |

---

## 9. Course Performance Report Contracts

### 9.1 Instructor Course Performance Report Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `instructor_app:course_performance_report` | `GET /instructor/reports/?course_id=&range=` | HTML page or JSON (`format=json` or `X-Requested-With: XMLHttpRequest`). Displays performance overview, enrollment trends, completion states, quiz/assignment stats, and approved reviews for the first or requested course owned by instructor. Non-owners receive 404. |
| `instructor_app:course_performance_report_detail` | `GET /instructor/courses/<course_id>/reports/?range=` | Dedicated per-course performance report. Scopes all metrics to the specified course owned by the authenticated instructor. `range` can be `all`, `current_month`, `3_months`, or `6_months`. Unauthorized access returns 404. |

### 9.2 Admin Course Performance Report Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:admin_course_performance_report` | `GET /admin-portal/reports/course/?course_id=&range=` | Administrative inspection page or JSON. Allows platform administrators to inspect detailed metrics for any course on the platform. |
| `admin_app:admin_course_performance_report_detail` | `GET /admin-portal/reports/course/<course_id>/?range=` | Direct inspection endpoint for an individual course by ID with date range filtering. Restricted to platform administrators. |

---

## 10. Course Resource Library and Download Manager Contracts

### 10.1 Instructor Resource Management Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `instructor_app:course_resource_list` | `GET /instructor/courses/<course_id>/resources/?q=&type=&module=` | HTML workspace displaying all learning resources for the course, summary KPI cards, search and format filters, and upload modal. Restricted to course instructor or admin. |
| `instructor_app:course_resource_upload` | `POST /instructor/courses/<course_id>/resources/upload/` | Multipart form endpoint to upload a new resource with `title`, `description`, `resource_file`, and optional `module_id` / `lesson_id`. Enforces 50 MB limit and extension whitelist. |
| `instructor_app:course_resource_edit` | `GET, POST /instructor/resources/<resource_id>/edit/` | Form view to update resource title, description, hierarchical scope (course, module, lesson), or safely replace the uploaded physical file. Unauthorized instructors receive 404. |
| `instructor_app:lesson_resource_delete` | `POST /instructor/resources/<resource_id>/delete/` | Deletes the specified resource and cleans up the stored physical file on disk. Restricted to course instructor or platform admin. |
| `instructor_app:download_lesson_resource` | `GET /instructor/resources/<resource_id>/download/` | Secure instructor download endpoint streaming the file as attachment. Increments download counter. |
| `instructor_app:preview_lesson_resource` | `GET /instructor/resources/<resource_id>/preview/` | Browser preview endpoint streaming previewable files inline. Falls back to download for unsupported formats. |

### 10.2 Learner Course Resource Library Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_resources` | `GET /courses/<slug>/resources/?q=&type=&view=` | Dedicated Course Resource Library page for enrolled learners. Supports keyword search (`q`), file type filter (`type`), and hierarchical or flat layout view (`view=grouped` or `flat`). Unenrolled learners receive 404. |
| `learner:resource_download` | `GET /resources/<resource_id>/download/` | Secure learner download endpoint. Validates active enrollment in the parent course. Increments download counter and streams file as attachment with sanitized original filename. |
| `learner:resource_preview` | `GET /resources/<resource_id>/preview/` | Browser-native inline preview endpoint for supported formats (PDF, PNG, JPG, WEBP, SVG, TXT, MD, CSV). Validates enrollment; falls back to download for non-browser formats. |

---

## 11. Course Prerequisites and Learning Requirements Contracts

### 11.1 Instructor Course Requirements Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `instructor_app:course_requirements` | `GET, POST /instructor/courses/<course_id>/requirements/` | Studio requirements management page for viewing, adding, editing, and saving prerequisites, learning outcomes, and target audience descriptions. Unauthorized instructors receive 404. |
| `instructor_app:api_course_requirement_action` | `POST /instructor/courses/<course_id>/requirements/items/` | AJAX / Quick-action JSON endpoint to add, edit, or delete individual prerequisite, outcome, or audience entries without a full page reload. |

### 11.2 Learner Course Expectations Schema

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_detail` | `GET /courses/<slug>/` | Course overview page rendering separate sections for What You Will Learn (`outcomes`), Prerequisites (`prerequisites`), and Who This Course Is For (`target_audience`). If no prerequisites are required, displays a beginner-friendly alert. |

---

## 12. Course Categories and Subcategories Management Contracts

### 12.1 Administrative Taxonomy Management Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:categories` | `GET, POST /admin/categories/` | Lists all categories and nested subcategories with course counts and KPI summary metrics. Handles new category creation on POST with name, icon, and description. |
| `admin_app:category_edit` | `GET, POST /admin/categories/<category_id>/edit/` | Form interface to modify category name, icon, description, and marketplace visibility (`is_active`). Logs changes to AuditLog. |
| `admin_app:category_toggle_active` | `POST /admin/categories/<category_id>/toggle/` | Toggles category `is_active` status. Inactive categories are hidden from learner catalog filters without affecting existing courses or enrollments. |
| `admin_app:category_delete` | `POST /admin/categories/<category_id>/delete/` | Safe deletion endpoint. Blocks deletion and flashes warning if the category contains subcategories or courses. Deletes only when completely empty. |
| `admin_app:subcategory_create` | `POST /admin/subcategories/create/` | Creates a new subcategory linked to a parent category. Enforces `unique_together` constraint on category and subcategory name. |
| `admin_app:subcategory_edit` | `GET, POST /admin/subcategories/<subcategory_id>/edit/` | Form interface to modify subcategory name, parent category, description, and active status. |
| `admin_app:subcategory_toggle_active` | `POST /admin/subcategories/<subcategory_id>/toggle/` | Toggles subcategory `is_active` status. Inactive subcategories are hidden from instructor selection and learner catalog filters. |
| `admin_app:subcategory_delete` | `POST /admin/subcategories/<subcategory_id>/delete/` | Safe deletion endpoint. Blocks deletion and flashes warning if the subcategory contains courses. Deletes only when completely empty. |

### 12.2 Instructor Studio Taxonomy Integration

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `instructor_app:course_create` | `GET, POST /instructor/courses/new/` | Course creation wizard. Context supplies active categories and subcategories. POST validates that the selected subcategory belongs to the selected category. |
| `instructor_app:course_edit` | `GET, POST /instructor/courses/<course_id>/edit/` | Course editing wizard with real-time dependent dropdown filtering for subcategories. Validates category-subcategory hierarchy on POST. |
| `instructor_app:api_autosave_course` | `POST /instructor/courses/<course_id>/autosave/` | Auto-save API supporting `category` and `subcategory` updates with hierarchical validation and timestamp return. |

### 12.3 Learner Marketplace Browsing & Taxonomy Presentation

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_catalog` | `GET /courses/?category=&subcategory=` | Marketplace discovery view. Filters published courses by category slug and subcategory slug. Dynamically renders subcategory filter chips when a category is selected. Inactive categories and subcategories are strictly excluded. |
| `learner:course_detail` | `GET /courses/<slug>/` | Course landing page. Hero breadcrumb displays full navigation trail (`Courses / Category / Subcategory`) linking back to filtered catalog queries. |

---

## 13. Course Difficulty Level and Estimated Duration Contracts

### 13.1 Instructor Studio Difficulty and Duration Contracts

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `instructor_app:course_create` | `GET, POST /instructor/courses/new/` | Course creation wizard pane 3 with difficulty level selector (Beginner, Intermediate, Advanced), hours, and minutes. Includes dynamic client-side explanation box and live duration preview badge. |
| `instructor_app:course_edit` | `GET, POST /instructor/courses/<course_id>/edit/` | Course editing wizard pane 3 with difficulty, hours, and minutes. Validates 0-59 minutes, non-negative hours, positive total duration, cap at 500h. Synchronizes `estimated_hours` decimal field. |
| `instructor_app:api_autosave_course` | `POST /instructor/courses/<course_id>/autosave/` | Auto-save API supporting `difficulty`, `estimated_duration_hours`, and `estimated_duration_minutes` with validation. Returns saved timestamp. |
| `instructor_app:dashboard` | `GET /instructor/dashboard/` | Course management table displays difficulty badge and formatted duration for each instructor course. |

### 13.2 Learner Marketplace and Course Exploration Contracts

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_catalog` | `GET /courses/?difficulty=` | Course listing page supporting difficulty filter (`BEGINNER`, `INTERMEDIATE`, `ADVANCED`) alongside categories, search, ratings, access types, and pagination. Renders difficulty badge and short duration on `_course_card.html`. |
| `learner:course_detail` | `GET /courses/<slug>/` | Course landing page rendering difficulty badge with explanation tooltip, estimated duration, published module count, published lesson count, separate video runtime duration, and Course Level and Duration Specs breakdown card. |

### 13.3 Administrative Course Governance Contracts

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:courses` | `GET /admin/courses/` | Admin course catalog table displaying difficulty badge, formatted estimated duration, and lesson count. |

---

## 14. Enhanced Learner Course Learning Interface Contracts

### 14.1 Lesson Learning Player Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:learning_player` | `GET /learn/<slug>/lesson/<id>/` | Distraction-free lesson player. Serves video player, PDF viewer, interactive challenges, markdown body, practice exercises, curriculum sidebar with search, and 5-tool learning hub. Enforces course enrollment and published status. |
| `learner:lesson_toggle_complete` | `POST /learn/<slug>/lesson/<id>/toggle/` | Toggles lesson completion status (`complete` or `incomplete`). Updates `LessonProgress`, recalculates enrollment percentage, and returns JSON for AJAX or 302 redirect for standard form submissions. |
| `learner:api_lesson_complete` | `POST /api/lessons/<id>/complete/` | JSON API endpoint to mark lessons complete or incomplete. Returns updated completion counts, overall course progress percentage, and certificate eligibility. |

### 14.2 Integrated Learning Tools Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:note_create` | `POST /api/notes/create/` | Creates private personal learning note attached to course and lesson. Displays in Notes tool panel with markdown rendering. |
| `learner:resource_preview` | `GET /resources/<id>/preview/` | Browser-native inline preview endpoint for PDF and image attachments embedded directly in player. |
| `learner:resource_download` | `GET /resources/<id>/download/` | Secure binary stream download endpoint enforcing course enrollment. |
| `learner:submit_lesson_assignment` | `GET, POST /courses/<slug>/lessons/<id>/assignment/` | Renders assignment details, instructions, and handles file or text submission with status tracking. |
| `learner:learner_quiz_take` | `GET, POST /quizzes/<id>/take/` | Interactive quiz taking endpoint linked directly from the Quizzes tool panel. |
| `learner:course_discussions` | `GET, POST /courses/<slug>/discussions/` | Discussion forum endpoint supporting lesson-filtered question posting and browsing. |

---

## 15. Learner Course Overview and Enrollment Experience Contracts

### 15.1 Overview and Curriculum Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_detail` | `GET /courses/<slug>/` | Course overview page with hero banner, instructor profile, category hierarchy, difficulty specs, learning outcomes, expandable curriculum with Expand/Collapse All buttons, Sample Preview badges on preview lessons, locked indicators on restricted lessons, and dynamic enrollment/continue sidebar. |
| `learner:course_continue` | `GET /courses/<slug>/continue/` | Resumes learning for enrolled learners at next incomplete lesson or last accessed lesson, redirecting to `learning_player`. |
| `learner:learning_player` | `GET /learn/<slug>/lesson/<id>/` | Enforces access: allows enrolled learners, admins, course instructor, or unenrolled learners only if `lesson.is_preview and lesson.is_published`. |

### 15.2 Enrollment and Checkout Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:course_enroll` | `POST /courses/<slug>/enroll/` | Enrolls user in free courses (`is_free=True` or `price=0`). Blocks paid courses (`access_type == PAID` and `price > 0`) and redirects to `checkout`. Idempotent against duplicate requests. |
| `learner:checkout` | `GET /courses/<slug>/checkout/` | Checkout page for paid courses with order summary, price in INR, test mode alert, and Razorpay modal launcher. Redirects free courses to `course_enroll` and enrolled learners to `course_continue`. |
| `learner:api_payment_create_order` | `POST /api/payments/create-order/` | Idempotent order creation endpoint. Validates course, learner login, and payment status. Returns order id, amount in paise, currency, and public key id. |
| `learner:api_payment_verify` | `POST /api/payments/verify/` | Server-side payment verification endpoint. Verifies HMAC-SHA256 signature, marks `Payment` as `PAID`, assigns unique receipt `SS-XXXXXXXX`, and activates `Enrollment(status=ACTIVE, payment_status=PAID)`. |
| `learner:api_payment_cancel` | `POST /api/payments/<order_id>/cancel/` | Marks payment `CANCELLED` when checkout window is dismissed (only if `CREATED`). |
| `learner:api_payment_failed` | `POST /api/payments/<order_id>/failed/` | Marks payment `FAILED` with failure description upon payment gateway failure. |
| `learner:api_payment_status` | `GET /api/payments/<order_id>/status/` | Returns payment status JSON for polling on result page. |
| `learner:payment_result` | `GET /payments/result/<order_id>/` | Payment confirmation page rendering paid receipt, failure notice, or cancellation alert. |

---

## 16. Learner Video and Lesson Experience Contracts

### 16.1 Video Playback and Position Sync Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:api_lesson_video_progress` | `POST /api/lessons/<int:lesson_id>/video-progress/` JSON `{"position": <seconds>}` | Saves learner's current video playback position in `LessonProgress.last_video_position_seconds`. Validates course enrollment. Strictly preserves manual completion state. Success `200`: `{"status":"success","lesson_id":12,"position":142,"is_completed":false}`. Error `403` if not enrolled. |
| `learner:learning_player` | `GET /learn/<slug>/lesson/<id>/` | Embeds video container card (`.video-container-card`), playback speed controls (`0.75x`-`2x`), initial playback position, resume button if position > 5s, embedded PDF viewer, and download badges for non-previewable resources. |

---

## 17. Coins, Daily Streaks, and Rewards Contracts

### 17.1 Learner Coins and Streaks Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:rewards` | `GET /rewards/` | Renders the complete Learner Coins & Daily Streaks page (`learner_app/rewards.html`). Presents current balance, total coins earned, consecutive and longest streak stats, next milestone progress, 30-day activity calendar, fair-play rules, and full transaction ledger. |
| `learner:api_rewards_summary` | `GET /api/rewards/summary/` | JSON summary endpoint returning status `200` with `coin_balance`, `total_earned`, `current_streak`, `longest_streak`, `total_active_days`, `is_active_today`, `streak_at_risk`, `milestones`, and `recent_transactions`. |

### 17.2 Admin Governance and Auditable Adjustment Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:admin_coins_and_streaks` | `GET /admin-portal/coins/` | Staff/Superuser governance view for monitoring learner coin balances, active streaks, unlocked milestones, and searching/filtering learners. Includes ledger audit logs. |
| `admin_app:admin_adjust_coins` | `POST /admin-portal/coins/adjust/<int:learner_id>/` | Auditable coin adjustment endpoint. Accepts `amount` (+ or -) and mandatory `description` reason. Enforces non-negative balance boundary and records `AuditLog` entry. |

---

## 18. Learner Achievements and Badges Contracts

### 18.1 Learner Achievements Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:achievements` | `GET /achievements/` | Dedicated Learner Achievements & Badges gallery page (`learner_app/achievements.html`). Evaluates pending achievements retroactively, presents overview statistics (total earned, total available, collection percentage), recently unlocked showcase, next milestone progress, and categorized card grids for Learning, Quizzes, Courses, and Consistency. |
| `learner:api_achievements_summary` | `GET /api/achievements/summary/` | JSON summary endpoint returning status `200` with `total_available`, `total_earned`, `completion_pct`, `primary_next`, and `categories` (each with `key`, `label`, `earned_count`, `total_count`, `pct`, and list of achievements with `is_unlocked`, `progress_pct`, `current_progress`, `target_value`, `coin_reward`, and `points_reward`). |

### 18.2 Platform Admin Achievements Governance Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:admin_achievement_list` | `GET /admin-portal/achievements/` | Staff/Superuser governance view listing all achievement definitions with filters by category and active status. Displays earners count, target metrics, coin rewards, XP points, and active toggle buttons. |
| `admin_app:admin_achievement_create` | `GET, POST /admin-portal/achievements/create/` | Definition creation view (`achievement_form.html`). Accepts `code`, `title`, `description`, `category`, `badge_icon`, `badge_color`, `unlock_requirement`, `target_metric`, `target_value`, `coin_reward`, `points_reward`, `order`, and `is_active`. Records `AuditLog` on creation. |
| `admin_app:admin_achievement_edit` | `GET, POST /admin-portal/achievements/<int:achievement_id>/edit/` | Definition editor view (`achievement_form.html`). Allows modifying title, description, category, styling, target threshold, rewards, and active state. Records `AuditLog` on update. |
| `admin_app:admin_achievement_toggle` | `POST /admin-portal/achievements/<int:achievement_id>/toggle/` | Quick toggle endpoint enabling or disabling evaluation for an achievement. Records `AuditLog` entry. |
| `admin_app:admin_achievement_earners` | `GET /admin-portal/achievements/<int:achievement_id>/earners/` | Detailed earners view (`achievement_earners.html`) with pagination (30 per page) displaying all learners who unlocked the badge, award timestamps, and coins credited. |

---

## 19. Learner Coins Redemption and Perks Contracts

### 19.1 Learner Perks Catalogue and Customization Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:perks` | `GET /perks/` | Renders the complete Virtual Perks Catalogue page (`learner_app/perks.html`). Shows available coins, categorized perks (Profile, Theme, Experience), locked/unlocked state, active equipped status, unlock confirmation modal, and "My Unlocked Perks" table. |
| `learner:api_redeem_perk` | `POST /api/perks/<int:perk_id>/redeem/` | Atomically validates coin balance and perk availability. Deducts coins, records negative `CoinTransaction`, creates/updates `LearnerPerk`, and returns status `200` with `new_coin_balance`. Returns `400` if insufficient balance or already unlocked. |
| `learner:api_toggle_perk` | `POST /api/perks/<int:perk_id>/toggle/` | Toggles equipped/active state for an owned perk. Enforces slot mutual exclusivity: automatically un-equips previous items in the same slot. Returns `200` with updated `active_customizations`. |
| `learner:api_perks_summary` | `GET /api/perks/summary/` | JSON summary endpoint returning status `200` with `coin_balance`, `owned_count`, `total_available`, `recent_unlocked`, and `active_customizations`. |

### 19.2 Platform Admin Perks Governance Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:admin_perk_list` | `GET /admin-portal/perks/` | Staff/Superuser governance view listing all virtual perks with filters by category and active purchase status. Displays earners count, total purchases, coin prices, and toggle actions. |
| `admin_app:admin_perk_create` | `GET, POST /admin-portal/perks/create/` | Perk definition creation view (`perk_form.html`). Accepts `code`, `name`, `description`, `category`, `perk_type`, `customization_slot`, `coin_price`, `icon_class`, `accent_color`, `preview_css`, optional image upload, and `is_active`. Records `AuditLog`. |
| `admin_app:admin_perk_edit` | `GET, POST /admin-portal/perks/<int:perk_id>/edit/` | Perk definition editor view (`perk_form.html`). Allows modifying name, description, category, type, slot, price, styling, and active purchase status. Records `AuditLog`. |
| `admin_app:admin_perk_toggle` | `POST /admin-portal/perks/<int:perk_id>/toggle/` | Quick toggle endpoint enabling or disabling catalogue purchases for a perk. Records `AuditLog`. |
| `admin_app:admin_perk_earners` | `GET /admin-portal/perks/<int:perk_id>/earners/` | Detailed earners view (`perk_earners.html`) with pagination (30 per page) displaying all learners who unlocked the perk, purchase counts, coins spent, and equipped state. |

---

## 20. Learner Daily and Weekly Learning Challenges Contracts

### 20.1 Learner Challenges Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `learner:challenges` | `GET /challenges/` | Renders the primary Learning Challenges view (`learner_app/challenges.html`). Automatically assigns current daily/weekly challenges, evaluates progress against verified database activity, and provides today's challenges cards, weekly milestone cards, progress bars, coin badges, and completion history table. |
| `learner:api_challenges_summary` | `GET /api/challenges/summary/` | JSON summary endpoint returning status `200` with `coin_balance`, `today`, `week_start`, `week_end`, `days_left_in_week`, `daily_challenges`, `weekly_challenges`, and completion totals. Each challenge item includes code, title, description, target_metric, target_value, current_progress, progress_percentage, status, is_rewarded, and coin_reward. |
| `learner:api_evaluate_challenges` | `POST /api/challenges/evaluate/` | Re-evaluates challenge metrics on demand under atomic transaction. Returns `200` with `newly_completed_count` and list of newly completed challenge objects with awarded coin values. |

### 20.2 Platform Admin Challenges Governance Endpoints

| View Name | Method + URL | Contract Description |
| --- | --- | --- |
| `admin_app:admin_challenge_list` | `GET /admin-portal/challenges/` | Staff/Superuser governance view (`challenge_list.html`) listing all learning challenges with filters by frequency and active status. Displays completion counts, total assignments, coin rewards, target values, and active toggles. |
| `admin_app:admin_challenge_create` | `GET, POST /admin-portal/challenges/create/` | Challenge creation view (`challenge_form.html`). Accepts `code`, `title`, `description`, `frequency` (`DAILY`/`WEEKLY`), `target_metric`, `target_value`, `coin_reward`, `icon_class`, `accent_color`, `order`, and `is_active`. Validates uniqueness and records `AuditLog`. |
| `admin_app:admin_challenge_edit` | `GET, POST /admin-portal/challenges/<int:challenge_id>/edit/` | Challenge editor view (`challenge_form.html`). Allows modifying title, description, frequency, metric, target threshold, coin rewards, and active state. Records `AuditLog`. |
| `admin_app:admin_challenge_toggle` | `POST /admin-portal/challenges/<int:challenge_id>/toggle/` | Quick toggle endpoint enabling or disabling automatic assignment for a challenge. Records `AuditLog`. |
| `admin_app:admin_challenge_earners` | `GET /admin-portal/challenges/<int:challenge_id>/earners/` | Detailed earners view (`challenge_earners.html`) with pagination (30 per page) displaying all learner completion records, period boundaries, progress percentages, completed timestamps, and coins awarded. |

---

## 21. Dynamic Course Carousel Contracts

### 21.1 Homepage Carousel Context Contract (`learner:home`)

| View Name | Method + URL | Context Variables Passed | Contract Description |
| --- | --- | --- | --- |
| `learner:home` | `GET /` | `featured_courses`, `popular_courses`, `top_rated_courses`, `recent_courses`, `continue_learning_courses`, `categories`, `total_learners`, `total_courses`, `completed_courses_count`, `certificates_count` | Renders the primary learner homepage (`learner_app/home.html`), routing to `_home_dashboard.html` for authenticated users and `_home_marketing.html` for visitors. Pre-fetches disjoint course querysets, sets `user_progress` for enrolled learners, and suppresses empty carousels. |

### 21.2 Reusable Course Carousel Component (`templates/components/_course_carousel.html`)

| Parameter Name | Type | Required | Description |
| --- | --- | --- | --- |
| `carousel_id` | String | Yes | Unique identifier used for track ID, button `aria-controls`, and title ID references. |
| `title` | String | Yes | Section title displayed in the header (e.g., "Featured Courses", "Popular Courses", "Continue Learning"). |
| `eyebrow` | String | No | Small uppercase badge displayed above the title (e.g., "Featured", "Trending", "Highest Rated"). |
| `subtitle` | String | No | Short explanatory description of the carousel section. |
| `courses` | List / QuerySet | Yes | Collection of `Course` instances. If empty or None, the entire carousel section is suppressed from the DOM. |
| `enrolled` | Set | No | Set of enrolled `course.id`s, used by cards to display the `Enrolled` badge. |
| `see_all_url` | String (URL) | No | Optional URL for the "See all" / "Browse all" link in the carousel header. |

### 21.3 Course Card Metadata & Progress Display (`templates/components/_course_card.html`)

| Field / Attribute | Source | Rendered Presentation |
| --- | --- | --- |
| Card Link | `{% url 'learner:course_detail' course.slug %}` | Whole card functions as an accessible anchor link navigating to the course detail overview. |
| Thumbnail / Cover | `course.thumbnail.url` (fallback to category icon) | 16:9 aspect ratio image or vibrant category-specific gradient icon. |
| Category Badge | `course.category.name`, `course.subcategory.name` | Uppercase category hierarchy header. |
| Difficulty Pill | `course.get_difficulty_display` | Signal icon pill with difficulty level tooltip. |
| Enrolled Badge | `course.id in enrolled` or `course.user_progress is not None` | Green `Enrolled` status badge in card thumbnail header. |
| Progress Bar | `course.user_progress` | Dynamic horizontal progress bar showing `XX% complete` (or `Completed` if 100%). |
| Duration | `course.get_duration_display_short` | Formatted hours/minutes string with clock icon. |
| Star Rating & Reviews | `course.average_rating`, `course.review_count` | Star icon, average rating (e.g. `4.9`), and formatted count in parentheses `(42)`. |
| Pricing | `course.price`, `course.is_free` | `Free` or formatted currency `₹XX`. |

---

## 22. Admin Dropdown Menu Overflow & Vertical Scrolling Contracts

### 22.1 Dropdown Classes & HTML Elements (`templates/base.html`)

| Element | CSS Selector / Classes | Contract Description |
| --- | --- | --- |
| Dropdown Wrapper | `.dropdown.admin-dropdown` | Relative positioning container wrapping the user chip and the dropdown menu. |
| Toggle Button | `button.user-chip[data-dropdown-toggle]` | Clickable toggle containing user avatar, username, and chevron icon. Has `aria-haspopup="true"` and dynamic `aria-expanded` attributes. |
| Dropdown Menu | `.menu.admin-dropdown-menu[role="menu"]` | Absolute-positioned dropdown menu constrained to `max-height: min(70vh, 500px)` with `overflow-y: auto`, `overscroll-behavior: contain`, and `scrollbar-gutter: stable`. |

### 22.2 Navigation Menu Item Contracts (Admin Scope)

| Menu Item | Icon Class | Destination Target | Role Accessibility |
| --- | --- | --- | --- |
| Menu Header | N/A | Displays full display name and role badge (`user.get_role_display`) | All Authenticated Users |
| Profile & settings | `fa-user-gear` | `{% url 'learner:profile' %}` | All Authenticated Users |
| My Portfolio | `fa-id-card` | `{% url 'learner:portfolio' user.username %}` | All Authenticated Users |
| My Quizzes | `fa-circle-question` | `{% url 'learner:learner_quiz_list' %}` | All Authenticated Users |
| My Assignments | `fa-file-pen` | `{% url 'learner:learner_assignment_list' %}` | All Authenticated Users |
| My Notes | `fa-note-sticky` | `{% url 'learner:my_notes' %}` | All Authenticated Users |
| My Bookmarks | `fa-bookmark` | `{% url 'learner:bookmarks' %}` | All Authenticated Users |
| My Learning Goals | `fa-bullseye` | `{% url 'learner:goals' %}` | All Authenticated Users |
| Daily & Weekly Challenges | `fa-trophy` | `{% url 'learner:challenges' %}` | All Authenticated Users |
| Coins & Daily Streaks | `fa-coins` | `{% url 'learner:rewards' %}` | All Authenticated Users |
| Perks & Items | `fa-gift` | `{% url 'learner:perks' %}` | All Authenticated Users |
| Achievements & Badges | `fa-medal` | `{% url 'learner:achievements' %}` | All Authenticated Users |
| Study Planner | `fa-calendar-check` | `{% url 'learner:planner' %}` | All Authenticated Users |
| My Analytics | `fa-chart-line` | `{% url 'learner:learner_analytics' %}` | All Authenticated Users |
| Daily Revision | `fa-rotate` | `{% url 'learner:revision_center' %}` | All Authenticated Users |
| Flashcards | `fa-clone` | `{% url 'learner:flashcards' %}` | All Authenticated Users |
| Topic Mastery | `fa-layer-group` | `{% url 'learner:mastery' %}` | All Authenticated Users |
| Practice History | `fa-flask` | `{% url 'learner:practice_history' %}` | All Authenticated Users |
| Peer Review | `fa-people-arrows` | `{% url 'learner:peer_review' %}` | All Authenticated Users |
| Leaderboard | `fa-ranking-star` | `{% url 'learner:leaderboard' %}` | All Authenticated Users |
| My Certificates | `fa-certificate` | `{% url 'learner:certificates' %}` | All Authenticated Users |
| Instructor Studio | `fa-chalkboard-user` | `{% url 'instructor_app:dashboard' %}` | Instructors & Admins |
| Admin Portal | `fa-shield-halved` | `{% url 'admin_app:dashboard' %}` | Platform Administrators |
| Log out | `fa-arrow-right-from-bracket` | `{% url 'learner:logout' %}` | All Authenticated Users |

### 15. Instructor Studio Views & Endpoints

| View Name | Route | HTTP Method | Access Requirement | Output / Context |
|---|---|---|---|---|
| `instructor_app:dashboard` | `/instructor/` | GET | `@instructor_required` | Course count, published/draft stats, completion rate, recent enrollments, sales |
| `instructor_app:course_create` | `/instructor/courses/create/` | GET / POST | `@instructor_required` | Course creation form with category, difficulty, duration |
| `instructor_app:course_edit` | `/instructor/courses/<id>/edit/` | GET / POST | Course Owner / Admin | Course metadata, thumbnail, pricing, outcomes |
| `instructor_app:course_curriculum` | `/instructor/courses/<id>/curriculum/` | GET | Course Owner / Admin | Module, lesson, exercise management & ordering |
| `instructor_app:course_publish` | `/instructor/courses/<id>/publish/` | GET / POST | Course Owner / Admin | Publishing checklist validation and status transition |
| `instructor_app:quiz_list` | `/instructor/quizzes/` | GET | `@instructor_required` | List of quizzes created by instructor |
| `instructor_app:assignment_list` | `/instructor/assignments/` | GET | `@instructor_required` | List of assignments created by instructor |
| `instructor_app:submission_list` | `/instructor/submissions/` | GET | `@instructor_required` | Exercise attempts submitted by enrolled learners |
| `instructor_app:course_progress_list` | `/instructor/progress/` | GET | `@instructor_required` | Learner progress overview across all courses |
| `instructor_app:reviews_list` | `/instructor/reviews/` | GET | `@instructor_required` | Read-only approved reviews and star distribution |
| `instructor_app:sales_payments` | `/instructor/sales/` | GET | `@instructor_required` | Verified Razorpay transactions and gross revenue |

### 16. Admin Portal Views & Endpoints

| View Name | Route | HTTP Method | Access Requirement | Output / Context |
|---|---|---|---|---|
| `admin_app:dashboard` | `/admin-portal/` | GET | Admin Only (`is_platform_admin`) | Users, courses, enrollments, verified revenue, recent transactions |
| `admin_app:user_list` | `/admin-portal/users/` | GET | Admin Only | User directory with role filtering, search, and activity metrics |
| `admin_app:toggle_user_active` | `/admin-portal/users/<id>/toggle/` | POST | Admin Only | Toggle user activation status with audit logging |
| `admin_app:instructor_applications` | `/admin-portal/instructors/` | GET | Admin Only | Pending, approved, and rejected instructor applications |
| `admin_app:review_instructor` | `/admin-portal/instructors/<id>/review/` | POST | Admin Only | Approve or reject application, elevating user role to Instructor |
| `admin_app:course_list` | `/admin-portal/courses/` | GET | Admin Only | Platform-wide course catalog filtered by status and category |
| `admin_app:review_course` | `/admin-portal/courses/<id>/review/` | POST | Admin Only | Approve, reject, or request changes on course submissions |
| `admin_app:review_list` | `/admin-portal/reviews/` | GET | Admin Only | Inspect submitted course reviews, ratings, and course associations |
| `admin_app:review_toggle_approval` | `/admin-portal/reviews/<id>/toggle/` | POST | Admin Only | Approve or hide learner reviews from public display |
| `admin_app:payment_list` | `/admin-portal/payments/` | GET | Admin Only | Verified Razorpay transactions, order IDs, payment IDs, and revenue |


---

## 💳 My Payments + Receipt (frontend, 2026-11-27)

Added because the payment backend had no learner payment-history routes. Read-only pages, no payment logic: `learner_app/page_views.py` → `my_payments_page` (`learner:my_payments`, `/payments/?q=&status=&page=`) and `payment_receipt_page` (`learner:payment_receipt`, `/payments/<order_id>/receipt/`, owner or admin only, `PAID` payments only; other statuses redirect to `payment_result`). Templates: `learner_app/my_payments.html` (search, status filter, pagination, empty state, receipt/status links, totals) and `learner_app/payment_receipt.html` (branded, always-light, print-friendly). "My Payments" added to the account menu. Not executed — see PAYMENT_FRONTEND_TEST_REPORT.md (new rows 13–15 to run).
