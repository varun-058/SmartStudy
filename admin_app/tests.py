from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import ValidationError
from admin_app.models import User, Category, Subcategory, AuditLog
from instructor_app.models import Course, InstructorProfile, InstructorApplication
from learner_app.models import Enrollment, Payment, CourseReview


class CourseCategoriesAndSubcategoriesTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Admin user
        self.admin_user = User.objects.create_superuser(
            username='admin_boss',
            email='admin@smartstudy.test',
            password='Password123!',
            role=User.Role.ADMIN
        )
        # Instructor user
        self.instructor_user = User.objects.create_user(
            username='instructor_jane',
            email='jane@smartstudy.test',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(
            user=self.instructor_user,
            areas_of_expertise='Web Development, Machine Learning',
            is_verified=True
        )
        # Learner user
        self.learner_user = User.objects.create_user(
            username='learner_bob',
            email='bob@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER
        )

        # Base Category & Subcategories
        self.cat_programming = Category.objects.create(
            name='Programming & Development',
            description='Software engineering courses',
            icon_name='code'
        )
        self.sub_python = Subcategory.objects.create(
            category=self.cat_programming,
            name='Python',
            description='Python 3 backend development'
        )
        self.sub_django = Subcategory.objects.create(
            category=self.cat_programming,
            name='Django',
            description='Web framework for perfectionists'
        )

        # Second Category
        self.cat_design = Category.objects.create(
            name='Design & Creative',
            description='UI/UX and Graphic Design',
            icon_name='palette'
        )
        self.sub_figma = Subcategory.objects.create(
            category=self.cat_design,
            name='Figma UI/UX',
            description='Wireframing and UI prototyping'
        )

    def test_01_category_creation_with_slug_auto_generation(self):
        """Category creates slug automatically from name."""
        cat = Category.objects.create(name='Data Science & AI', icon_name='brain')
        self.assertEqual(cat.slug, 'data-science-ai')
        self.assertTrue(cat.is_active)
        self.assertEqual(str(cat), 'Data Science & AI')

    def test_02_subcategory_creation_and_unique_constraint(self):
        """Subcategory creates slug, links to Category, and enforces uniqueness under category."""
        sub = Subcategory.objects.create(
            category=self.cat_programming,
            name='FastAPI',
            description='Modern, fast web APIs'
        )
        self.assertEqual(sub.slug, 'fastapi')
        self.assertEqual(str(sub), 'Programming & Development → FastAPI')

        # Duplicate name under same category should violate unique_together
        with self.assertRaises(Exception):
            Subcategory.objects.create(
                category=self.cat_programming,
                name='FastAPI'
            )

    def test_03_category_safe_deletion_blocked_when_courses_exist(self):
        """Category cannot be deleted if courses are assigned to it."""
        course = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_programming,
            title='Python Fundamentals',
            description='Learn Python from scratch',
            status=Course.Status.PUBLISHED
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_app:category_delete', args=[self.cat_programming.id]))
        self.assertRedirects(response, reverse('admin_app:categories'))

        # Category and Course should still exist
        self.assertTrue(Category.objects.filter(id=self.cat_programming.id).exists())
        self.assertTrue(Course.objects.filter(id=course.id).exists())

    def test_04_category_safe_deletion_blocked_when_subcategories_exist(self):
        """Category cannot be deleted if subcategories exist under it."""
        # cat_design has sub_figma but 0 courses
        self.assertEqual(self.cat_design.courses.count(), 0)
        self.assertEqual(self.cat_design.subcategories.count(), 1)

        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_app:category_delete', args=[self.cat_design.id]))
        self.assertRedirects(response, reverse('admin_app:categories'))

        # Still exists
        self.assertTrue(Category.objects.filter(id=self.cat_design.id).exists())

    def test_05_category_deletion_allowed_when_empty(self):
        """Empty category with no courses and no subcategories can be safely deleted."""
        empty_cat = Category.objects.create(name='Empty Niche', icon_name='globe')
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_app:category_delete', args=[empty_cat.id]))
        self.assertRedirects(response, reverse('admin_app:categories'))

        self.assertFalse(Category.objects.filter(id=empty_cat.id).exists())
        # AuditLog entry should be recorded
        self.assertTrue(AuditLog.objects.filter(target_repr__icontains='Empty Niche').exists())

    def test_06_subcategory_safe_deletion_blocked_when_courses_exist(self):
        """Subcategory cannot be deleted if courses are assigned to it."""
        course = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_programming,
            subcategory=self.sub_python,
            title='Advanced Python',
            description='Deep dive into Python internals'
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_app:subcategory_delete', args=[self.sub_python.id]))
        self.assertRedirects(response, reverse('admin_app:categories'))

        self.assertTrue(Subcategory.objects.filter(id=self.sub_python.id).exists())

    def test_07_subcategory_deletion_allowed_when_empty(self):
        """Empty subcategory with no courses can be safely deleted."""
        # sub_django has 0 courses
        self.assertEqual(self.sub_django.courses.count(), 0)
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_app:subcategory_delete', args=[self.sub_django.id]))
        self.assertRedirects(response, reverse('admin_app:categories'))

        self.assertFalse(Subcategory.objects.filter(id=self.sub_django.id).exists())

    def test_08_category_and_subcategory_active_status_toggling(self):
        """Admin can toggle is_active status of categories and subcategories."""
        self.client.force_login(self.admin_user)

        # Toggle Category
        self.assertTrue(self.cat_programming.is_active)
        self.client.post(reverse('admin_app:category_toggle_active', args=[self.cat_programming.id]))
        self.cat_programming.refresh_from_db()
        self.assertFalse(self.cat_programming.is_active)

        # Toggle Subcategory
        self.assertTrue(self.sub_python.is_active)
        self.client.post(reverse('admin_app:subcategory_toggle_active', args=[self.sub_python.id]))
        self.sub_python.refresh_from_db()
        self.assertFalse(self.sub_python.is_active)

    def test_09_instructor_assigns_valid_category_and_subcategory(self):
        """Instructor can create and edit a course with a valid matching category and subcategory."""
        self.client.force_login(self.instructor_user)

        response = self.client.post(reverse('instructor_app:course_create'), {
            'title': 'Master Django REST Framework',
            'subtitle': 'Build robust Web APIs',
            'category': self.cat_programming.id,
            'subcategory': self.sub_django.id,
            'description': 'Comprehensive DRF training course.',
            'difficulty': 'INTERMEDIATE',
            'language': 'English',
            'access_type': 'FREE',
            'estimated_hours': 4.5,
            'price': 0.0,
            'learning_outcomes': 'Master serializers\nBuild viewsets',
            'prerequisites': 'Basic Python and Django',
        })
        self.assertEqual(response.status_code, 302)
        course = Course.objects.filter(title='Master Django REST Framework').first()
        self.assertIsNotNone(course)
        self.assertEqual(course.category, self.cat_programming)
        self.assertEqual(course.subcategory, self.sub_django)

    def test_10_mismatched_category_and_subcategory_rejected(self):
        """Model validation and view reject assigning a subcategory that does not belong to the category."""
        # Model level validation
        course = Course(
            instructor=self.instructor_user,
            title='Invalid Pair Course',
            description='Test invalid category pairing',
            category=self.cat_programming,
            subcategory=self.sub_figma # Figma belongs to Design, not Programming!
        )
        with self.assertRaises(ValidationError):
            course.clean()

        # View level rejection
        self.client.force_login(self.instructor_user)
        response = self.client.post(reverse('instructor_app:course_create'), {
            'title': 'Invalid Pair Web',
            'category': self.cat_programming.id,
            'subcategory': self.sub_figma.id,
            'description': 'Mismatched category test',
        })
        # Should re-render form with error message (status 200, not redirect 302)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Course.objects.filter(title='Invalid Pair Web').exists())

    def test_11_learner_catalog_filters_by_category(self):
        """Learners can filter published courses by category slug."""
        c1 = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_programming,
            subcategory=self.sub_python,
            title='Python 101',
            description='Intro to Python',
            status=Course.Status.PUBLISHED
        )
        c2 = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_design,
            subcategory=self.sub_figma,
            title='UI/UX with Figma',
            description='Design systems in Figma',
            status=Course.Status.PUBLISHED
        )

        response = self.client.get(reverse('learner:course_catalog') + f"?category={self.cat_programming.slug}")
        self.assertEqual(response.status_code, 200)
        courses_in_view = list(response.context['courses'])
        self.assertIn(c1, courses_in_view)
        self.assertNotIn(c2, courses_in_view)

    def test_12_learner_catalog_filters_by_subcategory(self):
        """Learners can filter published courses by subcategory slug."""
        c_py = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_programming,
            subcategory=self.sub_python,
            title='Data Analysis with Python',
            description='Pandas and NumPy',
            status=Course.Status.PUBLISHED
        )
        c_dj = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_programming,
            subcategory=self.sub_django,
            title='Django Web Apps',
            description='Full stack web development',
            status=Course.Status.PUBLISHED
        )

        response = self.client.get(
            reverse('learner:course_catalog') + f"?category={self.cat_programming.slug}&subcategory={self.sub_django.slug}"
        )
        self.assertEqual(response.status_code, 200)
        courses_in_view = list(response.context['courses'])
        self.assertIn(c_dj, courses_in_view)
        self.assertNotIn(c_py, courses_in_view)

    def test_13_inactive_categories_and_subcategories_hidden_from_learner_catalog(self):
        """Courses belonging to inactive categories or subcategories are hidden from marketplace catalog."""
        c_hidden = Course.objects.create(
            instructor=self.instructor_user,
            category=self.cat_design,
            subcategory=self.sub_figma,
            title='Hidden Design Course',
            description='Design fundamentals',
            status=Course.Status.PUBLISHED
        )
        # Deactivate design category
        self.cat_design.is_active = False
        self.cat_design.save()

        response = self.client.get(reverse('learner:course_catalog'))
        self.assertEqual(response.status_code, 200)
        courses_in_view = list(response.context['courses'])
        self.assertNotIn(c_hidden, courses_in_view)
        self.assertNotIn(self.cat_design, response.context['categories'])


class AdminAppIntegrationAndSecurityTests(TestCase):
    """
    Comprehensive integration and security tests for Admin Application:
    - Admin authentication and access control gating (learners/instructors barred)
    - Admin dashboard authentic statistics (users, courses, revenue)
    - User management and account activation/deactivation
    - Instructor application review and approval workflow
    - Payment and transaction management and filtering
    - Course reviews moderation (approve / hide)
    """

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='super_admin_test',
            email='admin@smartstudy.test',
            password='Password123!',
            role=User.Role.ADMIN
        )
        self.instructor = User.objects.create_user(
            username='instructor_admin_test',
            email='instructor@smartstudy.test',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        self.learner = User.objects.create_user(
            username='learner_admin_test',
            email='learner@smartstudy.test',
            password='Password123!',
            role=User.Role.LEARNER
        )

        self.course = Course.objects.create(
            instructor=self.instructor,
            title='Admin Tested Course',
            description='Course for testing admin features.',
            difficulty=Course.Difficulty.BEGINNER,
            price=Decimal('499.00'),
            is_free=False,
            status=Course.Status.PUBLISHED,
            estimated_duration_hours=4
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course,
            status=Enrollment.Status.ACTIVE,
            payment_status=Enrollment.PaymentStatus.PAID,
            progress_percentage=25.0
        )

        self.payment = Payment.objects.create(
            learner=self.learner,
            course=self.course,
            razorpay_order_id='order_adm_001',
            razorpay_payment_id='pay_adm_001',
            razorpay_signature='sig_adm_001',
            amount_paise=49900,
            currency='INR',
            status=Payment.Status.PAID
        )

        self.review = CourseReview.objects.create(
            learner=self.learner,
            course=self.course,
            rating=5,
            comment='Superb course and learning experience!',
            is_approved=True
        )

        self.app_pending = InstructorApplication.objects.create(
            user=self.learner,
            expertise_area='Mobile Development',
            experience_years=2,
            motivation='Desire to teach Flutter',
            sample_topic='Flutter Widgets',
            status=InstructorApplication.Status.PENDING
        )

    def test_learner_and_instructor_barred_from_admin_dashboard(self):
        """Learners and instructors must be barred (redirected) from the admin portal."""
        self.client.force_login(self.learner)
        resp1 = self.client.get(reverse('admin_app:dashboard'))
        self.assertEqual(resp1.status_code, 302)

        self.client.force_login(self.instructor)
        resp2 = self.client.get(reverse('admin_app:dashboard'))
        self.assertEqual(resp2.status_code, 302)

    def test_admin_dashboard_authentic_metrics(self):
        """Authorized admins can access dashboard with accurate database metrics."""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin_app:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Verified Revenue')
        self.assertEqual(response.context['total_users'], 3)
        self.assertEqual(response.context['total_learners'], 1)
        self.assertEqual(response.context['total_instructors'], 1)
        self.assertEqual(response.context['published_courses'], 1)
        self.assertEqual(response.context['total_verified_revenue_inr'], 499.0)

    def test_admin_user_management_and_toggle(self):
        """Admin can view user list and toggle account activation."""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin_app:user_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'learner_admin_test')

        toggle_url = reverse('admin_app:toggle_user_active', args=[self.learner.id])
        post_resp = self.client.post(toggle_url)
        self.assertEqual(post_resp.status_code, 302)
        self.learner.refresh_from_db()
        self.assertFalse(self.learner.is_active)

    def test_admin_instructor_application_review(self):
        """Admin can approve an instructor application, changing status and role."""
        self.client.force_login(self.admin_user)
        review_url = reverse('admin_app:review_instructor', args=[self.app_pending.id])
        post_resp = self.client.post(review_url, {
            'action': 'approve',
            'reviewer_notes': 'Verified credentials and background.'
        })
        self.assertEqual(post_resp.status_code, 302)
        self.app_pending.refresh_from_db()
        self.assertEqual(self.app_pending.status, InstructorApplication.Status.APPROVED)
        self.learner.refresh_from_db()
        self.assertEqual(self.learner.role, User.Role.INSTRUCTOR)

    def test_admin_payments_list_and_filtering(self):
        """Admin can view transactions and filter by payment status."""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin_app:payment_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'order_adm_001')
        self.assertContains(response, '499.00')

        # Filter by PAID
        response_filtered = self.client.get(reverse('admin_app:payment_list') + '?status=PAID')
        self.assertEqual(response_filtered.status_code, 200)
        self.assertContains(response_filtered, 'order_adm_001')

        # Filter by FAILED (should be empty)
        response_failed = self.client.get(reverse('admin_app:payment_list') + '?status=FAILED')
        self.assertEqual(response_failed.status_code, 200)
        self.assertNotContains(response_failed, 'order_adm_001')

    def test_admin_review_moderation_toggle(self):
        """Admin can view reviews and toggle approved status to hide/show from public."""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin_app:review_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Superb course and learning experience!')

        # Toggle to hide
        toggle_url = reverse('admin_app:review_toggle_approval', args=[self.review.id])
        post_resp = self.client.post(toggle_url)
        self.assertEqual(post_resp.status_code, 302)
        self.review.refresh_from_db()
        self.assertFalse(self.review.is_approved)


class AdminUnifiedRolesAndSuperpowersTests(TestCase):
    """
    Test suite verifying that an administrator possesses all capabilities
    of Admin, Instructor, and Learner.
    """
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            username='admin_super',
            email='super@smartstudy.test',
            password='Password123!',
            role=User.Role.ADMIN
        )
        self.instructor = User.objects.create_user(
            username='instructor_peer',
            email='peer@smartstudy.test',
            password='Password123!',
            role=User.Role.INSTRUCTOR
        )
        InstructorProfile.objects.create(user=self.instructor, is_verified=True)
        self.cat = Category.objects.create(name='Computer Science')
        self.course_peer = Course.objects.create(
            instructor=self.instructor,
            title='Peer Systems',
            slug='peer-systems',
            category=self.cat,
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.FREE
        )

    def test_admin_has_all_three_role_flags_and_profiles(self):
        """Admin has is_admin_user, is_instructor_user, and is_learner_user true, and auto-provisioned profiles."""
        self.assertTrue(self.admin.is_admin_user())
        self.assertTrue(self.admin.is_instructor_user())
        self.assertTrue(self.admin.is_learner_user())
        self.assertTrue(hasattr(self.admin, 'learner_profile'))
        self.assertTrue(hasattr(self.admin, 'instructor_profile'))
        self.assertTrue(self.admin.instructor_profile.is_verified)
        self.assertTrue(hasattr(self.admin, 'streak'))

    def test_admin_can_access_admin_portal(self):
        """Admin accesses admin dashboard successfully."""
        self.client.force_login(self.admin)
        # Admin portal
        res = self.client.get(reverse('admin_app:dashboard'))
        self.assertEqual(res.status_code, 200)

        # Admin home does not display learner-only dashboard widgets
        home_res = self.client.get(reverse('learner:home'))
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, 'Administrator Workspace')
        self.assertNotContains(home_res, "Today's learning plan")
        self.assertNotContains(home_res, "You haven't enrolled yet")
        self.assertNotContains(home_res, 'Daily Goals')
        self.assertNotContains(home_res, 'Weekly goal')

    def test_admin_can_access_instructor_studio_and_manage_any_course(self):
        """Admin has full access to instructor studio and can edit other instructors' courses."""
        self.client.force_login(self.admin)
        res = self.client.get(reverse('instructor_app:dashboard'))
        self.assertEqual(res.status_code, 200)

        # Admin can access course_edit and course_curriculum for peer course
        edit_res = self.client.get(reverse('instructor_app:course_edit', args=[self.course_peer.id]))
        self.assertEqual(edit_res.status_code, 200)

        curr_res = self.client.get(reverse('instructor_app:course_curriculum', args=[self.course_peer.id]))
        self.assertEqual(curr_res.status_code, 200)

    def test_admin_can_access_all_learner_features(self):
        """Admin can access learner profile, quizzes, assignments, notes, goals, rewards, etc."""
        self.client.force_login(self.admin)

        # Profile & settings
        res_prof = self.client.get(reverse('learner:profile'))
        self.assertEqual(res_prof.status_code, 200)

        # Portfolio
        res_port = self.client.get(reverse('learner:portfolio', args=[self.admin.username]))
        self.assertEqual(res_port.status_code, 200)

        # Quizzes
        res_quiz = self.client.get(reverse('learner:learner_quiz_list'))
        self.assertEqual(res_quiz.status_code, 200)

        # Assignments
        res_assign = self.client.get(reverse('learner:learner_assignment_list'))
        self.assertEqual(res_assign.status_code, 200)

        # Notes
        res_notes = self.client.get(reverse('learner:my_notes'))
        self.assertEqual(res_notes.status_code, 200)

        # Goals & Rewards
        res_goals = self.client.get(reverse('learner:goals'))
        self.assertEqual(res_goals.status_code, 200)

        res_rewards = self.client.get(reverse('learner:rewards'))
        self.assertEqual(res_rewards.status_code, 200)

        # Perks & Achievements
        res_perks = self.client.get(reverse('learner:perks'))
        self.assertEqual(res_perks.status_code, 200)

        res_ach = self.client.get(reverse('learner:achievements'))
        self.assertEqual(res_ach.status_code, 200)

        # Flashcards & Planner
        res_fc = self.client.get(reverse('learner:flashcards'))
        self.assertEqual(res_fc.status_code, 200)

        res_plan = self.client.get(reverse('learner:planner'))
        self.assertEqual(res_plan.status_code, 200)

    def test_admin_only_views_courses_and_cannot_enroll(self):
        """Admin can view any course content without enrolling, and enroll/checkout actions do not enroll admin."""
        from instructor_app.models import CourseModule, Lesson
        mod = CourseModule.objects.create(course=self.course_peer, title='Intro Module', order=1)
        les = Lesson.objects.create(module=mod, title='Intro Lesson', order=1, is_published=True)

        self.client.force_login(self.admin)

        # Course detail shows Administrator View Mode instead of Enroll / Buy buttons
        detail_resp = self.client.get(reverse('learner:course_detail', args=[self.course_peer.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Administrator View Mode')
        self.assertContains(detail_resp, 'View Course Player')
        self.assertNotContains(detail_resp, 'Enroll for free')
        self.assertNotContains(detail_resp, 'Buy Course')

        # Posting to enroll_course redirects to learning_player and creates NO Enrollment
        enroll_resp = self.client.post(reverse('learner:course_enroll', args=[self.course_peer.slug]))
        self.assertEqual(enroll_resp.status_code, 302)
        self.assertFalse(Enrollment.objects.filter(learner=self.admin, course=self.course_peer).exists())

        # Admin can view the lesson directly in learning_player without an Enrollment
        player_resp = self.client.get(reverse('learner:learning_player', args=[self.course_peer.slug, les.id]))
        self.assertEqual(player_resp.status_code, 200)

        # Paid course checkout & payment order creation blocked for admin
        paid_course = Course.objects.create(
            instructor=self.instructor,
            title='Paid Systems',
            slug='paid-systems',
            category=self.cat,
            status=Course.Status.PUBLISHED,
            access_type=Course.AccessType.PAID,
            price=Decimal('999.00')
        )
        checkout_resp = self.client.get(reverse('learner:checkout', args=[paid_course.slug]))
        self.assertEqual(checkout_resp.status_code, 302)

        order_resp = self.client.post(
            reverse('learner:api_payment_create_order'),
            data={'course_slug': paid_course.slug},
            content_type='application/json'
        )
        self.assertEqual(order_resp.status_code, 403)

    def test_instructor_only_views_own_course_and_cannot_enroll(self):
        """Instructor can view their own published course directly without enrolling or purchasing."""
        from instructor_app.models import CourseModule, Lesson
        mod = CourseModule.objects.create(course=self.course_peer, title='Peer Module', order=1)
        les = Lesson.objects.create(module=mod, title='Peer Lesson', order=1, is_published=True)

        self.client.force_login(self.instructor)

        detail_resp = self.client.get(reverse('learner:course_detail', args=[self.course_peer.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Instructor View Mode')
        self.assertContains(detail_resp, 'View Course Player')
        self.assertNotContains(detail_resp, 'Enroll for free')
        self.assertNotContains(detail_resp, 'Buy Course')

        enroll_resp = self.client.post(reverse('learner:course_enroll', args=[self.course_peer.slug]))
        self.assertEqual(enroll_resp.status_code, 302)
        self.assertFalse(Enrollment.objects.filter(learner=self.instructor, course=self.course_peer).exists())

        player_resp = self.client.get(reverse('learner:learning_player', args=[self.course_peer.slug, les.id]))
        self.assertEqual(player_resp.status_code, 200)



