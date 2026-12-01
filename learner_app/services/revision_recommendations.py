from django.utils import timezone
from ..models import RevisionSchedule, TopicMastery


class RevisionRecommendationService:
    """
    Intelligent Revision Recommendations Engine.
    
    Principles:
    - Recommends high-yield review activities without overwhelming the learner.
    - Strict cap: Never suggests more than 3 to 5 activities at any one time.
    - Categorizes recommendations into:
      1. Immediate/overdue recall.
      2. High-error recovery (concepts that need remedial attention).
      3. Rapid 3-minute micro-challenges.
    """

    @staticmethod
    def get_recommendations(learner, limit: int = 5):
        """
        Generates a balanced, actionable set of revision recommendations.
        """
        today = timezone.now().date()
        recommendations = {
            'urgent_reviews': [],
            'struggling_concepts': [],
            'forgotten_concepts': [],
            'suggested_micro_session': None,
            'recommended_items_count': 0,
        }

        # 1. Urgent overdues (cap at 3)
        overdue_schedules = RevisionSchedule.objects.filter(
            learner=learner,
            next_review_date__lt=today,
            revision_item__is_active=True
        ).select_related('revision_item', 'revision_item__course').order_by('next_review_date')[:3]

        for s in overdue_schedules:
            days_overdue = (today - s.next_review_date).days
            recommendations['urgent_reviews'].append({
                'schedule_id': s.id,
                'title': s.revision_item.title,
                'course_title': s.revision_item.course.title,
                'topic': s.revision_item.topic_tag or s.revision_item.title,
                'days_overdue': days_overdue,
                'item_type': s.revision_item.item_type,
                'difficulty': s.revision_item.difficulty,
            })

        # 2. Struggling Concepts (high failure count or low ease factor) (cap at 2)
        struggling_schedules = RevisionSchedule.objects.filter(
            learner=learner,
            failed_recalls__gt=0,
            revision_item__is_active=True
        ).exclude(id__in=[s.id for s in overdue_schedules]).order_by('-failed_recalls', 'ease_factor')[:2]

        for s in struggling_schedules:
            recommendations['struggling_concepts'].append({
                'schedule_id': s.id,
                'title': s.revision_item.title,
                'course_title': s.revision_item.course.title,
                'topic': s.revision_item.topic_tag or s.revision_item.title,
                'failed_count': s.failed_recalls,
                'successful_count': s.successful_recalls,
                'ease_factor': s.ease_factor,
            })

        # 3. Forgotten Concepts (dropped from Review or Mastered back to Learning via 'Again')
        forgotten_schedules = RevisionSchedule.objects.filter(
            learner=learner,
            state=RevisionSchedule.State.LEARNING,
            last_response=RevisionSchedule.ResponseRating.AGAIN,
            revision_item__is_active=True
        ).exclude(
            id__in=[s.id for s in overdue_schedules] + [s.id for s in struggling_schedules]
        )[:2]

        for s in forgotten_schedules:
            recommendations['forgotten_concepts'].append({
                'schedule_id': s.id,
                'title': s.revision_item.title,
                'course_title': s.revision_item.course.title,
                'topic': s.revision_item.topic_tag or s.revision_item.title,
                'last_reviewed': s.last_reviewed_at.isoformat() if s.last_reviewed_at else None,
            })

        # 4. Micro-Session Suggestion (curated 3-item burst)
        candidate_count = (
            len(recommendations['urgent_reviews']) +
            len(recommendations['struggling_concepts']) +
            len(recommendations['forgotten_concepts'])
        )

        total_due = RevisionSchedule.objects.filter(
            learner=learner,
            next_review_date__lte=today,
            revision_item__is_active=True
        ).count()

        if total_due > 0:
            recommendations['suggested_micro_session'] = {
                'title': '3-Minute Daily Flash Recall',
                'target_item_count': min(3, total_due),
                'estimated_minutes': 3,
                'session_type': 'MICRO_CHALLENGE',
                'reason': f"You have {total_due} concept(s) waiting for recall practice.",
            }

        recommendations['recommended_items_count'] = candidate_count
        return recommendations
