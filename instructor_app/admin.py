from django.contrib import admin
from .models import (
    Course, CourseModule, Lesson, LessonResource, Exercise, ExerciseTestCase,
    ModuleAssessment, CourseReviewHistory, InstructorProfile, InstructorApplication,
    Quiz, QuizQuestion, Assignment, CourseAnnouncement
)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor', 'category', 'subcategory', 'difficulty', 'estimated_duration_hours', 'estimated_duration_minutes', 'status', 'access_type', 'price', 'total_enrollments', 'created_at')
    list_filter = ('status', 'difficulty', 'access_type', 'category', 'created_at')
    search_fields = ('title', 'subtitle', 'description', 'prerequisites', 'learning_outcomes', 'target_audience', 'instructor__username', 'instructor__email')
    prepopulated_fields = {'slug': ('title',)}
    fieldsets = (
        (None, {
            'fields': ('title', 'slug', 'subtitle', 'instructor', 'category', 'subcategory', 'description', 'thumbnail', 'status', 'is_featured')
        }),
        ('Duration & Level', {
            'fields': ('difficulty', 'estimated_duration_hours', 'estimated_duration_minutes', 'estimated_hours'),
            'description': 'Target student skill level and expected learning duration.'
        }),
        ('Prerequisites & Learning Requirements', {
            'fields': ('prerequisites', 'learning_outcomes', 'target_audience'),
            'description': 'Specify prerequisites, what learners will learn, and the target audience persona (one entry per line).'
        }),
        ('Pricing & Access', {
            'fields': ('access_type', 'is_free', 'price', 'language')
        }),
        ('Review & Moderation', {
            'fields': ('rejection_reason', 'published_at'),
            'classes': ('collapse',)
        }),
    )

admin.site.register(CourseModule)
admin.site.register(Lesson)

@admin.register(LessonResource)
class LessonResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'module', 'lesson', 'file_name', 'file_type', 'file_size_bytes', 'download_count', 'created_at')
    list_filter = ('file_type', 'created_at')
    search_fields = ('title', 'description', 'file_name', 'course__title', 'lesson__title')
    raw_id_fields = ('course', 'module', 'lesson')

admin.site.register(Exercise)
admin.site.register(ExerciseTestCase)
admin.site.register(ModuleAssessment)
admin.site.register(CourseReviewHistory)
admin.site.register(InstructorProfile)
admin.site.register(InstructorApplication)
admin.site.register(Quiz)
admin.site.register(QuizQuestion)
admin.site.register(Assignment)
admin.site.register(CourseAnnouncement)
