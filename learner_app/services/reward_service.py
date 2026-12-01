import math
from datetime import timedelta
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from ..models import (
    LearnerProfile, LearningStreak, StreakActivityLog,
    CoinTransaction, StreakMilestoneAward
)


# Configurable Virtual Coin System Values
COIN_REWARDS = {
    'LESSON_COMPLETE': 5,
    'QUIZ_COMPLETE': 10,
    'QUIZ_PASS': 5,
    'ASSIGNMENT_COMPLETE': 10,
    'DAILY_GOAL_MET': 10,
    'COURSE_COMPLETE': 50,
}

# Consecutive Day Milestones and Associated Coin Bonuses
STREAK_MILESTONES = {
    3: {
        'days': 3,
        'title': '3-Day Momentum',
        'coins': 15,
        'badge': 'fa-fire',
        'color': '#f97316',
        'description': 'Maintained an active learning streak for 3 consecutive days.'
    },
    7: {
        'days': 7,
        'title': '7-Day Dedication',
        'coins': 30,
        'badge': 'fa-bolt',
        'color': '#eab308',
        'description': 'One full week of continuous study without missing a day.'
    },
    14: {
        'days': 14,
        'title': '14-Day Consistency',
        'coins': 50,
        'badge': 'fa-calendar-check',
        'color': '#3b82f6',
        'description': 'Two solid weeks of habit-building dedication.'
    },
    30: {
        'days': 30,
        'title': '30-Day Mastery',
        'coins': 100,
        'badge': 'fa-crown',
        'color': '#8b5cf6',
        'description': 'A full month of steadfast commitment to learning.'
    },
    60: {
        'days': 60,
        'title': '60-Day Unstoppable',
        'coins': 200,
        'badge': 'fa-gem',
        'color': '#ec4899',
        'description': 'Two months of relentless educational discipline.'
    },
    100: {
        'days': 100,
        'title': '100-Day Centurion',
        'coins': 500,
        'badge': 'fa-award',
        'color': '#10b981',
        'description': 'Elite triple-digit learning milestone achieved!'
    },
}


class RewardService:
    """
    Centralized Gamification & Rewards Service:
    - Learner virtual coins (balance, atomic ledger, duplicate prevention)
    - Consecutive calendar day learning streaks
    - Streak milestones (3, 7, 14, 30, 60, 100 days)
    - Auditable coin adjustments
    """

    @classmethod
    def has_earned_reward(cls, learner, reference_type: str, reference_id: str) -> bool:
        """Checks if a learner has already been awarded coins for this specific activity reference."""
        if not reference_type or reference_id is None:
            return False
        return CoinTransaction.objects.filter(
            learner=learner,
            reference_type=str(reference_type),
            reference_id=str(reference_id)
        ).exists()

    @classmethod
    @transaction.atomic
    def award_coins(cls, learner, transaction_type: str, amount: int, description: str,
                    reference_type: str = '', reference_id: str = '', force: bool = False):
        """
        Atomically awards or credits coins to a learner.
        Guarantees ledger auditing and prevents duplicate activity exploitation.
        Returns tuple: (CoinTransaction or None, was_awarded: bool).
        """
        if amount <= 0:
            return None, False

        # Guard against duplicate rewards
        if not force and reference_type and reference_id:
            if cls.has_earned_reward(learner, reference_type, reference_id):
                return None, False

        profile, _ = LearnerProfile.objects.select_for_update().get_or_create(user=learner)
        new_balance = profile.coin_balance + int(amount)
        profile.coin_balance = new_balance
        profile.save(update_fields=['coin_balance'])

        tx = CoinTransaction.objects.create(
            learner=learner,
            amount=int(amount),
            transaction_type=transaction_type,
            description=description,
            reference_type=str(reference_type) if reference_type else '',
            reference_id=str(reference_id) if reference_id else '',
            balance_after=new_balance
        )
        return tx, True

    @classmethod
    @transaction.atomic
    def adjust_coins(cls, learner, amount: int, description: str, actor=None):
        """
        Staff/Administrator auditable coin adjustment.
        Can add (+amount) or deduct (-amount).
        Guarantees non-negative balance boundary.
        """
        profile, _ = LearnerProfile.objects.select_for_update().get_or_create(user=learner)
        current_balance = profile.coin_balance
        new_balance = current_balance + int(amount)

        if new_balance < 0:
            raise ValueError(f"Deduction of {abs(amount)} coins would reduce balance below zero (current: {current_balance}).")

        profile.coin_balance = new_balance
        profile.save(update_fields=['coin_balance'])

        tx = CoinTransaction.objects.create(
            learner=learner,
            amount=int(amount),
            transaction_type=CoinTransaction.TransactionType.ADMIN_ADJUSTMENT,
            description=description,
            reference_type='ADMIN_ADJUSTMENT',
            reference_id=str(actor.id) if actor else 'SYSTEM',
            balance_after=new_balance
        )
        return tx

    @classmethod
    def record_activity_and_update_streak(cls, learner, activity_type='GENERAL', reference_id=None, now_date=None, points=0):
        """
        Records a genuine qualifying learning activity, updates consecutive day streak,
        and automatically awards newly unlocked streak milestones.
        """
        streak, _ = LearningStreak.objects.get_or_create(learner=learner)
        current_streak = streak.record_meaningful_activity(
            activity_type=activity_type,
            reference_id=reference_id,
            now_date=now_date,
            points=points
        )

        # Check and award streak milestones
        newly_awarded = cls.check_and_award_milestones(learner, streak.current_streak_days)

        return {
            'current_streak_days': streak.current_streak_days,
            'longest_streak_days': streak.longest_streak_days,
            'total_active_days': streak.total_active_days,
            'newly_awarded_milestones': newly_awarded
        }

    @classmethod
    def check_and_award_milestones(cls, learner, current_streak_days: int):
        """
        Awards streak milestone badges and bonus coins once reached.
        Guaranteed to be awarded only once per learner per milestone.
        """
        awarded_list = []
        for days, info in sorted(STREAK_MILESTONES.items()):
            if current_streak_days >= days:
                already_has = StreakMilestoneAward.objects.filter(
                    learner=learner,
                    milestone_days=days
                ).exists()

                if not already_has:
                    award = StreakMilestoneAward.objects.create(
                        learner=learner,
                        milestone_days=days,
                        coins_awarded=info['coins']
                    )
                    cls.award_coins(
                        learner=learner,
                        transaction_type=CoinTransaction.TransactionType.STREAK_MILESTONE,
                        amount=info['coins'],
                        description=f"Streak Milestone: {info['title']} ({days} Days)",
                        reference_type='STREAK_MILESTONE',
                        reference_id=str(days)
                    )
                    awarded_list.append(award)
        return awarded_list

    # -------------------------------------------------------------
    # Activity Hook Helpers
    # -------------------------------------------------------------

    @classmethod
    def on_lesson_completed(cls, learner, lesson):
        """Triggered when a learner completes a lesson."""
        coins = COIN_REWARDS.get('LESSON_COMPLETE', 5)
        tx, awarded = cls.award_coins(
            learner=learner,
            transaction_type=CoinTransaction.TransactionType.LESSON_COMPLETE,
            amount=coins,
            description=f"Completed Lesson: {lesson.title}",
            reference_type='LESSON',
            reference_id=str(lesson.id)
        )
        streak_result = cls.record_activity_and_update_streak(
            learner=learner,
            activity_type=StreakActivityLog.ActivityType.LESSON_COMPLETION,
            reference_id=lesson.id
        )
        try:
            from learner_app.services.challenge_service import ChallengeService
            ChallengeService.evaluate_and_update_challenges(learner)
        except Exception:
            pass
        return {'transaction': tx, 'awarded': awarded, 'streak': streak_result}

    @classmethod
    def on_quiz_submitted(cls, learner, quiz, attempt, passed: bool = False):
        """Triggered when a learner submits and finishes a quiz attempt."""
        complete_coins = COIN_REWARDS.get('QUIZ_COMPLETE', 10)
        tx_complete, awarded_complete = cls.award_coins(
            learner=learner,
            transaction_type=CoinTransaction.TransactionType.QUIZ_COMPLETE,
            amount=complete_coins,
            description=f"Completed Quiz: {quiz.title}",
            reference_type='QUIZ_COMPLETE',
            reference_id=str(quiz.id)
        )

        awarded_pass = False
        tx_pass = None
        if passed:
            pass_coins = COIN_REWARDS.get('QUIZ_PASS', 5)
            tx_pass, awarded_pass = cls.award_coins(
                learner=learner,
                transaction_type=CoinTransaction.TransactionType.QUIZ_PASS,
                amount=pass_coins,
                description=f"Passed Quiz: {quiz.title}",
                reference_type='QUIZ_PASS',
                reference_id=str(quiz.id)
            )

        streak_result = cls.record_activity_and_update_streak(
            learner=learner,
            activity_type='QUIZ_COMPLETION',
            reference_id=attempt.id
        )
        try:
            from learner_app.services.challenge_service import ChallengeService
            ChallengeService.evaluate_and_update_challenges(learner)
        except Exception:
            pass
        return {
            'tx_complete': tx_complete,
            'awarded_complete': awarded_complete,
            'tx_pass': tx_pass,
            'awarded_pass': awarded_pass,
            'streak': streak_result
        }

    @classmethod
    def on_assignment_submitted(cls, learner, assignment_or_lesson, submission_id: int, is_lesson_assignment: bool = False):
        """Triggered when a learner submits an assignment or lesson project."""
        coins = COIN_REWARDS.get('ASSIGNMENT_COMPLETE', 10)
        ref_id = f"LESSON_{assignment_or_lesson.id}" if is_lesson_assignment else f"COURSE_{assignment_or_lesson.id}"
        title = assignment_or_lesson.title if hasattr(assignment_or_lesson, 'title') else 'Assignment'

        tx, awarded = cls.award_coins(
            learner=learner,
            transaction_type=CoinTransaction.TransactionType.ASSIGNMENT_COMPLETE,
            amount=coins,
            description=f"Submitted Assignment: {title}",
            reference_type='ASSIGNMENT',
            reference_id=ref_id
        )
        streak_result = cls.record_activity_and_update_streak(
            learner=learner,
            activity_type=StreakActivityLog.ActivityType.ASSIGNMENT_COMPLETION,
            reference_id=submission_id
        )
        return {'transaction': tx, 'awarded': awarded, 'streak': streak_result}

    @classmethod
    def on_daily_goal_completed(cls, learner, target_date=None):
        """Triggered when a learner completes their daily study goal."""
        today = target_date or timezone.now().date()
        date_str = today.isoformat()
        coins = COIN_REWARDS.get('DAILY_GOAL_MET', 10)

        tx, awarded = cls.award_coins(
            learner=learner,
            transaction_type=CoinTransaction.TransactionType.DAILY_GOAL_MET,
            amount=coins,
            description=f"Achieved Daily Study Goal for {date_str}",
            reference_type='DAILY_GOAL',
            reference_id=date_str
        )
        streak_result = cls.record_activity_and_update_streak(
            learner=learner,
            activity_type='DAILY_GOAL',
            now_date=today
        )
        try:
            from learner_app.services.challenge_service import ChallengeService
            ChallengeService.evaluate_and_update_challenges(learner, now_date=today)
        except Exception:
            pass
        return {'transaction': tx, 'awarded': awarded, 'streak': streak_result}

    @classmethod
    def on_course_completed(cls, learner, course):
        """Triggered when a learner reaches 100% course progress."""
        coins = COIN_REWARDS.get('COURSE_COMPLETE', 50)
        tx, awarded = cls.award_coins(
            learner=learner,
            transaction_type=CoinTransaction.TransactionType.COURSE_COMPLETE,
            amount=coins,
            description=f"Graduated Course: {course.title}",
            reference_type='COURSE',
            reference_id=str(course.id)
        )
        return {'transaction': tx, 'awarded': awarded}

    # -------------------------------------------------------------
    # Summary & Analytics
    # -------------------------------------------------------------

    @classmethod
    def get_rewards_summary(cls, learner):
        """
        Comprehensive data payload for Learner Rewards page and Dashboard widget.
        """
        profile, _ = LearnerProfile.objects.get_or_create(user=learner)
        streak, _ = LearningStreak.objects.get_or_create(learner=learner)
        today = timezone.now().date()

        # Coin totals
        current_balance = profile.coin_balance
        total_earned = (
            CoinTransaction.objects.filter(learner=learner, amount__gt=0)
            .aggregate(total=Sum('amount'))['total'] or 0
        )

        # Streak metrics
        current_streak = streak.current_streak_days
        longest_streak = streak.longest_streak_days
        total_active_days = streak.total_active_days
        is_active_today = (streak.last_active_date == today)

        # Evaluate streak status display
        diff = (today - streak.last_active_date).days if streak.last_active_date else 999
        streak_at_risk = (not is_active_today and diff == 1)
        streak_broken = (diff > 1)
        display_streak = current_streak if (is_active_today or diff <= 1) else 0

        # Milestone progression
        awarded_milestones = {
            a.milestone_days: a
            for a in StreakMilestoneAward.objects.filter(learner=learner)
        }

        milestones_data = []
        next_milestone = None

        for days, info in sorted(STREAK_MILESTONES.items()):
            is_achieved = days in awarded_milestones
            award_record = awarded_milestones.get(days)

            # Progress toward milestone (bounded 0 to 100)
            if is_achieved:
                progress_pct = 100.0
            else:
                progress_pct = min(100.0, round((current_streak / days) * 100.0, 1))

            milestone_item = {
                'days': days,
                'title': info['title'],
                'coins': info['coins'],
                'badge': info['badge'],
                'color': info['color'],
                'description': info['description'],
                'is_achieved': is_achieved,
                'awarded_at': award_record.awarded_at if award_record else None,
                'progress_pct': progress_pct,
                'days_remaining': max(0, days - current_streak)
            }
            milestones_data.append(milestone_item)

            if not is_achieved and next_milestone is None:
                next_milestone = milestone_item

        # Recent 30-day activity map
        calendar_days = []
        thirty_days_ago = today - timedelta(days=29)
        active_dates = set(
            StreakActivityLog.objects.filter(
                learner=learner,
                activity_date__gte=thirty_days_ago,
                activity_date__lte=today
            ).values_list('activity_date', flat=True)
        )

        for i in range(30):
            day_d = thirty_days_ago + timedelta(days=i)
            calendar_days.append({
                'date': day_d.isoformat(),
                'day_num': day_d.day,
                'day_name': day_d.strftime('%a'),
                'is_today': (day_d == today),
                'is_active': (day_d in active_dates),
            })

        # Recent transactions
        recent_transactions = (
            CoinTransaction.objects.filter(learner=learner)
            .order_by('-created_at')[:25]
        )

        return {
            'current_balance': current_balance,
            'total_earned': total_earned,
            'current_streak': current_streak,
            'display_streak': display_streak,
            'longest_streak': longest_streak,
            'total_active_days': total_active_days,
            'is_active_today': is_active_today,
            'streak_at_risk': streak_at_risk,
            'streak_broken': streak_broken,
            'milestones': milestones_data,
            'next_milestone': next_milestone,
            'calendar_days': calendar_days,
            'recent_transactions': recent_transactions,
            'coin_rewards_config': COIN_REWARDS,
        }
