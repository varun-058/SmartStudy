import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from admin_app.models import User, Category, AuditLog
from instructor_app.models import Course, CourseModule, Lesson, LessonResource, CourseReviewHistory, InstructorProfile, InstructorApplication, Quiz, Assignment
from instructor_app.services.curriculum_service import CurriculumService
from instructor_app.services.performance_report_service import PerformanceReportService
from instructor_app.services.resource_service import ResourceService
from learner_app.models import (
    Enrollment, LearnerProfile, LessonProgress, CourseReview, QuizAttempt, AssignmentSubmission, Payment
)


class InstructorCoursePreviewAndPublishingTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create users
        self.admin_user = User.objects.create_superuser(
            username='admin_tester',
            email='admin@test.com',
            password='Password123!',
            role=User.Role.ADMIN
        )
        
        self.instructor1 = User.objects.create_user(
            username='prof_smith',
            email='smith@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)
        
        self.instructor2 = User.objects.create_user(
            username='prof_jones',
            email='jones@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)
        
        self.learner1 = User.objects.create_user(
            username='student_alice',
            email='alice@test.com',
            password='Password123!',
            role=User.Role.LEARNER
        )
        LearnerProfile.objects.get_or_create(user=self.learner1)

        self.category = Category.objects.create(name='Computer Science', slug='cs')

        # Create a small 1x1 test gif for thumbnail
        small_gif = (
            b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00'
            b'\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00'
            b'\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b'
        )
        self.thumbnail = SimpleUploadedFile('test_thumb.gif', small_gif, content_type='image/gif')

        # Draft course
        self.course = Course.objects.create(
            instructor=self.instructor1,
            category=self.category,
            title='Python Fundamentals',
            slug='python-fundamentals',
            subtitle='Learn Python from scratch',
            description='A comprehensive guide to Python basics.',
            status=Course.Status.DRAFT,
            thumbnail=self.thumbnail
        )

        # Add 1 module and 1 lesson with content
        self.module = CourseModule.objects.create(
            course=self.course,
            title='Module 1: Getting Started',
            order=1
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title='Lesson 1: Introduction to Python',
            content='Welcome to Python! In this lesson we learn variables and syntax.',
            order=1,
            is_published=True
        )

    def test_draft_course_creation_and_status(self):
        """Course created starts in DRAFT status and is not published."""
        self.assertEqual(self.course.status, Course.Status.DRAFT)
        self.assertIsNone(self.course.published_at)

    def test_checklist_evaluation_incomplete_course(self):
        """Checklist accurately detects missing elements and blocks publishing."""
        incomplete_course = Course.objects.create(
            instructor=self.instructor1,
            title='Incomplete Course',
            slug='incomplete-course',
            status=Course.Status.DRAFT
        )
        checklist = CurriculumService.get_publishing_checklist(incomplete_course)
        self.assertFalse(checklist['can_publish'])
        self.assertGreater(checklist['missing_count'], 0)
        
        # Verify specific missing items
        keys_not_met = [item['key'] for item in checklist['items'] if not item['is_met']]
        self.assertIn('description', keys_not_met)
        self.assertIn('thumbnail', keys_not_met)
        self.assertIn('category', keys_not_met)
        self.assertIn('modules', keys_not_met)
        self.assertIn('lessons', keys_not_met)

    def test_checklist_evaluation_complete_course(self):
        """Checklist passes all 7 criteria when course has all required assets."""
        checklist = CurriculumService.get_publishing_checklist(self.course)
        self.assertTrue(checklist['can_publish'])
        self.assertEqual(checklist['completed_count'], checklist['total_count'])
        self.assertEqual(checklist['missing_count'], 0)

    def test_course_preview_by_instructor_no_enrollment_created(self):
        """
        Instructor can preview their own draft course without paying or creating an enrollment.
        Preview flags are set and no LessonProgress is created.
        """
        self.client.force_login(self.instructor1)
        
        # Test preview redirect view
        preview_url = reverse('instructor_app:course_preview', kwargs={'course_id': self.course.id})
        response = self.client.get(preview_url)
        self.assertRedirects(response, reverse('learner:course_detail', kwargs={'slug': self.course.slug}))

        # Test learner course_detail page in preview mode
        detail_url = reverse('learner:course_detail', kwargs={'slug': self.course.slug})
        resp_detail = self.client.get(detail_url)
        self.assertEqual(resp_detail.status_code, 200)
        self.assertTrue(resp_detail.context['is_preview'])
        self.assertFalse(resp_detail.context['is_enrolled'])

        # Test player preview
        player_url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson.id})
        resp_player = self.client.get(player_url)
        self.assertEqual(resp_player.status_code, 200)
        self.assertTrue(resp_player.context['is_preview'])
        self.assertIsNone(resp_player.context['enrollment'])

        # Verify NO enrollment was created
        self.assertEqual(Enrollment.objects.filter(learner=self.instructor1, course=self.course).count(), 0)

    def test_course_preview_by_learner_on_draft_course_raises_404(self):
        """Learners attempting to view an unpublished draft course receive Http404."""
        self.client.force_login(self.learner1)
        
        detail_url = reverse('learner:course_detail', kwargs={'slug': self.course.slug})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 404)

        player_url = reverse('learner:learning_player', kwargs={'course_slug': self.course.slug, 'lesson_id': self.lesson.id})
        response_player = self.client.get(player_url)
        self.assertEqual(response_player.status_code, 404)

    def test_course_preview_by_other_instructor_raises_404(self):
        """An instructor cannot preview another instructor's draft course."""
        self.client.force_login(self.instructor2)
        
        # Cannot access preview redirect
        preview_url = reverse('instructor_app:course_preview', kwargs={'course_id': self.course.id})
        response = self.client.get(preview_url)
        self.assertEqual(response.status_code, 404)

        # Cannot view draft course detail
        detail_url = reverse('learner:course_detail', kwargs={'slug': self.course.slug})
        resp_detail = self.client.get(detail_url)
        self.assertEqual(resp_detail.status_code, 404)

    def test_publish_incomplete_course_rejected(self):
        """Publishing an incomplete course is rejected with error feedback and remains DRAFT."""
        incomplete_course = Course.objects.create(
            instructor=self.instructor1,
            title='Incomplete Python',
            slug='incomplete-python',
            status=Course.Status.DRAFT
        )
        self.client.force_login(self.instructor1)
        
        publish_url = reverse('instructor_app:course_publish', kwargs={'course_id': incomplete_course.id})
        response = self.client.post(publish_url)
        
        self.assertRedirects(response, reverse('instructor_app:course_curriculum', kwargs={'course_id': incomplete_course.id}))
        incomplete_course.refresh_from_db()
        self.assertEqual(incomplete_course.status, Course.Status.DRAFT)

    def test_publish_complete_course_succeeds(self):
        """Publishing a complete course updates status to PUBLISHED, sets published_at, and writes logs."""
        self.client.force_login(self.instructor1)
        
        publish_url = reverse('instructor_app:course_publish', kwargs={'course_id': self.course.id})
        response = self.client.post(publish_url)
        
        self.assertRedirects(response, reverse('instructor_app:course_curriculum', kwargs={'course_id': self.course.id}))
        
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.PUBLISHED)
        self.assertIsNotNone(self.course.published_at)

        # Review history logged
        history = CourseReviewHistory.objects.filter(course=self.course, action=CourseReviewHistory.ReviewAction.PUBLISHED).first()
        self.assertIsNotNone(history)
        self.assertEqual(history.reviewer, self.instructor1)

        # AuditLog logged
        audit = AuditLog.objects.filter(actor=self.instructor1, action=AuditLog.Action.COURSE_PUBLISH).first()
        self.assertIsNotNone(audit)

    def test_published_course_visible_in_catalog(self):
        """A published course is discoverable by learners in course_catalog."""
        # When draft, catalog does not include it
        catalog_url = reverse('learner:course_catalog')
        resp_draft = self.client.get(catalog_url)
        self.assertNotIn(self.course, resp_draft.context['page_obj'].object_list)

        # Publish
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.save()

        # Learner visits catalog
        self.client.force_login(self.learner1)
        resp_pub = self.client.get(catalog_url)
        self.assertIn(self.course, resp_pub.context['page_obj'].object_list)

    def test_unpublish_course_reverts_to_draft_and_preserves_enrollments(self):
        """Unpublishing moves course to DRAFT and removes from catalog, preserving all enrollments."""
        # 1. Publish and enroll learner
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.save()

        enrollment = Enrollment.objects.create(
            learner=self.learner1,
            course=self.course,
            progress_percentage=45.0
        )

        # 2. Instructor unpublishes course
        self.client.force_login(self.instructor1)
        unpublish_url = reverse('instructor_app:course_unpublish', kwargs={'course_id': self.course.id})
        response = self.client.post(unpublish_url)

        self.assertRedirects(response, reverse('instructor_app:course_curriculum', kwargs={'course_id': self.course.id}))
        
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.DRAFT)

        # 3. Enrollment record is strictly preserved
        enrollment_after = Enrollment.objects.filter(id=enrollment.id).first()
        self.assertIsNotNone(enrollment_after)
        self.assertEqual(enrollment_after.progress_percentage, 45.0)

        # 4. History and audit log
        history = CourseReviewHistory.objects.filter(course=self.course, action=CourseReviewHistory.ReviewAction.UNPUBLISHED).first()
        self.assertIsNotNone(history)
        audit = AuditLog.objects.filter(actor=self.instructor1, action=AuditLog.Action.COURSE_UNPUBLISH).first()
        self.assertIsNotNone(audit)

    def test_admin_course_publish_and_unpublish(self):
        """Administrator can review, publish, and unpublish courses from the admin portal."""
        self.client.force_login(self.admin_user)
        
        # Admin publishes course
        review_url = reverse('admin_app:review_course', kwargs={'course_id': self.course.id})
        resp_pub = self.client.post(review_url, {'action': 'publish'})
        self.assertRedirects(resp_pub, reverse('admin_app:course_list'))
        
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.PUBLISHED)

        # Admin unpublishes course
        resp_unpub = self.client.post(review_url, {'action': 'unpublish'})
        self.assertRedirects(resp_unpub, reverse('admin_app:course_list'))

        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.DRAFT)


class InstructorCoursePerformanceReportTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Admin
        self.admin = User.objects.create_superuser('admin_perf', 'admin_perf@test.com', 'Password123!', role=User.Role.ADMIN)
        
        # Instructors
        self.inst1 = User.objects.create_user('inst_perf1', 'inst1@test.com', 'Password123!', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.inst1, is_verified=True)
        
        self.inst2 = User.objects.create_user('inst_perf2', 'inst2@test.com', 'Password123!', role=User.Role.INSTRUCTOR)
        InstructorProfile.objects.create(user=self.inst2, is_verified=True)
        
        # Learners
        self.learner1 = User.objects.create_user('learner_perf1', 'lp1@test.com', 'Password123!', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.learner1)
        
        self.learner2 = User.objects.create_user('learner_perf2', 'lp2@test.com', 'Password123!', role=User.Role.LEARNER)
        LearnerProfile.objects.get_or_create(user=self.learner2)

        self.category = Category.objects.create(name='Data Science', slug='ds')

        # Course 1 for inst1 (Paid)
        self.course1 = Course.objects.create(
            instructor=self.inst1,
            category=self.category,
            title='Machine Learning 101',
            slug='machine-learning-101',
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.PAID,
            price=999.00
        )
        self.mod1 = CourseModule.objects.create(course=self.course1, title='Intro', order=1)
        self.les1 = Lesson.objects.create(module=self.mod1, title='Lesson 1', content='Content 1', is_published=True, order=1)
        self.les2 = Lesson.objects.create(module=self.mod1, title='Lesson 2', content='Content 2', is_published=True, order=2)

        # Course 2 for inst2
        self.course2 = Course.objects.create(
            instructor=self.inst2,
            category=self.category,
            title='Cloud DevOps',
            slug='cloud-devops',
            status=Course.Status.PUBLISHED
        )

    def test_instructor_can_view_own_course_report(self):
        """Instructor can view the performance report for their own course."""
        self.client.force_login(self.inst1)
        url = reverse('instructor_app:course_performance_report_detail', kwargs={'course_id': self.course1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_course'], self.course1)
        self.assertIsNotNone(response.context['report'])

    def test_instructor_cannot_view_other_instructor_report(self):
        """Instructor receives 404 when attempting to access another instructor's course report."""
        self.client.force_login(self.inst1)
        url = reverse('instructor_app:course_performance_report_detail', kwargs={'course_id': self.course2.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_enrollment_totals_and_payment_status_segregation(self):
        """
        Validates accurate enrollment counting.
        Failed and pending payments must NOT be counted as successful paid enrollments.
        """
        # Paid successful enrollment
        Enrollment.objects.create(
            learner=self.learner1,
            course=self.course1,
            payment_status=Enrollment.PaymentStatus.PAID,
            status=Enrollment.Status.ACTIVE
        )
        # Pending payment enrollment
        Enrollment.objects.create(
            learner=self.learner2,
            course=self.course1,
            payment_status=Enrollment.PaymentStatus.PENDING,
            status=Enrollment.Status.ACTIVE
        )

        report = PerformanceReportService.get_course_performance_report(self.course1)
        self.assertEqual(report['enrollment_report']['total_enrollments'], 2)
        # Only 1 successful paid enrollment; pending is excluded from paid_enrollments
        self.assertEqual(report['enrollment_report']['paid_enrollments'], 1)

    def test_course_completion_calculations_from_lesson_progress(self):
        """Validates that course progress correctly categorizes not started, started, and completed."""
        # Learner 1: 100% completed
        e1 = Enrollment.objects.create(
            learner=self.learner1,
            course=self.course1,
            progress_percentage=100.0,
            completed=True,
            status=Enrollment.Status.COMPLETED
        )
        LessonProgress.objects.create(learner=self.learner1, lesson=self.les1, is_completed=True)
        LessonProgress.objects.create(learner=self.learner1, lesson=self.les2, is_completed=True)

        # Learner 2: 50% in progress
        e2 = Enrollment.objects.create(
            learner=self.learner2,
            course=self.course1,
            progress_percentage=50.0,
            last_accessed_lesson=self.les1,
            status=Enrollment.Status.ACTIVE
        )
        LessonProgress.objects.create(learner=self.learner2, lesson=self.les1, is_completed=True)

        report = PerformanceReportService.get_course_performance_report(self.course1)
        prog = report['progress_report']
        self.assertEqual(prog['total_enrolled'], 2)
        self.assertEqual(prog['completed_count'], 1)
        self.assertEqual(prog['in_progress_count'], 1)
        self.assertEqual(prog['not_started_count'], 0)
        self.assertEqual(prog['avg_completion_percentage'], 75.0)

        # Highest and lowest lesson checks
        self.assertEqual(prog['highest_completion_lessons'][0]['id'], self.les1.id)
        self.assertEqual(prog['highest_completion_lessons'][0]['completion_count'], 2)

    def test_quiz_and_assignment_report_with_actual_records(self):
        """Quiz attempts and assignment submissions are aggregated accurately."""
        # Create Quiz & Attempts
        quiz = Quiz.objects.create(course=self.course1, instructor=self.inst1, title='ML Basics Quiz')
        QuizAttempt.objects.create(quiz=quiz, learner=self.learner1, total_marks=10, marks_obtained=8, percentage=80.0, passed=True)
        QuizAttempt.objects.create(quiz=quiz, learner=self.learner2, total_marks=10, marks_obtained=6, percentage=60.0, passed=True)

        # Create Assignment & Submissions
        assign = Assignment.objects.create(course=self.course1, instructor=self.inst1, title='Project 1', total_marks=100)
        AssignmentSubmission.objects.create(assignment=assign, learner=self.learner1, status='Reviewed', marks_obtained=95)
        AssignmentSubmission.objects.create(assignment=assign, learner=self.learner2, status='Submitted')

        report = PerformanceReportService.get_course_performance_report(self.course1)

        # Verify Quiz metrics
        q_rep = report['quiz_report']
        self.assertTrue(q_rep['has_quizzes'])
        self.assertEqual(q_rep['total_attempts'], 2)
        self.assertEqual(q_rep['avg_score'], 70.0)
        self.assertEqual(q_rep['highest_score'], 80.0)
        self.assertEqual(q_rep['lowest_score'], 60.0)
        self.assertEqual(q_rep['unique_learners'], 2)

        # Verify Assignment metrics
        a_rep = report['assignment_report']
        self.assertTrue(a_rep['has_assignments'])
        self.assertEqual(a_rep['total_submissions'], 2)
        self.assertEqual(a_rep['reviewed_submissions'], 1)
        self.assertEqual(a_rep['pending_submissions'], 1)
        self.assertEqual(a_rep['avg_marks'], 95.0)

    def test_rating_report_includes_only_approved_reviews(self):
        """Unapproved reviews are strictly excluded from rating averages and distributions."""
        # Approved 5-star review
        CourseReview.objects.create(course=self.course1, learner=self.learner1, rating=5, comment='Great course!', is_approved=True)
        # Unapproved 1-star review (e.g. flagged for moderation)
        CourseReview.objects.create(course=self.course1, learner=self.learner2, rating=1, comment='Spam comment', is_approved=False)

        report = PerformanceReportService.get_course_performance_report(self.course1)
        r_rep = report['review_report']
        self.assertEqual(r_rep['total_approved_reviews'], 1)
        self.assertEqual(r_rep['average_rating'], 5.0)
        self.assertEqual(r_rep['distribution'][5], 1)
        self.assertEqual(r_rep['distribution'][1], 0)

    def test_date_range_filters(self):
        """Date filtering correctly scopes enrollments, attempts, and reviews."""
        # Enrollment created today
        Enrollment.objects.create(learner=self.learner1, course=self.course1, status=Enrollment.Status.ACTIVE)

        # Filter: current_month
        rep_month = PerformanceReportService.get_course_performance_report(self.course1, date_range='current_month')
        self.assertEqual(rep_month['enrollment_report']['total_enrollments'], 1)

        # Filter: 3_months
        rep_3m = PerformanceReportService.get_course_performance_report(self.course1, date_range='3_months')
        self.assertEqual(rep_3m['enrollment_report']['total_enrollments'], 1)

    def test_empty_course_displays_clean_state(self):
        """Course with no enrollments, quizzes, or reviews handles zeros gracefully."""
        report = PerformanceReportService.get_course_performance_report(self.course2)
        self.assertEqual(report['overview']['total_enrolled'], 0)
        self.assertEqual(report['overview']['completed_learners'], 0)
        self.assertEqual(report['overview']['completion_percentage'], 0.0)
        self.assertFalse(report['quiz_report']['has_quizzes'])
        self.assertFalse(report['assignment_report']['has_assignments'])
        self.assertFalse(report['review_report']['has_reviews'])

    def test_admin_access_to_course_performance_report(self):
        """Platform administrator can view performance reports for any course."""
        self.client.force_login(self.admin)
        url = reverse('admin_app:admin_course_performance_report_detail', kwargs={'course_id': self.course1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_course'], self.course1)
        self.assertIsNotNone(response.context['report'])


class CourseResourceLibraryAndDownloadManagerTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Admin
        self.admin = User.objects.create_superuser(
            username='res_admin',
            email='res_admin@test.com',
            password='Password123!',
            role=User.Role.ADMIN
        )

        # Instructors
        self.instructor1 = User.objects.create_user(
            username='res_instructor1',
            email='res_inst1@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)

        self.instructor2 = User.objects.create_user(
            username='res_instructor2',
            email='res_inst2@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)

        # Learners
        self.enrolled_learner = User.objects.create_user(
            username='enrolled_student',
            email='enrolled@test.com',
            password='Password123!',
            role=User.Role.LEARNER
        )
        LearnerProfile.objects.get_or_create(user=self.enrolled_learner)

        self.unenrolled_learner = User.objects.create_user(
            username='unenrolled_student',
            email='unenrolled@test.com',
            password='Password123!',
            role=User.Role.LEARNER
        )
        LearnerProfile.objects.get_or_create(user=self.unenrolled_learner)

        self.category = Category.objects.create(name='Computer Science', slug='cs-res')

        # Course 1 owned by instructor 1
        self.course1 = Course.objects.create(
            instructor=self.instructor1,
            category=self.category,
            title='Python Algorithms & Data Structures',
            slug='python-algorithms-ds',
            status='PUBLISHED',
            access_type=Course.AccessType.PAID,
            price=29.99
        )
        self.module1 = CourseModule.objects.create(course=self.course1, title='Core Data Structures', order=1)
        self.lesson1 = Lesson.objects.create(module=self.module1, title='Linked Lists & Arrays', order=1, is_published=True)

        # Course 2 owned by instructor 2
        self.course2 = Course.objects.create(
            instructor=self.instructor2,
            category=self.category,
            title='Advanced System Design',
            slug='advanced-system-design',
            status='PUBLISHED',
            access_type=Course.AccessType.PAID,
            price=49.99
        )

        # Enroll learner in course 1
        self.enrollment = Enrollment.objects.create(
            learner=self.enrolled_learner,
            course=self.course1,
            status=Enrollment.Status.ACTIVE
        )

    def test_instructor_upload_pdf_resource(self):
        """Instructor can upload a PDF resource to their course."""
        self.client.force_login(self.instructor1)
        pdf_file = SimpleUploadedFile("syllabus.pdf", b"%PDF-1.4 sample content", content_type="application/pdf")
        url = reverse('instructor_app:course_resource_upload', kwargs={'course_id': self.course1.id})

        response = self.client.post(url, {
            'title': 'Course Syllabus',
            'description': 'Full term syllabus and schedule',
            'resource_file': pdf_file,
        })
        self.assertEqual(response.status_code, 302)

        res = LessonResource.objects.filter(course=self.course1, title='Course Syllabus').first()
        self.assertIsNotNone(res)
        self.assertEqual(res.file_type, 'pdf')
        self.assertTrue(res.is_previewable)
        self.assertEqual(res.description, 'Full term syllabus and schedule')

    def test_instructor_upload_ppt_resource(self):
        """Instructor can upload a PPT/PPTX presentation resource."""
        self.client.force_login(self.instructor1)
        ppt_file = SimpleUploadedFile("lecture1.pptx", b"dummy pptx binary data", content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")
        url = reverse('instructor_app:course_resource_upload', kwargs={'course_id': self.course1.id})

        response = self.client.post(url, {
            'title': 'Lecture 1 Slides',
            'resource_file': ppt_file,
            'module_id': self.module1.id,
        })
        self.assertEqual(response.status_code, 302)

        res = LessonResource.objects.filter(course=self.course1, title='Lecture 1 Slides').first()
        self.assertIsNotNone(res)
        self.assertEqual(res.file_type, 'pptx')
        self.assertEqual(res.module, self.module1)
        self.assertFalse(res.is_previewable)

    def test_instructor_associate_resource_with_lesson(self):
        """Instructor can associate a resource with a specific lesson."""
        self.client.force_login(self.instructor1)
        txt_file = SimpleUploadedFile("notes.txt", b"Lesson 1 detailed notes", content_type="text/plain")
        url = reverse('instructor_app:course_resource_upload', kwargs={'course_id': self.course1.id})

        response = self.client.post(url, {
            'title': 'Lesson 1 Summary Notes',
            'resource_file': txt_file,
            'module_id': self.module1.id,
            'lesson_id': self.lesson1.id,
        })
        self.assertEqual(response.status_code, 302)

        res = LessonResource.objects.filter(lesson=self.lesson1, title='Lesson 1 Summary Notes').first()
        self.assertIsNotNone(res)
        self.assertEqual(res.module, self.module1)
        self.assertEqual(res.course, self.course1)

    def test_instructor_edit_resource_details(self):
        """Instructor can update resource title and description."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Old Title',
            description='Old Description',
            file=SimpleUploadedFile("doc.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        )

        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_resource_edit', kwargs={'resource_id': res.id})
        response = self.client.post(url, {
            'title': 'Updated Title',
            'description': 'Updated Description',
            'scope_type': 'course',
        })
        self.assertEqual(response.status_code, 302)

        res.refresh_from_db()
        self.assertEqual(res.title, 'Updated Title')
        self.assertEqual(res.description, 'Updated Description')

    def test_instructor_replace_uploaded_file(self):
        """Instructor can replace an existing uploaded file with a new file."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Cheatsheet',
            file=SimpleUploadedFile("cheatsheet_v1.pdf", b"%PDF-1.4 v1", content_type="application/pdf")
        )
        old_filename = res.file_name

        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_resource_edit', kwargs={'resource_id': res.id})
        new_file = SimpleUploadedFile("cheatsheet_v2.docx", b"docx v2 bytes", content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

        response = self.client.post(url, {
            'title': 'Cheatsheet v2',
            'scope_type': 'course',
            'new_file': new_file,
        })
        self.assertEqual(response.status_code, 302)

        res.refresh_from_db()
        self.assertEqual(res.title, 'Cheatsheet v2')
        self.assertEqual(res.file_type, 'docx')
        self.assertEqual(res.file_name, 'cheatsheet_v2.docx')

    def test_instructor_delete_resource(self):
        """Instructor can delete a resource safely."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Temporary Resource',
            file=SimpleUploadedFile("temp.txt", b"temp content", content_type="text/plain")
        )
        res_id = res.id

        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:lesson_resource_delete', kwargs={'resource_id': res_id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)

        self.assertFalse(LessonResource.objects.filter(id=res_id).exists())

    def test_instructor_cannot_modify_or_delete_other_instructor_resources(self):
        """An instructor cannot edit or delete resources belonging to another instructor."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Instructor 1 Resource',
            file=SimpleUploadedFile("res1.pdf", b"%PDF-1.4 sample", content_type="application/pdf")
        )

        # Instructor 2 attempts to edit
        self.client.force_login(self.instructor2)
        edit_url = reverse('instructor_app:course_resource_edit', kwargs={'resource_id': res.id})
        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 404)

        # Instructor 2 attempts to delete
        delete_url = reverse('instructor_app:lesson_resource_delete', kwargs={'resource_id': res.id})
        response = self.client.post(delete_url)
        self.assertEqual(response.status_code, 404)

        # Resource remains intact
        self.assertTrue(LessonResource.objects.filter(id=res.id).exists())

    def test_learner_open_enrolled_course_resource_library(self):
        """Enrolled learner can view the resource library for their course."""
        LessonResource.objects.create(
            course=self.course1,
            title='Reference Guide',
            description='Quick reference guide for algorithms',
            file=SimpleUploadedFile("guide.pdf", b"%PDF-1.4 sample", content_type="application/pdf")
        )

        self.client.force_login(self.enrolled_learner)
        url = reverse('learner:course_resources', kwargs={'course_slug': self.course1.slug})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reference Guide')
        self.assertContains(response, 'Quick reference guide for algorithms')

    def test_learner_filter_resources_by_file_type(self):
        """Learner can filter resources by type (e.g., pdf, zip)."""
        pdf_res = LessonResource.objects.create(
            course=self.course1,
            title='Cheatsheet PDF',
            file=SimpleUploadedFile("sheet.pdf", b"%PDF-1.4 data", content_type="application/pdf")
        )
        zip_res = LessonResource.objects.create(
            course=self.course1,
            title='Starter Code ZIP',
            file=SimpleUploadedFile("code.zip", b"PK archive data", content_type="application/zip")
        )

        self.client.force_login(self.enrolled_learner)
        url = reverse('learner:course_resources', kwargs={'course_slug': self.course1.slug})

        # Filter by PDF
        response = self.client.get(url, {'type': 'pdf'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cheatsheet PDF')
        self.assertNotContains(response, 'Starter Code ZIP')

        # Filter by ZIP
        response = self.client.get(url, {'type': 'zip'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Starter Code ZIP')
        self.assertNotContains(response, 'Cheatsheet PDF')

    def test_learner_preview_pdf_resource(self):
        """Learner can preview a PDF in the browser inline."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Inline PDF',
            file=SimpleUploadedFile("preview.pdf", b"%PDF-1.4 previewable data", content_type="application/pdf")
        )

        self.client.force_login(self.enrolled_learner)
        url = reverse('learner:resource_preview', kwargs={'resource_id': res.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('inline', response['Content-Disposition'])

    def test_learner_download_resource(self):
        """Learner can download a resource as an attachment and increment counter."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Downloadable Slide',
            file=SimpleUploadedFile("slides.pptx", b"slides binary", content_type="application/vnd.ms-powerpoint")
        )
        initial_downloads = res.download_count

        self.client.force_login(self.enrolled_learner)
        url = reverse('learner:resource_download', kwargs={'resource_id': res.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response['Content-Disposition'])
        res.refresh_from_db()
        self.assertEqual(res.download_count, initial_downloads + 1)

    def test_learner_cannot_access_unenrolled_course_resources(self):
        """Unenrolled learner receives 404 when trying to view resources of a paid course."""
        self.client.force_login(self.unenrolled_learner)
        url = reverse('learner:course_resources', kwargs={'course_slug': self.course1.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_direct_unauthorized_download_and_preview_blocked(self):
        """Unenrolled learner cannot bypass access controls via direct resource ID URLs."""
        res = LessonResource.objects.create(
            course=self.course1,
            title='Protected Resource',
            file=SimpleUploadedFile("protected.pdf", b"%PDF-1.4 secret", content_type="application/pdf")
        )

        self.client.force_login(self.unenrolled_learner)

        # Direct download blocked
        dl_url = reverse('learner:resource_download', kwargs={'resource_id': res.id})
        dl_resp = self.client.get(dl_url)
        self.assertEqual(dl_resp.status_code, 404)

        # Direct preview blocked
        prev_url = reverse('learner:resource_preview', kwargs={'resource_id': res.id})
        prev_resp = self.client.get(prev_url)
        self.assertEqual(prev_resp.status_code, 404)

    def test_security_invalid_file_extension_rejected(self):
        """Dangerous and executable file types (.exe, .sh, .bat) are strictly rejected."""
        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_resource_upload', kwargs={'course_id': self.course1.id})

        for bad_ext in ['malware.exe', 'script.sh', 'batch.bat', 'hack.js']:
            bad_file = SimpleUploadedFile(bad_ext, b"malicious script", content_type="application/octet-stream")
            response = self.client.post(url, {
                'title': f'Bad File {bad_ext}',
                'resource_file': bad_file,
            })
            self.assertFalse(LessonResource.objects.filter(title=f'Bad File {bad_ext}').exists())

    def test_security_oversized_upload_rejected(self):
        """Files exceeding the 50 MB limit are rejected."""
        from django.core.exceptions import ValidationError
        from unittest.mock import patch

        class MockLargeFile:
            name = 'huge_archive.zip'
            size = 55 * 1024 * 1024  # 55 MB
            content_type = 'application/zip'

        is_valid, err = ResourceService.validate_file(MockLargeFile())
        self.assertFalse(is_valid)
        self.assertIn("exceeds maximum limit", err)

        with self.assertRaises(ValidationError):
            ResourceService.create_resource(
                course=self.course1,
                title='Huge Archive',
                file=MockLargeFile()
            )

        # Also test rejection in view via validation
        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_resource_upload', kwargs={'course_id': self.course1.id})
        with patch.object(ResourceService, 'validate_file', return_value=(False, "Resource file exceeds maximum limit of 50 MB.")):
            dummy = SimpleUploadedFile("dummy.zip", b"dummy", content_type="application/zip")
            response = self.client.post(url, {
                'title': 'Huge Archive View Test',
                'resource_file': dummy,
            })
            self.assertFalse(LessonResource.objects.filter(title='Huge Archive View Test').exists())

    def test_security_path_traversal_filename_blocked(self):
        """Filenames containing path traversal characters (../) are rejected."""
        from django.core.exceptions import ValidationError
        from unittest.mock import patch

        class MockBadFile:
            name = '../../etc/passwd.pdf'
            size = 1024
            content_type = 'application/pdf'

        is_valid, err = ResourceService.validate_file(MockBadFile())
        self.assertFalse(is_valid)
        self.assertIn("path traversal", err.lower())

        with self.assertRaises(ValidationError):
            ResourceService.create_resource(
                course=self.course1,
                title='Traversal Test',
                file=MockBadFile()
            )

        # View-level validation prevents path traversal creation
        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_resource_upload', kwargs={'course_id': self.course1.id})
        with patch.object(ResourceService, 'validate_file', return_value=(False, "Invalid filename or path traversal detected.")):
            dummy = SimpleUploadedFile("bad.pdf", b"data", content_type="application/pdf")
            response = self.client.post(url, {
                'title': 'Traversal View Test',
                'resource_file': dummy,
            })
            self.assertFalse(LessonResource.objects.filter(title='Traversal View Test').exists())


class CoursePrerequisitesAndRequirementsTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.instructor1 = User.objects.create_user(
            username='req_inst1',
            email='req_inst1@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)

        self.instructor2 = User.objects.create_user(
            username='req_inst2',
            email='req_inst2@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)

        self.learner = User.objects.create_user(
            username='req_learner',
            email='req_learner@test.com',
            password='Password123!',
            role=User.Role.LEARNER
        )
        LearnerProfile.objects.get_or_create(user=self.learner)

        self.category = Category.objects.create(name='Web Development', slug='web-dev')

        self.course1 = Course.objects.create(
            instructor=self.instructor1,
            category=self.category,
            title='Django Full-Stack Mastery',
            slug='django-full-stack-mastery',
            status='PUBLISHED',
            access_type=Course.AccessType.FREE,
            price=0.00
        )

        self.course2_empty = Course.objects.create(
            instructor=self.instructor1,
            category=self.category,
            title='Python From Scratch',
            slug='python-from-scratch',
            status='PUBLISHED',
            access_type=Course.AccessType.FREE,
            price=0.00
        )

    def test_instructor_adds_course_prerequisites(self):
        """Instructor can add multiple prerequisites to a course."""
        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_requirements', kwargs={'course_id': self.course1.id})
        response = self.client.post(url, {
            'learning_outcomes': 'Build web apps\nWork with databases',
            'prerequisites': 'Basic Python knowledge\nFamiliarity with HTML and CSS\nBasic mathematics',
            'target_audience': 'Beginners learning Python\nStudents interested in backend development',
        })
        self.assertEqual(response.status_code, 302)

        self.course1.refresh_from_db()
        prereqs = self.course1.get_prerequisites_list()
        self.assertEqual(len(prereqs), 3)
        self.assertIn('Basic Python knowledge', prereqs)
        self.assertIn('Familiarity with HTML and CSS', prereqs)
        self.assertIn('Basic mathematics', prereqs)
        self.assertTrue(self.course1.has_prerequisites)

    def test_instructor_adds_learning_outcomes(self):
        """Instructor can add multiple learning outcomes (What You Will Learn)."""
        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_requirements', kwargs={'course_id': self.course1.id})
        response = self.client.post(url, {
            'learning_outcomes': 'Understand Python fundamentals\nBuild Django web applications\nWork with relational databases\nCreate REST APIs',
            'prerequisites': 'None',
            'target_audience': 'Junior developers',
        })
        self.assertEqual(response.status_code, 302)

        self.course1.refresh_from_db()
        outcomes = self.course1.get_outcomes_list()
        self.assertEqual(len(outcomes), 4)
        self.assertIn('Understand Python fundamentals', outcomes)
        self.assertIn('Build Django web applications', outcomes)
        self.assertIn('Work with relational databases', outcomes)
        self.assertIn('Create REST APIs', outcomes)

    def test_instructor_adds_intended_audience_descriptions(self):
        """Instructor can add multiple target audience persona descriptions."""
        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_requirements', kwargs={'course_id': self.course1.id})
        response = self.client.post(url, {
            'learning_outcomes': 'Web development skills',
            'prerequisites': 'Basic computer skills',
            'target_audience': 'Beginners learning Python\nStudents interested in backend development\nDevelopers who want to learn Django',
        })
        self.assertEqual(response.status_code, 302)

        self.course1.refresh_from_db()
        audience = self.course1.get_target_audience_list()
        self.assertEqual(len(audience), 3)
        self.assertIn('Beginners learning Python', audience)
        self.assertIn('Students interested in backend development', audience)
        self.assertIn('Developers who want to learn Django', audience)

    def test_instructor_edits_existing_entries(self):
        """Instructor can edit existing requirement entries."""
        self.course1.set_prerequisites_list(['Old Prereq 1', 'Old Prereq 2'])
        self.course1.set_outcomes_list(['Old Outcome 1'])
        self.course1.save()

        self.client.force_login(self.instructor1)
        url = reverse('instructor_app:course_requirements', kwargs={'course_id': self.course1.id})
        response = self.client.post(url, {
            'prerequisites': 'Updated Prereq 1\nUpdated Prereq 2',
            'learning_outcomes': 'Updated Outcome 1\nAdded Outcome 2',
            'target_audience': 'Updated Audience',
        })
        self.assertEqual(response.status_code, 302)

        self.course1.refresh_from_db()
        self.assertEqual(self.course1.get_prerequisites_list(), ['Updated Prereq 1', 'Updated Prereq 2'])
        self.assertEqual(self.course1.get_outcomes_list(), ['Updated Outcome 1', 'Added Outcome 2'])
        self.assertEqual(self.course1.get_target_audience_list(), ['Updated Audience'])

    def test_instructor_removes_individual_entries(self):
        """Instructor can remove individual entries via helper and API."""
        self.course1.set_prerequisites_list(['Item 1', 'Item 2', 'Item 3'])
        self.course1.save()

        # Remove by index
        self.course1.remove_prerequisite(1)
        self.course1.refresh_from_db()
        self.assertEqual(self.course1.get_prerequisites_list(), ['Item 1', 'Item 3'])

        # Remove by text
        self.course1.remove_prerequisite('Item 1')
        self.course1.refresh_from_db()
        self.assertEqual(self.course1.get_prerequisites_list(), ['Item 3'])

    def test_api_course_requirement_actions_add_edit_delete(self):
        """AJAX API allows individual add, edit, and delete operations."""
        self.client.force_login(self.instructor1)
        api_url = reverse('instructor_app:api_course_requirement_action', kwargs={'course_id': self.course1.id})

        # 1. Add outcome
        resp = self.client.post(api_url, data=json.dumps({
            'category': 'outcome',
            'action': 'add',
            'item_text': 'Master Async Django',
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.course1.refresh_from_db()
        self.assertIn('Master Async Django', self.course1.get_outcomes_list())

        # 2. Edit outcome
        resp = self.client.post(api_url, data=json.dumps({
            'category': 'outcome',
            'action': 'edit',
            'index': 0,
            'item_text': 'Master Async Django 6.1',
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.course1.refresh_from_db()
        self.assertIn('Master Async Django 6.1', self.course1.get_outcomes_list())

        # 3. Delete outcome
        resp = self.client.post(api_url, data=json.dumps({
            'category': 'outcome',
            'action': 'delete',
            'index': 0,
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.course1.refresh_from_db()
        self.assertNotIn('Master Async Django 6.1', self.course1.get_outcomes_list())

    def test_learners_see_information_on_course_details_page(self):
        """Learners see Prerequisites, What You Will Learn, and Who This Course Is For on course detail page."""
        self.course1.set_outcomes_list(['Understand Python fundamentals', 'Build web apps'])
        self.course1.set_prerequisites_list(['Basic computer skills', 'Command line basics'])
        self.course1.set_target_audience_list(['Aspiring software engineers', 'Computer science students'])
        self.course1.save()

        self.client.force_login(self.learner)
        url = reverse('learner:course_detail', kwargs={'slug': self.course1.slug})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        # What you will learn
        self.assertContains(response, 'What You Will Learn')
        self.assertContains(response, 'Understand Python fundamentals')
        self.assertContains(response, 'Build web apps')
        # Prerequisites
        self.assertContains(response, 'Prerequisites')
        self.assertContains(response, 'Basic computer skills')
        self.assertContains(response, 'Command line basics')
        # Target audience
        self.assertContains(response, 'Who This Course Is For')
        self.assertContains(response, 'Aspiring software engineers')
        self.assertContains(response, 'Computer science students')

    def test_course_with_no_prerequisites_displays_appropriate_message(self):
        """Course with no prerequisites displays the clear 'No Prior Knowledge Required' message."""
        self.course2_empty.prerequisites = ''
        self.course2_empty.save()
        self.assertFalse(self.course2_empty.has_prerequisites)

        self.client.force_login(self.learner)
        url = reverse('learner:course_detail', kwargs={'slug': self.course2_empty.slug})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No Prior Knowledge or Experience Required')

    def test_one_instructor_cannot_edit_another_instructor_course_requirements(self):
        """Instructor 2 cannot view or edit course requirements belonging to Instructor 1."""
        self.client.force_login(self.instructor2)
        url = reverse('instructor_app:course_requirements', kwargs={'course_id': self.course1.id})

        # GET blocked
        response_get = self.client.get(url)
        self.assertEqual(response_get.status_code, 404)

        # POST blocked
        response_post = self.client.post(url, {'prerequisites': 'Hacked prereq'})
        self.assertEqual(response_post.status_code, 404)

        # API blocked
        api_url = reverse('instructor_app:api_course_requirement_action', kwargs={'course_id': self.course1.id})
        response_api = self.client.post(api_url, data=json.dumps({
            'category': 'prerequisite',
            'action': 'add',
            'item_text': 'Unauthorized item',
        }), content_type='application/json')
        self.assertEqual(response_api.status_code, 403)

    def test_existing_course_creation_and_editing_still_work(self):
        """Creating a course via course_create and editing via course_edit saves requirements cleanly."""
        self.client.force_login(self.instructor1)
        create_url = reverse('instructor_app:course_create')
        response = self.client.post(create_url, {
            'title': 'New Test Course Requirements',
            'subtitle': 'A brand new course',
            'category': self.category.id,
            'description': 'Description of course',
            'difficulty': 'BEGINNER',
            'access_type': 'FREE',
            'learning_outcomes': 'Master fundamentals\nBuild full applications',
            'prerequisites': 'No prior experience required',
            'target_audience': 'Anyone interested in coding',
        })
        self.assertEqual(response.status_code, 302)

        created_course = Course.objects.filter(title='New Test Course Requirements').first()
        self.assertIsNotNone(created_course)
        self.assertEqual(created_course.get_outcomes_list(), ['Master fundamentals', 'Build full applications'])
        self.assertEqual(created_course.get_prerequisites_list(), ['No prior experience required'])
        self.assertEqual(created_course.get_target_audience_list(), ['Anyone interested in coding'])

    def test_existing_enrollment_and_payment_functionality_remains_unchanged(self):
        """Learner can enroll in course normally with requirements intact."""
        self.course1.set_prerequisites_list(['Basic Python'])
        self.course1.save()

        self.client.force_login(self.learner)
        enroll_url = reverse('learner:course_enroll', kwargs={'slug': self.course1.slug})
        response = self.client.post(enroll_url)
        self.assertEqual(response.status_code, 302)

        enrollment = Enrollment.objects.filter(learner=self.learner, course=self.course1).first()
        self.assertIsNotNone(enrollment)
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)


class CourseDifficultyAndDurationTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Users
        self.instructor1 = User.objects.create_user(
            username='instructor_dave',
            email='dave@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor1, is_verified=True)

        self.instructor2 = User.objects.create_user(
            username='instructor_sara',
            email='sara@test.com',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor2, is_verified=True)

        self.learner = User.objects.create_user(
            username='learner_tom',
            email='tom@test.com',
            password='Password123!',
            role=User.Role.LEARNER
        )

        # Category
        self.category = Category.objects.create(name='Computer Science', slug='computer-science')

        # Existing Course
        self.course_beginner = Course.objects.create(
            instructor=self.instructor1,
            category=self.category,
            title='Intro to CS',
            description='Fundamentals of computing',
            difficulty=Course.Difficulty.BEGINNER,
            estimated_duration_hours=4,
            estimated_duration_minutes=30,
            status=Course.Status.PUBLISHED
        )
        self.module1 = CourseModule.objects.create(course=self.course_beginner, title='Module 1', order=1)
        self.lesson1 = Lesson.objects.create(
            module=self.module1,
            title='Lesson 1: Welcome',
            content='Welcome to CS',
            lesson_type=Lesson.LessonType.VIDEO,
            estimated_duration_minutes=20,
            is_published=True
        )

    def test_01_instructor_creates_beginner_course(self):
        """Instructor creates a beginner course with specified duration."""
        self.client.force_login(self.instructor1)
        response = self.client.post(reverse('instructor_app:course_create'), {
            'title': 'Python for Complete Beginners',
            'category': self.category.id,
            'description': 'Zero to hero Python programming',
            'difficulty': 'BEGINNER',
            'estimated_duration_hours': 5,
            'estimated_duration_minutes': 0,
        })
        self.assertEqual(response.status_code, 302)
        course = Course.objects.filter(title='Python for Complete Beginners').first()
        self.assertIsNotNone(course)
        self.assertEqual(course.difficulty, Course.Difficulty.BEGINNER)
        self.assertEqual(course.estimated_duration_hours, 5)
        self.assertEqual(course.estimated_duration_minutes, 0)
        self.assertEqual(course.get_formatted_duration(), '5 hours')
        self.assertIn("little or no prior knowledge", course.get_difficulty_explanation())

    def test_02_instructor_creates_intermediate_course(self):
        """Instructor creates an intermediate course with hours and minutes."""
        self.client.force_login(self.instructor1)
        response = self.client.post(reverse('instructor_app:course_create'), {
            'title': 'Intermediate Django Patterns',
            'category': self.category.id,
            'description': 'Advanced architecture and clean code',
            'difficulty': 'INTERMEDIATE',
            'estimated_duration_hours': 8,
            'estimated_duration_minutes': 30,
        })
        self.assertEqual(response.status_code, 302)
        course = Course.objects.filter(title='Intermediate Django Patterns').first()
        self.assertIsNotNone(course)
        self.assertEqual(course.difficulty, Course.Difficulty.INTERMEDIATE)
        self.assertEqual(course.estimated_duration_hours, 8)
        self.assertEqual(course.estimated_duration_minutes, 30)
        self.assertEqual(course.get_formatted_duration(), '8 hours 30 minutes')
        self.assertEqual(course.get_duration_display_short(), '8h 30m')
        self.assertIn("understand the basics", course.get_difficulty_explanation())

    def test_03_instructor_creates_advanced_course(self):
        """Instructor creates an advanced course."""
        self.client.force_login(self.instructor1)
        response = self.client.post(reverse('instructor_app:course_create'), {
            'title': 'Advanced Distributed Systems',
            'category': self.category.id,
            'description': 'Consensus algorithms and high availability',
            'difficulty': 'ADVANCED',
            'estimated_duration_hours': 15,
            'estimated_duration_minutes': 45,
        })
        self.assertEqual(response.status_code, 302)
        course = Course.objects.filter(title='Advanced Distributed Systems').first()
        self.assertIsNotNone(course)
        self.assertEqual(course.difficulty, Course.Difficulty.ADVANCED)
        self.assertEqual(course.estimated_duration_hours, 15)
        self.assertEqual(course.estimated_duration_minutes, 45)
        self.assertEqual(course.get_formatted_duration(), '15 hours 45 minutes')
        self.assertIn("previous experience", course.get_difficulty_explanation())

    def test_04_duration_validation_rejects_invalid_values(self):
        """Course model validation rejects negative or out-of-range duration values."""
        from django.core.exceptions import ValidationError
        
        # Negative hours
        c_bad1 = Course(
            instructor=self.instructor1,
            title='Bad Duration 1',
            description='Test',
            difficulty=Course.Difficulty.BEGINNER,
            estimated_duration_hours=-1,
            estimated_duration_minutes=0
        )
        with self.assertRaises(ValidationError):
            c_bad1.clean()

        # Out-of-bounds minutes (>= 60)
        c_bad2 = Course(
            instructor=self.instructor1,
            title='Bad Duration 2',
            description='Test',
            difficulty=Course.Difficulty.BEGINNER,
            estimated_duration_hours=2,
            estimated_duration_minutes=75
        )
        with self.assertRaises(ValidationError):
            c_bad2.clean()

        # Zero total duration
        c_bad3 = Course(
            instructor=self.instructor1,
            title='Bad Duration 3',
            description='Test',
            difficulty=Course.Difficulty.BEGINNER,
            estimated_duration_hours=0,
            estimated_duration_minutes=0
        )
        with self.assertRaises(ValidationError):
            c_bad3.clean()

    def test_05_instructor_edits_difficulty_and_duration(self):
        """Instructor can edit difficulty level and estimated duration for their course."""
        self.client.force_login(self.instructor1)
        response = self.client.post(reverse('instructor_app:course_edit', args=[self.course_beginner.id]), {
            'title': 'Intro to CS - Revised',
            'category': self.category.id,
            'description': 'Updated content',
            'difficulty': 'ADVANCED',
            'estimated_duration_hours': 12,
            'estimated_duration_minutes': 15,
        })
        self.assertEqual(response.status_code, 302)
        self.course_beginner.refresh_from_db()
        self.assertEqual(self.course_beginner.difficulty, Course.Difficulty.ADVANCED)
        self.assertEqual(self.course_beginner.estimated_duration_hours, 12)
        self.assertEqual(self.course_beginner.estimated_duration_minutes, 15)
        self.assertEqual(self.course_beginner.get_formatted_duration(), '12 hours 15 minutes')

    def test_06_learner_sees_difficulty_and_duration_on_course_details(self):
        """Learner sees difficulty, explanation, estimated time, modules, and lessons on course details."""
        self.client.force_login(self.learner)
        response = self.client.get(reverse('learner:course_detail', args=[self.course_beginner.slug]))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Check difficulty level and explanation
        self.assertIn('Beginner', content)
        self.assertIn('Suitable for learners with little or no prior knowledge', content)

        # Check estimated duration and structure
        self.assertIn('4 hours 30 minutes', content)
        self.assertIn('1 module', content)
        self.assertIn('1 lesson', content)
        self.assertIn('20 mins video', content)

    def test_07_learner_sees_difficulty_on_course_cards(self):
        """Learner sees difficulty level badge and estimated duration on course card."""
        self.client.force_login(self.learner)
        response = self.client.get(reverse('learner:course_catalog'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('Beginner', content)
        self.assertIn('4h 30m', content)

    def test_08_difficulty_filters_return_correct_courses(self):
        """Difficulty level query filter returns only courses matching the chosen difficulty."""
        c_adv = Course.objects.create(
            instructor=self.instructor1,
            category=self.category,
            title='Advanced Kernel Development',
            description='OS architecture',
            difficulty=Course.Difficulty.ADVANCED,
            estimated_duration_hours=20,
            estimated_duration_minutes=0,
            status=Course.Status.PUBLISHED
        )

        # Filter by BEGINNER
        res_beg = self.client.get(reverse('learner:course_catalog') + '?difficulty=BEGINNER')
        self.assertEqual(res_beg.status_code, 200)
        courses_beg = list(res_beg.context['courses'])
        self.assertIn(self.course_beginner, courses_beg)
        self.assertNotIn(c_adv, courses_beg)

        # Filter by ADVANCED
        res_adv = self.client.get(reverse('learner:course_catalog') + '?difficulty=ADVANCED')
        self.assertEqual(res_adv.status_code, 200)
        courses_adv = list(res_adv.context['courses'])
        self.assertIn(c_adv, courses_adv)
        self.assertNotIn(self.course_beginner, courses_adv)

    def test_09_existing_category_filters_continue_working(self):
        """Filtering by category and difficulty together returns only matching courses."""
        cat_art = Category.objects.create(name='Art & Illustration', slug='art-illustration')
        c_art = Course.objects.create(
            instructor=self.instructor1,
            category=cat_art,
            title='Beginner Drawing',
            description='Sketching basics',
            difficulty=Course.Difficulty.BEGINNER,
            estimated_duration_hours=3,
            estimated_duration_minutes=0,
            status=Course.Status.PUBLISHED
        )

        res = self.client.get(
            reverse('learner:course_catalog') + f"?category={self.category.slug}&difficulty=BEGINNER"
        )
        self.assertEqual(res.status_code, 200)
        courses = list(res.context['courses'])
        self.assertIn(self.course_beginner, courses)
        self.assertNotIn(c_art, courses)

    def test_10_existing_courses_remain_accessible_after_migration(self):
        """Existing courses retain their difficulty and duration fields and are fully accessible."""
        self.assertEqual(self.course_beginner.difficulty, Course.Difficulty.BEGINNER)
        self.assertGreater(self.course_beginner.estimated_duration_hours, 0)
        self.assertEqual(self.course_beginner.total_published_modules(), 1)
        self.assertEqual(self.course_beginner.total_published_lessons(), 1)
        self.assertEqual(self.course_beginner.total_video_duration_minutes(), 20)

    def test_11_one_instructor_cannot_edit_another_instructors_course(self):
        """Instructors are strictly barred from editing other instructors' courses."""
        self.client.force_login(self.instructor2)
        edit_url = reverse('instructor_app:course_edit', args=[self.course_beginner.id])
        response = self.client.post(edit_url, {
            'title': 'Hacked Title',
            'difficulty': 'ADVANCED',
            'estimated_duration_hours': 99,
        })
        self.assertEqual(response.status_code, 404)
        self.course_beginner.refresh_from_db()
        self.assertEqual(self.course_beginner.title, 'Intro to CS')


class InstructorAppIntegrationAndSecurityTests(TestCase):
    """
    Comprehensive integration and security tests for Instructor Application:
    - Instructor registration, application, admin approval status
    - Instructor profile updates (headline, bio, expertise, skills, experience, links)
    - Instructor dashboard statistics (courses, published, drafts, completion rate, sales)
    - Course reviews listing and isolation
    - Verified Razorpay sales and payment reporting
    - Unauthorized access prevention across instructors
    """

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='admin_inst_test',
            email='admin_inst@test.com',
            password='testpassword123'
        )
        self.instructor1 = User.objects.create_user(
            username='teacher_alpha',
            email='teacher_alpha@test.com',
            password='testpassword123',
            role=User.Role.INSTRUCTOR
        )
        self.profile1, _ = InstructorProfile.objects.get_or_create(
            user=self.instructor1,
            defaults={'is_verified': True, 'headline': 'Senior Python Engineer'}
        )
        self.profile1.is_verified = True
        self.profile1.save()

        self.instructor2 = User.objects.create_user(
            username='teacher_beta',
            email='teacher_beta@test.com',
            password='testpassword123',
            role=User.Role.INSTRUCTOR
        )
        self.profile2, _ = InstructorProfile.objects.get_or_create(
            user=self.instructor2,
            defaults={'is_verified': True, 'headline': 'Data Science Lead'}
        )
        self.profile2.is_verified = True
        self.profile2.save()

        self.unapproved_instructor = User.objects.create_user(
            username='teacher_pending',
            email='pending@test.com',
            password='testpassword123',
            role=User.Role.INSTRUCTOR
        )
        self.app_pending = InstructorApplication.objects.create(
            user=self.unapproved_instructor,
            expertise_area='Robotics',
            experience_years=3,
            motivation='Passionate about teaching',
            sample_topic='ROS Basics',
            status=InstructorApplication.Status.PENDING
        )

        self.learner = User.objects.create_user(
            username='student_alice',
            email='student_alice@test.com',
            password='testpassword123',
            role=User.Role.LEARNER
        )

        self.course1 = Course.objects.create(
            instructor=self.instructor1,
            title='Django Advanced Mastery',
            description='Complete deep dive into enterprise Django systems.',
            difficulty=Course.Difficulty.ADVANCED,
            access_type=Course.AccessType.PAID,
            is_free=False,
            price=Decimal('999.00'),
            status=Course.Status.PUBLISHED,
            estimated_duration_hours=10
        )

        self.course2 = Course.objects.create(
            instructor=self.instructor2,
            title='Machine Learning 101',
            description='Foundations of machine learning and data pipelines.',
            difficulty=Course.Difficulty.BEGINNER,
            access_type=Course.AccessType.FREE,
            is_free=True,
            price=Decimal('0.00'),
            status=Course.Status.PUBLISHED,
            estimated_duration_hours=5
        )

        # Enrollments
        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course1,
            status=Enrollment.Status.ACTIVE,
            payment_status=Enrollment.PaymentStatus.PAID,
            progress_percentage=50.0,
            completed=False
        )

        # Verified Razorpay Payment
        self.payment = Payment.objects.create(
            learner=self.learner,
            course=self.course1,
            razorpay_order_id='order_inst_test_001',
            razorpay_payment_id='pay_inst_test_001',
            razorpay_signature='sig_valid_001',
            amount_paise=99900,
            currency='INR',
            status=Payment.Status.PAID
        )

        # Approved Review
        self.review = CourseReview.objects.create(
            learner=self.learner,
            course=self.course1,
            rating=5,
            comment='Outstanding course with top tier curriculum!',
            is_approved=True
        )

    def test_unapproved_instructor_gated_from_studio(self):
        """Pending/unapproved instructors must be redirected and barred from the studio dashboard."""
        self.client.force_login(self.unapproved_instructor)
        response = self.client.get(reverse('instructor_app:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('instructor_app:apply'), response.url)

    def test_approved_instructor_can_access_dashboard(self):
        """Approved instructors can access their studio dashboard with authentic database statistics."""
        self.client.force_login(self.instructor1)
        response = self.client.get(reverse('instructor_app:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Django Advanced Mastery')
        self.assertContains(response, 'Verified Sales')
        self.assertEqual(response.context['total_courses'], 1)
        self.assertEqual(response.context['total_paid_sales'], 1)
        self.assertEqual(response.context['total_revenue_inr'], 999.0)

    def test_instructor_profile_fields_update(self):
        """Instructors can update headline, bio, skills, teaching experience, and URLs."""
        self.client.force_login(self.instructor1)
        profile_url = reverse('learner:profile')
        post_data = {
            'first_name': 'Alpha',
            'last_name': 'Teacher',
            'email': 'teacher_alpha@test.com',
            'headline': 'Chief Software Architect',
            'instructor_bio': '15+ years building and teaching distributed web systems.',
            'areas_of_expertise': 'Python, Django, Web Architecture',
            'instructor_skills': 'Django, Docker, PostgreSQL, Redis',
            'teaching_experience': 'Adjunct faculty and mentor to over 10,000 developers worldwide.',
            'website': 'https://alphateacher.dev',
            'inst_github_url': 'https://github.com/alphateacher',
            'inst_linkedin_url': 'https://linkedin.com/in/alphateacher',
            'inst_twitter_url': 'https://twitter.com/alphateacher'
        }
        response = self.client.post(profile_url, post_data)
        self.assertEqual(response.status_code, 302)

        self.profile1.refresh_from_db()
        self.assertEqual(self.profile1.headline, 'Chief Software Architect')
        self.assertEqual(self.profile1.skills, 'Django, Docker, PostgreSQL, Redis')
        self.assertIn('Adjunct faculty', self.profile1.teaching_experience)
        self.assertEqual(self.profile1.twitter_url, 'https://twitter.com/alphateacher')

    def test_instructor_reviews_view_and_isolation(self):
        """Instructor can view approved reviews for their own courses and cannot see other instructors' reviews."""
        self.client.force_login(self.instructor1)
        response = self.client.get(reverse('instructor_app:reviews_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Outstanding course with top tier curriculum!')

        # Instructor 2 has no reviews for their course
        self.client.force_login(self.instructor2)
        response2 = self.client.get(reverse('instructor_app:reviews_list'))
        self.assertEqual(response2.status_code, 200)
        self.assertNotContains(response2, 'Outstanding course with top tier curriculum!')
        self.assertEqual(response2.context['total_reviews'], 0)

    def test_instructor_verified_sales_and_payments(self):
        """Instructor can view verified sales payments for their courses with full data isolation."""
        self.client.force_login(self.instructor1)
        response = self.client.get(reverse('instructor_app:sales_payments'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'order_inst_test_001')
        self.assertContains(response, '999.00')
        self.assertEqual(response.context['total_sales_count'], 1)
        self.assertEqual(response.context['gross_revenue'], 999.0)

        # Instructor 2 owns course2 which is free, so sales list is empty
        self.client.force_login(self.instructor2)
        response2 = self.client.get(reverse('instructor_app:sales_payments'))
        self.assertEqual(response2.status_code, 200)
        self.assertNotContains(response2, 'order_inst_test_001')
        self.assertEqual(response2.context['total_sales_count'], 0)
        self.assertEqual(response2.context['gross_revenue'], 0)




