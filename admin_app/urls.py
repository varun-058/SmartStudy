from django.urls import path
from . import views

app_name = 'admin_app'

urlpatterns = [
    path('', views.admin_dashboard, name='dashboard'),
    path('users/', views.user_management, name='user_list'),
    path('users/<int:user_id>/toggle/', views.toggle_user_active, name='toggle_user_active'),
    path('users/<int:user_id>/profile/', views.admin_user_profile_detail, name='user_profile_detail'),
    path('instructors/', views.instructor_applications, name='instructor_applications'),
    path('instructors/<int:app_id>/review/', views.review_instructor_application, name='review_instructor'),
    path('courses/', views.course_approval_list, name='course_list'),
    path('courses/<int:course_id>/review/', views.review_course, name='review_course'),
    path('courses/<int:course_id>/history/', views.course_history, name='course_history'),
    path('categories/', views.category_list, name='categories'),
    path('categories/<int:category_id>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:category_id>/toggle/', views.category_toggle_active, name='category_toggle_active'),
    path('categories/<int:category_id>/delete/', views.category_delete, name='category_delete'),
    path('subcategories/create/', views.subcategory_create, name='subcategory_create'),
    path('subcategories/<int:subcategory_id>/edit/', views.subcategory_edit, name='subcategory_edit'),
    path('subcategories/<int:subcategory_id>/toggle/', views.subcategory_toggle_active, name='subcategory_toggle_active'),
    path('subcategories/<int:subcategory_id>/delete/', views.subcategory_delete, name='subcategory_delete'),
    path('audit-logs/', views.audit_logs, name='audit_logs'),
    path('settings/', views.platform_settings_view, name='settings'),
    path('reports/', views.platform_reports_view, name='platform_reports'),
    path('reports/course/', views.admin_course_performance_report, name='admin_course_performance_report'),
    path('reports/course/<int:course_id>/', views.admin_course_performance_report, name='admin_course_performance_report_detail'),
    path('moderation/', views.moderation_list, name='moderation_list'),
    path('moderation/<int:report_id>/review/', views.resolve_moderation_report_view, name='resolve_moderation_report'),
    path('certificates/', views.admin_certificate_list, name='certificate_list'),
    path('certificates/<str:certificate_code>/revoke/', views.certificate_revoke_view, name='certificate_revoke'),

    # Basic Quiz & Assignment Management (Admin)
    path('quizzes/', views.admin_quiz_list, name='admin_quiz_list'),
    path('quizzes/<int:quiz_id>/attempts/', views.admin_quiz_attempts, name='admin_quiz_attempts'),
    path('quizzes/<int:quiz_id>/delete/', views.admin_quiz_delete, name='admin_quiz_delete'),
    path('assignments/', views.admin_assignment_list, name='admin_assignment_list'),
    path('assignments/<int:assignment_id>/submissions/', views.admin_assignment_submissions, name='admin_assignment_submissions'),
    path('assignments/<int:assignment_id>/delete/', views.admin_assignment_delete, name='admin_assignment_delete'),
    path('assessment-activity/', views.admin_assessment_activity, name='admin_assessment_activity'),
    path('course-progress/', views.admin_course_progress_list, name='course_progress_list'),
    path('study-activity/', views.admin_study_planner_activity, name='admin_study_planner_activity'),

    # Flashcards & Spaced Revision Administration
    path('flashcards/', views.admin_flashcard_list, name='flashcard_list'),
    path('flashcards/<int:card_id>/delete/', views.admin_flashcard_delete, name='flashcard_delete'),

    # Course Discussion & Q&A Moderation
    path('discussions/', views.admin_discussion_list, name='discussion_list'),
    path('discussions/<int:discussion_id>/delete/', views.admin_discussion_delete, name='discussion_delete'),
    path('discussions/replies/<int:reply_id>/delete/', views.admin_discussion_reply_delete, name='discussion_reply_delete'),

    # Course Reviews Moderation
    path('reviews/', views.admin_review_list, name='review_list'),
    path('reviews/<int:review_id>/toggle/', views.admin_review_toggle_approval, name='review_toggle_approval'),

    # Payments & Transactions Administration
    path('payments/', views.admin_payment_list, name='payment_list'),

    # Phase 31: Learner Coins & Daily Streaks Administration
    path('coins/', views.admin_coins_and_streaks, name='admin_coins_and_streaks'),
    path('coins/adjust/<int:learner_id>/', views.admin_adjust_coins, name='admin_adjust_coins'),

    # Phase 32: Learner Achievements & Badges Administration
    path('achievements/', views.admin_achievement_list, name='admin_achievement_list'),
    path('achievements/create/', views.admin_achievement_create, name='admin_achievement_create'),
    path('achievements/<int:achievement_id>/edit/', views.admin_achievement_edit, name='admin_achievement_edit'),
    path('achievements/<int:achievement_id>/toggle/', views.admin_achievement_toggle, name='admin_achievement_toggle'),
    path('achievements/<int:achievement_id>/earners/', views.admin_achievement_earners, name='admin_achievement_earners'),

    # Phase 33: Learner Perks & Virtual Customization Administration
    path('perks/', views.admin_perk_list, name='admin_perk_list'),
    path('perks/create/', views.admin_perk_create, name='admin_perk_create'),
    path('perks/<int:perk_id>/edit/', views.admin_perk_edit, name='admin_perk_edit'),
    path('perks/<int:perk_id>/toggle/', views.admin_perk_toggle, name='admin_perk_toggle'),
    path('perks/<int:perk_id>/earners/', views.admin_perk_earners, name='admin_perk_earners'),

    # Phase 34: Learner Daily & Weekly Learning Challenges Administration
    path('challenges/', views.admin_challenge_list, name='admin_challenge_list'),
    path('challenges/create/', views.admin_challenge_create, name='admin_challenge_create'),
    path('challenges/<int:challenge_id>/edit/', views.admin_challenge_edit, name='admin_challenge_edit'),
    path('challenges/<int:challenge_id>/toggle/', views.admin_challenge_toggle, name='admin_challenge_toggle'),
    path('challenges/<int:challenge_id>/earners/', views.admin_challenge_earners, name='admin_challenge_earners'),
]
