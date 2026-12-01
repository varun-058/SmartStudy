from django.urls import path
from . import views

app_name = 'instructor_app'

urlpatterns = [
    path('', views.instructor_dashboard, name='dashboard'),
    path('register/', views.instructor_register, name='register'),
    path('apply/', views.apply_as_instructor, name='apply'),
    path('courses/create/', views.course_create, name='course_create'),
    path('courses/<int:course_id>/edit/', views.course_edit, name='course_edit'),
    path('courses/<int:course_id>/requirements/', views.course_requirements, name='course_requirements'),
    path('courses/<int:course_id>/requirements/items/', views.api_course_requirement_action, name='api_course_requirement_action'),
    path('courses/<int:course_id>/autosave/', views.api_autosave_course, name='api_autosave_course'),
    path('courses/<int:course_id>/curriculum/', views.course_curriculum, name='course_curriculum'),
    path('courses/<int:course_id>/modules/create/', views.module_create, name='module_create'),
    path('courses/<int:course_id>/reorder/', views.api_reorder_curriculum, name='api_reorder_curriculum'),
    path('courses/<int:course_id>/submit/', views.submit_course_for_review, name='submit_review'),
    path('courses/<int:course_id>/publish/', views.course_publish, name='course_publish'),
    path('courses/<int:course_id>/unpublish/', views.course_unpublish, name='course_unpublish'),
    path('courses/<int:course_id>/preview/', views.course_preview, name='course_preview'),
    path('courses/<int:course_id>/analytics/', views.course_exercise_analytics, name='course_analytics'),
    path('courses/<int:course_id>/reports/', views.course_performance_report, name='course_performance_report_detail'),
    path('reports/', views.course_performance_report, name='course_performance_report'),
    path('analytics/', views.instructor_portfolio_analytics, name='portfolio_analytics'),
    path('modules/<int:module_id>/edit/', views.module_edit, name='module_edit'),
    path('modules/<int:module_id>/delete/', views.module_delete, name='module_delete'),
    path('modules/<int:module_id>/duplicate/', views.duplicate_module, name='duplicate_module'),
    path('modules/<int:module_id>/assessment/', views.module_assessment_edit, name='module_assessment_edit'),
    path('modules/<int:module_id>/lessons/create/', views.lesson_create, name='lesson_create'),
    path('lessons/<int:lesson_id>/edit/', views.lesson_edit, name='lesson_edit'),
    path('lessons/<int:lesson_id>/delete/', views.lesson_delete, name='lesson_delete'),
    path('lessons/<int:lesson_id>/duplicate/', views.duplicate_lesson, name='duplicate_lesson'),
    path('lessons/<int:lesson_id>/exercises/create/', views.exercise_create, name='exercise_create'),
    path('courses/<int:course_id>/resources/', views.course_resource_list, name='course_resource_list'),
    path('courses/<int:course_id>/resources/upload/', views.course_resource_upload, name='course_resource_upload'),
    path('resources/<int:resource_id>/edit/', views.course_resource_edit, name='course_resource_edit'),
    path('resources/<int:resource_id>/preview/', views.preview_lesson_resource, name='preview_lesson_resource'),
    path('resources/<int:resource_id>/download/', views.download_lesson_resource, name='download_lesson_resource'),
    path('resources/<int:resource_id>/delete/', views.lesson_resource_delete, name='lesson_resource_delete'),
    path('exercises/<int:exercise_id>/edit/', views.exercise_edit, name='exercise_edit'),
    path('exercises/<int:exercise_id>/delete/', views.exercise_delete, name='exercise_delete'),
    path('submissions/', views.submission_list, name='submission_list'),
    path('submissions/<int:submission_id>/grade/', views.submission_grade, name='submission_grade'),
    path('courses/<int:course_id>/submissions/', views.course_submissions, name='course_submissions'),
    path('assignments/submissions/<int:submission_id>/grade/', views.grade_assignment_submission, name='grade_assignment_submission'),

    # Peer-Review Assignment Studio
    path('courses/<int:course_id>/peer-review/', views.peer_review_assignment_list, name='peer_review_assignment_list'),
    path('courses/<int:course_id>/peer-review/create/', views.peer_review_assignment_create, name='peer_review_assignment_create'),
    path('peer-review/<int:assignment_id>/edit/', views.peer_review_assignment_edit, name='peer_review_assignment_edit'),
    path('peer-review/<int:assignment_id>/delete/', views.peer_review_assignment_delete, name='peer_review_assignment_delete'),
    path('peer-review/<int:assignment_id>/submissions/', views.peer_review_submissions, name='peer_review_submissions'),
    path('peer-review/evaluations/<int:evaluation_id>/moderate/', views.peer_review_evaluation_moderate, name='peer_review_evaluation_moderate'),

    # Basic Quiz System
    path('quizzes/', views.quiz_list, name='quiz_list'),
    path('courses/<int:course_id>/quizzes/create/', views.quiz_create, name='quiz_create_course'),
    path('quizzes/create/', views.quiz_create, name='quiz_create'),
    path('quizzes/<int:quiz_id>/edit/', views.quiz_edit, name='quiz_edit'),
    path('quizzes/<int:quiz_id>/delete/', views.quiz_delete, name='quiz_delete'),
    path('quizzes/<int:quiz_id>/questions/', views.quiz_question_manage, name='quiz_question_manage'),
    path('quizzes/<int:quiz_id>/questions/create/', views.quiz_question_create, name='quiz_question_create'),
    path('questions/<int:question_id>/edit/', views.quiz_question_edit, name='quiz_question_edit'),
    path('questions/<int:question_id>/delete/', views.quiz_question_delete, name='quiz_question_delete'),
    path('quizzes/<int:quiz_id>/attempts/', views.quiz_attempts_view, name='quiz_attempts_view'),

    # Basic Assignment System
    path('assignments/', views.assignment_list, name='assignment_list'),
    path('courses/<int:course_id>/assignments/create/', views.assignment_create, name='assignment_create_course'),
    path('assignments/create/', views.assignment_create, name='assignment_create'),
    path('assignments/<int:assignment_id>/edit/', views.assignment_edit, name='assignment_edit'),
    path('assignments/<int:assignment_id>/delete/', views.assignment_delete, name='assignment_delete'),
    path('assignments/<int:assignment_id>/submissions/', views.assignment_submissions_view, name='assignment_submissions_view'),
    path('submissions/<int:submission_id>/review/', views.assignment_submission_review, name='assignment_submission_review'),

    # Course Progress Tracking Overview (Instructor)
    path('progress/', views.course_progress_list, name='course_progress_list'),
    path('courses/<int:course_id>/progress/', views.course_learner_progress, name='course_learner_progress'),

    # Course Completion & Certificate Management (Instructor)
    path('certificates/', views.instructor_certificate_list, name='certificate_list'),
    path('courses/<int:course_id>/certificates/', views.instructor_certificate_list, name='course_certificate_list'),

    # Flashcards & Spaced Revision Studio
    path('flashcards/', views.flashcard_list, name='flashcard_list'),
    path('courses/<int:course_id>/flashcards/', views.flashcard_list, name='course_flashcard_list'),
    path('flashcards/create/', views.flashcard_create, name='flashcard_create'),
    path('courses/<int:course_id>/flashcards/create/', views.flashcard_create, name='course_flashcard_create'),
    path('flashcards/<int:card_id>/edit/', views.flashcard_edit, name='flashcard_edit'),
    path('flashcards/<int:card_id>/delete/', views.flashcard_delete, name='flashcard_delete'),

    # Course Discussion and Q&A Studio
    path('discussions/', views.instructor_discussion_list, name='discussion_list'),
    path('courses/<int:course_id>/discussions/', views.instructor_discussion_list, name='course_discussion_list'),
    path('discussions/<int:discussion_id>/reply/', views.instructor_discussion_reply_create, name='discussion_reply_create'),
    path('discussions/<int:discussion_id>/delete/', views.instructor_discussion_delete, name='discussion_delete'),

    # Course Reviews Studio
    path('reviews/', views.instructor_reviews_list, name='reviews_list'),
    path('courses/<int:course_id>/reviews/', views.instructor_reviews_list, name='course_reviews_list'),

    # Verified Sales & Payments Studio
    path('sales/', views.instructor_sales_payments, name='sales_payments'),
    path('courses/<int:course_id>/sales/', views.instructor_sales_payments, name='course_sales_payments'),

    path('api/chunked-upload/', views.api_chunked_upload, name='api_chunked_upload'),
]
