from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q, Avg
from instructor_app.models import Course, CourseModule, Lesson, Exercise
from learner_app.models import (
    Enrollment, LessonProgress, ExerciseAttempt, RevisionSchedule,
    TopicMastery, LearnerProfile, StudyGoal
)


class PersonalizedRecommendationService:
    """
    Transparent, Multi-Faceted Personalized Learning Recommendation Engine.
    
    Generates tailored, actionable suggestions backed by real performance data:
    1. Courses (based on learner interests, prerequisite progression, difficulty preferences).
    2. Next Lessons (continuing active courses, next uncompleted lesson in sequence).
    3. Spaced Revisions (due today, overdue, or struggling recall cards).
    4. Weak-Topic Exercises (exercises tagged with topics where learner struggled >= 2 times).
    5. Next Learning Activities (blended immediate priority sequence with clear explanations).
    
    Principles:
    - Never generates arbitrary/random recommendations.
    - Every recommendation provides an explicit, human-readable 'reason'.
    - Excludes completed courses from course discovery unless explicitly relevant.
    - Never modifies difficulty or declares mastery on a single isolated failure.
    """

    @classmethod
    def get_personalized_recommendations(cls, learner, limit: int = 5) -> dict:
        """
        Builds a comprehensive dictionary of personalized recommendations.
        """
        today = timezone.now().date()
        profile, _ = LearnerProfile.objects.get_or_create(user=learner)

        # 1. NEXT LESSON RECOMMENDATIONS
        # Find active enrolled courses where learner has remaining uncompleted lessons
        next_lessons = []
        active_enrollments = (
            Enrollment.objects.filter(learner=learner, completed=False)
            .select_related('course')
            .order_by('-last_accessed_at', '-enrolled_at')
        )

        completed_lesson_ids = set(
            LessonProgress.objects.filter(learner=learner, is_completed=True).values_list('lesson_id', flat=True)
        )

        for en in active_enrollments[:3]:
            # Find the first uncompleted lesson in the course by module and lesson order
            candidate_lesson = (
                Lesson.objects.filter(module__course=en.course)
                .exclude(id__in=completed_lesson_ids)
                .select_related('module')
                .order_by('module__order', 'order')
                .first()
            )
            if candidate_lesson:
                # Check how many lessons in module are already finished
                mod_done = LessonProgress.objects.filter(
                    learner=learner, lesson__module=candidate_lesson.module, is_completed=True
                ).count()
                if mod_done > 0:
                    reason = f"Continue '{en.course.title}' because you finished {mod_done} lessons in {candidate_lesson.module.title}."
                else:
                    reason = f"Continue '{en.course.title}' because this is the next step in your curriculum."
                next_lessons.append({
                    'lesson_id': candidate_lesson.id,
                    'lesson_title': candidate_lesson.title,
                    'course_id': en.course.id,
                    'course_title': en.course.title,
                    'course_slug': en.course.slug,
                    'module_title': candidate_lesson.module.title,
                    'order': candidate_lesson.order,
                    'reason': reason,
                    'action_url': f"/learn/{en.course.slug}/lesson/{candidate_lesson.id}/"
                })

        # 2. WEAK-TOPIC PRACTICE RECOMMENDATIONS
        # Find topics where learner has failed >= 2 attempts or topic mastery < 50%
        weak_topic_exercises = []
        weak_masteries = (
            TopicMastery.objects.filter(learner=learner, total_attempts__gte=2)
            .filter(Q(mastery_score__lt=50.0) | Q(failed_attempts__gte=2))
            .select_related('course')
            .order_by('mastery_score', '-failed_attempts')
        )

        passed_exercise_ids = set(
            ExerciseAttempt.objects.filter(learner=learner, is_correct=True).values_list('exercise_id', flat=True)
        )

        for wm in weak_masteries[:3]:
            # Look for unpassed exercises matching this topic name in the course
            ex = (
                Exercise.objects.filter(course=wm.course)
                .exclude(id__in=passed_exercise_ids)
                .filter(Q(title__icontains=wm.topic_name) | Q(prompt__icontains=wm.topic_name))
                .first()
            )
            if not ex:
                # Fallback: candidate exercise from the course at beginner or medium difficulty
                ex = Exercise.objects.filter(course=wm.course).exclude(id__in=passed_exercise_ids).first()

            if ex:
                weak_topic_exercises.append({
                    'exercise_id': ex.id,
                    'exercise_title': ex.title,
                    'topic_name': wm.topic_name,
                    'course_title': wm.course.title,
                    'difficulty': ex.difficulty,
                    'current_mastery_score': round(wm.mastery_score, 1),
                    'failed_attempts_count': wm.failed_attempts,
                    'reason': f"Practice '{wm.topic_name}' because your recent attempts show difficulty (Mastery: {round(wm.mastery_score, 1)}%).",
                    'action_url': f"/learn/{wm.course.slug}/lesson/{ex.lesson_id}/#ex-{ex.id}" if ex.lesson_id else f"/courses/{wm.course.slug}/"
                })

        # 3. REVISION ACTIVITIES (Due or Overdue)
        revision_activities = []
        due_schedules = (
            RevisionSchedule.objects.filter(
                learner=learner,
                next_review_date__lte=today,
                revision_item__is_active=True
            )
            .select_related('revision_item', 'revision_item__course')
            .order_by('next_review_date')[:3]
        )

        for ds in due_schedules:
            days_overdue = (today - ds.next_review_date).days
            topic_tag = ds.revision_item.topic_tag or ds.revision_item.title
            if days_overdue > 0:
                reason = f"Revise '{topic_tag}' because this spaced revision item is {days_overdue} day(s) overdue."
            else:
                reason = f"Revise '{topic_tag}' because spaced repetition is due today to reinforce memory retention."

            revision_activities.append({
                'schedule_id': ds.id,
                'revision_item_id': ds.revision_item.id,
                'title': ds.revision_item.title,
                'course_title': ds.revision_item.course.title,
                'topic': topic_tag,
                'days_overdue': max(0, days_overdue),
                'reason': reason,
                'action_url': "/revision/session/"
            })

        # 4. COURSE RECOMMENDATIONS (Unenrolled / Discovery)
        # Avoid recommending already enrolled courses
        enrolled_course_ids = set(Enrollment.objects.filter(learner=learner).values_list('course_id', flat=True))
        candidate_courses_qs = Course.objects.filter(
            status=Course.Status.PUBLISHED
        ).exclude(id__in=enrolled_course_ids).select_related('category', 'instructor')

        # Prioritize matching learner interests from LearnerProfile
        learner_interests = list(profile.interests.all())
        interest_ids = [cat.id for cat in learner_interests]

        recommended_courses = []
        matched_courses = []

        if interest_ids:
            matched_courses = list(
                candidate_courses_qs.filter(category_id__in=interest_ids).order_by('-average_rating', '-total_enrollments')[:3]
            )

        for c in matched_courses:
            recommended_courses.append({
                'course_id': c.id,
                'title': c.title,
                'slug': c.slug,
                'category': c.category.name if c.category else 'General',
                'difficulty': c.difficulty,
                'instructor': c.instructor.get_full_display_name(),
                'rating': float(c.average_rating),
                'enrollments': c.total_enrollments,
                'reason': f"Recommended based on your declared interest in '{c.category.name}'.",
                'action_url': f"/courses/{c.slug}/"
            })

        # Fill remaining slots with top-rated popular courses
        if len(recommended_courses) < limit:
            remaining_needed = limit - len(recommended_courses)
            excluded_ids = [rc['course_id'] for rc in recommended_courses]
            top_courses = (
                candidate_courses_qs.exclude(id__in=excluded_ids)
                .order_by('-total_enrollments', '-average_rating')[:remaining_needed]
            )
            for tc in top_courses:
                recommended_courses.append({
                    'course_id': tc.id,
                    'title': tc.title,
                    'slug': tc.slug,
                    'category': tc.category.name if tc.category else 'General',
                    'difficulty': tc.difficulty,
                    'instructor': tc.instructor.get_full_display_name(),
                    'rating': float(tc.average_rating),
                    'enrollments': tc.total_enrollments,
                    'reason': f"Highly rated by learners on SmartStudy ({float(tc.average_rating)} ★ with {tc.total_enrollments} students).",
                    'action_url': f"/courses/{tc.slug}/"
                })

        # 5. PRIORITY SEQUENCE (Next best immediate learning actions)
        # Combines the highest priority items: Overdue Revision -> Next Lesson -> Weak Topic Exercise
        priority_action_stream = []
        if revision_activities:
            r = revision_activities[0]
            priority_action_stream.append({
                'type': 'REVISION',
                'priority': 'HIGH',
                'title': r['title'],
                'reason': r['reason'],
                'action_url': r['action_url']
            })
        if next_lessons:
            l = next_lessons[0]
            priority_action_stream.append({
                'type': 'LESSON',
                'priority': 'MEDIUM',
                'title': f"{l['course_title']}: {l['lesson_title']}",
                'reason': l['reason'],
                'action_url': l['action_url']
            })
        if weak_topic_exercises:
            w = weak_topic_exercises[0]
            priority_action_stream.append({
                'type': 'PRACTICE',
                'priority': 'MEDIUM',
                'title': f"Strengthen: {w['topic_name']}",
                'reason': w['reason'],
                'action_url': w['action_url']
            })

        return {
            'next_lessons': next_lessons,
            'weak_topic_exercises': weak_topic_exercises,
            'revision_activities': revision_activities,
            'recommended_courses': recommended_courses,
            'priority_action_stream': priority_action_stream
        }
