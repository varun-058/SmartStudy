from datetime import timedelta
from django.utils import timezone
from django.db.models import Avg, Max, Min, Count, Q
from instructor_app.models import Course, Quiz, Assignment
from learner_app.models import (
    Enrollment, LessonProgress, CourseReview, QuizAttempt, AssignmentSubmission
)


class PerformanceReportService:
    """
    Centralized service for computing Instructor and Admin Course Performance Reports.
    Derives all statistics strictly from actual database models.
    """

    @classmethod
    def get_date_range_start(cls, date_range_key: str):
        """
        Translates a date range key into a starting datetime filter.
        Allowed keys: 'current_month', '3_months', '6_months', 'all'
        """
        now = timezone.now()
        if date_range_key == 'current_month':
            return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif date_range_key == '3_months':
            return now - timedelta(days=90)
        elif date_range_key == '6_months':
            return now - timedelta(days=180)
        return None  # 'all' or default

    @classmethod
    def get_instructor_courses_summary(cls, instructor_user):
        """
        Returns performance summary metrics for all courses owned by the given instructor.
        """
        courses = Course.objects.filter(instructor=instructor_user).select_related('category').prefetch_related('reviews')
        summary_list = []

        for c in courses:
            valid_enrollments = Enrollment.objects.filter(
                course=c,
                status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED]
            )
            total_enrolled = valid_enrollments.count()
            completed_count = valid_enrollments.filter(
                Q(completed=True) | Q(progress_percentage=100.0)
            ).count()
            completion_rate = round((completed_count / total_enrolled * 100), 1) if total_enrolled > 0 else 0.0

            approved_reviews = c.reviews.filter(is_approved=True)
            approved_rev_count = approved_reviews.count()
            avg_rating = approved_reviews.aggregate(avg=Avg('rating'))['avg']
            avg_rating = round(float(avg_rating), 1) if avg_rating is not None else 0.0

            summary_list.append({
                'course': c,
                'id': c.id,
                'slug': c.slug,
                'title': c.title,
                'status': c.status,
                'status_display': c.get_status_display(),
                'total_enrolled': total_enrolled,
                'completed_count': completed_count,
                'completion_rate': completion_rate,
                'approved_reviews_count': approved_rev_count,
                'average_rating': avg_rating,
            })

        return summary_list

    @classmethod
    def get_course_performance_report(cls, course: Course, date_range: str = 'all'):
        """
        Computes the complete Course Performance Report across Enrollments, Progress,
        Quizzes, Assignments, and Course Reviews.
        """
        start_date = cls.get_date_range_start(date_range)
        now = timezone.now()

        # 1. Base Enrollments Query
        all_valid_enrollments = Enrollment.objects.filter(
            course=course,
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED]
        )
        total_enrolled_all_time = all_valid_enrollments.count()

        # Apply date range filter to enrollment queries if requested
        filtered_enrollments = all_valid_enrollments
        if start_date:
            filtered_enrollments = filtered_enrollments.filter(enrolled_at__gte=start_date)

        total_enrollments = filtered_enrollments.count()
        paid_enrollments = filtered_enrollments.filter(
            payment_status=Enrollment.PaymentStatus.PAID
        ).count()
        free_enrollments = filtered_enrollments.filter(
            payment_status=Enrollment.PaymentStatus.FREE
        ).count()
        # Edge case: Free courses where payment_status wasn't explicitly set to FREE
        if course.access_type == Course.AccessType.FREE or course.price == 0:
            free_enrollments = total_enrollments - paid_enrollments

        # Current calendar month enrollments
        current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        current_month_enrollments = all_valid_enrollments.filter(enrolled_at__gte=current_month_start).count()

        # Monthly enrollment history (past 6 months)
        monthly_trend = []
        for i in range(5, -1, -1):
            m_date = now - timedelta(days=i * 30)
            m_start = m_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # approximate end of month: next month day 1
            if m_start.month == 12:
                m_end = m_start.replace(year=m_start.year + 1, month=1)
            else:
                m_end = m_start.replace(month=m_start.month + 1)

            m_enrollments = all_valid_enrollments.filter(enrolled_at__gte=m_start, enrolled_at__lt=m_end)
            m_count = m_enrollments.count()
            m_paid = m_enrollments.filter(payment_status=Enrollment.PaymentStatus.PAID).count()
            m_free = m_count - m_paid

            monthly_trend.append({
                'month_label': m_start.strftime('%b %Y'),
                'short_label': m_start.strftime('%b'),
                'count': m_count,
                'paid': m_paid,
                'free': m_free,
            })

        # 2. Course Progress Metrics
        not_started_count = all_valid_enrollments.filter(
            progress_percentage=0.0,
            last_accessed_lesson__isnull=True
        ).count()
        completed_count = all_valid_enrollments.filter(
            Q(completed=True) | Q(progress_percentage=100.0)
        ).count()
        started_count = total_enrolled_all_time - not_started_count
        in_progress_count = max(0, started_count - completed_count)

        avg_completion = all_valid_enrollments.aggregate(avg=Avg('progress_percentage'))['avg']
        avg_completion_percentage = round(float(avg_completion), 1) if avg_completion is not None else 0.0
        overall_completion_rate = round((completed_count / total_enrolled_all_time * 100), 1) if total_enrolled_all_time > 0 else 0.0

        # Lesson completion rankings
        lessons = course.modules.prefetch_related('lessons').all()
        flat_lessons = []
        for mod in lessons:
            for les in mod.lessons.filter(is_published=True):
                flat_lessons.append(les)

        ranked_lessons = []
        for les in flat_lessons:
            comp_count = LessonProgress.objects.filter(lesson=les, is_completed=True).count()
            comp_rate = round((comp_count / total_enrolled_all_time * 100), 1) if total_enrolled_all_time > 0 else 0.0
            ranked_lessons.append({
                'id': les.id,
                'title': les.title,
                'module_title': les.module.title,
                'completion_count': comp_count,
                'completion_rate': comp_rate,
            })

        ranked_lessons.sort(key=lambda x: x['completion_count'], reverse=True)
        highest_completion_lessons = ranked_lessons[:5] if ranked_lessons else []
        lowest_completion_lessons = list(reversed(ranked_lessons[-5:])) if ranked_lessons else []

        # 3. Quiz Performance
        quizzes = Quiz.objects.filter(course=course)
        has_quizzes = quizzes.exists()
        quiz_report = {
            'has_quizzes': has_quizzes,
            'total_quizzes': quizzes.count(),
            'total_attempts': 0,
            'avg_score': 0.0,
            'highest_score': 0.0,
            'lowest_score': 0.0,
            'unique_learners': 0,
            'breakdown': [],
        }

        if has_quizzes:
            attempts = QuizAttempt.objects.filter(quiz__course=course)
            if start_date:
                attempts = attempts.filter(started_at__gte=start_date)

            total_attempts = attempts.count()
            if total_attempts > 0:
                agg = attempts.aggregate(
                    avg=Avg('percentage'),
                    max=Max('percentage'),
                    min=Min('percentage')
                )
                quiz_report['total_attempts'] = total_attempts
                quiz_report['avg_score'] = round(float(agg['avg']), 1) if agg['avg'] is not None else 0.0
                quiz_report['highest_score'] = round(float(agg['max']), 1) if agg['max'] is not None else 0.0
                quiz_report['lowest_score'] = round(float(agg['min']), 1) if agg['min'] is not None else 0.0
                quiz_report['unique_learners'] = attempts.values('learner').distinct().count()

            for q in quizzes:
                q_attempts = attempts.filter(quiz=q)
                q_count = q_attempts.count()
                q_avg = q_attempts.aggregate(avg=Avg('percentage'))['avg']
                q_passed = q_attempts.filter(passed=True).count()
                quiz_report['breakdown'].append({
                    'id': q.id,
                    'title': q.title,
                    'attempts_count': q_count,
                    'avg_score': round(float(q_avg), 1) if q_avg is not None else 0.0,
                    'passed_count': q_passed,
                    'pass_rate': round(q_passed / q_count * 100, 1) if q_count > 0 else 0.0,
                })

        # 4. Assignment Performance
        assignments = Assignment.objects.filter(course=course)
        has_assignments = assignments.exists()
        assignment_report = {
            'has_assignments': has_assignments,
            'total_assignments': assignments.count(),
            'total_submissions': 0,
            'reviewed_submissions': 0,
            'pending_submissions': 0,
            'avg_marks': 0.0,
            'breakdown': [],
        }

        if has_assignments:
            submissions = AssignmentSubmission.objects.filter(assignment__course=course)
            if start_date:
                submissions = submissions.filter(submitted_at__gte=start_date)

            total_sub = submissions.count()
            reviewed_sub = submissions.filter(status='Reviewed').count()
            pending_sub = submissions.filter(status='Submitted').count()

            avg_m = submissions.filter(status='Reviewed').aggregate(avg=Avg('marks_obtained'))['avg']

            assignment_report['total_submissions'] = total_sub
            assignment_report['reviewed_submissions'] = reviewed_sub
            assignment_report['pending_submissions'] = pending_sub
            assignment_report['avg_marks'] = round(float(avg_m), 1) if avg_m is not None else 0.0

            for a in assignments:
                a_subs = submissions.filter(assignment=a)
                a_count = a_subs.count()
                a_rev = a_subs.filter(status='Reviewed').count()
                a_pend = a_subs.filter(status='Submitted').count()
                a_avg = a_subs.filter(status='Reviewed').aggregate(avg=Avg('marks_obtained'))['avg']
                assignment_report['breakdown'].append({
                    'id': a.id,
                    'title': a.title,
                    'total_marks': a.total_marks,
                    'submissions_count': a_count,
                    'reviewed_count': a_rev,
                    'pending_count': a_pend,
                    'avg_marks': round(float(a_avg), 1) if a_avg is not None else 0.0,
                })

        # 5. Course Ratings & Reviews (Approved only)
        approved_reviews = CourseReview.objects.filter(course=course, is_approved=True)
        if start_date:
            approved_reviews = approved_reviews.filter(created_at__gte=start_date)

        total_reviews = approved_reviews.count()
        avg_r = approved_reviews.aggregate(avg=Avg('rating'))['avg']
        avg_rating = round(float(avg_r), 1) if avg_r is not None else 0.0

        # Distribution from 1 to 5 stars
        rating_dist = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
        dist_pct = {5: 0.0, 4: 0.0, 3: 0.0, 2: 0.0, 1: 0.0}
        for star in range(1, 6):
            c_star = approved_reviews.filter(rating=star).count()
            rating_dist[star] = c_star
            dist_pct[star] = round(c_star / total_reviews * 100, 1) if total_reviews > 0 else 0.0

        recent_reviews = approved_reviews.select_related('learner')[:10]

        review_report = {
            'has_reviews': total_reviews > 0,
            'total_approved_reviews': total_reviews,
            'average_rating': avg_rating,
            'distribution': rating_dist,
            'distribution_percentages': dist_pct,
            'recent_reviews': recent_reviews,
        }

        # 6. Chart Payloads (for Chart.js and CSS Bars)
        chart_data = {
            'enrollment_labels': [m['short_label'] for m in monthly_trend],
            'enrollment_counts': [m['count'] for m in monthly_trend],
            'progress_labels': ['Not Started', 'In Progress', 'Completed'],
            'progress_counts': [not_started_count, in_progress_count, completed_count],
            'rating_labels': ['5 Stars', '4 Stars', '3 Stars', '2 Stars', '1 Star'],
            'rating_counts': [rating_dist[5], rating_dist[4], rating_dist[3], rating_dist[2], rating_dist[1]],
        }

        return {
            'course': course,
            'date_range': date_range,
            'overview': {
                'title': course.title,
                'slug': course.slug,
                'status': course.status,
                'status_display': course.get_status_display(),
                'category_name': course.category.name if course.category else 'General',
                'price': course.price,
                'access_type': course.access_type,
                'total_enrolled': total_enrolled_all_time,
                'completed_learners': completed_count,
                'overall_completion_rate': overall_completion_rate,
                'completion_percentage': overall_completion_rate,
                'average_rating': avg_rating,
                'approved_reviews_count': total_reviews,
            },
            'enrollment_report': {
                'total_enrollments': total_enrollments,
                'free_enrollments': free_enrollments,
                'paid_enrollments': paid_enrollments,
                'current_month_enrollments': current_month_enrollments,
                'monthly_trend': monthly_trend,
            },
            'progress_report': {
                'total_enrolled': total_enrolled_all_time,
                'not_started_count': not_started_count,
                'started_count': started_count,
                'in_progress_count': in_progress_count,
                'completed_count': completed_count,
                'avg_completion_percentage': avg_completion_percentage,
                'overall_completion_rate': overall_completion_rate,
                'highest_completion_lessons': highest_completion_lessons,
                'lowest_completion_lessons': lowest_completion_lessons,
            },
            'quiz_report': quiz_report,
            'assignment_report': assignment_report,
            'review_report': review_report,
            'charts': chart_data,
        }
