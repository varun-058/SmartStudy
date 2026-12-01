from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify
from django.utils import timezone

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrator'
        INSTRUCTOR = 'INSTRUCTOR', 'Instructor'
        LEARNER = 'LEARNER', 'Learner'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.LEARNER,
        db_index=True
    )
    email = models.EmailField(unique=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(blank=True, default='')
    phone = models.CharField(max_length=20, blank=True, default='')
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_admin_user(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def is_instructor_user(self):
        return self.role == self.Role.INSTRUCTOR or self.is_admin_user()

    def is_learner_user(self):
        return self.role == self.Role.LEARNER or self.is_admin_user()

    def ensure_roles_and_profiles(self):
        """Ensure admin users possess verified instructor and learner capabilities."""
        if self.is_admin_user() and self.pk:
            from learner_app.models import LearnerProfile, LearningStreak
            from instructor_app.models import InstructorProfile
            LearnerProfile.objects.get_or_create(user=self)
            InstructorProfile.objects.get_or_create(
                user=self,
                defaults={'is_verified': True, 'headline': 'Platform Administrator & Lead Instructor'}
            )
            LearningStreak.objects.get_or_create(learner=self)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_admin_user():
            self.ensure_roles_and_profiles()

    def get_full_display_name(self):
        full_name = self.get_full_name()
        return full_name if full_name else self.username

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class PlatformSettings(models.Model):
    site_name = models.CharField(max_length=100, default='SmartStudy')
    site_tagline = models.CharField(max_length=255, default='Master Practical Skills with Interactive Learning & Spaced Revision')
    contact_email = models.EmailField(default='contact@smartstudy.edu')
    maintenance_mode = models.BooleanField(default=False)
    allow_instructor_registration = models.BooleanField(default=True)
    allow_course_reviews = models.BooleanField(default=True)
    max_upload_size_mb = models.IntegerField(default=50)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Platform Settings'

    def __str__(self):
        return self.site_name

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, default='')
    icon_name = models.CharField(max_length=50, default='book', help_text='Icon identifier e.g. code, terminal, brain, database')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def published_course_count(self):
        return self.courses.filter(status='PUBLISHED').count()

    def total_course_count(self):
        return self.courses.count()

    def __str__(self):
        return self.name


class Subcategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='subcategories')
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, blank=True)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Subcategories'
        ordering = ['name']
        unique_together = ('category', 'name')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def published_course_count(self):
        return self.courses.filter(status='PUBLISHED').count()

    def total_course_count(self):
        return self.courses.count()

    def __str__(self):
        return f"{self.category.name} → {self.name}"


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CertificateTemplate(models.Model):
    title = models.CharField(max_length=100, default='Certificate of Completion')
    issuer_name = models.CharField(max_length=100, default='SmartStudy Academic Committee')
    signature_title = models.CharField(max_length=100, default='Director of Learning')
    signature_image = models.ImageField(upload_to='signatures/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class AuditLog(models.Model):
    class Action(models.TextChoices):
        USER_LOGIN = 'LOGIN', 'User Login'
        USER_REGISTER = 'REGISTER', 'User Registration'
        INSTRUCTOR_APPROVE = 'INSTRUCTOR_APPROVE', 'Instructor Approved'
        INSTRUCTOR_REJECT = 'INSTRUCTOR_REJECT', 'Instructor Rejected'
        COURSE_APPROVE = 'COURSE_APPROVE', 'Course Approved'
        COURSE_REJECT = 'COURSE_REJECT', 'Course Rejected'
        COURSE_PUBLISH = 'COURSE_PUBLISH', 'Course Published'
        COURSE_UNPUBLISH = 'COURSE_UNPUBLISH', 'Course Unpublished'
        SETTINGS_UPDATE = 'SETTINGS_UPDATE', 'Settings Updated'
        MODERATION_ACTION = 'MODERATION_ACTION', 'Content Moderated'

    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_actions')
    action = models.CharField(max_length=30, choices=Action.choices)
    target_repr = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    details = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.action} by {self.actor} at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class ContentModerationReport(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        RESOLVED = 'RESOLVED', 'Resolved / Action Taken'
        DISMISSED = 'DISMISSED', 'Dismissed / No Violation'

    reported_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_submitted')
    content_type_name = models.CharField(max_length=50, help_text='Discussion, Review, or Comment')
    content_id = models.IntegerField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports_reviewed')
    resolution_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Report #{self.id} on {self.content_type_name} ({self.status})"


from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

@receiver(user_logged_in)
def on_user_logged_in_ensure_profiles(sender, request, user, **kwargs):
    if hasattr(user, 'ensure_roles_and_profiles'):
        user.ensure_roles_and_profiles()

