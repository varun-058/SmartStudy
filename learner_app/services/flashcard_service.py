import logging
from datetime import timedelta
from django.db.models import Q
from django.utils import timezone
from learner_app.models import (
    Flashcard, FlashcardProgress, FlashcardReview,
    Enrollment, StudyTask, DailyStudyGoal, LearningStreak, StreakActivityLog
)
from instructor_app.models import Course, Lesson

logger = logging.getLogger(__name__)


class FlashcardService:
    """
    Core business logic for Flashcards and Spaced Revision.
    Coordinates personal and instructor-authored flashcards, active recall rating
    scheduling, progress tracking, and integration with the Study Planner.
    """

    @staticmethod
    def get_accessible_flashcards(user, course_id=None, lesson_id=None, topic=None):
        """
        Returns flashcards visible to this user:
        1. All personal flashcards created by this user.
        2. Instructor flashcards for courses in which this user is enrolled or is the instructor.
        3. All flashcards if user is a platform admin.
        """
        if not user or not user.is_authenticated:
            return Flashcard.objects.none()

        if user.is_admin_user():
            qs = Flashcard.objects.all()
        else:
            enrolled_course_ids = Enrollment.objects.filter(
                learner=user
            ).values_list('course_id', flat=True)
            authored_course_ids = Course.objects.filter(
                instructor=user
            ).values_list('id', flat=True)

            active_course_ids = set(list(enrolled_course_ids) + list(authored_course_ids))

            qs = Flashcard.objects.filter(
                Q(created_by=user) |
                Q(course_id__in=active_course_ids)
            )

        if course_id:
            qs = qs.filter(course_id=course_id)
        if lesson_id:
            qs = qs.filter(lesson_id=lesson_id)
        if topic:
            qs = qs.filter(topic__icontains=topic.strip())

        return qs.select_related('course', 'module', 'lesson', 'created_by').distinct()

    @staticmethod
    def ensure_progress_records(user, flashcards):
        """
        Ensures each accessible flashcard has a corresponding FlashcardProgress record
        for this learner, initialized as immediately due.
        """
        if not user or not user.is_authenticated:
            return []

        card_ids = [c.id for c in flashcards]
        existing_progress_map = {
            p.flashcard_id: p
            for p in FlashcardProgress.objects.filter(learner=user, flashcard_id__in=card_ids)
        }

        created = []
        now = timezone.now()
        for card in flashcards:
            if card.id not in existing_progress_map:
                p = FlashcardProgress(
                    learner=user,
                    flashcard=card,
                    next_review_at=now,
                    interval_minutes=1440,
                    successful_reviews=0,
                    last_rating=''
                )
                created.append(p)

        if created:
            FlashcardProgress.objects.bulk_create(created, ignore_conflicts=True)

        return FlashcardProgress.objects.filter(
            learner=user,
            flashcard_id__in=card_ids
        ).select_related('flashcard', 'flashcard__course', 'flashcard__lesson')

    @classmethod
    def get_due_flashcards(cls, user, course_id=None, lesson_id=None, topic=None):
        """
        Returns flashcards that are due for revision right now (next_review_at <= now).
        """
        accessible = cls.get_accessible_flashcards(user, course_id=course_id, lesson_id=lesson_id, topic=topic)
        cls.ensure_progress_records(user, accessible)

        now = timezone.now()
        due_progress = FlashcardProgress.objects.filter(
            learner=user,
            flashcard__in=accessible,
            next_review_at__lte=now
        ).select_related('flashcard', 'flashcard__course', 'flashcard__lesson', 'flashcard__created_by').order_by('next_review_at', 'id')

        return due_progress

    @classmethod
    def get_revision_dashboard_summary(cls, user, course_id=None, topic=None):
        """
        Calculates all metrics and datasets required by the Revision Dashboard:
        - Due today
        - Overdue
        - Upcoming
        - Total flashcards
        - Reviewed today
        - Successful reviews
        - Filter datasets for courses and topics
        """
        now = timezone.now()
        today = now.date()
        today_start = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
        today_end = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.max.time()))
        upcoming_end = today_end + timedelta(days=7)

        accessible = cls.get_accessible_flashcards(user, course_id=course_id, topic=topic)
        progresses = list(cls.ensure_progress_records(user, accessible))

        overdue_items = []
        due_today_items = []
        upcoming_items = []
        all_items = []

        total_successful_reviews = 0

        for p in progresses:
            total_successful_reviews += p.successful_reviews
            card = p.flashcard
            item_data = {
                'card': card,
                'progress': p,
                'next_review_at': p.next_review_at,
                'last_reviewed_at': p.last_reviewed_at,
                'successful_reviews': p.successful_reviews,
                'last_rating': p.last_rating,
                'interval_minutes': p.interval_minutes,
                'is_overdue': p.next_review_at < today_start,
                'is_due_today': p.next_review_at <= today_end,
                'is_personal': card.is_personal(),
            }
            all_items.append(item_data)

            if p.next_review_at < today_start:
                overdue_items.append(item_data)
            elif p.next_review_at <= today_end:
                due_today_items.append(item_data)
            elif p.next_review_at <= upcoming_end:
                upcoming_items.append(item_data)

        # Sort queues logically
        overdue_items.sort(key=lambda x: x['next_review_at'])
        due_today_items.sort(key=lambda x: x['next_review_at'])
        upcoming_items.sort(key=lambda x: x['next_review_at'])
        all_items.sort(key=lambda x: (x['card'].course.title if x['card'].course else '', x['card'].id))

        # Reviews logged today
        reviewed_today_count = FlashcardReview.objects.filter(
            learner=user,
            reviewed_at__date=today
        ).count()

        # Available courses for filter dropdown
        courses = Course.objects.filter(
            Q(enrollments__learner=user) | Q(instructor=user)
        ).distinct().order_by('title')

        # Distinct topics
        topics = list(Flashcard.objects.filter(
            id__in=[p.flashcard_id for p in progresses]
        ).exclude(topic='').values_list('topic', flat=True).distinct().order_by('topic'))

        return {
            'total_flashcards': len(all_items),
            'due_today_count': len(due_today_items),
            'overdue_count': len(overdue_items),
            'upcoming_count': len(upcoming_items),
            'total_due_count': len(overdue_items) + len(due_today_items),
            'reviewed_today_count': reviewed_today_count,
            'successful_reviews_count': total_successful_reviews,
            'due_today_items': due_today_items,
            'overdue_items': overdue_items,
            'upcoming_items': upcoming_items,
            'all_items': all_items,
            'courses': courses,
            'topics': topics,
            'selected_course_id': int(course_id) if course_id else None,
            'selected_topic': topic or '',
        }

    @classmethod
    def record_review(cls, user, flashcard_id, rating_str):
        """
        Processes a recall rating (Again, Hard, Good), records progress and review history,
        and synchronizes with Study Planner daily activity.
        """
        card = Flashcard.objects.select_related('course', 'module', 'lesson', 'created_by').filter(id=flashcard_id).first()
        if not card:
            return {'status': 'error', 'message': 'Flashcard not found', 'code': 404}

        if not card.is_visible_to(user):
            return {'status': 'error', 'message': 'Permission denied: card not accessible', 'code': 403}

        rating = (rating_str or 'GOOD').upper()
        if rating not in dict(FlashcardProgress.RecallRating.choices):
            return {'status': 'error', 'message': f"Invalid rating '{rating}'. Must be AGAIN, HARD, or GOOD", 'code': 400}

        now = timezone.now()
        progress, _ = FlashcardProgress.objects.get_or_create(
            learner=user,
            flashcard=card,
            defaults={'next_review_at': now, 'interval_minutes': 1440}
        )

        progress.apply_rating(rating, review_time=now)

        review = FlashcardReview.objects.create(
            learner=user,
            flashcard=card,
            rating=rating,
            next_review_at=progress.next_review_at
        )

        # Update streak activity
        try:
            today = now.date()
            StreakActivityLog.objects.get_or_create(
                learner=user,
                activity_date=today,
                activity_type=StreakActivityLog.ActivityType.REVISION_SESSION
            )
        except Exception as e:
            logger.warning("Could not log streak activity: %s", e)

        # Mark revision study task if learner has an active REVISION task for today
        try:
            today = now.date()
            revision_tasks = StudyTask.objects.filter(
                learner=user,
                scheduled_date=today,
                task_type=StudyTask.TaskType.REVISION,
                is_completed=False
            )
            # If user has reviewed multiple cards today, auto-complete the task
            today_reviews = FlashcardReview.objects.filter(learner=user, reviewed_at__date=today).count()
            if today_reviews >= 3:
                revision_tasks.update(is_completed=True, completed_at=now)
        except Exception as e:
            logger.warning("Could not sync with StudyTask: %s", e)

        return {
            'status': 'success',
            'card_id': card.id,
            'rating': rating,
            'interval_minutes': progress.interval_minutes,
            'next_review_at': progress.next_review_at.isoformat(),
            'successful_reviews': progress.successful_reviews,
        }
