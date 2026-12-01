from django.contrib import admin
from .models import (
    LearnerProfile, Enrollment, LessonProgress, ExerciseAttempt, LearnByTryingAttempt,
    RevisionCard, StudyGoal, LearningStreak, Achievement, LearnerAchievement,
    Certificate, CourseReview, Discussion, DiscussionReply, Bookmark, StudyGroup,
    StudyGroupMessage, Wishlist,
    FlashcardDeck, Flashcard, RevisionItem, RevisionSchedule, RevisionSession,
    RevisionAttempt, TopicMastery,
    StreakActivityLog, CustomMilestone, PointsTransaction, AchievementRule,
    StudyTask, StudySession,
    DiscussionVote, LearnerProject, PeerReviewAssignment, PeerReviewSubmission, PeerReviewEvaluation,
    ModuleAssessmentAttempt, LessonAssignmentSubmission,
    QuizAttempt, QuizAnswer, AssignmentSubmission, PersonalNote,
    CoinTransaction, StreakMilestoneAward,
    FlashcardProgress, FlashcardReview, DailyStudyGoal,
    Payment, Perk, LearnerPerk, LearningChallenge, LearnerChallengeProgress
)

admin.site.register(CoinTransaction)
admin.site.register(StreakMilestoneAward)
admin.site.register(ModuleAssessmentAttempt)
admin.site.register(LessonAssignmentSubmission)
admin.site.register(QuizAttempt)
admin.site.register(QuizAnswer)
admin.site.register(AssignmentSubmission)

admin.site.register(LearnerProfile)
admin.site.register(Enrollment)
admin.site.register(LessonProgress)
admin.site.register(ExerciseAttempt)
admin.site.register(LearnByTryingAttempt)
admin.site.register(RevisionCard)
admin.site.register(StudyGoal)
admin.site.register(LearningStreak)
admin.site.register(Achievement)
admin.site.register(LearnerAchievement)
admin.site.register(Certificate)
admin.site.register(CourseReview)
admin.site.register(Discussion)
admin.site.register(DiscussionReply)
admin.site.register(Bookmark)
admin.site.register(StudyGroup)
admin.site.register(StudyGroupMessage)
admin.site.register(Wishlist)
admin.site.register(FlashcardDeck)
admin.site.register(Flashcard)
admin.site.register(RevisionItem)
admin.site.register(RevisionSchedule)
admin.site.register(RevisionSession)
admin.site.register(RevisionAttempt)
admin.site.register(TopicMastery)
admin.site.register(StreakActivityLog)
admin.site.register(CustomMilestone)
admin.site.register(PointsTransaction)
admin.site.register(AchievementRule)
admin.site.register(StudyTask)
admin.site.register(StudySession)
admin.site.register(DiscussionVote)
admin.site.register(LearnerProject)
admin.site.register(PeerReviewAssignment)
admin.site.register(PeerReviewSubmission)
admin.site.register(PeerReviewEvaluation)
admin.site.register(FlashcardProgress)
admin.site.register(FlashcardReview)
admin.site.register(DailyStudyGoal)
admin.site.register(Payment)
admin.site.register(Perk)
admin.site.register(LearnerPerk)
admin.site.register(LearningChallenge)
admin.site.register(LearnerChallengeProgress)


@admin.register(PersonalNote)
class PersonalNoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'learner', 'course', 'lesson', 'title', 'created_at', 'updated_at')
    list_filter = ('course', 'created_at')
    search_fields = ('learner__username', 'title')
    readonly_fields = ('created_at', 'updated_at')

