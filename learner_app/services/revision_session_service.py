from django.utils import timezone
from ..models import RevisionSession, RevisionSchedule, RevisionAttempt
from .spaced_revision import SpacedRevisionService


class RevisionSessionService:
    """
    Manages interactive revision study sessions:
    - Daily Reviews
    - Rapid Micro-Challenges (3 minutes)
    - Targeted Topic Practice
    - Flashcard Deck Reviews
    """

    @staticmethod
    def start_session(
        learner,
        session_type: str = RevisionSession.SessionType.DAILY_REVIEW,
        course_id: int = None,
        limit: int = 10
    ):
        """
        Initializes an active RevisionSession with due or prioritized items.
        """
        today = timezone.now().date()
        schedules_qs = RevisionSchedule.objects.filter(
            learner=learner,
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course')

        course = None
        if course_id:
            from instructor_app.models import Course
            course = Course.objects.filter(id=course_id).first()
            if course:
                schedules_qs = schedules_qs.filter(revision_item__course=course)

        # 1. Overdue items have highest priority
        overdue = list(schedules_qs.filter(next_review_date__lt=today).order_by('next_review_date')[:limit])
        remaining_slots = limit - len(overdue)

        # 2. Items due today
        due_today = []
        if remaining_slots > 0:
            due_today = list(schedules_qs.filter(next_review_date=today).order_by('id')[:remaining_slots])
            remaining_slots -= len(due_today)

        # 3. If queue still has room, fetch new or upcoming items so student can always practice
        fallback_items = []
        if remaining_slots > 0:
            fallback_items = list(
                schedules_qs.filter(next_review_date__gt=today)
                .exclude(id__in=[s.id for s in overdue + due_today])
                .order_by('next_review_date')[:remaining_slots]
            )

        session_items = overdue + due_today + fallback_items
        total_items = len(session_items)

        session = RevisionSession.objects.create(
            learner=learner,
            session_type=session_type,
            course=course,
            items_total=total_items,
            items_completed=0,
            correct_count=0,
            incorrect_count=0
        )

        first_item_data = None
        if session_items:
            first_sched = session_items[0]
            first_item_data = {
                'schedule_id': first_sched.id,
                'item': first_sched.revision_item.get_safe_render_data(),
                'interval_days': first_sched.interval_days,
                'repetitions': first_sched.repetitions,
                'ease_factor': first_sched.ease_factor,
                'state': first_sched.state,
                'queue_position': 1,
                'total_in_session': total_items,
            }

        return session, first_item_data, total_items

    @staticmethod
    def get_next_item(session: RevisionSession):
        """
        Retrieves the next unreviewed item for an active RevisionSession.
        """
        if session.is_completed:
            return None

        # Find schedule IDs already reviewed in this session
        reviewed_schedule_ids = RevisionAttempt.objects.filter(
            session=session
        ).values_list('schedule_id', flat=True)

        today = timezone.now().date()
        schedules_qs = RevisionSchedule.objects.filter(
            learner=session.learner,
            revision_item__is_active=True
        ).exclude(id__in=reviewed_schedule_ids).select_related('revision_item', 'revision_item__course')

        if session.course:
            schedules_qs = schedules_qs.filter(revision_item__course=session.course)

        next_sched = schedules_qs.order_by('next_review_date', 'id').first()
        if not next_sched:
            return None

        return {
            'schedule_id': next_sched.id,
            'item': next_sched.revision_item.get_safe_render_data(),
            'interval_days': next_sched.interval_days,
            'repetitions': next_sched.repetitions,
            'ease_factor': next_sched.ease_factor,
            'state': next_sched.state,
            'queue_position': session.items_completed + 1,
            'total_in_session': session.items_total,
        }

    @staticmethod
    def submit_review(
        session: RevisionSession,
        schedule_id: int,
        response_rating: str,
        response_time_seconds: int = 0,
        provided_answer: str = '',
        review_date = None
    ):
        """
        Processes learner's recall submission inside a session:
        - Updates schedule and logs attempt
        - Updates session metrics
        - Automatically completes session if all items reviewed
        """
        schedule = RevisionSchedule.objects.filter(
            id=schedule_id,
            learner=session.learner
        ).select_related('revision_item').first()

        if not schedule:
            raise ValueError(f"RevisionSchedule {schedule_id} not found for learner {session.learner}")

        updated_schedule, attempt = SpacedRevisionService.process_review_schedule(
            schedule=schedule,
            response_rating=response_rating,
            response_time_seconds=response_time_seconds,
            provided_answer=provided_answer,
            session=session,
            review_date=review_date
        )

        # Check if session is completed
        is_completed = False
        summary_stats = None
        if session.items_completed >= session.items_total and session.items_total > 0:
            summary_stats = RevisionSessionService.complete_session(session)
            is_completed = True

        next_item = RevisionSessionService.get_next_item(session) if not is_completed else None

        return {
            'status': 'success',
            'response_rating': attempt.response_rating,
            'is_correct': attempt.is_correct,
            'new_interval_days': updated_schedule.interval_days,
            'new_ease_factor': updated_schedule.ease_factor,
            'new_state': updated_schedule.state,
            'next_review_date': updated_schedule.next_review_date.isoformat(),
            'canonical_answer': schedule.revision_item.answer,
            'canonical_explanation': schedule.revision_item.explanation,
            'is_session_completed': is_completed,
            'session_stats': summary_stats,
            'next_item': next_item,
        }

    @staticmethod
    def complete_session(session: RevisionSession):
        """
        Finalizes an active session and computes complete performance analytics.
        """
        session.completed_at = timezone.now()
        session.is_completed = True
        stats = session.calculate_stats()
        session.save(update_fields=['completed_at', 'is_completed', 'summary_stats_json'])
        return stats
