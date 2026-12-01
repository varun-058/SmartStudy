import os
import uuid
import json
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.db.models.signals import post_delete
from django.dispatch import receiver


def course_thumbnail_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"course_thumbnails/{uuid.uuid4().hex}{ext}"


def course_promo_video_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"course_promos/{uuid.uuid4().hex}{ext}"


def lesson_video_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"lesson_videos/{uuid.uuid4().hex}{ext}"


def lesson_resource_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"lesson_resources/{uuid.uuid4().hex}{ext}"


class InstructorProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='instructor_profile')
    headline = models.CharField(max_length=200, help_text="e.g. Senior Software Architect & Data Scientist")
    bio = models.TextField(help_text="Detailed instructor biography and professional background")
    areas_of_expertise = models.CharField(max_length=300, blank=True, default='', help_text="Comma-separated expertise areas e.g. Python, Machine Learning, Web Architecture")
    skills = models.CharField(max_length=300, blank=True, default='', help_text="Comma-separated skills e.g. Django, PyTorch, Cloud Architecture")
    teaching_experience = models.TextField(blank=True, default='', help_text="Summary of teaching and instructional experience")
    website = models.URLField(blank=True, default='')
    github_url = models.URLField(blank=True, default='')
    linkedin_url = models.URLField(blank=True, default='')
    twitter_url = models.URLField(blank=True, default='', help_text="Twitter / X profile link")
    total_students = models.PositiveIntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=5.00)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def expertise_list(self):
        if not self.areas_of_expertise:
            return []
        return [s.strip() for s in self.areas_of_expertise.split(',') if s.strip()]

    def get_authored_courses(self):
        return self.user.courses.all().order_by('-created_at')

    def get_published_courses(self):
        return self.user.courses.filter(status='PUBLISHED').order_by('-created_at')

    def __str__(self):
        return f"Instructor: {self.user.get_full_display_name()}"


class InstructorApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='instructor_application')
    expertise_area = models.CharField(max_length=200)
    experience_years = models.PositiveIntegerField(default=1)
    motivation = models.TextField(help_text="Why do you want to teach on SmartStudy?")
    sample_topic = models.CharField(max_length=200, help_text="Proposed first course or topic")
    portfolio_url = models.URLField(blank=True, default='')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewer_notes = models.TextField(blank=True, default='')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Application by {self.user.username} ({self.status})"


class Course(models.Model):
    class Difficulty(models.TextChoices):
        BEGINNER = 'BEGINNER', 'Beginner'
        INTERMEDIATE = 'INTERMEDIATE', 'Intermediate'
        ADVANCED = 'ADVANCED', 'Advanced'
        ALL_LEVELS = 'ALL_LEVELS', 'All Levels'

    class Language(models.TextChoices):
        ENGLISH = 'en', 'English'
        SPANISH = 'es', 'Spanish'
        FRENCH = 'fr', 'French'
        GERMAN = 'de', 'German'
        MANDARIN = 'zh', 'Mandarin'
        HINDI = 'hi', 'Hindi'

    class AccessType(models.TextChoices):
        FREE = 'FREE', 'Free'
        PAID = 'PAID', 'Paid'
        INVITE_ONLY = 'INVITE_ONLY', 'Invite Only'

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED = 'SUBMITTED', 'Submitted for Review'
        CHANGES_REQUESTED = 'CHANGES_REQUESTED', 'Changes Requested'
        PUBLISHED = 'PUBLISHED', 'Published'
        REJECTED = 'REJECTED', 'Rejected'
        ARCHIVED = 'ARCHIVED', 'Archived'

    instructor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='authored_courses')
    category = models.ForeignKey('admin_app.Category', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    subcategory = models.ForeignKey('admin_app.Subcategory', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    tags = models.ManyToManyField('admin_app.Tag', blank=True, related_name='courses')
    
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    subtitle = models.CharField(max_length=300, blank=True, default='')
    description = models.TextField()
    thumbnail = models.ImageField(upload_to=course_thumbnail_upload_path, null=True, blank=True)
    promo_video_url = models.URLField(blank=True, default='', help_text="Promotional preview video link")
    promo_video_file = models.FileField(upload_to=course_promo_video_upload_path, null=True, blank=True)
    
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER)
    language = models.CharField(max_length=10, choices=Language.choices, default=Language.ENGLISH)
    access_type = models.CharField(max_length=20, choices=AccessType.choices, default=AccessType.FREE)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.DRAFT, db_index=True)
    rejection_reason = models.TextField(blank=True, default='')
    
    is_free = models.BooleanField(default=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    
    learning_outcomes = models.TextField(help_text="One outcome per line (e.g. Master algorithms, Build web apps)", blank=True, default='')
    prerequisites = models.TextField(help_text="One prerequisite per line", blank=True, default='')
    target_audience = models.TextField(blank=True, default='', help_text="One target audience persona per line")
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=1, default=2.0, help_text="Estimated total course completion hours")
    estimated_duration_hours = models.PositiveIntegerField(default=2, help_text="Estimated course duration in hours")
    estimated_duration_minutes = models.PositiveIntegerField(default=0, help_text="Additional estimated minutes (0-59)")
    
    total_enrollments = models.PositiveIntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=5.00)
    review_count = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False, db_index=True)
    
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        if self.subcategory:
            if not self.category:
                raise ValidationError({'subcategory': "A course cannot have a subcategory without a category."})
            if self.subcategory.category_id != self.category_id:
                raise ValidationError({
                    'subcategory': f"The subcategory '{self.subcategory.name}' does not belong to the category '{self.category.name}'."
                })

        # Difficulty Level validation
        valid_difficulties = [d[0] for d in Course.Difficulty.choices]
        if self.difficulty not in valid_difficulties:
            raise ValidationError({'difficulty': "Please choose a valid difficulty level (Beginner, Intermediate, or Advanced)."})

        # Duration validation
        if self.estimated_duration_hours is None or self.estimated_duration_hours < 0:
            raise ValidationError({'estimated_duration_hours': "Estimated duration hours must be non-negative."})
        if self.estimated_duration_minutes is None or self.estimated_duration_minutes < 0 or self.estimated_duration_minutes >= 60:
            raise ValidationError({'estimated_duration_minutes': "Estimated duration minutes must be between 0 and 59."})
        if self.estimated_duration_hours == 0 and self.estimated_duration_minutes == 0:
            raise ValidationError({'estimated_duration_hours': "Total estimated course duration must be greater than zero."})
        if self.estimated_duration_hours > 500:
            raise ValidationError({'estimated_duration_hours': "Estimated duration cannot exceed 500 hours."})

        # Keep estimated_hours decimal synchronized for backwards compatibility
        self.estimated_hours = round(float(self.estimated_duration_hours) + (float(self.estimated_duration_minutes) / 60.0), 1)

    def get_difficulty_explanation(self):
        explanations = {
            self.Difficulty.BEGINNER: "Suitable for learners with little or no prior knowledge.",
            self.Difficulty.INTERMEDIATE: "Suitable for learners who understand the basics.",
            self.Difficulty.ADVANCED: "Suitable for learners with previous experience.",
            self.Difficulty.ALL_LEVELS: "Designed for all skill levels from beginners to advanced practitioners.",
        }
        return explanations.get(self.difficulty, "Suitable for all learners.")

    def get_formatted_duration(self):
        h = self.estimated_duration_hours if self.estimated_duration_hours is not None else 0
        m = self.estimated_duration_minutes if self.estimated_duration_minutes is not None else 0
        if h > 0 and m > 0:
            return f"{h} hour{'s' if h != 1 else ''} {m} minute{'s' if m != 1 else ''}"
        elif h > 0:
            return f"{h} hour{'s' if h != 1 else ''}"
        elif m > 0:
            return f"{m} minute{'s' if m != 1 else ''}"
        return "0 hours"

    def get_duration_display_short(self):
        h = self.estimated_duration_hours if self.estimated_duration_hours is not None else 0
        m = self.estimated_duration_minutes if self.estimated_duration_minutes is not None else 0
        if h > 0 and m > 0:
            return f"{h}h {m}m"
        elif h > 0:
            return f"{h}h"
        elif m > 0:
            return f"{m}m"
        return "—"

    def total_published_modules(self):
        return self.modules.filter(lessons__is_published=True).distinct().count()

    def total_published_lessons(self):
        return Lesson.objects.filter(module__course=self, is_published=True).count()

    def total_video_duration_minutes(self):
        from django.db.models import Sum
        total = Lesson.objects.filter(
            module__course=self,
            is_published=True,
            lesson_type=Lesson.LessonType.VIDEO
        ).aggregate(m=Sum('estimated_duration_minutes'))['m']
        return total or 0

    def get_formatted_video_duration(self):
        mins = self.total_video_duration_minutes()
        if not mins:
            return None
        h, m = divmod(mins, 60)
        if h > 0 and m > 0:
            return f"{h} hr{'s' if h != 1 else ''} {m} min{'s' if m != 1 else ''}"
        elif h > 0:
            return f"{h} hr{'s' if h != 1 else ''}"
        return f"{m} min{'s' if m != 1 else ''}"

    def save(self, *args, **kwargs):
        self.clean()
        if not self.slug:
            base_slug = slugify(self.title) or 'course'
            unique_slug = base_slug
            num = 1
            while Course.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def get_outcomes_list(self):
        return [o.strip() for o in self.learning_outcomes.split('\n') if o.strip()]

    def set_outcomes_list(self, outcomes_list):
        clean = [str(o).strip() for o in outcomes_list if str(o).strip()]
        self.learning_outcomes = '\n'.join(clean)

    def get_prerequisites_list(self):
        return [p.strip() for p in self.prerequisites.split('\n') if p.strip()]

    def set_prerequisites_list(self, prereqs_list):
        clean = [str(p).strip() for p in prereqs_list if str(p).strip()]
        self.prerequisites = '\n'.join(clean)

    def get_target_audience_list(self):
        return [a.strip() for a in self.target_audience.split('\n') if a.strip()]

    def set_target_audience_list(self, audience_list):
        clean = [str(a).strip() for a in audience_list if str(a).strip()]
        self.target_audience = '\n'.join(clean)

    @property
    def has_prerequisites(self):
        prereqs = self.get_prerequisites_list()
        if not prereqs:
            return False
        if len(prereqs) == 1:
            p_lower = prereqs[0].lower()
            if any(phrase in p_lower for phrase in ['no prior', 'no prerequisite', 'none', 'nil', 'no experience required', 'not required']):
                return False
        return True

    def add_prerequisite(self, item_text):
        item = item_text.strip()
        if not item:
            return
        items = self.get_prerequisites_list()
        if item not in items:
            items.append(item)
            self.set_prerequisites_list(items)
            self.save(update_fields=['prerequisites'])

    def remove_prerequisite(self, index_or_text):
        items = self.get_prerequisites_list()
        if isinstance(index_or_text, int):
            if 0 <= index_or_text < len(items):
                items.pop(index_or_text)
                self.set_prerequisites_list(items)
                self.save(update_fields=['prerequisites'])
        elif isinstance(index_or_text, str):
            if index_or_text.strip() in items:
                items.remove(index_or_text.strip())
                self.set_prerequisites_list(items)
                self.save(update_fields=['prerequisites'])

    def add_outcome(self, item_text):
        item = item_text.strip()
        if not item:
            return
        items = self.get_outcomes_list()
        if item not in items:
            items.append(item)
            self.set_outcomes_list(items)
            self.save(update_fields=['learning_outcomes'])

    def remove_outcome(self, index_or_text):
        items = self.get_outcomes_list()
        if isinstance(index_or_text, int):
            if 0 <= index_or_text < len(items):
                items.pop(index_or_text)
                self.set_outcomes_list(items)
                self.save(update_fields=['learning_outcomes'])
        elif isinstance(index_or_text, str):
            if index_or_text.strip() in items:
                items.remove(index_or_text.strip())
                self.set_outcomes_list(items)
                self.save(update_fields=['learning_outcomes'])

    def add_audience(self, item_text):
        item = item_text.strip()
        if not item:
            return
        items = self.get_target_audience_list()
        if item not in items:
            items.append(item)
            self.set_target_audience_list(items)
            self.save(update_fields=['target_audience'])

    def remove_audience(self, index_or_text):
        items = self.get_target_audience_list()
        if isinstance(index_or_text, int):
            if 0 <= index_or_text < len(items):
                items.pop(index_or_text)
                self.set_target_audience_list(items)
                self.save(update_fields=['target_audience'])
        elif isinstance(index_or_text, str):
            if index_or_text.strip() in items:
                items.remove(index_or_text.strip())
                self.set_target_audience_list(items)
                self.save(update_fields=['target_audience'])

    def total_lessons(self, published_only=True):
        qs = Lesson.objects.filter(module__course=self)
        if published_only:
            qs = qs.filter(is_published=True)
        return qs.count()

    def published_lessons(self):
        return Lesson.objects.filter(module__course=self, is_published=True).order_by('module__order', 'order', 'id')

    def __str__(self):
        return self.title


class CourseModule(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.course.title} - Module {self.order}: {self.title}"


class Lesson(models.Model):
    class LessonType(models.TextChoices):
        INTERACTIVE_CONCEPT = 'CONCEPT', 'Interactive Concept & Code'
        VIDEO = 'VIDEO', 'Video Lecture'
        TEXT = 'TEXT', 'Text Explanation'
        PDF = 'PDF', 'PDF Document'
        PRESENTATION = 'PRESENTATION', 'Slide Presentation'
        DOWNLOADABLE = 'DOWNLOADABLE', 'Downloadable Resource'
        ARTICLE = 'ARTICLE', 'Reading & Deep Dive'
        PRACTICE_LAB = 'LAB', 'Hands-on Practice Lab'
        PROJECT = 'PROJECT', 'Mini Project / Assignment'
        QUIZ = 'QUIZ', 'Lesson Quiz'
        ASSIGNMENT = 'ASSIGNMENT', 'Lesson Assignment'

    module = models.ForeignKey(CourseModule, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, blank=True)
    lesson_type = models.CharField(max_length=20, choices=LessonType.choices, default=LessonType.INTERACTIVE_CONCEPT)
    order = models.PositiveIntegerField(default=1)
    
    # Engine 1: Learn by Trying (Introductory Challenge before complete explanation)
    intro_challenge_enabled = models.BooleanField(default=True, help_text="Prompts student to predict/solve before reading explanation")
    intro_challenge_prompt = models.TextField(blank=True, default='', help_text="Initial problem/prediction prompt")
    intro_challenge_code = models.TextField(blank=True, default='', help_text="Code snippet for prediction or debugging")
    intro_challenge_expected_answer = models.CharField(max_length=255, blank=True, default='')
    followup_challenge_prompt = models.TextField(blank=True, default='', help_text="Follow-up challenge to test post-explanation understanding")
    followup_challenge_code = models.TextField(blank=True, default='', help_text="Code snippet for follow-up challenge")
    followup_challenge_expected_answer = models.CharField(max_length=255, blank=True, default='')
    
    # Core Lesson Content
    content = models.TextField(help_text="Detailed explanation, markdown/HTML supported")
    video_url = models.URLField(blank=True, default='', help_text="YouTube, Vimeo, or direct video link")
    video_file = models.FileField(upload_to=lesson_video_upload_path, null=True, blank=True)
    summary_takeaways = models.TextField(blank=True, default='', help_text="Summary and key takeaways")
    
    estimated_duration_minutes = models.PositiveIntegerField(default=15)
    is_published = models.BooleanField(default=True, db_index=True, help_text="Make lesson visible to enrolled learners")
    is_preview = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Allow prospective learners to preview this lesson before enrolling"
    )
    is_revision_eligible = models.BooleanField(
        default=True,
        help_text="Allow automatic spaced revision items to be created from this lesson"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'id']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'lesson'
            unique_slug = base_slug
            num = 1
            while Lesson.objects.filter(module=self.module, slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"M{self.module.order}.L{self.order}: {self.title}"


class LessonResource(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='resources', null=True, blank=True)
    module = models.ForeignKey(CourseModule, on_delete=models.SET_NULL, null=True, blank=True, related_name='resources')
    lesson = models.ForeignKey(Lesson, on_delete=models.SET_NULL, null=True, blank=True, related_name='resources')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='', help_text="Short description of the resource")
    file = models.FileField(upload_to=lesson_resource_upload_path)
    file_name = models.CharField(max_length=255, blank=True, default='')
    file_type = models.CharField(max_length=50, blank=True, default='')
    file_size_bytes = models.BigIntegerField(default=0)
    download_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course', '-created_at']),
            models.Index(fields=['lesson', '-created_at']),
        ]

    def clean(self):
        super().clean()
        if self.lesson and self.module and self.lesson.module != self.module:
            raise ValidationError({'lesson': "The selected lesson does not belong to the selected module."})
        if self.module and self.course and self.module.course != self.course:
            raise ValidationError({'module': "The selected module does not belong to the selected course."})

    def save(self, *args, **kwargs):
        if self.lesson and not self.module:
            self.module = self.lesson.module
        if self.module and not self.course:
            self.course = self.module.course
        elif self.lesson and not self.course:
            self.course = self.lesson.module.course

        if self.file:
            if hasattr(self.file, 'size') and self.file.size:
                self.file_size_bytes = self.file.size
            if hasattr(self.file, 'name') and not self.file_name:
                self.file_name = os.path.basename(self.file.name)
            if self.file_name:
                ext = os.path.splitext(self.file_name)[1].lower()
                self.file_type = ext.replace('.', '')
        super().save(*args, **kwargs)

    @property
    def is_previewable(self):
        ext = (self.file_type or '').lower()
        return ext in {'pdf', 'png', 'jpg', 'jpeg', 'webp', 'gif', 'svg', 'txt', 'md', 'csv', 'json'}

    @property
    def file_icon_class(self):
        ext = (self.file_type or '').lower()
        if ext == 'pdf':
            return 'fa-solid fa-file-pdf'
        elif ext in {'ppt', 'pptx'}:
            return 'fa-solid fa-file-powerpoint'
        elif ext in {'doc', 'docx'}:
            return 'fa-solid fa-file-word'
        elif ext in {'xls', 'xlsx', 'csv'}:
            return 'fa-solid fa-file-excel'
        elif ext in {'zip', 'tar', 'gz', 'rar', '7z'}:
            return 'fa-solid fa-file-zipper'
        elif ext in {'png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'}:
            return 'fa-solid fa-file-image'
        elif ext in {'txt', 'md', 'json'}:
            return 'fa-solid fa-file-lines'
        return 'fa-solid fa-file'

    @property
    def formatted_size(self):
        from django.template.defaultfilters import filesizeformat
        return filesizeformat(self.file_size_bytes)

    def __str__(self):
        return self.title


class Exercise(models.Model):
    class ActivityType(models.TextChoices):
        CODE_RUN = 'CODE', 'Interactive Programming & Testcases'
        PREDICT_OUTPUT = 'PREDICT_OUTPUT', 'Code Output Prediction'
        FIND_ERROR = 'FIND_ERROR', 'Find & Fix The Error'
        DEBUG_ERROR = 'DEBUG_ERROR', 'Debugging Exercise'
        MCQ = 'MCQ', 'Multiple Choice Question'
        TRUE_FALSE = 'TRUE_FALSE', 'True / False Question'
        SHORT_ANSWER = 'SHORT_ANSWER', 'Short Answer Question'
        FILL_BLANKS = 'FILL_BLANKS', 'Fill in the Blanks'
        MATCHING = 'MATCHING', 'Matching Pairs'
        ORDER_STEPS = 'ORDER_STEPS', 'Order the Steps'
        SCENARIO = 'SCENARIO', 'Scenario-Based Question'
        EXPLAIN_ANSWER = 'EXPLAIN_ANSWER', 'Explain Your Answer (Rubric Evaluated)'
        CASE_STUDY = 'CASE_STUDY', 'Case Study Analysis'
        INITIAL_CHALLENGE = 'INITIAL_CHALLENGE', 'Introductory Prediction Challenge'

    class Difficulty(models.TextChoices):
        EASY = 'EASY', 'Easy'
        MEDIUM = 'MEDIUM', 'Medium'
        HARD = 'HARD', 'Hard'

    course = models.ForeignKey(Course, on_delete=models.CASCADE, null=True, blank=True, related_name='exercises')
    module = models.ForeignKey(CourseModule, on_delete=models.CASCADE, null=True, blank=True, related_name='exercises')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, null=True, blank=True, related_name='exercises')
    title = models.CharField(max_length=255)
    activity_type = models.CharField(max_length=25, choices=ActivityType.choices, default=ActivityType.CODE_RUN)
    difficulty = models.CharField(max_length=15, choices=Difficulty.choices, default=Difficulty.MEDIUM)
    prompt = models.TextField(help_text="The exercise instructions or problem question")
    points = models.PositiveIntegerField(default=10)
    
    # Code Specific fields
    starter_code = models.TextField(blank=True, default='', help_text="Initial code skeleton provided to student")
    solution_code = models.TextField(blank=True, default='', help_text="Instructor canonical solution")
    programming_language = models.CharField(max_length=30, default='python', choices=[('python', 'Python 3'), ('javascript', 'JavaScript')])
    input_format = models.TextField(blank=True, default='', help_text="Input data format description")
    output_format = models.TextField(blank=True, default='', help_text="Output data format description")
    time_limit_seconds = models.FloatField(default=2.0)
    memory_limit_mb = models.PositiveIntegerField(default=128)
    
    # Non-code activity data (stored structured JSON or text)
    options_json = models.TextField(blank=True, default='[]', help_text="JSON array of choices for MCQ, Matching pairs, or Steps")
    correct_answer = models.CharField(max_length=255, blank=True, default='', help_text="Exact answer or key for MCQ/Prediction/Blank/TrueFalse")
    evaluation_rules_json = models.TextField(blank=True, default='{}', help_text="Configurable evaluation rules (regex, synonyms, case sensitivity)")
    
    # Engine 1: Guided Learning Progressive Hints (5 Levels)
    hint_1 = models.CharField(max_length=300, blank=True, default='', help_text="Hint 1: General direction")
    hint_2 = models.CharField(max_length=300, blank=True, default='', help_text="Hint 2: Identify relevant concept")
    hint_3 = models.CharField(max_length=300, blank=True, default='', help_text="Hint 3: Highlight likely mistake")
    worked_example = models.TextField(blank=True, default='', help_text="Hint 4: Worked example")
    complete_explanation = models.TextField(blank=True, default='', help_text="Final: Complete explanation & takeaway")
    
    # Engine 1: Explain Your Answer & Debugging
    flawed_solution = models.TextField(blank=True, default='', help_text="Buggy code or flawed reasoning presented to learner")
    correct_reasoning = models.TextField(blank=True, default='', help_text="Canonical reference explanation of mistakes and solution")
    rubric_keywords = models.CharField(max_length=500, blank=True, default='', help_text="Comma-separated concepts or keywords that must appear in explanation")
    rubric_accuracy_weight = models.PositiveIntegerField(default=20)
    rubric_concept_weight = models.PositiveIntegerField(default=20)
    rubric_clarity_weight = models.PositiveIntegerField(default=20)
    rubric_mistake_id_weight = models.PositiveIntegerField(default=20)
    rubric_correction_weight = models.PositiveIntegerField(default=20)
    is_revision_eligible = models.BooleanField(
        default=True,
        help_text="Allow this activity to appear in spaced revision"
    )
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']

    def save(self, *args, **kwargs):
        if self.lesson:
            if not self.module:
                self.module = self.lesson.module
            if not self.course:
                self.course = self.lesson.module.course
        elif self.module and not self.course:
            self.course = self.module.course
        super().save(*args, **kwargs)

    def __str__(self):
        parent = self.lesson.title if self.lesson else (self.module.title if self.module else (self.course.title if self.course else 'Independent'))
        return f"{parent} - Ex {self.order}: {self.title} ({self.get_activity_type_display()})"

    def get_safe_render_data(self):
        """
        Returns safe question rendering data for frontend player.
        SECURITY: Never exposes correct_answer, solution_code,
        complete_explanation, or hidden test cases in initial render.
        """
        options = []
        if self.options_json:
            try:
                options = json.loads(self.options_json)
            except Exception:
                options = []

        sample_tests = [
            {'input': tc.input_data, 'expected': tc.expected_output, 'explanation': tc.explanation}
            for tc in self.test_cases.filter(is_hidden=False)
        ]

        return {
            'id': self.id,
            'title': self.title,
            'activity_type': self.activity_type,
            'difficulty': self.difficulty,
            'points': self.points,
            'prompt': self.prompt,
            'starter_code': self.starter_code,
            'programming_language': self.programming_language,
            'options': options,
            'input_format': self.input_format,
            'output_format': self.output_format,
            'flawed_solution': self.flawed_solution,
            'sample_tests': sample_tests,
            'time_limit_seconds': self.time_limit_seconds,
            'has_hint_1': bool(self.hint_1),
            'has_hint_2': bool(self.hint_2),
            'has_hint_3': bool(self.hint_3),
            'has_worked_example': bool(self.worked_example),
            'has_explanation': bool(self.complete_explanation),
        }


class ExerciseTestCase(models.Model):
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='test_cases')
    input_data = models.TextField(blank=True, default='', help_text="Standard input passed to program")
    expected_output = models.TextField(help_text="Expected standard output")
    explanation = models.TextField(blank=True, default='', help_text="Explanation for failed sample tests")
    is_hidden = models.BooleanField(default=False, help_text="Hidden from student test suite to prevent hardcoding")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"TestCase for {self.exercise.title} (Hidden: {self.is_hidden})"


class CourseAnnouncement(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='announcements')
    instructor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.course.title} - Announcement: {self.title}"


class ModuleAssessment(models.Model):
    module = models.OneToOneField(CourseModule, on_delete=models.CASCADE, related_name='assessment')
    title = models.CharField(max_length=255)
    instructions = models.TextField(blank=True, default='')
    passing_percentage = models.PositiveIntegerField(default=70)
    time_limit_minutes = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Assessment: {self.title} (Module: {self.module.title})"


class CourseReviewHistory(models.Model):
    class ReviewAction(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted for Review'
        PUBLISHED = 'PUBLISHED', 'Approved & Published'
        CHANGES_REQUESTED = 'CHANGES_REQUESTED', 'Modifications Requested'
        REJECTED = 'REJECTED', 'Rejected'
        UNPUBLISHED = 'UNPUBLISHED', 'Unpublished'
        ARCHIVED = 'ARCHIVED', 'Archived'

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='review_history')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=30, choices=ReviewAction.choices)
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.course.title} - {self.action} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"


# --- BASIC QUIZ & ASSIGNMENT SYSTEM ---

class Quiz(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='quizzes')
    lesson = models.ForeignKey(Lesson, on_delete=models.SET_NULL, null=True, blank=True, related_name='quizzes')
    instructor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_quizzes')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    pass_percentage = models.PositiveIntegerField(default=50, help_text="Passing threshold percentage (0-100)")
    allow_retakes = models.BooleanField(default=True, help_text="Allow learners to retake this quiz")
    is_published = models.BooleanField(default=True, help_text="Make quiz visible to enrolled learners")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Quiz: {self.title} ({self.course.title})"

    @property
    def total_marks(self):
        return sum(q.marks for q in self.questions.all()) or 0

    @property
    def question_count(self):
        return self.questions.count()


class QuizQuestion(models.Model):
    class QuestionType(models.TextChoices):
        MCQ = 'MCQ', 'Multiple Choice Question'
        TRUE_FALSE = 'TRUE_FALSE', 'True / False'

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(max_length=20, choices=QuestionType.choices, default=QuestionType.MCQ)
    question_text = models.TextField()
    option_a = models.CharField(max_length=255, blank=True, default='', help_text="Option A")
    option_b = models.CharField(max_length=255, blank=True, default='', help_text="Option B")
    option_c = models.CharField(max_length=255, blank=True, default='', help_text="Option C")
    option_d = models.CharField(max_length=255, blank=True, default='', help_text="Option D")
    correct_answer = models.CharField(max_length=255, help_text="For MCQ: 'A', 'B', 'C', or 'D'. For True/False: 'True' or 'False'.")
    marks = models.PositiveIntegerField(default=1, help_text="Marks assigned for correct answer")
    explanation = models.TextField(blank=True, default='', help_text="Explanation shown after quiz submission")
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"Q{self.order} ({self.question_type}): {self.question_text[:50]}"

    def check_answer(self, user_answer):
        """Validates student answer against correct answer, case-insensitively."""
        if not user_answer:
            return False
        clean_user = str(user_answer).strip().upper()
        clean_correct = str(self.correct_answer).strip().upper()

        if clean_user == clean_correct:
            return True

        # Also support matching full option text for MCQ
        if self.question_type == self.QuestionType.MCQ:
            option_map = {
                'A': (self.option_a or '').strip().upper(),
                'B': (self.option_b or '').strip().upper(),
                'C': (self.option_c or '').strip().upper(),
                'D': (self.option_d or '').strip().upper(),
            }
            # If user submitted the exact option text
            if clean_correct in option_map and option_map[clean_correct] and clean_user == option_map[clean_correct]:
                return True
            # If correct_answer was stored as full option text
            for key, val in option_map.items():
                if val and clean_correct == val and clean_user == key:
                    return True

        return False


class Assignment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='course_assignments')
    lesson = models.ForeignKey(Lesson, on_delete=models.SET_NULL, null=True, blank=True, related_name='course_assignments')
    instructor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_assignments')
    title = models.CharField(max_length=255)
    description = models.TextField(help_text="Assignment instructions and guidelines")
    total_marks = models.PositiveIntegerField(default=100)
    deadline = models.DateTimeField(null=True, blank=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Assignment: {self.title} ({self.course.title})"

    @property
    def submission_count(self):
        return self.submissions.count()



# --- MEDIA CLEANUP SIGNALS ---

@receiver(post_delete, sender=Course)
def cleanup_course_files(sender, instance, **kwargs):
    if instance.thumbnail:
        try:
            instance.thumbnail.delete(save=False)
        except Exception:
            pass
    if instance.promo_video_file:
        try:
            instance.promo_video_file.delete(save=False)
        except Exception:
            pass


@receiver(post_delete, sender=Lesson)
def cleanup_lesson_files(sender, instance, **kwargs):
    if instance.video_file:
        try:
            instance.video_file.delete(save=False)
        except Exception:
            pass


@receiver(post_delete, sender=LessonResource)
def cleanup_resource_files(sender, instance, **kwargs):
    if instance.file:
        try:
            instance.file.delete(save=False)
        except Exception:
            pass

