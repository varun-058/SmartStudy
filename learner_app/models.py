import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.apps import apps
from django.core.exceptions import ValidationError
from datetime import timedelta

class LearnerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learner_profile')
    daily_study_goal_minutes = models.PositiveIntegerField(default=30)
    is_portfolio_public = models.BooleanField(default=False, help_text="Make your learning portfolio publicly viewable")
    show_certificates_public = models.BooleanField(default=True)
    show_projects_public = models.BooleanField(default=True)
    show_skills_public = models.BooleanField(default=True)
    show_achievements_public = models.BooleanField(default=True)
    location = models.CharField(max_length=150, blank=True, default='', help_text="City, Country")
    education = models.CharField(max_length=200, blank=True, default='', help_text="e.g. B.S. in Computer Science")
    area_of_interest = models.CharField(max_length=200, blank=True, default='', help_text="Primary area of interest e.g. Full-Stack Development, Data Science")
    skills = models.CharField(max_length=500, blank=True, default='', help_text="Comma-separated skill tags e.g. Python, Django, SQL")
    interests = models.ManyToManyField('admin_app.Category', blank=True, related_name='interested_learners')
    website_url = models.URLField(blank=True, default='', help_text="Personal website or portfolio URL")
    github_url = models.URLField(blank=True, default='', help_text="GitHub profile URL")
    linkedin_url = models.URLField(blank=True, default='', help_text="LinkedIn profile URL")
    featured_courses = models.ManyToManyField('instructor_app.Course', blank=True, related_name='featured_in_learner_portfolios', help_text="Specific completed courses chosen for public showcase (empty = show all completed)")
    total_study_time_seconds = models.PositiveIntegerField(default=0)
    completed_courses_count = models.PositiveIntegerField(default=0)
    reputational_points = models.PositiveIntegerField(default=100)
    coin_balance = models.PositiveIntegerField(default=0, help_text="Virtual coin balance earned through genuine learning")
    
    # Sprint 5: Progression & Level System
    xp = models.PositiveIntegerField(default=0, help_text="Total earned experience points")
    level = models.PositiveIntegerField(default=1, help_text="Current mastery level")
    opt_in_leaderboard = models.BooleanField(default=True, help_text="Participate in community leaderboards")
    
    # Sprint 5: Learning Reminders Preferences
    notify_daily_goals = models.BooleanField(default=True)
    notify_due_revisions = models.BooleanField(default=True)
    notify_streak_saver = models.BooleanField(default=True)
    notify_achievements = models.BooleanField(default=True)
    notify_course_milestones = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def skills_list(self):
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(',') if s.strip()]

    def get_completed_courses(self):
        """Returns actual completed courses for this learner."""
        from instructor_app.models import Course
        return Course.objects.filter(enrollments__learner=self.user, enrollments__completed=True).distinct().order_by('-enrollments__completed_at', '-enrollments__enrolled_at')

    def get_completed_enrollments(self):
        """Returns actual completed enrollment records."""
        return self.user.enrollments.filter(completed=True).select_related('course', 'course__instructor').order_by('-completed_at', '-enrolled_at')

    def get_earned_certificates(self):
        """Returns actual earned certificates."""
        return self.user.certificates.filter(is_revoked=False).select_related('course', 'course__instructor').order_by('-issued_at')

    def total_study_hours(self):
        return round(self.total_study_time_seconds / 3600.0, 1)

    def get_level_info(self):
        """Calculates current level progress and XP required for next level."""
        # Level threshold formula: Threshold(L) = 100 * (L - 1)^1.5
        current_threshold = int(100 * ((self.level - 1) ** 1.5))
        next_threshold = int(100 * (self.level ** 1.5))
        level_xp_range = max(1, next_threshold - current_threshold)
        xp_in_level = max(0, self.xp - current_threshold)
        progress_pct = min(100.0, round((xp_in_level / level_xp_range) * 100, 1))
        return {
            'level': self.level,
            'xp': self.xp,
            'current_threshold': current_threshold,
            'next_threshold': next_threshold,
            'xp_needed': max(0, next_threshold - self.xp),
            'progress_percentage': progress_pct,
        }

    def __str__(self):
        return f"Learner: {self.user.get_full_display_name()} (Lv.{self.level})"


class Enrollment(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class PaymentStatus(models.TextChoices):
        FREE = 'FREE', 'Free Enrollment'
        PAID = 'PAID', 'Paid'
        PENDING = 'PENDING', 'Payment Pending'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.FREE)
    transaction_reference = models.CharField(max_length=100, blank=True, default='')
    progress_percentage = models.FloatField(default=0.0)
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(default=timezone.now)
    last_accessed_lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    class Meta:
        unique_together = ('learner', 'course')
        ordering = ['-last_accessed_at']

    def update_progress(self):
        total_lessons = self.course.total_lessons(published_only=True)
        if total_lessons == 0:
            self.progress_percentage = 0.0
            if self.completed:
                self.completed = False
                self.status = self.Status.ACTIVE
                self.completed_at = None
            self.save(update_fields=['progress_percentage', 'completed', 'status', 'completed_at', 'last_accessed_at'])
            return 0.0
        
        completed_lessons = LessonProgress.objects.filter(
            learner=self.learner,
            lesson__module__course=self.course,
            lesson__is_published=True,
            is_completed=True
        ).count()
        
        pct = round((completed_lessons / total_lessons) * 100.0, 1)
        self.progress_percentage = min(100.0, pct)
        if self.progress_percentage >= 100.0:
            if not self.completed:
                self.completed = True
                self.status = self.Status.COMPLETED
                self.completed_at = timezone.now()
        else:
            if self.completed:
                self.completed = False
                self.status = self.Status.ACTIVE
                self.completed_at = None
        self.last_accessed_at = timezone.now()
        self.save(update_fields=['progress_percentage', 'completed', 'status', 'completed_at', 'last_accessed_at'])

        if self.completed:
            try:
                from .services.community_service import CommunityService
                CommunityService.issue_course_certificate(self.learner, self.course)
            except Exception:
                pass
            try:
                from .services.reward_service import RewardService
                RewardService.on_course_completed(self.learner, self.course)
            except Exception:
                pass
            try:
                from .services.achievement_engine import AchievementService
                AchievementService.evaluate_learner_achievements(self.learner)
            except Exception:
                pass
        return self.progress_percentage

    @property
    def completed_lessons_count(self):
        return LessonProgress.objects.filter(
            learner=self.learner,
            lesson__module__course=self.course,
            lesson__is_published=True,
            is_completed=True
        ).count()

    @property
    def total_lessons_count(self):
        return self.course.total_lessons(published_only=True)

    @property
    def remaining_lessons_count(self):
        return max(0, self.total_lessons_count - self.completed_lessons_count)

    @property
    def is_started(self):
        return self.completed_lessons_count > 0 or self.last_accessed_lesson_id is not None

    def get_continue_lesson(self):
        # 1. If last_accessed_lesson is published and not completed, resume there
        if self.last_accessed_lesson and self.last_accessed_lesson.is_published:
            lp = LessonProgress.objects.filter(learner=self.learner, lesson=self.last_accessed_lesson).first()
            if not lp or not lp.is_completed:
                return self.last_accessed_lesson

        # 2. Otherwise find the first incomplete published lesson
        all_published = list(self.course.published_lessons())
        if not all_published:
            return None

        completed_ids = set(LessonProgress.objects.filter(
            learner=self.learner,
            lesson__in=all_published,
            is_completed=True
        ).values_list('lesson_id', flat=True))

        for les in all_published:
            if les.id not in completed_ids:
                return les

        return all_published[0] if all_published else None

    def __str__(self):
        return f"{self.learner.username} enrolled in {self.course.title}"


class LessonProgress(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_progresses')
    lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.CASCADE, related_name='progresses')
    is_completed = models.BooleanField(default=False)
    intro_challenge_attempted = models.BooleanField(default=False)
    intro_challenge_answer = models.TextField(blank=True, default='')
    last_video_position_seconds = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('learner', 'lesson')

    def mark_as_completed(self):
        self.is_completed = True
        self.completed_at = timezone.now()
        self.last_accessed_at = timezone.now()
        self.save(update_fields=['is_completed', 'completed_at', 'last_accessed_at', 'updated_at'])
        # Trigger enrollment progress recalculation
        enrollment = Enrollment.objects.filter(
            learner=self.learner,
            course=self.lesson.module.course
        ).first()
        if enrollment:
            enrollment.update_progress()

    def mark_as_incomplete(self):
        self.is_completed = False
        self.completed_at = None
        self.last_accessed_at = timezone.now()
        self.save(update_fields=['is_completed', 'completed_at', 'last_accessed_at', 'updated_at'])
        # Trigger enrollment progress recalculation
        enrollment = Enrollment.objects.filter(
            learner=self.learner,
            course=self.lesson.module.course
        ).first()
        if enrollment:
            enrollment.update_progress()

    def __str__(self):
        return f"{self.learner.username} - {self.lesson.title} (Completed: {self.is_completed})"


class ExerciseAttempt(models.Model):
    class AttemptStatus(models.TextChoices):
        EVALUATED = 'EVALUATED', 'Evaluated'
        PENDING_REVIEW = 'PENDING_REVIEW', 'Pending Instructor Review'
        GRADED = 'GRADED', 'Graded by Instructor'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='exercise_attempts')
    exercise = models.ForeignKey('instructor_app.Exercise', on_delete=models.CASCADE, related_name='attempts')
    is_initial_attempt = models.BooleanField(default=True, help_text="Separates early intuition from final worked solution")
    attempt_number = models.PositiveIntegerField(default=1)
    is_retry = models.BooleanField(default=False)
    submitted_answer = models.TextField(help_text="Code, selected option, or written explanation")
    is_correct = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=AttemptStatus.choices, default=AttemptStatus.EVALUATED)
    hints_viewed = models.PositiveIntegerField(default=0)
    score = models.PositiveIntegerField(default=0)
    response_time_seconds = models.FloatField(default=0.0)
    feedback = models.TextField(blank=True, default='')
    rubric_breakdown = models.JSONField(default=dict, blank=True)
    test_case_results = models.JSONField(default=list, blank=True)
    execution_stdout = models.TextField(blank=True, default='')
    execution_stderr = models.TextField(blank=True, default='')
    understanding_delta = models.CharField(max_length=50, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.learner.username} attempt #{self.attempt_number} on {self.exercise.title} (Correct: {self.is_correct})"


class LearnByTryingAttempt(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learn_by_trying_attempts')
    lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.CASCADE, related_name='learn_by_trying_attempts')
    initial_prediction = models.TextField()
    initial_feedback = models.TextField(blank=True, default='')
    initial_submitted_at = models.DateTimeField(auto_now_add=True)
    explanation_unlocked = models.BooleanField(default=False)
    followup_answer = models.TextField(blank=True, default='')
    followup_feedback = models.TextField(blank=True, default='')
    followup_submitted_at = models.DateTimeField(null=True, blank=True)
    understanding_improved = models.BooleanField(default=False)
    comparison_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('learner', 'lesson')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.learner.username} LearnByTrying on {self.lesson.title}"


# --- ENGINE 2: MEMORY ENGINE (Spaced Revision & Memory Engine) ---

class RevisionCard(models.Model):
    class State(models.TextChoices):
        NEW = 'NEW', 'New Concept'
        LEARNING = 'LEARNING', 'In Learning'
        REVIEW = 'REVIEW', 'Due for Review'
        MASTERED = 'MASTERED', 'Mastered'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='revision_cards')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='revision_cards')
    concept_title = models.CharField(max_length=255)
    prompt_question = models.TextField()
    expected_answer = models.TextField()
    code_snippet = models.TextField(blank=True, default='')
    
    # SM-2 Mathematical Parameters
    repetitions = models.PositiveIntegerField(default=0)
    interval_days = models.PositiveIntegerField(default=1)
    ease_factor = models.FloatField(default=2.50)  # Standard SM-2 starting EF
    state = models.CharField(max_length=20, choices=State.choices, default=State.NEW)
    
    next_review_date = models.DateField(default=timezone.now)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['next_review_date', 'id']

    def apply_sm2_review(self, quality, review_date=None):
        """
        Standard SuperMemo-2 (SM-2) spaced repetition algorithm.
        Supports:
            - Numerical quality: 0-5
            - Response rating string: 'AGAIN', 'HARD', 'GOOD', 'EASY'
        """
        now = review_date or timezone.now().date()
        
        # Normalize rating
        if isinstance(quality, str):
            mapping = {'AGAIN': 1, 'HARD': 3, 'GOOD': 4, 'EASY': 5}
            quality_num = mapping.get(quality.upper(), 4)
        else:
            quality_num = max(0, min(5, int(quality)))

        if quality_num >= 3:
            # Successful recall
            if self.repetitions == 0:
                self.interval_days = 1
            elif self.repetitions == 1:
                self.interval_days = 6
            else:
                self.interval_days = int(round(self.interval_days * self.ease_factor))
            
            self.repetitions += 1
            if self.repetitions >= 5:
                self.state = self.State.MASTERED
            else:
                self.state = self.State.REVIEW
        else:
            # Failed recall ('Again' / 0-2) -> Reset repetitions
            self.repetitions = 0
            self.interval_days = 1
            self.state = self.State.LEARNING

        # Update Ease Factor
        # EF' = EF + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        new_ef = self.ease_factor + (0.1 - (5 - quality_num) * (0.08 + (5 - quality_num) * 0.02))
        self.ease_factor = max(1.30, round(new_ef, 2))
        
        self.next_review_date = now + timedelta(days=self.interval_days)
        self.last_reviewed_at = timezone.now()
        self.save()

    def __str__(self):
        return f"{self.learner.username} Card: {self.concept_title} (Due: {self.next_review_date})"


class FlashcardDeck(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    course = models.ForeignKey(
        'instructor_app.Course',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='flashcard_decks'
    )
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_flashcard_decks'
    )
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Flashcard(models.Model):
    deck = models.ForeignKey(FlashcardDeck, on_delete=models.CASCADE, related_name='cards', null=True, blank=True)
    course = models.ForeignKey(
        'instructor_app.Course',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='course_flashcards'
    )
    module = models.ForeignKey(
        'instructor_app.CourseModule',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='module_flashcards'
    )
    lesson = models.ForeignKey(
        'instructor_app.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lesson_flashcards'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='authored_flashcards'
    )
    topic = models.CharField(max_length=150, blank=True, default='')
    front = models.TextField(help_text="Question, concept prompt, or front face")
    back = models.TextField(help_text="Answer, explanation, or back face")
    code_snippet = models.TextField(blank=True, default='')
    hint = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        title = self.deck.title if self.deck else (self.course.title if self.course else 'Personal')
        return f"Card in {title}: {self.front[:40]}"

    @property
    def question(self):
        return self.front

    @question.setter
    def question(self, value):
        self.front = value

    @property
    def answer(self):
        return self.back

    @answer.setter
    def answer(self, value):
        self.back = value

    @property
    def instructor(self):
        if self.course and self.course.instructor:
            return self.course.instructor
        if self.created_by and hasattr(self.created_by, 'is_instructor_user') and self.created_by.is_instructor_user():
            return self.created_by
        return None

    def is_personal(self):
        """True if personal to a learner and not part of an instructor course."""
        if not self.course:
            return True
        if self.created_by and self.course and self.created_by != self.course.instructor:
            if not self.created_by.is_instructor_user() and not self.created_by.is_admin_user():
                return True
        return False

    def is_visible_to(self, user):
        """Validates visibility according to course enrollment and ownership."""
        if not user or not user.is_authenticated:
            return False
        if user.is_admin_user():
            return True
        if self.created_by_id == user.id:
            return True
        if self.course and self.course.instructor_id == user.id:
            return True
        if self.course and not self.is_personal():
            return self.course.enrollments.filter(learner=user).exists()
        return False

    def save(self, *args, **kwargs):
        if self.deck and not self.course:
            self.course = self.deck.course
        if self.deck and not self.created_by:
            self.created_by = self.deck.creator
        if not self.deck and self.course and self.created_by:
            default_deck, _ = FlashcardDeck.objects.get_or_create(
                course=self.course,
                creator=self.created_by,
                defaults={'title': f"{self.course.title} Flashcards", 'is_public': True}
            )
            self.deck = default_deck
        super().save(*args, **kwargs)


class FlashcardProgress(models.Model):
    class RecallRating(models.TextChoices):
        AGAIN = 'AGAIN', 'Again (Could not remember)'
        HARD = 'HARD', 'Hard (Remembered with difficulty)'
        GOOD = 'GOOD', 'Good (Remembered correctly)'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='flashcard_progresses')
    flashcard = models.ForeignKey(Flashcard, on_delete=models.CASCADE, related_name='progresses')
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    next_review_at = models.DateTimeField(default=timezone.now, db_index=True)
    successful_reviews = models.PositiveIntegerField(default=0)
    last_rating = models.CharField(max_length=20, choices=RecallRating.choices, blank=True, default='')
    interval_minutes = models.PositiveIntegerField(default=1440)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('learner', 'flashcard')
        ordering = ['next_review_at', 'id']

    def __str__(self):
        return f"{self.learner.username} -> Flashcard #{self.flashcard_id} (Due: {self.next_review_at})"

    def apply_rating(self, rating: str, review_time=None):
        """
        Spaced Revision Scheduling:
        - AGAIN: 10 minutes (due sooner, resets interval to 10 min)
        - HARD: 1 day (1440 minutes) on first success, 1.2x on subsequent
        - GOOD: 3 days (4320 minutes) on first success, 6 days (8640 min) on second, 1.8x thereafter
        """
        now = review_time or timezone.now()
        self.last_reviewed_at = now
        norm_rating = (rating or 'GOOD').upper()
        if norm_rating not in dict(self.RecallRating.choices):
            norm_rating = self.RecallRating.GOOD
        self.last_rating = norm_rating

        if norm_rating == self.RecallRating.AGAIN:
            self.interval_minutes = 10
            self.next_review_at = now + timedelta(minutes=10)
        elif norm_rating == self.RecallRating.HARD:
            self.successful_reviews += 1
            if self.successful_reviews <= 1:
                self.interval_minutes = 1440
            else:
                self.interval_minutes = max(1440, int(round(self.interval_minutes * 1.2)))
            self.next_review_at = now + timedelta(minutes=self.interval_minutes)
        elif norm_rating == self.RecallRating.GOOD:
            self.successful_reviews += 1
            if self.successful_reviews == 1:
                self.interval_minutes = 3 * 1440
            elif self.successful_reviews == 2:
                self.interval_minutes = 6 * 1440
            else:
                self.interval_minutes = max(3 * 1440, int(round(self.interval_minutes * 1.8)))
            self.next_review_at = now + timedelta(minutes=self.interval_minutes)

        self.save()
        return self


class FlashcardReview(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='flashcard_reviews')
    flashcard = models.ForeignKey(Flashcard, on_delete=models.CASCADE, related_name='reviews')
    rating = models.CharField(max_length=20, choices=FlashcardProgress.RecallRating.choices)
    reviewed_at = models.DateTimeField(auto_now_add=True)
    next_review_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-reviewed_at']

    def __str__(self):
        return f"{self.learner.username} reviewed Flashcard #{self.flashcard_id}: {self.rating} ({self.reviewed_at})"


class RevisionItem(models.Model):
    class OriginType(models.TextChoices):
        LESSON = 'LESSON', 'Course Lesson Concept'
        EXERCISE = 'EXERCISE', 'Practice Exercise'
        QUIZ = 'QUIZ', 'Quiz Question'
        CONCEPT = 'CONCEPT', 'Core Theory Concept'
        INSTRUCTOR_FLASHCARD = 'INSTRUCTOR_FLASHCARD', 'Instructor Flashcard'
        LEARNER_FLASHCARD = 'LEARNER_FLASHCARD', 'Learner Flashcard'

    class ItemType(models.TextChoices):
        FLASHCARD = 'FLASHCARD', 'Flashcard Recall'
        MCQ = 'MCQ', 'Multiple Choice Question'
        SHORT_ANSWER = 'SHORT_ANSWER', 'Short Answer Recall'
        PREDICT_OUTPUT = 'PREDICT_OUTPUT', 'Code Prediction'
        EXPLAIN_ANSWER = 'EXPLAIN_ANSWER', 'Concept Explanation'
        DEBUG_ERROR = 'DEBUG_ERROR', 'Error Identification'

    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='revision_items')
    module = models.ForeignKey('instructor_app.CourseModule', on_delete=models.SET_NULL, null=True, blank=True, related_name='revision_items')
    lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.SET_NULL, null=True, blank=True, related_name='revision_items')
    exercise = models.ForeignKey('instructor_app.Exercise', on_delete=models.SET_NULL, null=True, blank=True, related_name='revision_items')
    flashcard = models.ForeignKey(Flashcard, on_delete=models.SET_NULL, null=True, blank=True, related_name='revision_items')
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='custom_revision_items')

    origin_type = models.CharField(max_length=30, choices=OriginType.choices, default=OriginType.CONCEPT)
    item_type = models.CharField(max_length=30, choices=ItemType.choices, default=ItemType.FLASHCARD)
    title = models.CharField(max_length=255)
    prompt = models.TextField()
    answer = models.TextField()
    options_json = models.TextField(blank=True, default='[]')
    code_snippet = models.TextField(blank=True, default='')
    explanation = models.TextField(blank=True, default='')
    difficulty = models.CharField(max_length=20, default='MEDIUM')
    topic_tag = models.CharField(max_length=100, db_index=True, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['course', 'id']

    def __str__(self):
        return f"[{self.get_origin_type_display()}] {self.title}"

    def get_safe_render_data(self):
        """Returns safe rendering payload stripping the answer before learner attempts recall."""
        import json
        options = []
        if self.options_json:
            try:
                options = json.loads(self.options_json)
            except Exception:
                options = []
        return {
            'id': self.id,
            'title': self.title,
            'origin_type': self.origin_type,
            'item_type': self.item_type,
            'prompt': self.prompt,
            'options': options,
            'code_snippet': self.code_snippet,
            'difficulty': self.difficulty,
            'topic_tag': self.topic_tag,
        }


class RevisionSchedule(models.Model):
    class ResponseRating(models.TextChoices):
        AGAIN = 'AGAIN', 'Again (Complete Blackout)'
        HARD = 'HARD', 'Hard (Difficult Recall)'
        GOOD = 'GOOD', 'Good (Standard Recall)'
        EASY = 'EASY', 'Easy (Effortless Recall)'

    class State(models.TextChoices):
        NEW = 'NEW', 'New Concept'
        LEARNING = 'LEARNING', 'In Learning / Again'
        REVIEW = 'REVIEW', 'Due for Spaced Review'
        MASTERED = 'MASTERED', 'Estimated Mastered'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='revision_schedules')
    revision_item = models.ForeignKey(RevisionItem, on_delete=models.CASCADE, related_name='schedules')
    state = models.CharField(max_length=20, choices=State.choices, default=State.NEW, db_index=True)
    
    repetitions = models.PositiveIntegerField(default=0)
    interval_days = models.PositiveIntegerField(default=1)
    ease_factor = models.FloatField(default=2.50)
    difficulty_rating = models.FloatField(default=0.3)
    stability = models.FloatField(default=1.0)
    
    successful_recalls = models.PositiveIntegerField(default=0)
    failed_recalls = models.PositiveIntegerField(default=0)
    
    previous_review_date = models.DateField(null=True, blank=True)
    next_review_date = models.DateField(default=timezone.now, db_index=True)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    last_response = models.CharField(max_length=20, choices=ResponseRating.choices, blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('learner', 'revision_item')
        ordering = ['next_review_date', 'id']

    def __str__(self):
        return f"{self.learner.username} -> {self.revision_item.title} (Due: {self.next_review_date})"

    def apply_sm2_review(self, response_rating: str, review_date=None):
        """
        Deterministic SM-2 Spaced Repetition calculation for 4-button response:
        - AGAIN: reset repetitions to 0, interval 1 day, reduce EF by 0.20, state=LEARNING.
        - HARD: repetitions advances by 1, interval = max(1, interval * 1.2), reduce EF by 0.15, state=REVIEW.
        - GOOD: standard SM-2 interval progression (1 -> 6 -> interval * EF), EF stable, state=REVIEW/MASTERED.
        - EASY: rapid interval progression (4 -> interval * EF * 1.3), EF increases by 0.10, state=REVIEW/MASTERED.
        """
        now = review_date or timezone.now().date()
        rating = (response_rating or 'GOOD').upper()
        self.previous_review_date = now
        self.last_response = rating

        if rating == self.ResponseRating.AGAIN:
            self.repetitions = 0
            self.interval_days = 1
            self.ease_factor = max(1.30, round(self.ease_factor - 0.20, 2))
            self.failed_recalls += 1
            self.state = self.State.LEARNING

        elif rating == self.ResponseRating.HARD:
            self.successful_recalls += 1
            if self.repetitions == 0:
                self.interval_days = 1
            else:
                self.interval_days = max(1, int(round(self.interval_days * 1.2)))
            self.repetitions += 1
            self.ease_factor = max(1.30, round(self.ease_factor - 0.15, 2))
            self.state = self.State.REVIEW

        elif rating == self.ResponseRating.GOOD:
            self.successful_recalls += 1
            if self.repetitions == 0:
                self.interval_days = 1
            elif self.repetitions == 1:
                self.interval_days = 6
            else:
                self.interval_days = max(1, int(round(self.interval_days * self.ease_factor)))
            self.repetitions += 1
            # EF stays steady on Good (delta 0.0)
            if self.repetitions >= 5:
                self.state = self.State.MASTERED
            else:
                self.state = self.State.REVIEW

        elif rating == self.ResponseRating.EASY:
            self.successful_recalls += 1
            if self.repetitions == 0:
                self.interval_days = 4
            elif self.repetitions == 1:
                self.interval_days = 8
            else:
                self.interval_days = max(1, int(round(self.interval_days * self.ease_factor * 1.3)))
            self.repetitions += 1
            self.ease_factor = round(self.ease_factor + 0.10, 2)
            if self.repetitions >= 4:
                self.state = self.State.MASTERED
            else:
                self.state = self.State.REVIEW

        self.next_review_date = now + timedelta(days=self.interval_days)
        self.last_reviewed_at = timezone.now()
        self.save()

        # Synchronize corresponding RevisionCard if present
        RevisionCard.objects.filter(
            learner=self.learner,
            course=self.revision_item.course,
            concept_title=self.revision_item.title
        ).update(
            repetitions=self.repetitions,
            interval_days=self.interval_days,
            ease_factor=self.ease_factor,
            state=RevisionCard.State.MASTERED if self.state == self.State.MASTERED else RevisionCard.State.REVIEW,
            next_review_date=self.next_review_date,
            last_reviewed_at=self.last_reviewed_at
        )


class RevisionSession(models.Model):
    class SessionType(models.TextChoices):
        DAILY_REVIEW = 'DAILY_REVIEW', 'Daily Spaced Review'
        MICRO_CHALLENGE = 'MICRO_CHALLENGE', 'Rapid 3-Minute Micro-Challenge'
        TOPIC_FOCUS = 'TOPIC_FOCUS', 'Targeted Topic Practice'
        DECK_REVIEW = 'DECK_REVIEW', 'Flashcard Deck Review'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='revision_sessions')
    session_type = models.CharField(max_length=30, choices=SessionType.choices, default=SessionType.DAILY_REVIEW)
    course = models.ForeignKey('instructor_app.Course', on_delete=models.SET_NULL, null=True, blank=True, related_name='revision_sessions')
    items_total = models.PositiveIntegerField(default=0)
    items_completed = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    incorrect_count = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    summary_stats_json = models.TextField(blank=True, default='{}')

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.learner.username} Session {self.id} ({self.get_session_type_display()})"

    def calculate_stats(self):
        import json
        total = self.items_completed
        acc = round((self.correct_count / total * 100), 1) if total > 0 else 0.0
        duration_sec = int((self.completed_at - self.started_at).total_seconds()) if self.completed_at else 0
        stats = {
            'items_completed': self.items_completed,
            'items_total': self.items_total,
            'correct_count': self.correct_count,
            'incorrect_count': self.incorrect_count,
            'accuracy_percentage': acc,
            'duration_seconds': duration_sec,
        }
        self.summary_stats_json = json.dumps(stats)
        return stats


class RevisionAttempt(models.Model):
    schedule = models.ForeignKey(RevisionSchedule, on_delete=models.CASCADE, related_name='attempts')
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='revision_attempts')
    revision_item = models.ForeignKey(RevisionItem, on_delete=models.CASCADE, related_name='attempts')
    session = models.ForeignKey(RevisionSession, on_delete=models.SET_NULL, null=True, blank=True, related_name='attempts')
    response_rating = models.CharField(max_length=20, choices=RevisionSchedule.ResponseRating.choices)
    quality_score = models.PositiveSmallIntegerField(default=3)
    is_correct = models.BooleanField(default=True)
    response_time_seconds = models.PositiveIntegerField(default=0)
    provided_answer = models.TextField(blank=True, default='')
    scheduled_interval_before = models.PositiveIntegerField(default=1)
    scheduled_interval_after = models.PositiveIntegerField(default=1)
    ease_factor_before = models.FloatField(default=2.50)
    ease_factor_after = models.FloatField(default=2.50)
    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-reviewed_at']

    def __str__(self):
        return f"{self.learner.username} attempt on {self.revision_item.title} -> {self.response_rating}"


class TopicMastery(models.Model):
    class Level(models.TextChoices):
        NOVICE = 'NOVICE', 'Novice (0-39%)'
        DEVELOPING = 'DEVELOPING', 'Developing (40-69%)'
        PROFICIENT = 'PROFICIENT', 'Proficient (70-84%)'
        ADVANCED = 'ADVANCED', 'Advanced Mastery (85-100%)'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='topic_masteries')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='topic_masteries')
    topic_name = models.CharField(max_length=100, db_index=True)
    mastery_score = models.FloatField(default=0.0, help_text="Estimated learning indicator 0-100%")
    confidence_score = models.FloatField(default=0.0, help_text="Statistical confidence 0.0-1.0 based on sample size and recency")
    total_attempts = models.PositiveIntegerField(default=0)
    successful_attempts = models.PositiveIntegerField(default=0)
    failed_attempts = models.PositiveIntegerField(default=0)
    recent_accuracy = models.FloatField(default=0.0)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    estimated_decay_date = models.DateField(null=True, blank=True)
    status_level = models.CharField(max_length=20, choices=Level.choices, default=Level.NOVICE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('learner', 'course', 'topic_name')
        ordering = ['course', 'topic_name']

    def __str__(self):
        return f"{self.learner.username} - {self.topic_name}: {self.mastery_score}% ({self.status_level})"


# --- ENGINE 3: MOTIVATION & LEARNING HABITS ENGINE ---

class StreakActivityLog(models.Model):
    class ActivityType(models.TextChoices):
        LESSON_COMPLETION = 'LESSON_COMPLETION', 'Lesson Completed'
        PRACTICE_SUBMISSION = 'PRACTICE_SUBMISSION', 'Practice Exercise Completed'
        REVISION_SESSION = 'REVISION_SESSION', 'Spaced Revision Session Completed'
        ASSIGNMENT_COMPLETION = 'ASSIGNMENT_COMPLETION', 'Assignment Completed'
        STUDY_SESSION = 'STUDY_SESSION', 'Structured Study Session'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='streak_logs')
    activity_type = models.CharField(max_length=40, choices=ActivityType.choices, default=ActivityType.LESSON_COMPLETION)
    activity_date = models.DateField(db_index=True)
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    points_earned = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-activity_date', '-created_at']

    def __str__(self):
        return f"{self.learner.username} {self.activity_type} on {self.activity_date}"


class LearningStreak(models.Model):
    learner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='streak')
    current_streak_days = models.PositiveIntegerField(default=0)
    longest_streak_days = models.PositiveIntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)
    total_active_days = models.PositiveIntegerField(default=0)

    @property
    def is_active_today(self):
        return self.last_active_date == timezone.now().date()

    @property
    def display_streak(self):
        """Current streak counting today or yesterday. If more than 1 day missed, streak is 0 until renewed."""
        if not self.last_active_date:
            return 0
        today = timezone.now().date()
        diff = (today - self.last_active_date).days
        if diff <= 1:
            return self.current_streak_days
        return 0

    def record_meaningful_activity(self, activity_type='GENERAL', reference_id=None, now_date=None, points=0):
        """
        Increments streak ONLY for genuine qualifying learning activities:
        - Completing a lesson
        - Completing a practice exercise
        - Completing a revision session
        - Completing an assignment/study session
        
        Timezone-aware date handling.
        Prevents multiple activities on the same day from falsely inflating streak.
        Maintains consecutive days, resets to 1 if a full day was missed.
        """
        today = now_date or timezone.now().date()

        # Log qualifying activity
        StreakActivityLog.objects.create(
            learner=self.learner,
            activity_type=activity_type,
            activity_date=today,
            reference_id=reference_id,
            points_earned=points
        )

        if self.last_active_date == today:
            # Already active today -> maintain current streak without duplicate increment
            return self.current_streak_days

        if self.last_active_date == today - timedelta(days=1):
            # Consecutive day!
            self.current_streak_days += 1
        else:
            # First day ever or missed at least one full calendar day -> reset to 1
            self.current_streak_days = 1

        if self.current_streak_days > self.longest_streak_days:
            self.longest_streak_days = self.current_streak_days

        self.total_active_days += 1
        self.last_active_date = today
        self.save()
        return self.current_streak_days

    def get_weekly_activity(self, start_date=None):
        """Returns 7-day activity map for streak visualizer."""
        ref_date = start_date or timezone.now().date()
        week_start = ref_date - timedelta(days=ref_date.weekday())  # Monday
        active_dates = set(
            StreakActivityLog.objects.filter(
                learner=self.learner,
                activity_date__gte=week_start,
                activity_date__lte=week_start + timedelta(days=6)
            ).values_list('activity_date', flat=True)
        )
        days = []
        for i in range(7):
            d = week_start + timedelta(days=i)
            days.append({
                'date': d.isoformat(),
                'day_name': d.strftime('%a'),
                'is_active': d in active_dates,
                'is_today': d == ref_date,
            })
        return days

    def __str__(self):
        return f"{self.learner.username} Streak: {self.current_streak_days} days (Max: {self.longest_streak_days})"


class StudyGoal(models.Model):
    class GoalType(models.TextChoices):
        BALANCED = 'BALANCED', 'Balanced Daily Learning'
        DAILY_TIME = 'DAILY_TIME', 'Study Duration Focus'
        DAILY_LESSONS = 'DAILY_LESSONS', 'Curriculum Progress Focus'
        DAILY_PRACTICE = 'DAILY_PRACTICE', 'Problem Solving Focus'
        REVISION_BURST = 'REVISION_BURST', 'Knowledge Retention Focus'
        COURSE_FINISHER = 'COURSE_FINISHER', 'Course Target Completion'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='study_goals')
    goal_type = models.CharField(max_length=30, choices=GoalType.choices, default=GoalType.BALANCED)
    target_daily_minutes = models.PositiveIntegerField(default=30)
    target_weekly_days = models.PositiveIntegerField(default=5)
    target_daily_lessons = models.PositiveIntegerField(default=1)
    target_daily_exercises = models.PositiveIntegerField(default=2)
    target_daily_revisions = models.PositiveIntegerField(default=5)
    target_course = models.ForeignKey('instructor_app.Course', on_delete=models.SET_NULL, null=True, blank=True)
    target_completion_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_daily_progress(self, target_date=None):
        """Calculates actual completed learning activities for today against target."""
        today = target_date or timezone.now().date()
        LessonProgress = apps.get_model('learner_app', 'LessonProgress')
        ExerciseAttempt = apps.get_model('learner_app', 'ExerciseAttempt')
        RevisionAttempt = apps.get_model('learner_app', 'RevisionAttempt')
        StudySession = apps.get_model('learner_app', 'StudySession')
        
        lessons_done = LessonProgress.objects.filter(
            learner=self.learner, completed_at__date=today, is_completed=True
        ).count()
        exercises_done = ExerciseAttempt.objects.filter(
            learner=self.learner, created_at__date=today, is_correct=True
        ).count()
        revisions_done = RevisionAttempt.objects.filter(
            learner=self.learner, reviewed_at__date=today
        ).count()
        study_seconds = sum(
            StudySession.objects.filter(learner=self.learner, started_at__date=today)
            .values_list('duration_seconds', flat=True)
        )
        study_mins = int(study_seconds / 60)

        mins_pct = min(100.0, round((study_mins / max(1, self.target_daily_minutes)) * 100, 1))
        lessons_pct = min(100.0, round((lessons_done / max(1, self.target_daily_lessons)) * 100, 1))
        overall_pct = min(100.0, round((mins_pct + lessons_pct) / 2, 1))

        return {
            'date': today.isoformat(),
            'actual_minutes': study_mins,
            'target_minutes': self.target_daily_minutes,
            'actual_lessons': lessons_done,
            'target_lessons': self.target_daily_lessons,
            'actual_exercises': exercises_done,
            'target_exercises': self.target_daily_exercises,
            'actual_revisions': revisions_done,
            'target_revisions': self.target_daily_revisions,
            'progress_percentage': overall_pct,
            'is_goal_met': overall_pct >= 100.0,
        }

    def __str__(self):
        return f"{self.learner.username} Goal: {self.target_daily_minutes} mins/day ({self.goal_type})"


class DailyStudyGoal(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_study_goals')
    date = models.DateField(db_index=True)
    target_study_minutes = models.PositiveIntegerField(default=30)
    target_lessons = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('learner', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.learner.username} - {self.date}: {self.target_study_minutes}m, {self.target_lessons} lessons"

    def get_progress(self):
        """Calculates actual progress for this day using real database records."""
        LessonProgress = apps.get_model('learner_app', 'LessonProgress')
        lessons_done = LessonProgress.objects.filter(
            learner=self.learner,
            completed_at__date=self.date,
            is_completed=True
        ).count()

        StudySession = apps.get_model('learner_app', 'StudySession')
        sessions = StudySession.objects.filter(
            learner=self.learner,
            started_at__date=self.date
        )
        total_seconds = sum(s.get_duration_seconds() for s in sessions)
        actual_minutes = int(total_seconds / 60)

        StudyTask = apps.get_model('learner_app', 'StudyTask')
        tasks_done = StudyTask.objects.filter(
            learner=self.learner,
            completed_at__date=self.date,
            is_completed=True
        ).count()

        time_pct = min(100.0, round((actual_minutes / max(1, self.target_study_minutes)) * 100, 1))
        lessons_pct = min(100.0, round((lessons_done / max(1, self.target_lessons)) * 100, 1))
        overall_pct = min(100.0, round((time_pct + lessons_pct) / 2, 1))
        is_met = (actual_minutes >= self.target_study_minutes) and (lessons_done >= self.target_lessons)

        if is_met:
            try:
                from .services.reward_service import RewardService
                RewardService.on_daily_goal_completed(self.learner, target_date=self.date)
            except Exception:
                pass

        return {
            'date': self.date.isoformat(),
            'target_study_minutes': self.target_study_minutes,
            'actual_study_minutes': actual_minutes,
            'time_percentage': time_pct,
            'study_time_percentage': time_pct,
            'study_time_met': actual_minutes >= self.target_study_minutes,
            'target_lessons': self.target_lessons,
            'actual_lessons': lessons_done,
            'lessons_percentage': lessons_pct,
            'lessons_met': lessons_done >= self.target_lessons,
            'tasks_completed': tasks_done,
            'overall_percentage': overall_pct,
            'is_goal_met': is_met,
            'all_targets_met': is_met,
        }


class CustomMilestone(models.Model):
    class Metric(models.TextChoices):
        LESSONS_COMPLETED = 'LESSONS_COMPLETED', 'Lessons Completed'
        EXERCISES_SOLVED = 'EXERCISES_SOLVED', 'Exercises Solved'
        STREAK_DAYS = 'STREAK_DAYS', 'Consecutive Streak Days'
        HOURS_STUDIED = 'HOURS_STUDIED', 'Hours Studied'
        REVISIONS_DONE = 'REVISIONS_DONE', 'Spaced Revisions Completed'
        COURSES_COMPLETED = 'COURSES_COMPLETED', 'Courses Finished'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='custom_milestones')
    title = models.CharField(max_length=200)
    target_metric = models.CharField(max_length=50, choices=Metric.choices, default=Metric.LESSONS_COMPLETED)
    target_value = models.PositiveIntegerField(default=10)
    current_value = models.PositiveIntegerField(default=0)
    deadline = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['deadline', 'id']

    def update_progress(self):
        """Refreshes milestone progress based on actual user activity."""
        if self.target_metric == self.Metric.LESSONS_COMPLETED:
            LessonProgress = apps.get_model('learner_app', 'LessonProgress')
            val = LessonProgress.objects.filter(learner=self.learner, is_completed=True).count()
        elif self.target_metric == self.Metric.EXERCISES_SOLVED:
            ExerciseAttempt = apps.get_model('learner_app', 'ExerciseAttempt')
            val = ExerciseAttempt.objects.filter(learner=self.learner, is_correct=True).count()
        elif self.target_metric == self.Metric.STREAK_DAYS:
            val = getattr(self.learner.streak, 'current_streak_days', 0) if hasattr(self.learner, 'streak') else 0
        elif self.target_metric == self.Metric.REVISIONS_DONE:
            RevisionAttempt = apps.get_model('learner_app', 'RevisionAttempt')
            val = RevisionAttempt.objects.filter(learner=self.learner).count()
        elif self.target_metric == self.Metric.COURSES_COMPLETED:
            Enrollment = apps.get_model('learner_app', 'Enrollment')
            val = Enrollment.objects.filter(learner=self.learner, completed=True).count()
        elif self.target_metric == self.Metric.HOURS_STUDIED:
            val = int(self.learner.learner_profile.total_study_time_seconds / 3600)
        else:
            val = self.current_value

        self.current_value = val
        if self.current_value >= self.target_value and not self.is_completed:
            self.is_completed = True
            self.completed_at = timezone.now()
        self.save()
        return self.current_value

    def __str__(self):
        return f"{self.learner.username} Milestone: {self.title} ({self.current_value}/{self.target_value})"


class PointsTransaction(models.Model):
    class TransactionType(models.TextChoices):
        ACHIEVEMENT_AWARD = 'ACHIEVEMENT_AWARD', 'Achievement Unlocked'
        LESSON_COMPLETE = 'LESSON_COMPLETE', 'Lesson Completed'
        EXERCISE_PASS = 'EXERCISE_PASS', 'Practice Exercise Passed'
        REVISION_SESSION = 'REVISION_SESSION', 'Spaced Revision Session Completed'
        STREAK_BONUS = 'STREAK_BONUS', 'Daily Streak Bonus'
        DAILY_GOAL_MET = 'DAILY_GOAL_MET', 'Daily Goal Met'
        LEVEL_UP_BONUS = 'LEVEL_UP_BONUS', 'Level Progression Bonus'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='point_transactions')
    points = models.IntegerField(help_text="Points earned or deducted")
    transaction_type = models.CharField(max_length=50, choices=TransactionType.choices)
    description = models.CharField(max_length=255)
    reference_id = models.CharField(max_length=100, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.learner.username}: {self.points:+d} pts ({self.transaction_type})"


class CoinTransaction(models.Model):
    class TransactionType(models.TextChoices):
        LESSON_COMPLETE = 'LESSON_COMPLETE', 'Lesson Completed'
        QUIZ_COMPLETE = 'QUIZ_COMPLETE', 'Quiz Completed'
        QUIZ_PASS = 'QUIZ_PASS', 'Quiz Passed'
        ASSIGNMENT_COMPLETE = 'ASSIGNMENT_COMPLETE', 'Assignment Completed'
        DAILY_GOAL_MET = 'DAILY_GOAL_MET', 'Daily Study Goal Met'
        COURSE_COMPLETE = 'COURSE_COMPLETE', 'Course Completed'
        STREAK_MILESTONE = 'STREAK_MILESTONE', 'Streak Milestone Reward'
        ACHIEVEMENT_AWARD = 'ACHIEVEMENT_AWARD', 'Achievement Unlocked'
        PERK_REDEMPTION = 'PERK_REDEMPTION', 'Perk Unlocked / Redeemed'
        CHALLENGE_REWARD = 'CHALLENGE_REWARD', 'Learning Challenge Completed'
        ADMIN_ADJUSTMENT = 'ADMIN_ADJUSTMENT', 'Admin Adjustment'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='coin_transactions')
    amount = models.IntegerField(help_text="Coins earned (+) or adjusted (-)")
    transaction_type = models.CharField(max_length=50, choices=TransactionType.choices)
    description = models.CharField(max_length=255)
    reference_type = models.CharField(max_length=50, blank=True, default='', db_index=True)
    reference_id = models.CharField(max_length=100, blank=True, default='', db_index=True)
    balance_after = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['learner', 'reference_type', 'reference_id']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f"{self.learner.username}: {self.amount:+d} coins ({self.transaction_type})"


class StreakMilestoneAward(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='streak_milestone_awards')
    milestone_days = models.PositiveIntegerField(help_text="Consecutive days achieved (e.g. 3, 7, 14, 30, 60, 100)")
    coins_awarded = models.PositiveIntegerField(default=0)
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('learner', 'milestone_days')
        ordering = ['milestone_days']

    def __str__(self):
        return f"{self.learner.username} - {self.milestone_days} Day Streak Milestone"



class Achievement(models.Model):
    class Category(models.TextChoices):
        LEARNING = 'LEARNING', 'Learning'
        QUIZ = 'QUIZ', 'Quiz'
        COURSE = 'COURSE', 'Course'
        CONSISTENCY = 'CONSISTENCY', 'Consistency'
        OTHER = 'OTHER', 'Other'

    class Code(models.TextChoices):
        # 1. Learning Achievements
        FIRST_LESSON = 'FIRST_LESSON', 'First Lesson'
        GETTING_STARTED = 'GETTING_STARTED', 'Getting Started'
        KNOWLEDGE_SEEKER = 'KNOWLEDGE_SEEKER', 'Knowledge Seeker'
        DEDICATED_LEARNER = 'DEDICATED_LEARNER', 'Dedicated Learner'
        LEARNING_CHAMPION = 'LEARNING_CHAMPION', 'Learning Champion'

        # 2. Quiz Achievements
        FIRST_QUIZ = 'FIRST_QUIZ', 'First Quiz'
        QUIZ_EXPLORER = 'QUIZ_EXPLORER', 'Quiz Explorer'
        QUIZ_MASTER = 'QUIZ_MASTER', 'Quiz Master'
        PERFECT_SCORE = 'PERFECT_SCORE', 'Perfect Score'

        # 3. Course Achievements
        FIRST_COURSE = 'FIRST_COURSE', 'First Course'
        COURSE_EXPLORER = 'COURSE_EXPLORER', 'Course Explorer'
        COURSE_EXPERT = 'COURSE_EXPERT', 'Course Expert'

        # 4. Consistency Achievements
        STREAK_3 = 'STREAK_3', '3-Day Learner'
        STREAK_7 = 'STREAK_7', '7-Day Learner'
        STREAK_30 = 'STREAK_30', '30-Day Learner'
        STREAK_100 = 'STREAK_100', '100-Day Learner'

        # Legacy / Extended Achievements
        CODE_MASTER = 'CODE_MASTER', 'Code Explorer'
        STREAK_14 = 'STREAK_14', 'Fortnight of Focus'
        TEN_REVISIONS = 'TEN_REVISIONS', 'Revision Champion'
        MEMORY_WIZARD = 'MEMORY_WIZARD', 'Memory Wizard'
        WEAK_TOPIC_RECOVERY = 'WEAK_TOPIC_RECOVERY', 'Concept Master'
        COURSE_GRADUATE = 'COURSE_GRADUATE', 'Certified Specialist'
        COMMUNITY_HELPER = 'COMMUNITY_HELPER', 'Community Helper'
        FIRST_PEER_REVIEW = 'FIRST_PEER_REVIEW', 'Collaborator'
        STUDY_PLANNER_PRO = 'STUDY_PLANNER_PRO', 'Organized Mind'

    code = models.CharField(max_length=50, unique=True, db_index=True)
    title = models.CharField(max_length=100)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.LEARNING, db_index=True)
    badge_icon = models.CharField(max_length=50, default='fa-award', help_text="FontAwesome icon class name e.g. fa-book-open, fa-fire")
    badge_color = models.CharField(max_length=20, default='#3b82f6', help_text="Badge theme color hex code")
    unlock_requirement = models.CharField(max_length=200, blank=True, default='', help_text="Plain text requirement e.g. Complete 10 lessons")
    target_metric = models.CharField(max_length=50, blank=True, default='', help_text="Metric key: LESSONS_COMPLETED, QUIZZES_COMPLETED, QUIZZES_PASSED, PERFECT_QUIZ, COURSES_COMPLETED, STREAK_DAYS")
    target_value = models.PositiveIntegerField(default=1, help_text="Target metric threshold to unlock")
    points_reward = models.PositiveIntegerField(default=50, help_text="Experience points (XP) awarded")
    coin_reward = models.PositiveIntegerField(default=0, help_text="Virtual coins awarded on unlock")
    is_active = models.BooleanField(default=True, help_text="Whether this achievement can be earned by learners")
    order = models.PositiveIntegerField(default=0, help_text="Display ordering")
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        ordering = ['category', 'order', 'target_value', 'id']

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title}"


class AchievementRule(models.Model):
    code = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=150)
    metric_name = models.CharField(max_length=50, help_text="e.g. LESSONS_COMPLETED, STREAK_DAYS, REVISIONS_COMPLETED")
    threshold = models.PositiveIntegerField(default=1)
    points_reward = models.PositiveIntegerField(default=50)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Rule {self.code}: {self.metric_name} >= {self.threshold} (+{self.points_reward} pts)"


class StudyTask(models.Model):
    class TaskType(models.TextChoices):
        LESSON = 'LESSON', 'Complete Lesson'
        PRACTICE = 'PRACTICE', 'Solve Exercises'
        REVISION = 'REVISION', 'Spaced Revision Session'
        ASSIGNMENT = 'ASSIGNMENT', 'Course Assignment'
        READING = 'READING', 'Theory Reading'
        CUSTOM = 'CUSTOM', 'Custom Task'

    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='study_tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    task_type = models.CharField(max_length=30, choices=TaskType.choices, default=TaskType.LESSON)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    course = models.ForeignKey('instructor_app.Course', null=True, blank=True, on_delete=models.SET_NULL)
    lesson = models.ForeignKey('instructor_app.Lesson', null=True, blank=True, on_delete=models.SET_NULL)
    scheduled_date = models.DateField(db_index=True)
    due_date = models.DateField(null=True, blank=True, db_index=True)
    estimated_minutes = models.PositiveIntegerField(default=20)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_date', 'id']

    @property
    def status(self):
        return 'Completed' if self.is_completed else 'Pending'

    def save(self, *args, **kwargs):
        if self.due_date and not self.scheduled_date:
            self.scheduled_date = self.due_date
        elif self.scheduled_date and not self.due_date:
            self.due_date = self.scheduled_date
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.learner.username} Task: {self.title} ({self.scheduled_date}) [{self.priority}]"


class StudySession(models.Model):
    class SessionType(models.TextChoices):
        LESSON_STUDY = 'LESSON_STUDY', 'Lesson Content & Reading'
        EXERCISE_PRACTICE = 'EXERCISE_PRACTICE', 'Interactive Practice'
        SPACED_REVISION = 'SPACED_REVISION', 'Spaced Revision Player'
        GENERAL_STUDY = 'GENERAL_STUDY', 'General Study Session'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        PAUSED = 'PAUSED', 'Paused'
        COMPLETED = 'COMPLETED', 'Completed'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='study_sessions')
    task = models.ForeignKey(StudyTask, null=True, blank=True, on_delete=models.SET_NULL, related_name='sessions')
    course = models.ForeignKey('instructor_app.Course', null=True, blank=True, on_delete=models.SET_NULL)
    session_type = models.CharField(max_length=40, choices=SessionType.choices, default=SessionType.GENERAL_STUDY)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED)
    duration_seconds = models.PositiveIntegerField(default=0)
    accumulated_seconds = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    last_resumed_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-started_at']

    def get_duration_seconds(self):
        if self.status == self.Status.COMPLETED:
            return self.duration_seconds
        total = self.accumulated_seconds
        if self.status == self.Status.ACTIVE and self.last_resumed_at:
            elapsed = int((timezone.now() - self.last_resumed_at).total_seconds())
            if elapsed > 0:
                total += elapsed
        return total

    @property
    def duration_minutes(self):
        return int(self.get_duration_seconds() / 60)

    def __str__(self):
        return f"{self.learner.username} Session ({self.duration_minutes} mins, {self.status}) on {self.started_at.date()}"


class LearnerAchievement(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='earned_achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name='award_records')
    unlocked_at = models.DateTimeField(auto_now_add=True)
    coins_awarded = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('learner', 'achievement')
        ordering = ['-unlocked_at']

    def __str__(self):
        return f"{self.learner.username} earned {self.achievement.title}"


class Certificate(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certificates')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='issued_certificates')
    certificate_code = models.CharField(max_length=64, unique=True, default=uuid.uuid4)
    issued_at = models.DateTimeField(auto_now_add=True)
    grade_percentage = models.FloatField(default=100.0)
    is_revoked = models.BooleanField(default=False)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revocation_reason = models.TextField(blank=True, default='')

    class Meta:
        unique_together = ('learner', 'course')
        ordering = ['-issued_at']

    def __str__(self):
        status = "REVOKED" if self.is_revoked else "VALID"
        return f"Certificate {self.certificate_code} ({status}) for {self.learner.username}"

    @property
    def certificate_number(self):
        return self.certificate_code

    @property
    def status(self):
        return "REVOKED" if self.is_revoked else "VALID"

    def revoke(self, reason="", admin_user=None):
        self.is_revoked = True
        self.revocation_reason = reason or "Revoked by platform administrator"
        self.revoked_at = timezone.now()
        self.save(update_fields=['is_revoked', 'revocation_reason', 'revoked_at'])


class CourseReview(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='course_reviews')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(default=5, choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField()
    is_approved = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('learner', 'course')
        ordering = ['-created_at']

    def __str__(self):
        return f"Review ({self.rating}/5) by {self.learner.username} for {self.course.title}"


class Discussion(models.Model):
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='discussions')
    lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.SET_NULL, null=True, blank=True, related_name='discussions')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='discussions_started')
    title = models.CharField(max_length=255)
    content = models.TextField()
    is_solved = models.BooleanField(default=False)
    upvotes = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Discussion: {self.title} by {self.author.username}"

    @property
    def description(self):
        return self.content

    @property
    def replies_count(self):
        return self.replies.count()

    @property
    def is_unanswered(self):
        return self.replies.count() == 0

    @property
    def has_accepted_answer(self):
        return self.replies.filter(is_accepted_answer=True).exists()

    @property
    def accepted_reply(self):
        return self.replies.filter(is_accepted_answer=True).first()

    def can_edit(self, user):
        if not user or not user.is_authenticated:
            return False
        return (user == self.author) or (user == self.course.instructor) or getattr(user, 'is_admin_user', lambda: False)()

    def can_delete(self, user):
        if not user or not user.is_authenticated:
            return False
        return (user == self.author) or (user == self.course.instructor) or getattr(user, 'is_admin_user', lambda: False)()


class DiscussionReply(models.Model):
    discussion = models.ForeignKey(Discussion, on_delete=models.CASCADE, related_name='replies')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='discussion_replies')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='child_replies')
    content = models.TextField()
    is_instructor_answer = models.BooleanField(default=False)
    is_accepted_answer = models.BooleanField(default=False)
    upvotes = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Reply by {self.author.username} on {self.discussion.title}"

    def can_edit(self, user):
        if not user or not user.is_authenticated:
            return False
        return (user == self.author) or (user == self.discussion.course.instructor) or getattr(user, 'is_admin_user', lambda: False)()

    def can_delete(self, user):
        if not user or not user.is_authenticated:
            return False
        return (user == self.author) or (user == self.discussion.course.instructor) or getattr(user, 'is_admin_user', lambda: False)()

    def mark_as_accepted(self, user=None):
        """Marks this reply as accepted answer, unmarking any other accepted reply in the discussion."""
        self.discussion.replies.exclude(id=self.id).filter(is_accepted_answer=True).update(is_accepted_answer=False)
        self.is_accepted_answer = True
        self.save(update_fields=['is_accepted_answer', 'updated_at'])
        self.discussion.is_solved = True
        self.discussion.save(update_fields=['is_solved', 'updated_at'])


class Bookmark(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarks')
    lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.CASCADE)
    note = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('learner', 'lesson')

    def __str__(self):
        return f"Bookmark: {self.learner.username} -> {self.lesson.title}"


class StudyGroup(models.Model):
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='study_groups')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default='')
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_study_groups')
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='study_groups', blank=True)
    max_members = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.course.title})"


class StudyGroupMessage(models.Model):
    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_messages')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Message by {self.author.username} in {self.group.name}"


class Wishlist(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist_items')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('learner', 'course')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.learner.username} wishlisted {self.course.title}"


# =========================================================================
# SPRINT 7: COMMUNITY, PEER LEARNING & LEARNING PORTFOLIO MODELS
# =========================================================================

class DiscussionVote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='discussion_votes')
    discussion = models.ForeignKey(Discussion, on_delete=models.CASCADE, null=True, blank=True, related_name='user_votes')
    reply = models.ForeignKey(DiscussionReply, on_delete=models.CASCADE, null=True, blank=True, related_name='user_votes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'discussion'], condition=models.Q(discussion__isnull=False), name='unique_user_discussion_vote'),
            models.UniqueConstraint(fields=['user', 'reply'], condition=models.Q(reply__isnull=False), name='unique_user_reply_vote'),
        ]

    def __str__(self):
        target = f"Discussion #{self.discussion_id}" if self.discussion else f"Reply #{self.reply_id}"
        return f"{self.user.username} upvoted {target}"


class LearnerProject(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portfolio_projects')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.SET_NULL, null=True, blank=True, related_name='student_projects')
    title = models.CharField(max_length=200)
    description = models.TextField()
    skills_demonstrated = models.CharField(max_length=300, blank=True, default='', help_text="e.g. Django, REST APIs, PostgreSQL")
    project_url = models.URLField(blank=True, default='', help_text="Live demo or hosted deployment URL")
    github_url = models.URLField(blank=True, default='', help_text="Repository or source code link")
    image = models.ImageField(upload_to='portfolio_projects/', null=True, blank=True)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} by {self.learner.username}"


class PeerReviewAssignment(models.Model):
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='peer_review_assignments')
    title = models.CharField(max_length=200)
    instructions = models.TextField()
    rubric_criteria = models.JSONField(default=list, help_text="List of rubric criteria [{name, max_points, description}]")
    reviews_required_per_student = models.PositiveIntegerField(default=2)
    min_word_count = models.PositiveIntegerField(default=50)
    deadline = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.course.title})"


class PeerReviewSubmission(models.Model):
    assignment = models.ForeignKey(PeerReviewAssignment, on_delete=models.CASCADE, related_name='submissions')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='peer_submissions')
    content = models.TextField()
    attachment_url = models.URLField(blank=True, default='')
    submitted_at = models.DateTimeField(auto_now_add=True)
    assigned_reviewers = models.ManyToManyField(settings.AUTH_USER_MODEL, through='PeerReviewEvaluation', related_name='assigned_peer_submissions', blank=True)

    class Meta:
        unique_together = ('assignment', 'author')
        ordering = ['-submitted_at']

    def __str__(self):
        return f"Submission by {self.author.username} for {self.assignment.title}"


class PeerReviewEvaluation(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = 'ASSIGNED', 'Pending Peer Review'
        COMPLETED = 'COMPLETED', 'Completed'
        FLAGGED = 'FLAGGED', 'Flagged / Moderated'

    submission = models.ForeignKey(PeerReviewSubmission, on_delete=models.CASCADE, related_name='evaluations')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='peer_reviews_given')
    score = models.PositiveIntegerField(default=0)
    feedback_text = models.TextField(blank=True, default='')
    rubric_scores = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ASSIGNED)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('submission', 'reviewer')
        ordering = ['-created_at']

    def __str__(self):
        return f"Review by {self.reviewer.username} for {self.submission.author.username} ({self.status})"


class ModuleAssessmentAttempt(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assessment_attempts')
    assessment = models.ForeignKey('instructor_app.ModuleAssessment', on_delete=models.CASCADE, related_name='attempts')
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    passed = models.BooleanField(default=False)
    answers = models.JSONField(default=dict, blank=True)
    feedback = models.TextField(blank=True, default='')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"AssessmentAttempt: {self.learner.username} - {self.assessment.title} ({self.score}%)"

    @property
    def is_passed(self):
        return self.passed


# Alias for backward/forward compatibility
AssessmentSubmission = ModuleAssessmentAttempt


class LessonAssignmentSubmission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        GRADED = 'GRADED', 'Graded'
        CHANGES_REQUESTED = 'CHANGES_REQUESTED', 'Changes Requested'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assignment_submissions')
    lesson = models.ForeignKey('instructor_app.Lesson', on_delete=models.CASCADE, related_name='assignment_submissions')
    submission_text = models.TextField(blank=True, default='')
    attachment_url = models.URLField(blank=True, default='')
    attachment_file = models.FileField(upload_to='assignments/%Y/%m/', null=True, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.SUBMITTED)
    grade = models.PositiveIntegerField(null=True, blank=True, help_text="Grade out of 100")
    instructor_feedback = models.TextField(blank=True, default='')
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ('learner', 'lesson')

    def __str__(self):
        return f"AssignmentSubmission: {self.learner.username} for {self.lesson.title}"

    @property
    def feedback(self):
        return self.instructor_feedback

    @feedback.setter
    def feedback(self, value):
        self.instructor_feedback = value


# --- BASIC QUIZ AND ASSIGNMENT SYSTEM (LEARNER) ---

class QuizAttempt(models.Model):
    quiz = models.ForeignKey('instructor_app.Quiz', on_delete=models.CASCADE, related_name='attempts')
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='quiz_attempts')
    total_marks = models.PositiveIntegerField(default=0)
    marks_obtained = models.PositiveIntegerField(default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    passed = models.BooleanField(default=False)
    correct_count = models.PositiveIntegerField(default=0)
    incorrect_count = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"QuizAttempt: {self.learner.username} - {self.quiz.title} ({self.marks_obtained}/{self.total_marks})"


class QuizAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey('instructor_app.QuizQuestion', on_delete=models.CASCADE, related_name='learner_answers')
    selected_answer = models.CharField(max_length=255, blank=True, default='')
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['question__order', 'id']

    def __str__(self):
        return f"Answer for Q{self.question.order}: {self.selected_answer} ({'Correct' if self.is_correct else 'Incorrect'})"


class AssignmentSubmission(models.Model):
    class Status(models.TextChoices):
        NOT_SUBMITTED = 'Not Submitted', 'Not Submitted'
        SUBMITTED = 'Submitted', 'Submitted'
        REVIEWED = 'Reviewed', 'Reviewed'

    assignment = models.ForeignKey('instructor_app.Assignment', on_delete=models.CASCADE, related_name='submissions')
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assignment_submissions_set')
    submission_text = models.TextField(blank=True, default='', help_text="Learner text response or submission notes")
    file = models.FileField(upload_to='assignment_submissions/%Y/%m/', null=True, blank=True, help_text="Uploaded file (PDF, DOC, DOCX, TXT)")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    marks_obtained = models.PositiveIntegerField(null=True, blank=True)
    instructor_feedback = models.TextField(blank=True, default='')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_submissions_set')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ('assignment', 'learner')

    def __str__(self):
        return f"Submission: {self.learner.username} for {self.assignment.title} ({self.status})"

    @property
    def percentage(self):
        if self.marks_obtained is not None and self.assignment.total_marks > 0:
            return round((self.marks_obtained / self.assignment.total_marks) * 100, 1)
        return None

    @property
    def feedback(self):
        return self.instructor_feedback


class PersonalNote(models.Model):
    """
    Private personal learning notes created by a learner during study.
    Belongs to a learner and course, optionally linked to a specific lesson.
    Strictly private to the owner (never exposed publicly or to other learners/instructors).
    """
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='personal_notes'
    )
    course = models.ForeignKey(
        'instructor_app.Course',
        on_delete=models.CASCADE,
        related_name='personal_notes'
    )
    lesson = models.ForeignKey(
        'instructor_app.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='personal_notes'
    )
    title = models.CharField(max_length=200)
    content = models.TextField(help_text="Personal notes, takeaways, questions, and examples in Markdown format.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['learner', '-updated_at']),
            models.Index(fields=['learner', 'course']),
            models.Index(fields=['learner', 'lesson']),
        ]

    def __str__(self):
        lesson_part = f" - {self.lesson.title}" if self.lesson else ""
        return f"Note: {self.title} ({self.course.title}{lesson_part})"

    def clean(self):
        super().clean()
        if self.lesson_id and self.course_id:
            if hasattr(self.lesson, 'module') and self.lesson.module.course_id != self.course_id:
                raise ValidationError("The selected lesson does not belong to the selected course.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class Payment(models.Model):
    class Status(models.TextChoices):
        CREATED = 'CREATED', 'Order Created'
        PENDING = 'PENDING', 'Payment Pending'
        PAID = 'PAID', 'Paid'
        FAILED = 'FAILED', 'Failed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        REFUNDED = 'REFUNDED', 'Refunded'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments')
    course = models.ForeignKey('instructor_app.Course', on_delete=models.CASCADE, related_name='payments')
    razorpay_order_id = models.CharField(max_length=100, unique=True, db_index=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, default='', db_index=True)
    razorpay_signature = models.CharField(max_length=255, blank=True, default='')
    amount_paise = models.PositiveIntegerField(help_text="Amount in paise (e.g. 49900 for Rs 499.00)")
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATED, db_index=True)
    receipt_number = models.CharField(max_length=50, blank=True, default='', unique=True, null=True)
    failure_reason = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['learner', '-created_at']),
            models.Index(fields=['course', '-created_at']),
            models.Index(fields=['status', '-created_at']),
        ]

    def __str__(self):
        return f"Payment {self.razorpay_order_id} - {self.course.title} ({self.status})"

    @property
    def amount(self):
        from decimal import Decimal
        return Decimal(self.amount_paise) / Decimal(100)

    @property
    def amount_inr(self):
        return round(self.amount_paise / 100.0, 2)


# =============================================================================
# Phase 33: Learner Coins Redemption & Perks System Models
# =============================================================================

class Perk(models.Model):
    """
    Catalog of virtual perks that learners can unlock using SmartStudy coins.
    Categorized into Profile Customization, Interface Themes, and Learning Experience Perks.
    """
    class Category(models.TextChoices):
        PROFILE = 'PROFILE', 'Profile Customization'
        THEME = 'THEME', 'Interface Themes'
        EXPERIENCE = 'EXPERIENCE', 'Learning Experience'

    class PerkType(models.TextChoices):
        PERMANENT = 'PERMANENT', 'Permanent (One-time Unlock)'
        REUSABLE = 'REUSABLE', 'Reusable (Can Be Purchased Multiple Times)'

    class CustomizationSlot(models.TextChoices):
        NONE = 'NONE', 'None / Standalone'
        AVATAR_FRAME = 'AVATAR_FRAME', 'Avatar Frame'
        PROFILE_BG = 'PROFILE_BG', 'Profile Background Style'
        PROFILE_BADGE = 'PROFILE_BADGE', 'Profile Special Badge'
        ACCENT_THEME = 'ACCENT_THEME', 'Interface Accent Theme'
        DASHBOARD_STYLE = 'DASHBOARD_STYLE', 'Dashboard Appearance'
        TIMER_SKIN = 'TIMER_SKIN', 'Study Timer Skin'
        CARD_STYLE = 'CARD_STYLE', 'Progress Card Style'

    code = models.CharField(max_length=64, unique=True, db_index=True, help_text="Unique slug/key, e.g. FRAME_GOLDEN_SCHOLAR")
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default='')
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.PROFILE, db_index=True)
    perk_type = models.CharField(max_length=20, choices=PerkType.choices, default=PerkType.PERMANENT)
    customization_slot = models.CharField(
        max_length=30,
        choices=CustomizationSlot.choices,
        default=CustomizationSlot.NONE,
        help_text="Mutually exclusive slot: only one perk per slot can be active at a time."
    )
    coin_price = models.PositiveIntegerField(default=50, help_text="Virtual coin price to unlock/purchase.")
    icon_class = models.CharField(max_length=64, blank=True, default='fa-gift', help_text="FontAwesome icon class")
    image = models.ImageField(upload_to='perks/images/', null=True, blank=True, help_text="Optional custom preview image")
    preview_css = models.CharField(max_length=255, blank=True, default='', help_text="CSS class or inline styles for live UI rendering")
    accent_color = models.CharField(max_length=32, blank=True, default='#5b4bf5', help_text="Hex accent color if applicable")
    is_active = models.BooleanField(default=True, help_text="When False, cannot be newly purchased/unlocked.")
    order = models.PositiveIntegerField(default=0, help_text="Ordering in catalogue display within category")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'order', 'coin_price', 'name']
        verbose_name = 'Perk'
        verbose_name_plural = 'Perks'

    def __str__(self):
        return f"{self.name} ({self.get_category_display()} - {self.coin_price} coins)"


class LearnerPerk(models.Model):
    """
    Ownership and activation ledger linking a learner to their unlocked perks.
    """
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_perks')
    perk = models.ForeignKey(Perk, on_delete=models.CASCADE, related_name='ownership_records')
    is_active = models.BooleanField(default=False, help_text="Whether this perk is currently equipped/active.")
    purchase_count = models.PositiveIntegerField(default=1, help_text="Number of times purchased (for reusable perks)")
    coins_spent = models.PositiveIntegerField(default=0, help_text="Total coins spent on this perk by this learner")
    unlocked_at = models.DateTimeField(auto_now_add=True)
    last_activated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-unlocked_at']
        unique_together = ('learner', 'perk')
        indexes = [
            models.Index(fields=['learner', 'is_active']),
            models.Index(fields=['learner', 'perk']),
        ]

    def __str__(self):
        status = "Active" if self.is_active else "Unlocked"
        return f"{self.learner.username} - {self.perk.name} ({status})"


# =============================================================================
# Phase 34: Learner Daily & Weekly Learning Challenges Models
# =============================================================================

class LearningChallenge(models.Model):
    """
    Catalog of Daily and Weekly Learning Challenge definitions.
    Configurable by platform administrators with target metrics, targets, and coin rewards.
    """
    class Frequency(models.TextChoices):
        DAILY = 'DAILY', 'Daily Challenge'
        WEEKLY = 'WEEKLY', 'Weekly Challenge'

    class TargetMetric(models.TextChoices):
        LESSONS_COMPLETED = 'LESSONS_COMPLETED', 'Complete Lessons'
        STUDY_MINUTES = 'STUDY_MINUTES', 'Study for Minutes'
        QUIZZES_COMPLETED = 'QUIZZES_COMPLETED', 'Complete Quizzes'
        FLASHCARDS_REVIEWED = 'FLASHCARDS_REVIEWED', 'Complete Flashcard Reviews'
        TASKS_COMPLETED = 'TASKS_COMPLETED', 'Complete Study Planner Tasks'
        STREAK_MAINTAINED = 'STREAK_MAINTAINED', 'Maintain Active Study Streak'

    code = models.CharField(max_length=64, unique=True, db_index=True, help_text="Unique challenge code, e.g. DAILY_2_LESSONS")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, default='')
    frequency = models.CharField(max_length=20, choices=Frequency.choices, default=Frequency.DAILY, db_index=True)
    target_metric = models.CharField(max_length=40, choices=TargetMetric.choices, db_index=True)
    target_value = models.PositiveIntegerField(default=1, help_text="Threshold value to achieve completion (e.g. 2 lessons, 30 mins)")
    coin_reward = models.PositiveIntegerField(default=5, help_text="Configurable virtual coins awarded upon verified completion")
    icon_class = models.CharField(max_length=64, blank=True, default='fa-bullseye', help_text="FontAwesome icon class")
    accent_color = models.CharField(max_length=32, blank=True, default='#5b4bf5', help_text="Hex color theme")
    is_active = models.BooleanField(default=True, help_text="When False, not newly assigned to learners")
    order = models.PositiveIntegerField(default=0, help_text="Display priority order")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['frequency', 'order', 'title']
        verbose_name = 'Learning Challenge'
        verbose_name_plural = 'Learning Challenges'

    def __str__(self):
        return f"[{self.get_frequency_display()}] {self.title} ({self.target_value} {self.target_metric}) - +{self.coin_reward} coins"


class LearnerChallengeProgress(models.Model):
    """
    Tracks an individual learner's assigned challenge, current progress, period boundaries,
    status (PENDING, IN_PROGRESS, COMPLETED), and atomic reward grant.
    """
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='challenge_progresses')
    challenge = models.ForeignKey(LearningChallenge, on_delete=models.CASCADE, related_name='learner_progresses')
    period_start = models.DateField(db_index=True, help_text="Start date of the challenge period (Day date for DAILY, Monday for WEEKLY)")
    period_end = models.DateField(db_index=True, help_text="End/deadline date of the challenge period (inclusive)")
    current_progress = models.PositiveIntegerField(default=0, help_text="Calculated verifiable activity count within this period")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    is_rewarded = models.BooleanField(default=False, db_index=True, help_text="Whether coin reward has been credited to balance")
    completed_at = models.DateTimeField(null=True, blank=True)
    coins_awarded = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-period_start', 'challenge__frequency', 'challenge__order']
        unique_together = ('learner', 'challenge', 'period_start')
        indexes = [
            models.Index(fields=['learner', 'period_start', 'status']),
            models.Index(fields=['learner', 'challenge', 'period_start']),
        ]

    def __str__(self):
        return f"{self.learner.username} - {self.challenge.title} [{self.period_start}] ({self.status}: {self.current_progress}/{self.challenge.target_value})"

    @property
    def progress_percentage(self):
        if not self.challenge.target_value or self.challenge.target_value <= 0:
            return 100.0 if self.status == self.Status.COMPLETED else 0.0
        pct = (self.current_progress / self.challenge.target_value) * 100.0
        return min(100.0, round(pct, 1))









