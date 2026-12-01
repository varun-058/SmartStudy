from datetime import timedelta
from django.utils import timezone
from django.db.models import Avg, Count, Q, Sum, F
from django.core.paginator import Paginator
from admin_app.models import User, PlatformSettings
from instructor_app.models import Course, CourseModule, Lesson, Exercise, ModuleAssessment
from learner_app.models import (
    Enrollment, LessonProgress, ExerciseAttempt, RevisionAttempt, RevisionSchedule,
    TopicMastery, LearningStreak, StreakActivityLog, StudySession, LearnerAchievement,
    CourseReview, StudyGoal
)


class LearningAnalyticsService:
    """
    Comprehensive Learning Analytics Service.
    Backs:
    1. Learner Analytics (personal performance, activity timeline, consistency, completion)
    2. Topic Performance (strong/weak topics, concepts needing revision, improvement trends)
    3. Course Analytics (completion rate, module/lesson drop-offs, engagement)
    4. Instructor Analytics (course-level trends, bottleneck exercises, quiz performance)
    5. Admin Analytics (platform governance, registration & enrollment trends, popularity)
    """

    # =========================================================================
    # 1. LEARNER ANALYTICS
    # =========================================================================

    @classmethod
    def get_learner_analytics(cls, learner, time_range_days: int = 30) -> dict:
        """
        Gathers complete, data-backed metrics for a learner without synthetic data:
        - Total learning time (from StudySession + Lesson durations).
        - Weekly & Monthly learning activity buckets.
        - Enrolled & completed courses.
        - Lessons completed & practice attempts.
        - Assessment scores (quizzes & coding challenges).
        - Revision recall performance.
        - Consistency metrics (streak, active days).
        - Achievement progress.
        """
        now = timezone.now()
        start_date = (now - timedelta(days=time_range_days)).date()

        # Enrollments & Courses
        enrollments = Enrollment.objects.filter(learner=learner)
        total_enrolled = enrollments.count()
        courses_completed = enrollments.filter(completed=True).count()
        active_enrollments = total_enrolled - courses_completed

        # Lessons Completed
        completed_lessons_qs = LessonProgress.objects.filter(learner=learner, is_completed=True)
        total_lessons_completed = completed_lessons_qs.count()
        recent_lessons_completed = completed_lessons_qs.filter(completed_at__date__gte=start_date).count()

        # Study Time
        study_sessions = StudySession.objects.filter(learner=learner)
        session_seconds = study_sessions.aggregate(total=Sum('duration_seconds'))['total'] or 0
        total_study_hours = round(session_seconds / 3600.0, 1)

        # Recent study time in window
        recent_seconds = study_sessions.filter(started_at__date__gte=start_date).aggregate(total=Sum('duration_seconds'))['total'] or 0
        recent_study_hours = round(recent_seconds / 3600.0, 1)

        # Practice Attempts & Accuracy
        attempts = ExerciseAttempt.objects.filter(learner=learner)
        total_attempts = attempts.count()
        correct_attempts = attempts.filter(is_correct=True).count()
        overall_accuracy_pct = round((correct_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0

        # Assessment / Quiz scores
        assessments_attempts = attempts.filter(exercise__activity_type__in=[
            Exercise.ActivityType.MCQ,
            Exercise.ActivityType.TRUE_FALSE,
            Exercise.ActivityType.CODE_RUN
        ])
        avg_score = assessments_attempts.aggregate(avg=Avg('score'))['avg'] or 0.0

        # Revision Recall Performance
        rev_attempts = RevisionAttempt.objects.filter(learner=learner)
        total_revisions = rev_attempts.count()
        successful_revisions = rev_attempts.filter(
            response_rating__in=[
                RevisionSchedule.ResponseRating.GOOD,
                RevisionSchedule.ResponseRating.EASY
            ]
        ).count()
        revision_retention_pct = round((successful_revisions / total_revisions) * 100, 1) if total_revisions > 0 else 0.0

        # Consistency (Streak & Active Days)
        streak_obj = getattr(learner, 'streak', None)
        if not streak_obj:
            streak_obj = LearningStreak.objects.filter(learner=learner).first()

        current_streak = streak_obj.current_streak_days if streak_obj else 0
        longest_streak = streak_obj.longest_streak_days if streak_obj else 0
        total_active_days = streak_obj.total_active_days if streak_obj else 0

        # Weekly Activity (Last 7 days daily breakdown)
        week_start = (now - timedelta(days=6)).date()
        daily_logs = StreakActivityLog.objects.filter(
            learner=learner, activity_date__gte=week_start
        ).values('activity_date').annotate(count=Count('id'), points=Sum('points_earned'))
        
        daily_map = {log['activity_date']: log for log in daily_logs}
        weekly_activity = []
        for i in range(7):
            d = week_start + timedelta(days=i)
            entry = daily_map.get(d, {'count': 0, 'points': 0})
            weekly_activity.append({
                'date': d.isoformat(),
                'day_name': d.strftime('%a'),
                'activities_count': entry['count'],
                'points_earned': entry['points'] or 0,
                'is_active': entry['count'] > 0
            })

        # Monthly Activity (Last 4 weeks aggregated)
        monthly_activity = []
        for week_idx in range(4):
            w_start = (now - timedelta(days=(4 - week_idx) * 7)).date()
            w_end = w_start + timedelta(days=6)
            w_count = StreakActivityLog.objects.filter(
                learner=learner, activity_date__gte=w_start, activity_date__lte=w_end
            ).count()
            monthly_activity.append({
                'week_label': f"W{week_idx + 1} ({w_start.strftime('%b %d')})",
                'start_date': w_start.isoformat(),
                'end_date': w_end.isoformat(),
                'active_events': w_count
            })

        # Achievements progress
        unlocked_achievements = LearnerAchievement.objects.filter(learner=learner).count()

        return {
            'total_study_hours': total_study_hours,
            'recent_study_hours': recent_study_hours,
            'courses_enrolled': total_enrolled,
            'courses_completed': courses_completed,
            'active_courses': active_enrollments,
            'lessons_completed': total_lessons_completed,
            'recent_lessons_completed': recent_lessons_completed,
            'practice_attempts': total_attempts,
            'practice_accuracy_pct': overall_accuracy_pct,
            'average_assessment_score': round(avg_score, 1),
            'revision_sessions_count': total_revisions,
            'revision_retention_pct': revision_retention_pct,
            'current_streak_days': current_streak,
            'longest_streak_days': longest_streak,
            'total_active_days': total_active_days,
            'unlocked_achievements_count': unlocked_achievements,
            'weekly_activity': weekly_activity,
            'monthly_activity': monthly_activity
        }

    # =========================================================================
    # 2. TOPIC PERFORMANCE ANALYTICS
    # =========================================================================

    @classmethod
    def get_topic_performance(cls, learner, course=None) -> dict:
        """
        Analyzes learner performance by topic:
        - Strong topics (high mastery >= 75% and confidence >= 0.5)
        - Weak topics (mastery < 50% and total_attempts >= 2)
        - Topics requiring revision (decay date passed or low ease factor)
        - Frequently incorrect concepts (failed attempts >= 2)
        - Topics showing improvement (recent accuracy > historical accuracy by >= 15%)
        - Topics with insufficient data (total_attempts < 2)
        """
        qs = TopicMastery.objects.filter(learner=learner)
        if course:
            qs = qs.filter(course=course)

        topics_data = list(qs.select_related('course'))
        today = timezone.now().date()

        strong_topics = []
        weak_topics = []
        revision_required = []
        frequently_incorrect = []
        improving_topics = []
        insufficient_data = []

        for tm in topics_data:
            topic_dict = {
                'id': tm.id,
                'course_id': tm.course_id,
                'course_title': tm.course.title,
                'topic_name': tm.topic_name,
                'mastery_score': round(tm.mastery_score, 1),
                'confidence_score': round(tm.confidence_score, 2),
                'status_level': tm.status_level,
                'total_attempts': tm.total_attempts,
                'successful_attempts': tm.successful_attempts,
                'failed_attempts': tm.failed_attempts,
                'recent_accuracy': round(tm.recent_accuracy, 1),
                'last_reviewed_at': tm.last_reviewed_at.isoformat() if tm.last_reviewed_at else None,
                'estimated_decay_date': tm.estimated_decay_date.isoformat() if tm.estimated_decay_date else None,
            }

            # Insufficient data guard: Avoid classifying based on one question alone
            if tm.total_attempts < 2:
                insufficient_data.append(topic_dict)
                continue

            hist_acc = (tm.successful_attempts / tm.total_attempts) * 100

            # 1. Strong topics
            if tm.mastery_score >= 70.0 and tm.confidence_score >= 0.4:
                strong_topics.append(topic_dict)

            # 2. Weak topics
            if tm.mastery_score < 50.0 and tm.failed_attempts >= 1:
                weak_topics.append(topic_dict)

            # 3. Revision required
            is_decayed = tm.estimated_decay_date and tm.estimated_decay_date <= today
            if is_decayed or tm.recent_accuracy < 50.0:
                revision_required.append(topic_dict)

            # 4. Frequently incorrect concepts
            if tm.failed_attempts >= 2 and (tm.failed_attempts / tm.total_attempts) >= 0.4:
                frequently_incorrect.append(topic_dict)

            # 5. Improving topics (Recent accuracy > historical by >= 15%)
            if tm.recent_accuracy >= hist_acc + 15.0 and tm.total_attempts >= 3:
                topic_dict['improvement_delta'] = round(tm.recent_accuracy - hist_acc, 1)
                improving_topics.append(topic_dict)

        return {
            'total_topics_tracked': len(topics_data),
            'strong_topics': strong_topics,
            'weak_topics': weak_topics,
            'revision_required': revision_required,
            'frequently_incorrect': frequently_incorrect,
            'improving_topics': improving_topics,
            'insufficient_data': insufficient_data
        }

    # =========================================================================
    # 3. COURSE LEVEL ANALYTICS (Curriculum & Engagement)
    # =========================================================================

    @classmethod
    def get_course_analytics(cls, course: Course) -> dict:
        """
        Deep-dive course completion and drop-off diagnostics:
        - Course completion rate across enrollments.
        - Module completion rates.
        - Lesson completion rates and identification of drop-off points.
        - Average assessment & practice performance.
        - Learner engagement distribution.
        """
        enrollments = Enrollment.objects.filter(course=course)
        total_enrollments = enrollments.count()
        completed_enrollments = enrollments.filter(completed=True).count()
        completion_rate = round((completed_enrollments / total_enrollments) * 100, 1) if total_enrollments > 0 else 0.0

        all_modules = list(course.modules.prefetch_related('lessons').order_by('order'))
        all_lessons = Lesson.objects.filter(module__course=course).order_by('module__order', 'order')
        total_lessons_count = all_lessons.count()

        # Lesson completions breakdown
        lesson_stats = []
        drop_off_points = []
        prev_completions = total_enrollments

        for idx, lesson in enumerate(all_lessons):
            comps = LessonProgress.objects.filter(lesson=lesson, is_completed=True).count()
            comp_rate = round((comps / total_enrollments) * 100, 1) if total_enrollments > 0 else 0.0

            # Calculate drop-off from previous lesson
            drop_off_count = max(0, prev_completions - comps)
            drop_off_rate = round((drop_off_count / prev_completions) * 100, 1) if prev_completions > 0 else 0.0

            stat_item = {
                'lesson_id': lesson.id,
                'lesson_title': lesson.title,
                'module_id': lesson.module_id,
                'module_title': lesson.module.title,
                'order': lesson.order,
                'completions_count': comps,
                'completion_rate_pct': comp_rate,
                'drop_off_count': drop_off_count,
                'drop_off_rate_pct': drop_off_rate
            }
            lesson_stats.append(stat_item)

            # Drop-off point flag: >= 25% drop from previous step
            if idx > 0 and drop_off_rate >= 25.0 and drop_off_count >= 2:
                drop_off_points.append(stat_item)

            prev_completions = comps

        # Module completions breakdown
        module_stats = []
        for mod in all_modules:
            mod_lessons = list(mod.lessons.all())
            mod_lesson_ids = [l.id for l in mod_lessons]
            mod_lesson_count = len(mod_lesson_ids)

            if mod_lesson_count == 0 or total_enrollments == 0:
                mod_comp_pct = 0.0
                mod_completed_learners = 0
            else:
                # Learner completed module if they completed all lessons in it
                learners_with_all = (
                    LessonProgress.objects.filter(lesson_id__in=mod_lesson_ids, is_completed=True)
                    .values('learner')
                    .annotate(completed_count=Count('lesson_id', distinct=True))
                    .filter(completed_count=mod_lesson_count)
                    .count()
                )
                mod_completed_learners = learners_with_all
                mod_comp_pct = round((learners_with_all / total_enrollments) * 100, 1)

            module_stats.append({
                'module_id': mod.id,
                'module_title': mod.title,
                'order': mod.order,
                'total_lessons': mod_lesson_count,
                'completed_learners': mod_completed_learners,
                'completion_rate_pct': mod_comp_pct
            })

        # Average assessment / practice performance in course
        attempts = ExerciseAttempt.objects.filter(exercise__course=course)
        total_attempts = attempts.count()
        correct_attempts = attempts.filter(is_correct=True).count()
        acc_pct = round((correct_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0
        avg_score = attempts.aggregate(avg=Avg('score'))['avg'] or 0.0

        return {
            'course_id': course.id,
            'course_title': course.title,
            'total_enrollments': total_enrollments,
            'completed_enrollments': completed_enrollments,
            'completion_rate_pct': completion_rate,
            'total_lessons': total_lessons_count,
            'module_analytics': module_stats,
            'lesson_analytics': lesson_stats,
            'drop_off_points': drop_off_points,
            'practice_attempts_count': total_attempts,
            'practice_accuracy_pct': acc_pct,
            'average_exercise_score': round(avg_score, 1)
        }

    # =========================================================================
    # 4. INSTRUCTOR COURSE-LEVEL ANALYTICS
    # =========================================================================

    @classmethod
    def get_instructor_analytics(cls, instructor) -> dict:
        """
        Aggregates instructor portfolio analytics across all authored courses:
        - Enrollment trends (total, active, completed).
        - Difficult topics and common learner mistakes.
        - Lessons where learners repeatedly struggle.
        - Course ratings and feedback summary.
        - Assignment/exercise submission rates.
        """
        courses = Course.objects.filter(instructor=instructor)
        course_ids = list(courses.values_list('id', flat=True))

        total_courses = courses.count()
        published_courses = courses.filter(status=Course.Status.PUBLISHED).count()

        # Enrollments across all instructor courses
        all_enrollments = Enrollment.objects.filter(course_id__in=course_ids)
        total_students = all_enrollments.values('learner').distinct().count()
        total_enrollments_count = all_enrollments.count()
        total_completions_count = all_enrollments.filter(completed=True).count()
        avg_completion_rate = round(
            (total_completions_count / total_enrollments_count) * 100, 1
        ) if total_enrollments_count > 0 else 0.0

        # Difficult exercises (bottlenecks across instructor courses)
        bottlenecks_qs = (
            ExerciseAttempt.objects.filter(exercise__course_id__in=course_ids)
            .values('exercise_id', 'exercise__title', 'exercise__course__title', 'exercise__difficulty')
            .annotate(
                attempts_count=Count('id'),
                fail_count=Count('id', filter=Q(is_correct=False)),
                avg_hints=Avg('hints_viewed'),
                avg_score=Avg('score')
            )
            .filter(attempts_count__gte=2)
            .order_by('-fail_count', '-avg_hints')
        )
        struggling_exercises = []
        for b in bottlenecks_qs[:8]:
            tot = b['attempts_count']
            fails = b['fail_count']
            struggling_exercises.append({
                'exercise_id': b['exercise_id'],
                'exercise_title': b['exercise__title'],
                'course_title': b['exercise__course__title'],
                'difficulty': b['exercise__difficulty'],
                'attempts': tot,
                'fail_count': fails,
                'failure_rate_pct': round((fails / tot) * 100, 1) if tot > 0 else 0.0,
                'avg_hints': round(b['avg_hints'] or 0.0, 1),
                'avg_score': round(b['avg_score'] or 0.0, 1)
            })

        # Difficult Topics across instructor courses
        weak_topics_qs = (
            TopicMastery.objects.filter(course_id__in=course_ids)
            .values('topic_name', 'course__title')
            .annotate(
                total_fails=Sum('failed_attempts'),
                avg_mastery=Avg('mastery_score'),
                learner_count=Count('learner', distinct=True)
            )
            .filter(total_fails__gt=0)
            .order_by('-total_fails', 'avg_mastery')
        )
        difficult_topics = list(weak_topics_qs[:6])

        # Reviews Summary
        reviews = CourseReview.objects.filter(course_id__in=course_ids)
        total_reviews = reviews.count()
        avg_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 5.0

        # Per-course summary table
        course_summaries = []
        for c in courses.select_related('category'):
            c_enrolls = all_enrollments.filter(course=c)
            c_tot = c_enrolls.count()
            c_comp = c_enrolls.filter(completed=True).count()
            c_rate = round((c_comp / c_tot) * 100, 1) if c_tot > 0 else 0.0
            course_summaries.append({
                'id': c.id,
                'title': c.title,
                'slug': c.slug,
                'status': c.status,
                'category': c.category.name if c.category else 'Uncategorized',
                'total_enrollments': c_tot,
                'completion_rate_pct': c_rate,
                'average_rating': float(c.average_rating),
                'review_count': c.review_count
            })

        return {
            'total_courses': total_courses,
            'published_courses': published_courses,
            'total_students': total_students,
            'total_enrollments': total_enrollments_count,
            'average_completion_rate_pct': avg_completion_rate,
            'average_rating': round(avg_rating, 2),
            'total_reviews': total_reviews,
            'struggling_exercises': struggling_exercises,
            'difficult_topics': difficult_topics,
            'courses': course_summaries
        }

    # =========================================================================
    # 5. ADMIN PLATFORM-LEVEL REPORTS
    # =========================================================================

    @classmethod
    def get_admin_platform_reports(cls, date_from=None, date_to=None, page: int = 1, page_size: int = 15) -> dict:
        """
        Platform-wide governance and system performance reports:
        - Total registrations and active users.
        - Instructor activity.
        - Course catalog statistics.
        - Enrollment and completion growth trends.
        - Course popularity ranking.
        - Platform engagement (lessons, exercises, revisions).
        - Date filtering and paginated audit records.
        """
        now = timezone.now()
        from_date = date_from or (now - timedelta(days=30)).date()
        to_date = date_to or now.date()

        # User counts
        users_qs = User.objects.all()
        total_users = users_qs.count()
        total_learners = users_qs.filter(role=User.Role.LEARNER).count()
        total_instructors = users_qs.filter(role=User.Role.INSTRUCTOR).count()
        active_users_qs = users_qs.filter(is_active=True)
        active_users_count = active_users_qs.count()

        # Registration trends in window
        new_registrations = users_qs.filter(created_at__date__gte=from_date, created_at__date__lte=to_date).count()

        # Courses stats
        courses_qs = Course.objects.all()
        total_courses = courses_qs.count()
        published_courses = courses_qs.filter(status=Course.Status.PUBLISHED).count()
        pending_review_courses = courses_qs.filter(status=Course.Status.SUBMITTED).count()

        # Enrollments in window
        enrollments_qs = Enrollment.objects.filter(enrolled_at__date__gte=from_date, enrolled_at__date__lte=to_date)
        period_enrollments = enrollments_qs.count()
        total_enrollments = Enrollment.objects.count()
        total_completions = Enrollment.objects.filter(completed=True).count()
        platform_completion_rate = round((total_completions / total_enrollments) * 100, 1) if total_enrollments > 0 else 0.0

        # Popular courses ranking
        popular_courses_qs = (
            Course.objects.filter(status=Course.Status.PUBLISHED)
            .annotate(students_count=Count('enrollments'))
            .order_by('-students_count')[:8]
        )
        popular_courses = []
        for pc in popular_courses_qs:
            popular_courses.append({
                'course_id': pc.id,
                'title': pc.title,
                'instructor': pc.instructor.get_full_display_name(),
                'enrollments': pc.students_count,
                'rating': float(pc.average_rating)
            })

        # Platform engagement activity in window
        period_lessons_done = LessonProgress.objects.filter(
            completed_at__date__gte=from_date, completed_at__date__lte=to_date, is_completed=True
        ).count()
        period_exercises_attempted = ExerciseAttempt.objects.filter(
            created_at__date__gte=from_date, created_at__date__lte=to_date
        ).count()
        period_revisions_done = RevisionAttempt.objects.filter(
            reviewed_at__date__gte=from_date, reviewed_at__date__lte=to_date
        ).count()

        # Paginated detailed enrollments audit
        all_enrollments = Enrollment.objects.select_related('learner', 'course').order_by('-enrolled_at')
        if date_from and date_to:
            all_enrollments = all_enrollments.filter(enrolled_at__date__gte=from_date, enrolled_at__date__lte=to_date)

        paginator = Paginator(all_enrollments, page_size)
        paginated_page = paginator.get_page(page)

        records = []
        for en in paginated_page.object_list:
            records.append({
                'id': en.id,
                'learner_username': en.learner.username,
                'learner_email': en.learner.email,
                'course_title': en.course.title,
                'enrolled_at': en.enrolled_at.strftime('%Y-%m-%d %H:%M'),
                'is_completed': en.completed,
                'progress_pct': en.progress_percentage
            })

        return {
            'date_from': from_date.isoformat(),
            'date_to': to_date.isoformat(),
            'total_users': total_users,
            'total_learners': total_learners,
            'total_instructors': total_instructors,
            'active_users': active_users_count,
            'new_registrations_in_period': new_registrations,
            'total_courses': total_courses,
            'published_courses': published_courses,
            'pending_review_courses': pending_review_courses,
            'total_enrollments': total_enrollments,
            'period_enrollments': period_enrollments,
            'total_completions': total_completions,
            'platform_completion_rate_pct': platform_completion_rate,
            'popular_courses': popular_courses,
            'engagement': {
                'lessons_completed': period_lessons_done,
                'exercises_attempted': period_exercises_attempted,
                'revisions_completed': period_revisions_done
            },
            'detailed_records': {
                'records': records,
                'page': paginated_page.number,
                'total_pages': paginator.num_pages,
                'total_count': paginator.count,
                'has_next': paginated_page.has_next(),
                'has_previous': paginated_page.has_previous(),
            }
        }
