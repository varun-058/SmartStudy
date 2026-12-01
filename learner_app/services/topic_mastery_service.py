import math
from datetime import timedelta
from django.utils import timezone
from ..models import TopicMastery


class TopicMasteryService:
    """
    Calculates topic-level learning indicator using actual attempts.
    
    Principles:
    - Never claims permanent mastery; reports an estimated learning indicator (0-100%).
    - Weighs recent performance (last 5 attempts) 60% and historical 40%.
    - Scales confidence based on sample size (sample confidence factor).
    - Forecasts knowledge decay if unreviewed over time.
    """

    @staticmethod
    def record_attempt(learner, course, topic_name: str, is_correct: bool):
        """
        Updates TopicMastery state after each practice or revision attempt.
        """
        clean_topic = (topic_name or 'General Concepts').strip()[:100]
        mastery, _ = TopicMastery.objects.get_or_create(
            learner=learner,
            course=course,
            topic_name=clean_topic,
            defaults={
                'mastery_score': 0.0,
                'confidence_score': 0.1,
                'status_level': TopicMastery.Level.NOVICE
            }
        )

        mastery.total_attempts += 1
        if is_correct:
            mastery.successful_attempts += 1
        else:
            mastery.failed_attempts += 1

        # Historical accuracy
        hist_acc = mastery.successful_attempts / mastery.total_attempts

        # Fetch last 5 revision attempts on this topic to compute recent accuracy
        from ..models import RevisionAttempt
        recent_attempts = list(
            RevisionAttempt.objects.filter(
                learner=learner,
                revision_item__course=course,
                revision_item__topic_tag=clean_topic
            ).order_by('-reviewed_at').values_list('is_correct', flat=True)[:5]
        )

        if recent_attempts:
            recent_acc = sum(1 for a in recent_attempts if a) / len(recent_attempts)
        else:
            recent_acc = 1.0 if is_correct else 0.0

        mastery.recent_accuracy = round(recent_acc * 100, 1)

        # Confidence score (0.0 to 1.0) based on sample size: approaches 1.0 around 8-10 attempts
        # formula: 1 - exp(-total_attempts / 4.0)
        conf = 1.0 - math.exp(-mastery.total_attempts / 4.0)
        mastery.confidence_score = round(conf, 2)

        # Composite mastery calculation:
        # 60% recent accuracy + 40% historical accuracy
        blended_acc = (0.60 * recent_acc) + (0.40 * hist_acc)
        # Scaled by confidence (min 0.3 base so beginners still see preliminary progress)
        confidence_multiplier = 0.35 + (0.65 * conf)
        final_score = round(blended_acc * confidence_multiplier * 100, 1)
        mastery.mastery_score = min(100.0, max(0.0, final_score))

        # Status level classification (Estimated learning indicator)
        if mastery.mastery_score >= 85.0 and conf >= 0.60:
            mastery.status_level = TopicMastery.Level.ADVANCED
        elif mastery.mastery_score >= 70.0:
            mastery.status_level = TopicMastery.Level.PROFICIENT
        elif mastery.mastery_score >= 40.0:
            mastery.status_level = TopicMastery.Level.DEVELOPING
        else:
            mastery.status_level = TopicMastery.Level.NOVICE

        now = timezone.now()
        mastery.last_reviewed_at = now
        # Decay estimated to begin in 14 to 30 days depending on confidence
        decay_days = 14 + int(conf * 16)
        mastery.estimated_decay_date = now.date() + timedelta(days=decay_days)
        mastery.save()

        return mastery

    @staticmethod
    def get_course_topic_mastery(learner, course):
        """Returns topic mastery breakdown for a given course."""
        return TopicMastery.objects.filter(
            learner=learner,
            course=course
        ).order_by('-mastery_score')
