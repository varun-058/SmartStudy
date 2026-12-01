from django.urls import path
from django.contrib.auth import views as auth_views
from . import views, page_views

app_name = 'learner'

urlpatterns = [
    # Auth & Profile
    path('register/', views.user_register, name='register'),
    path('learner/register/', views.user_register, name='learner_register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.user_profile, name='profile'),
    path('profile/password/', views.user_change_password, name='change_password'),
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='learner_app/password_reset.html',
        email_template_name='learner_app/emails/password_reset_email.txt',
        subject_template_name='learner_app/emails/password_reset_subject.txt',
        success_url='/password-reset/done/'
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='learner_app/password_reset_done.html'
    ), name='password_reset_done'),
    path('password-reset/confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='learner_app/password_reset_confirm.html',
        success_url='/password-reset/complete/'
    ), name='password_reset_confirm'),
    path('password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='learner_app/password_reset_complete.html'
    ), name='password_reset_complete'),
    
    # Marketplace
    path('', views.home_view, name='home'),
    path('courses/', views.course_catalog, name='course_catalog'),
    path('courses/<slug:slug>/', views.course_detail, name='course_detail'),
    path('courses/<slug:slug>/enroll/', views.enroll_course, name='course_enroll'),
    path('courses/<slug:slug>/checkout/', views.checkout, name='checkout'),
    path('my-courses/', views.my_courses_view, name='my_courses'),
    path('courses/<slug:course_slug>/continue/', views.course_continue, name='course_continue'),
    path('courses/<slug:course_slug>/resources/', views.course_resource_library, name='course_resources'),
    path('resources/<int:resource_id>/download/', views.download_resource, name='resource_download'),
    path('resources/<int:resource_id>/preview/', views.preview_resource, name='resource_preview'),

    # Payments & Razorpay (Phase 29)
    path('api/payments/create-order/', views.api_payment_create_order, name='api_payment_create_order'),
    path('api/payments/verify/', views.api_payment_verify, name='api_payment_verify'),
    path('api/payments/webhook/', views.api_payment_webhook, name='api_payment_webhook'),
    path('api/payments/<str:order_id>/cancel/', views.api_payment_cancel, name='api_payment_cancel'),
    path('api/payments/<str:order_id>/failed/', views.api_payment_failed, name='api_payment_failed'),
    path('api/payments/<str:order_id>/status/', views.api_payment_status, name='api_payment_status'),
    path('payments/result/<str:order_id>/', views.payment_result, name='payment_result'),
    path('payments/', page_views.my_payments_page, name='my_payments'),
    path('payments/<str:order_id>/receipt/', page_views.payment_receipt_page, name='payment_receipt'),
    
    # Learning Player
    path('learn/<slug:course_slug>/lesson/<int:lesson_id>/', views.learning_player, name='learning_player'),
    path('learn/<slug:course_slug>/lesson/<int:lesson_id>/toggle/', views.lesson_toggle_complete, name='lesson_toggle_complete'),
    path('api/lessons/<int:lesson_id>/video-progress/', views.api_lesson_video_progress, name='api_lesson_video_progress'),
    
    # AJAX APIs for interactive activities
    path('api/lessons/<int:lesson_id>/complete/', views.api_lesson_complete, name='api_lesson_complete'),
    path('api/lessons/<int:lesson_id>/intro-challenge/', views.api_intro_challenge_submit, name='api_intro_challenge'),
    path('api/lessons/<int:lesson_id>/followup-challenge/', views.api_followup_challenge_submit, name='api_followup_challenge'),
    path('api/lessons/<int:lesson_id>/learn-by-trying-comparison/', views.api_learn_by_trying_comparison, name='api_learn_by_trying_comparison'),
    path('api/exercises/<int:exercise_id>/render/', views.api_render_exercise, name='api_render_exercise'),
    path('api/exercises/<int:exercise_id>/submit/', views.api_exercise_submit, name='api_exercise_submit'),
    path('api/exercises/<int:exercise_id>/hint/', views.api_exercise_hint, name='api_exercise_hint'),
    path('api/exercises/<int:exercise_id>/recommendation/', views.api_adaptive_recommendation, name='api_adaptive_recommendation'),
    path('api/learner/performance/', views.api_learner_performance, name='api_learner_performance'),
    
    # Engine 2: Spaced Revision Center
    path('revision/', views.revision_center, name='revision_center'),
    path('revision/session/', views.revision_session, name='revision_session'),
    path('api/revision/<int:card_id>/review/', views.api_card_review, name='api_card_review'),
    path('api/revision/session/start/', views.api_revision_session_start, name='api_revision_session_start'),
    path('api/revision/session/<int:session_id>/next/', views.api_revision_session_next, name='api_revision_session_next'),
    path('api/revision/session/<int:session_id>/review/', views.api_revision_session_review, name='api_revision_session_review'),
    path('api/revision/session/<int:session_id>/complete/', views.api_revision_session_complete, name='api_revision_session_complete'),
    path('api/revision/recommendations/', views.api_revision_recommendations, name='api_revision_recommendations'),
    path('api/revision/mastery/<int:course_id>/', views.api_topic_mastery, name='api_topic_mastery'),
    path('api/lessons/<int:lesson_id>/generate-revision/', views.api_generate_lesson_revision, name='api_generate_lesson_revision'),
    path('api/revision/decks/create/', views.api_flashcard_deck_create, name='api_flashcard_deck_create'),
    path('api/revision/decks/<int:deck_id>/cards/add/', views.api_flashcard_add, name='api_flashcard_add'),
    
    # Engine 3: Motivation & Achievements
    path('achievements/', views.learner_achievements_view, name='achievements'),
    path('api/achievements/summary/', views.api_achievements_summary, name='api_achievements_summary'),
    path('rewards/', views.learner_rewards_view, name='rewards'),
    path('api/rewards/summary/', views.api_rewards_summary, name='api_rewards_summary'),
    path('perks/', views.learner_perks_view, name='perks'),
    path('api/perks/<int:perk_id>/redeem/', views.api_redeem_perk, name='api_redeem_perk'),
    path('api/perks/<int:perk_id>/toggle/', views.api_toggle_perk, name='api_toggle_perk'),
    path('api/perks/summary/', views.api_perks_summary, name='api_perks_summary'),
    path('challenges/', views.learner_challenges_view, name='challenges'),
    path('api/challenges/summary/', views.api_challenges_summary, name='api_challenges_summary'),
    path('api/challenges/evaluate/', views.api_evaluate_challenges, name='api_evaluate_challenges'),
    path('goals/', views.study_goals_view, name='goals'),
    path('portfolio/<str:username>/', views.learner_portfolio, name='portfolio'),
    path('certificates/verify/', views.certificate_verify, name='certificate_verify_search'),
    path('certificates/verify/<str:certificate_code>/', views.certificate_verify, name='certificates_verify'),
    path('certificate/verify/', views.certificate_verify, name='certificate_verify_root'),
    path('certificate/verify/<str:certificate_code>/', views.certificate_verify, name='certificate_verify'),
    path('certificates/<str:certificate_code>/download/', views.certificate_download_pdf, name='certificate_download_pdf'),
    path('certificate/<str:certificate_code>/download/', views.certificate_download_pdf, name='certificate_download_pdf_alias'),
    
    # Sprint 5: Motivation APIs
    path('api/goals/update/', views.api_goal_update, name='api_goal_update'),
    path('api/goals/progress/', views.api_goal_progress, name='api_goal_progress'),
    path('api/goals/milestones/create/', views.api_milestone_create, name='api_milestone_create'),
    path('api/goals/milestones/', views.api_milestones_list, name='api_milestones_list'),
    path('api/planner/daily/', views.api_planner_daily, name='api_planner_daily'),
    path('api/planner/weekly/', views.api_planner_weekly, name='api_planner_weekly'),
    path('api/planner/tasks/create/', views.api_planner_task_create, name='api_planner_task_create'),
    path('api/planner/tasks/<int:task_id>/update/', views.api_planner_task_update, name='api_planner_task_update'),
    path('api/planner/tasks/<int:task_id>/toggle/', views.api_planner_task_toggle, name='api_planner_task_toggle'),
    path('api/planner/tasks/<int:task_id>/delete/', views.api_planner_task_delete, name='api_planner_task_delete'),
    path('api/planner/goals/get/', views.api_planner_goal_get, name='api_planner_goal_get'),
    path('api/planner/goals/set/', views.api_planner_goal_set, name='api_planner_goal_set'),
    path('api/planner/sessions/status/', views.api_planner_session_status, name='api_planner_session_status'),
    path('api/planner/sessions/start/', views.api_planner_session_start, name='api_planner_session_start'),
    path('api/planner/sessions/pause/', views.api_planner_session_pause, name='api_planner_session_pause'),
    path('api/planner/sessions/resume/', views.api_planner_session_resume, name='api_planner_session_resume'),
    path('api/planner/sessions/end/', views.api_planner_session_end, name='api_planner_session_end'),
    path('api/planner/sessions/log/', views.api_planner_session_log, name='api_planner_session_log'),
    path('api/progression/', views.api_progression_summary, name='api_progression_summary'),
    path('api/leaderboard/weekly-points/', views.api_leaderboard_weekly_points, name='api_leaderboard_weekly_points'),
    path('api/leaderboard/consistency/', views.api_leaderboard_consistency, name='api_leaderboard_consistency'),
    path('api/leaderboard/achievements/', views.api_leaderboard_achievements, name='api_leaderboard_achievements'),
    path('api/leaderboard/toggle-opt-in/', views.api_leaderboard_toggle_opt_in, name='api_leaderboard_toggle_opt_in'),

    # Sprint 6: Learning Analytics & Personalized Recommendations
    path('analytics/', views.api_learner_analytics, name='learner_analytics'),
    path('api/analytics/personal/', views.api_learner_analytics, name='api_learner_analytics'),
    path('api/analytics/topics/', views.api_topic_performance, name='api_topic_performance'),
    path('api/analytics/courses/<int:course_id>/', views.api_course_analytics, name='api_course_analytics'),
    path('api/recommendations/personalized/', views.api_personalized_recommendations, name='api_personalized_recommendations'),

    # Personal Learning Notes System
    path('notes/', views.my_notes, name='my_notes'),
    path('notes/create/', views.note_create, name='note_create'),
    path('notes/<int:note_id>/', views.note_detail, name='note_detail'),
    path('notes/<int:note_id>/edit/', views.note_edit, name='note_edit'),
    path('notes/<int:note_id>/delete/', views.note_delete, name='note_delete'),
    path('notes/<int:note_id>/to-flashcard/', views.note_to_flashcard, name='note_to_flashcard'),
    path('api/lessons/<int:lesson_id>/notes/', views.api_lesson_notes, name='api_lesson_notes'),

    # Discussions
    path('courses/<slug:course_slug>/discussions/', views.course_discussions, name='course_discussions'),
    path('courses/<slug:course_slug>/discussions/<int:discussion_id>/', views.discussion_detail, name='discussion_detail'),
    path('api/discussions/<int:discussion_id>/vote/', views.api_discussion_vote, name='api_discussion_vote'),
    path('api/discussions/<int:discussion_id>/edit/', views.api_discussion_edit, name='api_discussion_edit'),
    path('api/discussions/<int:discussion_id>/delete/', views.api_discussion_delete, name='api_discussion_delete'),
    path('api/discussions/replies/<int:reply_id>/vote/', views.api_discussion_reply_vote, name='api_discussion_reply_vote'),
    path('api/discussions/replies/<int:reply_id>/accept/', views.api_discussion_accept_answer, name='api_discussion_accept_answer'),
    path('api/discussions/replies/<int:reply_id>/edit/', views.api_discussion_reply_edit, name='api_discussion_reply_edit'),
    path('api/discussions/replies/<int:reply_id>/delete/', views.api_discussion_reply_delete, name='api_discussion_reply_delete'),

    # Learner Assessments & Assignments
    path('courses/<slug:course_slug>/assessments/<int:assessment_id>/', views.take_module_assessment, name='take_module_assessment'),
    path('api/assessments/<int:assessment_id>/submit/', views.api_submit_assessment, name='api_submit_assessment'),
    path('courses/<slug:course_slug>/lessons/<int:lesson_id>/assignment/', views.submit_lesson_assignment, name='submit_lesson_assignment'),
    path('api/lessons/<int:lesson_id>/assignment/submit/', views.api_submit_lesson_assignment, name='api_submit_lesson_assignment'),

    # Basic Quiz & Assignment System (Learner)
    path('quizzes/', views.learner_quiz_list, name='learner_quiz_list'),
    path('quizzes/<int:quiz_id>/', views.learner_quiz_detail, name='learner_quiz_detail'),
    path('quizzes/<int:quiz_id>/take/', views.learner_quiz_take, name='learner_quiz_take'),
    path('quizzes/<int:quiz_id>/attempts/<int:attempt_id>/result/', views.learner_quiz_result, name='learner_quiz_result'),
    path('assignments/', views.learner_assignment_list, name='learner_assignment_list'),
    path('assignments/<int:assignment_id>/', views.learner_assignment_detail, name='learner_assignment_detail'),
    path('assignments/<int:assignment_id>/submit/', views.learner_assignment_submit, name='learner_assignment_submit'),
    path('assignments/<int:assignment_id>/result/', views.learner_assignment_result, name='learner_assignment_result'),

    # Sprint 7: Community, Peer Learning, Portfolio, Moderation & Certificates
    path('api/reports/submit/', views.api_report_content, name='api_report_content'),
    path('api/portfolio/projects/', views.api_learner_projects, name='api_learner_projects'),
    path('api/profile/privacy/', views.api_learner_profile_privacy, name='api_learner_profile_privacy'),
    path('api/peer-review/assignments/<int:assignment_id>/', views.api_peer_review_assignment_detail, name='api_peer_review_assignment_detail'),
    path('api/peer-review/assignments/<int:assignment_id>/submit/', views.api_peer_review_submit, name='api_peer_review_submit'),
    path('api/peer-review/submissions/<int:submission_id>/evaluate/', views.api_peer_review_evaluate, name='api_peer_review_evaluate'),
    path('api/courses/<int:course_id>/certificate/issue/', views.api_certificate_issue, name='api_certificate_issue'),

    # Course Reviews
    path('courses/<slug:course_slug>/review/', views.api_course_review, name='api_course_review'),

    # Study Groups
    path('courses/<slug:course_slug>/study-groups/', views.study_group_list, name='study_group_list'),
    path('courses/<slug:course_slug>/study-groups/<int:group_id>/', views.study_group_detail, name='study_group_detail'),

    # Frontend pages backed by the JSON APIs above (see page_views.py)
    path('planner/', page_views.planner_page, name='planner'),
    path('planner/history/', views.planner_history_view, name='planner_history'),
    path('leaderboard/', page_views.leaderboard_page, name='leaderboard'),
    path('flashcards/', page_views.flashcards_page, name='flashcards'),
    path('flashcards/personal/create/', page_views.personal_flashcard_create, name='personal_flashcard_create'),
    path('mastery/', page_views.mastery_page, name='mastery'),
    path('certificates/', page_views.certificates_page, name='certificates'),
    path('peer-review/', page_views.peer_review_page, name='peer_review'),
    path('practice/history/', page_views.practice_history_page, name='practice_history'),
    path('api/flashcards/<int:card_id>/review/', views.api_flashcard_review, name='api_flashcard_review'),
    path('api/flashcards/<int:card_id>/update/', page_views.api_flashcard_update, name='api_flashcard_update'),
    path('api/flashcards/<int:card_id>/delete/', page_views.api_flashcard_delete, name='api_flashcard_delete'),
    path('api/flashcards/planner-stats/', views.api_flashcard_planner_stats, name='api_flashcard_planner_stats'),
    path('api/flashcards/create-revision-task/', views.api_flashcard_create_revision_task, name='api_flashcard_create_revision_task'),
    path('api/revision/decks/<int:deck_id>/delete/', page_views.api_flashcard_deck_delete, name='api_flashcard_deck_delete'),
]
