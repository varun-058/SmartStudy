import json
from datetime import timedelta
from django.utils import timezone
from django.db.models import Q, F
from ..models import (
    RevisionCard, RevisionItem, RevisionSchedule, RevisionSession,
    RevisionAttempt, TopicMastery
)
from .topic_mastery_service import TopicMasteryService


class SpacedRevisionService:
    """
    Spaced Revision & Memory Engine Service.
    Implements SuperMemo-2 (SM-2) spaced repetition algorithm with 4-button response:
    Again, Hard, Good, Easy.
    """

    @staticmethod
    def get_dashboard_summary(learner, course=None):
        """
        Calculates comprehensive revision metrics:
        - Due today
        - Overdue
        - Upcoming (next 7 days)
        - Mastered concepts
        - Difficult / struggling concepts
        """
        today = timezone.now().date()
        schedules = RevisionSchedule.objects.filter(
            learner=learner,
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course')

        if course:
            schedules = schedules.filter(revision_item__course=course)

        due_today = schedules.filter(next_review_date=today)
        overdue = schedules.filter(next_review_date__lt=today)
        upcoming = schedules.filter(
            next_review_date__gt=today,
            next_review_date__lte=today + timedelta(days=7)
        )
        mastered = schedules.filter(state=RevisionSchedule.State.MASTERED)
        difficult = schedules.filter(
            Q(failed_recalls__gt=F('successful_recalls')) | Q(ease_factor__lt=1.80)
        )
        completed_today = RevisionAttempt.objects.filter(
            learner=learner,
            reviewed_at__date=today
        ).count()

        # Combine overdue + due today for immediate review queue
        active_due_schedules = list(overdue.order_by('next_review_date')) + list(due_today.order_by('id'))

        # Also maintain backward compatibility with legacy RevisionCard querysets
        legacy_cards = RevisionCard.objects.filter(learner=learner)
        if course:
            legacy_cards = legacy_cards.filter(course=course)

        return {
            'due_count': due_today.count(),
            'overdue_count': overdue.count(),
            'total_due_count': len(active_due_schedules),
            'upcoming_count': upcoming.count(),
            'mastered_count': mastered.count(),
            'difficult_count': difficult.count(),
            'completed_today_count': completed_today,
            'total_items': schedules.count(),
            'total_cards': schedules.count() if schedules.exists() else legacy_cards.count(),
            'due_schedules': active_due_schedules[:20],
            'due_cards': active_due_schedules[:20] if active_due_schedules else list(legacy_cards.filter(next_review_date__lte=today)[:20]),
            'upcoming_schedules': list(upcoming[:5]),
            'upcoming_cards': list(upcoming[:5]) if upcoming.exists() else list(legacy_cards.filter(next_review_date__gt=today)[:5]),
            'mastered_schedules': list(mastered[:5]),
            'mastered_cards': list(mastered[:5]) if mastered.exists() else list(legacy_cards.filter(state=RevisionCard.State.MASTERED)[:5]),
            'difficult_schedules': list(difficult[:5]),
        }

    @staticmethod
    def get_due_revisions(learner, limit=20, course=None):
        today = timezone.now().date()
        qs = RevisionSchedule.objects.filter(
            learner=learner,
            next_review_date__lte=today,
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course').order_by('next_review_date', 'id')
        if course:
            qs = qs.filter(revision_item__course=course)
        return qs[:limit]

    @staticmethod
    def get_overdue_revisions(learner, course=None):
        today = timezone.now().date()
        qs = RevisionSchedule.objects.filter(
            learner=learner,
            next_review_date__lt=today,
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course').order_by('next_review_date')
        if course:
            qs = qs.filter(revision_item__course=course)
        return qs

    @staticmethod
    def get_upcoming_revisions(learner, days=7, course=None):
        today = timezone.now().date()
        qs = RevisionSchedule.objects.filter(
            learner=learner,
            next_review_date__gt=today,
            next_review_date__lte=today + timedelta(days=days),
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course').order_by('next_review_date')
        if course:
            qs = qs.filter(revision_item__course=course)
        return qs

    @staticmethod
    def get_difficult_concepts(learner, course=None):
        qs = RevisionSchedule.objects.filter(
            learner=learner,
            revision_item__is_active=True
        ).filter(
            Q(failed_recalls__gt=F('successful_recalls')) | Q(ease_factor__lt=1.80)
        ).select_related('revision_item', 'revision_item__course').order_by('ease_factor')
        if course:
            qs = qs.filter(revision_item__course=course)
        return qs

    @staticmethod
    def get_mastered_concepts(learner, course=None):
        qs = RevisionSchedule.objects.filter(
            learner=learner,
            state=RevisionSchedule.State.MASTERED,
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course').order_by('-repetitions')
        if course:
            qs = qs.filter(revision_item__course=course)
        return qs

    @staticmethod
    def process_review_schedule(
        schedule: RevisionSchedule,
        response_rating: str,
        response_time_seconds: int = 0,
        provided_answer: str = '',
        session: RevisionSession = None,
        review_date = None
    ):
        """
        Executes a deterministic SM-2 review for a RevisionSchedule.
        Logs RevisionAttempt, updates TopicMastery, updates user streak,
        and updates RevisionSession statistics.
        """
        rating_upper = (response_rating or 'GOOD').upper()
        if rating_upper not in RevisionSchedule.ResponseRating.values:
            # Map quality scores or common synonyms
            rating_map = {
                '1': 'AGAIN', '2': 'HARD', '3': 'GOOD', '4': 'GOOD', '5': 'EASY',
                'FAIL': 'AGAIN', 'PASS': 'GOOD', 'PERFECT': 'EASY'
            }
            rating_upper = rating_map.get(str(response_rating).strip().upper(), 'GOOD')

        quality_map = {'AGAIN': 1, 'HARD': 3, 'GOOD': 4, 'EASY': 5}
        quality_score = quality_map.get(rating_upper, 4)
        is_correct = rating_upper != RevisionSchedule.ResponseRating.AGAIN

        interval_before = schedule.interval_days
        ef_before = schedule.ease_factor

        # 1. Update Spaced Repetition Schedule
        schedule.apply_sm2_review(rating_upper, review_date=review_date)

        # 2. Log Attempt
        attempt = RevisionAttempt.objects.create(
            schedule=schedule,
            learner=schedule.learner,
            revision_item=schedule.revision_item,
            session=session,
            response_rating=rating_upper,
            quality_score=quality_score,
            is_correct=is_correct,
            response_time_seconds=max(0, int(response_time_seconds or 0)),
            provided_answer=provided_answer or '',
            scheduled_interval_before=interval_before,
            scheduled_interval_after=schedule.interval_days,
            ease_factor_before=ef_before,
            ease_factor_after=schedule.ease_factor
        )

        # 3. Update Session Counters if part of a session
        if session:
            session.items_completed += 1
            if is_correct:
                session.correct_count += 1
            else:
                session.incorrect_count += 1
            session.save(update_fields=['items_completed', 'correct_count', 'incorrect_count'])

        # 4. Update Topic Mastery
        topic = schedule.revision_item.topic_tag or schedule.revision_item.title
        TopicMasteryService.record_attempt(
            learner=schedule.learner,
            course=schedule.revision_item.course,
            topic_name=topic,
            is_correct=is_correct
        )

        # 5. Record meaningful activity towards learner streak
        if hasattr(schedule.learner, 'streak'):
            schedule.learner.streak.record_meaningful_activity()

        return schedule, attempt

    @staticmethod
    def process_review_card(card: RevisionCard, quality_score: int):
        """Legacy helper for backward compatibility with existing views."""
        card.apply_sm2_review(quality_score)
        if hasattr(card.learner, 'streak'):
            card.learner.streak.record_meaningful_activity()
        return card
