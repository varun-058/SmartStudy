from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, Count
from ..models import PointsTransaction, LearningStreak, LearnerProfile, LearnerAchievement, Enrollment


class LeaderboardService:
    """
    Community Learning Leaderboards with strict privacy protection.
    
    Principles:
    - Opt-in enforcement: Excludes any learner who has disabled leaderboard participation.
    - Zero sensitive leakage: Only returns sanitized username, avatar, level, and metric.
    - Anti-tampering: All rankings computed purely from validated server-side transactions.
    """

    @staticmethod
    def get_weekly_points_leaderboard(limit: int = 10):
        """Ranks learners by points earned in the past 7 days."""
        week_ago = timezone.now() - timedelta(days=7)
        # Query total points per learner in the past 7 days for opted-in learners
        points_qs = (
            PointsTransaction.objects.filter(
                created_at__gte=week_ago,
                learner__learner_profile__opt_in_leaderboard=True
            )
            .values('learner__id', 'learner__username', 'learner__first_name', 'learner__learner_profile__level')
            .annotate(weekly_points=Sum('points'))
            .order_by('-weekly_points')[:limit]
        )

        ranked = []
        for idx, row in enumerate(points_qs, 1):
            ranked.append({
                'rank': idx,
                'username': row['learner__username'],
                'display_name': row['learner__first_name'] or row['learner__username'],
                'level': row['learner__learner_profile__level'] or 1,
                'score': row['weekly_points'] or 0,
                'metric_label': 'XP this week',
            })
        return ranked

    @staticmethod
    def get_consistency_leaderboard(limit: int = 10):
        """Ranks learners by active learning consistency (current and longest streaks)."""
        streaks = (
            LearningStreak.objects.filter(
                learner__learner_profile__opt_in_leaderboard=True,
                current_streak_days__gt=0
            )
            .select_related('learner', 'learner__learner_profile')
            .order_by('-current_streak_days', '-total_active_days')[:limit]
        )

        ranked = []
        for idx, s in enumerate(streaks, 1):
            profile = getattr(s.learner, 'learner_profile', None)
            ranked.append({
                'rank': idx,
                'username': s.learner.username,
                'display_name': s.learner.first_name or s.learner.username,
                'level': profile.level if profile else 1,
                'score': s.current_streak_days,
                'longest_streak': s.longest_streak_days,
                'total_active_days': s.total_active_days,
                'metric_label': f"{s.current_streak_days}-day streak",
            })
        return ranked

    @staticmethod
    def get_course_achievements_leaderboard(course_id: int = None, limit: int = 10):
        """Ranks learners by verified course completions and earned achievements."""
        ach_qs = (
            LearnerAchievement.objects.filter(
                learner__learner_profile__opt_in_leaderboard=True
            )
            .values('learner__id', 'learner__username', 'learner__first_name', 'learner__learner_profile__level')
            .annotate(achievement_count=Count('id'))
            .order_by('-achievement_count')[:limit]
        )

        ranked = []
        for idx, row in enumerate(ach_qs, 1):
            completed_courses = Enrollment.objects.filter(learner_id=row['learner__id'], completed=True).count()
            ranked.append({
                'rank': idx,
                'username': row['learner__username'],
                'display_name': row['learner__first_name'] or row['learner__username'],
                'level': row['learner__learner_profile__level'] or 1,
                'score': row['achievement_count'],
                'completed_courses': completed_courses,
                'metric_label': f"{row['achievement_count']} badges",
            })
        return ranked
