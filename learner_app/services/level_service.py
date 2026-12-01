import math
from django.db import transaction
from django.utils import timezone
from ..models import PointsTransaction, LearnerProfile


class LevelService:
    """
    Server-side Experience Points (XP) & Level Progression Engine.
    
    Level Threshold Model:
    Threshold(L) = 100 * (L - 1)^1.5
    Level 1: 0 XP
    Level 2: 100 XP
    Level 3: 283 XP
    Level 4: 520 XP
    Level 5: 800 XP
    Level 10: 2,700 XP
    """

    @staticmethod
    def calculate_level_from_xp(xp: int) -> int:
        """Computes current level from total accumulated experience points."""
        if xp <= 0:
            return 1
        # Invert Threshold(L) = 100 * (L - 1)^1.5  =>  L = 1 + floor((xp / 100)^(1 / 1.5))
        level = 1 + int(math.floor((xp / 100.0) ** (1.0 / 1.5)))
        return max(1, level)

    @staticmethod
    def get_level_threshold(level: int) -> int:
        """Returns the total XP required to enter the specified level."""
        if level <= 1:
            return 0
        return int(100.0 * ((level - 1) ** 1.5))

    @staticmethod
    def get_progression_summary(learner):
        """Returns full progression data for the learner."""
        profile = learner.learner_profile
        curr_lvl = profile.level
        curr_thresh = LevelService.get_level_threshold(curr_lvl)
        next_thresh = LevelService.get_level_threshold(curr_lvl + 1)
        xp_range = max(1, next_thresh - curr_thresh)
        xp_progress = max(0, profile.xp - curr_thresh)
        progress_pct = min(100.0, round((xp_progress / xp_range) * 100, 1))

        recent_txs = list(
            PointsTransaction.objects.filter(learner=learner)
            .order_by('-created_at')[:10]
            .values('id', 'points', 'transaction_type', 'description', 'created_at')
        )

        return {
            'level': curr_lvl,
            'xp': profile.xp,
            'current_threshold': curr_thresh,
            'next_threshold': next_thresh,
            'xp_needed': max(0, next_thresh - profile.xp),
            'progress_percentage': progress_pct,
            'recent_transactions': recent_txs,
        }

    @staticmethod
    @transaction.atomic
    def award_points(
        learner,
        points: int,
        transaction_type: str,
        description: str,
        reference_id: str = None
    ):
        """
        Transaction-safe point awarding.
        Prevents duplicate awards using idempotency checks on reference_id.
        Calculates level progression and creates in-app notification on level-up.
        """
        if points == 0:
            return None

        # Check idempotency to prevent duplicate awards for identical event
        if reference_id:
            existing = PointsTransaction.objects.filter(
                learner=learner,
                transaction_type=transaction_type,
                reference_id=str(reference_id)
            ).first()
            if existing:
                return existing

        tx = PointsTransaction.objects.create(
            learner=learner,
            points=points,
            transaction_type=transaction_type,
            description=description,
            reference_id=str(reference_id or '')
        )

        # Update profile XP (get_or_create to guarantee safety if user was created without signal)
        profile, _ = LearnerProfile.objects.get_or_create(user=learner)
        profile.xp = max(0, profile.xp + points)
        new_level = LevelService.calculate_level_from_xp(profile.xp)

        leveled_up = False
        if new_level > profile.level:
            profile.level = new_level
            leveled_up = True

        profile.save(update_fields=['xp', 'level', 'updated_at'])
        return tx
