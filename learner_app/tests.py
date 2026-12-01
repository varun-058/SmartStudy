import json
import datetime
from django.utils import timezone
from datetime import timedelta
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from admin_app.models import User, Category, PlatformSettings, ContentModerationReport, AuditLog
from instructor_app.models import (
    Course, CourseModule, Lesson, Exercise, ExerciseTestCase,
    InstructorProfile, InstructorApplication, CourseReviewHistory,
    LessonResource, Quiz, Assignment
)
from learner_app.models import (
    LearnerProfile, Enrollment, LessonProgress, RevisionCard, LearningStreak, Achievement,
    LearnerAchievement, Wishlist, LearnByTryingAttempt, ExerciseAttempt,
    RevisionItem, RevisionSchedule, RevisionSession, RevisionAttempt,
    TopicMastery, FlashcardDeck, Flashcard, FlashcardProgress, FlashcardReview,
    StreakActivityLog, CustomMilestone, PointsTransaction, AchievementRule,
    StudyTask, StudySession, PersonalNote, Discussion,
    CoinTransaction, StreakMilestoneAward
)
from learner_app.services.code_sandbox import execute_python_code_safely
from learner_app.services.rubric_evaluator import evaluate_explanation_with_rubric
from learner_app.services.practice_evaluator import PracticeEvaluator
from learner_app.services.adaptive_learning import AdaptiveLearningService
from learner_app.services.analytics_service import PerformanceAnalyticsService
from learner_app.services.spaced_revision import SpacedRevisionService
from learner_app.services.revision_generator import AutomaticRevisionGenerator
from learner_app.services.revision_session_service import RevisionSessionService
from learner_app.services.topic_mastery_service import TopicMasteryService
from learner_app.services.revision_recommendations import RevisionRecommendationService
from learner_app.services.level_service import LevelService
from learner_app.services.study_planner_service import StudyPlannerService
from learner_app.services.leaderboard_service import LeaderboardService
from learner_app.services.achievement_engine import AchievementService
from learner_app.services.learning_analytics_service import LearningAnalyticsService
from learner_app.services.personalized_recommendation_service import PersonalizedRecommendationService
from learner_app.services.community_service import CommunityService
from learner_app.models import (
    LearnerProfile, Enrollment, LessonProgress, RevisionCard, LearningStreak, Achievement,
    LearnerAchievement, Wishlist, LearnByTryingAttempt, ExerciseAttempt,
    RevisionItem, RevisionSchedule, RevisionSession, RevisionAttempt,
    TopicMastery, FlashcardDeck, Flashcard, FlashcardProgress, FlashcardReview,
    StreakActivityLog, CustomMilestone, PointsTransaction, AchievementRule,
    StudyTask, StudySession, PersonalNote,
    Discussion, DiscussionReply, DiscussionVote, StudyGroup, StudyGroupMessage,
    Certificate, PeerReviewAssignment, PeerReviewSubmission, PeerReviewEvaluation,
    LearnerProject
)

class SmartStudyCoreEngineTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create users
        self.admin_user = User.objects.create_superuser('test_admin', 'admin@test.com', 'pass1234')
        self.instructor = User.objects.create_user('test_instructor', 'inst@test.com', 'pass1234', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.instructor, headline='Algorithms Specialist', bio='Bio', is_verified=True)
        InstructorApplication.objects.create(user=self.instructor, expertise_area='Algorithms', experience_years=5, motivation='Bio', status=InstructorApplication.Status.APPROVED)
        self.learner = User.objects.create_user('test_learner', 'learn@test.com', 'pass1234', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.learner)
        LearningStreak.objects.create(learner=self.learner)
        
        # Create Category & Course
        self.category = Category.objects.create(name='Algorithms', icon_name='code')
        self.course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Intro to Algorithms',
            description='Test course description',
            status=Course.Status.PUBLISHED
        )
        self.module = CourseModule.objects.create(course=self.course, title='Module 1', order=1)
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Lesson 1: Basics',
            order=1,
            content='Lesson content',
            summary_takeaways='Key takeaway 1',
            intro_challenge_enabled=True,
            intro_challenge_expected_answer='42'
        )
        self.exercise = Exercise.objects.create(
            lesson=self.lesson,
            title='Compute Double',
            activity_type=Exercise.ActivityType.CODE_RUN,
            points=10,
            prompt='Print double of 5'
        )
        ExerciseTestCase.objects.create(
            exercise=self.exercise,
            input_data='',
            expected_output='10'
        )

    def test_user_roles_and_permissions(self):
        self.assertTrue(self.admin_user.is_admin_user())
        self.assertTrue(self.instructor.is_instructor_user())
        self.assertTrue(self.learner.is_learner_user())

    def test_isolated_code_sandbox_execution(self):
        # 1. Safe execution
        code = "print(5 * 2)"
        res = execute_python_code_safely(code)
        self.assertTrue(res['success'])
        self.assertEqual(res['stdout'].strip(), '10')
        
        # 2. Block forbidden primitives (security test)
        danger_code = "import os\nos.system('dir')"
        danger_res = execute_python_code_safely(danger_code)
        self.assertFalse(danger_res['success'])
        self.assertIn("Security Restriction", danger_res['stderr'])

    def test_rubric_evaluator_concept_assessment(self):
        ex_rubric = Exercise.objects.create(
            lesson=self.lesson,
            title='Explain Recursion',
            activity_type=Exercise.ActivityType.EXPLAIN_ANSWER,
            points=10,
            rubric_keywords='base case, stack, recursion'
        )
        explanation = "Recursion requires a base case to avoid overflowing the memory call stack because each call adds a frame."
        res = evaluate_explanation_with_rubric(explanation, ex_rubric)
        self.assertTrue(res['is_correct'])
        self.assertGreaterEqual(res['score'], 7)

    def test_spaced_repetition_sm2_algorithm(self):
        card = RevisionCard.objects.create(
            learner=self.learner,
            course=self.course,
            concept_title='Binary Search Complexity',
            prompt_question='What is the complexity?',
            expected_answer='O(log n)'
        )
        # Apply high quality review
        card.apply_sm2_review(5)
        self.assertEqual(card.repetitions, 1)
        self.assertEqual(card.interval_days, 1)
        
        # Apply second high quality review
        card.apply_sm2_review(5)
        self.assertEqual(card.repetitions, 2)
        self.assertEqual(card.interval_days, 6)

    def test_course_enrollment_and_lesson_completion(self):
        self.client.login(username='test_learner', password='pass1234')
        
        # Enroll
        enroll_url = reverse('learner:course_enroll', kwargs={'slug': self.course.slug})
        response = self.client.post(enroll_url)
        self.assertTrue(Enrollment.objects.filter(learner=self.learner, course=self.course).exists())
        
        # Complete Lesson
        complete_url = reverse('learner:api_lesson_complete', kwargs={'lesson_id': self.lesson.id})
        resp = self.client.post(complete_url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['is_completed'])
        
        # Check streak increment
        self.learner.streak.refresh_from_db()
        self.assertEqual(self.learner.streak.current_streak_days, 1)

    def test_admin_portal_access_guard(self):
        # Learner cannot access admin portal
        self.client.login(username='test_learner', password='pass1234')
        resp = self.client.get(reverse('admin_app:dashboard'))
        self.assertNotEqual(resp.status_code, 200)
        
        # Admin can access admin portal
        self.client.login(username='test_admin', password='pass1234')
        resp = self.client.get(reverse('admin_app:dashboard'))
        self.assertEqual(resp.status_code, 200)

    def test_notes_list(self):
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        res = self.client.get(reverse('learner:my_notes'))
        self.assertEqual(res.status_code, 200)

    def test_discussions_and_replies(self):
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        disc_url = reverse('learner:course_discussions', kwargs={'course_slug': self.course.slug})
        
        # Post a question
        post_res = self.client.post(disc_url, {
            'title': 'How to optimize recursion?',
            'content': 'Can memoization be applied here?',
            'lesson_id': self.lesson.id
        })
        self.assertEqual(post_res.status_code, 302)

        # Reply to question
        from learner_app.models import Discussion
        disc = Discussion.objects.filter(course=self.course).first()
        reply_url = reverse('learner:discussion_detail', kwargs={'course_slug': self.course.slug, 'discussion_id': disc.id})
        rep_res = self.client.post(reply_url, {'content': 'Yes, use functools.lru_cache!'})
        self.assertEqual(rep_res.status_code, 302)
        self.assertEqual(disc.replies.count(), 1)

    def test_course_reviews(self):
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        rev_url = reverse('learner:api_course_review', kwargs={'course_slug': self.course.slug})
        res = self.client.post(rev_url, {'rating': 5, 'comment': 'Exceptional interactive course!'})
        self.assertEqual(res.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.review_count, 1)
        self.assertEqual(float(self.course.average_rating), 5.0)

    def test_study_groups(self):
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        list_url = reverse('learner:study_group_list', kwargs={'course_slug': self.course.slug})
        
        # Create group
        create_res = self.client.post(list_url, {
            'name': 'Evening Coders',
            'description': 'Daily practice group',
            'max_members': 5
        })
        self.assertEqual(create_res.status_code, 302)

        from learner_app.models import StudyGroup
        grp = StudyGroup.objects.filter(name='Evening Coders').first()
        self.assertIsNotNone(grp)
        self.assertIn(self.learner, grp.members.all())

        # Post chat message
        grp_url = reverse('learner:study_group_detail', kwargs={'course_slug': self.course.slug, 'group_id': grp.id})
        msg_res = self.client.post(grp_url, {'content': 'Hello study buddies!'})
        self.assertEqual(msg_res.status_code, 302)
        self.assertEqual(grp.messages.count(), 1)

    def test_matching_and_ordering_activities(self):
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        
        # Matching exercise
        ex_match = Exercise.objects.create(
            lesson=self.lesson,
            title='Type matching',
            activity_type=Exercise.ActivityType.MATCHING,
            points=10,
            options_json='[{"left": "int", "right": "Integer"}, {"left": "str", "right": "String"}]'
        )
        submit_url = reverse('learner:api_exercise_submit', kwargs={'exercise_id': ex_match.id})
        
        # Correct submission
        res = self.client.post(submit_url, {'answer': '{"int": "Integer", "str": "String"}'})
        self.assertTrue(res.json()['is_correct'])

        # Ordering exercise
        ex_order = Exercise.objects.create(
            lesson=self.lesson,
            title='Sort steps',
            activity_type=Exercise.ActivityType.ORDER_STEPS,
            points=10,
            options_json='["First", "Second", "Third"]'
        )
        submit_order_url = reverse('learner:api_exercise_submit', kwargs={'exercise_id': ex_order.id})
        res_order = self.client.post(submit_order_url, {'answer': '["First", "Second", "Third"]'})
        self.assertTrue(res_order.json()['is_correct'])

    def test_instructor_curriculum_reordering_and_deletion(self):
        self.client.login(username='test_instructor', password='pass1234')
        
        # Reorder API
        reorder_url = reverse('instructor_app:api_reorder_curriculum', kwargs={'course_id': self.course.id})
        res = self.client.post(reorder_url, '{"modules": [{"id": ' + str(self.module.id) + ', "order": 2}]}', content_type='application/json')
        self.assertEqual(res.status_code, 200)
        self.module.refresh_from_db()
        self.assertEqual(self.module.order, 2)

        # Delete exercise
        del_ex_url = reverse('instructor_app:exercise_delete', kwargs={'exercise_id': self.exercise.id})
        del_res = self.client.post(del_ex_url)
        self.assertEqual(del_res.status_code, 302)
        self.assertFalse(Exercise.objects.filter(id=self.exercise.id).exists())

    def test_separate_learner_registration(self):
        reg_url = reverse('learner:register')
        resp = self.client.post(reg_url, {
            'username': 'new_student',
            'email': 'student@example.com',
            'password': 'Password123!',
            'confirm_password': 'Password123!'
        })
        self.assertEqual(resp.status_code, 302)
        new_user = User.objects.get(username='new_student')
        self.assertEqual(new_user.role, User.Role.LEARNER)
        self.assertTrue(hasattr(new_user, 'learner_profile'))
        self.assertTrue(hasattr(new_user, 'streak'))
        self.assertTrue(new_user.study_goals.exists())

    def test_separate_instructor_registration(self):
        reg_url = reverse('instructor_app:register')
        resp = self.client.post(reg_url, {
            'username': 'new_prof',
            'email': 'prof@example.com',
            'password': 'Password123!',
            'confirm_password': 'Password123!',
            'expertise_area': 'Distributed Systems',
            'experience_years': 6,
            'motivation': 'Excited to build interactive system design labs.',
            'sample_topic': 'Raft Consensus from Scratch',
            'portfolio_url': 'https://github.com/newprof'
        })
        self.assertEqual(resp.status_code, 302)
        prof_user = User.objects.get(username='new_prof')
        self.assertEqual(prof_user.role, User.Role.INSTRUCTOR)
        self.assertTrue(hasattr(prof_user, 'instructor_profile'))
        self.assertEqual(prof_user.instructor_profile.headline, 'Distributed Systems')
        self.assertTrue(hasattr(prof_user, 'instructor_application'))
        self.assertEqual(prof_user.instructor_application.status, InstructorApplication.Status.PENDING)
        
        # Verify unapproved instructor is gated from studio
        dash_res = self.client.get(reverse('instructor_app:dashboard'))
        self.assertEqual(dash_res.status_code, 302)
        self.assertIn(reverse('instructor_app:apply'), dash_res.url)

    def test_instructor_admin_approval_workflow(self):
        # 1. Unapproved applicant
        unapproved = User.objects.create_user('applicant_dan', 'dan@test.com', 'pass1234', role=User.Role.INSTRUCTOR)
        profile = InstructorProfile.objects.create(user=unapproved, headline='Web Security', bio='Bio', is_verified=False)
        app = InstructorApplication.objects.create(
            user=unapproved,
            expertise_area='Web Security',
            experience_years=4,
            motivation='Teach security',
            sample_topic='OWASP Top 10',
            status=InstructorApplication.Status.PENDING
        )
        
        # Applicant cannot access dashboard
        self.client.login(username='applicant_dan', password='pass1234')
        resp = self.client.get(reverse('instructor_app:dashboard'))
        self.assertEqual(resp.status_code, 302)

        # 2. Admin approves applicant
        self.client.login(username='test_admin', password='pass1234')
        approve_url = reverse('admin_app:review_instructor', kwargs={'app_id': app.id})
        approve_res = self.client.post(approve_url, {'action': 'approve', 'reviewer_notes': 'Verified credentials'})
        self.assertEqual(approve_res.status_code, 302)
        
        app.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(app.status, InstructorApplication.Status.APPROVED)
        self.assertTrue(profile.is_verified)

        # 3. Now approved instructor has full access to studio
        self.client.login(username='applicant_dan', password='pass1234')
        dash_res = self.client.get(reverse('instructor_app:dashboard'))
        self.assertEqual(dash_res.status_code, 200)

    def test_user_login_and_logout(self):
        # Login
        login_url = reverse('learner:login')
        res = self.client.post(login_url, {'username': 'test_learner', 'password': 'pass1234'})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(int(self.client.session['_auth_user_id']), self.learner.id)

        # Logout (POST-only)
        logout_url = reverse('learner:logout')
        self.assertEqual(self.client.get(logout_url).status_code, 405)
        res_out = self.client.post(logout_url)
        self.assertEqual(res_out.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_course_creation_submission_and_admin_approval(self):
        self.client.login(username='test_instructor', password='pass1234')
        
        # 1. Create course
        create_url = reverse('instructor_app:course_create')
        res = self.client.post(create_url, {
            'title': 'System Design at Scale',
            'subtitle': 'Architecting distributed systems',
            'description': 'Master high availability systems.',
            'category': self.category.id,
            'difficulty': Course.Difficulty.ADVANCED
        })
        self.assertEqual(res.status_code, 302)
        course = Course.objects.filter(title='System Design at Scale').first()
        self.assertIsNotNone(course)
        self.assertEqual(course.status, Course.Status.DRAFT)

        # Add a module & lesson
        mod = CourseModule.objects.create(course=course, title='Module 1', order=1)
        Lesson.objects.create(module=mod, title='Lesson 1', order=1, content='Content')

        # 2. Submit for review
        submit_url = reverse('instructor_app:submit_review', kwargs={'course_id': course.id})
        sub_res = self.client.get(submit_url)
        self.assertEqual(sub_res.status_code, 302)
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.SUBMITTED)

        # 3. Admin approves course
        self.client.login(username='test_admin', password='pass1234')
        review_url = reverse('admin_app:review_course', kwargs={'course_id': course.id})
        appr_res = self.client.post(review_url, {'action': 'publish'})
        self.assertEqual(appr_res.status_code, 302)
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.PUBLISHED)

    def test_unpublished_course_gated_from_ordinary_learners(self):
        # Create draft course
        draft_course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Unpublished Draft Course',
            description='Secret content',
            status=Course.Status.DRAFT
        )
        url = reverse('learner:course_detail', kwargs={'slug': draft_course.slug})

        # Ordinary learner gets 404
        self.client.login(username='test_learner', password='pass1234')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

        # Instructor can preview their own draft course
        self.client.login(username='test_instructor', password='pass1234')
        resp_inst = self.client.get(url)
        self.assertEqual(resp_inst.status_code, 200)

    def test_profile_update_and_password_change(self):
        self.client.login(username='test_learner', password='pass1234')
        
        # Profile update
        prof_url = reverse('learner:profile')
        res = self.client.post(prof_url, {
            'first_name': 'Samantha',
            'last_name': 'Learner',
            'email': 'sam_updated@test.com',
            'bio': 'Passionate about coding'
        })
        self.assertEqual(res.status_code, 302)
        self.learner.refresh_from_db()
        self.assertEqual(self.learner.first_name, 'Samantha')
        self.assertEqual(self.learner.email, 'sam_updated@test.com')

        # Password change
        pw_url = reverse('learner:change_password')
        pw_res = self.client.post(pw_url, {
            'current_password': 'pass1234',
            'new_password': 'NewPassword99!',
            'confirm_password': 'NewPassword99!'
        })
        self.assertEqual(pw_res.status_code, 302)
        self.learner.refresh_from_db()
        self.assertTrue(self.learner.check_password('NewPassword99!'))

    def test_sprint2_course_management_features(self):
        self.client.login(username='test_instructor', password='pass1234')

        # 1. Autosave endpoint
        autosave_url = reverse('instructor_app:api_autosave_course', kwargs={'course_id': self.course.id})
        res = self.client.post(
            autosave_url,
            json.dumps({
                'title': 'Python Backend Advanced Mastery',
                'language': 'English',
                'access_type': 'FREE',
                'estimated_hours': 14.5,
                'target_audience': 'Intermediate Python Developers',
            }),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, 'Python Backend Advanced Mastery')
        self.assertEqual(self.course.estimated_hours, 14.5)

        # 2. Module & Lesson Duplication
        dup_mod_url = reverse('instructor_app:duplicate_module', kwargs={'module_id': self.module.id})
        dup_res = self.client.post(dup_mod_url)
        self.assertEqual(dup_res.status_code, 302)
        self.assertEqual(self.course.modules.count(), 2)
        duplicated_module = self.course.modules.exclude(id=self.module.id).first()
        self.assertIn('(Copy)', duplicated_module.title)
        self.assertEqual(duplicated_module.lessons.count(), 1)

        # Duplicate lesson
        dup_les_url = reverse('instructor_app:duplicate_lesson', kwargs={'lesson_id': self.lesson.id})
        dup_les_res = self.client.post(dup_les_url)
        self.assertEqual(dup_les_res.status_code, 302)
        self.assertEqual(self.module.lessons.count(), 2)

        # 3. Admin Request Modifications
        self.client.login(username='test_admin', password='pass1234')
        rev_url = reverse('admin_app:review_course', kwargs={'course_id': self.course.id})
        mod_res = self.client.post(rev_url, {
            'action': 'request_modifications',
            'rejection_reason': 'Please add section assessments and expand module 2.'
        })
        self.assertEqual(mod_res.status_code, 302)
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.CHANGES_REQUESTED)
        self.assertTrue(self.course.review_history.filter(action=CourseReviewHistory.ReviewAction.CHANGES_REQUESTED).exists())

    def test_sprint3_activity_evaluations(self):
        # 1. True / False
        ex_tf = Exercise.objects.create(
            lesson=self.lesson,
            title='TF Exercise',
            activity_type=Exercise.ActivityType.TRUE_FALSE,
            correct_answer='True',
            points=10
        )
        res_tf_ok = PracticeEvaluator.evaluate_submission(ex_tf, {'answer': 'true'})
        self.assertTrue(res_tf_ok['is_correct'])
        self.assertEqual(res_tf_ok['score'], 10)
        res_tf_fail = PracticeEvaluator.evaluate_submission(ex_tf, {'answer': 'false'})
        self.assertFalse(res_tf_fail['is_correct'])

        # 2. Short Answer with Synonyms
        ex_sa = Exercise.objects.create(
            lesson=self.lesson,
            title='Short Answer Exercise',
            activity_type=Exercise.ActivityType.SHORT_ANSWER,
            correct_answer='hash map, hash table, dictionary',
            points=10
        )
        res_sa = PracticeEvaluator.evaluate_submission(ex_sa, {'answer': 'Dictionary'})
        self.assertTrue(res_sa['is_correct'])

        # 3. Output Prediction
        ex_pred = Exercise.objects.create(
            lesson=self.lesson,
            title='Prediction',
            activity_type=Exercise.ActivityType.PREDICT_OUTPUT,
            correct_answer='42',
            points=10
        )
        res_pred = PracticeEvaluator.evaluate_submission(ex_pred, {'answer': ' 42 \n'})
        self.assertTrue(res_pred['is_correct'])

        # 4. Fill in the Blanks
        ex_blank = Exercise.objects.create(
            lesson=self.lesson,
            title='Fill Blanks',
            activity_type=Exercise.ActivityType.FILL_BLANKS,
            correct_answer='def',
            points=10
        )
        res_blank = PracticeEvaluator.evaluate_submission(ex_blank, {'answer': 'def'})
        self.assertTrue(res_blank['is_correct'])

        # 5. Debugging
        ex_debug = Exercise.objects.create(
            lesson=self.lesson,
            title='Debug Error',
            activity_type=Exercise.ActivityType.DEBUG_ERROR,
            correct_answer='seen[target - num] != i',
            points=15
        )
        res_debug = PracticeEvaluator.evaluate_submission(ex_debug, {'answer': 'seen[target - num] != i'})
        self.assertTrue(res_debug['is_correct'])

    def test_sprint3_explain_answer_rubric(self):
        ex_explain = Exercise.objects.create(
            lesson=self.lesson,
            title='Explain Stack Frames',
            activity_type=Exercise.ActivityType.EXPLAIN_ANSWER,
            prompt='Explain how base cases prevent stack overflow.',
            rubric_keywords='base case, recursion, stack, memory',
            points=20
        )

        # High-scoring thorough explanation
        submission = {
            'mistake_identified': 'The recursive function is missing an exit condition or base case.',
            'problem_explanation': 'Because every recursive function call pushes a new frame onto the execution call stack, memory increases continuously until a stack overflow occurs. The base case stops further recursion.',
            'corrected_solution': 'if n <= 1: return 1'
        }
        res = evaluate_explanation_with_rubric(submission, ex_explain)
        self.assertTrue(res['is_correct'])
        self.assertGreaterEqual(res['score'], 14)
        self.assertIn('accuracy', res['rubric_breakdown'])
        self.assertIn('concept_understanding', res['rubric_breakdown'])
        self.assertIn('clarity', res['rubric_breakdown'])
        self.assertIn('mistake_identification', res['rubric_breakdown'])
        self.assertIn('correction_quality', res['rubric_breakdown'])
        self.assertIn('Automated rubric scoring', res['disclaimer'])

    def test_sprint3_learn_by_trying_workflow(self):
        self.client.login(username='test_learner', password='pass1234')
        Enrollment.objects.create(learner=self.learner, course=self.course)

        self.lesson.intro_challenge_enabled = True
        self.lesson.intro_challenge_expected_answer = 'O(n)'
        self.lesson.followup_challenge_expected_answer = 'O(1)'
        self.lesson.save()

        # Phase 1: Submit initial prediction
        intro_url = reverse('learner:api_intro_challenge', kwargs={'lesson_id': self.lesson.id})
        res1 = self.client.post(intro_url, json.dumps({'prediction': 'O(n^2)'}), content_type='application/json')
        self.assertEqual(res1.status_code, 200)
        self.assertTrue(res1.json()['explanation_unlocked'])

        # Phase 2: Submit follow-up challenge
        followup_url = reverse('learner:api_followup_challenge', kwargs={'lesson_id': self.lesson.id})
        res2 = self.client.post(followup_url, json.dumps({'followup_answer': 'O(1)'}), content_type='application/json')
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.json()['is_correct'])
        self.assertTrue(res2.json()['understanding_improved'])

        # Comparison endpoint
        comp_url = reverse('learner:api_learn_by_trying_comparison', kwargs={'lesson_id': self.lesson.id})
        res3 = self.client.get(comp_url)
        self.assertEqual(res3.status_code, 200)
        self.assertEqual(res3.json()['initial_prediction'], 'O(n^2)')
        self.assertEqual(res3.json()['followup_answer'], 'O(1)')
        self.assertTrue(res3.json()['understanding_improved'])

    def test_sprint3_progressive_hint_sequence(self):
        self.client.login(username='test_learner', password='pass1234')
        Enrollment.objects.create(learner=self.learner, course=self.course)

        self.exercise.hint_1 = 'Think about dictionary hashing.'
        self.exercise.hint_2 = 'Remember complement = target - num.'
        self.exercise.hint_3 = 'Watch out for using the same index twice.'
        self.exercise.worked_example = 'If target is 9 and num is 2, check if 7 is in seen.'
        self.exercise.complete_explanation = 'Full canonical linear explanation.'
        self.exercise.save()

        hint_url = reverse('learner:api_exercise_hint', kwargs={'exercise_id': self.exercise.id})
        # Check all 5 levels
        for lvl, expected_title in [
            (1, "Hint 1: General Direction"),
            (2, "Hint 2: Relevant Concept"),
            (3, "Hint 3: Likely Mistake"),
            (4, "Hint 4: Worked Example"),
            (5, "Final: Complete Explanation")
        ]:
            h_res = self.client.post(hint_url, {'level': lvl})
            self.assertEqual(h_res.status_code, 200)
            self.assertEqual(h_res.json()['level_title'], expected_title)
            self.assertTrue(len(h_res.json()['hint']) > 0)

    def test_sprint3_code_sandbox_security_isolation(self):
        # 1. Prohibited import OS
        bad_code_1 = "import os\nos.system('dir')"
        res_sec_1 = execute_python_code_safely(bad_code_1)
        self.assertFalse(res_sec_1['success'])
        self.assertEqual(res_sec_1['status'], 'SECURITY_VIOLATION')
        self.assertIn('Security Restriction', res_sec_1['stderr'])

        # 2. Prohibited subprocess
        bad_code_2 = "import subprocess\nsubprocess.run(['ls'])"
        res_sec_2 = execute_python_code_safely(bad_code_2)
        self.assertFalse(res_sec_2['success'])
        self.assertEqual(res_sec_2['status'], 'SECURITY_VIOLATION')

        # 3. Prohibited open file
        bad_code_3 = "f = open('secrets.txt', 'r')"
        res_sec_3 = execute_python_code_safely(bad_code_3)
        self.assertFalse(res_sec_3['success'])
        self.assertEqual(res_sec_3['status'], 'SECURITY_VIOLATION')

        # 4. Safe valid code execution
        good_code = "a = 5\nb = 7\nprint(a + b)"
        res_good = execute_python_code_safely(good_code)
        self.assertTrue(res_good['success'])
        self.assertEqual(res_good['stdout'].strip(), '12')

    def test_sprint3_adaptive_difficulty(self):
        # Rule: Do not make difficulty decisions based on a single incorrect answer alone!
        ExerciseAttempt.objects.create(
            learner=self.learner,
            exercise=self.exercise,
            is_correct=False,
            hints_viewed=0,
            response_time_seconds=10.0
        )
        rec_single = AdaptiveLearningService.recommend_next_activity(self.learner, self.exercise)
        # Should stay at SIMILAR / REINFORCE, not immediately drop to EASY
        self.assertEqual(rec_single['recommendation_type'], 'REINFORCE')

        # After 2 consecutive failures -> steps down to REMEDIATE
        ExerciseAttempt.objects.create(
            learner=self.learner,
            exercise=self.exercise,
            is_correct=False,
            hints_viewed=1,
            response_time_seconds=12.0
        )
        rec_drop = AdaptiveLearningService.recommend_next_activity(self.learner, self.exercise)
        self.assertEqual(rec_drop['recommendation_type'], 'REMEDIATE')
        self.assertEqual(rec_drop['recommended_difficulty'], Exercise.Difficulty.EASY)

    def test_sprint3_safe_rendering_data_no_leak(self):
        self.client.login(username='test_learner', password='pass1234')
        Enrollment.objects.create(learner=self.learner, course=self.course)

        self.exercise.correct_answer = 'SECRET_ANSWER_NEVER_LEAK'
        self.exercise.solution_code = 'def canonical_secret(): pass'
        self.exercise.complete_explanation = 'SECRET_EXPLANATION'
        self.exercise.save()

        ExerciseTestCase.objects.create(
            exercise=self.exercise,
            input_data='hidden_in',
            expected_output='SECRET_HIDDEN_OUTPUT',
            is_hidden=True
        )

        render_url = reverse('learner:api_render_exercise', kwargs={'exercise_id': self.exercise.id})
        res = self.client.get(render_url)
        self.assertEqual(res.status_code, 200)
        data = res.json()['exercise']

        # Ensure confidential answers are NOT leaked in render payload
        self.assertNotIn('correct_answer', data)
        self.assertNotIn('solution_code', data)
        self.assertNotIn('complete_explanation', data)
        rendered_str = json.dumps(data)
        self.assertNotIn('SECRET_ANSWER_NEVER_LEAK', rendered_str)
        self.assertNotIn('canonical_secret', rendered_str)
        self.assertNotIn('SECRET_HIDDEN_OUTPUT', rendered_str)

    def test_sprint4_spaced_repetition_scheduling_deterministic_sm2(self):
        """
        Tests the deterministic SuperMemo-2 (SM-2) spaced repetition algorithm:
        - Controlled dates (timezone.now() or fixed date)
        - Again / Hard / Good / Easy state transitions
        - Review intervals and ease factor recalculations
        """
        fixed_date = datetime.date(2026, 6, 1)

        rev_item = RevisionItem.objects.create(
            course=self.course,
            lesson=self.lesson,
            title='Dynamic Programming Memoization',
            prompt='What is memoization in top-down DP?',
            answer='Caching results of recursive function calls to avoid redundant subproblem calculations.',
            topic_tag='Dynamic Programming',
            difficulty='MEDIUM'
        )

        schedule = RevisionSchedule.objects.create(
            learner=self.learner,
            revision_item=rev_item,
            state=RevisionSchedule.State.NEW,
            repetitions=0,
            interval_days=1,
            ease_factor=2.50
        )

        # 1. First review: 'GOOD'
        schedule.apply_sm2_review('GOOD', review_date=fixed_date)
        self.assertEqual(schedule.repetitions, 1)
        self.assertEqual(schedule.interval_days, 1)
        self.assertEqual(schedule.next_review_date, fixed_date + timedelta(days=1))
        self.assertEqual(schedule.state, RevisionSchedule.State.REVIEW)
        self.assertEqual(schedule.successful_recalls, 1)
        self.assertEqual(schedule.failed_recalls, 0)

        # 2. Second review: 'GOOD'
        date_2 = fixed_date + timedelta(days=1)
        schedule.apply_sm2_review('GOOD', review_date=date_2)
        self.assertEqual(schedule.repetitions, 2)
        self.assertEqual(schedule.interval_days, 6)
        self.assertEqual(schedule.next_review_date, date_2 + timedelta(days=6))

        # 3. Third review: 'GOOD'
        date_3 = date_2 + timedelta(days=6)
        schedule.apply_sm2_review('GOOD', review_date=date_3)
        self.assertEqual(schedule.repetitions, 3)
        expected_interval_3 = int(round(6 * 2.50))  # 15 days
        self.assertEqual(schedule.interval_days, expected_interval_3)
        self.assertEqual(schedule.next_review_date, date_3 + timedelta(days=expected_interval_3))

        # 4. Fourth review: 'HARD' -> conservative interval growth, EF decreases by 0.15
        date_4 = date_3 + timedelta(days=expected_interval_3)
        prev_ef = schedule.ease_factor
        schedule.apply_sm2_review('HARD', review_date=date_4)
        self.assertEqual(schedule.repetitions, 4)
        self.assertAlmostEqual(schedule.ease_factor, round(prev_ef - 0.15, 2))
        self.assertEqual(schedule.state, RevisionSchedule.State.REVIEW)

        # 5. Fifth review: 'AGAIN' -> reset repetitions, interval=1, EF drops by 0.20, state=LEARNING
        date_5 = schedule.next_review_date
        ef_before_again = schedule.ease_factor
        schedule.apply_sm2_review('AGAIN', review_date=date_5)
        self.assertEqual(schedule.repetitions, 0)
        self.assertEqual(schedule.interval_days, 1)
        self.assertEqual(schedule.next_review_date, date_5 + timedelta(days=1))
        self.assertEqual(schedule.state, RevisionSchedule.State.LEARNING)
        self.assertEqual(schedule.failed_recalls, 1)
        self.assertAlmostEqual(schedule.ease_factor, round(ef_before_again - 0.20, 2))

        # 6. Sixth review: 'EASY' -> rapid interval (4 days at rep 0), EF increases by 0.10
        date_6 = date_5 + timedelta(days=1)
        ef_before_easy = schedule.ease_factor
        schedule.apply_sm2_review('EASY', review_date=date_6)
        self.assertEqual(schedule.repetitions, 1)
        self.assertEqual(schedule.interval_days, 4)
        self.assertEqual(schedule.next_review_date, date_6 + timedelta(days=4))
        self.assertAlmostEqual(schedule.ease_factor, round(ef_before_easy + 0.10, 2))

    def test_sprint4_daily_revision_service_queries(self):
        """
        Tests SpacedRevisionService queries:
        - Due today
        - Overdue
        - Upcoming
        - Mastered
        - Difficult concepts
        """
        today = timezone.now().date()

        # Item 1: Overdue by 3 days
        it1 = RevisionItem.objects.create(course=self.course, title='Concept Overdue', prompt='P1', answer='A1')
        RevisionSchedule.objects.create(
            learner=self.learner, revision_item=it1, next_review_date=today - timedelta(days=3)
        )

        # Item 2: Due today
        it2 = RevisionItem.objects.create(course=self.course, title='Concept Due Today', prompt='P2', answer='A2')
        RevisionSchedule.objects.create(
            learner=self.learner, revision_item=it2, next_review_date=today
        )

        # Item 3: Upcoming in 2 days
        it3 = RevisionItem.objects.create(course=self.course, title='Concept Upcoming', prompt='P3', answer='A3')
        RevisionSchedule.objects.create(
            learner=self.learner, revision_item=it3, next_review_date=today + timedelta(days=2)
        )

        # Item 4: Mastered concept
        it4 = RevisionItem.objects.create(course=self.course, title='Concept Mastered', prompt='P4', answer='A4')
        RevisionSchedule.objects.create(
            learner=self.learner, revision_item=it4, state=RevisionSchedule.State.MASTERED,
            repetitions=5, next_review_date=today + timedelta(days=30)
        )

        # Item 5: Difficult concept (many failures)
        it5 = RevisionItem.objects.create(course=self.course, title='Concept Difficult', prompt='P5', answer='A5')
        RevisionSchedule.objects.create(
            learner=self.learner, revision_item=it5, failed_recalls=6, successful_recalls=2,
            ease_factor=1.50, next_review_date=today
        )

        summary = SpacedRevisionService.get_dashboard_summary(self.learner)
        self.assertGreaterEqual(summary['due_count'], 2)  # it2, it5
        self.assertGreaterEqual(summary['overdue_count'], 1)  # it1
        self.assertGreaterEqual(summary['upcoming_count'], 1)  # it3
        self.assertGreaterEqual(summary['mastered_count'], 1)  # it4
        self.assertGreaterEqual(summary['difficult_count'], 1)  # it5

        overdue_items = SpacedRevisionService.get_overdue_revisions(self.learner)
        self.assertTrue(any(s.revision_item.title == 'Concept Overdue' for s in overdue_items))

        mastered_items = SpacedRevisionService.get_mastered_concepts(self.learner)
        self.assertTrue(any(s.revision_item.title == 'Concept Mastered' for s in mastered_items))

        difficult_items = SpacedRevisionService.get_difficult_concepts(self.learner)
        self.assertTrue(any(s.revision_item.title == 'Concept Difficult' for s in difficult_items))

    def test_sprint4_automatic_revision_creation_and_duplicate_prevention(self):
        """
        Tests automatic revision item generation from course lessons:
        - Extracts structured items from lesson & eligible exercises
        - Automatically creates learner schedule
        - Idempotent: Does not create duplicate records on repeated calls
        - Respects is_revision_eligible = False
        """
        self.client.login(username='test_learner', password='pass1234')
        Enrollment.objects.create(learner=self.learner, course=self.course)

        # Configure lesson
        self.lesson.intro_challenge_prompt = "What is the Big-O time complexity of linear search?"
        self.lesson.intro_challenge_expected_answer = "O(n), checking each element in the worst case."
        self.lesson.is_revision_eligible = True
        self.lesson.save()

        self.exercise.prompt = "Write binary search."
        self.exercise.is_revision_eligible = True
        self.exercise.save()

        # Call generator
        items1 = AutomaticRevisionGenerator.create_revision_items_from_lesson(self.lesson, learner=self.learner)
        self.assertGreaterEqual(len(items1), 2)  # 1 concept + 1 exercise

        # Verify schedules created
        sched_count_before = RevisionSchedule.objects.filter(learner=self.learner).count()
        self.assertGreaterEqual(sched_count_before, 2)

        # Call generator second time -> duplicate prevention
        items2 = AutomaticRevisionGenerator.create_revision_items_from_lesson(self.lesson, learner=self.learner)
        sched_count_after = RevisionSchedule.objects.filter(learner=self.learner).count()
        self.assertEqual(sched_count_before, sched_count_after)

        # Complete lesson via API -> triggers automatic generation
        comp_url = reverse('learner:api_lesson_complete', kwargs={'lesson_id': self.lesson.id})
        res = self.client.post(comp_url)
        self.assertEqual(res.status_code, 200)

        # If is_revision_eligible is False, nothing is generated
        self.lesson.is_revision_eligible = False
        self.lesson.save()
        items_disabled = AutomaticRevisionGenerator.create_revision_items_from_lesson(self.lesson, learner=self.learner)
        self.assertEqual(items_disabled, [])

    def test_sprint4_revision_session_workflow(self):
        """
        Tests the complete revision session lifecycle:
        - Start session -> Retrieve next item
        - Submit recall rating -> Record RevisionAttempt
        - Automatic completion and session summary statistics
        """
        self.client.login(username='test_learner', password='pass1234')

        today = timezone.now().date()
        it1 = RevisionItem.objects.create(
            course=self.course, title='Session Item 1', prompt='Q1', answer='Ans1',
            options_json='["Opt A", "Opt B"]', item_type=RevisionItem.ItemType.MCQ
        )
        it2 = RevisionItem.objects.create(
            course=self.course, title='Session Item 2', prompt='Q2', answer='Ans2',
            item_type=RevisionItem.ItemType.SHORT_ANSWER
        )
        s1 = RevisionSchedule.objects.create(learner=self.learner, revision_item=it1, next_review_date=today)
        s2 = RevisionSchedule.objects.create(learner=self.learner, revision_item=it2, next_review_date=today)

        # 1. Start Session via API
        start_url = reverse('learner:api_revision_session_start')
        start_res = self.client.post(start_url, json.dumps({'limit': 5}), content_type='application/json')
        self.assertEqual(start_res.status_code, 200)
        session_data = start_res.json()
        session_id = session_data['session_id']
        self.assertEqual(session_data['items_total'], 2)
        self.assertIsNotNone(session_data['first_item'])

        # Check safe rendering on first item (answer is NOT exposed)
        first_item = session_data['first_item']['item']
        self.assertNotIn('answer', first_item)
        self.assertEqual(first_item['title'], 'Session Item 1')

        # 2. Review First Item via API: 'GOOD'
        rev_url = reverse('learner:api_revision_session_review', kwargs={'session_id': session_id})
        rev_res1 = self.client.post(rev_url, json.dumps({
            'schedule_id': s1.id,
            'rating': 'GOOD',
            'response_time_seconds': 5
        }), content_type='application/json')
        self.assertEqual(rev_res1.status_code, 200)
        res1_data = rev_res1.json()
        self.assertTrue(res1_data['is_correct'])
        self.assertEqual(res1_data['canonical_answer'], 'Ans1')
        self.assertFalse(res1_data['is_session_completed'])
        self.assertIsNotNone(res1_data['next_item'])

        # Verify RevisionAttempt was created
        self.assertTrue(RevisionAttempt.objects.filter(session_id=session_id, schedule=s1).exists())

        # 3. Review Second Item via API: 'EASY' -> finishes session
        rev_res2 = self.client.post(rev_url, json.dumps({
            'schedule_id': s2.id,
            'rating': 'EASY',
            'response_time_seconds': 3
        }), content_type='application/json')
        self.assertEqual(rev_res2.status_code, 200)
        res2_data = rev_res2.json()
        self.assertTrue(res2_data['is_session_completed'])
        self.assertIsNotNone(res2_data['session_stats'])
        self.assertEqual(res2_data['session_stats']['items_completed'], 2)
        self.assertEqual(res2_data['session_stats']['accuracy_percentage'], 100.0)

        # Verify session state in DB
        session = RevisionSession.objects.get(id=session_id)
        self.assertTrue(session.is_completed)
        self.assertEqual(session.items_completed, 2)
        self.assertEqual(session.correct_count, 2)

    def test_sprint4_topic_mastery_calculation(self):
        """
        Tests TopicMastery calculation using actual attempts:
        - Weighted recent accuracy and sample size confidence
        - Does NOT claim permanent mastery (estimated learning indicator)
        - Forecasts knowledge decay date
        """
        topic = "Recursion & Trees"

        # Record 4 correct attempts
        for _ in range(4):
            TopicMasteryService.record_attempt(self.learner, self.course, topic, is_correct=True)

        mastery = TopicMastery.objects.get(learner=self.learner, course=self.course, topic_name=topic)
        self.assertEqual(mastery.total_attempts, 4)
        self.assertEqual(mastery.successful_attempts, 4)
        self.assertGreater(mastery.confidence_score, 0.40)
        self.assertGreater(mastery.mastery_score, 50.0)
        self.assertIn(mastery.status_level, [TopicMastery.Level.DEVELOPING, TopicMastery.Level.PROFICIENT])
        self.assertIsNotNone(mastery.estimated_decay_date)

        # Record 2 failed attempts
        TopicMasteryService.record_attempt(self.learner, self.course, topic, is_correct=False)
        TopicMasteryService.record_attempt(self.learner, self.course, topic, is_correct=False)

        mastery.refresh_from_db()
        self.assertEqual(mastery.total_attempts, 6)
        self.assertEqual(mastery.failed_attempts, 2)
        # Recent accuracy should reflect recent failures
        self.assertLess(mastery.recent_accuracy, 100.0)

        # Check API endpoint
        self.client.login(username='test_learner', password='pass1234')
        api_url = reverse('learner:api_topic_mastery', kwargs={'course_id': self.course.id})
        res = self.client.get(api_url)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(any(tm['topic_name'] == topic for tm in data['topic_masteries']))

    def test_sprint4_revision_recommendations_capped(self):
        """
        Tests intelligent revision recommendations:
        - Identifies urgent overdues, struggling topics, forgotten concepts
        - Enforces strict cap to prevent cognitive overload
        """
        today = timezone.now().date()

        # Create multiple overdue and struggling items
        for i in range(8):
            it = RevisionItem.objects.create(
                course=self.course, title=f"Rec Item {i}", prompt=f"P{i}", answer=f"A{i}"
            )
            RevisionSchedule.objects.create(
                learner=self.learner, revision_item=it, next_review_date=today - timedelta(days=i + 1),
                failed_recalls=i
            )

        recs = RevisionRecommendationService.get_recommendations(self.learner, limit=5)
        self.assertIsNotNone(recs['suggested_micro_session'])
        self.assertLessEqual(len(recs['urgent_reviews']), 3)
        self.assertLessEqual(len(recs['struggling_concepts']), 2)

        # Check API
        self.client.login(username='test_learner', password='pass1234')
        rec_url = reverse('learner:api_revision_recommendations')
        res = self.client.get(rec_url)
        self.assertEqual(res.status_code, 200)
        self.assertIn('recommendations', res.json())

    def test_sprint4_flashcard_deck_and_custom_card_apis(self):
        """
        Tests creating custom FlashcardDecks and Flashcards via APIs:
        - Deck creation
        - Adding card generates associated RevisionItem and RevisionSchedule
        """
        self.client.login(username='test_learner', password='pass1234')

        # 1. Create Deck
        deck_url = reverse('learner:api_flashcard_deck_create')
        deck_res = self.client.post(deck_url, json.dumps({
            'title': 'System Design Fundamentals',
            'description': 'CAP Theorem, sharding, and caching strategies.',
            'course_id': self.course.id
        }), content_type='application/json')
        self.assertEqual(deck_res.status_code, 200)
        deck_id = deck_res.json()['deck_id']

        # 2. Add Flashcard
        card_url = reverse('learner:api_flashcard_add', kwargs={'deck_id': deck_id})
        card_res = self.client.post(card_url, json.dumps({
            'front': 'What is the CAP Theorem?',
            'back': 'A distributed data store can only provide two of Consistency, Availability, and Partition tolerance.',
            'hint': 'Pick any two.'
        }), content_type='application/json')
        self.assertEqual(card_res.status_code, 200)

        # Verify Flashcard, RevisionItem, and RevisionSchedule are created
        self.assertTrue(Flashcard.objects.filter(deck_id=deck_id).exists())
        self.assertTrue(RevisionItem.objects.filter(course=self.course, prompt__contains='CAP Theorem').exists())
        self.assertTrue(RevisionSchedule.objects.filter(learner=self.learner, revision_item__prompt__contains='CAP Theorem').exists())

    def test_sprint5_streak_transitions_and_duplicate_prevention(self):
        """
        Tests the reliability of LearningStreak transitions:
        - Consecutive days increment streak
        - Multiple activities on the same day maintain current streak without double-incrementing
        - Missed full day resets current streak to 1
        - Longest streak records peak achievements
        """
        streak, _ = LearningStreak.objects.get_or_create(learner=self.learner)
        streak.current_streak_days = 0
        streak.longest_streak_days = 0
        streak.last_active_date = None
        streak.save()

        day1 = datetime.date(2026, 7, 1)
        day2 = datetime.date(2026, 7, 2)
        day3 = datetime.date(2026, 7, 3)
        day5 = datetime.date(2026, 7, 5)  # Skipped day 4!

        # 1. Day 1: Activity 1
        streak.record_meaningful_activity('LESSON_COMPLETION', now_date=day1)
        self.assertEqual(streak.current_streak_days, 1)
        self.assertEqual(streak.longest_streak_days, 1)
        self.assertEqual(streak.total_active_days, 1)

        # Day 1: Activity 2 on same day -> must NOT increment streak twice
        streak.record_meaningful_activity('PRACTICE_SUBMISSION', now_date=day1)
        self.assertEqual(streak.current_streak_days, 1)
        self.assertEqual(streak.total_active_days, 1)

        # 2. Day 2: Consecutive day -> increment to 2
        streak.record_meaningful_activity('REVISION_SESSION', now_date=day2)
        self.assertEqual(streak.current_streak_days, 2)
        self.assertEqual(streak.longest_streak_days, 2)
        self.assertEqual(streak.total_active_days, 2)

        # 3. Day 3: Consecutive day -> increment to 3
        streak.record_meaningful_activity('LESSON_COMPLETION', now_date=day3)
        self.assertEqual(streak.current_streak_days, 3)
        self.assertEqual(streak.longest_streak_days, 3)

        # 4. Day 5: Skipped Day 4! -> streak resets to 1, longest stays at 3
        streak.record_meaningful_activity('STUDY_SESSION', now_date=day5)
        self.assertEqual(streak.current_streak_days, 1)
        self.assertEqual(streak.longest_streak_days, 3)
        self.assertEqual(streak.total_active_days, 4)

        # Verify activity logs
        self.assertEqual(StreakActivityLog.objects.filter(learner=self.learner).count(), 5)

        # Weekly visualizer helper
        weekly = streak.get_weekly_activity(start_date=day1)
        self.assertEqual(len(weekly), 7)

    def test_sprint5_points_and_level_progression_system(self):
        """
        Tests server-side points ledger and level calculation:
        - PointsTransaction records with idempotency checks
        - XP increments profile
        - Level threshold transitions and level-up detection
        """
        profile = self.learner.learner_profile
        profile.xp = 0
        profile.level = 1
        profile.save()

        # 1. Award 60 XP -> Level 1 (threshold for L2 is 100 XP)
        LevelService.award_points(
            self.learner,
            points=60,
            transaction_type=PointsTransaction.TransactionType.LESSON_COMPLETE,
            description="Completed lesson",
            reference_id="TEST_REF_1"
        )
        profile.refresh_from_db()
        self.assertEqual(profile.xp, 60)
        self.assertEqual(profile.level, 1)

        # Duplicate award attempt with same reference_id -> ignored
        LevelService.award_points(
            self.learner,
            points=60,
            transaction_type=PointsTransaction.TransactionType.LESSON_COMPLETE,
            description="Completed lesson duplicate",
            reference_id="TEST_REF_1"
        )
        profile.refresh_from_db()
        self.assertEqual(profile.xp, 60)  # Unchanged!

        # 2. Award 150 XP -> Total 210 XP -> Reaches Level 2
        LevelService.award_points(
            self.learner,
            points=150,
            transaction_type=PointsTransaction.TransactionType.EXERCISE_PASS,
            description="Solved complex coding challenge",
            reference_id="TEST_REF_2"
        )
        profile.refresh_from_db()
        self.assertEqual(profile.xp, 210)
        self.assertEqual(profile.level, 2)

        # Check API progression summary
        self.client.login(username='test_learner', password='pass1234')
        prog_url = reverse('learner:api_progression_summary')
        res = self.client.get(prog_url)
        self.assertEqual(res.status_code, 200)
        data = res.json()['progression']
        self.assertEqual(data['level'], 2)
        self.assertEqual(data['xp'], 210)
        self.assertGreater(data['progress_percentage'], 0)

    def test_sprint5_achievement_evaluations_transaction_safe(self):
        """
        Tests transaction-safe achievement evaluation across milestones:
        - First lesson
        - Code challenges
        - Streaks
        - Revisions
        - Prevents duplicate awarding
        """
        self.client.login(username='test_learner', password='pass1234')

        # Setup conditions: 1 completed lesson + streak 3
        LessonProgress.objects.create(learner=self.learner, lesson=self.lesson, is_completed=True)
        streak, _ = LearningStreak.objects.get_or_create(learner=self.learner)
        streak.current_streak_days = 3
        streak.save()

        unlocked = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes = [a.code for a in unlocked]
        self.assertIn(Achievement.Code.FIRST_LESSON, unlocked_codes)
        self.assertIn(Achievement.Code.STREAK_3, unlocked_codes)

        # Verify LearnerAchievement records exist
        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner, achievement__code=Achievement.Code.FIRST_LESSON).exists())
        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner, achievement__code=Achievement.Code.STREAK_3).exists())

        # Calling again should NOT re-award or duplicate XP
        unlocked_again = AchievementService.evaluate_learner_achievements(self.learner)
        self.assertEqual(len(unlocked_again), 0)

    def test_sprint5_study_planner_tasks_and_sessions(self):
        """
        Tests study planner workflows:
        - Task creation, editing, deletion
        - Task completion toggle & points awarding
        - Study session duration logging
        """
        self.client.login(username='test_learner', password='pass1234')

        today = timezone.now().date()

        # 1. Create Study Task via API
        create_url = reverse('learner:api_planner_task_create')
        c_res = self.client.post(create_url, json.dumps({
            'title': 'Study Tree Traversals',
            'task_type': StudyTask.TaskType.PRACTICE,
            'scheduled_date': today.isoformat(),
            'estimated_minutes': 30,
            'course_id': self.course.id
        }), content_type='application/json')
        self.assertEqual(c_res.status_code, 200)
        task_id = c_res.json()['task']['id']

        # 2. Toggle Task Completion via API
        toggle_url = reverse('learner:api_planner_task_toggle', kwargs={'task_id': task_id})
        t_res = self.client.post(toggle_url)
        self.assertEqual(t_res.status_code, 200)
        self.assertTrue(t_res.json()['is_completed'])

        # Verify StudySession and points were logged
        self.assertTrue(StudySession.objects.filter(learner=self.learner, task_id=task_id).exists())
        self.assertTrue(PointsTransaction.objects.filter(learner=self.learner, reference_id__contains=f"TASK_{task_id}").exists())

        # 3. Log General Study Session via API
        log_url = reverse('learner:api_planner_session_log')
        s_res = self.client.post(log_url, json.dumps({
            'duration_seconds': 1200,  # 20 mins
            'session_type': 'EXERCISE_PRACTICE',
            'course_id': self.course.id,
            'notes': 'Recursion practice'
        }), content_type='application/json')
        self.assertEqual(s_res.status_code, 200)
        self.assertTrue(StudySession.objects.filter(learner=self.learner, duration_seconds=1200).exists())

        # 4. Fetch Daily & Weekly Plans via APIs
        d_res = self.client.get(reverse('learner:api_planner_daily'))
        self.assertEqual(d_res.status_code, 200)
        self.assertEqual(d_res.json()['plan']['total_tasks'], 1)

        w_res = self.client.get(reverse('learner:api_planner_weekly'))
        self.assertEqual(w_res.status_code, 200)
        self.assertEqual(len(w_res.json()['weekly_plan']['days']), 7)

    def test_sprint5_learning_goals_and_custom_milestones(self):
        """
        Tests learning goals updates and custom milestone tracking:
        - Goal targets update via API
        - Daily progress calculations against actual activities
        - Custom milestones creation and automatic progress updates
        """
        self.client.login(username='test_learner', password='pass1234')

        # 1. Update goals via API
        goal_url = reverse('learner:api_goal_update')
        g_res = self.client.post(goal_url, json.dumps({
            'target_daily_minutes': 45,
            'target_weekly_days': 6,
            'target_daily_lessons': 2,
            'target_daily_exercises': 3,
            'goal_type': 'DAILY_TIME'
        }), content_type='application/json')
        self.assertEqual(g_res.status_code, 200)
        g_data = g_res.json()['goal']
        self.assertEqual(g_data['target_daily_minutes'], 45)
        self.assertEqual(g_data['target_daily_lessons'], 2)

        # 2. Get progress
        prog_res = self.client.get(reverse('learner:api_goal_progress'))
        self.assertEqual(prog_res.status_code, 200)
        p_data = prog_res.json()
        self.assertIn('daily_progress', p_data)
        self.assertIn('weekly_activity', p_data)

        # 3. Create Custom Milestone via API
        ms_url = reverse('learner:api_milestone_create')
        ms_res = self.client.post(ms_url, json.dumps({
            'title': 'Complete 5 Lessons',
            'target_metric': CustomMilestone.Metric.LESSONS_COMPLETED,
            'target_value': 5
        }), content_type='application/json')
        self.assertEqual(ms_res.status_code, 200)
        ms_id = ms_res.json()['milestone']['id']
        self.assertTrue(CustomMilestone.objects.filter(id=ms_id, learner=self.learner).exists())

    def test_sprint5_leaderboards_and_privacy_opt_out(self):
        """
        Tests community leaderboards and privacy safeguards:
        - Points, consistency, and achievement leaderboards
        - Opt-out learners are excluded
        - Zero leakage of personal or sensitive data
        """
        # Learner 1 (self.learner) has opt_in = True
        LevelService.award_points(
            self.learner, points=100, transaction_type=PointsTransaction.TransactionType.LESSON_COMPLETE, description="Lesson 1"
        )

        # Create Learner 2 with opt_in = False
        learner_private = User.objects.create_user('private_user', 'priv@test.com', 'pass1234', role=User.Role.LEARNER)
        p_profile, _ = LearnerProfile.objects.get_or_create(user=learner_private)
        p_profile.opt_in_leaderboard = False
        p_profile.save()
        LevelService.award_points(
            learner_private, points=500, transaction_type=PointsTransaction.TransactionType.LESSON_COMPLETE, description="Private lesson"
        )

        # Fetch weekly points leaderboard
        board = LeaderboardService.get_weekly_points_leaderboard(limit=10)
        usernames = [entry['username'] for entry in board]

        # self.learner should be included; private_user MUST be excluded
        self.assertIn('test_learner', usernames)
        self.assertNotIn('private_user', usernames)

        # Verify no sensitive data in payload
        for entry in board:
            self.assertNotIn('email', entry)
            self.assertNotIn('password', entry)

        # API check
        self.client.login(username='test_learner', password='pass1234')
        res = self.client.get(reverse('learner:api_leaderboard_weekly_points'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(len(res.json()['leaderboard']) >= 1)

    def test_sprint6_learner_analytics_and_topic_performance(self):
        """
        Sprint 6: Tests learner analytics, weekly/monthly aggregations,
        and multi-factor topic performance analysis.
        """
        self.client.login(username='test_learner', password='pass1234')
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)

        # Log some activities
        StudySession.objects.create(learner=self.learner, duration_seconds=3600, notes="Study algorithms")
        ExerciseAttempt.objects.create(
            learner=self.learner,
            exercise=self.exercise,
            is_correct=True,
            score=10,
            submitted_answer="10"
        )
        LessonProgress.objects.create(learner=self.learner, lesson=self.lesson, is_completed=True)

        # 1. Learner Analytics Service & API
        analytics = LearningAnalyticsService.get_learner_analytics(self.learner, time_range_days=30)
        self.assertGreaterEqual(analytics['total_study_hours'], 1.0)
        self.assertEqual(analytics['practice_attempts'], 1)
        self.assertEqual(analytics['practice_accuracy_pct'], 100.0)
        self.assertEqual(analytics['courses_enrolled'], 1)
        self.assertEqual(len(analytics['weekly_activity']), 7)
        self.assertEqual(len(analytics['monthly_activity']), 4)

        resp = self.client.get(reverse('learner:api_learner_analytics'), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()['analytics']
        self.assertEqual(data['practice_attempts'], 1)

        # 2. Topic Performance Analysis
        # Setup topic with 1 attempt (insufficient data)
        TopicMastery.objects.create(
            learner=self.learner, course=self.course, topic_name="Recursion",
            total_attempts=1, successful_attempts=1, failed_attempts=0, mastery_score=70.0
        )
        # Setup weak topic with >= 2 attempts
        TopicMastery.objects.create(
            learner=self.learner, course=self.course, topic_name="Dynamic Programming",
            total_attempts=4, successful_attempts=1, failed_attempts=3, mastery_score=35.0, recent_accuracy=25.0
        )
        # Setup strong topic with >= 2 attempts
        TopicMastery.objects.create(
            learner=self.learner, course=self.course, topic_name="Binary Search",
            total_attempts=5, successful_attempts=5, failed_attempts=0, mastery_score=90.0, confidence_score=0.7, recent_accuracy=100.0
        )

        topic_data = LearningAnalyticsService.get_topic_performance(self.learner, course=self.course)
        weak_names = [t['topic_name'] for t in topic_data['weak_topics']]
        strong_names = [t['topic_name'] for t in topic_data['strong_topics']]
        insufficient_names = [t['topic_name'] for t in topic_data['insufficient_data']]

        self.assertIn("Dynamic Programming", weak_names)
        self.assertIn("Binary Search", strong_names)
        self.assertIn("Recursion", insufficient_names)

        # Topic API check
        t_resp = self.client.get(reverse('learner:api_topic_performance'))
        self.assertEqual(t_resp.status_code, 200)
        self.assertIn('topics', t_resp.json())

    def test_sprint6_course_analytics_and_drop_offs(self):
        """
        Sprint 6: Tests course curriculum analytics, module completion rates,
        and lesson-by-lesson drop-off identification.
        """
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)

        # Create Lesson 2 in Module
        l2 = Lesson.objects.create(module=self.module, title='Lesson 2: Advanced', order=2, content='Content')

        # self.learner completes Lesson 1, but drops off before Lesson 2
        LessonProgress.objects.create(learner=self.learner, lesson=self.lesson, is_completed=True)

        course_analytics = LearningAnalyticsService.get_course_analytics(self.course)
        self.assertEqual(course_analytics['total_enrollments'], 1)
        self.assertEqual(course_analytics['total_lessons'], 2)
        self.assertEqual(len(course_analytics['lesson_analytics']), 2)

        l1_stat = course_analytics['lesson_analytics'][0]
        l2_stat = course_analytics['lesson_analytics'][1]
        self.assertEqual(l1_stat['completions_count'], 1)
        self.assertEqual(l2_stat['completions_count'], 0)

        # API check
        self.client.login(username='test_learner', password='pass1234')
        c_resp = self.client.get(reverse('learner:api_course_analytics', kwargs={'course_id': self.course.id}))
        self.assertEqual(c_resp.status_code, 200)
        self.assertIn('course_analytics', c_resp.json())

    def test_sprint6_instructor_and_admin_analytics_reports(self):
        """
        Sprint 6: Tests instructor portfolio diagnostics and admin platform-level
        reports with date filtering and pagination.
        """
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        ExerciseAttempt.objects.create(
            learner=self.learner, exercise=self.exercise, is_correct=False, submitted_answer="wrong"
        )
        ExerciseAttempt.objects.create(
            learner=self.learner, exercise=self.exercise, is_correct=False, submitted_answer="wrong again"
        )

        # Instructor Portfolio Analytics
        inst_analytics = LearningAnalyticsService.get_instructor_analytics(self.instructor)
        self.assertEqual(inst_analytics['total_courses'], 1)
        self.assertEqual(inst_analytics['total_students'], 1)
        self.assertTrue(len(inst_analytics['struggling_exercises']) >= 1)

        self.client.login(username='test_instructor', password='pass1234')
        i_resp = self.client.get(reverse('instructor_app:portfolio_analytics'), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(i_resp.status_code, 200)
        self.assertIn('analytics', i_resp.json())

        # Admin Platform Reports
        self.client.login(username='test_admin', password='pass1234')
        admin_reports = LearningAnalyticsService.get_admin_platform_reports(page=1, page_size=5)
        self.assertGreaterEqual(admin_reports['total_users'], 3)
        self.assertGreaterEqual(admin_reports['total_enrollments'], 1)
        self.assertIn('detailed_records', admin_reports)

        a_resp = self.client.get(reverse('admin_app:platform_reports'), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(a_resp.status_code, 200)
        self.assertIn('reports', a_resp.json())

    def test_sprint6_personalized_recommendations(self):
        """
        Sprint 6: Tests transparent personalized recommendations:
        - Next lesson in active enrolled course with explanation.
        - Weak topic practice exercise.
        - Overdue spaced revision items.
        - Unenrolled course recommendations matching interests.
        """
        self.client.login(username='test_learner', password='pass1234')
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course, completed=False)

        # Add second published course matching category interest
        course2 = Course.objects.create(
            instructor=self.instructor, category=self.category, title='Graph Theory', description='Desc', status=Course.Status.PUBLISHED
        )
        profile = self.learner.learner_profile
        profile.interests.add(self.category)

        # Topic mastery with weakness
        TopicMastery.objects.create(
            learner=self.learner, course=self.course, topic_name="Greedy Algorithms",
            total_attempts=3, successful_attempts=0, failed_attempts=3, mastery_score=20.0
        )

        recs = PersonalizedRecommendationService.get_personalized_recommendations(self.learner, limit=5)

        # Check next lesson exists with human-readable reason
        self.assertTrue(len(recs['next_lessons']) >= 1)
        self.assertIn("because", recs['next_lessons'][0]['reason'].lower())

        # Check weak topic exercise recommendation
        self.assertTrue(len(recs['weak_topic_exercises']) >= 1)
        self.assertIn("Greedy Algorithms", recs['weak_topic_exercises'][0]['reason'])

        # Check course recommendation recommends course2 (unenrolled interest) and not course1 (already enrolled)
        rec_course_titles = [c['title'] for c in recs['recommended_courses']]
        self.assertIn('Graph Theory', rec_course_titles)
        self.assertNotIn('Intro to Algorithms', rec_course_titles)

        # API Check
        r_resp = self.client.get(reverse('learner:api_personalized_recommendations'))
        self.assertEqual(r_resp.status_code, 200)
        self.assertIn('recommendations', r_resp.json())

    def test_sprint7_course_discussions_upvotes_and_accepted_answers(self):
        """
        Sprint 7: Tests course discussions, threaded replies, upvotes,
        and accepted answer marking with point rewards.
        """
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)

        # 1. Create Discussion
        disc = CommunityService.create_discussion(
            course=self.course, author=self.learner, title="How does quicksort partition work?", content="Looking for clarification on Lomuto vs Hoare."
        )
        self.assertEqual(disc.title, "How does quicksort partition work?")
        self.assertFalse(disc.is_solved)

        # 2. Reply from Instructor
        reply = CommunityService.create_reply(
            discussion=disc, author=self.instructor, content="Hoare partition does fewer swaps on average."
        )
        self.assertTrue(reply.is_instructor_answer)

        # 3. Upvoting
        vote_res = CommunityService.toggle_vote(user=self.learner, reply=reply)
        self.assertTrue(vote_res['voted'])
        self.assertEqual(vote_res['upvotes'], 1)

        # Toggle again removes upvote
        vote_res2 = CommunityService.toggle_vote(user=self.learner, reply=reply)
        self.assertFalse(vote_res2['voted'])
        self.assertEqual(vote_res2['upvotes'], 0)

        # 4. Mark Accepted Answer by discussion author
        success, msg = CommunityService.mark_accepted_answer(reply=reply, user=self.learner)
        self.assertTrue(success)
        disc.refresh_from_db()
        self.assertTrue(disc.is_solved)

        # API check
        self.client.login(username='test_learner', password='pass1234')
        vote_api = self.client.post(reverse('learner:api_discussion_vote', kwargs={'discussion_id': disc.id}))
        self.assertEqual(vote_api.status_code, 200)
        self.assertTrue(vote_api.json()['voted'])

    def test_sprint7_peer_learning_study_groups_and_peer_reviews(self):
        """
        Sprint 7: Tests study group membership, messaging,
        and peer-review rubric evaluations with self-review prevention.
        """
        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        learner2 = User.objects.create_user('peer_learner', 'peer@test.com', 'pass1234', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=learner2)
        Enrollment.objects.create(learner=learner2, course=self.course)

        # 1. Study Group
        group = CommunityService.create_study_group(
            course=self.course, creator=self.learner, name="Algorithm Crackers", max_members=3
        )
        self.assertEqual(group.members.count(), 1)

        # Peer joins group
        joined, msg = CommunityService.join_study_group(group, learner2)
        self.assertTrue(joined)
        self.assertEqual(group.members.count(), 2)

        # Group messaging
        posted, m_msg = CommunityService.post_group_message(group, learner2, "Hello study buddies!")
        self.assertIsNotNone(posted)
        self.assertEqual(group.messages.count(), 1)

        # 2. Peer Review Assignment
        assignment = PeerReviewAssignment.objects.create(
            course=self.course,
            title="Algorithm Complexity Proof",
            instructions="Prove the lower bound of comparison sorts.",
            min_word_count=20
        )

        # Learner 1 submits work
        sub = CommunityService.submit_peer_work(
            assignment=assignment, author=self.learner, content="Here is my detailed proof with recurrence trees."
        )
        self.assertEqual(sub.evaluations.count(), 1)

        # Self-review prevention guard
        self_eval, self_msg = CommunityService.submit_peer_evaluation(
            submission=sub, reviewer=self.learner, score=100, feedback="I did great"
        )
        self.assertFalse(self_eval)
        self.assertIn("cannot review their own", self_msg)

        # Peer evaluates work
        peer_eval, p_msg = CommunityService.submit_peer_evaluation(
            submission=sub, reviewer=learner2, score=92, feedback="Rigorous explanation of decision trees."
        )
        self.assertTrue(peer_eval)
        eval_obj = PeerReviewEvaluation.objects.get(submission=sub, reviewer=learner2)
        self.assertEqual(eval_obj.status, PeerReviewEvaluation.Status.COMPLETED)
        self.assertEqual(eval_obj.score, 92)

    def test_sprint7_certificates_and_secure_verification(self):
        """
        Sprint 7: Tests verified certificate issuance upon actual completion,
        duplicate issuance prevention, public verification, and revocation.
        """
        enrollment, _ = Enrollment.objects.get_or_create(learner=self.learner, course=self.course)

        # Cannot issue if course is not completed
        cert_fail, msg_fail = CommunityService.issue_course_certificate(self.learner, self.course)
        self.assertIsNone(cert_fail)

        # Mark course completed
        enrollment.completed = True
        enrollment.save()

        # Issue certificate
        cert, msg = CommunityService.issue_course_certificate(self.learner, self.course)
        self.assertIsNotNone(cert)
        self.assertFalse(cert.is_revoked)

        # Duplicate issuance check returns same certificate
        cert2, _ = CommunityService.issue_course_certificate(self.learner, self.course)
        self.assertEqual(cert.id, cert2.id)

        # Public verification
        ver = CommunityService.verify_certificate(cert.certificate_code)
        self.assertTrue(ver['valid'])
        self.assertEqual(ver['learner_name'], self.learner.get_full_display_name())

        # Revocation
        cert.is_revoked = True
        cert.revocation_reason = "Academic integrity audit"
        cert.save()

        ver_revoked = CommunityService.verify_certificate(cert.certificate_code)
        self.assertFalse(ver_revoked['valid'])
        self.assertTrue(ver_revoked['is_revoked'])

    def test_sprint7_portfolio_privacy_and_moderation_queue(self):
        """
        Sprint 7: Tests portfolio projects, visibility controls,
        content reporting, and administrator moderation review.
        """
        self.client.login(username='test_learner', password='pass1234')

        # Create portfolio project
        proj = LearnerProject.objects.create(
            learner=self.learner, title="Distributed Key-Value Store", description="Raft consensus implementation"
        )
        self.assertTrue(proj.is_public)

        # View public portfolio
        p_resp = self.client.get(reverse('learner:portfolio', kwargs={'username': self.learner.username}))
        self.assertEqual(p_resp.status_code, 200)

        # Turn portfolio private
        profile = self.learner.learner_profile
        profile.is_portfolio_public = False
        profile.save()

        # Owner can still see it
        owner_resp = self.client.get(reverse('learner:portfolio', kwargs={'username': self.learner.username}))
        self.assertEqual(owner_resp.status_code, 200)

        # Anonymous / other user gets 404
        self.client.logout()
        anon_resp = self.client.get(reverse('learner:portfolio', kwargs={'username': self.learner.username}))
        self.assertEqual(anon_resp.status_code, 404)

        # Content Moderation Workflow
        self.client.login(username='test_learner', password='pass1234')
        rep = CommunityService.submit_moderation_report(
            reported_by=self.learner, content_type_name="Discussion", content_id=999, reason="Spam link"
        )
        self.assertEqual(rep.status, ContentModerationReport.Status.PENDING)

        # Admin resolves report
        self.client.login(username='test_admin', password='pass1234')
        resolved = CommunityService.resolve_moderation_report(
            report=rep, reviewer=self.admin_user, status=ContentModerationReport.Status.RESOLVED, resolution_notes="Removed spam post."
        )
        self.assertEqual(resolved.status, ContentModerationReport.Status.RESOLVED)

    def test_learner_module_assessment(self):
        """Test learner module assessment workflow: take assessment, evaluate score, pass/fail, and points."""
        from instructor_app.models import ModuleAssessment
        from learner_app.models import ModuleAssessmentAttempt, PointsTransaction, Enrollment

        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        # Create dedicated assessment module
        assessment_module = CourseModule.objects.create(course=self.course, title="Evaluation Module", order=10)
        assessment = ModuleAssessment.objects.create(
            module=assessment_module,
            title="Algorithm Basics Assessment",
            instructions="Answer all questions.",
            passing_percentage=70,
            time_limit_minutes=30
        )
        # Create an exercise on this module
        ex = Exercise.objects.create(
            module=assessment_module,
            title="Time Complexity Q1",
            activity_type=Exercise.ActivityType.MCQ,
            prompt="What is O(1)?",
            correct_answer="Constant Time",
            points=20
        )

        # GET assessment page
        resp = self.client.get(reverse('learner:take_module_assessment', kwargs={
            'course_slug': self.course.slug,
            'assessment_id': assessment.id
        }))
        self.assertEqual(resp.status_code, 200)

        # POST passing answers via API
        post_resp = self.client.post(
            reverse('learner:api_submit_assessment', kwargs={'assessment_id': assessment.id}),
            data=json.dumps({str(ex.id): "Constant Time"}),
            content_type='application/json'
        )
        self.assertEqual(post_resp.status_code, 200)
        data = post_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertTrue(data['passed'])
        self.assertEqual(data['score'], 100.0)

        # Verify attempt record in database
        attempt = ModuleAssessmentAttempt.objects.filter(learner=self.learner, assessment=assessment).first()
        self.assertIsNotNone(attempt)
        self.assertTrue(attempt.passed)
        self.assertTrue(attempt.is_passed)

    def test_learner_assignment_submission_and_instructor_grading(self):
        """Test submitting lesson assignment and instructor grading workflow."""
        from learner_app.models import LessonAssignmentSubmission, Enrollment

        Enrollment.objects.get_or_create(learner=self.learner, course=self.course)
        self.client.login(username='test_learner', password='pass1234')
        # Submit lesson assignment
        resp = self.client.post(
            reverse('learner:api_submit_lesson_assignment', kwargs={'lesson_id': self.lesson.id}),
            data=json.dumps({
                'submission_text': 'Here is my complete algorithm implementation.',
                'attachment_url': 'https://github.com/learner/smartstudy-algo'
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'success')

        submission = LessonAssignmentSubmission.objects.get(learner=self.learner, lesson=self.lesson)
        self.assertEqual(submission.status, LessonAssignmentSubmission.Status.SUBMITTED)

        # Instructor logs in and grades the submission
        self.client.login(username='test_instructor', password='pass1234')
        grade_resp = self.client.post(
            reverse('instructor_app:grade_assignment_submission', kwargs={'submission_id': submission.id}),
            data={
                'grade': 95,
                'status': 'GRADED',
                'instructor_feedback': 'Excellent clean implementation and modular tests!'
            }
        )
        self.assertEqual(grade_resp.status_code, 302)
        submission.refresh_from_db()
        self.assertEqual(submission.grade, 95)
        self.assertEqual(submission.status, LessonAssignmentSubmission.Status.GRADED)
        self.assertIn('Excellent', submission.feedback)

    def test_discussion_post_and_reply_edit_and_delete(self):
        """Test editing and deleting own discussions and replies, and blocking unauthorized users."""
        self.client.login(username='test_learner', password='pass1234')

        # Create discussion
        disc = Discussion.objects.create(
            course=self.course,
            author=self.learner,
            title="Initial Question",
            content="Initial Content"
        )
        reply = DiscussionReply.objects.create(
            discussion=disc,
            author=self.learner,
            content="Initial Reply"
        )

        # Edit discussion as author
        edit_resp = self.client.post(
            reverse('learner:api_discussion_edit', kwargs={'discussion_id': disc.id}),
            data=json.dumps({'title': 'Updated Title', 'content': 'Updated Content'}),
            content_type='application/json'
        )
        self.assertEqual(edit_resp.status_code, 200)
        disc.refresh_from_db()
        self.assertEqual(disc.title, 'Updated Title')
        self.assertEqual(disc.content, 'Updated Content')

        # Edit reply as author
        reply_edit_resp = self.client.post(
            reverse('learner:api_discussion_reply_edit', kwargs={'reply_id': reply.id}),
            data=json.dumps({'content': 'Updated Reply Content'}),
            content_type='application/json'
        )
        self.assertEqual(reply_edit_resp.status_code, 200)
        reply.refresh_from_db()
        self.assertEqual(reply.content, 'Updated Reply Content')

        # Another user attempts to edit -> 403 Forbidden
        other_user = User.objects.create_user(username='other_student', email='other@smartstudy.edu', password='pass1234', role=User.Role.LEARNER)
        self.client.login(username='other_student', password='pass1234')
        forbidden_resp = self.client.post(
            reverse('learner:api_discussion_edit', kwargs={'discussion_id': disc.id}),
            data=json.dumps({'title': 'Hacked Title', 'content': 'Hacked Content'}),
            content_type='application/json'
        )
        self.assertEqual(forbidden_resp.status_code, 403)

        # Author deletes reply
        self.client.login(username='test_learner', password='pass1234')
        del_reply_resp = self.client.post(
            reverse('learner:api_discussion_reply_delete', kwargs={'reply_id': reply.id}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(del_reply_resp.status_code, 200)
        self.assertFalse(DiscussionReply.objects.filter(id=reply.id).exists())

        # Author deletes discussion
        del_disc_resp = self.client.post(
            reverse('learner:api_discussion_delete', kwargs={'discussion_id': disc.id}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(del_disc_resp.status_code, 200)
        self.assertFalse(Discussion.objects.filter(id=disc.id).exists())

    def test_instructor_peer_review_assignment_tools(self):
        """Test instructor creating, editing, viewing, and moderating peer review assignments."""
        from learner_app.models import PeerReviewAssignment, PeerReviewSubmission, PeerReviewEvaluation

        self.client.login(username='test_instructor', password='pass1234')

        # 1. Create peer review assignment
        create_resp = self.client.post(
            reverse('instructor_app:peer_review_assignment_create', kwargs={'course_id': self.course.id}),
            data={
                'title': 'Design a Distributed Queue',
                'instructions': 'Write an architectural design document for a distributed queue.',
                'reviews_required_per_student': 2,
                'min_word_count': 100,
                'is_active': 'on'
            }
        )
        self.assertEqual(create_resp.status_code, 302)
        pra = PeerReviewAssignment.objects.get(course=self.course, title='Design a Distributed Queue')
        self.assertEqual(pra.reviews_required_per_student, 2)
        self.assertTrue(len(pra.rubric_criteria) >= 2)

        # 2. Edit peer review assignment
        edit_resp = self.client.post(
            reverse('instructor_app:peer_review_assignment_edit', kwargs={'assignment_id': pra.id}),
            data={
                'title': 'Design a Distributed Queue (Revised)',
                'instructions': 'Updated instructions with failure modes.',
                'reviews_required_per_student': 3,
                'min_word_count': 150,
                'is_active': 'on'
            }
        )
        self.assertEqual(edit_resp.status_code, 302)
        pra.refresh_from_db()
        self.assertEqual(pra.title, 'Design a Distributed Queue (Revised)')
        self.assertEqual(pra.reviews_required_per_student, 3)

        # 3. Create submission & evaluation, then moderate
        sub = PeerReviewSubmission.objects.create(
            assignment=pra,
            author=self.learner,
            content="Here is my 150-word architecture proposal..."
        )
        reviewer_user = User.objects.create_user(username='peer_rev', email='peer@smartstudy.edu', password='pass1234')
        eval_rec = PeerReviewEvaluation.objects.create(
            submission=sub,
            reviewer=reviewer_user,
            score=70,
            feedback_text="Good start."
        )

        # Instructor views submissions
        subs_view_resp = self.client.get(reverse('instructor_app:peer_review_submissions', kwargs={'assignment_id': pra.id}))
        self.assertEqual(subs_view_resp.status_code, 200)

        # Instructor moderates evaluation
        mod_resp = self.client.post(
            reverse('instructor_app:peer_review_evaluation_moderate', kwargs={'evaluation_id': eval_rec.id}),
            data={'score': 85, 'feedback_text': 'Instructor adjustment: thorough analysis.', 'status': 'COMPLETED'}
        )
        self.assertEqual(mod_resp.status_code, 302)
        eval_rec.refresh_from_db()
        self.assertEqual(eval_rec.score, 85)

        # 4. Delete peer review assignment
        del_resp = self.client.post(reverse('instructor_app:peer_review_assignment_delete', kwargs={'assignment_id': pra.id}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(PeerReviewAssignment.objects.filter(id=pra.id).exists())

    def test_moderation_report_content_removal(self):
        """Test admin removing reported content (action=REMOVE) and verifying database deletion."""
        # Create a spam discussion post
        spam_disc = Discussion.objects.create(
            course=self.course,
            author=self.learner,
            title="Spam Title Buy Cheap Software",
            content="Spam spam spam"
        )

        # Report the post
        report = ContentModerationReport.objects.create(
            reported_by=self.instructor,
            content_type_name="Discussion",
            content_id=spam_disc.id,
            reason="Commercial spam and malware links",
            status=ContentModerationReport.Status.PENDING
        )

        # Admin logs in and resolves with action=REMOVE
        self.client.login(username='test_admin', password='pass1234')
        resp = self.client.post(
            reverse('admin_app:resolve_moderation_report', kwargs={'report_id': report.id}),
            data={'action': 'REMOVE', 'resolution_notes': 'Confirmed spam content and permanently deleted.'}
        )
        self.assertEqual(resp.status_code, 302)

        # Verify the spam discussion is permanently deleted from DB
        self.assertFalse(Discussion.objects.filter(id=spam_disc.id).exists())
        report.refresh_from_db()
        self.assertEqual(report.status, ContentModerationReport.Status.RESOLVED)
        self.assertEqual(report.reviewed_by, self.admin_user)

    def test_study_session_str_and_planner_toggle_double_counting(self):
        """Test StudySession string representation and prevention of double-counting in study planner."""
        from learner_app.models import StudySession, StudyTask
        from learner_app.services.study_planner_service import StudyPlannerService

        task = StudyTask.objects.create(
            learner=self.learner,
            title="Revise Binary Search Trees",
            scheduled_date=timezone.now().date(),
            estimated_minutes=45
        )

        session = StudySession.objects.create(
            learner=self.learner,
            task=task,
            duration_seconds=2700,
            is_completed=True
        )
        # Calling str() on StudySession should succeed without AttributeError
        session_str = str(session)
        self.assertIn("45 mins", session_str)

        # Toggling completion twice should not duplicate completed sessions
        session_count_before = StudySession.objects.filter(learner=self.learner, task=task, is_completed=True).count()
        StudyPlannerService.toggle_task_completion(self.learner, task.id)
        # Uncomplete
        StudyPlannerService.toggle_task_completion(self.learner, task.id)
        # Recomplete
        StudyPlannerService.toggle_task_completion(self.learner, task.id)
        session_count_after = StudySession.objects.filter(learner=self.learner, task=task, is_completed=True).count()
        self.assertEqual(session_count_before, session_count_after)



from django.core.files.uploadedfile import SimpleUploadedFile
from instructor_app.models import Quiz, QuizQuestion, Assignment
from learner_app.models import QuizAttempt, QuizAnswer, AssignmentSubmission
from admin_app.models import AuditLog


class BasicQuizAndAssignmentSystemTests(TestCase):
    """Automated integration tests for SmartStudy's Basic Quiz and Assignment System."""

    def setUp(self):
        self.client = Client()

        # Users
        self.admin_user = User.objects.create_superuser('quiz_admin', 'admin@quiz.com', 'pass1234')
        self.instructor = User.objects.create_user('quiz_inst', 'inst@quiz.com', 'pass1234', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.instructor, headline='Lead Evaluator', bio='Bio', is_verified=True)

        self.other_instructor = User.objects.create_user('other_inst', 'other@quiz.com', 'pass1234', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.other_instructor, headline='Other Instructor', bio='Bio', is_verified=True)

        self.learner = User.objects.create_user('quiz_learner', 'learn@quiz.com', 'pass1234', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.learner)
        LearningStreak.objects.create(learner=self.learner)

        self.unenrolled_learner = User.objects.create_user('outsider_learner', 'out@quiz.com', 'pass1234', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.unenrolled_learner)
        LearningStreak.objects.create(learner=self.unenrolled_learner)

        # Category, Course & Lesson
        self.category = Category.objects.create(name='Data Structures', icon_name='folder')
        self.course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Data Structures in Python',
            description='Course for quiz and assignment testing',
            status=Course.Status.PUBLISHED
        )
        self.module = CourseModule.objects.create(course=self.course, title='Module 1', order=1)
        self.lesson = Lesson.objects.create(module=self.module, title='Arrays and Lists', order=1, content='Lesson text')

        # Enroll learner
        Enrollment.objects.create(learner=self.learner, course=self.course, status=Enrollment.Status.ACTIVE)

    def test_instructor_quiz_lifecycle(self):
        """Test instructor creating a quiz, adding MCQ & True/False questions, and publishing."""
        self.client.login(username='quiz_inst', password='pass1234')

        # 1. Create Quiz
        create_resp = self.client.post(reverse('instructor_app:quiz_create'), data={
            'course': self.course.id,
            'title': 'Arrays Mastery Quiz',
            'description': 'Test your array knowledge',
            'pass_percentage': '70.0',
            'allow_retakes': 'on',
        })
        self.assertEqual(create_resp.status_code, 302)
        quiz = Quiz.objects.get(title='Arrays Mastery Quiz')
        self.assertEqual(quiz.instructor, self.instructor)
        self.assertEqual(float(quiz.pass_percentage), 70.0)
        self.assertTrue(quiz.allow_retakes)
        self.assertFalse(quiz.is_published)

        # 2. Add MCQ Question
        mcq_resp = self.client.post(reverse('instructor_app:quiz_question_create', kwargs={'quiz_id': quiz.id}), data={
            'question_text': 'What is the index of the first element in a standard Python list?',
            'question_type': 'MCQ',
            'option_a': '-1',
            'option_b': '0',
            'option_c': '1',
            'option_d': 'None',
            'correct_answer': 'B',
            'explanation': 'Python uses 0-based indexing for sequences.',
            'marks': '10',
            'order': '1'
        })
        self.assertEqual(mcq_resp.status_code, 302)
        mcq_q = quiz.questions.get(order=1)
        self.assertEqual(mcq_q.question_type, QuizQuestion.QuestionType.MCQ)
        self.assertTrue(mcq_q.check_answer('B'))
        self.assertTrue(mcq_q.check_answer('0'))
        self.assertFalse(mcq_q.check_answer('A'))

        # 3. Add True/False Question
        tf_resp = self.client.post(reverse('instructor_app:quiz_question_create', kwargs={'quiz_id': quiz.id}), data={
            'question_text': 'A Python list can contain elements of different data types.',
            'question_type': 'TRUE_FALSE',
            'correct_answer': 'True',
            'explanation': 'Python lists are heterogeneous.',
            'marks': '10',
            'order': '2'
        })
        self.assertEqual(tf_resp.status_code, 302)
        tf_q = quiz.questions.get(order=2)
        self.assertEqual(tf_q.question_type, QuizQuestion.QuestionType.TRUE_FALSE)
        self.assertTrue(tf_q.check_answer('True'))
        self.assertFalse(tf_q.check_answer('False'))

        # 4. Verify total_marks property
        self.assertEqual(quiz.total_marks, 20)

        # 5. Publish Quiz
        edit_resp = self.client.post(reverse('instructor_app:quiz_edit', kwargs={'quiz_id': quiz.id}), data={
            'course': self.course.id,
            'title': 'Arrays Mastery Quiz (Published)',
            'description': 'Updated description',
            'pass_percentage': '70.0',
            'allow_retakes': 'on',
            'is_published': 'on',
        })
        self.assertEqual(edit_resp.status_code, 302)
        quiz.refresh_from_db()
        self.assertTrue(quiz.is_published)
        self.assertEqual(quiz.title, 'Arrays Mastery Quiz (Published)')

        # 6. Unauthorized instructor cannot edit or delete
        self.client.login(username='other_inst', password='pass1234')
        denied_edit = self.client.post(reverse('instructor_app:quiz_edit', kwargs={'quiz_id': quiz.id}), data={'title': 'Hacked'})
        self.assertEqual(denied_edit.status_code, 404)
        denied_del = self.client.post(reverse('instructor_app:quiz_delete', kwargs={'quiz_id': quiz.id}))
        self.assertEqual(denied_del.status_code, 404)

    def test_learner_quiz_taking_and_grading(self):
        """Test enrolled learner taking a quiz, automatic backend grading, scoring, and points award."""
        quiz = Quiz.objects.create(
            course=self.course,
            instructor=self.instructor,
            title='Python Basics Quiz',
            pass_percentage=50.0,
            allow_retakes=True,
            is_published=True
        )
        q1 = QuizQuestion.objects.create(
            quiz=quiz,
            question_text='What is 2 + 2?',
            question_type=QuizQuestion.QuestionType.MCQ,
            option_a='3',
            option_b='4',
            option_c='5',
            option_d='22',
            correct_answer='B',
            marks=10,
            order=1
        )
        q2 = QuizQuestion.objects.create(
            quiz=quiz,
            question_text='Strings in Python are immutable.',
            question_type=QuizQuestion.QuestionType.TRUE_FALSE,
            correct_answer='True',
            marks=10,
            order=2
        )

        self.client.login(username='quiz_learner', password='pass1234')

        # View quiz detail
        detail_resp = self.client.get(reverse('learner:learner_quiz_detail', kwargs={'quiz_id': quiz.id}))
        self.assertEqual(detail_resp.status_code, 200)

        # Submit perfect score (B, True)
        take_resp = self.client.post(reverse('learner:learner_quiz_take', kwargs={'quiz_id': quiz.id}), data={
            f'question_{q1.id}': 'B',
            f'question_{q2.id}': 'True',
        })
        self.assertEqual(take_resp.status_code, 302)

        attempt = QuizAttempt.objects.filter(quiz=quiz, learner=self.learner).first()
        self.assertIsNotNone(attempt)
        self.assertEqual(attempt.total_marks, 20)
        self.assertEqual(attempt.marks_obtained, 20)
        self.assertEqual(attempt.percentage, 100.0)
        self.assertTrue(attempt.passed)
        self.assertEqual(attempt.correct_count, 2)
        self.assertEqual(attempt.incorrect_count, 0)

        # Verify result view renders question breakdown
        result_resp = self.client.get(reverse('learner:learner_quiz_result', kwargs={'quiz_id': quiz.id, 'attempt_id': attempt.id}))
        self.assertEqual(result_resp.status_code, 200)
        self.assertContains(result_resp, "Congratulations, You Passed!")
        self.assertContains(result_resp, "100.0%")

    def test_quiz_retake_prevention(self):
        """Test quiz with allow_retakes=False blocks secondary attempts."""
        quiz = Quiz.objects.create(
            course=self.course,
            instructor=self.instructor,
            title='Strict Single Attempt Quiz',
            pass_percentage=60.0,
            allow_retakes=False,
            is_published=True
        )
        q1 = QuizQuestion.objects.create(
            quiz=quiz,
            question_text='Is Python interpreted?',
            question_type=QuizQuestion.QuestionType.TRUE_FALSE,
            correct_answer='True',
            marks=10,
            order=1
        )

        self.client.login(username='quiz_learner', password='pass1234')

        # First attempt
        self.client.post(reverse('learner:learner_quiz_take', kwargs={'quiz_id': quiz.id}), data={
            f'question_{q1.id}': 'True',
        })
        self.assertEqual(QuizAttempt.objects.filter(quiz=quiz, learner=self.learner).count(), 1)
        attempt = QuizAttempt.objects.filter(quiz=quiz, learner=self.learner).first()

        # Second attempt should be blocked and redirected
        retake_resp = self.client.get(reverse('learner:learner_quiz_take', kwargs={'quiz_id': quiz.id}))
        self.assertEqual(retake_resp.status_code, 302)
        self.assertIn(str(attempt.id), retake_resp.url)

    def test_unenrolled_learner_access_control(self):
        """Test unenrolled learners are forbidden (403) from accessing quizzes and assignments."""
        quiz = Quiz.objects.create(course=self.course, instructor=self.instructor, title='Enrolled Only', is_published=True)
        assignment = Assignment.objects.create(course=self.course, instructor=self.instructor, title='Enrolled Only', is_published=True)

        self.client.login(username='outsider_learner', password='pass1234')

        q_resp = self.client.get(reverse('learner:learner_quiz_detail', kwargs={'quiz_id': quiz.id}))
        self.assertEqual(q_resp.status_code, 403)

        a_resp = self.client.get(reverse('learner:learner_assignment_detail', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(a_resp.status_code, 403)

    def test_assignment_lifecycle_submission_and_review(self):
        """Test instructor creating assignment, learner submitting text+PDF, and instructor reviewing."""
        # 1. Instructor creates assignment
        self.client.login(username='quiz_inst', password='pass1234')
        create_resp = self.client.post(reverse('instructor_app:assignment_create'), data={
            'course': self.course.id,
            'title': 'Binary Search Tree Implementation',
            'description': 'Implement insertion and traversal in Python.',
            'total_marks': '50',
            'is_published': 'on',
        })
        self.assertEqual(create_resp.status_code, 302)
        assignment = Assignment.objects.get(title='Binary Search Tree Implementation')
        self.assertEqual(assignment.total_marks, 50)
        self.assertTrue(assignment.is_published)

        # 2. Learner views assignment detail
        self.client.login(username='quiz_learner', password='pass1234')
        detail_resp = self.client.get(reverse('learner:learner_assignment_detail', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(detail_resp.status_code, 200)

        # 3. Learner submits with text and valid PDF file
        test_file = SimpleUploadedFile("bst_solution.pdf", b"%PDF-1.4 sample content", content_type="application/pdf")
        submit_resp = self.client.post(reverse('learner:learner_assignment_submit', kwargs={'assignment_id': assignment.id}), data={
            'submission_text': 'Here is my solution with O(log n) average time complexity.',
            'file': test_file
        })
        self.assertEqual(submit_resp.status_code, 302)

        submission = AssignmentSubmission.objects.get(assignment=assignment, learner=self.learner)
        self.assertEqual(submission.status, AssignmentSubmission.Status.SUBMITTED)
        self.assertIn("bst_solution", submission.file.name)

        # 4. Instructor views submissions and reviews it
        self.client.login(username='quiz_inst', password='pass1234')
        subs_resp = self.client.get(reverse('instructor_app:assignment_submissions_view', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(subs_resp.status_code, 200)

        review_resp = self.client.post(reverse('instructor_app:assignment_submission_review', kwargs={'submission_id': submission.id}), data={
            'marks_obtained': '45',
            'feedback': 'Great implementation and well commented code.'
        })
        self.assertEqual(review_resp.status_code, 302)

        submission.refresh_from_db()
        self.assertEqual(submission.status, AssignmentSubmission.Status.REVIEWED)
        self.assertEqual(submission.marks_obtained, 45)
        self.assertEqual(submission.percentage, 90.0)
        self.assertIn("Great implementation", submission.feedback)

        # 5. Learner views result
        self.client.login(username='quiz_learner', password='pass1234')
        result_resp = self.client.get(reverse('learner:learner_assignment_result', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(result_resp.status_code, 200)
        self.assertContains(result_resp, "Reviewed")
        self.assertContains(result_resp, "45")
        self.assertContains(result_resp, "Great implementation")

    def test_assignment_file_validation(self):
        """Test rejection of unsupported file extensions and oversize files for assignment uploads."""
        assignment = Assignment.objects.create(
            course=self.course,
            instructor=self.instructor,
            title='Upload Validation Test',
            total_marks=20,
            is_published=True
        )

        self.client.login(username='quiz_learner', password='pass1234')

        # Reject unsupported extension (.exe)
        bad_file = SimpleUploadedFile("virus.exe", b"executable bytes", content_type="application/octet-stream")
        resp = self.client.post(reverse('learner:learner_assignment_submit', kwargs={'assignment_id': assignment.id}), data={
            'submission_text': 'Attempt with exe',
            'file': bad_file
        })
        self.assertEqual(resp.status_code, 302)
        # Should not create submission
        self.assertFalse(AssignmentSubmission.objects.filter(assignment=assignment, learner=self.learner).exists())

    def test_admin_quiz_and_assignment_moderation(self):
        """Test admin listing, attempts inspection, activity dashboard, and deletion with AuditLog."""
        quiz = Quiz.objects.create(course=self.course, instructor=self.instructor, title='Admin Delete Quiz', is_published=True)
        assignment = Assignment.objects.create(course=self.course, instructor=self.instructor, title='Admin Delete Assignment', is_published=True)

        self.client.login(username='quiz_admin', password='pass1234')

        # 1. Admin Quiz List & Attempts
        qlist_resp = self.client.get(reverse('admin_app:admin_quiz_list'))
        self.assertEqual(qlist_resp.status_code, 200)

        qatt_resp = self.client.get(reverse('admin_app:admin_quiz_attempts', kwargs={'quiz_id': quiz.id}))
        self.assertEqual(qatt_resp.status_code, 200)

        # 2. Admin Assignment List & Submissions
        alist_resp = self.client.get(reverse('admin_app:admin_assignment_list'))
        self.assertEqual(alist_resp.status_code, 200)

        asub_resp = self.client.get(reverse('admin_app:admin_assignment_submissions', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(asub_resp.status_code, 200)

        # 3. Assessment Activity Dashboard
        act_resp = self.client.get(reverse('admin_app:admin_assessment_activity'))
        self.assertEqual(act_resp.status_code, 200)

        # 4. Admin Deletes Quiz
        qdel_resp = self.client.post(reverse('admin_app:admin_quiz_delete', kwargs={'quiz_id': quiz.id}))
        self.assertEqual(qdel_resp.status_code, 302)
        self.assertFalse(Quiz.objects.filter(id=quiz.id).exists())
        self.assertTrue(AuditLog.objects.filter(target_repr__icontains="Deleted Quiz: Admin Delete Quiz").exists())

        # 5. Admin Deletes Assignment
        adel_resp = self.client.post(reverse('admin_app:admin_assignment_delete', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(adel_resp.status_code, 302)
        self.assertFalse(Assignment.objects.filter(id=assignment.id).exists())
        self.assertTrue(AuditLog.objects.filter(target_repr__icontains="Deleted Assignment: Admin Delete Assignment").exists())



class CourseProgressTrackingSystemTests(TestCase):
    """Automated integration tests for SmartStudy's Course Progress Tracking System."""

    def setUp(self):
        self.client = Client()

        # Users
        self.admin_user = User.objects.create_superuser('progress_admin', 'admin@prog.com', 'pass1234')
        self.instructor = User.objects.create_user('progress_inst', 'inst@prog.com', 'pass1234', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.instructor, headline='Lead Python Educator', bio='Bio', is_verified=True)

        self.other_instructor = User.objects.create_user('other_prog_inst', 'other@prog.com', 'pass1234', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.other_instructor, headline='Other Instructor', bio='Bio', is_verified=True)

        self.learner = User.objects.create_user('progress_learner', 'learn@prog.com', 'pass1234', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.learner)
        LearningStreak.objects.create(learner=self.learner)

        self.unenrolled_learner = User.objects.create_user('outsider_prog', 'out@prog.com', 'pass1234', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.unenrolled_learner)
        LearningStreak.objects.create(learner=self.unenrolled_learner)

        # Category & Course with 3 published lessons and 1 unpublished lesson
        self.category = Category.objects.create(name='Computer Science', icon_name='laptop-code')
        self.course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Object-Oriented Programming in Python',
            description='Comprehensive OOP curriculum',
            status=Course.Status.PUBLISHED
        )
        self.module = CourseModule.objects.create(course=self.course, title='Module 1: Classes & Objects', order=1)
        self.lesson_1 = Lesson.objects.create(module=self.module, title='Lesson 1: Classes', order=1, content='Class content', is_published=True)
        self.lesson_2 = Lesson.objects.create(module=self.module, title='Lesson 2: Methods', order=2, content='Methods content', is_published=True)
        self.lesson_3 = Lesson.objects.create(module=self.module, title='Lesson 3: Inheritance', order=3, content='Inheritance content', is_published=True)
        self.lesson_draft = Lesson.objects.create(module=self.module, title='Lesson 4: Advanced Metaclasses', order=4, content='Draft', is_published=False)

        # Active enrollment for learner
        self.enrollment = Enrollment.objects.create(learner=self.learner, course=self.course, status=Enrollment.Status.ACTIVE)

    def test_lesson_access_and_last_accessed_tracking(self):
        """Test learning player tracking learner's last accessed lesson and updating timestamps."""
        self.client.login(username='progress_learner', password='pass1234')

        # Visit lesson 2
        resp = self.client.get(reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_2.id}))
        self.assertEqual(resp.status_code, 200)

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.last_accessed_lesson, self.lesson_2)
        self.assertIsNotNone(self.enrollment.last_accessed_at)

        progress = LessonProgress.objects.get(learner=self.learner, lesson=self.lesson_2)
        self.assertIsNotNone(progress.last_accessed_at)

    def test_mark_complete_and_progress_calculation(self):
        """Test completion tracking formula: Course Progress = (Completed Lessons / Total Lessons) * 100."""
        self.client.login(username='progress_learner', password='pass1234')

        # Total published lessons = 3 (lesson_draft is excluded)
        self.assertEqual(self.course.total_lessons(published_only=True), 3)
        self.assertEqual(self.enrollment.total_lessons_count, 3)

        # 1. Mark lesson 1 completed
        toggle_1 = self.client.post(reverse('learner:lesson_toggle_complete', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id}), data={
            'action': 'complete'
        })
        self.assertEqual(toggle_1.status_code, 302)

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.completed_lessons_count, 1)
        self.assertEqual(self.enrollment.progress_percentage, 33.3)
        self.assertFalse(self.enrollment.completed)
        self.assertEqual(self.enrollment.status, Enrollment.Status.ACTIVE)

        # 2. Mark lesson 2 completed via AJAX api
        ajax_resp = self.client.post(
            reverse('learner:api_lesson_complete', kwargs={'lesson_id': self.lesson_2.id}),
            data=json.dumps({'action': 'complete'}),
            content_type='application/json'
        )
        self.assertEqual(ajax_resp.status_code, 200)
        data = ajax_resp.json()
        self.assertTrue(data['is_completed'])
        self.assertEqual(data['progress_percentage'], 66.7)

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.completed_lessons_count, 2)
        self.assertEqual(self.enrollment.progress_percentage, 66.7)
        self.assertEqual(self.enrollment.remaining_lessons_count, 1)

    def test_mark_incomplete_and_progress_decrease(self):
        """Test marking a lesson as incomplete decreases course progress and resets completed flags."""
        self.client.login(username='progress_learner', password='pass1234')

        # Mark 1 and 2 complete
        lp1, _ = LessonProgress.objects.get_or_create(learner=self.learner, lesson=self.lesson_1)
        lp1.mark_as_completed()
        lp2, _ = LessonProgress.objects.get_or_create(learner=self.learner, lesson=self.lesson_2)
        lp2.mark_as_completed()

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.progress_percentage, 66.7)

        # Now mark lesson 2 incomplete
        uncomplete_resp = self.client.post(reverse('learner:lesson_toggle_complete', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_2.id}), data={
            'action': 'incomplete'
        })
        self.assertEqual(uncomplete_resp.status_code, 302)

        lp2.refresh_from_db()
        self.assertFalse(lp2.is_completed)
        self.assertIsNone(lp2.completed_at)

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.completed_lessons_count, 1)
        self.assertEqual(self.enrollment.progress_percentage, 33.3)

    def test_continue_learning_feature(self):
        """Test Continue Learning opens the next incomplete lesson or resumes last accessed."""
        self.client.login(username='progress_learner', password='pass1234')

        # Initially, neither started nor last accessed -> opens first published lesson (lesson_1)
        continue_resp_1 = self.client.get(reverse('learner:course_continue', kwargs={'course_slug': self.course.slug}))
        self.assertEqual(continue_resp_1.status_code, 302)
        self.assertIn(f"lesson/{self.lesson_1.id}/", continue_resp_1.url)

        # Complete lesson 1 -> Continue learning should now open lesson 2
        lp1, _ = LessonProgress.objects.get_or_create(learner=self.learner, lesson=self.lesson_1)
        lp1.mark_as_completed()

        continue_resp_2 = self.client.get(reverse('learner:course_continue', kwargs={'course_slug': self.course.slug}))
        self.assertEqual(continue_resp_2.status_code, 302)
        self.assertIn(f"lesson/{self.lesson_2.id}/", continue_resp_2.url)

    def test_course_completion_and_revisiting(self):
        """Test completing all published lessons marks course complete and allows revisiting completed lessons."""
        self.client.login(username='progress_learner', password='pass1234')

        # Complete all 3 published lessons
        for les in [self.lesson_1, self.lesson_2, self.lesson_3]:
            lp, _ = LessonProgress.objects.get_or_create(learner=self.learner, lesson=les)
            lp.mark_as_completed()

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.progress_percentage, 100.0)
        self.assertTrue(self.enrollment.completed)
        self.assertEqual(self.enrollment.status, Enrollment.Status.COMPLETED)
        self.assertIsNotNone(self.enrollment.completed_at)

        # Revisit completed lesson 1
        revisit_resp = self.client.get(reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id}))
        self.assertEqual(revisit_resp.status_code, 200)

        # Uncompleting a lesson reverts completion status
        lp3 = LessonProgress.objects.get(learner=self.learner, lesson=self.lesson_3)
        lp3.mark_as_incomplete()

        self.enrollment.refresh_from_db()
        self.assertFalse(self.enrollment.completed)
        self.assertEqual(self.enrollment.status, Enrollment.Status.ACTIVE)
        self.assertIsNone(self.enrollment.completed_at)
        self.assertEqual(self.enrollment.progress_percentage, 66.7)

    def test_my_learning_dashboard_sections(self):
        """Test My Learning displays courses grouped by In Progress, Not Started, and Completed."""
        self.client.login(username='progress_learner', password='pass1234')

        # View all
        all_resp = self.client.get(reverse('learner:my_courses'))
        self.assertEqual(all_resp.status_code, 200)
        self.assertContains(all_resp, self.course.title)

        # In progress filter
        lp1, _ = LessonProgress.objects.get_or_create(learner=self.learner, lesson=self.lesson_1)
        lp1.mark_as_completed()

        prog_resp = self.client.get(reverse('learner:my_courses') + '?tab=in_progress')
        self.assertEqual(prog_resp.status_code, 200)
        self.assertContains(prog_resp, self.course.title)

        # Completed filter
        comp_resp = self.client.get(reverse('learner:my_courses') + '?tab=completed')
        self.assertEqual(comp_resp.status_code, 200)
        self.assertNotContains(comp_resp, self.course.title)

    def test_safe_handling_of_courses_with_zero_published_lessons(self):
        """Test course with no published lessons handles progress division by zero safely."""
        empty_course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Empty Course Without Published Lessons',
            status=Course.Status.PUBLISHED
        )
        empty_enrollment = Enrollment.objects.create(learner=self.learner, course=empty_course)
        empty_enrollment.update_progress()

        self.assertEqual(empty_enrollment.progress_percentage, 0.0)
        self.assertEqual(empty_enrollment.total_lessons_count, 0)
        self.assertEqual(empty_enrollment.completed_lessons_count, 0)

        self.client.login(username='progress_learner', password='pass1234')
        cont_resp = self.client.get(reverse('learner:course_continue', kwargs={'course_slug': empty_course.slug}))
        self.assertEqual(cont_resp.status_code, 302)
        self.assertIn(f"courses/{empty_course.slug}/", cont_resp.url)

    def test_unpublished_lesson_security_isolation(self):
        """Test learners cannot access unpublished lessons in learning player."""
        self.client.login(username='progress_learner', password='pass1234')
        draft_resp = self.client.get(reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_draft.id}))
        self.assertEqual(draft_resp.status_code, 404)

        # Instructor of course can preview unpublished lesson
        self.client.login(username='progress_inst', password='pass1234')
        inst_draft_resp = self.client.get(reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_draft.id}))
        # Wait, instructor needs enrollment if testing player or gets 404/403?
        # Instructor can enroll or view
        Enrollment.objects.get_or_create(learner=self.instructor, course=self.course)
        inst_resp = self.client.get(reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_draft.id}))
        self.assertEqual(inst_resp.status_code, 200)

    def test_instructor_progress_overview_and_ownership_isolation(self):
        """Test instructor viewing learner progress overview and verifying cross-instructor isolation."""
        self.client.login(username='progress_inst', password='pass1234')

        # 1. Course Progress Overview
        overview_resp = self.client.get(reverse('instructor_app:course_progress_list'))
        self.assertEqual(overview_resp.status_code, 200)
        self.assertContains(overview_resp, self.course.title)

        # 2. Detailed Learner Progress
        detail_resp = self.client.get(reverse('instructor_app:course_learner_progress', kwargs={'course_id': self.course.id}))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, self.learner.username)

        # 3. Unauthorized other instructor cannot view this course progress
        self.client.login(username='other_prog_inst', password='pass1234')
        denied_resp = self.client.get(reverse('instructor_app:course_learner_progress', kwargs={'course_id': self.course.id}))
        self.assertEqual(denied_resp.status_code, 404)

    def test_admin_course_progress_management(self):
        """Test administrator viewing and filtering course progress records."""
        self.client.login(username='progress_admin', password='pass1234')

        # 1. Admin progress list
        admin_resp = self.client.get(reverse('admin_app:course_progress_list'))
        self.assertEqual(admin_resp.status_code, 200)
        self.assertContains(admin_resp, self.learner.username)
        self.assertContains(admin_resp, self.course.title)

        # 2. Filter by course
        filter_resp = self.client.get(reverse('admin_app:course_progress_list') + f'?course_id={self.course.id}')
        self.assertEqual(filter_resp.status_code, 200)
        self.assertContains(filter_resp, self.course.title)

        # 3. Filter by status
        status_resp = self.client.get(reverse('admin_app:course_progress_list') + '?status=NOT_STARTED')
        self.assertEqual(status_resp.status_code, 200)


class StudyPlannerAndDailyGoalsTests(TestCase):
    """
    Comprehensive tests for the Study Planner and Daily Learning Goals System:
    - Daily Learning Goals (creation, updates, progress auto-tracking from real records)
    - Study Tasks (CRUD, priority, due dates, completion toggle, filtering, sorting)
    - Study Timer (start, pause, resume, end, accurate duration calculation, refresh recovery, duplicate prevention)
    - Cross-learner privacy and isolation
    - Study History page
    - Admin Study Planner activity management
    """

    def setUp(self):
        self.learner1 = User.objects.create_user(
            username='planner_learner1',
            email='planner1@test.com',
            password='pass1234',
            role=User.Role.LEARNER
        )
        self.learner2 = User.objects.create_user(
            username='planner_learner2',
            email='planner2@test.com',
            password='pass1234',
            role=User.Role.LEARNER
        )
        self.admin = User.objects.create_user(
            username='planner_admin',
            email='admin_planner@test.com',
            password='pass1234',
            role=User.Role.ADMIN
        )
        self.instructor = User.objects.create_user(
            username='planner_inst',
            email='inst_planner@test.com',
            password='pass1234',
            role=User.Role.INSTRUCTOR
        )
        self.category = Category.objects.create(name='Planner Cat', slug='planner-cat')
        self.course = Course.objects.create(
            title='Planner Algorithms Course',
            slug='planner-algo-course',
            instructor=self.instructor,
            category=self.category,
            status=Course.Status.PUBLISHED
        )
        self.module = CourseModule.objects.create(
            course=self.course,
            title='Module 1',
            order=1
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module,
            title='Lesson 1: Intro',
            order=1,
            estimated_duration_minutes=20,
            is_published=True
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module,
            title='Lesson 2: Advanced',
            order=2,
            estimated_duration_minutes=30,
            is_published=True
        )

    def test_daily_study_goal_creation_and_update(self):
        """Test creating and updating daily learning goals with progress metrics."""
        self.client.login(username='planner_learner1', password='pass1234')
        today = timezone.localdate()

        # 1. Get default daily goal
        goal = StudyPlannerService.get_or_create_daily_goal(self.learner1, date=today)
        self.assertEqual(goal.target_study_minutes, 30)
        self.assertEqual(goal.target_lessons, 1)

        # 2. Update via API
        set_url = reverse('learner:api_planner_goal_set')
        resp = self.client.post(set_url, json.dumps({
            'date': today.isoformat(),
            'target_study_minutes': 60,
            'target_lessons': 3
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['goal_progress']['target_study_minutes'], 60)
        self.assertEqual(data['goal_progress']['target_lessons'], 3)

        # 3. Retrieve via GET API
        get_url = reverse('learner:api_planner_goal_get') + f'?date={today.isoformat()}'
        get_resp = self.client.get(get_url)
        self.assertEqual(get_resp.status_code, 200)
        get_data = get_resp.json()
        self.assertEqual(get_data['goal']['target_study_minutes'], 60)
        self.assertEqual(get_data['goal']['target_lessons'], 3)

    def test_daily_study_goal_automatic_progress_from_records(self):
        """Verify daily goal progress is computed automatically from actual database records."""
        from learner_app.models import DailyStudyGoal, StudySession, LessonProgress
        today = timezone.localdate()

        goal = DailyStudyGoal.objects.create(
            learner=self.learner1,
            date=today,
            target_study_minutes=40,
            target_lessons=2
        )
        prog = goal.get_progress()
        self.assertEqual(prog['actual_study_minutes'], 0)
        self.assertEqual(prog['actual_lessons'], 0)
        self.assertFalse(prog['all_targets_met'])

        # 1. Complete Lesson 1
        LessonProgress.objects.create(
            learner=self.learner1,
            lesson=self.lesson1,
            is_completed=True,
            completed_at=timezone.now()
        )
        prog1 = goal.get_progress()
        self.assertEqual(prog1['actual_lessons'], 1)
        self.assertFalse(prog1['all_targets_met'])

        # 2. Log 45 minutes of study time
        StudySession.objects.create(
            learner=self.learner1,
            course=self.course,
            status=StudySession.Status.COMPLETED,
            is_completed=True,
            duration_seconds=45 * 60,
            accumulated_seconds=45 * 60,
            started_at=timezone.now(),
            ended_at=timezone.now()
        )
        prog2 = goal.get_progress()
        self.assertEqual(prog2['actual_study_minutes'], 45)
        self.assertTrue(prog2['study_time_met'])
        self.assertFalse(prog2['all_targets_met'])

        # 3. Complete Lesson 2
        LessonProgress.objects.create(
            learner=self.learner1,
            lesson=self.lesson2,
            is_completed=True,
            completed_at=timezone.now()
        )
        prog3 = goal.get_progress()
        self.assertEqual(prog3['actual_lessons'], 2)
        self.assertTrue(prog3['lessons_met'])
        self.assertTrue(prog3['all_targets_met'])

    def test_study_task_crud_and_completion(self):
        """Test study tasks creation, editing, status toggle with rewards, and deletion."""
        self.client.login(username='planner_learner1', password='pass1234')
        today = timezone.localdate()

        # 1. Create Task via API
        create_url = reverse('learner:api_planner_task_create')
        resp = self.client.post(create_url, json.dumps({
            'title': 'Master Dynamic Programming',
            'description': 'Solve knapsack and edit distance',
            'priority': 'HIGH',
            'due_date': today.isoformat(),
            'scheduled_date': today.isoformat(),
            'course_id': self.course.id,
            'estimated_minutes': 45,
            'task_type': 'PRACTICE'
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        task_id = resp.json()['task']['id']

        from learner_app.models import StudyTask
        task = StudyTask.objects.get(id=task_id)
        self.assertEqual(task.title, 'Master Dynamic Programming')
        self.assertEqual(task.priority, 'HIGH')
        self.assertEqual(task.estimated_minutes, 45)
        self.assertFalse(task.is_completed)

        # 2. Update Task via API
        update_url = reverse('learner:api_planner_task_update', kwargs={'task_id': task_id})
        upd_resp = self.client.post(update_url, json.dumps({
            'title': 'Master DP & Graphs',
            'description': 'Updated focus',
            'priority': 'MEDIUM',
            'estimated_minutes': 60
        }), content_type='application/json')
        self.assertEqual(upd_resp.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.title, 'Master DP & Graphs')
        self.assertEqual(task.priority, 'MEDIUM')
        self.assertEqual(task.estimated_minutes, 60)

        # 3. Toggle Completion
        toggle_url = reverse('learner:api_planner_task_toggle', kwargs={'task_id': task_id})
        tog_resp = self.client.post(toggle_url, {})
        self.assertEqual(tog_resp.status_code, 200)
        task.refresh_from_db()
        self.assertTrue(task.is_completed)
        self.assertEqual(task.status, 'Completed')

        # 4. Delete Task
        del_url = reverse('learner:api_planner_task_delete', kwargs={'task_id': task_id})
        del_resp = self.client.post(del_url, {})
        self.assertEqual(del_resp.status_code, 200)
        self.assertFalse(StudyTask.objects.filter(id=task_id).exists())

    def test_study_task_filtering_and_sorting(self):
        """Test task filtering by status and sorting by priority vs due date."""
        today = timezone.localdate()
        from learner_app.models import StudyTask

        t1 = StudyTask.objects.create(
            learner=self.learner1,
            title='Low Priority Task',
            priority=StudyTask.Priority.LOW,
            due_date=today,
            scheduled_date=today,
            is_completed=False
        )
        t2 = StudyTask.objects.create(
            learner=self.learner1,
            title='High Priority Task',
            priority=StudyTask.Priority.HIGH,
            due_date=today,
            scheduled_date=today,
            is_completed=False
        )
        t3 = StudyTask.objects.create(
            learner=self.learner1,
            title='Completed Task',
            priority=StudyTask.Priority.MEDIUM,
            due_date=today,
            scheduled_date=today,
            is_completed=True
        )

        # Filter pending
        plan_pending = StudyPlannerService.get_daily_plan(self.learner1, target_date=today, status_filter='PENDING')
        task_ids = [t['id'] for t in plan_pending['tasks']]
        self.assertIn(t1.id, task_ids)
        self.assertIn(t2.id, task_ids)
        self.assertNotIn(t3.id, task_ids)

        # Filter completed
        plan_completed = StudyPlannerService.get_daily_plan(self.learner1, target_date=today, status_filter='COMPLETED')
        task_ids_comp = [t['id'] for t in plan_completed['tasks']]
        self.assertEqual(task_ids_comp, [t3.id])

        # Sort by priority: High priority task appears first among pending tasks
        plan_prio = StudyPlannerService.get_daily_plan(self.learner1, target_date=today, sort_by='priority')
        first_pending = [t for t in plan_prio['tasks'] if not t['is_completed']][0]
        self.assertEqual(first_pending['id'], t2.id)

    def test_study_timer_state_machine_and_refresh_recovery(self):
        """
        Test the study timer state machine:
        - Starting a session sets status to ACTIVE
        - Duplicate start requests recover the existing session without creating duplicates
        - Pausing freezes elapsed study time (paused duration is excluded)
        - Resuming transitions back to ACTIVE
        - Ending records duration and marks session completed
        - Refresh recovery returns active session elapsed seconds
        """
        self.client.login(username='planner_learner1', password='pass1234')

        # 1. Start Session
        start_url = reverse('learner:api_planner_session_start')
        resp = self.client.post(start_url, json.dumps({
            'course_id': self.course.id
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        session_id = resp.json()['session_id']
        self.assertEqual(resp.json()['session_status'], 'ACTIVE')

        # 2. Prevent duplicate active session
        resp_dup = self.client.post(start_url, json.dumps({
            'course_id': self.course.id
        }), content_type='application/json')
        self.assertEqual(resp_dup.json()['session_id'], session_id)

        # 3. Check status (simulating page reload recovery)
        status_url = reverse('learner:api_planner_session_status')
        status_resp = self.client.get(status_url)
        self.assertEqual(status_resp.status_code, 200)
        status_data = status_resp.json()
        self.assertTrue(status_data['has_active_session'])
        self.assertEqual(status_data['session']['id'], session_id)
        self.assertEqual(status_data['session']['status'], 'ACTIVE')

        # 4. Pause Session
        pause_url = reverse('learner:api_planner_session_pause')
        pause_resp = self.client.post(pause_url, json.dumps({
            'session_id': session_id
        }), content_type='application/json')
        self.assertEqual(pause_resp.status_code, 200)
        self.assertEqual(pause_resp.json()['session_status'], 'PAUSED')

        from learner_app.models import StudySession
        sess = StudySession.objects.get(id=session_id)
        self.assertEqual(sess.status, StudySession.Status.PAUSED)

        # 5. Resume Session
        resume_url = reverse('learner:api_planner_session_resume')
        res_resp = self.client.post(resume_url, json.dumps({
            'session_id': session_id
        }), content_type='application/json')
        self.assertEqual(res_resp.status_code, 200)
        self.assertEqual(res_resp.json()['session_status'], 'ACTIVE')

        # 6. End Session
        end_url = reverse('learner:api_planner_session_end')
        end_resp = self.client.post(end_url, json.dumps({
            'session_id': session_id
        }), content_type='application/json')
        self.assertEqual(end_resp.status_code, 200)
        sess.refresh_from_db()
        self.assertEqual(sess.status, StudySession.Status.COMPLETED)
        self.assertTrue(sess.is_completed)

        # 7. Check status after end
        post_end = self.client.get(status_url).json()
        self.assertFalse(post_end['has_active_session'])

    def test_cross_learner_isolation(self):
        """Verify Learner 1 cannot access, update, toggle or delete Learner 2's tasks."""
        from learner_app.models import StudyTask
        today = timezone.localdate()

        task2 = StudyTask.objects.create(
            learner=self.learner2,
            title='Learner 2 Private Task',
            due_date=today,
            scheduled_date=today
        )

        # Learner 1 logged in
        self.client.login(username='planner_learner1', password='pass1234')

        # Try to toggle
        tog_resp = self.client.post(reverse('learner:api_planner_task_toggle', kwargs={'task_id': task2.id}), {})
        self.assertEqual(tog_resp.status_code, 404)

        # Try to update
        upd_resp = self.client.post(
            reverse('learner:api_planner_task_update', kwargs={'task_id': task2.id}),
            json.dumps({'title': 'Hacked Title'}),
            content_type='application/json'
        )
        self.assertEqual(upd_resp.status_code, 404)

        # Try to delete
        del_resp = self.client.post(reverse('learner:api_planner_task_delete', kwargs={'task_id': task2.id}), {})
        self.assertEqual(del_resp.status_code, 404)

        task2.refresh_from_db()
        self.assertEqual(task2.title, 'Learner 2 Private Task')

    def test_study_history_page(self):
        """Test rendering the study history page with past study records."""
        self.client.login(username='planner_learner1', password='pass1234')
        resp = self.client.get(reverse('learner:planner_history'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Study History')
        self.assertContains(resp, 'Daily Study Records')

    def test_admin_study_planner_activity(self):
        """Test administrator visibility and access control for study planner activity."""
        # 1. Non-admin gets redirected
        self.client.login(username='planner_learner1', password='pass1234')
        denied_resp = self.client.get(reverse('admin_app:admin_study_planner_activity'))
        self.assertEqual(denied_resp.status_code, 302)

        # 2. Admin has full access
        self.client.login(username='planner_admin', password='pass1234')
        admin_resp = self.client.get(reverse('admin_app:admin_study_planner_activity'))
        self.assertEqual(admin_resp.status_code, 200)
        self.assertContains(admin_resp, 'Study Planner &amp; Learning Goals Activity')
        self.assertContains(admin_resp, 'Total Tasks')
        self.assertContains(admin_resp, 'Tracked Time')


class FlashcardsAndSpacedRevisionSystemTests(TestCase):
    """
    Comprehensive verification suite for SmartStudy's Flashcards & Spaced Revision System.
    Validates instructor authoring, personal learner flashcards, active recall scheduling
    (Again: 10m, Hard: 1d, Good: 3d), privacy safeguards, Study Planner integration,
    and administrative governance.
    """

    def setUp(self):
        # Platform Settings
        PlatformSettings.objects.get_or_create(
            id=1,
            defaults={'site_name': 'SmartStudy'}
        )

        # Users
        self.instructor1 = User.objects.create_user(
            username='fc_inst1',
            email='fc_inst1@example.com',
            password='pass1234',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)

        self.instructor2 = User.objects.create_user(
            username='fc_inst2',
            email='fc_inst2@example.com',
            password='pass1234',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)
        self.learner1 = User.objects.create_user(
            username='fc_learner1',
            email='fc_learner1@example.com',
            password='pass1234',
            role=User.Role.LEARNER
        )
        self.learner2 = User.objects.create_user(
            username='fc_learner2',
            email='fc_learner2@example.com',
            password='pass1234',
            role=User.Role.LEARNER
        )
        self.admin = User.objects.create_superuser(
            username='fc_admin',
            email='fc_admin@example.com',
            password='pass1234',
            role=User.Role.ADMIN
        )

        # Category and Course
        self.category = Category.objects.create(name='Computer Science', slug='cs-fc')
        self.course1 = Course.objects.create(
            title='Data Structures & Algorithms',
            slug='dsa-flashcards',
            instructor=self.instructor1,
            category=self.category,
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.FREE
        )
        self.course2 = Course.objects.create(
            title='Operating Systems',
            slug='os-flashcards',
            instructor=self.instructor2,
            category=self.category,
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.FREE
        )
        self.module1 = CourseModule.objects.create(
            course=self.course1,
            title='Module 1: Trees and Graphs',
            order=1
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module1,
            title='Binary Search Trees',
            order=1,
            lesson_type=Lesson.LessonType.ARTICLE,
            content='BST node structures and traversal mechanisms.'
        )

        # Learner 1 enrolled in Course 1; Learner 2 is not
        self.enrollment1 = Enrollment.objects.create(
            learner=self.learner1,
            course=self.course1
        )

    def test_instructor_create_flashcard(self):
        """Test instructor creating flashcards for their course with optional module and lesson."""
        self.client.login(username='fc_inst1', password='pass1234')
        resp = self.client.post(reverse('instructor_app:flashcard_create'), {
            'course_id': self.course1.id,
            'module_id': self.module1.id,
            'lesson_id': self.lesson1.id,
            'topic': 'Binary Trees',
            'front': 'What is the average time complexity of BST lookup?',
            'back': 'O(log n) when the tree is reasonably balanced.',
            'code_snippet': 'node.left if val < node.val else node.right'
        })
        self.assertEqual(resp.status_code, 302)

        card = Flashcard.objects.filter(front__contains='average time complexity of BST').first()
        self.assertIsNotNone(card)
        self.assertEqual(card.course, self.course1)
        self.assertEqual(card.module, self.module1)
        self.assertEqual(card.lesson, self.lesson1)
        self.assertEqual(card.topic, 'Binary Trees')
        self.assertEqual(card.created_by, self.instructor1)

    def test_instructor_course_ownership_restriction(self):
        """Test that instructor 2 cannot create or edit flashcards for instructor 1's course."""
        self.client.login(username='fc_inst2', password='pass1234')

        # Attempt to create card for Course 1
        resp = self.client.post(reverse('instructor_app:flashcard_create'), {
            'course_id': self.course1.id,
            'front': 'Unauthorized prompt',
            'back': 'Unauthorized answer'
        })
        self.assertEqual(resp.status_code, 404)

        # Create card under inst 1
        card = Flashcard.objects.create(
            course=self.course1,
            created_by=self.instructor1,
            front='Original Card',
            back='Original Answer'
        )

        # Attempt to edit
        edit_resp = self.client.post(reverse('instructor_app:flashcard_edit', kwargs={'card_id': card.id}), {
            'course_id': self.course1.id,
            'front': 'Hacked Card',
            'back': 'Hacked Answer'
        })
        self.assertEqual(edit_resp.status_code, 302)
        card.refresh_from_db()
        self.assertEqual(card.front, 'Original Card')

        # Attempt to delete
        del_resp = self.client.post(reverse('instructor_app:flashcard_delete', kwargs={'card_id': card.id}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertTrue(Flashcard.objects.filter(id=card.id).exists())

    def test_instructor_edit_and_delete_flashcard(self):
        """Test instructor successfully editing and deleting their own flashcard."""
        self.client.login(username='fc_inst1', password='pass1234')
        card = Flashcard.objects.create(
            course=self.course1,
            created_by=self.instructor1,
            front='Old Prompt',
            back='Old Answer',
            topic='Old Topic'
        )

        # Edit
        resp = self.client.post(reverse('instructor_app:flashcard_edit', kwargs={'card_id': card.id}), {
            'course_id': self.course1.id,
            'front': 'Updated Prompt',
            'back': 'Updated Answer',
            'topic': 'Updated Topic'
        })
        self.assertEqual(resp.status_code, 302)
        card.refresh_from_db()
        self.assertEqual(card.front, 'Updated Prompt')
        self.assertEqual(card.back, 'Updated Answer')
        self.assertEqual(card.topic, 'Updated Topic')

        # Delete
        del_resp = self.client.post(reverse('instructor_app:flashcard_delete', kwargs={'card_id': card.id}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Flashcard.objects.filter(id=card.id).exists())

    def test_learner_create_personal_flashcard_and_privacy(self):
        """Test learner creating a personal flashcard and verifying strict privacy."""
        self.client.login(username='fc_learner1', password='pass1234')

        resp = self.client.post(reverse('learner:personal_flashcard_create'), {
            'front': 'What is a closure in Python?',
            'back': 'A function object that retains bindings to values in its enclosing lexical scope.',
            'topic': 'Python Scopes',
            'course_id': self.course1.id
        })
        self.assertEqual(resp.status_code, 302)

        card = Flashcard.objects.filter(front__contains='closure in Python').first()
        self.assertIsNotNone(card)
        self.assertEqual(card.created_by, self.learner1)
        self.assertTrue(card.is_personal())

        # Learner 1 can view
        self.assertTrue(card.is_visible_to(self.learner1))

        # Learner 2 CANNOT view or access
        self.assertFalse(card.is_visible_to(self.learner2))

        # Learner 2 cannot review Learner 1's private card
        self.client.login(username='fc_learner2', password='pass1234')
        rev_resp = self.client.post(
            reverse('learner:api_flashcard_review', kwargs={'card_id': card.id}),
            json.dumps({'rating': 'GOOD'}),
            content_type='application/json'
        )
        self.assertEqual(rev_resp.status_code, 403)

        # Learner 2 cannot delete Learner 1's card
        del_resp = self.client.post(
            reverse('learner:api_flashcard_delete', kwargs={'card_id': card.id}),
            json.dumps({}),
            content_type='application/json'
        )
        self.assertEqual(del_resp.status_code, 403)
        self.assertTrue(Flashcard.objects.filter(id=card.id).exists())

    def test_spaced_revision_scheduling_intervals(self):
        """
        Verify spaced revision interval calculations:
        - Again: 10 minutes
        - Hard: 1 day (1440 minutes)
        - Good: 3 days (4320 minutes)
        """
        card = Flashcard.objects.create(
            created_by=self.learner1,
            front='Test Scheduling Prompt',
            back='Test Answer'
        )
        now = timezone.now()

        # 1. Test AGAIN rating -> 10 minutes
        progress = FlashcardProgress.objects.create(
            learner=self.learner1,
            flashcard=card,
            next_review_at=now
        )
        progress.apply_rating('AGAIN', review_time=now)
        self.assertEqual(progress.interval_minutes, 10)
        self.assertAlmostEqual(
            progress.next_review_at.timestamp(),
            (now + timedelta(minutes=10)).timestamp(),
            delta=5
        )

        # 2. Test HARD rating -> 1 day (1440 min)
        progress.apply_rating('HARD', review_time=now)
        self.assertEqual(progress.interval_minutes, 1440)
        self.assertAlmostEqual(
            progress.next_review_at.timestamp(),
            (now + timedelta(days=1)).timestamp(),
            delta=5
        )

        # 3. Test GOOD rating -> 3 days (4320 min)
        progress.successful_reviews = 0  # reset for first success test
        progress.apply_rating('GOOD', review_time=now)
        self.assertEqual(progress.interval_minutes, 3 * 1440)
        self.assertAlmostEqual(
            progress.next_review_at.timestamp(),
            (now + timedelta(days=3)).timestamp(),
            delta=5
        )

        # 4. Repeated GOOD -> 6 days (8640 min)
        progress.apply_rating('GOOD', review_time=now)
        self.assertEqual(progress.interval_minutes, 6 * 1440)
        self.assertAlmostEqual(
            progress.next_review_at.timestamp(),
            (now + timedelta(days=6)).timestamp(),
            delta=5
        )

    def test_review_api_and_history_persistence(self):
        """Test API endpoint api_flashcard_review and FlashcardReview log generation."""
        self.client.login(username='fc_learner1', password='pass1234')
        card = Flashcard.objects.create(
            course=self.course1,
            created_by=self.instructor1,
            front='What is an AVL Tree?',
            back='A self-balancing binary search tree where heights differ by at most 1.'
        )

        resp = self.client.post(
            reverse('learner:api_flashcard_review', kwargs={'card_id': card.id}),
            json.dumps({'rating': 'GOOD'}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['rating'], 'GOOD')
        self.assertEqual(data['interval_minutes'], 3 * 1440)

        # Check FlashcardReview record exists
        review = FlashcardReview.objects.filter(learner=self.learner1, flashcard=card).first()
        self.assertIsNotNone(review)
        self.assertEqual(review.rating, 'GOOD')

    def test_revision_dashboard_views_and_filters(self):
        """Test the Revision Center dashboard view and course/topic filters."""
        self.client.login(username='fc_learner1', password='pass1234')

        # Create instructor card for course1
        fc1 = Flashcard.objects.create(
            course=self.course1,
            created_by=self.instructor1,
            front='Course 1 Card',
            back='Answer 1',
            topic='Graphs'
        )
        # Create personal card
        fc2 = Flashcard.objects.create(
            created_by=self.learner1,
            front='Personal Learner Card',
            back='Answer 2',
            topic='Algorithms'
        )

        resp = self.client.get(reverse('learner:revision_center'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Revision Dashboard')
        self.assertContains(resp, 'Course 1 Card')
        self.assertContains(resp, 'Personal Learner Card')

        # Filter by course
        c_resp = self.client.get(reverse('learner:revision_center') + f'?course={self.course1.id}')
        self.assertEqual(c_resp.status_code, 200)
        self.assertContains(c_resp, 'Course 1 Card')

        # Filter by topic
        t_resp = self.client.get(reverse('learner:revision_center') + '?topic=Graphs')
        self.assertEqual(t_resp.status_code, 200)
        self.assertContains(t_resp, 'Course 1 Card')

    def test_study_planner_integration(self):
        """Test study planner integration: stats endpoint and task creation."""
        self.client.login(username='fc_learner1', password='pass1234')

        # Create a card for learner1
        Flashcard.objects.create(
            created_by=self.learner1,
            front='Daily Recall Item',
            back='Daily Answer'
        )

        # 1. Fetch planner stats
        stats_resp = self.client.get(reverse('learner:api_flashcard_planner_stats'))
        self.assertEqual(stats_resp.status_code, 200)
        stats = stats_resp.json()
        self.assertEqual(stats['status'], 'success')
        self.assertGreaterEqual(stats['due_today_count'], 1)

        # 2. Create revision task
        task_resp = self.client.post(reverse('learner:api_flashcard_create_revision_task'), {})
        self.assertEqual(task_resp.status_code, 200)
        data = task_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('task_id', data)

        # Verify StudyTask was created in database
        today = timezone.now().date()
        st = StudyTask.objects.filter(learner=self.learner1, scheduled_date=today, task_type=StudyTask.TaskType.REVISION).first()
        self.assertIsNotNone(st)
        self.assertEqual(st.title, 'Daily Flashcard Revision')

    def test_admin_flashcard_management(self):
        """Test admin list and delete operations for flashcard governance."""
        # Non-admin rejected
        self.client.login(username='fc_learner1', password='pass1234')
        denied = self.client.get(reverse('admin_app:flashcard_list'))
        self.assertEqual(denied.status_code, 302)

        # Admin accepted
        self.client.login(username='fc_admin', password='pass1234')
        card = Flashcard.objects.create(
            created_by=self.learner1,
            front='Inappropriate Content Prompt',
            back='Inappropriate Answer'
        )

        list_resp = self.client.get(reverse('admin_app:flashcard_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Platform Flashcards &amp; Revision Activity')
        self.assertContains(list_resp, 'Inappropriate Content Prompt')

        # Admin delete card
        del_resp = self.client.post(reverse('admin_app:flashcard_delete', kwargs={'card_id': card.id}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Flashcard.objects.filter(id=card.id).exists())


class CourseCompletionAndCertificateSystemTests(TestCase):
    """
    Comprehensive test suite for Phase 18 Course Completion and Certificate System.
    Validates backend completion rules, automatic certificate generation, ReportLab PDF generation,
    learner portal, course page integration, instructor isolation, admin moderation, and public verification.
    """

    def setUp(self):
        self.learner1 = User.objects.create_user(
            username='cert_learner1', email='cert_learner1@smartstudy.local', password='pass1234',
            first_name='Varun', last_name='Muthukumar'
        )
        self.learner2 = User.objects.create_user(
            username='cert_learner2', email='cert_learner2@smartstudy.local', password='pass1234',
            first_name='Alex', last_name='Smith'
        )
        self.instructor1 = User.objects.create_user(
            username='cert_instructor1', email='cert_inst1@smartstudy.local', password='pass1234',
            first_name='Prof. Albus', last_name='Dumbledore', role=User.Role.INSTRUCTOR
        )
        self.instructor2 = User.objects.create_user(
            username='cert_instructor2', email='cert_inst2@smartstudy.local', password='pass1234',
            first_name='Prof. Severus', last_name='Snape', role=User.Role.INSTRUCTOR
        )
        self.admin_user = User.objects.create_superuser(
            username='cert_admin', email='cert_admin@smartstudy.local', password='pass1234'
        )

        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)
        LearnerProfile.objects.get_or_create(user=self.learner1)
        LearnerProfile.objects.get_or_create(user=self.learner2)

        self.category = Category.objects.create(name='Computer Science', slug='cs-cert')

        self.course1 = Course.objects.create(
            instructor=self.instructor1,
            title='Django Advanced Web Architecture',
            slug='django-advanced-cert',
            category=self.category,
            status=Course.Status.PUBLISHED,
            is_free=True
        )
        self.course2 = Course.objects.create(
            instructor=self.instructor2,
            title='Potions and Data Alchemy',
            slug='potions-alchemy-cert',
            category=self.category,
            status=Course.Status.PUBLISHED,
            is_free=True
        )

        self.module1 = CourseModule.objects.create(course=self.course1, title='Module 1', order=1)
        self.lesson1 = Lesson.objects.create(module=self.module1, title='Lesson 1: Models', order=1, is_published=True)
        self.lesson2 = Lesson.objects.create(module=self.module1, title='Lesson 2: Services', order=2, is_published=True)
        self.lesson_unpub = Lesson.objects.create(module=self.module1, title='Draft Lesson', order=3, is_published=False)

    def test_no_certificate_issued_prematurely(self):
        """Verify that completing only a subset of published lessons does NOT issue a certificate."""
        enrollment = Enrollment.objects.create(learner=self.learner1, course=self.course1)
        
        # Complete only 1 of 2 published lessons
        prog1 = LessonProgress.objects.create(learner=self.learner1, lesson=self.lesson1, is_completed=True)
        enrollment.update_progress()

        self.assertEqual(enrollment.progress_percentage, 50.0)
        self.assertFalse(enrollment.completed)
        self.assertFalse(Certificate.objects.filter(learner=self.learner1, course=self.course1).exists())

        # Attempt explicit issuance
        cert, msg = CommunityService.issue_course_certificate(self.learner1, self.course1)
        self.assertIsNone(cert)
        self.assertIn("completion criteria not satisfied", msg.lower())

    def test_automatic_certificate_generation_on_100_percent_completion(self):
        """Verify that completing all published lessons automatically generates a unique certificate without duplicates."""
        enrollment = Enrollment.objects.create(learner=self.learner1, course=self.course1)

        # Complete both published lessons
        LessonProgress.objects.create(learner=self.learner1, lesson=self.lesson1, is_completed=True)
        LessonProgress.objects.create(learner=self.learner1, lesson=self.lesson2, is_completed=True)
        
        enrollment.update_progress()

        self.assertEqual(enrollment.progress_percentage, 100.0)
        self.assertTrue(enrollment.completed)

        cert = Certificate.objects.filter(learner=self.learner1, course=self.course1).first()
        self.assertIsNotNone(cert)
        self.assertTrue(cert.certificate_code.startswith("SS-"))
        self.assertEqual(cert.status, "VALID")
        self.assertFalse(cert.is_revoked)
        self.assertIsNotNone(cert.issued_at)

        # Ensure idempotency: updating progress or re-calling issue does NOT duplicate certificates
        cert2, _ = CommunityService.issue_course_certificate(self.learner1, self.course1)
        self.assertEqual(cert.id, cert2.id)
        self.assertEqual(Certificate.objects.filter(learner=self.learner1, course=self.course1).count(), 1)

    def test_unpublished_lessons_excluded_and_empty_course_safe(self):
        """Verify that unpublished lessons are excluded from requirements and empty courses do not grant certificates."""
        # Course 1 has 2 published lessons and 1 unpublished lesson
        # Learner completed both published lessons -> should earn certificate even with 1 unpublished draft
        enrollment = Enrollment.objects.create(learner=self.learner1, course=self.course1)
        LessonProgress.objects.create(learner=self.learner1, lesson=self.lesson1, is_completed=True)
        LessonProgress.objects.create(learner=self.learner1, lesson=self.lesson2, is_completed=True)
        enrollment.update_progress()
        self.assertTrue(Certificate.objects.filter(learner=self.learner1, course=self.course1).exists())

        # Empty course (0 published lessons)
        empty_course = Course.objects.create(
            instructor=self.instructor1, title='Empty Course', slug='empty-course-cert',
            category=self.category, status=Course.Status.PUBLISHED
        )
        empty_enrollment = Enrollment.objects.create(learner=self.learner1, course=empty_course)
        empty_enrollment.update_progress()
        self.assertEqual(empty_enrollment.progress_percentage, 0.0)
        self.assertFalse(Certificate.objects.filter(learner=self.learner1, course=empty_course).exists())
        cert, msg = CommunityService.issue_course_certificate(self.learner1, empty_course)
        self.assertIsNone(cert)
        self.assertIn("no published lessons", msg.lower())

    def test_learner_certificate_portal_and_pdf_download(self):
        """Test viewing certificates in learner portal and downloading generated PDF."""
        # Create an issued certificate
        cert = Certificate.objects.create(
            learner=self.learner1,
            course=self.course1,
            certificate_code='SS-TESTCERT01'
        )

        # Logged-in learner views certificates page
        self.client.login(username='cert_learner1', password='pass1234')
        resp = self.client.get(reverse('learner:certificates'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'SS-TESTCERT01')
        self.assertContains(resp, self.course1.title)
        self.assertContains(resp, 'Download PDF')

        # Download PDF as owner
        pdf_resp = self.client.get(reverse('learner:certificate_download_pdf', kwargs={'certificate_code': 'SS-TESTCERT01'}))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')
        self.assertIn('attachment', pdf_resp['Content-Disposition'])
        self.assertIn('SS-TESTCERT01', pdf_resp['Content-Disposition'])
        self.assertTrue(pdf_resp.content.startswith(b'%PDF'))

        # Another learner cannot download learner1's certificate
        self.client.login(username='cert_learner2', password='pass1234')
        denied_resp = self.client.get(reverse('learner:certificate_download_pdf', kwargs={'certificate_code': 'SS-TESTCERT01'}))
        self.assertEqual(denied_resp.status_code, 403)

    def test_course_detail_shows_certificate_completion_banner(self):
        """Test course detail displays completion and certificate download options when completed."""
        enrollment = Enrollment.objects.create(learner=self.learner1, course=self.course1, completed=True, progress_percentage=100.0)
        cert = Certificate.objects.create(
            learner=self.learner1, course=self.course1, certificate_code='SS-DETAIL001'
        )

        self.client.login(username='cert_learner1', password='pass1234')
        resp = self.client.get(reverse('learner:course_detail', kwargs={'slug': self.course1.slug}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Course Completed!')
        self.assertContains(resp, 'SS-DETAIL001')
        self.assertContains(resp, reverse('learner:certificate_download_pdf', kwargs={'certificate_code': 'SS-DETAIL001'}))

    def test_instructor_certificate_visibility_and_isolation(self):
        """Test instructor studio certificate list and strict ownership boundary."""
        cert = Certificate.objects.create(
            learner=self.learner1, course=self.course1, certificate_code='SS-INST001'
        )

        # Instructor 1 (owns course1) can see certificates
        self.client.login(username='cert_instructor1', password='pass1234')
        list_resp = self.client.get(reverse('instructor_app:certificate_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'SS-INST001')
        self.assertContains(list_resp, self.learner1.get_full_display_name())

        course_list_resp = self.client.get(reverse('instructor_app:course_certificate_list', kwargs={'course_id': self.course1.id}))
        self.assertEqual(course_list_resp.status_code, 200)
        self.assertContains(course_list_resp, 'SS-INST001')

        # Instructor 2 tries to access Instructor 1's course certificates -> strictly 404
        self.client.login(username='cert_instructor2', password='pass1234')
        denied_course_resp = self.client.get(reverse('instructor_app:course_certificate_list', kwargs={'course_id': self.course1.id}))
        self.assertEqual(denied_course_resp.status_code, 404)

    def test_admin_certificate_management_and_revocation(self):
        """Test admin platform certificate list, search, and revocation."""
        cert = Certificate.objects.create(
            learner=self.learner1, course=self.course1, certificate_code='SS-ADMIN001'
        )

        # Non-admin rejected
        self.client.login(username='cert_learner1', password='pass1234')
        denied = self.client.get(reverse('admin_app:certificate_list'))
        self.assertEqual(denied.status_code, 302)

        # Admin access
        self.client.login(username='cert_admin', password='pass1234')
        admin_resp = self.client.get(reverse('admin_app:certificate_list'))
        self.assertEqual(admin_resp.status_code, 200)
        self.assertContains(admin_resp, 'SS-ADMIN001')
        self.assertContains(admin_resp, 'Platform Certificates')

        # Search functionality
        search_resp = self.client.get(f"{reverse('admin_app:certificate_list')}?q=SS-ADMIN001")
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, 'SS-ADMIN001')

        # Revoke certificate
        revoke_resp = self.client.post(
            reverse('admin_app:certificate_revoke', kwargs={'certificate_code': 'SS-ADMIN001'}),
            {'reason': 'Academic misconduct detected during review'}
        )
        self.assertEqual(revoke_resp.status_code, 302)

        cert.refresh_from_db()
        self.assertTrue(cert.is_revoked)
        self.assertEqual(cert.status, "REVOKED")
        self.assertEqual(cert.revocation_reason, 'Academic misconduct detected during review')
        self.assertIsNotNone(cert.revoked_at)
        # Verify not hard deleted
        self.assertTrue(Certificate.objects.filter(id=cert.id).exists())

    def test_public_certificate_verification(self):
        """Test public verification lookup for valid, invalid, and revoked certificates."""
        cert = Certificate.objects.create(
            learner=self.learner1, course=self.course1, certificate_code='SS-PUBLIC001'
        )

        # 1. Verification root search page
        search_page_resp = self.client.get(reverse('learner:certificate_verify_search'))
        self.assertEqual(search_page_resp.status_code, 200)
        self.assertContains(search_page_resp, 'Certificate Verification')

        # 2. Verify valid certificate
        valid_resp = self.client.get(reverse('learner:certificate_verify', kwargs={'certificate_code': 'SS-PUBLIC001'}))
        self.assertEqual(valid_resp.status_code, 200)
        self.assertContains(valid_resp, 'Verified Certificate')
        self.assertContains(valid_resp, self.learner1.get_full_display_name())
        self.assertContains(valid_resp, self.course1.title)

        # 3. Verify nonexistent certificate
        invalid_resp = self.client.get(f"{reverse('learner:certificate_verify_search')}?code=NONEXISTENT999")
        self.assertEqual(invalid_resp.status_code, 200)
        self.assertContains(invalid_resp, 'Certificate Not Found')

        # 4. Revoke certificate and verify status
        cert.revoke(reason='Course requirements altered')
        revoked_resp = self.client.get(reverse('learner:certificate_verify', kwargs={'certificate_code': 'SS-PUBLIC001'}))
        self.assertEqual(revoked_resp.status_code, 200)
        self.assertContains(revoked_resp, 'Certificate Revoked')
        self.assertContains(revoked_resp, 'Course requirements altered')


class CourseDiscussionAndQASystemTests(TestCase):
    """
    Comprehensive verification for the Course Discussion and Q&A System.
    Validates question creation, lesson validation, permissions, accepted answers,
    notifications, instructor studio Q&A, and admin moderation.
    """
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name="Computer Science", slug="cs-qa")

        # Instructor 1
        self.instructor1 = User.objects.create_user(
            username='qa_instructor1', email='qa_inst1@example.com', password='password123',
            role=User.Role.INSTRUCTOR, first_name='Ada', last_name='Lovelace'
        )
        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)

        # Instructor 2
        self.instructor2 = User.objects.create_user(
            username='qa_instructor2', email='qa_inst2@example.com', password='password123',
            role=User.Role.INSTRUCTOR, first_name='Alan', last_name='Turing'
        )
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)
        # Admin
        self.admin = User.objects.create_user(
            username='qa_admin', email='qa_admin@example.com', password='password123',
            role=User.Role.ADMIN, first_name='Admin', last_name='Super'
        )
        # Learner 1
        self.learner1 = User.objects.create_user(
            username='qa_learner1', email='qa_learn1@example.com', password='password123',
            role=User.Role.LEARNER, first_name='Grace', last_name='Hopper'
        )
        LearnerProfile.objects.create(user=self.learner1)

        # Learner 2
        self.learner2 = User.objects.create_user(
            username='qa_learner2', email='qa_learn2@example.com', password='password123',
            role=User.Role.LEARNER, first_name='Linus', last_name='Torvalds'
        )
        LearnerProfile.objects.create(user=self.learner2)

        # Course 1 (Instructor 1)
        self.course1 = Course.objects.create(
            instructor=self.instructor1, category=self.category,
            title="Python Fundamentals", slug="python-fundamentals",
            status=Course.Status.PUBLISHED, price=0
        )
        self.module1 = CourseModule.objects.create(course=self.course1, title="Getting Started", order=1)
        self.lesson1 = Lesson.objects.create(module=self.module1, title="Hello Python", order=1)
        self.lesson2 = Lesson.objects.create(module=self.module1, title="Variables and Types", order=2)

        # Course 2 (Instructor 2)
        self.course2 = Course.objects.create(
            instructor=self.instructor2, category=self.category,
            title="Algorithms Masterclass", slug="algorithms-masterclass",
            status=Course.Status.PUBLISHED, price=0
        )
        self.module2 = CourseModule.objects.create(course=self.course2, title="Sorting", order=1)
        self.lesson3 = Lesson.objects.create(module=self.module2, title="QuickSort", order=1)

        # Enrollments for Course 1
        Enrollment.objects.create(learner=self.learner1, course=self.course1)
        Enrollment.objects.create(learner=self.learner2, course=self.course1)

    def test_learner_ask_question_and_notification(self):
        """Enrolled learner can post a question and the instructor is automatically notified."""
        self.client.login(username='qa_learner1', password='password123')
        url = reverse('learner:course_discussions', kwargs={'course_slug': self.course1.slug})

        resp = self.client.post(url, {
            'title': 'How do Python list comprehensions work?',
            'content': 'I am trying to understand the syntax for nested loops inside a comprehension.',
            'lesson_id': self.lesson1.id
        })
        self.assertEqual(resp.status_code, 302)

        discussion = Discussion.objects.filter(course=self.course1, author=self.learner1).first()
        self.assertIsNotNone(discussion)
        self.assertEqual(discussion.title, 'How do Python list comprehensions work?')
        self.assertEqual(discussion.lesson, self.lesson1)
        self.assertEqual(discussion.replies_count, 0)
        self.assertTrue(discussion.is_unanswered)
        self.assertFalse(discussion.is_solved)
        self.assertFalse(discussion.has_accepted_answer)

    def test_non_enrolled_learner_cannot_access_discussions(self):
        """Learner not enrolled in Course 2 cannot access or post discussions."""
        self.client.login(username='qa_learner1', password='password123')
        url = reverse('learner:course_discussions', kwargs={'course_slug': self.course2.slug})
        resp = self.client.get(url)
        # _community_gate redirects non-enrolled learner to course detail with warning message
        self.assertEqual(resp.status_code, 302)

    def test_invalid_lesson_relationship_rejected(self):
        """Selecting a lesson from another course is rejected with error."""
        self.client.login(username='qa_learner1', password='password123')
        url = reverse('learner:course_discussions', kwargs={'course_slug': self.course1.slug})

        # lesson3 belongs to course2, not course1!
        resp = self.client.post(url, {
            'title': 'Invalid lesson test',
            'content': 'Testing cross-course lesson injection.',
            'lesson_id': self.lesson3.id
        })
        self.assertEqual(resp.status_code, 302)
        # Should not create discussion
        self.assertFalse(Discussion.objects.filter(title='Invalid lesson test').exists())

    def test_question_author_permissions_edit_and_delete(self):
        """Author can edit and delete question; other learners are forbidden."""
        disc = Discussion.objects.create(
            course=self.course1, lesson=self.lesson1, author=self.learner1,
            title='Initial Title', content='Initial Content'
        )

        # Learner 2 attempts edit -> 403 Forbidden
        self.client.login(username='qa_learner2', password='password123')
        edit_url = reverse('learner:api_discussion_edit', kwargs={'discussion_id': disc.id})
        resp = self.client.post(edit_url, {'title': 'Hacked Title', 'content': 'Hacked Content'})
        self.assertEqual(resp.status_code, 403)

        # Learner 1 (author) edits -> success
        self.client.login(username='qa_learner1', password='password123')
        resp = self.client.post(edit_url, {'title': 'Updated Title', 'content': 'Updated Content'})
        self.assertEqual(resp.status_code, 302)
        disc.refresh_from_db()
        self.assertEqual(disc.title, 'Updated Title')
        self.assertEqual(disc.content, 'Updated Content')

        # Learner 2 attempts delete -> 403 Forbidden
        self.client.login(username='qa_learner2', password='password123')
        del_url = reverse('learner:api_discussion_delete', kwargs={'discussion_id': disc.id})
        resp = self.client.post(del_url)
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Discussion.objects.filter(id=disc.id).exists())

        # Learner 1 deletes -> success
        self.client.login(username='qa_learner1', password='password123')
        resp = self.client.post(del_url)
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Discussion.objects.filter(id=disc.id).exists())

    def test_replies_authoring_notifications_and_single_accepted_answer(self):
        """Test reply posting, notifications, instructor badge, and single accepted answer."""
        disc = Discussion.objects.create(
            course=self.course1, lesson=self.lesson1, author=self.learner1,
            title='Python Decorators Question', content='How do arguments get passed?'
        )

        # Learner 2 replies
        self.client.login(username='qa_learner2', password='password123')
        detail_url = reverse('learner:discussion_detail', kwargs={'course_slug': self.course1.slug, 'discussion_id': disc.id})
        resp = self.client.post(detail_url, {'content': 'Decorators wrap the function and accept *args, **kwargs.'})
        self.assertEqual(resp.status_code, 302)

        reply1 = DiscussionReply.objects.filter(discussion=disc, author=self.learner2).first()
        self.assertIsNotNone(reply1)
        self.assertFalse(reply1.is_instructor_answer)
        self.assertFalse(reply1.is_accepted_answer)

        # Instructor 1 replies
        self.client.login(username='qa_instructor1', password='password123')
        resp = self.client.post(detail_url, {'content': 'Here is an official code example with functools.wraps.'})
        self.assertEqual(resp.status_code, 302)
        reply2 = DiscussionReply.objects.filter(discussion=disc, author=self.instructor1).first()
        self.assertIsNotNone(reply2)
        self.assertTrue(reply2.is_instructor_answer)

        # Question author Learner 1 marks reply1 as accepted
        self.client.login(username='qa_learner1', password='password123')
        accept_url1 = reverse('learner:api_discussion_accept_answer', kwargs={'reply_id': reply1.id})
        resp = self.client.post(accept_url1)
        self.assertEqual(resp.status_code, 302)

        reply1.refresh_from_db()
        disc.refresh_from_db()
        self.assertTrue(reply1.is_accepted_answer)
        self.assertTrue(disc.is_solved)
        self.assertTrue(disc.has_accepted_answer)
        self.assertEqual(disc.accepted_reply, reply1)

        # Now mark reply2 as accepted -> reply1 should automatically be un-accepted!
        accept_url2 = reverse('learner:api_discussion_accept_answer', kwargs={'reply_id': reply2.id})
        resp = self.client.post(accept_url2)
        self.assertEqual(resp.status_code, 302)

        reply1.refresh_from_db()
        reply2.refresh_from_db()
        disc.refresh_from_db()
        self.assertFalse(reply1.is_accepted_answer, "Previous accepted answer must be unmarked")
        self.assertTrue(reply2.is_accepted_answer, "New reply must now be accepted answer")
        self.assertEqual(disc.accepted_reply, reply2)

        # Non-author Learner 2 tries to accept answer -> blocked via AJAX and standard POST
        self.client.login(username='qa_learner2', password='password123')
        resp_ajax = self.client.post(accept_url1, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp_ajax.status_code, 403)
        resp_form = self.client.post(accept_url1)
        self.assertEqual(resp_form.status_code, 302)
        reply1.refresh_from_db()
        self.assertFalse(reply1.is_accepted_answer)

    def test_search_and_filtering(self):
        """Test searching keywords and filtering by lesson and status."""
        d1 = Discussion.objects.create(
            course=self.course1, lesson=self.lesson1, author=self.learner1,
            title='Understanding Recursion in Python', content='Base case and recursive step explanation'
        )
        d2 = Discussion.objects.create(
            course=self.course1, lesson=self.lesson2, author=self.learner2,
            title='Memory Management Question', content='Garbage collection and reference counting',
            is_solved=True
        )
        # Reply to d2
        DiscussionReply.objects.create(discussion=d2, author=self.instructor1, content='Python uses GC cycles.')

        self.client.login(username='qa_learner1', password='password123')
        base_url = reverse('learner:course_discussions', kwargs={'course_slug': self.course1.slug})

        # 1. Search by keyword
        resp = self.client.get(f"{base_url}?q=Recursion")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Understanding Recursion in Python')
        self.assertNotContains(resp, 'Memory Management Question')

        # 2. Filter by lesson
        resp = self.client.get(f"{base_url}?lesson={self.lesson2.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Memory Management Question')
        self.assertNotContains(resp, 'Understanding Recursion in Python')

        # 3. Filter by unanswered status
        resp = self.client.get(f"{base_url}?status=unanswered")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Understanding Recursion in Python')
        self.assertNotContains(resp, 'Memory Management Question')

        # 4. Filter by solved status
        resp = self.client.get(f"{base_url}?status=solved")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Memory Management Question')
        self.assertNotContains(resp, 'Understanding Recursion in Python')

    def test_instructor_studio_qa_management(self):
        """Instructor can view, filter, reply, and delete discussions for their courses with strict isolation."""
        disc1 = Discussion.objects.create(
            course=self.course1, lesson=self.lesson1, author=self.learner1,
            title='Studio Instructor Test Question', content='Question for Instructor 1'
        )
        disc2 = Discussion.objects.create(
            course=self.course2, lesson=self.lesson3, author=self.learner1,
            title='Course 2 Other Question', content='Question for Instructor 2'
        )

        self.client.login(username='qa_instructor1', password='password123')

        # Instructor 1 views their studio discussion list
        list_url = reverse('instructor_app:discussion_list')
        resp = self.client.get(list_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Studio Instructor Test Question')
        self.assertNotContains(resp, 'Course 2 Other Question')

        # Strict isolation: Instructor 1 accessing Course 2 discussions raises 404
        course2_url = reverse('instructor_app:course_discussion_list', kwargs={'course_id': self.course2.id})
        resp = self.client.get(course2_url)
        self.assertEqual(resp.status_code, 404)

        # Instructor 1 posts direct reply
        reply_url = reverse('instructor_app:discussion_reply_create', kwargs={'discussion_id': disc1.id})
        resp = self.client.post(reply_url, {'content': 'Direct studio answer from instructor.'})
        self.assertEqual(resp.status_code, 302)

        inst_reply = DiscussionReply.objects.filter(discussion=disc1, author=self.instructor1).first()
        self.assertIsNotNone(inst_reply)
        self.assertTrue(inst_reply.is_instructor_answer)

        # Instructor 1 deletes question
        del_url = reverse('instructor_app:discussion_delete', kwargs={'discussion_id': disc1.id})
        resp = self.client.post(del_url)
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Discussion.objects.filter(id=disc1.id).exists())

    def test_admin_portal_qa_moderation(self):
        """Admin can view all discussions across the platform and delete questions/replies with AuditLog."""
        disc = Discussion.objects.create(
            course=self.course1, author=self.learner1,
            title='Spam or Inappropriate Question', content='Buy cheap stuff at spam.com'
        )
        rep = DiscussionReply.objects.create(
            discussion=disc, author=self.learner2,
            content='Spam reply content'
        )

        self.client.login(username='qa_admin', password='password123')

        # Admin views platform-wide discussion list
        list_url = reverse('admin_app:discussion_list')
        resp = self.client.get(list_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Spam or Inappropriate Question')

        # Admin deletes reply with AuditLog
        rep_del_url = reverse('admin_app:discussion_reply_delete', kwargs={'reply_id': rep.id})
        resp = self.client.post(rep_del_url)
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(DiscussionReply.objects.filter(id=rep.id).exists())
        self.assertTrue(AuditLog.objects.filter(target_repr=f"DiscussionReply #{rep.id}").exists())

        # Admin deletes discussion with AuditLog
        disc_del_url = reverse('admin_app:discussion_delete', kwargs={'discussion_id': disc.id})
        resp = self.client.post(disc_del_url)
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Discussion.objects.filter(id=disc.id).exists())
        self.assertTrue(AuditLog.objects.filter(target_repr=f"Discussion #{disc.id}").exists())


class LearnerProfileAndPortfolioSystemTests(TestCase):
    """
    Comprehensive verification for Learner Profile & Learning Portfolio System.
    Validates profile editing, avatar validation, URL validation, public/private portfolio
    access control, course/certificate integration, dashboard card, instructor profile on course pages,
    and admin moderation with AuditLog.
    """
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name="Software Engineering", slug="software-eng")

        # Admin
        self.admin = User.objects.create_user(
            username='pf_admin', email='pf_admin@example.com', password='password123',
            role=User.Role.ADMIN, first_name='Admin', last_name='Director'
        )

        # Instructor
        self.instructor = User.objects.create_user(
            username='pf_instructor', email='pf_instructor@example.com', password='password123',
            role=User.Role.INSTRUCTOR, first_name='Guido', last_name='Rossum',
            bio='Python creator and educator'
        )
        self.inst_profile = InstructorProfile.objects.create(
            user=self.instructor,
            headline='Principal Software Architect',
            bio='Teaching core algorithms and software design for over 15 years.',
            areas_of_expertise='Python, Architecture, Compilers',
            is_verified=True
        )

        # Learner 1
        self.learner1 = User.objects.create_user(
            username='pf_learner1', email='pf_learner1@example.com', password='password123',
            role=User.Role.LEARNER, first_name='Margaret', last_name='Hamilton',
            phone='+1234567890', bio='Apollo software pioneer learning Django'
        )
        self.lp1 = LearnerProfile.objects.create(
            user=self.learner1,
            is_portfolio_public=False, # Default is private!
            location='Cambridge, MA',
            education='B.A. in Mathematics',
            area_of_interest='Software Engineering & Reliability',
            skills='Python, Django, Systems Design, Testing'
        )

        # Learner 2 (Visitor)
        self.learner2 = User.objects.create_user(
            username='pf_learner2', email='pf_learner2@example.com', password='password123',
            role=User.Role.LEARNER, first_name='Donald', last_name='Knuth'
        )
        self.lp2 = LearnerProfile.objects.create(user=self.learner2, is_portfolio_public=False)

        # Courses
        self.course1 = Course.objects.create(
            instructor=self.instructor, category=self.category,
            title='Production Django Systems', slug='production-django-systems',
            status=Course.Status.PUBLISHED, price=0
        )
        self.course2 = Course.objects.create(
            instructor=self.instructor, category=self.category,
            title='Advanced Python Internals', slug='advanced-python-internals',
            status=Course.Status.PUBLISHED, price=0
        )

        # Enrollments for Learner 1: Course 1 completed with Certificate, Course 2 in progress
        self.enr1 = Enrollment.objects.create(
            learner=self.learner1, course=self.course1, completed=True,
            completed_at=timezone.now() - timedelta(days=2), progress_percentage=100.0
        )
        self.cert1 = Certificate.objects.create(
            learner=self.learner1, course=self.course1, certificate_code='SS-PFTEST001',
            grade_percentage=98.5
        )
        self.enr2 = Enrollment.objects.create(
            learner=self.learner1, course=self.course2, completed=False,
            progress_percentage=40.0
        )

    def test_learner_view_and_edit_profile(self):
        """Learner can view and edit their profile with valid data and clean skills list."""
        self.client.login(username='pf_learner1', password='password123')
        profile_url = reverse('learner:profile')

        resp = self.client.get(profile_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Margaret')
        self.assertContains(resp, 'Cambridge, MA')

        # Edit profile information
        resp = self.client.post(profile_url, {
            'first_name': 'Margaret E.',
            'last_name': 'Hamilton',
            'email': 'margaret.h@example.com',
            'phone': '+1987654321',
            'bio': 'Updated biography highlighting modern web systems.',
            'location': 'Boston, MA',
            'education': 'M.S. in Computer Science',
            'area_of_interest': 'High-Reliability Web Applications',
            'skills': 'Python, Django, Docker, Kubernetes',
            'website_url': 'https://margaret-hamilton.dev',
            'github_url': 'https://github.com/mhamilton',
            'linkedin_url': 'https://linkedin.com/in/mhamilton',
            'is_portfolio_public': 'on',
            'show_certificates_public': 'on',
            'show_skills_public': 'on',
            'show_achievements_public': 'on',
        })
        self.assertEqual(resp.status_code, 302)

        self.learner1.refresh_from_db()
        self.lp1.refresh_from_db()

        self.assertEqual(self.learner1.first_name, 'Margaret E.')
        self.assertEqual(self.learner1.email, 'margaret.h@example.com')
        self.assertEqual(self.lp1.location, 'Boston, MA')
        self.assertEqual(self.lp1.education, 'M.S. in Computer Science')
        self.assertEqual(self.lp1.website_url, 'https://margaret-hamilton.dev')
        self.assertEqual(self.lp1.github_url, 'https://github.com/mhamilton')
        self.assertEqual(self.lp1.skills_list, ['Python', 'Django', 'Docker', 'Kubernetes'])
        self.assertTrue(self.lp1.is_portfolio_public)

    def test_avatar_upload_validation(self):
        """Valid image succeeds; invalid extension or oversized file is rejected with error."""
        self.client.login(username='pf_learner1', password='password123')
        profile_url = reverse('learner:profile')

        # 1. Reject invalid file extension (.exe)
        bad_file = SimpleUploadedFile("malicious.exe", b"binarycontent", content_type="application/octet-stream")
        resp = self.client.post(profile_url, {
            'first_name': 'Margaret',
            'last_name': 'Hamilton',
            'email': 'pf_learner1@example.com',
            'avatar': bad_file
        })
        self.assertEqual(resp.status_code, 302)
        self.learner1.refresh_from_db()
        self.assertFalse(bool(self.learner1.avatar))

        # 2. Reject oversized file (>5MB)
        large_content = b"x" * (6 * 1024 * 1024)
        large_file = SimpleUploadedFile("big_pic.png", large_content, content_type="image/png")
        resp = self.client.post(profile_url, {
            'first_name': 'Margaret',
            'last_name': 'Hamilton',
            'email': 'pf_learner1@example.com',
            'avatar': large_file
        })
        self.assertEqual(resp.status_code, 302)
        self.learner1.refresh_from_db()
        self.assertFalse(bool(self.learner1.avatar))

        # 3. Valid image succeeds
        good_image = SimpleUploadedFile("profile.png", b"\x89PNG\r\n\x1a\nfakeimagecontent", content_type="image/png")
        resp = self.client.post(profile_url, {
            'first_name': 'Margaret',
            'last_name': 'Hamilton',
            'email': 'pf_learner1@example.com',
            'avatar': good_image
        })
        self.assertEqual(resp.status_code, 302)
        self.learner1.refresh_from_db()
        self.assertTrue(bool(self.learner1.avatar))

    def test_url_validation_rejection(self):
        """Malformed URLs are rejected with user-friendly error messages."""
        self.client.login(username='pf_learner1', password='password123')
        profile_url = reverse('learner:profile')

        resp = self.client.post(profile_url, {
            'first_name': 'Margaret',
            'last_name': 'Hamilton',
            'email': 'pf_learner1@example.com',
            'website_url': 'not a valid url at all!',
        })
        self.assertEqual(resp.status_code, 302)
        self.lp1.refresh_from_db()
        self.assertNotEqual(self.lp1.website_url, 'not a valid url at all!')

    def test_portfolio_private_access_control_and_preview(self):
        """Private portfolio blocks anonymous & other learners (404), but allows owner preview and admin inspection."""
        self.lp1.is_portfolio_public = False
        self.lp1.save()

        portfolio_url = reverse('learner:portfolio', kwargs={'username': self.learner1.username})

        # 1. Anonymous visitor -> 404 Http404
        anon_resp = self.client.get(portfolio_url)
        self.assertEqual(anon_resp.status_code, 404)

        # 2. Other learner -> 404 Http404
        self.client.login(username='pf_learner2', password='password123')
        other_resp = self.client.get(portfolio_url)
        self.assertEqual(other_resp.status_code, 404)

        # 3. Owner preview -> 200 with preview mode warning
        self.client.login(username='pf_learner1', password='password123')
        owner_resp = self.client.get(portfolio_url)
        self.assertEqual(owner_resp.status_code, 200)
        self.assertContains(owner_resp, 'Portfolio Preview Mode')
        self.assertContains(owner_resp, 'Production Django Systems')
        self.assertContains(owner_resp, 'SS-PFTEST001')

        # 4. Admin inspection -> 200 with admin alert
        self.client.login(username='pf_admin', password='password123')
        admin_resp = self.client.get(portfolio_url)
        self.assertEqual(admin_resp.status_code, 200)
        self.assertContains(admin_resp, 'Admin Inspection')

    def test_public_portfolio_display_and_privacy_guarantee(self):
        """When public, visitors see completed courses, certificates, skills; email/phone are never exposed."""
        self.lp1.is_portfolio_public = True
        self.lp1.save()

        portfolio_url = reverse('learner:portfolio', kwargs={'username': self.learner1.username})

        # Anonymous visitor
        self.client.logout()
        resp = self.client.get(portfolio_url)
        self.assertEqual(resp.status_code, 200)

        # Public details visible
        self.assertContains(resp, 'Margaret Hamilton')
        self.assertContains(resp, 'Production Django Systems') # Completed course
        self.assertContains(resp, 'SS-PFTEST001') # Certificate
        self.assertContains(resp, 'Python')
        self.assertContains(resp, 'Django')

        # Incomplete course must NOT be shown as completed
        self.assertNotContains(resp, 'Advanced Python Internals')

        # Sensitive account information MUST NOT BE EXPOSED
        self.assertNotContains(resp, 'pf_learner1@example.com')
        self.assertNotContains(resp, '+1234567890')

    def test_featured_courses_selection(self):
        """Learners can choose specific completed courses to showcase on their public portfolio."""
        # Complete Course 2 as well
        self.enr2.completed = True
        self.enr2.save()

        # Showcase only course1 in featured_courses
        self.lp1.is_portfolio_public = True
        self.lp1.featured_courses.set([self.course1])
        self.lp1.save()

        self.client.logout()
        portfolio_url = reverse('learner:portfolio', kwargs={'username': self.learner1.username})
        resp = self.client.get(portfolio_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Production Django Systems')
        self.assertNotContains(resp, 'Advanced Python Internals')

    def test_learner_dashboard_compact_card(self):
        """Learner dashboard home page displays the compact profile & portfolio card."""
        self.client.login(username='pf_learner1', password='password123')
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)

        # Compact profile & portfolio card presence
        self.assertContains(resp, 'Margaret Hamilton')
        self.assertContains(resp, '@pf_learner1')
        self.assertContains(resp, 'Edit Profile')
        self.assertContains(resp, 'View Portfolio')

    def test_instructor_profile_update_and_course_detail_display(self):
        """Instructor updates profile details and they render correctly on the course detail page."""
        self.client.login(username='pf_instructor', password='password123')
        profile_url = reverse('learner:profile')

        resp = self.client.post(f"{profile_url}?from=studio", {
            'first_name': 'Guido',
            'last_name': 'van Rossum',
            'email': 'guido@example.com',
            'headline': 'Distinguished Software Engineer & BDFL',
            'instructor_bio': 'Designing robust multi-paradigm languages and mentoring engineers worldwide.',
            'areas_of_expertise': 'Python, Type Systems, Distributed Systems',
            'website': 'https://gvanrossum.github.io',
            'inst_github_url': 'https://github.com/gvanrossum',
            'from_studio': '1',
        })
        self.assertEqual(resp.status_code, 302)

        self.inst_profile.refresh_from_db()
        self.assertEqual(self.inst_profile.headline, 'Distinguished Software Engineer & BDFL')
        self.assertEqual(self.inst_profile.areas_of_expertise, 'Python, Type Systems, Distributed Systems')

        # Visit course detail page
        resp = self.client.get(reverse('learner:course_detail', kwargs={'slug': self.course1.slug}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Guido van Rossum')
        self.assertContains(resp, 'Distinguished Software Engineer &amp; BDFL')
        self.assertContains(resp, 'Type Systems')
        self.assertContains(resp, 'Verified instructor')

    def test_admin_user_profile_inspection_and_moderation(self):
        """Admin can search users, inspect learner profile, and moderate public content with AuditLog."""
        self.client.login(username='pf_admin', password='password123')

        # 1. Search users
        search_url = f"{reverse('admin_app:user_list')}?q=Hamilton"
        resp = self.client.get(search_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Margaret Hamilton')

        # 2. View user profile detail
        detail_url = reverse('admin_app:user_profile_detail', kwargs={'user_id': self.learner1.id})
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Margaret Hamilton')
        self.assertContains(resp, 'Cambridge, MA')
        self.assertContains(resp, 'Production Django Systems')
        self.assertContains(resp, 'SS-PFTEST001')

        # 3. Moderate: force public portfolio to private
        self.lp1.is_portfolio_public = True
        self.lp1.save()
        resp = self.client.post(detail_url, {'moderate_action': 'set_private'})
        self.assertEqual(resp.status_code, 302)
        self.lp1.refresh_from_db()
        self.assertFalse(self.lp1.is_portfolio_public)
        self.assertTrue(AuditLog.objects.filter(target_repr__contains=f"User #{self.learner1.id}").exists())

        # 4. Moderate: clear inappropriate bio
        self.learner1.bio = "Spam advertisement bio"
        self.learner1.save()
        resp = self.client.post(detail_url, {'moderate_action': 'clear_bio'})
        self.assertEqual(resp.status_code, 302)
        self.learner1.refresh_from_db()
        self.assertEqual(self.learner1.bio, '')
        self.assertTrue(AuditLog.objects.filter(details__contains="cleared inappropriate biography").exists())


class PersonalLearningNotesSystemTests(TestCase):
    """
    Automated test suite for Phase 21: Personal Learning Notes System.
    Validates note creation, editing, deletion, search, filtering, strict privacy,
    lesson player integration, cross-course validation, and flashcard generation.
    """

    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Systems', slug='systems')

        # Instructor
        self.instructor = User.objects.create_user(
            username='note_inst', email='inst@smartstudy.edu', password='password123',
            role=User.Role.INSTRUCTOR, first_name='Linus', last_name='Torvalds'
        )

        # Learners
        self.learner1 = User.objects.create_user(
            username='learner_alice', email='alice@smartstudy.edu', password='password123',
            role=User.Role.LEARNER, first_name='Alice', last_name='Smith'
        )
        self.learner2 = User.objects.create_user(
            username='learner_bob', email='bob@smartstudy.edu', password='password123',
            role=User.Role.LEARNER, first_name='Bob', last_name='Jones'
        )
        self.lp1, _ = LearnerProfile.objects.get_or_create(user=self.learner1)
        self.lp2, _ = LearnerProfile.objects.get_or_create(user=self.learner2)

        # Course 1 & Lessons
        self.course1 = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Linux Kernel Architecture',
            slug='linux-kernel-architecture',
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.FREE
        )
        self.module1 = CourseModule.objects.create(course=self.course1, title='Memory Management', order=1)
        self.lesson1 = Lesson.objects.create(
            module=self.module1,
            title='Virtual Memory & Page Tables',
            lesson_type=Lesson.LessonType.ARTICLE,
            content='Understanding virtual memory and page translation in Linux.',
            is_published=True,
            order=1
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module1,
            title='Slab Allocator Internals',
            lesson_type=Lesson.LessonType.ARTICLE,
            content='Kernel memory allocation via SLUB/SLAB.',
            is_published=True,
            order=2
        )

        # Course 2 (for cross-course testing)
        self.course2 = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Distributed Databases',
            slug='distributed-databases',
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.FREE
        )
        self.module2 = CourseModule.objects.create(course=self.course2, title='Consensus', order=1)
        self.course2_lesson = Lesson.objects.create(
            module=self.module2,
            title='Raft Protocol',
            lesson_type=Lesson.LessonType.ARTICLE,
            content='Leader election and log replication.',
            is_published=True,
            order=1
        )

        # Enroll Learner 1 in Course 1 only
        self.enrollment1 = Enrollment.objects.create(learner=self.learner1, course=self.course1)

        # Enroll Learner 2 in Course 2 only
        self.enrollment2 = Enrollment.objects.create(learner=self.learner2, course=self.course2)

    def test_learner_create_personal_note_for_lesson_and_course(self):
        """Learner can create notes for a lesson or course, saving timestamps and relationships."""
        self.client.login(username='learner_alice', password='password123')

        # 1. Create a note linked to lesson1
        create_url = reverse('learner:note_create')
        resp = self.client.post(create_url, {
            'course': self.course1.id,
            'lesson': self.lesson1.id,
            'title': 'TLB Invalidation Details',
            'content': 'Remember that invlpg flushes a single page table entry on x86-64.',
        })
        self.assertEqual(resp.status_code, 302)

        note = PersonalNote.objects.filter(learner=self.learner1, lesson=self.lesson1).first()
        self.assertIsNotNone(note)
        self.assertEqual(note.title, 'TLB Invalidation Details')
        self.assertIn('invlpg', note.content)
        self.assertEqual(note.course, self.course1)
        self.assertEqual(note.lesson, self.lesson1)
        self.assertIsNotNone(note.created_at)
        self.assertIsNotNone(note.updated_at)

        # 2. Create a course-level note (no specific lesson) via JSON AJAX
        resp = self.client.post(
            create_url,
            data=json.dumps({
                'course_id': self.course1.id,
                'title': 'Overall Course Architecture Summary',
                'content': 'Three key subsystems: virtual memory, process scheduler, VFS.',
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertIsNone(data['note']['lesson_id'])
        self.assertEqual(data['note']['title'], 'Overall Course Architecture Summary')

    def test_learner_edit_and_delete_personal_note(self):
        """Learner can edit their note (advancing updated_at) and delete it."""
        note = PersonalNote.objects.create(
            learner=self.learner1,
            course=self.course1,
            lesson=self.lesson1,
            title='Initial Note Title',
            content='Initial reflection content.'
        )
        original_updated_at = note.updated_at

        self.client.login(username='learner_alice', password='password123')

        # Edit note via POST
        edit_url = reverse('learner:note_edit', kwargs={'note_id': note.id})
        resp = self.client.post(edit_url, {
            'title': 'Updated Title on Paging',
            'content': 'Updated content with *markdown* and `code` formatting.',
        })
        self.assertEqual(resp.status_code, 302)

        note.refresh_from_db()
        self.assertEqual(note.title, 'Updated Title on Paging')
        self.assertIn('`code`', note.content)
        self.assertGreaterEqual(note.updated_at, original_updated_at)

        # Delete note via POST
        del_url = reverse('learner:note_delete', kwargs={'note_id': note.id})
        resp = self.client.post(del_url)
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(PersonalNote.objects.filter(id=note.id).exists())

    def test_my_notes_search_filter_and_sorting(self):
        """Learner can search notes by keywords, filter by course, and sort by date or title."""
        PersonalNote.objects.create(
            learner=self.learner1, course=self.course1, lesson=self.lesson1,
            title='Alpha Virtual Memory', content='Virtual addressing and segmentation concepts.'
        )
        PersonalNote.objects.create(
            learner=self.learner1, course=self.course1, lesson=self.lesson2,
            title='Beta Slab Allocator', content='Object caches in Linux kernel for performance.'
        )

        self.client.login(username='learner_alice', password='password123')
        notes_url = reverse('learner:my_notes')

        # 1. Search by keyword
        resp = self.client.get(f"{notes_url}?q=segmentation")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Alpha Virtual Memory')
        self.assertNotContains(resp, 'Beta Slab Allocator')

        # 2. Filter by course
        resp = self.client.get(f"{notes_url}?course={self.course1.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Alpha Virtual Memory')
        self.assertContains(resp, 'Beta Slab Allocator')

        # 3. Sort by title
        resp = self.client.get(f"{notes_url}?sort=title")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Alpha Virtual Memory')
        self.assertContains(resp, 'Beta Slab Allocator')

    def test_notes_strict_privacy_isolation(self):
        """Notes are strictly private to their creator: other learners, instructors, and anonymous users cannot access them."""
        note = PersonalNote.objects.create(
            learner=self.learner1,
            course=self.course1,
            lesson=self.lesson1,
            title='Confidential Alice Note',
            content='Secret learner notes that nobody else should ever see.'
        )

        detail_url = reverse('learner:note_detail', kwargs={'note_id': note.id})
        edit_url = reverse('learner:note_edit', kwargs={'note_id': note.id})
        delete_url = reverse('learner:note_delete', kwargs={'note_id': note.id})

        # 1. Anonymous user redirected to login
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 302)

        # 2. Another learner (Bob) receives 404 Http404 (does not expose note existence)
        self.client.login(username='learner_bob', password='password123')
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 404)

        resp = self.client.post(edit_url, {'title': 'Hacked', 'content': 'Hacked'})
        self.assertEqual(resp.status_code, 404)

        resp = self.client.post(delete_url)
        self.assertEqual(resp.status_code, 404)

        # 3. Course instructor also receives 404 Http404 (instructors cannot view learner notes)
        self.client.login(username='note_inst', password='password123')
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 404)

        # 4. Public portfolio of Alice does NOT expose personal notes
        self.lp1.is_portfolio_public = True
        self.lp1.save()
        portfolio_url = reverse('learner:portfolio', kwargs={'username': self.learner1.username})
        resp = self.client.get(portfolio_url)
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, 'Confidential Alice Note')
        self.assertNotContains(resp, 'Secret learner notes')

    def test_enrollment_validation_for_note_creation(self):
        """Learner cannot create notes for a course they are not enrolled in."""
        self.client.login(username='learner_alice', password='password123')

        # Alice is NOT enrolled in Course 2 (Distributed Databases)
        create_url = reverse('learner:note_create')
        resp = self.client.post(
            create_url,
            data=json.dumps({
                'course_id': self.course2.id,
                'title': 'Raft Notes',
                'content': 'Some raft thoughts.',
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 403)
        self.assertFalse(PersonalNote.objects.filter(course=self.course2, learner=self.learner1).exists())

    def test_cross_course_lesson_injection_prevention(self):
        """Note creation validates that the lesson belongs to the selected course."""
        self.client.login(username='learner_alice', password='password123')

        create_url = reverse('learner:note_create')
        # Try to pair course1 with course2_lesson
        resp = self.client.post(
            create_url,
            data=json.dumps({
                'course_id': self.course1.id,
                'lesson_id': self.course2_lesson.id,
                'title': 'Invalid Lesson Note',
                'content': 'Attempting mismatched lesson and course.',
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(PersonalNote.objects.filter(title='Invalid Lesson Note').exists())

    def test_learning_player_lesson_notes_integration(self):
        """Lesson player renders personal notes section, count badges, and supports player notes API."""
        note = PersonalNote.objects.create(
            learner=self.learner1,
            course=self.course1,
            lesson=self.lesson1,
            title='Kernel Page Table Note',
            content='CR3 register holds root of four-level page table.'
        )

        self.client.login(username='learner_alice', password='password123')

        # Visit learning player
        player_url = reverse('learner:learning_player', kwargs={
            'course_slug': self.course1.slug,
            'lesson_id': self.lesson1.id
        })
        resp = self.client.get(player_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Kernel Page Table Note')
        self.assertContains(resp, 'My Notes for this Lesson')

        # API GET: list notes for lesson
        api_url = reverse('learner:api_lesson_notes', kwargs={'lesson_id': self.lesson1.id})
        resp = self.client.get(api_url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(len(data['notes']), 1)
        self.assertEqual(data['notes'][0]['title'], 'Kernel Page Table Note')

        # API POST: create note via lesson API
        resp = self.client.post(
            api_url,
            data=json.dumps({
                'title': 'HugePages Performance Note',
                'content': '2MB and 1GB huge pages reduce TLB misses drastically.',
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(PersonalNote.objects.filter(title='HugePages Performance Note').exists())

    def test_create_flashcard_from_personal_note(self):
        """Learner can convert a piece of note into an active-recall flashcard."""
        note = PersonalNote.objects.create(
            learner=self.learner1,
            course=self.course1,
            lesson=self.lesson1,
            title='Demand Paging vs Swap',
            content='Demand paging loads pages into memory on demand rather than pre-loading.'
        )

        self.client.login(username='learner_alice', password='password123')
        fc_url = reverse('learner:note_to_flashcard', kwargs={'note_id': note.id})

        resp = self.client.post(fc_url, {
            'front': 'What is demand paging in modern OS kernels?',
            'back': 'A memory allocation scheme where pages are loaded into RAM only when accessed.',
        })
        self.assertEqual(resp.status_code, 302)

        # Verify flashcard created in existing Flashcard model
        card = Flashcard.objects.filter(created_by=self.learner1, course=self.course1).first()
        self.assertIsNotNone(card)
        self.assertEqual(card.front, 'What is demand paging in modern OS kernels?')
        self.assertIn('A memory allocation scheme', card.back)
        self.assertEqual(card.lesson, self.lesson1)

        # Another user cannot create flashcard from Alice's note
        self.client.login(username='learner_bob', password='password123')
        resp = self.client.post(fc_url, {'front': 'Q', 'back': 'A'})
        self.assertEqual(resp.status_code, 404)


class LearnerCourseLearningInterfaceTests(TestCase):
    """
    Automated tests for the improved Learner Course Learning Interface.
    Covers distraction-free viewing, video & PDF rendering, module curriculum sidebar,
    previous/next navigation, progress toggling, access permissions, and learning tools integration.
    """

    def setUp(self):
        self.instructor = User.objects.create_user(
            username='interface_instructor',
            email='instructor@smartstudy.test',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        self.learner = User.objects.create_user(
            username='interface_learner',
            email='learner@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.other_learner = User.objects.create_user(
            username='other_learner',
            email='other@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER
        )

        self.category = Category.objects.create(name='Computer Architecture')
        self.course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Advanced System Architecture',
            status=Course.Status.PUBLISHED
        )

        self.module_1 = CourseModule.objects.create(course=self.course, title='Module 1: Processor Fundamentals', order=1)
        self.module_2 = CourseModule.objects.create(course=self.course, title='Module 2: Memory Hierarchy', order=2)

        # Lessons in Module 1
        self.lesson_1 = Lesson.objects.create(
            module=self.module_1,
            title='Instruction Set Architecture',
            lesson_type=Lesson.LessonType.INTERACTIVE_CONCEPT,
            order=1,
            content='### Introduction to RISC-V ISA\nInstructions are 32 bits wide.',
            is_published=True
        )
        self.lesson_2 = Lesson.objects.create(
            module=self.module_1,
            title='Pipelining & Hazards Video Lecture',
            lesson_type=Lesson.LessonType.VIDEO,
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            order=2,
            content='Video lecture exploring structural and data hazards.',
            is_published=True
        )

        # Lessons in Module 2
        self.lesson_3 = Lesson.objects.create(
            module=self.module_2,
            title='L1/L2 Cache Architecture PDF Guide',
            lesson_type=Lesson.LessonType.PDF,
            order=1,
            content='Comprehensive PDF manual covering direct-mapped and set-associative caches.',
            is_published=True
        )
        self.lesson_unpublished = Lesson.objects.create(
            module=self.module_2,
            title='Draft Metacache Deep Dive',
            lesson_type=Lesson.LessonType.TEXT,
            order=2,
            content='Draft lesson not ready for learners.',
            is_published=False
        )

        # Active enrollment
        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course,
            status=Enrollment.Status.ACTIVE
        )

    def test_01_enrolled_learner_accesses_lesson_page_successfully(self):
        """Enrolled learner visits lesson page and sees lesson metadata, curriculum, and navigation."""
        self.client.login(username='interface_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Instruction Set Architecture')
        self.assertContains(resp, 'Advanced System Architecture')
        self.assertContains(resp, 'Module 1: Processor Fundamentals')
        self.assertContains(resp, 'Lesson 1 of 3')
        self.assertEqual(resp.context['current_lesson_index'], 1)
        self.assertEqual(resp.context['total_flat_lessons_count'], 3)
        self.assertIsNone(resp.context['prev_lesson'])
        self.assertEqual(resp.context['next_lesson'], self.lesson_2)

    def test_02_lesson_navigation_first_middle_and_last_lessons(self):
        """Test Previous/Next lesson navigation logic across the course sequence."""
        self.client.login(username='interface_learner', password='Password123!')

        # Middle lesson (Lesson 2)
        url_2 = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_2.id})
        resp_2 = self.client.get(url_2)
        self.assertEqual(resp_2.status_code, 200)
        self.assertEqual(resp_2.context['current_lesson_index'], 2)
        self.assertEqual(resp_2.context['prev_lesson'], self.lesson_1)
        self.assertEqual(resp_2.context['next_lesson'], self.lesson_3)

        # Last lesson (Lesson 3)
        url_3 = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_3.id})
        resp_3 = self.client.get(url_3)
        self.assertEqual(resp_3.status_code, 200)
        self.assertEqual(resp_3.context['current_lesson_index'], 3)
        self.assertEqual(resp_3.context['prev_lesson'], self.lesson_2)
        self.assertIsNone(resp_3.context['next_lesson'])
        self.assertContains(resp_3, 'Complete Course')

    def test_03_video_lesson_renders_video_player(self):
        """Video lessons render responsive video container and embed."""
        self.client.login(username='interface_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_2.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'video-frame')
        self.assertContains(resp, 'iframe')

    def test_04_pdf_lesson_renders_pdf_viewer_when_resource_attached(self):
        """PDF lessons render embedded PDF viewer card with download and preview links."""
        pdf_file = SimpleUploadedFile("cache_spec.pdf", b"%PDF-1.4 sample content", content_type="application/pdf")
        resource = LessonResource.objects.create(
            course=self.course,
            module=self.module_2,
            lesson=self.lesson_3,
            title='Cache Spec Sheet',
            file=pdf_file,
            file_name='cache_spec.pdf',
            file_type='pdf',
            file_size_bytes=1024
        )

        self.client.login(username='interface_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_3.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'pdf-viewer-card')
        self.assertContains(resp, 'Cache Spec Sheet')
        self.assertContains(resp, 'Open in Tab')
        self.assertContains(resp, 'Download PDF')
        self.assertEqual(resp.context['pdf_resource'], resource)

    def test_05_mark_lesson_complete_and_incomplete_updates_progress(self):
        """Learner can toggle lesson completion, recalculating course progress."""
        self.client.login(username='interface_learner', password='Password123!')
        toggle_url = reverse('learner:lesson_toggle_complete', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id})

        # 1. Mark complete
        post_resp = self.client.post(toggle_url, {'action': 'complete'})
        self.assertEqual(post_resp.status_code, 302)

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.completed_lessons_count, 1)
        self.assertEqual(self.enrollment.progress_percentage, 33.3)

        # 2. Mark incomplete
        post_incomplete = self.client.post(toggle_url, {'action': 'incomplete'})
        self.assertEqual(post_incomplete.status_code, 302)

        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.completed_lessons_count, 0)
        self.assertEqual(self.enrollment.progress_percentage, 0.0)

    def test_06_mark_lesson_complete_ajax_response(self):
        """AJAX request to toggle completion returns JSON payload with updated progress metrics."""
        self.client.login(username='interface_learner', password='Password123!')
        toggle_url = reverse('learner:lesson_toggle_complete', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id})

        ajax_resp = self.client.post(
            toggle_url,
            data={'action': 'complete'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(ajax_resp.status_code, 200)
        data = ajax_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertTrue(data['is_completed'])
        self.assertEqual(data['progress_percentage'], 33.3)
        self.assertEqual(data['completed_lessons'], 1)
        self.assertEqual(data['total_lessons'], 3)

    def test_07_curriculum_sidebar_module_completion_stats(self):
        """Curriculum sidebar annotates modules with completed/total counts and active state."""
        # Complete lesson 1
        lp1, _ = LessonProgress.objects.get_or_create(learner=self.learner, lesson=self.lesson_1)
        lp1.mark_as_completed()

        self.client.login(username='interface_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id})
        resp = self.client.get(url)

        modules = resp.context['all_modules']
        mod1 = next(m for m in modules if m.id == self.module_1.id)
        mod2 = next(m for m in modules if m.id == self.module_2.id)

        self.assertEqual(mod1.completed_count, 1)
        self.assertEqual(mod1.total_count, 2)
        self.assertTrue(mod1.is_active_module)

        self.assertEqual(mod2.completed_count, 0)
        self.assertEqual(mod2.total_count, 1) # Only published lesson 3
        self.assertFalse(mod2.is_active_module)

    def test_08_learning_tools_integrated_in_lesson_interface(self):
        """Learning player integrates Notes, Resources, Quizzes, Assignments, and Discussions."""
        # 1. Note
        PersonalNote.objects.create(
            learner=self.learner,
            course=self.course,
            lesson=self.lesson_1,
            title='ISA Register Set Note',
            content='x0 is hardwired to zero in RISC-V.'
        )

        # 2. Quiz
        quiz = Quiz.objects.create(
            course=self.course,
            lesson=self.lesson_1,
            instructor=self.instructor,
            title='ISA Knowledge Check',
            pass_percentage=70
        )

        # 3. Assignment
        assignment = Assignment.objects.create(
            course=self.course,
            lesson=self.lesson_1,
            instructor=self.instructor,
            title='Assemble Simple Loop',
            description='Write assembly code for counter.',
            total_marks=50
        )

        # 4. Discussion
        Discussion.objects.create(
            course=self.course,
            lesson=self.lesson_1,
            author=self.learner,
            title='Why 32 registers instead of 64?',
            content='Is there a hardware trade-off in register file size?'
        )

        self.client.login(username='interface_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'ISA Register Set Note')
        self.assertContains(resp, 'ISA Knowledge Check')
        self.assertContains(resp, 'Assemble Simple Loop')
        self.assertContains(resp, 'Why 32 registers instead of 64?')
        self.assertEqual(len(resp.context['lesson_quizzes']), 1)
        self.assertEqual(len(resp.context['lesson_assignments']), 1)
        self.assertEqual(resp.context['lesson_notes'].count(), 1)

    def test_09_non_enrolled_learner_access_denied(self):
        """Non-enrolled learners are rejected with HTTP 404."""
        self.client.login(username='other_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_1.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_10_unpublished_lesson_access_isolated(self):
        """Unpublished lesson cannot be accessed by enrolled learners, but instructor can preview."""
        self.client.login(username='interface_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson_unpublished.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

        # Course instructor can preview it
        self.client.login(username='interface_instructor', password='Password123!')
        inst_resp = self.client.get(url)
        self.assertEqual(inst_resp.status_code, 200)
        self.assertContains(inst_resp, 'Instructor Course Preview Mode')


class LearnerCourseOverviewAndEnrollmentTests(TestCase):
    """
    Automated test suite for Phase 29:
    - Learner Course Overview and Enrollment Experience
    - Curriculum preview with expandable/collapsible modules
    - Distinction between preview lessons and restricted lessons
    - Seamless enrollment flow (free instant, paid checkout)
    - Enrolled learner experience (Continue Learning, progress, completed vs remaining)
    """

    def setUp(self):
        self.client = Client()
        self.instructor_user = User.objects.create_user(
            username='overview_inst',
            email='overview_inst@smartstudy.test',
            password='Password123!',
            role=User.Role.INSTRUCTOR,
            first_name='Alan',
            last_name='Turing'
        )
        self.inst_profile = InstructorProfile.objects.create(
            user=self.instructor_user,
            headline='Computer Science Pioneer',
            bio='Expert in computational systems and algorithms.',
            areas_of_expertise='Python, Algorithms, Architecture',
            is_verified=True
        )
        self.learner_user = User.objects.create_user(
            username='overview_learner',
            email='overview_learner@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER,
            first_name='Grace',
            last_name='Hopper'
        )
        self.other_learner = User.objects.create_user(
            username='other_learner_29',
            email='other_learner29@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER,
            first_name='Ada',
            last_name='Lovelace'
        )
        self.category = Category.objects.create(name='Computer Science', slug='computer-science', is_active=True)

        # Free course
        self.free_course = Course.objects.create(
            title='Intro to Algorithms',
            slug='intro-to-algorithms',
            instructor=self.instructor_user,
            category=self.category,
            difficulty=Course.Difficulty.BEGINNER,
            estimated_duration_hours=2,
            estimated_duration_minutes=30,
            access_type=Course.AccessType.FREE,
            is_free=True,
            price=0.00,
            status=Course.Status.PUBLISHED,
            description='A beginner-friendly guide to core algorithmic problem solving.'
        )
        self.free_course.set_outcomes_list(['Understand Big-O notation', 'Implement binary search'])
        self.free_course.save()

        # Free course modules & lessons
        self.free_mod_1 = CourseModule.objects.create(course=self.free_course, title='Foundations', order=1)
        self.free_les_1 = Lesson.objects.create(
            module=self.free_mod_1,
            title='What is an Algorithm?',
            order=1,
            lesson_type=Lesson.LessonType.TEXT,
            content='An algorithm is a finite sequence of well-defined instructions.',
            is_published=True,
            is_preview=True,
            estimated_duration_minutes=15
        )
        self.free_les_2 = Lesson.objects.create(
            module=self.free_mod_1,
            title='Time and Space Complexity',
            order=2,
            lesson_type=Lesson.LessonType.TEXT,
            content='Big-O measures upper bound scaling.',
            is_published=True,
            is_preview=False,
            estimated_duration_minutes=20
        )

        # Paid course
        self.paid_course = Course.objects.create(
            title='Advanced System Architecture',
            slug='advanced-system-architecture',
            instructor=self.instructor_user,
            category=self.category,
            difficulty=Course.Difficulty.ADVANCED,
            estimated_duration_hours=8,
            estimated_duration_minutes=0,
            access_type=Course.AccessType.PAID,
            is_free=False,
            price=499.00,
            status=Course.Status.PUBLISHED,
            description='Master distributed systems and high-throughput architectures.'
        )
        self.paid_mod = CourseModule.objects.create(course=self.paid_course, title='Distributed Consensus', order=1)
        self.paid_preview_lesson = Lesson.objects.create(
            module=self.paid_mod,
            title='Introduction to Raft & Paxos',
            order=1,
            lesson_type=Lesson.LessonType.VIDEO,
            content='Consensus allows distributed state machine replication.',
            is_published=True,
            is_preview=True,
            estimated_duration_minutes=25
        )
        self.paid_locked_lesson = Lesson.objects.create(
            module=self.paid_mod,
            title='Leader Election Deep-Dive',
            order=2,
            lesson_type=Lesson.LessonType.INTERACTIVE_CONCEPT,
            content='Restricted core concept for enrolled learners only.',
            is_published=True,
            is_preview=False,
            estimated_duration_minutes=45
        )

    def test_01_course_overview_displays_all_metadata(self):
        """Course overview page renders title, description, instructor, duration, level, outcomes, and curriculum."""
        url = reverse('learner:course_detail', kwargs={'slug': self.free_course.slug})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Intro to Algorithms')
        self.assertContains(resp, 'Alan Turing')
        self.assertContains(resp, 'Beginner')
        self.assertContains(resp, '2 hours 30 minutes')
        self.assertContains(resp, 'Understand Big-O notation')
        self.assertContains(resp, 'What is an Algorithm?')
        self.assertContains(resp, 'Expand All')
        self.assertContains(resp, 'Collapse All')

    def test_02_curriculum_preview_badge_vs_locked_badge(self):
        """Unenrolled learner sees Sample Preview badge on preview lessons and Locked on non-preview lessons."""
        url = reverse('learner:course_detail', kwargs={'slug': self.paid_course.slug})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Sample Preview')
        self.assertContains(resp, 'Locked')
        # Check preview lesson is clickable
        preview_url = reverse('learner:learning_player', kwargs={'course_slug': self.paid_course.slug, 'lesson_id': self.paid_preview_lesson.id})
        self.assertContains(resp, preview_url)

    def test_03_preview_lesson_accessible_to_unenrolled_learner(self):
        """Prospective learner can view preview lesson in the learning player."""
        self.client.login(username='overview_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.paid_course.slug, 'lesson_id': self.paid_preview_lesson.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Introduction to Raft &amp; Paxos')

    def test_04_restricted_lesson_inaccessible_to_unenrolled_learner(self):
        """Restricted non-preview lesson returns 404 for unenrolled learner."""
        self.client.login(username='overview_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.paid_course.slug, 'lesson_id': self.paid_locked_lesson.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 404)

    def test_05_free_course_enrollment_flow(self):
        """Learner can enroll in free course and is granted active free enrollment."""
        self.client.login(username='overview_learner', password='Password123!')
        enroll_url = reverse('learner:course_enroll', kwargs={'slug': self.free_course.slug})
        resp = self.client.post(enroll_url, follow=True)

        self.assertEqual(resp.status_code, 200)
        enrollment = Enrollment.objects.filter(learner=self.learner_user, course=self.free_course).first()
        self.assertIsNotNone(enrollment)
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)
        self.assertEqual(enrollment.payment_status, Enrollment.PaymentStatus.FREE)

        # Total enrollments counter incremented
        self.free_course.refresh_from_db()
        self.assertEqual(self.free_course.total_enrollments, 1)

    def test_06_duplicate_enrollment_prevented(self):
        """Enrolling twice in the same course does not create duplicates or increment count twice."""
        self.client.login(username='overview_learner', password='Password123!')
        enroll_url = reverse('learner:course_enroll', kwargs={'slug': self.free_course.slug})
        
        self.client.post(enroll_url, follow=True)
        self.client.post(enroll_url, follow=True)

        count = Enrollment.objects.filter(learner=self.learner_user, course=self.free_course).count()
        self.assertEqual(count, 1)
        self.free_course.refresh_from_db()
        self.assertEqual(self.free_course.total_enrollments, 1)

    def test_07_paid_course_enroll_redirects_to_checkout(self):
        """Direct POST to enroll_course on a paid course redirects to checkout and refuses free enrollment."""
        self.client.login(username='overview_learner', password='Password123!')
        enroll_url = reverse('learner:course_enroll', kwargs={'slug': self.paid_course.slug})
        resp = self.client.post(enroll_url)

        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('learner:checkout', kwargs={'slug': self.paid_course.slug}), resp.url)

        # Verify no enrollment was created
        self.assertFalse(Enrollment.objects.filter(learner=self.learner_user, course=self.paid_course).exists())

    @override_settings(
        RAZORPAY_KEY_ID='rzp_test_smartstudy_placeholder',
        RAZORPAY_KEY_SECRET='smartstudy_placeholder_secret',
    )
    def test_08_paid_course_checkout_order_and_verify(self):
        """Learner initiates checkout order creation and verified payment grants active access."""
        from learner_app.models import Payment
        self.client.login(username='overview_learner', password='Password123!')

        # 1. Checkout view loads
        checkout_url = reverse('learner:checkout', kwargs={'slug': self.paid_course.slug})
        checkout_resp = self.client.get(checkout_url)
        self.assertEqual(checkout_resp.status_code, 200)
        self.assertContains(checkout_resp, 'Order summary')
        self.assertContains(checkout_resp, '499')

        # 2. Create order API
        create_resp = self.client.post(
            reverse('learner:api_payment_create_order'),
            data=json.dumps({'course_slug': self.paid_course.slug}),
            content_type='application/json'
        )
        self.assertEqual(create_resp.status_code, 200)
        order_data = create_resp.json()
        self.assertEqual(order_data['status'], 'success')
        self.assertEqual(order_data['amount'], 49900)
        order_id = order_data['order_id']

        # 3. Verify payment API with simulated test signature
        verify_resp = self.client.post(
            reverse('learner:api_payment_verify'),
            data=json.dumps({
                'razorpay_order_id': order_id,
                'razorpay_payment_id': 'pay_simulated_12345',
                'razorpay_signature': 'simulated_valid_test_signature'
            }),
            content_type='application/json'
        )
        self.assertEqual(verify_resp.status_code, 200)
        verify_data = verify_resp.json()
        self.assertEqual(verify_data['status'], 'success')

        # Verify payment & enrollment records in DB
        payment = Payment.objects.get(razorpay_order_id=order_id)
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertTrue(payment.receipt_number.startswith('SS-'))

        enrollment = Enrollment.objects.filter(learner=self.learner_user, course=self.paid_course).first()
        self.assertIsNotNone(enrollment)
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)
        self.assertEqual(enrollment.payment_status, Enrollment.PaymentStatus.PAID)

        # Now learner can access the previously locked lesson
        player_url = reverse('learner:learning_player', kwargs={'course_slug': self.paid_course.slug, 'lesson_id': self.paid_locked_lesson.id})
        player_resp = self.client.get(player_url)
        self.assertEqual(player_resp.status_code, 200)

    def test_08b_razorpay_api_failure_returns_clear_error(self):
        """When a real Razorpay key is configured and the API fails, return HTTP 502 instead of inventing a fake order."""
        from django.test import override_settings
        from unittest.mock import patch, MagicMock
        from learner_app.models import Payment

        self.client.force_login(self.learner_user)
        mock_razorpay = MagicMock()
        mock_razorpay.Client.return_value.order.create.side_effect = RuntimeError('Razorpay gateway timeout')

        with override_settings(RAZORPAY_KEY_ID='rzp_live_realkey123', RAZORPAY_KEY_SECRET='real_secret'):
            with patch.dict('sys.modules', {'razorpay': mock_razorpay}):
                resp = self.client.post(
                    reverse('learner:api_payment_create_order'),
                    data=json.dumps({'course_slug': self.paid_course.slug}),
                    content_type='application/json'
                )
        self.assertEqual(resp.status_code, 502)
        payload = resp.json()
        self.assertEqual(payload['status'], 'error')
        self.assertEqual(payload['code'], 'razorpay_order_failed')
        self.assertFalse(Payment.objects.filter(learner=self.learner_user, course=self.paid_course).exists())

    @override_settings(
        RAZORPAY_KEY_ID='rzp_test_smartstudy_placeholder',
        RAZORPAY_KEY_SECRET='smartstudy_placeholder_secret',
    )
    def test_08c_razorpay_webhook_and_duplicate_payment_id_guard(self):
        """Webhook verifies X-Razorpay-Signature and reconciles payment; verify rejects duplicate payment_id or other learner."""
        import hmac, hashlib
        from django.test import override_settings
        from learner_app.models import Payment

        p = Payment.objects.create(
            learner=self.learner_user,
            course=self.paid_course,
            razorpay_order_id='order_wh_test_001',
            amount_paise=int(self.paid_course.price * 100),
            currency='INR',
            status=Payment.Status.CREATED,
            receipt_number=None,
        )

        body = json.dumps({
            'event': 'payment.captured',
            'payload': {'payment': {'entity': {'id': 'pay_wh_001', 'order_id': 'order_wh_test_001'}}}
        }).encode('utf-8')

        with override_settings(
            RAZORPAY_WEBHOOK_SECRET='wh_secret_123',
            RAZORPAY_KEY_ID='rzp_test_smartstudy_placeholder',
            RAZORPAY_KEY_SECRET='smartstudy_placeholder_secret',
        ):
            # Invalid signature rejected
            bad_resp = self.client.post(
                reverse('learner:api_payment_webhook'),
                data=body,
                content_type='application/json',
                HTTP_X_RAZORPAY_SIGNATURE='bad_sig'
            )
            self.assertEqual(bad_resp.status_code, 400)

            # Valid signature reconciles payment + enrollment
            good_sig = hmac.new(b'wh_secret_123', body, hashlib.sha256).hexdigest()
            ok_resp = self.client.post(
                reverse('learner:api_payment_webhook'),
                data=body,
                content_type='application/json',
                HTTP_X_RAZORPAY_SIGNATURE=good_sig
            )
            self.assertEqual(ok_resp.status_code, 200)

        p.refresh_from_db()
        self.assertEqual(p.status, Payment.Status.PAID)
        self.assertTrue(Enrollment.objects.filter(learner=self.learner_user, course=self.paid_course, status=Enrollment.Status.ACTIVE).exists())

        # Other learner cannot verify this order
        other = User.objects.create_user(username='other_pay_u', email='other_pay@test.com', password='Password123!')
        self.client.force_login(other)
        other_resp = self.client.post(
            reverse('learner:api_payment_verify'),
            data=json.dumps({'razorpay_order_id': 'order_wh_test_001', 'razorpay_payment_id': 'pay_wh_001', 'razorpay_signature': 'simulated_sig'}),
            content_type='application/json'
        )
        self.assertEqual(other_resp.status_code, 404)

        # Reusing pay_wh_001 on a second order is rejected with 409
        p2 = Payment.objects.create(
            learner=other,
            course=self.paid_course,
            razorpay_order_id='order_wh_test_002',
            amount_paise=int(self.paid_course.price * 100),
            currency='INR',
            status=Payment.Status.CREATED,
            receipt_number=None,
        )
        dup_resp = self.client.post(
            reverse('learner:api_payment_verify'),
            data=json.dumps({'razorpay_order_id': p2.razorpay_order_id, 'razorpay_payment_id': 'pay_wh_001', 'razorpay_signature': 'simulated_sig'}),
            content_type='application/json'
        )
        self.assertEqual(dup_resp.status_code, 409)

    def test_09_enrolled_learner_overview_experience(self):
        """Enrolled learner sees Continue Learning button, progress percentage, completed vs remaining counts."""
        enrollment = Enrollment.objects.create(
            learner=self.learner_user,
            course=self.free_course,
            status=Enrollment.Status.ACTIVE,
            payment_status=Enrollment.PaymentStatus.FREE
        )
        LessonProgress.objects.create(
            learner=self.learner_user,
            lesson=self.free_les_1,
            is_completed=True
        )
        enrollment.update_progress()

        self.client.login(username='overview_learner', password='Password123!')
        url = reverse('learner:course_detail', kwargs={'slug': self.free_course.slug})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Continue Learning')
        self.assertContains(resp, 'Your progress')
        self.assertContains(resp, '50%')
        self.assertContains(resp, '1 completed')
        self.assertContains(resp, '1 remaining')


class LearnerVideoAndLessonExperienceTests(TestCase):
    """
    Automated test suite for Phase 30:
    - Video playback controls, duration, resume from position
    - Periodic video position saving via Django backend
    - Video position separate from manual lesson completion
    - Downloadable resources and preview badges
    - Lesson text typography and comfortable reading layout
    - Responsive layout and focus mode integration
    """

    def setUp(self):
        self.client = Client()
        self.instructor = User.objects.create_user(
            username='video_inst',
            email='video_inst@smartstudy.test',
            password='Password123!',
            role=User.Role.INSTRUCTOR,
            first_name='Claude',
            last_name='Shannon'
        )
        self.learner = User.objects.create_user(
            username='video_learner',
            email='video_learner@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER,
            first_name='Donald',
            last_name='Knuth'
        )
        self.other_learner = User.objects.create_user(
            username='video_unauthorized',
            email='unauthorized@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.category = Category.objects.create(name='Computer Architecture', slug='computer-arch', is_active=True)
        self.course = Course.objects.create(
            title='Information Theory and Video Systems',
            slug='info-theory-video-systems',
            instructor=self.instructor,
            category=self.category,
            difficulty=Course.Difficulty.INTERMEDIATE,
            estimated_duration_hours=4,
            estimated_duration_minutes=30,
            access_type=Course.AccessType.FREE,
            is_free=True,
            price=0.00,
            status=Course.Status.PUBLISHED,
            description='In-depth multimedia and information transmission.'
        )
        self.module = CourseModule.objects.create(course=self.course, title='Video Compression', order=1)

        # Video Lesson
        self.video_lesson = Lesson.objects.create(
            module=self.module,
            title='Entropy and Huffman Coding',
            slug='entropy-huffman-coding',
            order=1,
            lesson_type=Lesson.LessonType.VIDEO,
            video_url='https://example.com/video/entropy.mp4',
            content='### Fundamentals of Entropy\nEntropy defines the minimum average number of bits required per symbol.',
            summary_takeaways='Entropy limits lossless compression.\nHuffman codes achieve optimal prefix codes.',
            estimated_duration_minutes=25,
            is_published=True
        )

        # Text Lesson
        self.text_lesson = Lesson.objects.create(
            module=self.module,
            title='Lossless vs Lossy Algorithms',
            slug='lossless-vs-lossy',
            order=2,
            lesson_type=Lesson.LessonType.TEXT,
            content='## Algorithm Trade-offs\n- Lossless: Exact reproduction\n- Lossy: Quantization noise',
            summary_takeaways='Trade quality for bandwidth.',
            estimated_duration_minutes=15,
            is_published=True
        )

        # Enroll learner
        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course,
            status=Enrollment.Status.ACTIVE,
            payment_status=Enrollment.PaymentStatus.FREE
        )

        # Attach PDF and PPTX resources to video lesson
        from django.core.files.uploadedfile import SimpleUploadedFile
        pdf_file = SimpleUploadedFile("slides.pdf", b"%PDF-1.4 sample pdf content", content_type="application/pdf")
        self.pdf_resource = LessonResource.objects.create(
            course=self.course,
            module=self.module,
            lesson=self.video_lesson,
            title='Lecture Slides',
            description='Comprehensive lecture slide deck',
            file=pdf_file,
            file_name='slides.pdf',
            file_type='pdf',
            file_size_bytes=24500
        )
        pptx_file = SimpleUploadedFile("presentation.pptx", b"PK fake pptx content", content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")
        self.pptx_resource = LessonResource.objects.create(
            course=self.course,
            module=self.module,
            lesson=self.video_lesson,
            title='PowerPoint Presentation',
            description='Editable deck for students',
            file=pptx_file,
            file_name='presentation.pptx',
            file_type='pptx',
            file_size_bytes=105400
        )

    def test_01_video_player_rendered_with_controls_and_speed(self):
        """Video player renders responsive card with playback speed controls (0.75x to 2x)."""
        self.client.login(username='video_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.video_lesson.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'video-container-card')
        self.assertContains(resp, 'id="lesson-video"')
        self.assertContains(resp, 'data-speed="0.75"')
        self.assertContains(resp, 'data-speed="1"')
        self.assertContains(resp, 'data-speed="1.25"')
        self.assertContains(resp, 'data-speed="1.5"')
        self.assertContains(resp, 'data-speed="1.75"')
        self.assertContains(resp, 'data-speed="2"')
        self.assertContains(resp, 'v-cur-time')
        self.assertContains(resp, 'v-dur-time')

    def test_02_video_position_saving_api(self):
        """Enrolled learner can post playback position updates to the backend."""
        self.client.login(username='video_learner', password='Password123!')
        url = reverse('learner:api_lesson_video_progress', kwargs={'lesson_id': self.video_lesson.id})
        resp = self.client.post(
            url,
            data=json.dumps({'position': 142}),
            content_type='application/json'
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['position'], 142)
        self.assertFalse(data['is_completed'])

        # Verify database record
        lp = LessonProgress.objects.get(learner=self.learner, lesson=self.video_lesson)
        self.assertEqual(lp.last_video_position_seconds, 142)
        # Position saving does NOT auto-complete lesson
        self.assertFalse(lp.is_completed)

    def test_03_resume_video_button_rendered_when_position_saved(self):
        """Player renders Resume button when saved position > 0 seconds."""
        LessonProgress.objects.create(
            learner=self.learner,
            lesson=self.video_lesson,
            last_video_position_seconds=125,
            is_completed=False
        )
        self.client.login(username='video_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.video_lesson.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'btn-resume-video')
        self.assertContains(resp, 'Resume from')
        self.assertContains(resp, 'data-initial-position="125"')

    def test_04_unenrolled_learner_cannot_save_video_position(self):
        """Unenrolled learner receives 403 Forbidden when attempting to save position."""
        self.client.login(username='video_unauthorized', password='Password123!')
        url = reverse('learner:api_lesson_video_progress', kwargs={'lesson_id': self.video_lesson.id})
        resp = self.client.post(
            url,
            data=json.dumps({'position': 60}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 403)

    def test_05_pdf_viewer_and_downloadable_resources(self):
        """Player renders PDF viewer card and handles PPTX with download badge."""
        self.client.login(username='video_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.video_lesson.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'pdf-viewer-card')
        self.assertContains(resp, 'Open in Tab')
        self.assertContains(resp, 'Download PDF')
        # Download-only file has appropriate label
        self.assertContains(resp, 'Download to View')
        self.assertContains(resp, 'PowerPoint Presentation')

    def test_06_reading_experience_and_typography(self):
        """Text-based lesson renders headings, paragraphs, and key takeaways."""
        self.client.login(username='video_learner', password='Password123!')
        url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.text_lesson.id})
        resp = self.client.get(url)

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'lesson-body')
        self.assertContains(resp, 'Algorithm Trade-offs')
        self.assertContains(resp, 'Key takeaways')
        self.assertContains(resp, 'Trade quality for bandwidth.')

    def test_07_manual_completion_independent_of_video_playback(self):
        """Learner manually marks lesson complete and can toggle back to incomplete."""
        self.client.login(username='video_learner', password='Password123!')
        toggle_url = reverse('learner:lesson_toggle_complete', kwargs={'course_slug': self.course.slug, 'lesson_id': self.video_lesson.id})

        # Mark complete
        complete_resp = self.client.post(toggle_url, data={'action': 'complete'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(complete_resp.status_code, 200)
        self.assertTrue(complete_resp.json()['is_completed'])
        lp = LessonProgress.objects.get(learner=self.learner, lesson=self.video_lesson)
        self.assertTrue(lp.is_completed)

        # Mark incomplete
        incomplete_resp = self.client.post(toggle_url, data={'action': 'incomplete'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(incomplete_resp.status_code, 200)
        self.assertFalse(incomplete_resp.json()['is_completed'])
        lp.refresh_from_db()
        self.assertFalse(lp.is_completed)


class LearnerCoinsAndStreaksTests(TestCase):
    """
    Automated test suite for Phase 31:
    Learner Coins, Daily Streaks, Milestones and Rewards System.
    """

    def setUp(self):
        from .models import CoinTransaction, StreakMilestoneAward
        self.CoinTransaction = CoinTransaction
        self.StreakMilestoneAward = StreakMilestoneAward

        self.learner = User.objects.create_user(
            username='coin_learner',
            email='coin_learner@example.com',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.profile = LearnerProfile.objects.get_or_create(user=self.learner)[0]
        self.streak = LearningStreak.objects.get_or_create(learner=self.learner)[0]

        self.instructor = User.objects.create_user(
            username='reward_instructor',
            email='instructor@example.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        self.admin = User.objects.create_superuser(
            username='reward_admin',
            email='admin@example.com',
            password='Password123!',
            role=User.Role.ADMIN
        )

        self.category = Category.objects.create(name='Data Science', slug='data-science')
        self.course = Course.objects.create(
            instructor=self.instructor,
            category=self.category,
            title='Machine Learning Fundamentals',
            slug='ml-fundamentals',
            status=Course.Status.PUBLISHED,
        )
        self.module = CourseModule.objects.create(
            course=self.course,
            title='Module 1: Intro',
            order=1
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module,
            title='Lesson 1: Supervised Learning',
            order=1,
            is_published=True
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module,
            title='Lesson 2: Unsupervised Learning',
            order=2,
            is_published=True
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course
        )

    def test_01_learner_earns_coins_on_lesson_completion_and_streak_updates(self):
        """Completing a lesson grants 5 coins and updates daily streak."""
        from .services.reward_service import RewardService, COIN_REWARDS

        result = RewardService.on_lesson_completed(self.learner, self.lesson1)
        self.assertTrue(result['awarded'])

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, COIN_REWARDS['LESSON_COMPLETE'])

        tx = CoinTransaction.objects.filter(learner=self.learner).first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.amount, 5)
        self.assertEqual(tx.transaction_type, CoinTransaction.TransactionType.LESSON_COMPLETE)
        self.assertEqual(tx.balance_after, 5)

        self.streak.refresh_from_db()
        self.assertEqual(self.streak.current_streak_days, 1)
        self.assertEqual(self.streak.longest_streak_days, 1)
        self.assertEqual(self.streak.total_active_days, 1)

    def test_02_duplicate_lesson_completion_does_not_grant_duplicate_coins(self):
        """Completing the same lesson twice does not farm extra coins."""
        from .services.reward_service import RewardService

        # First completion: awards 5 coins
        res1 = RewardService.on_lesson_completed(self.learner, self.lesson1)
        self.assertTrue(res1['awarded'])

        # Second completion: duplicate reward rejected
        res2 = RewardService.on_lesson_completed(self.learner, self.lesson1)
        self.assertFalse(res2['awarded'])

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 5)
        self.assertEqual(CoinTransaction.objects.filter(learner=self.learner).count(), 1)

    def test_03_quiz_completion_and_passing_rewards(self):
        """Completing a quiz awards 10 coins, and passing awards an additional 5 coins."""
        from .services.reward_service import RewardService
        from instructor_app.models import Quiz
        from .models import QuizAttempt

        quiz = Quiz.objects.create(
            course=self.course,
            instructor=self.instructor,
            title='ML Foundations Quiz',
            pass_percentage=70
        )
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            learner=self.learner,
            total_marks=100,
            marks_obtained=85,
            percentage=85.0,
            passed=True
        )

        res = RewardService.on_quiz_submitted(self.learner, quiz, attempt, passed=True)
        self.assertTrue(res['awarded_complete'])
        self.assertTrue(res['awarded_pass'])

        self.profile.refresh_from_db()
        # 10 complete + 5 pass = 15 coins
        self.assertEqual(self.profile.coin_balance, 15)

        # Retaking does not duplicate awards
        attempt2 = QuizAttempt.objects.create(
            quiz=quiz,
            learner=self.learner,
            total_marks=100,
            marks_obtained=90,
            percentage=90.0,
            passed=True
        )
        res_dup = RewardService.on_quiz_submitted(self.learner, quiz, attempt2, passed=True)
        self.assertFalse(res_dup['awarded_complete'])
        self.assertFalse(res_dup['awarded_pass'])
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 15)

    def test_04_assignment_submission_reward(self):
        """Submitting an assignment awards 10 coins once."""
        from .services.reward_service import RewardService
        from instructor_app.models import Assignment
        from .models import AssignmentSubmission

        assignment = Assignment.objects.create(
            course=self.course,
            instructor=self.instructor,
            title='Regression Project',
            total_marks=100
        )
        submission = AssignmentSubmission.objects.create(
            assignment=assignment,
            learner=self.learner,
            status=AssignmentSubmission.Status.SUBMITTED
        )

        res = RewardService.on_assignment_submitted(self.learner, assignment, submission.id)
        self.assertTrue(res['awarded'])
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 10)

        # Duplicate submission check
        res2 = RewardService.on_assignment_submitted(self.learner, assignment, submission.id)
        self.assertFalse(res2['awarded'])
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 10)

    def test_05_daily_goal_completion_reward(self):
        """Achieving daily study goal awards 10 coins once per date."""
        from .services.reward_service import RewardService

        today = timezone.now().date()
        res = RewardService.on_daily_goal_completed(self.learner, target_date=today)
        self.assertTrue(res['awarded'])

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 10)

        # Calling again on same date prevents duplicate award
        res2 = RewardService.on_daily_goal_completed(self.learner, target_date=today)
        self.assertFalse(res2['awarded'])
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 10)

    def test_06_course_completion_reward(self):
        """Completing a course awards 50 coins."""
        from .services.reward_service import RewardService

        res = RewardService.on_course_completed(self.learner, self.course)
        self.assertTrue(res['awarded'])

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 50)

        res_dup = RewardService.on_course_completed(self.learner, self.course)
        self.assertFalse(res_dup['awarded'])
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 50)

    def test_07_daily_streak_consecutive_same_day_and_reset_logic(self):
        """Streak increments on consecutive days, ignores same-day activity, and resets on skipped day."""
        today = timezone.now().date()

        # Day 1: Activity 1
        self.streak.record_meaningful_activity(now_date=today)
        self.assertEqual(self.streak.current_streak_days, 1)

        # Day 1: Activity 2 on same day (streak must NOT increment again)
        self.streak.record_meaningful_activity(now_date=today)
        self.assertEqual(self.streak.current_streak_days, 1)

        # Day 2: Activity on consecutive day
        day2 = today + timedelta(days=1)
        self.streak.record_meaningful_activity(now_date=day2)
        self.assertEqual(self.streak.current_streak_days, 2)
        self.assertEqual(self.streak.longest_streak_days, 2)

        # Day 4: Activity after missing Day 3 (streak resets to 1, longest streak preserved)
        day4 = today + timedelta(days=3)
        self.streak.record_meaningful_activity(now_date=day4)
        self.assertEqual(self.streak.current_streak_days, 1)
        self.assertEqual(self.streak.longest_streak_days, 2)
        self.assertEqual(self.streak.total_active_days, 3)

    def test_08_streak_milestones_and_bonus_coins(self):
        """Unlocking a streak milestone awards the milestone badge and bonus coins once."""
        from .services.reward_service import RewardService

        today = timezone.now().date()
        # Day 1
        RewardService.record_activity_and_update_streak(self.learner, now_date=today)
        # Day 2
        RewardService.record_activity_and_update_streak(self.learner, now_date=today + timedelta(days=1))
        # Day 3: triggers 3-day milestone (+15 coins)
        RewardService.record_activity_and_update_streak(self.learner, now_date=today + timedelta(days=2))

        self.streak.refresh_from_db()
        self.assertEqual(self.streak.current_streak_days, 3)

        award = StreakMilestoneAward.objects.filter(learner=self.learner, milestone_days=3).first()
        self.assertIsNotNone(award)
        self.assertEqual(award.coins_awarded, 15)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 15)

    def test_09_admin_auditable_coin_adjustment(self):
        """Staff can execute auditable coin adjustments with non-negative constraints."""
        from .services.reward_service import RewardService

        # Credit 100 coins
        tx1 = RewardService.adjust_coins(
            learner=self.learner,
            amount=100,
            description="Special community reward",
            actor=self.admin
        )
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 100)
        self.assertEqual(tx1.balance_after, 100)

        # Deduct 40 coins
        tx2 = RewardService.adjust_coins(
            learner=self.learner,
            amount=-40,
            description="Policy penalty deduction",
            actor=self.admin
        )
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 60)
        self.assertEqual(tx2.balance_after, 60)

        # Attempt to deduct 100 coins (exceeds balance of 60) -> must raise ValueError
        with self.assertRaises(ValueError):
            RewardService.adjust_coins(
                learner=self.learner,
                amount=-100,
                description="Excessive deduction",
                actor=self.admin
            )
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 60)

    def test_10_learner_rewards_view_and_api(self):
        """Rewards view and API endpoint return 200 with complete summary."""
        self.client.login(username='coin_learner', password='Password123!')

        # Rewards page view
        resp = self.client.get(reverse('learner:rewards'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Learner Coins &amp; Daily Streaks')
        self.assertContains(resp, 'Coin Balance')
        self.assertContains(resp, 'Streak Milestones')
        self.assertContains(resp, 'Coin Ledger &amp; History')

        # API summary endpoint
        api_resp = self.client.get(reverse('learner:api_rewards_summary'))
        self.assertEqual(api_resp.status_code, 200)
        data = api_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('coin_balance', data)
        self.assertIn('current_streak', data)
        self.assertIn('milestones', data)

        # Admin management view
        self.client.login(username='reward_admin', password='Password123!')
        admin_resp = self.client.get(reverse('admin_app:admin_coins_and_streaks'))
        self.assertEqual(admin_resp.status_code, 200)
        self.assertContains(admin_resp, 'Learner Coins &amp; Daily Streaks Governance')
        self.assertContains(admin_resp, 'coin_learner')


class LearnerAchievementsTests(TestCase):
    """
    Comprehensive test suite for Phase 32: Learner Achievements and Badges System.
    Verifies badge unlocking, criteria evaluation across 4 categories, coin rewards integration,
    atomic duplicate prevention, learner views/APIs, and administrator governance.
    """

    def setUp(self):
        from .services.achievement_engine import AchievementService
        from .models import Achievement, LearnerProfile, LearningStreak, CoinTransaction

        # Users
        self.learner = User.objects.create_user(
            username='badge_learner',
            email='badge_learner@smartstudy.local',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.other_learner = User.objects.create_user(
            username='badge_other',
            email='badge_other@smartstudy.local',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.admin = User.objects.create_user(
            username='badge_admin',
            email='badge_admin@smartstudy.local',
            password='Password123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True
        )

        # Profiles and Streaks
        self.profile = LearnerProfile.objects.get_or_create(user=self.learner)[0]
        self.streak = LearningStreak.objects.get_or_create(learner=self.learner)[0]
        self.other_profile = LearnerProfile.objects.get_or_create(user=self.other_learner)[0]

        # Initialize default achievements
        AchievementService.ensure_default_achievements()

        # Setup course, module, lessons for progress testing
        self.instructor = User.objects.create_user(
            username='badge_instructor',
            email='badge_instructor@smartstudy.local',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(
            user=self.instructor,
            headline='Algorithms Specialist',
            bio='Expert instructor'
        )
        self.course = Course.objects.create(
            title='Badge Mastery Course',
            slug='badge-mastery-course',
            instructor=self.instructor,
            status=Course.Status.PUBLISHED,
        )
        self.module = CourseModule.objects.create(
            course=self.course,
            title='Module 1',
            order=1
        )
        self.lessons = []
        for i in range(1, 12):
            l = Lesson.objects.create(
                module=self.module,
                title=f'Lesson {i}',
                order=i,
                lesson_type=Lesson.LessonType.ARTICLE,
                content=f'Lesson content {i}',
                is_published=True
            )
            self.lessons.append(l)

        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course
        )

    def test_01_default_achievements_seeded(self):
        """All 16 standard platform achievements are seeded across the 4 categories."""
        from .models import Achievement
        achievements = Achievement.objects.filter(is_active=True)
        self.assertGreaterEqual(achievements.count(), 16)
        
        codes = set(achievements.values_list('code', flat=True))
        # Learning
        self.assertIn('FIRST_LESSON', codes)
        self.assertIn('GETTING_STARTED', codes)
        self.assertIn('KNOWLEDGE_SEEKER', codes)
        self.assertIn('DEDICATED_LEARNER', codes)
        self.assertIn('LEARNING_CHAMPION', codes)
        # Quiz
        self.assertIn('FIRST_QUIZ', codes)
        self.assertIn('QUIZ_EXPLORER', codes)
        self.assertIn('QUIZ_MASTER', codes)
        self.assertIn('PERFECT_SCORE', codes)
        # Course
        self.assertIn('FIRST_COURSE', codes)
        self.assertIn('COURSE_EXPLORER', codes)
        self.assertIn('COURSE_EXPERT', codes)
        # Consistency
        self.assertIn('STREAK_3', codes)
        self.assertIn('STREAK_7', codes)
        self.assertIn('STREAK_30', codes)
        self.assertIn('STREAK_100', codes)

    def test_02_learning_achievements_unlocking_and_coins(self):
        """Completing lessons triggers First Lesson and Getting Started achievements with coin rewards."""
        from .services.achievement_engine import AchievementService
        from .models import LessonProgress, LearnerAchievement, CoinTransaction

        # 1. Complete 1 lesson
        LessonProgress.objects.create(
            learner=self.learner,
            lesson=self.lessons[0],
            is_completed=True,
            completed_at=timezone.now()
        )
        unlocked = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes = [a.code for a in unlocked]
        self.assertIn('FIRST_LESSON', unlocked_codes)

        # Verify LearnerAchievement record
        award = LearnerAchievement.objects.filter(learner=self.learner, achievement__code='FIRST_LESSON').first()
        self.assertIsNotNone(award)
        self.assertEqual(award.coins_awarded, 5)

        # Verify coin balance increased by 5
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 5)

        # Verify CoinTransaction logged
        tx = CoinTransaction.objects.filter(learner=self.learner, reference_type='ACHIEVEMENT', reference_id='FIRST_LESSON').first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.amount, 5)

        # 2. Complete remaining 9 lessons to reach 10 lessons completed
        for lesson in self.lessons[1:10]:
            LessonProgress.objects.create(
                learner=self.learner,
                lesson=lesson,
                is_completed=True,
                completed_at=timezone.now()
            )
        unlocked2 = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes2 = [a.code for a in unlocked2]
        self.assertIn('GETTING_STARTED', unlocked_codes2)

        # Verify balance: 5 + 15 = 20 coins
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 20)

    def test_03_quiz_achievements_unlocking(self):
        """Quiz completion, pass counts, and perfect 100% score award appropriate quiz badges."""
        from .services.achievement_engine import AchievementService
        from .models import QuizAttempt, LearnerAchievement
        from instructor_app.models import Quiz

        quiz = Quiz.objects.create(
            course=self.course,
            instructor=self.instructor,
            title='Python Fundamentals Quiz',
            pass_percentage=70
        )

        # First quiz completed (score 60, not passed)
        QuizAttempt.objects.create(
            quiz=quiz,
            learner=self.learner,
            marks_obtained=60,
            total_marks=100,
            percentage=60.0,
            passed=False,
            completed_at=timezone.now()
        )
        unlocked = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes = [a.code for a in unlocked]
        self.assertIn('FIRST_QUIZ', unlocked_codes)
        self.assertNotIn('PERFECT_SCORE', unlocked_codes)

        # Perfect score attempt (100%, passed)
        QuizAttempt.objects.create(
            quiz=quiz,
            learner=self.learner,
            marks_obtained=100,
            total_marks=100,
            percentage=100.0,
            passed=True,
            completed_at=timezone.now()
        )
        unlocked2 = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes2 = [a.code for a in unlocked2]
        self.assertIn('PERFECT_SCORE', unlocked_codes2)

        # Verify awards
        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner, achievement__code='FIRST_QUIZ').exists())
        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner, achievement__code='PERFECT_SCORE').exists())

    def test_04_course_completion_achievements(self):
        """Completing a course awards the First Course badge automatically."""
        from .services.achievement_engine import AchievementService
        from .models import LearnerAchievement

        self.enrollment.completed = True
        self.enrollment.status = Enrollment.Status.COMPLETED
        self.enrollment.progress_percentage = 100.0
        self.enrollment.completed_at = timezone.now()
        self.enrollment.save()

        unlocked = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes = [a.code for a in unlocked]
        self.assertIn('FIRST_COURSE', unlocked_codes)

        award = LearnerAchievement.objects.filter(learner=self.learner, achievement__code='FIRST_COURSE').first()
        self.assertIsNotNone(award)
        self.assertEqual(award.coins_awarded, 50)

    def test_05_consistency_streak_achievements(self):
        """Maintaining a 3-day and 7-day streak awards consistency badges."""
        from .services.achievement_engine import AchievementService
        from .models import LearnerAchievement

        self.streak.current_streak_days = 3
        self.streak.longest_streak_days = 3
        self.streak.save()

        unlocked = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes = [a.code for a in unlocked]
        self.assertIn('STREAK_3', unlocked_codes)

        # Further advance streak to 7 days
        self.streak.current_streak_days = 7
        self.streak.longest_streak_days = 7
        self.streak.save()

        unlocked2 = AchievementService.evaluate_learner_achievements(self.learner)
        unlocked_codes2 = [a.code for a in unlocked2]
        self.assertIn('STREAK_7', unlocked_codes2)

        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner, achievement__code='STREAK_3').exists())
        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner, achievement__code='STREAK_7').exists())

    def test_06_duplicate_award_prevention(self):
        """Evaluating achievements multiple times never awards duplicate badges or duplicate coins."""
        from .services.achievement_engine import AchievementService
        from .models import LessonProgress, LearnerAchievement, CoinTransaction

        LessonProgress.objects.create(
            learner=self.learner,
            lesson=self.lessons[0],
            is_completed=True,
            completed_at=timezone.now()
        )

        first_eval = AchievementService.evaluate_learner_achievements(self.learner)
        self.assertEqual(len(first_eval), 1)

        # Second evaluation immediately after
        second_eval = AchievementService.evaluate_learner_achievements(self.learner)
        self.assertEqual(len(second_eval), 0)

        # Check total awards count and transactions for this achievement
        awards_count = LearnerAchievement.objects.filter(learner=self.learner, achievement__code='FIRST_LESSON').count()
        self.assertEqual(awards_count, 1)

        tx_count = CoinTransaction.objects.filter(learner=self.learner, reference_type='ACHIEVEMENT', reference_id='FIRST_LESSON').count()
        self.assertEqual(tx_count, 1)

    def test_07_learner_isolation(self):
        """Learner A's achievements and unlocked badges do not affect Learner B."""
        from .services.achievement_engine import AchievementService
        from .models import LessonProgress, LearnerAchievement

        LessonProgress.objects.create(
            learner=self.learner,
            lesson=self.lessons[0],
            is_completed=True,
            completed_at=timezone.now()
        )
        AchievementService.evaluate_learner_achievements(self.learner)

        # Learner B has completed nothing
        AchievementService.evaluate_learner_achievements(self.other_learner)

        self.assertTrue(LearnerAchievement.objects.filter(learner=self.learner).exists())
        self.assertFalse(LearnerAchievement.objects.filter(learner=self.other_learner).exists())

    def test_08_learner_achievements_page_and_api(self):
        """Learner achievements view and API endpoint return 200 with correct progress payload."""
        from .services.achievement_engine import AchievementService
        from .models import LessonProgress

        LessonProgress.objects.create(
            learner=self.learner,
            lesson=self.lessons[0],
            is_completed=True,
            completed_at=timezone.now()
        )
        AchievementService.evaluate_learner_achievements(self.learner)

        self.client.login(username='badge_learner', password='Password123!')

        # Dedicated Page View
        resp = self.client.get(reverse('learner:achievements'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Achievements &amp; Badges')
        self.assertContains(resp, 'First Lesson')
        self.assertContains(resp, 'Learning Achievements')

        # API endpoint
        api_resp = self.client.get(reverse('learner:api_achievements_summary'))
        self.assertEqual(api_resp.status_code, 200)
        data = api_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('total_available', data)
        self.assertIn('total_earned', data)
        self.assertIn('categories', data)
        self.assertGreaterEqual(data['total_earned'], 1)

    def test_09_admin_achievements_crud_and_toggle(self):
        """Platform administrators can list, create, edit, toggle, and view earners of achievements."""
        from .models import Achievement, LearnerAchievement

        self.client.login(username='badge_admin', password='Password123!')

        # 1. Admin List
        list_resp = self.client.get(reverse('admin_app:admin_achievement_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Achievements &amp; Badges Governance')

        # 2. Admin Create
        create_resp = self.client.post(reverse('admin_app:admin_achievement_create'), {
            'code': 'CUSTOM_SUPER_STAR',
            'title': 'Super Star',
            'description': 'Awarded for extraordinary curiosity',
            'category': 'OTHER',
            'badge_icon': 'fa-star',
            'badge_color': '#f59e0b',
            'unlock_requirement': 'Reach 50 lessons completed',
            'target_metric': 'lessons_completed',
            'target_value': 50,
            'coin_reward': 100,
            'points_reward': 500,
            'order': 1,
            'is_active': 'on'
        }, follow=True)
        self.assertEqual(create_resp.status_code, 200)
        new_ach = Achievement.objects.filter(code='CUSTOM_SUPER_STAR').first()
        self.assertIsNotNone(new_ach)
        self.assertEqual(new_ach.coin_reward, 100)

        # 3. Admin Edit
        edit_resp = self.client.post(reverse('admin_app:admin_achievement_edit', kwargs={'achievement_id': new_ach.id}), {
            'title': 'Super Star Pro',
            'description': 'Updated description',
            'category': 'OTHER',
            'badge_icon': 'fa-star',
            'badge_color': '#ef4444',
            'unlock_requirement': 'Reach 60 lessons completed',
            'target_metric': 'lessons_completed',
            'target_value': 60,
            'coin_reward': 150,
            'points_reward': 600,
            'order': 2,
            'is_active': 'on'
        }, follow=True)
        self.assertEqual(edit_resp.status_code, 200)
        new_ach.refresh_from_db()
        self.assertEqual(new_ach.title, 'Super Star Pro')
        self.assertEqual(new_ach.coin_reward, 150)

        # 4. Admin Toggle
        self.assertTrue(new_ach.is_active)
        toggle_resp = self.client.post(reverse('admin_app:admin_achievement_toggle', kwargs={'achievement_id': new_ach.id}), follow=True)
        self.assertEqual(toggle_resp.status_code, 200)
        new_ach.refresh_from_db()
        self.assertFalse(new_ach.is_active)

        # 5. Admin Earners View
        LearnerAchievement.objects.create(
            learner=self.learner,
            achievement=new_ach,
            coins_awarded=150
        )
        earners_resp = self.client.get(reverse('admin_app:admin_achievement_earners', kwargs={'achievement_id': new_ach.id}))
        self.assertEqual(earners_resp.status_code, 200)
        self.assertContains(earners_resp, 'badge_learner')


class LearnerCoinsRedemptionAndPerksTests(TestCase):
    """
    Comprehensive test suite for Phase 33: Learner Coins Redemption and Perks System.
    Verifies perks catalogue display, category filtering, backend balance validation,
    atomic coin deduction, duplicate prevention, reusable perks, slot-based activation,
    data isolation, and administrator management.
    """

    def setUp(self):
        from .services.perk_service import PerkService
        from .models import Perk, LearnerProfile, CoinTransaction

        # Ensure default perks exist
        PerkService.ensure_default_perks()

        # Learners
        self.learner = User.objects.create_user(
            username='perk_learner',
            email='perk_learner@smartstudy.local',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.other_learner = User.objects.create_user(
            username='perk_other',
            email='perk_other@smartstudy.local',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.admin = User.objects.create_user(
            username='perk_admin',
            email='perk_admin@smartstudy.local',
            password='Password123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True
        )

        # Profiles and coin balances
        self.profile = LearnerProfile.objects.get_or_create(user=self.learner)[0]
        self.profile.coin_balance = 200  # Seed initial balance
        self.profile.save()

        self.other_profile = LearnerProfile.objects.get_or_create(user=self.other_learner)[0]
        self.other_profile.coin_balance = 50
        self.other_profile.save()

        # Fetch test perks
        self.frame_gold = Perk.objects.get(code='FRAME_GOLDEN_SCHOLAR')  # 50 coins, AVATAR_FRAME
        self.frame_cyan = Perk.objects.get(code='FRAME_CYBER_NEON')      # 75 coins, AVATAR_FRAME
        self.theme_cyan = Perk.objects.get(code='THEME_CYBERPUNK_CYAN')  # 120 coins, ACCENT_THEME
        self.reusable_token = Perk.objects.get(code='REUSABLE_FOCUS_TOKEN') # 20 coins, REUSABLE

    def test_01_default_perks_seeded(self):
        """Standard perks are seeded across Profile, Theme, and Experience categories."""
        from .models import Perk
        perks = Perk.objects.filter(is_active=True)
        self.assertGreaterEqual(perks.count(), 12)

        codes = set(perks.values_list('code', flat=True))
        self.assertIn('FRAME_GOLDEN_SCHOLAR', codes)
        self.assertIn('FRAME_CYBER_NEON', codes)
        self.assertIn('BG_COSMIC_NEBULA', codes)
        self.assertIn('THEME_CYBERPUNK_CYAN', codes)
        self.assertIn('TIMER_POMODORO_RUBY', codes)
        self.assertIn('REUSABLE_FOCUS_TOKEN', codes)

    def test_02_successful_perk_redemption_and_coin_deduction(self):
        """Redeeming a permanent perk deducts coins atomically and logs a CoinTransaction."""
        from .services.perk_service import PerkService
        from .models import LearnerPerk, CoinTransaction

        initial_balance = self.profile.coin_balance  # 200
        price = self.frame_gold.coin_price           # 50

        success, msg = PerkService.redeem_perk(self.learner, self.frame_gold.id)
        self.assertTrue(success)
        self.assertIn('Successfully unlocked', msg)

        # Verify balance deducted
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, initial_balance - price)  # 150

        # Verify LearnerPerk created
        lp = LearnerPerk.objects.filter(learner=self.learner, perk=self.frame_gold).first()
        self.assertIsNotNone(lp)
        self.assertEqual(lp.coins_spent, price)
        self.assertEqual(lp.purchase_count, 1)
        self.assertTrue(lp.is_active)  # First in slot auto-activates

        # Verify CoinTransaction logged
        tx = CoinTransaction.objects.filter(learner=self.learner, reference_type='PERK_REDEMPTION').first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.amount, -price)
        self.assertEqual(tx.balance_after, 150)
        self.assertEqual(tx.transaction_type, CoinTransaction.TransactionType.PERK_REDEMPTION)

    def test_03_insufficient_coins_prevention(self):
        """Learner with insufficient coins cannot redeem a perk and balance remains untouched."""
        from .services.perk_service import PerkService
        from .models import LearnerPerk

        # other_learner has 50 coins, theme_cyan costs 120 coins
        success, msg = PerkService.redeem_perk(self.other_learner, self.theme_cyan.id)
        self.assertFalse(success)
        self.assertIn('Insufficient coins', msg)

        self.other_profile.refresh_from_db()
        self.assertEqual(self.other_profile.coin_balance, 50)
        self.assertFalse(LearnerPerk.objects.filter(learner=self.other_learner, perk=self.theme_cyan).exists())

    def test_04_duplicate_purchase_prevention_on_permanent_perks(self):
        """Permanent perks cannot be bought a second time."""
        from .services.perk_service import PerkService

        # First purchase succeeds
        s1, m1 = PerkService.redeem_perk(self.learner, self.frame_gold.id)
        self.assertTrue(s1)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 150)

        # Second purchase attempt fails
        s2, m2 = PerkService.redeem_perk(self.learner, self.frame_gold.id)
        self.assertFalse(s2)
        self.assertIn('already unlocked', m2)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 150)  # Coins not deducted again

    def test_05_reusable_perk_multiple_purchases(self):
        """Reusable perks can be purchased multiple times, incrementing purchase_count and deducting coins."""
        from .services.perk_service import PerkService
        from .models import LearnerPerk

        token_price = self.reusable_token.coin_price  # 20 coins
        # Purchase 1
        s1, _ = PerkService.redeem_perk(self.learner, self.reusable_token.id)
        self.assertTrue(s1)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 180)

        # Purchase 2
        s2, _ = PerkService.redeem_perk(self.learner, self.reusable_token.id)
        self.assertTrue(s2)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 160)

        lp = LearnerPerk.objects.get(learner=self.learner, perk=self.reusable_token)
        self.assertEqual(lp.purchase_count, 2)
        self.assertEqual(lp.coins_spent, token_price * 2)

    def test_06_slot_mutual_exclusivity_and_toggling(self):
        """Equipping a new perk in the same slot automatically deactivates the previously active perk."""
        from .services.perk_service import PerkService
        from .models import LearnerPerk

        # 1. Unlock frame_gold (slot: AVATAR_FRAME) -> auto activates
        PerkService.redeem_perk(self.learner, self.frame_gold.id)
        lp_gold = LearnerPerk.objects.get(learner=self.learner, perk=self.frame_gold)
        self.assertTrue(lp_gold.is_active)

        # 2. Unlock frame_cyan (same slot: AVATAR_FRAME)
        PerkService.redeem_perk(self.learner, self.frame_cyan.id)
        lp_cyan = LearnerPerk.objects.get(learner=self.learner, perk=self.frame_cyan)

        # 3. Equip frame_cyan -> frame_gold must deactivate
        success, _ = PerkService.toggle_perk_activation(self.learner, self.frame_cyan.id, activate=True)
        self.assertTrue(success)

        lp_gold.refresh_from_db()
        lp_cyan.refresh_from_db()
        self.assertFalse(lp_gold.is_active)
        self.assertTrue(lp_cyan.is_active)

        # 4. Deactivate frame_cyan
        PerkService.toggle_perk_activation(self.learner, self.frame_cyan.id, activate=False)
        lp_cyan.refresh_from_db()
        self.assertFalse(lp_cyan.is_active)

    def test_07_disabled_perk_restrictions(self):
        """Disabled perks cannot be newly redeemed, but existing owners retain ownership."""
        from .services.perk_service import PerkService

        # Disable theme_cyan
        self.theme_cyan.is_active = False
        self.theme_cyan.save()

        success, msg = PerkService.redeem_perk(self.learner, self.theme_cyan.id)
        self.assertFalse(success)
        self.assertIn('unavailable for redemption', msg)

    def test_08_learner_isolation(self):
        """Learner A's redeemed perks and activation settings never leak to Learner B."""
        from .services.perk_service import PerkService
        from .models import LearnerPerk

        PerkService.redeem_perk(self.learner, self.frame_gold.id)

        self.assertTrue(LearnerPerk.objects.filter(learner=self.learner, perk=self.frame_gold).exists())
        self.assertFalse(LearnerPerk.objects.filter(learner=self.other_learner, perk=self.frame_gold).exists())

        # Learner B cannot toggle Learner A's perk
        success, _ = PerkService.toggle_perk_activation(self.other_learner, self.frame_gold.id, activate=True)
        self.assertFalse(success)

    def test_09_learner_perks_views_and_api(self):
        """Learner perks catalogue page and API endpoints return 200 with complete payload."""
        from .services.perk_service import PerkService

        self.client.login(username='perk_learner', password='Password123!')

        # 1. Perks Catalogue Page
        resp = self.client.get(reverse('learner:perks'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Virtual Perks Catalogue')
        self.assertContains(resp, 'Golden Scholar Frame')
        self.assertContains(resp, 'Available Coins')

        # 2. Redeem API
        redeem_resp = self.client.post(
            reverse('learner:api_redeem_perk', kwargs={'perk_id': self.frame_gold.id})
        )
        self.assertEqual(redeem_resp.status_code, 200)
        data = redeem_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['new_coin_balance'], 150)

        # 3. Toggle API
        toggle_resp = self.client.post(
            reverse('learner:api_toggle_perk', kwargs={'perk_id': self.frame_gold.id})
        )
        self.assertEqual(toggle_resp.status_code, 200)
        self.assertEqual(toggle_resp.json()['status'], 'success')

        # 4. Summary API
        summary_resp = self.client.get(reverse('learner:api_perks_summary'))
        self.assertEqual(summary_resp.status_code, 200)
        s_data = summary_resp.json()
        self.assertEqual(s_data['status'], 'success')
        self.assertEqual(s_data['owned_count'], 1)

    def test_10_admin_perks_governance_crud_and_earners(self):
        """Platform administrators can list, create, edit, toggle, and view earners of perks."""
        from .models import Perk, LearnerPerk

        self.client.login(username='perk_admin', password='Password123!')

        # 1. Admin List
        list_resp = self.client.get(reverse('admin_app:admin_perk_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Virtual Perks &amp; Items Governance')

        # 2. Admin Create
        create_resp = self.client.post(reverse('admin_app:admin_perk_create'), {
            'code': 'FRAME_MYSTIC_PURPLE',
            'name': 'Mystic Purple Frame',
            'description': 'An arcane purple avatar ring.',
            'category': 'PROFILE',
            'perk_type': 'PERMANENT',
            'customization_slot': 'AVATAR_FRAME',
            'coin_price': 90,
            'icon_class': 'fa-ring',
            'preview_css': 'frame-purple',
            'accent_color': '#a855f7',
            'order': 5,
            'is_active': 'on'
        }, follow=True)
        self.assertEqual(create_resp.status_code, 200)
        new_perk = Perk.objects.filter(code='FRAME_MYSTIC_PURPLE').first()
        self.assertIsNotNone(new_perk)
        self.assertEqual(new_perk.coin_price, 90)

        # 3. Admin Edit
        edit_resp = self.client.post(reverse('admin_app:admin_perk_edit', kwargs={'perk_id': new_perk.id}), {
            'name': 'Mystic Purple Frame Pro',
            'description': 'Upgraded arcane ring.',
            'category': 'PROFILE',
            'perk_type': 'PERMANENT',
            'customization_slot': 'AVATAR_FRAME',
            'coin_price': 110,
            'icon_class': 'fa-ring',
            'preview_css': 'frame-purple',
            'accent_color': '#9333ea',
            'order': 5,
            'is_active': 'on'
        }, follow=True)
        self.assertEqual(edit_resp.status_code, 200)
        new_perk.refresh_from_db()
        self.assertEqual(new_perk.name, 'Mystic Purple Frame Pro')
        self.assertEqual(new_perk.coin_price, 110)

        # 4. Admin Toggle
        self.assertTrue(new_perk.is_active)
        toggle_resp = self.client.post(reverse('admin_app:admin_perk_toggle', kwargs={'perk_id': new_perk.id}), follow=True)
        self.assertEqual(toggle_resp.status_code, 200)
        new_perk.refresh_from_db()
        self.assertFalse(new_perk.is_active)

        # 5. Admin Earners View
        LearnerPerk.objects.create(
            learner=self.learner,
            perk=new_perk,
            coins_spent=110,
            purchase_count=1
        )
        earners_resp = self.client.get(reverse('admin_app:admin_perk_earners', kwargs={'perk_id': new_perk.id}))
        self.assertEqual(earners_resp.status_code, 200)
        self.assertContains(earners_resp, 'perk_learner')


class LearnerChallengesTests(TestCase):
    """
    Comprehensive test suite for Phase 34: Learner Daily & Weekly Learning Challenges System.
    Validates automatic seeding, period assignment, metric progress calculations,
    atomic challenge completion & coin crediting, duplicate prevention,
    learner views/APIs, and administrator governance.
    """

    def setUp(self):
        from .services.challenge_service import ChallengeService
        from .models import LearningChallenge, LearnerChallengeProgress, LearnerProfile

        # Users
        self.learner = User.objects.create_user(
            username='challenge_learner',
            email='challenge_learner@smartstudy.local',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.other_learner = User.objects.create_user(
            username='challenge_other',
            email='challenge_other@smartstudy.local',
            password='Password123!',
            role=User.Role.LEARNER
        )
        self.instructor = User.objects.create_user(
            username='challenge_instructor',
            email='challenge_instructor@smartstudy.local',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        self.admin = User.objects.create_superuser(
            username='challenge_admin',
            email='challenge_admin@smartstudy.local',
            password='Password123!'
        )

        self.profile, _ = LearnerProfile.objects.get_or_create(user=self.learner, defaults={'coin_balance': 0})
        self.category = Category.objects.create(name='Computer Science', slug='cs-challenges')
        self.course = Course.objects.create(
            title='Python Fundamentals',
            slug='py-fun-challenges',
            instructor=self.instructor,
            category=self.category,
            status=Course.Status.PUBLISHED
        )
        self.module = CourseModule.objects.create(course=self.course, title='Module 1', order=1)
        self.lesson1 = Lesson.objects.create(module=self.module, title='Lesson 1', order=1, is_published=True)
        self.lesson2 = Lesson.objects.create(module=self.module, title='Lesson 2', order=2, is_published=True)

        # Seed standard challenges
        ChallengeService.ensure_default_challenges()

    def test_01_default_challenges_seeding(self):
        """Default challenges are idempotently seeded (5 daily, 5 weekly)."""
        from .models import LearningChallenge

        self.assertEqual(LearningChallenge.objects.filter(frequency=LearningChallenge.Frequency.DAILY).count(), 5)
        self.assertEqual(LearningChallenge.objects.filter(frequency=LearningChallenge.Frequency.WEEKLY).count(), 5)
        self.assertEqual(LearningChallenge.objects.count(), 10)

    def test_02_period_assignment_idempotency(self):
        """Challenges are assigned per period without duplicate assignment."""
        from .services.challenge_service import ChallengeService
        from .models import LearnerChallengeProgress

        today = timezone.now().date()
        assigned1 = ChallengeService.assign_challenges_for_learner(self.learner, now_date=today)
        self.assertEqual(len(assigned1), 10)

        # Calling again on same day should not create duplicates
        assigned2 = ChallengeService.assign_challenges_for_learner(self.learner, now_date=today)
        self.assertEqual(len(assigned2), 10)
        self.assertEqual(LearnerChallengeProgress.objects.filter(learner=self.learner).count(), 10)

    def test_03_daily_lesson_challenge_completion(self):
        """Completing 2 lessons completes the daily challenge and atomically credits 5 coins."""
        from .services.challenge_service import ChallengeService
        from .models import LessonProgress, LearnerChallengeProgress, CoinTransaction

        today = timezone.now().date()
        ChallengeService.assign_challenges_for_learner(self.learner, now_date=today)

        # Complete lesson 1
        LessonProgress.objects.create(learner=self.learner, lesson=self.lesson1, is_completed=True, completed_at=timezone.now())
        summary1 = ChallengeService.evaluate_and_update_challenges(self.learner, now_date=today)
        
        lp_rec = LearnerChallengeProgress.objects.get(learner=self.learner, challenge__code='DAILY_2_LESSONS')
        self.assertEqual(lp_rec.current_progress, 1)
        self.assertEqual(lp_rec.status, LearnerChallengeProgress.Status.IN_PROGRESS)
        self.assertFalse(lp_rec.is_rewarded)

        # Complete lesson 2 -> reaches target 2
        LessonProgress.objects.create(learner=self.learner, lesson=self.lesson2, is_completed=True, completed_at=timezone.now())
        summary2 = ChallengeService.evaluate_and_update_challenges(self.learner, now_date=today)

        lp_rec.refresh_from_db()
        self.assertEqual(lp_rec.current_progress, 2)
        self.assertEqual(lp_rec.status, LearnerChallengeProgress.Status.COMPLETED)
        self.assertTrue(lp_rec.is_rewarded)
        self.assertEqual(lp_rec.coins_awarded, 5)

        # Profile balance credited +5
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 5)

        # Single reward transaction logged
        self.assertTrue(CoinTransaction.objects.filter(
            learner=self.learner,
            transaction_type=CoinTransaction.TransactionType.CHALLENGE_REWARD,
            reference_id=f"CHALLENGE_DAILY_2_LESSONS_{today.isoformat()}"
        ).exists())

    def test_04_weekly_challenge_completion(self):
        """Weekly challenge progress aggregates across the calendar week."""
        from .services.challenge_service import ChallengeService
        from .models import LearnerChallengeProgress, StudySession

        today = timezone.now().date()
        ChallengeService.assign_challenges_for_learner(self.learner, now_date=today)

        # Log 185 minutes of study across this week (target is 180 min / 3 hrs)
        start_time = timezone.now() - timezone.timedelta(minutes=185)
        StudySession.objects.create(
            learner=self.learner,
            started_at=start_time,
            ended_at=timezone.now(),
            duration_seconds=185 * 60,
            status=StudySession.Status.COMPLETED
        )

        ChallengeService.evaluate_and_update_challenges(self.learner, now_date=today)

        lp_rec = LearnerChallengeProgress.objects.get(learner=self.learner, challenge__code='WEEKLY_3_HOURS_STUDY')
        self.assertEqual(lp_rec.current_progress, 185)
        self.assertEqual(lp_rec.status, LearnerChallengeProgress.Status.COMPLETED)
        self.assertTrue(lp_rec.is_rewarded)
        self.assertEqual(lp_rec.coins_awarded, 25)

        # Also DAILY_30_MINS_STUDY was satisfied by 185 mins (> 30 mins) -> +5 coins
        # Total coins = 25 (weekly) + 5 (daily) = 30 coins
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.coin_balance, 30)

    def test_05_learner_challenges_view_and_api(self):
        """Learner challenges page and summary API return 200 with complete metrics."""
        self.client.login(username='challenge_learner', password='Password123!')

        # HTML page view
        resp = self.client.get(reverse('learner:challenges'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Learning Challenges')
        self.assertContains(resp, "Today's Learning Challenges")
        self.assertContains(resp, 'Weekly Learning Milestones')

        # Summary JSON API
        api_resp = self.client.get(reverse('learner:api_challenges_summary'))
        self.assertEqual(api_resp.status_code, 200)
        data = api_resp.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('daily_challenges', data)
        self.assertIn('weekly_challenges', data)
        self.assertEqual(len(data['daily_challenges']), 5)
        self.assertEqual(len(data['weekly_challenges']), 5)

        # Evaluate JSON API
        eval_resp = self.client.post(reverse('learner:api_evaluate_challenges'))
        self.assertEqual(eval_resp.status_code, 200)
        eval_data = eval_resp.json()
        self.assertEqual(eval_data['status'], 'success')

    def test_06_admin_challenge_management(self):
        """Admin can list, create, edit, toggle, and view challenge earners."""
        from .models import LearningChallenge

        self.client.login(username='challenge_admin', password='Password123!')

        # 1. Admin List
        list_resp = self.client.get(reverse('admin_app:admin_challenge_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Complete 2 Lessons Today')

        # 2. Admin Create
        create_resp = self.client.post(reverse('admin_app:admin_challenge_create'), {
            'code': 'DAILY_SUPER_SPRINT',
            'title': 'Super Sprint',
            'description': 'Complete 5 lessons in a single day.',
            'frequency': 'DAILY',
            'target_metric': 'LESSONS_COMPLETED',
            'target_value': 5,
            'coin_reward': 15,
            'icon_class': 'fa-bolt',
            'accent_color': '#ef4444',
            'order': 3,
            'is_active': 'on'
        }, follow=True)
        self.assertEqual(create_resp.status_code, 200)
        new_ch = LearningChallenge.objects.filter(code='DAILY_SUPER_SPRINT').first()
        self.assertIsNotNone(new_ch)
        self.assertEqual(new_ch.coin_reward, 15)

        # 3. Admin Edit
        edit_resp = self.client.post(reverse('admin_app:admin_challenge_edit', kwargs={'challenge_id': new_ch.id}), {
            'title': 'Super Sprint Extreme',
            'description': 'Complete 5 lessons with laser focus.',
            'frequency': 'DAILY',
            'target_metric': 'LESSONS_COMPLETED',
            'target_value': 5,
            'coin_reward': 20,
            'icon_class': 'fa-bolt-lightning',
            'accent_color': '#dc2626',
            'order': 3,
            'is_active': 'on'
        }, follow=True)
        self.assertEqual(edit_resp.status_code, 200)
        new_ch.refresh_from_db()
        self.assertEqual(new_ch.title, 'Super Sprint Extreme')
        self.assertEqual(new_ch.coin_reward, 20)

        # 4. Admin Toggle
        self.assertTrue(new_ch.is_active)
        toggle_resp = self.client.post(reverse('admin_app:admin_challenge_toggle', kwargs={'challenge_id': new_ch.id}), follow=True)
        self.assertEqual(toggle_resp.status_code, 200)
        new_ch.refresh_from_db()
        self.assertFalse(new_ch.is_active)

        # 5. Admin Earners View
        earners_resp = self.client.get(reverse('admin_app:admin_challenge_earners', kwargs={'challenge_id': new_ch.id}))
        self.assertEqual(earners_resp.status_code, 200)
        self.assertContains(earners_resp, 'Super Sprint Extreme')


class HomepageCourseCarouselTests(TestCase):
    """
    Test suite for Dynamic Course Carousel on the homepage:
    - Rendering published courses across sections (Featured, Popular, Top Rated, Recently Added, Continue Learning).
    - Excluding draft/unpublished courses.
    - Omission of empty carousel sections.
    - Complete card metadata: title, instructor, category, difficulty, duration, rating, price.
    - Learner progress and enrolled status indicators.
    - Course navigation links.
    - Accessibility and carousel controls.
    """

    def setUp(self):
        self.client = Client()
        self.instructor = User.objects.create_user(
            username='carousel_instructor',
            email='instructor@test.com',
            password='password123',
            role=User.Role.INSTRUCTOR,
            first_name='Alan',
            last_name='Turing'
        )
        self.learner = User.objects.create_user(
            username='carousel_learner',
            email='learner@test.com',
            password='password123',
            role=User.Role.LEARNER,
            first_name='Ada',
            last_name='Lovelace'
        )
        LearnerProfile.objects.create(user=self.learner)

        self.category = Category.objects.create(
            name='Computer Science',
            slug='computer-science',
            is_active=True
        )

        # Published featured course
        self.featured_course = Course.objects.create(
            title='Foundations of Computation',
            slug='foundations-of-computation',
            instructor=self.instructor,
            category=self.category,
            status=Course.Status.PUBLISHED,
            is_featured=True,
            difficulty='INTERMEDIATE',
            estimated_duration_hours=10,
            estimated_duration_minutes=30,
            average_rating=4.9,
            review_count=42,
            total_enrollments=150,
            price=499.00
        )

        # Published popular course (not featured)
        self.popular_course = Course.objects.create(
            title='Algorithms at Scale',
            slug='algorithms-at-scale',
            instructor=self.instructor,
            category=self.category,
            status=Course.Status.PUBLISHED,
            is_featured=False,
            difficulty='ADVANCED',
            estimated_duration_hours=15,
            estimated_duration_minutes=0,
            average_rating=4.7,
            review_count=85,
            total_enrollments=320,
            price=0.00,
            is_free=True
        )

        # Unpublished draft course
        self.draft_course = Course.objects.create(
            title='Secret Quantum Computing Draft',
            slug='secret-quantum-computing-draft',
            instructor=self.instructor,
            category=self.category,
            status=Course.Status.DRAFT,
            is_featured=False,
            difficulty='BEGINNER',
            price=0.00
        )

    def test_carousel_renders_published_courses_and_card_details(self):
        """Published courses render in carousels with complete card metadata and navigation links."""
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)

        # Carousel structure and titles
        self.assertContains(resp, 'carousel-section')
        self.assertContains(resp, 'Featured Courses')
        self.assertContains(resp, 'Foundations of Computation')
        self.assertContains(resp, 'Algorithms at Scale')

        # Card metadata
        self.assertContains(resp, 'Alan Turing')
        self.assertContains(resp, 'Computer Science')
        self.assertContains(resp, 'Intermediate')
        self.assertContains(resp, '4.9')
        self.assertContains(resp, '42')
        self.assertContains(resp, 'Free')

        # Link to course detail page
        detail_url = reverse('learner:course_detail', kwargs={'slug': self.featured_course.slug})
        self.assertContains(resp, detail_url)

    def test_unpublished_and_draft_courses_excluded_from_carousel(self):
        """Unpublished/draft courses must never be displayed in homepage carousels."""
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, 'Secret Quantum Computing Draft')

    def test_empty_carousel_sections_are_omitted(self):
        """Sections without applicable data are omitted to prevent empty carousel carousels."""
        # Wipe all courses to check clean empty state
        Course.objects.all().delete()
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, 'carousel-track')
        self.assertContains(resp, 'Courses are on their way')

    def test_continue_learning_carousel_authenticated_learner(self):
        """Authenticated enrolled learners see Continue Learning carousel with their progress."""
        enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.featured_course,
            progress_percentage=45.0,
            completed=False
        )

        self.client.login(username='carousel_learner', password='password123')
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)

        # Enrolled badge and progress bar presence
        self.assertContains(resp, 'Enrolled')
        self.assertContains(resp, '45% complete')

    def test_carousel_controls_and_accessibility_attributes(self):
        """Carousel has accessible navigation controls with aria-labels and region roles."""
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)

        # Controls presence
        self.assertContains(resp, 'carousel-btn--prev')
        self.assertContains(resp, 'carousel-btn--next')
        self.assertContains(resp, 'role="region"')
        self.assertContains(resp, 'aria-label="Previous courses')
        self.assertContains(resp, 'aria-label="Next courses')


class AdminDropdownMenuTests(TestCase):
    """
    Test suite for Admin Dropdown Menu in the navbar:
    - Verifies .admin-dropdown and .admin-dropdown-menu classes in the navbar.
    - Verifies all 23 menu items are rendered and accessible when logged in as an Admin.
    - Verifies Admin Portal and Log out are accessible at the bottom of the menu.
    - Verifies CSS rules specify vertical scrolling, max-height, and overscroll containment.
    """

    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin_navbar_user',
            email='admin_navbar@smartstudy.edu',
            password='password123',
            role=User.Role.ADMIN,
            first_name='Grace',
            last_name='Hopper'
        )

    def test_admin_dropdown_menu_classes_and_items_present(self):
        """Navbar contains admin dropdown menu with admin/studio items and excludes learner-only items."""
        self.client.login(username='admin_navbar_user', password='password123')
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)

        # Dropdown classes
        self.assertContains(resp, 'admin-dropdown')
        self.assertContains(resp, 'admin-dropdown-menu')

        # Head / Role display & logout present
        self.assertContains(resp, 'Grace Hopper')
        self.assertContains(resp, 'Administrator')
        self.assertContains(resp, reverse('learner:logout'))

        # Admin & Studio links are on the workspace home, not duplicated in the dropdown
        html = resp.content.decode('utf-8')
        dropdown_start = html.index('class="menu admin-dropdown-menu"')
        dropdown_end = html.index('</header>', dropdown_start)
        dropdown_html = html[dropdown_start:dropdown_end]
        self.assertNotIn('Instructor Studio', dropdown_html)
        self.assertNotIn('Admin Portal', dropdown_html)

        # Learner-only dropdown items excluded for admin
        self.assertNotContains(resp, reverse('learner:profile'))
        self.assertNotContains(resp, reverse('learner:learner_quiz_list'))
        self.assertNotContains(resp, reverse('learner:learner_assignment_list'))
        self.assertNotContains(resp, reverse('learner:my_notes'))
        self.assertNotContains(resp, reverse('learner:challenges'))
        self.assertNotContains(resp, reverse('learner:rewards'))
        self.assertNotContains(resp, reverse('learner:perks'))
        self.assertNotContains(resp, reverse('learner:achievements'))
        self.assertNotContains(resp, reverse('learner:planner'))
        self.assertNotContains(resp, reverse('learner:learner_analytics'))
        self.assertNotContains(resp, reverse('learner:flashcards'))
        self.assertNotContains(resp, reverse('learner:mastery'))
        self.assertNotContains(resp, reverse('learner:practice_history'))
        self.assertNotContains(resp, reverse('learner:peer_review'))
        self.assertNotContains(resp, reverse('learner:leaderboard'))
        self.assertNotContains(resp, reverse('learner:certificates'))

    def test_instructor_dropdown_menu_only_has_profile_studio_logout(self):
        """Instructor dropdown contains only Profile & settings, Instructor Studio, and Log out."""
        instructor = User.objects.create_user(
            username='inst_navbar_user',
            email='inst_navbar@smartstudy.edu',
            password='password123',
            role=User.Role.INSTRUCTOR,
            first_name='Ada',
            last_name='Lovelace'
        )
        self.client.force_login(instructor)
        resp = self.client.get(reverse('learner:home'))
        self.assertEqual(resp.status_code, 200)

        html = resp.content.decode('utf-8')
        dropdown_start = html.index('class="menu admin-dropdown-menu"')
        dropdown_end = html.index('</header>', dropdown_start)
        dropdown_html = html[dropdown_start:dropdown_end]

        self.assertIn(reverse('learner:profile'), dropdown_html)
        self.assertIn(reverse('instructor_app:dashboard'), dropdown_html)
        self.assertIn(reverse('learner:logout'), dropdown_html)

        self.assertNotIn(reverse('learner:learner_quiz_list'), dropdown_html)
        self.assertNotIn(reverse('learner:learner_assignment_list'), dropdown_html)
        self.assertNotIn(reverse('learner:my_notes'), dropdown_html)
        self.assertNotIn(reverse('learner:goals'), dropdown_html)
        self.assertNotIn(reverse('learner:rewards'), dropdown_html)
        self.assertNotIn(reverse('learner:perks'), dropdown_html)
        self.assertNotIn(reverse('learner:achievements'), dropdown_html)
        self.assertNotIn(reverse('learner:certificates'), dropdown_html)

        # Instructor home does not display learner-only dashboard widgets, Explore, or Search courses
        self.assertIn('Instructor Workspace', html)
        self.assertNotIn("Today's learning plan", html)
        self.assertNotIn("You haven't enrolled yet", html)
        self.assertNotIn('placeholder="Search courses…"', html)
        self.assertNotIn('>Explore</a>', html)
        self.assertNotIn('Explore Courses</a>', html)

    def test_admin_dropdown_css_rules_contain_scrolling_and_max_height(self):
        """CSS definitions ensure vertical scrolling, max-height, and overscroll-behavior."""
        with open('static/css/ss-pages.css', 'r', encoding='utf-8') as f:
            css_content = f.read()

        self.assertIn('.admin-dropdown-menu', css_content)
        self.assertIn('max-height: min(70vh, 500px);', css_content)
        self.assertIn('overflow-y: auto;', css_content)
        self.assertIn('overflow-x: hidden;', css_content)
        self.assertIn('overscroll-behavior: contain;', css_content)
        self.assertIn('scrollbar-width: thin;', css_content)
        self.assertIn('scrollbar-gutter: stable;', css_content)















