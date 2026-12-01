from django.db import transaction
from ..models import (
    Achievement, LearnerAchievement, LessonProgress, ExerciseAttempt,
    RevisionCard, RevisionAttempt, Certificate, TopicMastery, DiscussionReply,
    PointsTransaction, StudyTask, Enrollment, LearningStreak, CoinTransaction
)
from .level_service import LevelService


ACHIEVEMENT_DEFINITIONS = [
    # -------------------------------------------------------------
    # 1. Learning Achievements
    # -------------------------------------------------------------
    {
        'code': 'FIRST_LESSON',
        'title': 'First Lesson',
        'description': 'Completed your very first lesson on SmartStudy.',
        'category': Achievement.Category.LEARNING,
        'badge_icon': 'fa-book-open',
        'badge_color': '#3b82f6',
        'unlock_requirement': 'Complete 1 lesson',
        'target_metric': 'LESSONS_COMPLETED',
        'target_value': 1,
        'points_reward': 50,
        'coin_reward': 5,
        'order': 1,
    },
    {
        'code': 'GETTING_STARTED',
        'title': 'Getting Started',
        'description': 'Completed 10 lessons across your enrolled courses.',
        'category': Achievement.Category.LEARNING,
        'badge_icon': 'fa-book-bookmark',
        'badge_color': '#0284c7',
        'unlock_requirement': 'Complete 10 lessons',
        'target_metric': 'LESSONS_COMPLETED',
        'target_value': 10,
        'points_reward': 100,
        'coin_reward': 15,
        'order': 2,
    },
    {
        'code': 'KNOWLEDGE_SEEKER',
        'title': 'Knowledge Seeker',
        'description': 'Completed 25 lessons across your enrolled courses.',
        'category': Achievement.Category.LEARNING,
        'badge_icon': 'fa-compass',
        'badge_color': '#0d9488',
        'unlock_requirement': 'Complete 25 lessons',
        'target_metric': 'LESSONS_COMPLETED',
        'target_value': 25,
        'points_reward': 200,
        'coin_reward': 25,
        'order': 3,
    },
    {
        'code': 'DEDICATED_LEARNER',
        'title': 'Dedicated Learner',
        'description': 'Completed 50 lessons on SmartStudy.',
        'category': Achievement.Category.LEARNING,
        'badge_icon': 'fa-graduation-cap',
        'badge_color': '#6366f1',
        'unlock_requirement': 'Complete 50 lessons',
        'target_metric': 'LESSONS_COMPLETED',
        'target_value': 50,
        'points_reward': 350,
        'coin_reward': 50,
        'order': 4,
    },
    {
        'code': 'LEARNING_CHAMPION',
        'title': 'Learning Champion',
        'description': 'Completed 100 lessons on SmartStudy.',
        'category': Achievement.Category.LEARNING,
        'badge_icon': 'fa-crown',
        'badge_color': '#8b5cf6',
        'unlock_requirement': 'Complete 100 lessons',
        'target_metric': 'LESSONS_COMPLETED',
        'target_value': 100,
        'points_reward': 500,
        'coin_reward': 100,
        'order': 5,
    },

    # -------------------------------------------------------------
    # 2. Quiz Achievements
    # -------------------------------------------------------------
    {
        'code': 'FIRST_QUIZ',
        'title': 'First Quiz',
        'description': 'Completed your first quiz on SmartStudy.',
        'category': Achievement.Category.QUIZ,
        'badge_icon': 'fa-circle-question',
        'badge_color': '#f59e0b',
        'unlock_requirement': 'Complete 1 quiz',
        'target_metric': 'QUIZZES_COMPLETED',
        'target_value': 1,
        'points_reward': 50,
        'coin_reward': 10,
        'order': 6,
    },
    {
        'code': 'QUIZ_EXPLORER',
        'title': 'Quiz Explorer',
        'description': 'Completed 5 quizzes.',
        'category': Achievement.Category.QUIZ,
        'badge_icon': 'fa-lightbulb',
        'badge_color': '#d97706',
        'unlock_requirement': 'Complete 5 quizzes',
        'target_metric': 'QUIZZES_COMPLETED',
        'target_value': 5,
        'points_reward': 120,
        'coin_reward': 20,
        'order': 7,
    },
    {
        'code': 'QUIZ_MASTER',
        'title': 'Quiz Master',
        'description': 'Passed 10 quizzes with a passing grade.',
        'category': Achievement.Category.QUIZ,
        'badge_icon': 'fa-brain',
        'badge_color': '#ea580c',
        'unlock_requirement': 'Pass 10 quizzes',
        'target_metric': 'QUIZZES_PASSED',
        'target_value': 10,
        'points_reward': 250,
        'coin_reward': 35,
        'order': 8,
    },
    {
        'code': 'PERFECT_SCORE',
        'title': 'Perfect Score',
        'description': 'Obtained a perfect 100% score on a quiz.',
        'category': Achievement.Category.QUIZ,
        'badge_icon': 'fa-star',
        'badge_color': '#eab308',
        'unlock_requirement': 'Score 100% on a quiz',
        'target_metric': 'PERFECT_QUIZ',
        'target_value': 1,
        'points_reward': 150,
        'coin_reward': 25,
        'order': 9,
    },

    # -------------------------------------------------------------
    # 3. Course Achievements
    # -------------------------------------------------------------
    {
        'code': 'FIRST_COURSE',
        'title': 'First Course',
        'description': 'Completed 100% of your first course curriculum.',
        'category': Achievement.Category.COURSE,
        'badge_icon': 'fa-award',
        'badge_color': '#10b981',
        'unlock_requirement': 'Complete 1 course',
        'target_metric': 'COURSES_COMPLETED',
        'target_value': 1,
        'points_reward': 250,
        'coin_reward': 50,
        'order': 10,
    },
    {
        'code': 'COURSE_EXPLORER',
        'title': 'Course Explorer',
        'description': 'Completed 3 courses.',
        'category': Achievement.Category.COURSE,
        'badge_icon': 'fa-trophy',
        'badge_color': '#059669',
        'unlock_requirement': 'Complete 3 courses',
        'target_metric': 'COURSES_COMPLETED',
        'target_value': 3,
        'points_reward': 400,
        'coin_reward': 75,
        'order': 11,
    },
    {
        'code': 'COURSE_EXPERT',
        'title': 'Course Expert',
        'description': 'Completed 5 courses.',
        'category': Achievement.Category.COURSE,
        'badge_icon': 'fa-gem',
        'badge_color': '#047857',
        'unlock_requirement': 'Complete 5 courses',
        'target_metric': 'COURSES_COMPLETED',
        'target_value': 5,
        'points_reward': 600,
        'coin_reward': 150,
        'order': 12,
    },

    # -------------------------------------------------------------
    # 4. Consistency Achievements
    # -------------------------------------------------------------
    {
        'code': 'STREAK_3',
        'title': '3-Day Learner',
        'description': 'Maintained an active learning streak for 3 consecutive days.',
        'category': Achievement.Category.CONSISTENCY,
        'badge_icon': 'fa-fire',
        'badge_color': '#f97316',
        'unlock_requirement': 'Maintain a 3-day streak',
        'target_metric': 'STREAK_DAYS',
        'target_value': 3,
        'points_reward': 75,
        'coin_reward': 15,
        'order': 13,
    },
    {
        'code': 'STREAK_7',
        'title': '7-Day Learner',
        'description': 'Maintained an active learning streak for 7 consecutive days.',
        'category': Achievement.Category.CONSISTENCY,
        'badge_icon': 'fa-bolt',
        'badge_color': '#e11d48',
        'unlock_requirement': 'Maintain a 7-day streak',
        'target_metric': 'STREAK_DAYS',
        'target_value': 7,
        'points_reward': 200,
        'coin_reward': 30,
        'order': 14,
    },
    {
        'code': 'STREAK_30',
        'title': '30-Day Learner',
        'description': 'Maintained an active learning streak for 30 consecutive days.',
        'category': Achievement.Category.CONSISTENCY,
        'badge_icon': 'fa-shield-halved',
        'badge_color': '#9333ea',
        'unlock_requirement': 'Maintain a 30-day streak',
        'target_metric': 'STREAK_DAYS',
        'target_value': 30,
        'points_reward': 500,
        'coin_reward': 100,
        'order': 15,
    },
    {
        'code': 'STREAK_100',
        'title': '100-Day Learner',
        'description': 'Maintained an active learning streak for 100 consecutive days.',
        'category': Achievement.Category.CONSISTENCY,
        'badge_icon': 'fa-medal',
        'badge_color': '#d97706',
        'unlock_requirement': 'Maintain a 100-day streak',
        'target_metric': 'STREAK_DAYS',
        'target_value': 100,
        'points_reward': 1000,
        'coin_reward': 250,
        'order': 16,
    },
]


class AchievementService:
    """
    Centralized Achievements & Badges Engine:
    - Automated progress evaluation from genuine database records.
    - Transaction-safe unlocking with single-award guarantee.
    - Virtual coin bonus integration via CoinTransaction ledger.
    - Full summary & progress reporting for learner interface and admin portal.
    """

    @classmethod
    def ensure_default_achievements(cls):
        """Initializes or updates standard achievement definitions if missing or incomplete."""
        for defn in ACHIEVEMENT_DEFINITIONS:
            ach, created = Achievement.objects.get_or_create(
                code=defn['code'],
                defaults=defn
            )
            if not created and (not ach.target_metric or not ach.badge_color):
                ach.title = defn['title']
                ach.description = defn['description']
                ach.category = defn['category']
                ach.badge_icon = defn['badge_icon']
                ach.badge_color = defn['badge_color']
                ach.unlock_requirement = defn['unlock_requirement']
                ach.target_metric = defn['target_metric']
                ach.target_value = defn['target_value']
                ach.points_reward = defn['points_reward']
                ach.coin_reward = defn['coin_reward']
                ach.order = defn['order']
                ach.save()

    @classmethod
    def get_learner_metrics(cls, learner):
        """Computes verifiable learning activity counts directly from database tables."""
        from ..models import QuizAttempt

        lessons_completed = LessonProgress.objects.filter(learner=learner, is_completed=True).count()

        # Quiz attempts
        quiz_attempts_qs = QuizAttempt.objects.filter(learner=learner)
        quizzes_completed = quiz_attempts_qs.count()
        quizzes_passed = quiz_attempts_qs.filter(passed=True).count()
        perfect_quizzes = quiz_attempts_qs.filter(percentage__gte=100.0).count()

        courses_completed = Enrollment.objects.filter(learner=learner, completed=True).count()

        streak_days = 0
        from ..models import LearningStreak
        # Try database query first with learner_id to avoid any cached stale one-to-one reverse relationship
        streak_obj = LearningStreak.objects.filter(learner_id=getattr(learner, 'id', None)).first()
        if not streak_obj:
            streak_obj = getattr(learner, 'streak', None)
        if streak_obj:
            streak_days = max(
                getattr(streak_obj, 'current_streak_days', 0),
                getattr(streak_obj, 'longest_streak_days', 0)
            )

        return {
            'LESSONS_COMPLETED': lessons_completed,
            'QUIZZES_COMPLETED': quizzes_completed,
            'QUIZZES_PASSED': quizzes_passed,
            'PERFECT_QUIZ': perfect_quizzes,
            'COURSES_COMPLETED': courses_completed,
            'STREAK_DAYS': streak_days,
        }

    @classmethod
    @transaction.atomic
    def evaluate_learner_achievements(cls, learner):
        """
        Transaction-safe evaluation of all learning achievements.
        Awards badges, creates immutable point/coin transactions, updates XP/levels.
        Ensures each achievement can be earned only once per learner.
        """
        cls.ensure_default_achievements()
        unlocked = []

        metrics = cls.get_learner_metrics(learner)
        active_achievements = Achievement.objects.filter(is_active=True)

        for ach in active_achievements:
            # Check if already earned
            if LearnerAchievement.objects.filter(learner=learner, achievement=ach).exists():
                continue

            target_metric = ach.target_metric
            target_value = ach.target_value or 1
            current_value = metrics.get(target_metric, 0)

            # Check if threshold is reached
            if target_metric and current_value >= target_value:
                la, created = LearnerAchievement.objects.get_or_create(
                    learner=learner,
                    achievement=ach
                )
                if created:
                    # 1. Award XP / Experience Points
                    if ach.points_reward > 0:
                        LevelService.award_points(
                            learner=learner,
                            points=ach.points_reward,
                            transaction_type=PointsTransaction.TransactionType.ACHIEVEMENT_AWARD,
                            description=f"Unlocked Achievement: {ach.title}",
                            reference_id=f"ACH_{ach.code}"
                        )

                    # 2. Award virtual coins via existing CoinTransaction ledger
                    if ach.coin_reward > 0:
                        try:
                            from .reward_service import RewardService
                            RewardService.award_coins(
                                learner=learner,
                                transaction_type=CoinTransaction.TransactionType.ACHIEVEMENT_AWARD,
                                amount=ach.coin_reward,
                                description=f"Achievement Unlocked: {ach.title}",
                                reference_type='ACHIEVEMENT',
                                reference_id=str(ach.code)
                            )
                            la.coins_awarded = ach.coin_reward
                            la.save(update_fields=['coins_awarded'])
                        except Exception:
                            pass

                    unlocked.append(ach)

        # Legacy custom rule evaluation for backward compatibility
        if not unlocked:
            correct_exercises = ExerciseAttempt.objects.filter(learner=learner, is_correct=True).count()
            if correct_exercises >= 5:
                ach = Achievement.objects.filter(code='CODE_MASTER').first()
                if ach and not LearnerAchievement.objects.filter(learner=learner, achievement=ach).exists():
                    LearnerAchievement.objects.create(learner=learner, achievement=ach)
                    unlocked.append(ach)

        return unlocked

    @classmethod
    def get_learner_achievements_summary(cls, learner):
        """
        Comprehensive data payload for Learner Achievements page and Dashboard widget.
        Returns:
        - total_earned: Count of unlocked badges
        - total_available: Total active badges
        - completion_pct: Percentage of badge collection completed
        - categories_data: Grouped categories with progress tracking
        - recently_earned: Latest unlocked badges
        - next_achievements: Closest upcoming locked badges
        - primary_next: Highest progress upcoming badge
        """
        cls.ensure_default_achievements()
        cls.evaluate_learner_achievements(learner)

        achievements = Achievement.objects.filter(is_active=True).order_by('category', 'order', 'target_value')
        earned_records = {
            la.achievement_id: la
            for la in LearnerAchievement.objects.filter(learner=learner).select_related('achievement')
        }

        metrics = cls.get_learner_metrics(learner)

        total_available = achievements.count()
        total_earned = len(earned_records)
        completion_pct = round((total_earned / total_available * 100), 1) if total_available > 0 else 0.0

        categories_map = {
            Achievement.Category.LEARNING: {'label': 'Learning', 'icon': 'fa-book-open', 'achievements': []},
            Achievement.Category.QUIZ: {'label': 'Quizzes', 'icon': 'fa-circle-question', 'achievements': []},
            Achievement.Category.COURSE: {'label': 'Courses', 'icon': 'fa-trophy', 'achievements': []},
            Achievement.Category.CONSISTENCY: {'label': 'Consistency', 'icon': 'fa-fire', 'achievements': []},
            Achievement.Category.OTHER: {'label': 'Special Milestones', 'icon': 'fa-star', 'achievements': []},
        }

        next_achievements = {}

        for ach in achievements:
            cat_key = ach.category
            if cat_key not in categories_map:
                cat_key = Achievement.Category.OTHER

            is_unlocked = ach.id in earned_records
            award_record = earned_records.get(ach.id)
            current_metric_val = metrics.get(ach.target_metric, 0)
            target_val = ach.target_value or 1

            if is_unlocked:
                progress_pct = 100.0
                current_progress = target_val
            else:
                progress_pct = min(100.0, round((current_metric_val / max(1, target_val)) * 100.0, 1))
                current_progress = current_metric_val

                if cat_key not in next_achievements:
                    next_achievements[cat_key] = {
                        'achievement': ach,
                        'current_progress': current_progress,
                        'target_value': target_val,
                        'progress_pct': progress_pct,
                        'remaining': max(0, target_val - current_progress)
                    }

            item = {
                'id': ach.id,
                'code': ach.code,
                'title': ach.title,
                'description': ach.description,
                'category': ach.category,
                'category_display': ach.get_category_display(),
                'badge_icon': ach.badge_icon,
                'badge_color': ach.badge_color,
                'unlock_requirement': ach.unlock_requirement,
                'target_metric': ach.target_metric,
                'target_value': target_val,
                'current_progress': current_progress,
                'progress_pct': progress_pct,
                'points_reward': ach.points_reward,
                'coin_reward': ach.coin_reward,
                'is_unlocked': is_unlocked,
                'unlocked_at': award_record.unlocked_at if award_record else None,
                'coins_awarded': award_record.coins_awarded if award_record else 0,
            }
            categories_map[cat_key]['achievements'].append(item)

        categories_data = []
        for cat_key, cdata in categories_map.items():
            if cdata['achievements']:
                cat_earned = sum(1 for a in cdata['achievements'] if a['is_unlocked'])
                cat_total = len(cdata['achievements'])
                categories_data.append({
                    'key': cat_key,
                    'label': cdata['label'],
                    'icon': cdata['icon'],
                    'earned_count': cat_earned,
                    'total_count': cat_total,
                    'pct': round((cat_earned / cat_total * 100), 1) if cat_total > 0 else 0,
                    'achievements': cdata['achievements']
                })

        recently_earned = (
            LearnerAchievement.objects.filter(learner=learner)
            .select_related('achievement')
            .order_by('-unlocked_at')[:5]
        )

        primary_next = None
        if next_achievements:
            primary_next = max(next_achievements.values(), key=lambda x: x['progress_pct'])

        return {
            'total_available': total_available,
            'total_earned': total_earned,
            'completion_pct': completion_pct,
            'categories_data': categories_data,
            'recently_earned': recently_earned,
            'next_achievements': list(next_achievements.values()),
            'primary_next': primary_next,
        }
