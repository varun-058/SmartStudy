from datetime import timedelta
from django.db import transaction, models
from django.utils import timezone
from ..models import (
    LearningChallenge, LearnerChallengeProgress, LessonProgress,
    StudySession, StudyTask, FlashcardReview, QuizAttempt, LearningStreak,
    CoinTransaction, LearnerProfile
)


DEFAULT_CHALLENGES = [
    # -------------------------------------------------------------
    # Daily Challenges (Suggested 5 - 10 coins)
    # -------------------------------------------------------------
    {
        'code': 'DAILY_2_LESSONS',
        'title': 'Complete 2 Lessons Today',
        'description': 'Finish and mark 2 course lessons as completed during today\'s study sessions.',
        'frequency': LearningChallenge.Frequency.DAILY,
        'target_metric': LearningChallenge.TargetMetric.LESSONS_COMPLETED,
        'target_value': 2,
        'coin_reward': 5,
        'icon_class': 'fa-book-open',
        'accent_color': '#3b82f6',
        'order': 1,
    },
    {
        'code': 'DAILY_30_MINS_STUDY',
        'title': 'Study for 30 Minutes',
        'description': 'Log at least 30 minutes of focused study time with the study timer today.',
        'frequency': LearningChallenge.Frequency.DAILY,
        'target_metric': LearningChallenge.TargetMetric.STUDY_MINUTES,
        'target_value': 30,
        'coin_reward': 5,
        'icon_class': 'fa-stopwatch',
        'accent_color': '#6366f1',
        'order': 2,
    },
    {
        'code': 'DAILY_1_QUIZ',
        'title': 'Complete 1 Quiz',
        'description': 'Test your comprehension by finishing a quiz attempt in any course today.',
        'frequency': LearningChallenge.Frequency.DAILY,
        'target_metric': LearningChallenge.TargetMetric.QUIZZES_COMPLETED,
        'target_value': 1,
        'coin_reward': 10,
        'icon_class': 'fa-circle-question',
        'accent_color': '#f59e0b',
        'order': 3,
    },
    {
        'code': 'DAILY_3_FLASHCARDS',
        'title': 'Review 3 Flashcards',
        'description': 'Exercise active recall by reviewing at least 3 flashcards in your revision center.',
        'frequency': LearningChallenge.Frequency.DAILY,
        'target_metric': LearningChallenge.TargetMetric.FLASHCARDS_REVIEWED,
        'target_value': 3,
        'coin_reward': 5,
        'icon_class': 'fa-clone',
        'accent_color': '#10b981',
        'order': 4,
    },
    {
        'code': 'DAILY_1_TASK',
        'title': 'Finish 1 Study Task',
        'description': 'Complete at least one pending task on your personal study planner today.',
        'frequency': LearningChallenge.Frequency.DAILY,
        'target_metric': LearningChallenge.TargetMetric.TASKS_COMPLETED,
        'target_value': 1,
        'coin_reward': 5,
        'icon_class': 'fa-calendar-check',
        'accent_color': '#8b5cf6',
        'order': 5,
    },

    # -------------------------------------------------------------
    # Weekly Challenges (Suggested 25 - 40 coins)
    # -------------------------------------------------------------
    {
        'code': 'WEEKLY_10_LESSONS',
        'title': 'Complete 10 Lessons This Week',
        'description': 'Sustain learning momentum by finishing 10 lessons across your enrolled courses this week.',
        'frequency': LearningChallenge.Frequency.WEEKLY,
        'target_metric': LearningChallenge.TargetMetric.LESSONS_COMPLETED,
        'target_value': 10,
        'coin_reward': 25,
        'icon_class': 'fa-graduation-cap',
        'accent_color': '#0284c7',
        'order': 10,
    },
    {
        'code': 'WEEKLY_3_HOURS_STUDY',
        'title': 'Study for 3 Hours This Week',
        'description': 'Accumulate at least 180 minutes (3 hours) of productive study timer time before Sunday.',
        'frequency': LearningChallenge.Frequency.WEEKLY,
        'target_metric': LearningChallenge.TargetMetric.STUDY_MINUTES,
        'target_value': 180,
        'coin_reward': 25,
        'icon_class': 'fa-hourglass-half',
        'accent_color': '#0ea5e9',
        'order': 11,
    },
    {
        'code': 'WEEKLY_3_QUIZZES',
        'title': 'Complete 3 Quizzes',
        'description': 'Complete 3 separate quiz assessments across any of your courses this week.',
        'frequency': LearningChallenge.Frequency.WEEKLY,
        'target_metric': LearningChallenge.TargetMetric.QUIZZES_COMPLETED,
        'target_value': 3,
        'coin_reward': 25,
        'icon_class': 'fa-brain',
        'accent_color': '#ea580c',
        'order': 12,
    },
    {
        'code': 'WEEKLY_5_DAY_STREAK',
        'title': 'Maintain a 5-Day Study Streak',
        'description': 'Keep your daily learning streak burning by studying on at least 5 days this week.',
        'frequency': LearningChallenge.Frequency.WEEKLY,
        'target_metric': LearningChallenge.TargetMetric.STREAK_MAINTAINED,
        'target_value': 5,
        'coin_reward': 40,
        'icon_class': 'fa-fire',
        'accent_color': '#e11d48',
        'order': 13,
    },
    {
        'code': 'WEEKLY_5_TASKS',
        'title': 'Complete 5 Study Tasks',
        'description': 'Accomplish 5 planned tasks from your study planner before the week concludes.',
        'frequency': LearningChallenge.Frequency.WEEKLY,
        'target_metric': LearningChallenge.TargetMetric.TASKS_COMPLETED,
        'target_value': 5,
        'coin_reward': 25,
        'icon_class': 'fa-list-check',
        'accent_color': '#059669',
        'order': 14,
    },
]


class ChallengeService:
    """
    Centralized service for:
    - Ensuring default standard challenge definitions
    - Assigning daily and weekly challenges to learners based on period boundaries
    - Verifying actual learner progress from backend tables
    - Atomically completing challenges and awarding virtual coins with duplicate protection
    - Handling timezone and date reset boundaries
    """

    @classmethod
    def ensure_default_challenges(cls):
        """Creates or updates all 10 standard platform challenges."""
        for cdata in DEFAULT_CHALLENGES:
            LearningChallenge.objects.update_or_create(
                code=cdata['code'],
                defaults={
                    'title': cdata['title'],
                    'description': cdata['description'],
                    'frequency': cdata['frequency'],
                    'target_metric': cdata['target_metric'],
                    'target_value': cdata['target_value'],
                    'coin_reward': cdata['coin_reward'],
                    'icon_class': cdata['icon_class'],
                    'accent_color': cdata['accent_color'],
                    'order': cdata['order'],
                    'is_active': True,
                }
            )

    @classmethod
    def get_period_dates(cls, frequency: str, now_date=None):
        """
        Calculates inclusive (period_start, period_end) for the challenge cycle.
        Daily: (today, today)
        Weekly: (Monday, Sunday)
        """
        today = now_date or timezone.now().date()
        if frequency == LearningChallenge.Frequency.DAILY:
            return today, today
        else:
            # Monday is weekday 0, Sunday is 6
            start_of_week = today - timedelta(days=today.weekday())
            end_of_week = start_of_week + timedelta(days=6)
            return start_of_week, end_of_week

    @classmethod
    def assign_challenges_for_learner(cls, learner, now_date=None):
        """
        Idempotently assigns active challenges for the current day and week periods.
        Does not create duplicate assignments for the same period.
        """
        cls.ensure_default_challenges()

        today = now_date or timezone.now().date()
        daily_start, daily_end = cls.get_period_dates(LearningChallenge.Frequency.DAILY, today)
        weekly_start, weekly_end = cls.get_period_dates(LearningChallenge.Frequency.WEEKLY, today)

        active_challenges = LearningChallenge.objects.filter(is_active=True).order_by('frequency', 'order')

        assigned_list = []
        for challenge in active_challenges:
            p_start = daily_start if challenge.frequency == LearningChallenge.Frequency.DAILY else weekly_start
            p_end = daily_end if challenge.frequency == LearningChallenge.Frequency.DAILY else weekly_end

            progress, _ = LearnerChallengeProgress.objects.get_or_create(
                learner=learner,
                challenge=challenge,
                period_start=p_start,
                defaults={
                    'period_end': p_end,
                    'status': LearnerChallengeProgress.Status.PENDING,
                    'current_progress': 0,
                    'is_rewarded': False,
                }
            )
            assigned_list.append(progress)

        return assigned_list

    @classmethod
    def calculate_metric_progress(cls, learner, target_metric: str, start_date, end_date):
        """
        Directly queries trusted database tables to compute the verified learner progress
        between start_date and end_date (inclusive).
        """
        # Convert to datetime bounds for timestamp filtering if needed
        dt_start = timezone.make_aware(timezone.datetime.combine(start_date, timezone.datetime.min.time()))
        dt_end = timezone.make_aware(timezone.datetime.combine(end_date, timezone.datetime.max.time()))

        if target_metric == LearningChallenge.TargetMetric.LESSONS_COMPLETED:
            return LessonProgress.objects.filter(
                learner=learner,
                is_completed=True,
                completed_at__gte=dt_start,
                completed_at__lte=dt_end
            ).count()

        elif target_metric == LearningChallenge.TargetMetric.STUDY_MINUTES:
            sessions = StudySession.objects.filter(
                learner=learner,
                started_at__gte=dt_start,
                started_at__lte=dt_end
            )
            total_seconds = sum(s.get_duration_seconds() for s in sessions)
            return int(total_seconds / 60)

        elif target_metric == LearningChallenge.TargetMetric.QUIZZES_COMPLETED:
            return QuizAttempt.objects.filter(
                learner=learner,
                completed_at__gte=dt_start,
                completed_at__lte=dt_end
            ).count()

        elif target_metric == LearningChallenge.TargetMetric.FLASHCARDS_REVIEWED:
            return FlashcardReview.objects.filter(
                learner=learner,
                reviewed_at__gte=dt_start,
                reviewed_at__lte=dt_end
            ).count()

        elif target_metric == LearningChallenge.TargetMetric.TASKS_COMPLETED:
            return StudyTask.objects.filter(
                learner=learner,
                is_completed=True,
                completed_at__gte=dt_start,
                completed_at__lte=dt_end
            ).count()

        elif target_metric == LearningChallenge.TargetMetric.STREAK_MAINTAINED:
            streak = LearningStreak.objects.filter(learner=learner).first()
            if not streak:
                return 0
            # For weekly 5-day streak, count active days logged in the period
            from ..models import StreakActivityLog
            active_days_in_period = StreakActivityLog.objects.filter(
                learner=learner,
                activity_date__gte=start_date,
                activity_date__lte=end_date
            ).values('activity_date').distinct().count()
            return active_days_in_period

        return 0

    @classmethod
    @transaction.atomic
    def evaluate_and_update_challenges(cls, learner, now_date=None):
        """
        Updates current period challenge progresses and awards coins for newly completed challenges.
        Executed under atomic transaction with strict duplicate reward protection.
        """
        if not learner or not learner.is_authenticated:
            return []

        # Make sure current period challenges are assigned
        assigned_list = cls.assign_challenges_for_learner(learner, now_date=now_date)
        today = now_date or timezone.now().date()

        completed_in_this_run = []
        for lcp in assigned_list:
            # Skip if already completed and rewarded
            if lcp.status == LearnerChallengeProgress.Status.COMPLETED and lcp.is_rewarded:
                continue

            challenge = lcp.challenge
            actual_val = cls.calculate_metric_progress(
                learner=learner,
                target_metric=challenge.target_metric,
                start_date=lcp.period_start,
                end_date=lcp.period_end
            )
            lcp.current_progress = actual_val

            target = challenge.target_value
            if actual_val >= target:
                lcp.status = LearnerChallengeProgress.Status.COMPLETED
                if not lcp.completed_at:
                    lcp.completed_at = timezone.now()

                # Award coins if not yet rewarded
                if not lcp.is_rewarded:
                    coins = challenge.coin_reward
                    ref_key = f"CHALLENGE_{challenge.code}_{lcp.period_start.isoformat()}"
                    
                    # Award coins via RewardService
                    from .reward_service import RewardService
                    RewardService.award_coins(
                        learner=learner,
                        transaction_type=CoinTransaction.TransactionType.CHALLENGE_REWARD,
                        amount=coins,
                        description=f"Completed Challenge: {challenge.title}",
                        reference_type='CHALLENGE',
                        reference_id=ref_key,
                        force=False
                    )
                    lcp.is_rewarded = True
                    lcp.coins_awarded = coins
                    completed_in_this_run.append(lcp)
            elif actual_val > 0:
                lcp.status = LearnerChallengeProgress.Status.IN_PROGRESS
            else:
                lcp.status = LearnerChallengeProgress.Status.PENDING

            lcp.save(update_fields=['current_progress', 'status', 'is_rewarded', 'completed_at', 'coins_awarded'])

        return completed_in_this_run

    @classmethod
    def get_learner_challenges_overview(cls, learner, now_date=None):
        """
        Returns structured payload containing:
        - daily_challenges
        - weekly_challenges
        - previous_history
        - completion stats
        """
        today = now_date or timezone.now().date()
        daily_start, _ = cls.get_period_dates(LearningChallenge.Frequency.DAILY, today)
        weekly_start, weekly_end = cls.get_period_dates(LearningChallenge.Frequency.WEEKLY, today)

        # Refresh progress
        cls.evaluate_and_update_challenges(learner, now_date=today)

        daily_qs = LearnerChallengeProgress.objects.filter(
            learner=learner,
            challenge__frequency=LearningChallenge.Frequency.DAILY,
            period_start=daily_start
        ).select_related('challenge').order_by('challenge__order')

        weekly_qs = LearnerChallengeProgress.objects.filter(
            learner=learner,
            challenge__frequency=LearningChallenge.Frequency.WEEKLY,
            period_start=weekly_start
        ).select_related('challenge').order_by('challenge__order')

        history_qs = LearnerChallengeProgress.objects.filter(
            learner=learner,
            status=LearnerChallengeProgress.Status.COMPLETED
        ).select_related('challenge').order_by('-completed_at', '-period_start')[:20]

        daily_completed_count = daily_qs.filter(status=LearnerChallengeProgress.Status.COMPLETED).count()
        weekly_completed_count = weekly_qs.filter(status=LearnerChallengeProgress.Status.COMPLETED).count()

        total_completed_count = LearnerChallengeProgress.objects.filter(
            learner=learner,
            status=LearnerChallengeProgress.Status.COMPLETED
        ).count()

        total_coins_earned = LearnerChallengeProgress.objects.filter(
            learner=learner,
            is_rewarded=True
        ).aggregate(s=models.Sum('coins_awarded'))['s'] or 0

        days_remaining_weekly = max(0, (weekly_end - today).days)

        profile = getattr(learner, 'learner_profile', None)
        coin_balance = profile.coin_balance if profile else 0

        return {
            'today': today,
            'today_date': today,
            'week_start': weekly_start,
            'week_end': weekly_end,
            'coin_balance': coin_balance,
            'daily_challenges': daily_qs,
            'daily_total': daily_qs.count(),
            'daily_total_count': daily_qs.count(),
            'daily_completed': daily_completed_count,
            'daily_completed_count': daily_completed_count,
            'weekly_challenges': weekly_qs,
            'weekly_total': weekly_qs.count(),
            'weekly_total_count': weekly_qs.count(),
            'weekly_completed': weekly_completed_count,
            'weekly_completed_count': weekly_completed_count,
            'days_left_in_week': days_remaining_weekly,
            'days_remaining_weekly': days_remaining_weekly,
            'completed_history': history_qs,
            'history': history_qs,
            'total_completed_count': total_completed_count,
            'total_coins_earned': total_coins_earned,
        }
