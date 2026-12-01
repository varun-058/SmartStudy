from django.db.models import Avg, Count, Q, Sum
from instructor_app.models import Course, Exercise, CourseModule, Lesson
from learner_app.models import ExerciseAttempt, LearnByTryingAttempt, LessonProgress, Enrollment


class PerformanceAnalyticsService:
    """
    Analytics service tracking learner performance, repeated mistakes,
    topic mastery, and surfacing bottleneck diagnostics for instructors.
    """

    @classmethod
    def get_learner_performance_summary(cls, learner, course=None) -> dict:
        attempts_qs = ExerciseAttempt.objects.filter(learner=learner)
        if course:
            attempts_qs = attempts_qs.filter(exercise__course=course)

        total_attempts = attempts_qs.count()
        correct_attempts = attempts_qs.filter(is_correct=True).count()
        accuracy_rate = round((correct_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0
        avg_hints = attempts_qs.aggregate(Avg('hints_viewed'))['hints_viewed__avg'] or 0.0

        # Repeated mistakes: exercises where learner failed >= 2 times
        repeated_mistakes_qs = (
            attempts_qs.filter(is_correct=False)
            .values('exercise_id', 'exercise__title', 'exercise__activity_type')
            .annotate(fail_count=Count('id'))
            .filter(fail_count__gte=2)
            .order_by('-fail_count')
        )
        repeated_mistakes = list(repeated_mistakes_qs[:5])

        # Learn by Trying tracking
        lbt_qs = LearnByTryingAttempt.objects.filter(learner=learner)
        if course:
            lbt_qs = lbt_qs.filter(lesson__module__course=course)
        total_lbt = lbt_qs.count()
        improved_lbt = lbt_qs.filter(understanding_improved=True).count()
        lbt_improvement_rate = round((improved_lbt / total_lbt) * 100, 1) if total_lbt > 0 else 0.0

        # Performance by activity type
        activity_stats = (
            attempts_qs.values('exercise__activity_type')
            .annotate(
                total=Count('id'),
                passed=Count('id', filter=Q(is_correct=True)),
                avg_score=Avg('score')
            )
        )
        by_activity = {}
        for s in activity_stats:
            a_type = s['exercise__activity_type']
            tot = s['total']
            pas = s['passed']
            by_activity[a_type] = {
                'total_attempts': tot,
                'accuracy_pct': round((pas / tot) * 100, 1) if tot > 0 else 0.0,
                'avg_score': round(s['avg_score'] or 0.0, 1)
            }

        return {
            'total_attempts': total_attempts,
            'correct_attempts': correct_attempts,
            'accuracy_rate': accuracy_rate,
            'avg_hints_used': round(avg_hints, 1),
            'repeated_mistakes': repeated_mistakes,
            'learn_by_trying': {
                'total_attempted': total_lbt,
                'improved_count': improved_lbt,
                'improvement_rate': lbt_improvement_rate
            },
            'by_activity_type': by_activity
        }

    @classmethod
    def get_instructor_course_analytics(cls, course: Course) -> dict:
        """
        Calculates diagnostic analytics for instructors to identify bottleneck
        exercises, frequently misunderstood concepts, and explanation trends.
        """
        all_exercises = Exercise.objects.filter(course=course)
        total_exercises = all_exercises.count()

        # Bottleneck exercises: highest failure count and highest hint usage
        bottlenecks_qs = (
            ExerciseAttempt.objects.filter(exercise__course=course)
            .values('exercise_id', 'exercise__title', 'exercise__activity_type', 'exercise__difficulty')
            .annotate(
                attempts_count=Count('id'),
                fail_count=Count('id', filter=Q(is_correct=False)),
                avg_hints=Avg('hints_viewed'),
                avg_score=Avg('score')
            )
            .filter(attempts_count__gte=1)
            .order_by('-fail_count', '-avg_hints')
        )
        bottlenecks = []
        for b in bottlenecks_qs[:8]:
            tot = b['attempts_count']
            fails = b['fail_count']
            fail_rate = round((fails / tot) * 100, 1) if tot > 0 else 0.0
            bottlenecks.append({
                'exercise_id': b['exercise_id'],
                'title': b['exercise__title'],
                'activity_type': b['exercise__activity_type'],
                'difficulty': b['exercise__difficulty'],
                'total_attempts': tot,
                'fail_count': fails,
                'fail_rate_pct': fail_rate,
                'avg_hints': round(b['avg_hints'] or 0.0, 1),
                'avg_score': round(b['avg_score'] or 0.0, 1)
            })

        # Learn by Trying impact across students in this course
        lbt_course_qs = LearnByTryingAttempt.objects.filter(lesson__module__course=course)
        total_lbt = lbt_course_qs.count()
        improved_lbt = lbt_course_qs.filter(understanding_improved=True).count()
        lbt_impact_pct = round((improved_lbt / total_lbt) * 100, 1) if total_lbt > 0 else 0.0

        # Frequently misunderstood modules
        module_stats = []
        for module in course.modules.prefetch_related('exercises').all():
            m_attempts = ExerciseAttempt.objects.filter(exercise__module=module)
            m_tot = m_attempts.count()
            m_fails = m_attempts.filter(is_correct=False).count()
            fail_rate = round((m_fails / m_tot) * 100, 1) if m_tot > 0 else 0.0
            module_stats.append({
                'module_id': module.id,
                'title': module.title,
                'total_attempts': m_tot,
                'fail_rate_pct': fail_rate,
                'is_bottleneck': fail_rate >= 40.0 and m_tot >= 3
            })

        return {
            'course_id': course.id,
            'course_title': course.title,
            'total_exercises': total_exercises,
            'bottleneck_exercises': bottlenecks,
            'module_diagnostics': module_stats,
            'learn_by_trying_improvement_rate': lbt_impact_pct,
            'total_learn_by_trying_attempts': total_lbt
        }
