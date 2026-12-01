from django.conf import settings
from instructor_app.models import InstructorProfile
import json
import uuid
import os
from django.utils.http import url_has_allowed_host_and_scheme
from django.core.paginator import Paginator
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, Http404, HttpResponseForbidden, HttpResponse, FileResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db.models import Q, Count, Prefetch
import mimetypes

from admin_app.models import User, Category, Subcategory, AuditLog, PlatformSettings
from instructor_app.models import Course, CourseModule, Lesson, LessonResource, Exercise, ExerciseTestCase, ModuleAssessment, Quiz, QuizQuestion, Assignment
from instructor_app.services.resource_service import ResourceService
from .models import (
    LearnerProfile, Enrollment, LessonProgress, ExerciseAttempt, LearnByTryingAttempt,
    RevisionCard, StudyGoal, DailyStudyGoal, LearningStreak, Achievement,
    LearnerAchievement, Certificate, CourseReview, Discussion, DiscussionReply, Bookmark,
    StudyGroup, StudyGroupMessage, Wishlist,
    FlashcardDeck, Flashcard, FlashcardProgress, FlashcardReview, RevisionItem, RevisionSchedule, RevisionSession,
    RevisionAttempt, TopicMastery,
    StreakActivityLog, CustomMilestone, PointsTransaction, AchievementRule,
    StudyTask, StudySession,
    DiscussionVote, LearnerProject, PeerReviewAssignment, PeerReviewSubmission, PeerReviewEvaluation,
    ModuleAssessmentAttempt, LessonAssignmentSubmission,
    QuizAttempt, QuizAnswer, AssignmentSubmission, PersonalNote, Payment
)
from .services.code_sandbox import execute_python_code_safely
from .services.rubric_evaluator import evaluate_explanation_with_rubric
from .services.practice_evaluator import PracticeEvaluator
from .services.adaptive_learning import AdaptiveLearningService
from .services.analytics_service import PerformanceAnalyticsService
from .services.spaced_revision import SpacedRevisionService
from .services.revision_generator import AutomaticRevisionGenerator
from .services.revision_session_service import RevisionSessionService
from .services.topic_mastery_service import TopicMasteryService
from .services.revision_recommendations import RevisionRecommendationService
from .services.flashcard_service import FlashcardService
from .services.achievement_engine import AchievementService
from .services.level_service import LevelService
from .services.study_planner_service import StudyPlannerService
from .services.leaderboard_service import LeaderboardService
from .services.learning_analytics_service import LearningAnalyticsService
from .services.personalized_recommendation_service import PersonalizedRecommendationService
from .services.community_service import CommunityService


def _safe_int(val, default=0, min_val=None, max_val=None):
    """Safely parse integer request parameters without raising ValueError/TypeError 500s."""
    try:
        parsed = int(val)
    except (ValueError, TypeError):
        parsed = default
    if min_val is not None:
        parsed = max(min_val, parsed)
    if max_val is not None:
        parsed = min(max_val, parsed)
    return parsed


def _enrolled_or_403(user, course):
    """Learning APIs are only for learners enrolled in the course (its instructor and admins may preview)."""
    if Enrollment.objects.filter(learner=user, course=course).exists():
        return None
    if user == course.instructor or user.is_superuser or user.is_admin_user():
        return None
    return JsonResponse({'status': 'error', 'message': 'You are not enrolled in this course.'}, status=403)


def _community_gate(request, course):
    """Discussions and study groups are for enrolled learners, the course instructor and admins."""
    u = request.user
    if u == course.instructor or u.is_superuser or u.is_admin_user() or Enrollment.objects.filter(learner=u, course=course).exists():
        return None
    messages.info(request, "Enroll in this course to join its discussions and study groups.")
    return redirect('learner:course_detail', slug=course.slug)

# --- AUTHENTICATION ---

def user_register(request):
    """Dedicated registration workflow for Learners."""
    if request.user.is_authenticated:
        if request.user.role in [User.Role.INSTRUCTOR, User.Role.ADMIN] or request.user.is_superuser:
            return redirect('instructor_app:dashboard')
        return redirect('learner:home')
        
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        form_data = {'username': username, 'email': email}
        
        if not username or not email or not password:
            messages.error(request, "Please fill in all required fields.")
            return render(request, 'learner_app/register.html', {'form_data': form_data})

        if len(password) < 8:
            messages.error(request, "Password must be at least 8 characters.")
            return render(request, 'learner_app/register.html', {'form_data': form_data})
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'learner_app/register.html', {'form_data': form_data})
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username is already taken.")
            return render(request, 'learner_app/register.html', {'form_data': form_data})
            
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")
            return render(request, 'learner_app/register.html', {'form_data': form_data})
            
        # Create learner user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=User.Role.LEARNER
        )
        
        # Initialize learner profiles & engines
        LearnerProfile.objects.create(user=user)
        LearningStreak.objects.create(learner=user)
        StudyGoal.objects.create(learner=user)
            
        AuditLog.objects.create(
            actor=user,
            action=AuditLog.Action.USER_REGISTER,
            target_repr=f"Learner: {user.username}",
            details="New learner registration"
        )
        
        login(request, user)
        if request.POST.get('intent') == 'teach' and PlatformSettings.get_settings().allow_instructor_registration:
            messages.success(request, f"Welcome, {user.username}! Tell us about your teaching experience to apply as an instructor.")
            return redirect('instructor_app:apply')
        messages.success(request, f"Welcome to SmartStudy, {user.username}! Your learning dashboard is ready.")
        return redirect('learner:home')
        
    return render(request, 'learner_app/register.html')

def user_login(request):
    if request.user.is_authenticated:
        return redirect('learner:home')
        
    if request.method == 'POST':
        login_input = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        user = None
        if '@' in login_input:
            user_obj = User.objects.filter(email=login_input).first()
            if user_obj:
                user = authenticate(request, username=user_obj.username, password=password)
        else:
            user = authenticate(request, username=login_input, password=password)
            
        if user is not None:
            if not user.is_active:
                messages.error(request, "Your account has been deactivated. Please contact support.")
                return render(request, 'learner_app/login.html')
                
            login(request, user)
            AuditLog.objects.create(
                actor=user,
                action=AuditLog.Action.USER_LOGIN,
                target_repr=f"User: {user.username}",
                details="Successful login"
            )
            messages.success(request, f"Welcome back, {user.get_full_display_name()}!")
            next_url = request.GET.get('next') or request.POST.get('next')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                return redirect(next_url)
            return redirect('learner:home')
        else:
            messages.error(request, "Invalid username or password.")
            
    return render(request, 'learner_app/login.html')

@require_POST
def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('learner:login')


@login_required
def user_profile(request):
    """User profile management for learners and instructors."""
    user = request.user
    learner_profile = getattr(user, 'learner_profile', None)
    if not learner_profile and (user.role == User.Role.LEARNER or user.is_admin_user()):
        learner_profile, _ = LearnerProfile.objects.get_or_create(user=user)
    instructor_profile = getattr(user, 'instructor_profile', None)
    if not instructor_profile and (user.role == User.Role.INSTRUCTOR or user.is_staff or user.is_admin_user()):
        instructor_profile, _ = InstructorProfile.objects.get_or_create(user=user)

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        bio = request.POST.get('bio', '').strip()
        phone = request.POST.get('phone', '').strip()

        if not email:
            messages.error(request, "Email address is required.")
            return redirect('learner:profile')

        if User.objects.filter(email=email).exclude(id=user.id).exists():
            messages.error(request, "This email address is already in use by another account.")
            return redirect('learner:profile')

        # Validate avatar upload
        avatar_file = request.FILES.get('avatar')
        if avatar_file:
            if avatar_file.size > 5 * 1024 * 1024:
                messages.error(request, "Profile picture must be under 5 MB.")
                return redirect('learner:profile')
            ext = os.path.splitext(avatar_file.name)[1].lower()
            if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.gif']:
                messages.error(request, "Invalid image format. Allowed formats: JPG, PNG, WEBP, GIF.")
                return redirect('learner:profile')
            avatar_file.seek(0)
            header = avatar_file.read(16)
            avatar_file.seek(0)
            valid_magic = (
                (ext in ['.jpg', '.jpeg'] and header.startswith(b'\xff\xd8\xff')) or
                (ext == '.png' and header.startswith(b'\x89PNG\r\n\x1a\n')) or
                (ext == '.gif' and header[:6] in (b'GIF87a', b'GIF89a')) or
                (ext == '.webp' and header[:4] == b'RIFF' and header[8:12] == b'WEBP')
            )
            if not valid_magic:
                messages.error(request, "Uploaded file is not a valid image.")
                return redirect('learner:profile')
            user.avatar = avatar_file

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.bio = bio
        user.phone = phone
        user.save()

        url_validator = URLValidator()

        # Learner Profile update
        if learner_profile:
            website_url = request.POST.get('website_url', request.POST.get('portfolio_website', '')).strip()
            github_url = request.POST.get('github_url', '').strip()
            linkedin_url = request.POST.get('linkedin_url', '').strip()

            for name, u in [('Personal Website', website_url), ('GitHub Profile', github_url), ('LinkedIn Profile', linkedin_url)]:
                if u:
                    if not u.startswith(('http://', 'https://')):
                        u = 'https://' + u
                    try:
                        url_validator(u)
                    except ValidationError:
                        messages.error(request, f"Please enter a valid URL for {name}.")
                        return redirect('learner:profile')

            learner_profile.location = request.POST.get('location', '').strip()
            learner_profile.education = request.POST.get('education', '').strip()
            learner_profile.area_of_interest = request.POST.get('area_of_interest', '').strip()
            learner_profile.skills = request.POST.get('skills', '').strip()
            learner_profile.website_url = website_url
            learner_profile.github_url = github_url
            learner_profile.linkedin_url = linkedin_url

            # Privacy settings
            learner_profile.is_portfolio_public = (request.POST.get('is_portfolio_public') in ['on', '1', 'true', True])
            learner_profile.show_certificates_public = (request.POST.get('show_certificates_public') in ['on', '1', 'true', True])
            learner_profile.show_skills_public = (request.POST.get('show_skills_public') in ['on', '1', 'true', True])
            learner_profile.show_achievements_public = (request.POST.get('show_achievements_public') in ['on', '1', 'true', True])

            # Featured completed courses
            featured_ids = request.POST.getlist('featured_courses')
            if featured_ids:
                completed_ids = set(Enrollment.objects.filter(learner=user, completed=True).values_list('course_id', flat=True))
                valid_ids = [int(cid) for cid in featured_ids if cid.isdigit() and int(cid) in completed_ids]
                learner_profile.featured_courses.set(valid_ids)
            else:
                learner_profile.featured_courses.clear()

            learner_profile.save()

        # Instructor Profile update
        if instructor_profile:
            inst_website = request.POST.get('website', '').strip()
            inst_github = request.POST.get('inst_github_url', request.POST.get('github_url', '')).strip()
            inst_linkedin = request.POST.get('inst_linkedin_url', request.POST.get('linkedin_url', '')).strip()
            inst_twitter = request.POST.get('inst_twitter_url', request.POST.get('twitter_url', '')).strip()

            for name, u in [('Instructor Website', inst_website), ('Instructor GitHub', inst_github), ('Instructor LinkedIn', inst_linkedin), ('Instructor Twitter / X', inst_twitter)]:
                if u:
                    if not u.startswith(('http://', 'https://')):
                        u = 'https://' + u
                    try:
                        url_validator(u)
                    except ValidationError:
                        messages.error(request, f"Please enter a valid URL for {name}.")
                        return redirect('learner:profile')

            instructor_profile.headline = request.POST.get('headline', instructor_profile.headline).strip()
            instructor_profile.bio = request.POST.get('instructor_bio', instructor_profile.bio).strip()
            instructor_profile.areas_of_expertise = request.POST.get('areas_of_expertise', instructor_profile.areas_of_expertise).strip()
            instructor_profile.skills = request.POST.get('instructor_skills', request.POST.get('skills', instructor_profile.skills)).strip()
            instructor_profile.teaching_experience = request.POST.get('teaching_experience', instructor_profile.teaching_experience).strip()
            instructor_profile.website = inst_website
            instructor_profile.github_url = inst_github
            instructor_profile.linkedin_url = inst_linkedin
            instructor_profile.twitter_url = inst_twitter
            instructor_profile.save()

        messages.success(request, "Your profile has been updated successfully.")
        from django.urls import reverse
        return redirect(reverse('learner:profile') + ('?from=studio' if request.POST.get('from_studio') else ''))

    completed_enrollments = Enrollment.objects.filter(learner=user, completed=True).select_related('course', 'course__instructor')
    earned_certificates = Certificate.objects.filter(learner=user, is_revoked=False).select_related('course')
    featured_course_ids = list(learner_profile.featured_courses.values_list('id', flat=True)) if learner_profile else []

    return render(request, 'learner_app/profile.html', {
        'learner_profile': learner_profile,
        'instructor_profile': instructor_profile,
        'completed_enrollments': completed_enrollments,
        'earned_certificates': earned_certificates,
        'featured_course_ids': featured_course_ids,
        'base_template': 'base_studio.html' if (request.GET.get('from') == 'studio' and (user.is_instructor_user() or user.is_admin_user())) else 'base.html',
        'from_studio': request.GET.get('from') == 'studio',
    })


@login_required
def user_change_password(request):
    """Secure password change with old password verification."""
    if request.method == 'POST':
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        if not request.user.check_password(current_password):
            messages.error(request, "Current password is incorrect.")
            return render(request, 'learner_app/password_change.html')
            
        if len(new_password) < 8:
            messages.error(request, "New password must be at least 8 characters long.")
            return render(request, 'learner_app/password_change.html')
            
        if new_password != confirm_password:
            messages.error(request, "New passwords do not match.")
            return render(request, 'learner_app/password_change.html')
            
        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, "Your password has been changed successfully.")
        return redirect('learner:profile')
        
    return render(request, 'learner_app/password_change.html')


# --- COURSE MARKETPLACE ---

def home_view(request):
    # Base queryset for published courses with essential relations
    base_published = Course.objects.filter(
        status=Course.Status.PUBLISHED
    ).select_related('instructor', 'category', 'subcategory')

    # 1. Featured Courses: Explicitly featured first, fallback to published if none flagged
    featured_qs = base_published.filter(is_featured=True).order_by('-total_enrollments', '-created_at')[:10]
    featured_courses = list(featured_qs)
    used_ids = {c.id for c in featured_courses}

    # If no course is flagged as is_featured=True, feature the top published courses
    if not featured_courses:
        fallback_featured = list(base_published.order_by('-total_enrollments', '-created_at')[:10])
        featured_courses = fallback_featured
        used_ids = {c.id for c in featured_courses}

    # 2. Popular Courses (highest enrollments, backfilled to avoid sparse 1-card carousels)
    popular_qs = (
        base_published.exclude(id__in=used_ids)
        .order_by('-total_enrollments', '-average_rating')[:10]
    )
    popular_courses = list(popular_qs)
    if len(popular_courses) < 4:
        pop_ids = [c.id for c in popular_courses]
        extra_popular = list(
            base_published.exclude(id__in=pop_ids)
            .order_by('-total_enrollments', '-average_rating')[: max(0, 6 - len(popular_courses))]
        )
        popular_courses.extend(extra_popular)
    used_ids.update(c.id for c in popular_courses)

    # 3. Top Rated Courses (positive rating, highest average rating and review count)
    top_rated_qs = (
        base_published.filter(average_rating__gt=0)
        .exclude(id__in=used_ids)
        .order_by('-average_rating', '-review_count')[:10]
    )
    top_rated_courses = list(top_rated_qs)
    used_ids.update(c.id for c in top_rated_courses)

    # 4. Recently Added Courses (newest published courses)
    recent_qs = (
        base_published.exclude(id__in=used_ids)
        .order_by('-created_at')[:10]
    )
    recent_courses = list(recent_qs)

    # 5. Continue Learning & Learner stats (for authenticated learners)
    continue_learning_courses = []
    completed_courses_count = 0
    certificates_count = 0

    if request.user.is_authenticated:
        completed_courses_count = request.user.enrollments.filter(completed=True).count()
        certificates_count = request.user.certificates.filter(is_revoked=False).count()

        # In-progress enrollments ordered by recent activity
        enrolled_active = (
            Enrollment.objects.filter(learner=request.user, completed=False)
            .select_related('course', 'course__instructor', 'course__category', 'course__subcategory')
            .order_by('-last_accessed_at', '-enrolled_at')[:10]
        )
        for enr in enrolled_active:
            c = enr.course
            c.user_progress = enr.progress_percentage
            c.last_accessed_at = enr.last_accessed_at
            continue_learning_courses.append(c)

        # Map learner progress onto courses across all carousel sections
        learner_enr_map = dict(
            Enrollment.objects.filter(learner=request.user).values_list('course_id', 'progress_percentage')
        )
        for c_list in (featured_courses, popular_courses, top_rated_courses, recent_courses):
            for c in c_list:
                if c.id in learner_enr_map:
                    c.user_progress = learner_enr_map[c.id]

    categories = Category.objects.filter(is_active=True)[:8]
    total_learners = User.objects.filter(role=User.Role.LEARNER).count()
    total_courses = base_published.count()

    return render(request, 'learner_app/home.html', {
        'featured_courses': featured_courses,
        'popular_courses': popular_courses,
        'top_rated_courses': top_rated_courses,
        'recent_courses': recent_courses,
        'continue_learning_courses': continue_learning_courses,
        'categories': categories,
        'total_learners': total_learners,
        'total_courses': total_courses,
        'completed_courses_count': completed_courses_count,
        'certificates_count': certificates_count,
    })

def course_catalog(request):
    category_slug = request.GET.get('category', '').strip()
    subcategory_slug = request.GET.get('subcategory', '').strip()
    difficulty = request.GET.get('difficulty', '')
    search = request.GET.get('q', '').strip()
    sort_by = request.GET.get('sort', 'newest')
    instructor = request.GET.get('instructor', '').strip()
    access_type = request.GET.get('access_type', '').strip()
    language = request.GET.get('language', '').strip()
    try:
        min_rating = float(request.GET.get('rating', '') or 0)
    except ValueError:
        min_rating = 0
    
    courses = Course.objects.filter(
        status=Course.Status.PUBLISHED,
        category__is_active=True
    ).select_related('instructor', 'category', 'subcategory')
    
    if min_rating > 0:
        courses = courses.filter(average_rating__gte=min_rating)

    selected_category_obj = None
    if category_slug:
        courses = courses.filter(category__slug=category_slug)
        selected_category_obj = Category.objects.filter(slug=category_slug, is_active=True).first()

    if subcategory_slug:
        courses = courses.filter(subcategory__slug=subcategory_slug, subcategory__is_active=True)

    if difficulty:
        courses = courses.filter(difficulty=difficulty)
    if instructor:
        courses = courses.filter(instructor__username=instructor)
    if access_type:
        courses = courses.filter(access_type=access_type)
    if language:
        courses = courses.filter(language__iexact=language)
    if search:
        courses = courses.filter(Q(title__icontains=search) | Q(description__icontains=search) | Q(subtitle__icontains=search))
        
    if sort_by == 'popular':
        courses = courses.order_by('-total_enrollments')
    elif sort_by == 'rating':
        courses = courses.order_by('-average_rating')
    elif sort_by == 'price_asc':
        courses = courses.order_by('price')
    elif sort_by == 'price_desc':
        courses = courses.order_by('-price')
    else:
        courses = courses.order_by('-created_at')
        
    categories = Category.objects.filter(is_active=True).prefetch_related(
        Prefetch('subcategories', queryset=Subcategory.objects.filter(is_active=True).order_by('name'))
    )

    available_subcategories = []
    if selected_category_obj:
        available_subcategories = selected_category_obj.subcategories.filter(is_active=True).order_by('name')
    
    paginator = Paginator(courses, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    
    return render(request, 'learner_app/course_catalog.html', {
        'courses': page_obj,
        'page_obj': page_obj,
        'total_count': paginator.count,
        'query_string': params.urlencode(),
        'min_rating': int(min_rating) if min_rating else '',
        'categories': categories,
        'selected_category': category_slug,
        'selected_category_obj': selected_category_obj,
        'selected_subcategory': subcategory_slug,
        'available_subcategories': available_subcategories,
        'selected_difficulty': difficulty,
        'selected_instructor': instructor,
        'selected_access_type': access_type,
        'selected_language': language,
        'search_query': search,
        'sort_by': sort_by,
    })

def course_detail(request, slug):
    course = get_object_or_404(Course.objects.select_related('instructor', 'category', 'subcategory'), slug=slug)
    
    # Unpublished courses can only be previewed by their instructor or admin
    if course.status != Course.Status.PUBLISHED:
        if not (request.user.is_authenticated and (
            request.user == course.instructor or request.user.is_admin_user() or request.user.is_superuser
        )):
            raise Http404("Course not found or not published.")
            
    modules = course.modules.prefetch_related('lessons').all()
    first_lesson = None
    for m in modules:
        for l in m.lessons.all():
            if l.is_published or (request.user.is_authenticated and (request.user == course.instructor or request.user.is_admin_user())):
                first_lesson = l
                break
        if first_lesson:
            break

    reviews = course.reviews.select_related('learner')[:5]
    related_courses = Course.objects.filter(
        category=course.category,
        status=Course.Status.PUBLISHED
    ).exclude(id=course.id).select_related('instructor')[:4]
    
    is_enrolled = False
    is_wishlisted = False
    enrollment = None
    certificate = None
    if request.user.is_authenticated:
        enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
        is_enrolled = enrollment is not None
        is_wishlisted = Wishlist.objects.filter(learner=request.user, course=course).exists()
        if is_enrolled:
            certificate = Certificate.objects.filter(learner=request.user, course=course).first()
            if not certificate and enrollment.completed:
                cert, _ = CommunityService.issue_course_certificate(request.user, course)
                certificate = cert

    return render(request, 'learner_app/course_detail.html', {
        'course': course,
        'modules': modules,
        'first_lesson': first_lesson,
        'reviews': reviews,
        'related_courses': related_courses,
        'is_enrolled': is_enrolled,
        'is_wishlisted': is_wishlisted,
        'enrollment': enrollment,
        'certificate': certificate,
        'is_preview': course.status != Course.Status.PUBLISHED,
    })

@login_required
@require_POST
def api_toggle_wishlist(request, slug):
    course = get_object_or_404(Course, slug=slug)
    item = Wishlist.objects.filter(learner=request.user, course=course).first()
    if item:
        item.delete()
        return JsonResponse({'status': 'removed', 'is_wishlisted': False, 'message': f"Removed '{course.title}' from wishlist."})
    else:
        Wishlist.objects.create(learner=request.user, course=course)
        return JsonResponse({'status': 'added', 'is_wishlisted': True, 'message': f"Added '{course.title}' to wishlist."})

@login_required
def wishlist_view(request):
    items = Wishlist.objects.filter(learner=request.user).select_related('course', 'course__instructor', 'course__category')
    return render(request, 'learner_app/wishlist.html', {'wishlist_items': items})

@login_required
def my_courses_view(request):
    enrollments = Enrollment.objects.filter(learner=request.user).select_related(
        'course', 'course__instructor', 'course__category', 'last_accessed_lesson'
    ).order_by('-last_accessed_at')

    # Ensure progress percentages are up to date from database records
    for e in enrollments:
        e.update_progress()

    tab = request.GET.get('tab', 'all')
    in_progress = [e for e in enrollments if 0 < e.progress_percentage < 100 and not e.completed]
    not_started = [e for e in enrollments if e.progress_percentage == 0 and not e.completed and e.completed_lessons_count == 0]
    completed = [e for e in enrollments if e.completed or e.progress_percentage >= 100]

    if tab == 'in_progress':
        active_list = in_progress
    elif tab == 'not_started':
        active_list = not_started
    elif tab == 'completed':
        active_list = completed
    else:
        active_list = enrollments

    return render(request, 'learner_app/my_courses.html', {
        'enrollments': enrollments,
        'active_list': active_list,
        'in_progress': in_progress,
        'not_started': not_started,
        'completed': completed,
        'tab': tab,
        'total_enrolled_count': enrollments.count(),
        'in_progress_count': len(in_progress),
        'not_started_count': len(not_started),
        'completed_count': len(completed),
    })

@login_required
def enroll_course(request, slug):
    course = get_object_or_404(Course, slug=slug, status=Course.Status.PUBLISHED)

    if request.user.is_admin_user() or request.user == course.instructor:
        msg = (
            "Administrators can view courses directly without enrolling."
            if request.user.is_admin_user()
            else "You are the instructor of this course and can view it directly without enrolling."
        )
        messages.info(request, msg)
        first_lesson = course.published_lessons().first()
        if first_lesson:
            return redirect('learner:learning_player', course_slug=course.slug, lesson_id=first_lesson.id)
        return redirect('learner:course_detail', slug=course.slug)

    # Security check: If course is paid and not free, block direct enrollment and route to checkout
    if not course.is_free and course.access_type == Course.AccessType.PAID and course.price > 0:
        existing_enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
        if not existing_enrollment:
            messages.info(request, f"'{course.title}' is a paid course. Please complete checkout to enroll.")
            return redirect('learner:checkout', slug=course.slug)

    enrollment, created = Enrollment.objects.get_or_create(
        learner=request.user,
        course=course,
        defaults={'status': Enrollment.Status.ACTIVE, 'payment_status': Enrollment.PaymentStatus.FREE}
    )
    
    if created:
        course.total_enrollments += 1
        course.save(update_fields=['total_enrollments'])
        messages.success(request, f"Congratulations! You are enrolled in '{course.title}'.")
        
    first_lesson = course.published_lessons().first()
    if first_lesson:
        enrollment.last_accessed_lesson = first_lesson
        enrollment.last_accessed_at = timezone.now()
        enrollment.save(update_fields=['last_accessed_lesson', 'last_accessed_at'])
        return redirect('learner:learning_player', course_slug=course.slug, lesson_id=first_lesson.id)
            
    return redirect('learner:course_detail', slug=course.slug)


@login_required
def checkout(request, slug):
    course = get_object_or_404(Course, slug=slug, status=Course.Status.PUBLISHED)

    if request.user.is_admin_user() or request.user == course.instructor:
        msg = (
            "Administrators can view courses directly without purchasing or enrolling."
            if request.user.is_admin_user()
            else "You are the instructor of this course and can view it directly without purchasing."
        )
        messages.info(request, msg)
        return redirect('learner:course_detail', slug=course.slug)
    
    # If learner is already enrolled, redirect to continue learning or course page
    enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
    if enrollment:
        messages.info(request, f"You are already enrolled in '{course.title}'.")
        return redirect('learner:course_continue', course_slug=course.slug)

    # If course is free, redirect directly to enroll_course
    if course.is_free or course.access_type == Course.AccessType.FREE or course.price == 0:
        return redirect('learner:course_enroll', slug=course.slug)

    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
    test_mode = getattr(settings, 'RAZORPAY_TEST_MODE', True)
    razorpay_ready = bool(key_id)

    return render(request, 'learner_app/checkout.html', {
        'course': course,
        'currency': 'INR',
        'amount': course.price,
        'test_mode': test_mode,
        'razorpay_ready': razorpay_ready,
    })


@login_required
@require_POST
def api_payment_create_order(request):
    if request.user.is_admin_user():
        return JsonResponse({'status': 'error', 'code': 'admin_cannot_enroll', 'message': 'Administrators can view courses directly and cannot purchase or enroll in courses.'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = {}
    
    course_slug = data.get('course_slug') or request.POST.get('course_slug', '').strip()
    if not course_slug:
        return JsonResponse({'status': 'error', 'code': 'invalid_request', 'message': 'Course slug is required.'}, status=400)

    course = Course.objects.filter(slug=course_slug, status=Course.Status.PUBLISHED).first()
    if not course:
        return JsonResponse({'status': 'error', 'code': 'not_found', 'message': 'Course not found or not published.'}, status=404)

    if request.user == course.instructor:
        return JsonResponse({'status': 'error', 'code': 'instructor_cannot_enroll', 'message': 'Instructors cannot enroll in or purchase their own courses.'}, status=403)

    if Enrollment.objects.filter(learner=request.user, course=course).exists():
        return JsonResponse({'status': 'error', 'code': 'already_enrolled', 'message': 'You already own this course.'}, status=409)

    if course.is_free or course.price <= 0:
        return JsonResponse({'status': 'error', 'code': 'course_not_paid', 'message': 'This course is free.'}, status=400)

    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    if not key_id:
        return JsonResponse({'status': 'error', 'code': 'payments_not_configured', 'message': 'Payments are not configured.'}, status=503)

    amount_paise = int(course.price * 100)

    is_placeholder = 'placeholder' in key_id.lower()

    # Idempotent: Check if learner has a CREATED order < 30 minutes old
    cutoff = timezone.now() - timezone.timedelta(minutes=30)
    existing_order = Payment.objects.filter(
        learner=request.user,
        course=course,
        status=Payment.Status.CREATED,
        amount_paise=amount_paise,
        created_at__gte=cutoff
    ).first()

    if existing_order and not is_placeholder:
        try:
            import razorpay
            client = razorpay.Client(auth=(key_id, key_secret))
            rz_existing = client.order.fetch(existing_order.razorpay_order_id)
            if rz_existing.get('status') not in ('created', 'attempted'):
                existing_order = None
        except Exception:
            existing_order.status = Payment.Status.CANCELLED
            existing_order.failure_reason = 'Replaced stale or placeholder order.'
            existing_order.save(update_fields=['status', 'failure_reason'])
            existing_order = None

    if existing_order:
        order_id = existing_order.razorpay_order_id
        payment_record = existing_order
    else:
        # Generate simulated test order only for placeholder keys; fail loudly on real Razorpay errors
        if is_placeholder:
            order_id = f"order_{uuid.uuid4().hex[:14]}"
        else:
            try:
                import razorpay
                client = razorpay.Client(auth=(key_id, key_secret))
                rz_order = client.order.create({
                    'amount': amount_paise,
                    'currency': 'INR',
                    'receipt': f"rcpt_{uuid.uuid4().hex[:8]}",
                    'notes': {'course_id': course.id, 'user_id': request.user.id}
                })
                order_id = rz_order['id']
            except Exception as exc:
                return JsonResponse({
                    'status': 'error',
                    'code': 'razorpay_order_failed',
                    'message': f'Unable to create payment order with Razorpay. Please try again. ({exc})'
                }, status=502)

        payment_record = Payment.objects.create(
            learner=request.user,
            course=course,
            razorpay_order_id=order_id,
            amount_paise=amount_paise,
            currency='INR',
            status=Payment.Status.CREATED,
            receipt_number=None,
        )

    return JsonResponse({
        'status': 'success',
        'payment_id': payment_record.id,
        'order_id': payment_record.razorpay_order_id,
        'key_id': key_id,
        'amount': amount_paise,
        'currency': 'INR',
        'course_name': course.title,
        'description': course.subtitle or course.title,
        'prefill': {
            'name': request.user.get_full_display_name(),
            'email': request.user.email,
            'contact': getattr(request.user, 'phone', '')
        },
        'test_mode': getattr(settings, 'RAZORPAY_TEST_MODE', True),
        'simulated_mode': ('placeholder' in key_id.lower()),
    })


@login_required
@require_POST
def api_payment_verify(request):
    if request.user.is_admin_user():
        return JsonResponse({'status': 'error', 'code': 'admin_cannot_enroll', 'message': 'Administrators cannot purchase or enroll in courses.'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    order_id = data.get('razorpay_order_id', '').strip()
    payment_id = data.get('razorpay_payment_id', '').strip()
    signature = data.get('razorpay_signature', '').strip()

    if not order_id or not payment_id:
        return JsonResponse({'status': 'error', 'code': 'invalid_payload', 'message': 'Missing payment verification parameters.'}, status=400)

    payment = Payment.objects.filter(razorpay_order_id=order_id, learner=request.user).first()
    if not payment:
        return JsonResponse({'status': 'error', 'code': 'not_found', 'message': 'Order not found.'}, status=404)

    if request.user == payment.course.instructor:
        return JsonResponse({'status': 'error', 'code': 'instructor_cannot_enroll', 'message': 'Instructors cannot enroll in or purchase their own courses.'}, status=403)

    # Check if already paid
    if payment.status == Payment.Status.PAID:
        return JsonResponse({
            'status': 'success',
            'payment': {'order_id': payment.razorpay_order_id, 'status': payment.status},
            'redirect_url': f"/payments/result/{payment.razorpay_order_id}/"
        })

    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    is_test_mode = getattr(settings, 'RAZORPAY_TEST_MODE', True)

    # Verify signature
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
    is_placeholder_key = 'placeholder' in key_id.lower()
    valid_signature = False
    if signature:
        try:
            import razorpay
            client = razorpay.Client(auth=(key_id, key_secret))
            client.utility.verify_payment_signature({
                'razorpay_order_id': order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            })
            valid_signature = True
        except Exception:
            import hmac
            import hashlib
            msg = f"{order_id}|{payment_id}"
            generated_sig = hmac.new(key_secret.encode('utf-8'), msg.encode('utf-8'), hashlib.sha256).hexdigest()
            if hmac.compare_digest(generated_sig, signature):
                valid_signature = True
            elif is_test_mode and is_placeholder_key and (signature.startswith('simulated_') or signature == 'test_signature'):
                valid_signature = True

    if not valid_signature:
        payment.status = Payment.Status.FAILED
        payment.failure_reason = "Payment signature verification failed."
        payment.save(update_fields=['status', 'failure_reason'])
        return JsonResponse({'status': 'error', 'code': 'invalid_signature', 'message': 'Invalid payment signature.'}, status=400)

    if Payment.objects.filter(razorpay_payment_id=payment_id).exclude(id=payment.id).exists():
        return JsonResponse({'status': 'error', 'code': 'duplicate_payment_id', 'message': 'This payment ID has already been used.'}, status=409)

    payment = _complete_razorpay_payment(payment, payment_id, signature=signature)

    return JsonResponse({
        'status': 'success',
        'payment': {
            'order_id': payment.razorpay_order_id,
            'payment_id': payment.razorpay_payment_id,
            'status': payment.status,
            'receipt_number': payment.receipt_number
        },
        'redirect_url': f"/payments/result/{payment.razorpay_order_id}/"
    })


def _complete_razorpay_payment(payment, payment_id, signature=''):
    """Atomically mark a Payment as PAID and activate/create the learner's Enrollment."""
    from django.db import transaction
    with transaction.atomic():
        locked = Payment.objects.select_for_update().get(id=payment.id)
        if locked.status == Payment.Status.PAID:
            return locked
        locked.status = Payment.Status.PAID
        locked.razorpay_payment_id = payment_id
        if signature:
            locked.razorpay_signature = signature
        if not locked.receipt_number:
            locked.receipt_number = f"SS-{uuid.uuid4().hex[:8].upper()}"
        if not locked.paid_at:
            locked.paid_at = timezone.now()
        locked.save()

        enrollment, created = Enrollment.objects.get_or_create(
            learner=locked.learner,
            course=locked.course,
            defaults={
                'status': Enrollment.Status.ACTIVE,
                'payment_status': Enrollment.PaymentStatus.PAID,
                'transaction_reference': payment_id
            }
        )
        if not created:
            enrollment.status = Enrollment.Status.ACTIVE
            enrollment.payment_status = Enrollment.PaymentStatus.PAID
            enrollment.transaction_reference = payment_id
            enrollment.save(update_fields=['status', 'payment_status', 'transaction_reference'])

        locked.course.total_enrollments = Enrollment.objects.filter(
            course=locked.course, status=Enrollment.Status.ACTIVE
        ).count()
        locked.course.save(update_fields=['total_enrollments'])
        return locked


@csrf_exempt
@require_POST
def api_payment_webhook(request):
    """Razorpay webhook handler verifying X-Razorpay-Signature and reconciling payment/enrollment."""
    import hmac
    import hashlib

    signature = request.headers.get('X-Razorpay-Signature', '').strip()
    webhook_secret = getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', '') or getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    if not signature or not webhook_secret:
        return JsonResponse({'status': 'error', 'code': 'missing_signature', 'message': 'Missing webhook signature.'}, status=400)

    expected_sig = hmac.new(webhook_secret.encode('utf-8'), request.body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, signature):
        return JsonResponse({'status': 'error', 'code': 'invalid_signature', 'message': 'Invalid webhook signature.'}, status=400)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'status': 'error', 'code': 'invalid_payload', 'message': 'Invalid JSON payload.'}, status=400)

    event = payload.get('event', '')
    payment_entity = payload.get('payload', {}).get('payment', {}).get('entity', {})
    order_entity = payload.get('payload', {}).get('order', {}).get('entity', {})
    order_id = payment_entity.get('order_id') or order_entity.get('id') or ''
    payment_id = payment_entity.get('id') or ''

    if not order_id:
        return JsonResponse({'status': 'ignored', 'message': 'No order_id in webhook payload.'}, status=200)

    payment = Payment.objects.filter(razorpay_order_id=order_id).first()
    if not payment:
        return JsonResponse({'status': 'ignored', 'message': 'Order not found.'}, status=200)

    if event in ('payment.captured', 'order.paid') and payment_id:
        if not Payment.objects.filter(razorpay_payment_id=payment_id).exclude(id=payment.id).exists():
            _complete_razorpay_payment(payment, payment_id, signature=signature)
    elif event == 'payment.failed' and payment.status != Payment.Status.PAID:
        payment.status = Payment.Status.FAILED
        payment.failure_reason = payment_entity.get('error_description') or 'Payment failed via Razorpay webhook.'
        payment.save(update_fields=['status', 'failure_reason'])

    return JsonResponse({'status': 'success'})


@login_required
@require_POST
def api_payment_cancel(request, order_id):
    payment = get_object_or_404(Payment, razorpay_order_id=order_id, learner=request.user)
    if payment.status == Payment.Status.CREATED:
        payment.status = Payment.Status.CANCELLED
        payment.save(update_fields=['status'])
    return JsonResponse({'status': 'success', 'payment': {'order_id': payment.razorpay_order_id, 'status': payment.status}})


@login_required
@require_POST
def api_payment_failed(request, order_id):
    payment = get_object_or_404(Payment, razorpay_order_id=order_id, learner=request.user)
    if payment.status != Payment.Status.PAID:
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST
        payment.status = Payment.Status.FAILED
        payment.failure_reason = data.get('description') or data.get('reason') or "Payment failed."
        payment.save(update_fields=['status', 'failure_reason'])
    return JsonResponse({'status': 'success', 'payment': {'order_id': payment.razorpay_order_id, 'status': payment.status}})


@login_required
def api_payment_status(request, order_id):
    payment = get_object_or_404(Payment, razorpay_order_id=order_id, learner=request.user)
    if payment.status == Payment.Status.CREATED:
        key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
        key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
        if key_id and 'placeholder' not in key_id.lower():
            try:
                import razorpay
                client = razorpay.Client(auth=(key_id, key_secret))
                rz_payments = client.order.payments(order_id)
                for item in rz_payments.get('items', []):
                    if item.get('status') == 'captured' and item.get('id'):
                        if not Payment.objects.filter(razorpay_payment_id=item['id']).exclude(id=payment.id).exists():
                            payment = _complete_razorpay_payment(payment, item['id'])
                        break
            except Exception:
                pass
    return JsonResponse({
        'status': 'success',
        'payment': {
            'order_id': payment.razorpay_order_id,
            'payment_id': payment.razorpay_payment_id,
            'status': payment.status,
            'status_display': payment.get_status_display(),
            'amount': float(payment.amount),
            'currency': payment.currency,
            'receipt_number': payment.receipt_number,
            'paid_at': payment.paid_at.isoformat() if payment.paid_at else None,
            'failure_reason': payment.failure_reason,
            'course_title': payment.course.title,
            'course_slug': payment.course.slug
        }
    })


@login_required
def payment_result(request, order_id):
    payment = get_object_or_404(Payment.objects.select_related('course', 'learner'), razorpay_order_id=order_id, learner=request.user)
    return render(request, 'learner_app/payment_result.html', {'payment': payment})



@login_required
def course_continue(request, course_slug):
    """
    Continue Learning:
    - Opens next incomplete lesson or learner's last accessed lesson.
    - If not started, opens first published lesson.
    - If all completed, redirects to course overview or reviews.
    """
    course = get_object_or_404(Course, slug=course_slug)
    enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
    if not enrollment:
        if request.user.is_admin_user() or request.user == course.instructor:
            first_lesson = course.published_lessons().first()
            if first_lesson:
                return redirect('learner:learning_player', course_slug=course.slug, lesson_id=first_lesson.id)
            return redirect('learner:course_detail', slug=course.slug)
        raise Http404("Enrollment not found.")
    enrollment.update_progress()

    # If course is fully completed and not requesting review, redirect to course detail
    if (enrollment.completed or enrollment.progress_percentage >= 100.0) and not request.GET.get('review'):
        messages.info(request, f"You have completed all lessons in '{course.title}'.")
        return redirect('learner:course_detail', slug=course.slug)

    next_lesson = enrollment.get_continue_lesson()
    if next_lesson:
        return redirect('learner:learning_player', course_slug=course.slug, lesson_id=next_lesson.id)

    messages.info(request, "This course does not have any published lessons yet.")
    return redirect('learner:course_detail', slug=course.slug)


# --- ENGINE 1: INTERACTIVE LEARNING PLAYER ---

@login_required
def learning_player(request, course_slug, lesson_id):
    course = get_object_or_404(Course, slug=course_slug)
    lesson = get_object_or_404(Lesson, id=lesson_id, module__course=course)

    # Exclude unpublished lessons from learners unless admin or course instructor
    is_staff = (
        request.user.role == User.Role.ADMIN or
        request.user.is_staff or
        request.user.is_superuser or
        course.instructor == request.user
    )
    if not lesson.is_published and not is_staff:
        raise Http404("This lesson is not published yet.")

    enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
    is_sample_preview = (enrollment is None and lesson.is_preview and lesson.is_published)

    if not enrollment and not is_staff and not is_sample_preview:
        raise Http404("You are not enrolled in this course.")

    is_preview = (enrollment is None and (is_staff or is_sample_preview))
    progress = None

    if enrollment:
        # Remember learner's last accessed lesson and update timestamps
        enrollment.last_accessed_lesson = lesson
        enrollment.last_accessed_at = timezone.now()
        enrollment.save(update_fields=['last_accessed_lesson', 'last_accessed_at'])

        progress, _ = LessonProgress.objects.get_or_create(learner=request.user, lesson=lesson)
        progress.last_accessed_at = timezone.now()
        progress.save(update_fields=['last_accessed_at'])

        enrollment.update_progress()

    # Pre-fetch only published lessons for curriculum navigation
    lesson_filter = Q() if is_staff else Q(is_published=True)
    all_modules = course.modules.prefetch_related(
        Prefetch('lessons', queryset=Lesson.objects.filter(lesson_filter).order_by('order', 'id'))
    ).all()
    exercises = lesson.exercises.prefetch_related('test_cases').all()
    
    # Check completed lesson IDs for syllabus checkmarks
    completed_ids = set(
        LessonProgress.objects.filter(
            learner=request.user,
            lesson__module__course=course,
            lesson__is_published=True,
            is_completed=True
        ).values_list('lesson_id', flat=True)
    )
    
    # Previous & Next navigation (published lessons only)
    flat_lessons = []
    for mod in all_modules:
        mod_lessons = list(mod.lessons.all())
        mod.total_count = len(mod_lessons)
        mod.completed_count = sum(1 for les in mod_lessons if les.id in completed_ids)
        mod.is_active_module = (mod.id == lesson.module_id)
        mod.progress_percentage = round((mod.completed_count / mod.total_count * 100)) if mod.total_count > 0 else 0
        for les in mod_lessons:
            flat_lessons.append(les)
            
    prev_lesson = None
    next_lesson = None
    current_lesson_index = 1
    for idx, les in enumerate(flat_lessons):
        if les.id == lesson.id:
            current_lesson_index = idx + 1
            if idx > 0:
                prev_lesson = flat_lessons[idx - 1]
            if idx < len(flat_lessons) - 1:
                next_lesson = flat_lessons[idx + 1]
            break

    # Prior attempts on exercises
    past_attempts = {
        att.exercise_id: att
        for att in ExerciseAttempt.objects.filter(learner=request.user, exercise__lesson=lesson).order_by('created_at')
    }

    # Bookmark state for current lesson
    bookmark = Bookmark.objects.filter(learner=request.user, lesson=lesson).first()

    # Lesson discussions
    discussions = Discussion.objects.filter(course=course).filter(Q(lesson=lesson) | Q(lesson__isnull=True)).select_related('author').prefetch_related('replies__author')[:20]

    # Personal learning notes for current lesson and course
    lesson_notes = PersonalNote.objects.filter(learner=request.user, lesson=lesson).order_by('-updated_at')
    course_notes_count = PersonalNote.objects.filter(learner=request.user, course=course).count()
    total_course_resources = ResourceService.get_course_resources(course).count()

    # PDF lesson resources
    pdf_resource = lesson.resources.filter(file_type__iexact='pdf').first()
    if not pdf_resource and lesson.lesson_type == Lesson.LessonType.PDF:
        pdf_resource = lesson.resources.filter(file_name__iendswith='.pdf').first()

    # Lesson quizzes and learner attempts
    lesson_quizzes = list(Quiz.objects.filter(lesson=lesson, is_published=True))
    quiz_attempts = {}
    if request.user.is_authenticated and lesson_quizzes:
        for q in lesson_quizzes:
            latest_att = QuizAttempt.objects.filter(quiz=q, learner=request.user).order_by('-completed_at').first()
            if latest_att:
                quiz_attempts[q.id] = latest_att

    # Lesson assignments and learner submissions
    lesson_assignments = list(Assignment.objects.filter(lesson=lesson, is_published=True))
    assignment_submissions = {}
    if request.user.is_authenticated and lesson_assignments:
        for a in lesson_assignments:
            latest_sub = AssignmentSubmission.objects.filter(assignment=a, learner=request.user).order_by('-submitted_at').first()
            if latest_sub:
                assignment_submissions[a.id] = latest_sub

    lesson_assignment_submission = None
    if request.user.is_authenticated:
        lesson_assignment_submission = LessonAssignmentSubmission.objects.filter(learner=request.user, lesson=lesson).first()

    course_quizzes_count = Quiz.objects.filter(course=course, is_published=True).count()
    course_assignments_count = Assignment.objects.filter(course=course, is_published=True).count()

    return render(request, 'learner_app/learning_player.html', {
        'course': course,
        'lesson': lesson,
        'enrollment': enrollment,
        'progress': progress,
        'all_modules': all_modules,
        'completed_ids': completed_ids,
        'exercises': exercises,
        'prev_lesson': prev_lesson,
        'next_lesson': next_lesson,
        'current_lesson_index': current_lesson_index,
        'total_flat_lessons_count': len(flat_lessons),
        'past_attempts': past_attempts,
        'bookmark': bookmark,
        'discussions': discussions,
        'lesson_notes': lesson_notes,
        'course_notes_count': course_notes_count,
        'total_course_resources': total_course_resources,
        'pdf_resource': pdf_resource,
        'lesson_quizzes': lesson_quizzes,
        'quiz_attempts': quiz_attempts,
        'lesson_assignments': lesson_assignments,
        'assignment_submissions': assignment_submissions,
        'lesson_assignment_submission': lesson_assignment_submission,
        'course_quizzes_count': course_quizzes_count,
        'course_assignments_count': course_assignments_count,
        'is_preview': is_preview,
        'total_lessons_count': enrollment.total_lessons_count if enrollment else len(flat_lessons),
        'completed_lessons_count': enrollment.completed_lessons_count if enrollment else 0,
        'remaining_lessons_count': enrollment.remaining_lessons_count if enrollment else len(flat_lessons),
        'progress_percentage': enrollment.progress_percentage if enrollment else 0,
    })


@login_required
@require_POST
def api_lesson_video_progress(request, lesson_id):
    """
    Saves and updates learner video playback position periodically.
    Enforces that user is enrolled in the course (or staff/instructor).
    Ensures manual lesson completion is strictly preserved.
    """
    lesson = get_object_or_404(Lesson.objects.select_related('module__course'), id=lesson_id)
    course = lesson.module.course

    is_staff = (
        request.user.role == User.Role.ADMIN or
        request.user.is_staff or
        request.user.is_superuser or
        course.instructor == request.user
    )

    enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
    if not enrollment and not is_staff:
        return JsonResponse({'status': 'error', 'message': 'Enrollment required.'}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    try:
        pos = int(float(data.get('position', 0)))
        if pos < 0:
            pos = 0
    except (ValueError, TypeError):
        pos = 0

    progress, _ = LessonProgress.objects.get_or_create(learner=request.user, lesson=lesson)
    progress.last_video_position_seconds = pos
    progress.last_accessed_at = timezone.now()
    progress.save(update_fields=['last_video_position_seconds', 'last_accessed_at'])

    return JsonResponse({
        'status': 'success',
        'lesson_id': lesson.id,
        'position': progress.last_video_position_seconds,
        'is_completed': progress.is_completed
    })


@login_required
@require_POST
def lesson_toggle_complete(request, course_slug, lesson_id):
    """
    Form / endpoint to toggle lesson completion status (completed or incomplete)
    for enrolled learners, updating course progress immediately.
    """
    course = get_object_or_404(Course, slug=course_slug)
    enrollment = get_object_or_404(Enrollment, learner=request.user, course=course)
    lesson = get_object_or_404(Lesson, id=lesson_id, module__course=course)

    progress, _ = LessonProgress.objects.get_or_create(learner=request.user, lesson=lesson)
    action = request.POST.get('action', '').strip().lower()

    if action == 'incomplete' or (not action and progress.is_completed):
        progress.mark_as_incomplete()
        messages.info(request, f"Marked '{lesson.title}' as incomplete.")
    else:
        progress.mark_as_completed()
        try:
            from .services.reward_service import RewardService
            RewardService.on_lesson_completed(request.user, lesson)
        except Exception:
            if hasattr(request.user, 'streak'):
                request.user.streak.record_meaningful_activity()
        AchievementService.evaluate_learner_achievements(request.user)
        try:
            from .services.revision_generator import AutomaticRevisionGenerator
            AutomaticRevisionGenerator.create_revision_items_from_lesson(lesson, learner=request.user)
        except Exception:
            pass
        messages.success(request, f"Completed '{lesson.title}'! Progress updated.")

    enrollment.update_progress()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({
            'status': 'success',
            'is_completed': progress.is_completed,
            'progress_percentage': enrollment.progress_percentage,
            'completed_lessons': enrollment.completed_lessons_count,
            'total_lessons': enrollment.total_lessons_count,
            'course_completed': enrollment.completed,
        })

    next_id = request.POST.get('next_lesson_id')
    if next_id and progress.is_completed:
        return redirect('learner:learning_player', course_slug=course.slug, lesson_id=next_id)

    return redirect('learner:learning_player', course_slug=course.slug, lesson_id=lesson.id)


# --- INTERACTIVE API ENDPOINTS ---

@login_required
@require_POST
def api_lesson_complete(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied
    progress, _ = LessonProgress.objects.get_or_create(learner=request.user, lesson=lesson)

    action = 'complete'
    try:
        data = json.loads(request.body.decode('utf-8'))
        action = data.get('action', 'complete')
    except Exception:
        action = request.POST.get('action', 'complete')

    if action == 'incomplete':
        progress.mark_as_incomplete()
    elif action == 'toggle':
        if progress.is_completed:
            progress.mark_as_incomplete()
        else:
            progress.mark_as_completed()
    else:
        progress.mark_as_completed()
        # Record meaningful activity towards streak & award coins
        try:
            from .services.reward_service import RewardService
            RewardService.on_lesson_completed(request.user, lesson)
        except Exception:
            if hasattr(request.user, 'streak'):
                request.user.streak.record_meaningful_activity()
            
        # Check & award achievements
        AchievementService.evaluate_learner_achievements(request.user)
        
        # Automatically generate spaced revision items from completed lesson
        try:
            from .services.revision_generator import AutomaticRevisionGenerator
            AutomaticRevisionGenerator.create_revision_items_from_lesson(lesson, learner=request.user)
        except Exception:
            pass

    enrollment = Enrollment.objects.filter(learner=request.user, course=lesson.module.course).first()
    if enrollment:
        enrollment.update_progress()
        # If 100% complete, issue verified certificate automatically
        if enrollment.completed:
            cert, created = Certificate.objects.get_or_create(
                learner=request.user,
                course=lesson.module.course,
                defaults={'certificate_code': str(uuid.uuid4()).replace('-', '').upper()[:16]}
            )
            if created:
                AchievementService.evaluate_learner_achievements(request.user)

    return JsonResponse({
        'status': 'success',
        'is_completed': progress.is_completed,
        'progress_percentage': enrollment.progress_percentage if enrollment else 100.0,
        'completed_lessons': enrollment.completed_lessons_count if enrollment else 0,
        'total_lessons': enrollment.total_lessons_count if enrollment else 0,
        'course_completed': enrollment.completed if enrollment else False
    })

@login_required
def api_render_exercise(request, exercise_id):
    """
    Safe exercise question rendering endpoint.
    SECURITY: Never leaks correct_answer, solution_code, complete_explanation,
    or hidden test cases to the frontend source or initial payloads.
    """
    exercise = get_object_or_404(Exercise, id=exercise_id)
    target_course = exercise.course or (exercise.lesson.module.course if exercise.lesson else None)
    if target_course:
        denied = _enrolled_or_403(request.user, target_course)
        if denied:
            return denied

    render_data = exercise.get_safe_render_data()
    # Attach prior attempt summary for this learner
    prior_attempts = ExerciseAttempt.objects.filter(learner=request.user, exercise=exercise).order_by('-created_at')
    render_data['attempts_count'] = prior_attempts.count()
    render_data['best_score'] = max([a.score for a in prior_attempts], default=0)
    render_data['is_solved'] = prior_attempts.filter(is_correct=True).exists()

    return JsonResponse({'status': 'success', 'exercise': render_data})

@login_required
@require_POST
def api_intro_challenge_submit(request, lesson_id):
    """
    Engine 1: Learn by Trying Phase 1
    Learner submits their initial intuition before reading the lesson's main explanation.
    Stores attempt and unlocks the explanation.
    """
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    prediction = (data.get('prediction') or '').strip()

    # 1. Update lesson progress
    progress, _ = LessonProgress.objects.get_or_create(learner=request.user, lesson=lesson)
    progress.intro_challenge_attempted = True
    progress.intro_challenge_answer = prediction
    progress.save()

    # 2. Record dedicated LearnByTryingAttempt
    lbt_attempt, _ = LearnByTryingAttempt.objects.get_or_create(
        learner=request.user,
        lesson=lesson,
        defaults={'initial_prediction': prediction}
    )
    lbt_attempt.initial_prediction = prediction
    lbt_attempt.explanation_unlocked = True

    is_match = False
    feedback = "Initial prediction recorded! You can now explore the lesson explanation below to verify your reasoning."
    if lesson.intro_challenge_expected_answer:
        is_match = (prediction.lower() == lesson.intro_challenge_expected_answer.strip().lower())
        if is_match:
            feedback = "Spot on initial intuition! Dive into the lesson explanation to see the complete underlying theory."
        else:
            feedback = "Thoughtful prediction! Now examine the explanation below to discover how the mechanism really functions."

    lbt_attempt.initial_feedback = feedback
    lbt_attempt.save()

    return JsonResponse({
        'status': 'success',
        'attempted': True,
        'is_match': is_match,
        'feedback': feedback,
        'explanation_unlocked': True,
        'has_followup': bool(lesson.followup_challenge_prompt or lesson.followup_challenge_code)
    })

@login_required
@require_POST
def api_followup_challenge_submit(request, lesson_id):
    """
    Engine 1: Learn by Trying Phase 2
    After reviewing the lesson explanation, learner attempts a follow-up challenge.
    Compares initial prediction vs final answer to track genuine learning gains.
    """
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    followup_answer = (data.get('followup_answer') or '').strip()

    lbt_attempt, _ = LearnByTryingAttempt.objects.get_or_create(
        learner=request.user,
        lesson=lesson,
        defaults={'initial_prediction': followup_answer}
    )

    is_correct = False
    expected = (lesson.followup_challenge_expected_answer or lesson.intro_challenge_expected_answer or '').strip()
    if expected:
        is_correct = (followup_answer.lower() == expected.lower())
    else:
        is_correct = len(followup_answer) > 0

    # Determine if understanding improved
    improved = is_correct and (lbt_attempt.initial_prediction.lower() != followup_answer.lower())
    if is_correct and not lbt_attempt.understanding_improved:
        improved = True

    lbt_attempt.followup_answer = followup_answer
    lbt_attempt.followup_feedback = "Excellent! You refined your mental model after studying the explanation." if is_correct else "Keep reviewing the key concept takeaways to cement your understanding."
    lbt_attempt.followup_submitted_at = timezone.now()
    lbt_attempt.understanding_improved = improved
    lbt_attempt.comparison_notes = f"Initial: '{lbt_attempt.initial_prediction[:80]}' -> Followup: '{followup_answer[:80]}'"
    lbt_attempt.save()

    return JsonResponse({
        'status': 'success',
        'is_correct': is_correct,
        'understanding_improved': improved,
        'initial_prediction': lbt_attempt.initial_prediction,
        'followup_answer': followup_answer,
        'feedback': lbt_attempt.followup_feedback
    })

@login_required
def api_learn_by_trying_comparison(request, lesson_id):
    """Returns side-by-side comparison of initial vs followup attempts."""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied

    lbt = LearnByTryingAttempt.objects.filter(learner=request.user, lesson=lesson).first()
    if not lbt:
        return JsonResponse({'status': 'empty', 'message': 'No Learn by Trying attempts recorded yet.'})

    return JsonResponse({
        'status': 'success',
        'initial_prediction': lbt.initial_prediction,
        'initial_submitted_at': lbt.initial_submitted_at.isoformat() if lbt.initial_submitted_at else None,
        'initial_feedback': lbt.initial_feedback,
        'followup_answer': lbt.followup_answer,
        'followup_submitted_at': lbt.followup_submitted_at.isoformat() if lbt.followup_submitted_at else None,
        'followup_feedback': lbt.followup_feedback,
        'understanding_improved': lbt.understanding_improved,
        'comparison_notes': lbt.comparison_notes
    })

@login_required
@require_POST
def api_exercise_submit(request, exercise_id):
    """
    Engine 1: Practice Engine multi-activity evaluation with
    sandbox execution, rubric assessment, retry tracking, and adaptive recommendations.
    """
    exercise = get_object_or_404(Exercise, id=exercise_id)
    target_course = exercise.course or (exercise.lesson.module.course if exercise.lesson else None)
    if target_course:
        denied = _enrolled_or_403(request.user, target_course)
        if denied:
            return denied

    try:
        submitted_data = json.loads(request.body.decode('utf-8'))
    except Exception:
        submitted_data = request.POST.dict()

    submitted_code = submitted_data.get('code', '')
    submitted_answer = submitted_data.get('answer', '').strip()
    hints_viewed = int(submitted_data.get('hints_viewed', 0) or 0)
    response_time = float(submitted_data.get('response_time', 0.0) or 0.0)

    # Calculate attempt number & retry status
    prior_attempts = ExerciseAttempt.objects.filter(learner=request.user, exercise=exercise)
    attempt_num = prior_attempts.count() + 1
    is_retry = prior_attempts.exists()

    # Run complete evaluation via PracticeEvaluator
    eval_result = PracticeEvaluator.evaluate_submission(exercise, submitted_data)

    # Save student attempt record
    raw_sub = submitted_code if exercise.activity_type in (Exercise.ActivityType.CODE_RUN, 'CODE') else (
        submitted_answer or json.dumps(submitted_data)
    )

    attempt = ExerciseAttempt.objects.create(
        learner=request.user,
        exercise=exercise,
        is_initial_attempt=(attempt_num == 1),
        attempt_number=attempt_num,
        is_retry=is_retry,
        submitted_answer=raw_sub,
        is_correct=eval_result['is_correct'],
        status=eval_result.get('status', 'EVALUATED'),
        hints_viewed=hints_viewed,
        score=eval_result['score'],
        response_time_seconds=response_time,
        feedback=eval_result['feedback'],
        rubric_breakdown=eval_result.get('rubric_breakdown', {}),
        test_case_results=eval_result.get('test_case_results', []),
        execution_stdout=eval_result.get('stdout', ''),
        execution_stderr=eval_result.get('stderr', ''),
    )

    # Record meaningful activity towards streak
    if hasattr(request.user, 'streak'):
        request.user.streak.record_meaningful_activity()

    # Check for achievements
    AchievementService.evaluate_learner_achievements(request.user)

    # Query Adaptive Difficulty Service for recommendation
    adaptive_rec = AdaptiveLearningService.recommend_next_activity(
        request.user, exercise, course=target_course
    )

    response_payload = {
        'status': 'success',
        'is_correct': eval_result['is_correct'],
        'score': eval_result['score'],
        'feedback': eval_result['feedback'],
        'stdout': eval_result.get('stdout', ''),
        'stderr': eval_result.get('stderr', ''),
        'test_case_results': eval_result.get('test_case_results', []),
        'rubric_breakdown': eval_result.get('rubric_breakdown', {}),
        'attempt_number': attempt_num,
        'is_retry': is_retry,
        'adaptive_recommendation': adaptive_rec
    }

    # Only show complete explanation after correct attempt or after >= 3 retries
    if eval_result['is_correct'] or attempt_num >= 3:
        response_payload['complete_explanation'] = exercise.complete_explanation

    return JsonResponse(response_payload)

@login_required
@require_POST
def api_exercise_hint(request, exercise_id):
    """
    Engine 1: Progressive Guidance Hint Provider
    Hint Sequence:
    Hint 1: General direction.
    Hint 2: Identify relevant concept.
    Hint 3: Highlight likely mistake.
    Hint 4: Worked example.
    Final: Complete explanation.
    Never exposes correct answers prematurely.
    """
    exercise = get_object_or_404(Exercise, id=exercise_id)
    target_course = exercise.course or (exercise.lesson.module.course if exercise.lesson else None)
    if target_course:
        denied = _enrolled_or_403(request.user, target_course)
        if denied:
            return denied

    level = _safe_int(request.POST.get('level', 1) or 1, default=1, min_val=1)
    hint_content = ""
    level_title = ""

    if level == 1:
        hint_content = exercise.hint_1 or "Hint 1: Think carefully about the foundational rules and requirements of this problem."
        level_title = "Hint 1: General Direction"
    elif level == 2:
        hint_content = exercise.hint_2 or "Hint 2: Focus on the core concept and how data flows through the operation."
        level_title = "Hint 2: Relevant Concept"
    elif level == 3:
        hint_content = exercise.hint_3 or "Hint 3: Check for common pitfalls, off-by-one errors, or type mismatches."
        level_title = "Hint 3: Likely Mistake"
    elif level == 4:
        hint_content = exercise.worked_example or "Hint 4: Consider how a simplified or step-by-step example is evaluated."
        level_title = "Hint 4: Worked Example"
    else:
        hint_content = exercise.complete_explanation or "Final: Review the core concept takeaway and canonical solution strategy."
        level_title = "Final: Complete Explanation"

    return JsonResponse({
        'status': 'success',
        'level': level,
        'level_title': level_title,
        'hint': hint_content,
        'max_levels': 5
    })

@login_required
def api_adaptive_recommendation(request, exercise_id):
    """On-demand endpoint to get adaptive next activity recommendation."""
    exercise = get_object_or_404(Exercise, id=exercise_id)
    target_course = exercise.course or (exercise.lesson.module.course if exercise.lesson else None)
    if target_course:
        denied = _enrolled_or_403(request.user, target_course)
        if denied:
            return denied

    recommendation = AdaptiveLearningService.recommend_next_activity(request.user, exercise, course=target_course)
    return JsonResponse({'status': 'success', 'recommendation': recommendation})

@login_required
def api_learner_performance(request):
    """Personal performance metrics, repeated mistakes, and topic mastery."""
    course_id = request.GET.get('course_id')
    course = None
    if course_id:
        course = get_object_or_404(Course, id=course_id)
    summary = PerformanceAnalyticsService.get_learner_performance_summary(request.user, course=course)
    return JsonResponse({'status': 'success', 'performance': summary})


# --- ENGINE 2: MEMORY ENGINE (Spaced Revision & Memory Engine) ---

@login_required
def revision_center(request):
    """
    Main Spaced Revision Center dashboard displaying due, overdue, upcoming,
    and all flashcards with active recall scheduling.
    Supports filtering by course and topic.
    """
    course_id = request.GET.get('course') or request.GET.get('course_id')
    topic = request.GET.get('topic', '').strip()

    fc_summary = FlashcardService.get_revision_dashboard_summary(
        request.user,
        course_id=course_id,
        topic=topic
    )
    legacy_summary = SpacedRevisionService.get_dashboard_summary(request.user)

    # If student has enrolled courses with lessons but no cards, seed initial revision items
    if legacy_summary['total_cards'] == 0:
        enrollments = Enrollment.objects.filter(learner=request.user).select_related('course')
        for enr in enrollments:
            for mod in enr.course.modules.all():
                for les in mod.lessons.all()[:3]:
                    AutomaticRevisionGenerator.create_revision_items_from_lesson(les, learner=request.user)
        legacy_summary = SpacedRevisionService.get_dashboard_summary(request.user)

    recommendations = RevisionRecommendationService.get_recommendations(request.user)
    topic_masteries = TopicMastery.objects.filter(learner=request.user).order_by('-mastery_score')[:10]

    return render(request, 'learner_app/revision_center.html', {
        'summary': legacy_summary,
        'fc_summary': fc_summary,
        'recommendations': recommendations,
        'topic_masteries': topic_masteries,
    })


@login_required
def revision_session(request):
    """
    Interactive Spaced Revision player view.
    Loads active recall flashcards due for revision.
    Supports optional filters: course_id, lesson_id, topic.
    """
    course_id = request.GET.get('course_id') or request.GET.get('course')
    lesson_id = request.GET.get('lesson_id') or request.GET.get('lesson')
    topic = request.GET.get('topic', '').strip()

    due_progresses = FlashcardService.get_due_flashcards(
        request.user,
        course_id=course_id,
        lesson_id=lesson_id,
        topic=topic
    )

    cards = []
    for p in due_progresses:
        fc = p.flashcard
        cards.append({
            'id': fc.id,
            'concept_title': fc.topic or (fc.lesson.title if fc.lesson else (fc.course.title if fc.course else 'Personal Card')),
            'prompt_question': fc.front,
            'expected_answer': fc.back,
            'code_snippet': fc.code_snippet,
            'course': fc.course,
            'lesson': fc.lesson,
            'is_personal': fc.is_personal(),
            'last_reviewed_at': p.last_reviewed_at,
            'successful_reviews': p.successful_reviews,
        })

    # If no flashcards due from Flashcard model, fallback to legacy RevisionCard if available
    if not cards:
        legacy_summary = SpacedRevisionService.get_dashboard_summary(request.user)
        for c in legacy_summary.get('due_cards', []):
            cards.append(c)

    return render(request, 'learner_app/revision_session.html', {
        'cards': cards,
        'course_id': course_id,
        'lesson_id': lesson_id,
    })


@login_required
@require_POST
def api_flashcard_review(request, card_id):
    """
    Processes active recall rating (Again, Hard, Good) for a flashcard.
    Calculates next revision date on backend and updates review history.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    raw_rating = data.get('rating') or data.get('quality') or 'GOOD'
    if str(raw_rating) in ('1', '0'):
        rating_str = 'AGAIN'
    elif str(raw_rating) in ('2', '3'):
        rating_str = 'HARD'
    elif str(raw_rating) in ('4', '5'):
        rating_str = 'GOOD'
    else:
        rating_str = str(raw_rating).upper()

    res = FlashcardService.record_review(request.user, card_id, rating_str)
    if res.get('status') == 'error':
        return JsonResponse(res, status=res.get('code', 400))

    AchievementService.evaluate_learner_achievements(request.user)
    try:
        from .services.challenge_service import ChallengeService
        ChallengeService.evaluate_and_update_challenges(request.user)
    except Exception:
        pass
    return JsonResponse(res)


@login_required
def api_flashcard_planner_stats(request):
    """
    Returns flashcard revision stats for the Study Planner:
    - Number of flashcards due today
    """
    now = timezone.now()
    today_end = timezone.make_aware(timezone.datetime.combine(now.date(), timezone.datetime.max.time()))
    accessible = FlashcardService.get_accessible_flashcards(request.user)
    FlashcardService.ensure_progress_records(request.user, accessible)
    due_today_count = FlashcardProgress.objects.filter(
        learner=request.user,
        flashcard__in=accessible,
        next_review_at__lte=today_end
    ).count()

    return JsonResponse({
        'status': 'success',
        'due_today_count': due_today_count,
    })


@login_required
@require_POST
def api_flashcard_create_revision_task(request):
    """
    Creates a StudyTask of type REVISION scheduled for today in the Study Planner.
    """
    today = timezone.now().date()
    existing = StudyTask.objects.filter(
        learner=request.user,
        scheduled_date=today,
        task_type=StudyTask.TaskType.REVISION,
        is_completed=False
    ).first()

    if existing:
        return JsonResponse({
            'status': 'success',
            'task_id': existing.id,
            'message': 'A revision task is already scheduled for today.',
            'already_existed': True
        })

    task = StudyTask.objects.create(
        learner=request.user,
        title='Daily Flashcard Revision',
        description='Revise due active recall flashcards to maintain retention.',
        task_type=StudyTask.TaskType.REVISION,
        priority=StudyTask.Priority.HIGH,
        scheduled_date=today,
        due_date=today,
        estimated_minutes=15
    )

    return JsonResponse({
        'status': 'success',
        'task_id': task.id,
        'message': 'Revision task added to your Study Planner for today!',
        'already_existed': False
    })


@login_required
@require_POST
def api_card_review(request, card_id):
    """Processes review rating, delegating to FlashcardService or RevisionCard."""
    raw_rating = request.POST.get('quality') or request.POST.get('rating') or 4

    # Check if Flashcard exists first
    fc = Flashcard.objects.filter(id=card_id).first()
    if fc and fc.is_visible_to(request.user):
        if str(raw_rating) in ('1', '0'):
            rating_str = 'AGAIN'
        elif str(raw_rating) in ('2', '3'):
            rating_str = 'HARD'
        elif str(raw_rating) in ('4', '5'):
            rating_str = 'GOOD'
        else:
            rating_str = str(raw_rating).upper()
        res = FlashcardService.record_review(request.user, card_id, rating_str)
        AchievementService.evaluate_learner_achievements(request.user)
        return JsonResponse(res)

    card = get_object_or_404(RevisionCard, id=card_id, learner=request.user)
    
    # Process RevisionCard
    updated_card = SpacedRevisionService.process_review_card(card, raw_rating)
    
    # If matching RevisionSchedule exists, synchronize it
    schedule = RevisionSchedule.objects.filter(
        learner=request.user,
        revision_item__course=card.course,
        revision_item__title=card.concept_title
    ).first()
    if schedule:
        SpacedRevisionService.process_review_schedule(schedule, str(raw_rating))

    AchievementService.evaluate_learner_achievements(request.user)
    
    return JsonResponse({
        'status': 'success',
        'ease_factor': updated_card.ease_factor,
        'interval_days': updated_card.interval_days,
        'next_review_date': str(updated_card.next_review_date),
        'state': updated_card.get_state_display()
    })


@login_required
@require_POST
def api_revision_session_start(request):
    """
    Starts an interactive RevisionSession.
    Payload: session_type (optional), course_id (optional), limit (optional, default 10)
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    session_type = data.get('session_type', RevisionSession.SessionType.DAILY_REVIEW)
    course_id = data.get('course_id')
    limit = int(data.get('limit', 10) or 10)

    session, first_item, total = RevisionSessionService.start_session(
        learner=request.user,
        session_type=session_type,
        course_id=course_id,
        limit=limit
    )

    return JsonResponse({
        'status': 'success',
        'session_id': session.id,
        'session_type': session.session_type,
        'items_total': total,
        'first_item': first_item,
    })


@login_required
def api_revision_session_next(request, session_id):
    """Fetches the next unreviewed item for an active revision session."""
    session = get_object_or_404(RevisionSession, id=session_id, learner=request.user)
    next_item = RevisionSessionService.get_next_item(session)
    return JsonResponse({
        'status': 'success',
        'session_id': session.id,
        'is_completed': session.is_completed,
        'items_completed': session.items_completed,
        'items_total': session.items_total,
        'next_item': next_item,
    })


@login_required
@require_POST
def api_revision_session_review(request, session_id):
    """
    Submits recall response for a revision item in an active session:
    rating: 'AGAIN', 'HARD', 'GOOD', 'EASY'
    """
    session = get_object_or_404(RevisionSession, id=session_id, learner=request.user)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    schedule_id = data.get('schedule_id')
    if not schedule_id:
        return JsonResponse({'status': 'error', 'message': 'schedule_id is required'}, status=400)

    rating = data.get('rating') or data.get('quality') or 'GOOD'
    response_time = int(data.get('response_time_seconds', 0) or 0)
    provided_answer = data.get('provided_answer', '')

    result = RevisionSessionService.submit_review(
        session=session,
        schedule_id=int(schedule_id),
        response_rating=rating,
        response_time_seconds=response_time,
        provided_answer=provided_answer
    )

    AchievementService.evaluate_learner_achievements(request.user)
    return JsonResponse(result)


@login_required
@require_POST
def api_revision_session_complete(request, session_id):
    """Finalizes an active revision session and returns completion statistics."""
    session = get_object_or_404(RevisionSession, id=session_id, learner=request.user)
    stats = RevisionSessionService.complete_session(session)
    return JsonResponse({
        'status': 'success',
        'session_id': session.id,
        'is_completed': True,
        'stats': stats,
    })


@login_required
def api_revision_recommendations(request):
    """Returns curated revision recommendations (urgent, struggling, forgotten, micro-challenge)."""
    limit = _safe_int(request.GET.get('limit', 5) or 5, default=5, min_val=1, max_val=100)
    recs = RevisionRecommendationService.get_recommendations(request.user, limit=limit)
    return JsonResponse({
        'status': 'success',
        'recommendations': recs,
    })


@login_required
def api_topic_mastery(request, course_id):
    """Returns topic mastery learning indicators for a learner in a course."""
    course = get_object_or_404(Course, id=course_id)
    masteries = TopicMasteryService.get_course_topic_mastery(request.user, course)
    data = [
        {
            'topic_name': tm.topic_name,
            'mastery_score': tm.mastery_score,
            'confidence_score': tm.confidence_score,
            'status_level': tm.status_level,
            'total_attempts': tm.total_attempts,
            'recent_accuracy': tm.recent_accuracy,
            'estimated_decay_date': tm.estimated_decay_date.isoformat() if tm.estimated_decay_date else None,
        }
        for tm in masteries
    ]
    return JsonResponse({
        'status': 'success',
        'course_id': course.id,
        'course_title': course.title,
        'topic_masteries': data,
    })


@login_required
@require_POST
def api_generate_lesson_revision(request, lesson_id):
    """Explicitly triggers automatic revision item generation for an eligible lesson."""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied

    items = AutomaticRevisionGenerator.create_revision_items_from_lesson(lesson, learner=request.user)
    return JsonResponse({
        'status': 'success',
        'lesson_id': lesson.id,
        'items_created_or_found': len(items),
        'items': [{'id': it.id, 'title': it.title, 'type': it.item_type} for it in items]
    })


@login_required
@require_POST
def api_flashcard_deck_create(request):
    """Allows a learner or instructor to create a custom flashcard deck."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title', '').strip()
    if not title:
        return JsonResponse({'status': 'error', 'message': 'Title is required'}, status=400)

    course_id = data.get('course_id')
    course = Course.objects.filter(id=course_id).first() if course_id else None

    deck = FlashcardDeck.objects.create(
        title=title,
        description=data.get('description', '').strip(),
        course=course,
        creator=request.user,
        is_public=data.get('is_public', True) in (True, 'true', '1')
    )

    return JsonResponse({
        'status': 'success',
        'deck_id': deck.id,
        'title': deck.title,
    })


@login_required
@require_POST
def api_flashcard_add(request, deck_id):
    """Adds a flashcard to a deck and generates an associated RevisionItem."""
    deck = get_object_or_404(FlashcardDeck, id=deck_id)
    if deck.creator != request.user and not request.user.is_admin_user():
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    front = data.get('front', '').strip()
    back = data.get('back', '').strip()
    if not front or not back:
        return JsonResponse({'status': 'error', 'message': 'Front and Back content required'}, status=400)

    card = Flashcard.objects.create(
        deck=deck,
        front=front,
        back=back,
        code_snippet=data.get('code_snippet', '').strip(),
        hint=data.get('hint', '').strip(),
    )

    # If deck is linked to a course, also create a RevisionItem
    if deck.course:
        rev_item = RevisionItem.objects.create(
            course=deck.course,
            flashcard=card,
            creator=request.user,
            origin_type=RevisionItem.OriginType.LEARNER_FLASHCARD if request.user.is_learner_user() else RevisionItem.OriginType.INSTRUCTOR_FLASHCARD,
            item_type=RevisionItem.ItemType.FLASHCARD,
            title=f"Flashcard: {front[:40]}",
            prompt=front,
            answer=back,
            code_snippet=card.code_snippet,
            topic_tag=deck.title[:100],
            is_active=True,
        )
        RevisionSchedule.objects.get_or_create(
            learner=request.user,
            revision_item=rev_item,
            defaults={'next_review_date': timezone.now().date()}
        )

    return JsonResponse({
        'status': 'success',
        'card_id': card.id,
        'deck_id': deck.id,
    })


# --- BOOKMARKS & NOTES ---

@login_required
@require_POST
def api_toggle_bookmark(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied
    note_text = request.POST.get('note', '').strip()[:255]
    
    bm = Bookmark.objects.filter(learner=request.user, lesson=lesson).first()
    if request.POST.get('mode') == 'note':
        # Save (or clear) the note; this never removes the bookmark.
        if bm:
            bm.note = note_text
            bm.save(update_fields=['note'])
        else:
            bm = Bookmark.objects.create(learner=request.user, lesson=lesson, note=note_text)
        return JsonResponse({'status': 'saved', 'bookmarked': True, 'note': bm.note})

    # Default: toggle the bookmark on/off
    if bm:
        bm.delete()
        return JsonResponse({'status': 'removed', 'bookmarked': False, 'note': ''})
    bm = Bookmark.objects.create(learner=request.user, lesson=lesson, note=note_text)
    return JsonResponse({'status': 'created', 'bookmarked': True, 'note': bm.note})

@login_required
def bookmark_list(request):
    bookmarks = Bookmark.objects.filter(learner=request.user).select_related('lesson', 'lesson__module', 'lesson__module__course').order_by('-created_at')
    return render(request, 'learner_app/bookmark_list.html', {'bookmarks': bookmarks})


# --- DISCUSSIONS (Q&A FORUMS) ---

@login_required
def course_discussions(request, course_slug):
    course = get_object_or_404(Course, slug=course_slug)
    gate = _community_gate(request, course)
    if gate:
        return gate
    
    discussions = Discussion.objects.filter(course=course).select_related('author', 'lesson').prefetch_related('replies__author')

    # Search filter
    q = request.GET.get('q', '').strip()
    if q:
        discussions = discussions.filter(Q(title__icontains=q) | Q(content__icontains=q))

    # Lesson filter
    lesson_id = request.GET.get('lesson') or request.GET.get('lesson_id')
    selected_lesson = None
    if lesson_id:
        try:
            lid = int(lesson_id)
            selected_lesson = Lesson.objects.filter(id=lid, module__course=course).first()
            if selected_lesson:
                discussions = discussions.filter(lesson=selected_lesson)
        except ValueError:
            pass

    # Status filter
    status_filter = request.GET.get('status', 'all').lower()
    if status_filter == 'unanswered':
        discussions = discussions.annotate(r_count=Count('replies')).filter(r_count=0)
    elif status_filter == 'answered':
        discussions = discussions.annotate(r_count=Count('replies')).filter(r_count__gt=0)
    elif status_filter == 'solved':
        discussions = discussions.filter(is_solved=True)
    elif status_filter == 'unsolved':
        discussions = discussions.filter(is_solved=False)

    discussions = discussions.order_by('-created_at')

    # Create question
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()
        post_lesson_id = request.POST.get('lesson_id')

        les = None
        if post_lesson_id:
            try:
                les_id = int(post_lesson_id)
                les = Lesson.objects.filter(id=les_id, module__course=course).first()
                if not les:
                    messages.error(request, "Selected lesson is invalid or does not belong to this course.")
                    return redirect('learner:course_discussions', course_slug=course.slug)
            except ValueError:
                messages.error(request, "Invalid lesson specified.")
                return redirect('learner:course_discussions', course_slug=course.slug)

        if not title or not content:
            messages.error(request, "Please provide both a title and details for your question.")
            return redirect('learner:course_discussions', course_slug=course.slug)

        d = Discussion.objects.create(
            course=course,
            lesson=les,
            author=request.user,
            title=title,
            content=content
        )

        # Notify instructor
        messages.success(request, "Your question has been posted.")
        return redirect('learner:discussion_detail', course_slug=course.slug, discussion_id=d.id)

    # Counts
    total_count = Discussion.objects.filter(course=course).count()
    unanswered_count = Discussion.objects.filter(course=course).annotate(r_count=Count('replies')).filter(r_count=0).count()
    solved_count = Discussion.objects.filter(course=course, is_solved=True).count()

    paginator = Paginator(discussions, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    params = request.GET.copy()
    if 'page' in params:
        del params['page']
    query_string = params.urlencode()

    return render(request, 'learner_app/discussions.html', {
        'course': course,
        'discussions': page_obj,
        'page_obj': page_obj,
        'query_string': query_string,
        'total_count': total_count,
        'unanswered_count': unanswered_count,
        'solved_count': solved_count,
        'selected_lesson': selected_lesson,
        'status_filter': status_filter,
        'q': q,
    })


@login_required
def discussion_detail(request, course_slug, discussion_id):
    course = get_object_or_404(Course, slug=course_slug)
    gate = _community_gate(request, course)
    if gate:
        return gate
    discussion = get_object_or_404(Discussion, id=discussion_id, course=course)

    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if not content:
            messages.error(request, "Reply content cannot be empty.")
            return redirect('learner:discussion_detail', course_slug=course.slug, discussion_id=discussion.id)

        is_inst = (request.user == course.instructor or getattr(request.user, 'is_admin_user', lambda: False)())
        reply = DiscussionReply.objects.create(
            discussion=discussion,
            author=request.user,
            content=content,
            is_instructor_answer=is_inst
        )

        # Notify question author if different user
        messages.success(request, "Reply posted successfully.")
        return redirect('learner:discussion_detail', course_slug=course.slug, discussion_id=discussion.id)

    can_edit = discussion.can_edit(request.user)
    can_delete = discussion.can_delete(request.user)

    return render(request, 'learner_app/discussion_detail.html', {
        'course': course,
        'discussion': discussion,
        'can_edit': can_edit,
        'can_delete': can_delete,
    })


# --- COURSE REVIEWS ---

@login_required
@require_POST
def api_course_review(request, course_slug):
    course = get_object_or_404(Course, slug=course_slug)
    if not Enrollment.objects.filter(learner=request.user, course=course).exists():
        return JsonResponse({'status': 'error', 'message': 'Only enrolled learners can review this course.'}, status=403)
    try:
        rating = int(request.POST.get('rating', 5) or 5)
    except (TypeError, ValueError):
        rating = 5
    comment = request.POST.get('comment', '').strip()[:2000]
    
    if not comment:
        return JsonResponse({'status': 'error', 'message': 'Review comment cannot be empty.'}, status=400)

    rev, created = CourseReview.objects.update_or_create(
        learner=request.user,
        course=course,
        defaults={'rating': min(5, max(1, rating)), 'comment': comment}
    )
    
    # Recalculate course average rating
    all_reviews = course.reviews.all()
    cnt = all_reviews.count()
    if cnt > 0:
        avg = sum(r.rating for r in all_reviews) / cnt
        course.average_rating = round(avg, 2)
        course.review_count = cnt
        course.save(update_fields=['average_rating', 'review_count'])

    return JsonResponse({
        'status': 'success',
        'rating': rev.rating,
        'comment': rev.comment,
        'average_rating': float(course.average_rating),
        'review_count': course.review_count
    })


# --- STUDY GROUPS ---

@login_required
def study_group_list(request, course_slug):
    course = get_object_or_404(Course, slug=course_slug)
    gate = _community_gate(request, course)
    if gate:
        return gate
    groups = course.study_groups.prefetch_related('members').annotate(member_count=Count('members')).order_by('-created_at')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        desc = request.POST.get('description', '').strip()
        try:
            max_m = min(50, max(2, int(request.POST.get('max_members', 10) or 10)))
        except (TypeError, ValueError):
            max_m = 10
        if name:
            sg = StudyGroup.objects.create(course=course, creator=request.user, name=name, description=desc, max_members=max_m)
            sg.members.add(request.user)
            messages.success(request, f"Study group '{name}' created!")
            return redirect('learner:study_group_detail', course_slug=course.slug, group_id=sg.id)

    return render(request, 'learner_app/study_groups.html', {'course': course, 'groups': groups})

@login_required
def study_group_detail(request, course_slug, group_id):
    course = get_object_or_404(Course, slug=course_slug)
    gate = _community_gate(request, course)
    if gate:
        return gate
    group = get_object_or_404(StudyGroup, id=group_id, course=course)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'join':
            if group.members.count() < group.max_members:
                group.members.add(request.user)
                messages.success(request, f"Joined {group.name}!")
            else:
                messages.error(request, "This study group is already full.")
            return redirect('learner:study_group_detail', course_slug=course.slug, group_id=group.id)
        elif action == 'leave':
            group.members.remove(request.user)
            messages.info(request, f"Left {group.name}.")
            return redirect('learner:study_group_list', course_slug=course.slug)
        else:
            # Post message
            msg_content = request.POST.get('content', '').strip()
            if msg_content and request.user in group.members.all():
                StudyGroupMessage.objects.create(group=group, author=request.user, content=msg_content)
                return redirect('learner:study_group_detail', course_slug=course.slug, group_id=group.id)

    is_member = request.user in group.members.all()
    messages_list = group.messages.select_related('author').order_by('created_at')[:100]
    return render(request, 'learner_app/study_group_detail.html', {
        'course': course,
        'group': group,
        'is_member': is_member,
        'messages_list': messages_list
    })


@login_required
def study_goals_view(request):
    LearnerProfile.objects.get_or_create(user=request.user)  # instructors/admins visiting My Progress need a profile too
    streak, _ = LearningStreak.objects.get_or_create(learner=request.user)
    goal, _ = StudyGoal.objects.get_or_create(learner=request.user)
    achievements = Achievement.objects.all()
    unlocked_ids = set(LearnerAchievement.objects.filter(learner=request.user).values_list('achievement_id', flat=True))
    
    if request.method == 'POST':
        goal.target_daily_minutes = int(request.POST.get('target_daily_minutes', 30) or 30)
        goal.target_weekly_days = int(request.POST.get('target_weekly_days', 5) or 5)
        goal.target_daily_lessons = int(request.POST.get('target_daily_lessons', 1) or 1)
        goal.target_daily_exercises = int(request.POST.get('target_daily_exercises', 2) or 2)
        goal.target_daily_revisions = int(request.POST.get('target_daily_revisions', 5) or 5)
        goal_type = request.POST.get('goal_type')
        if goal_type in StudyGoal.GoalType.values:
            goal.goal_type = goal_type
        goal.save()
        messages.success(request, "Study goals updated successfully!")
        return redirect('learner:goals')

    daily_plan = StudyPlannerService.get_daily_plan(request.user)
    weekly_plan = StudyPlannerService.get_weekly_plan(request.user)
    progression = LevelService.get_progression_summary(request.user)
    weekly_activity = streak.get_weekly_activity()
    milestones = CustomMilestone.objects.filter(learner=request.user)
    leaderboard = LeaderboardService.get_weekly_points_leaderboard(limit=5)

    return render(request, 'learner_app/goals.html', {
        'streak': streak,
        'goal': goal,
        'achievements': achievements,
        'unlocked_ids': unlocked_ids,
        'daily_plan': daily_plan,
        'weekly_plan': weekly_plan,
        'progression': progression,
        'weekly_activity': weekly_activity,
        'milestones': milestones,
        'leaderboard': leaderboard,
    })


# --- SPRINT 5: MOTIVATION & LEARNING HABITS APIS ---

@login_required
@require_POST
def api_goal_update(request):
    """Updates learner daily/weekly study goals and targets."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    goal, _ = StudyGoal.objects.get_or_create(learner=request.user)
    if 'target_daily_minutes' in data:
        goal.target_daily_minutes = max(5, int(data['target_daily_minutes']))
    if 'target_weekly_days' in data:
        goal.target_weekly_days = max(1, min(7, int(data['target_weekly_days'])))
    if 'target_daily_lessons' in data:
        goal.target_daily_lessons = max(0, int(data['target_daily_lessons']))
    if 'target_daily_exercises' in data:
        goal.target_daily_exercises = max(0, int(data['target_daily_exercises']))
    if 'target_daily_revisions' in data:
        goal.target_daily_revisions = max(0, int(data['target_daily_revisions']))
    if 'goal_type' in data and data['goal_type'] in StudyGoal.GoalType.values:
        goal.goal_type = data['goal_type']
    goal.save()

    return JsonResponse({
        'status': 'success',
        'goal': {
            'target_daily_minutes': goal.target_daily_minutes,
            'target_weekly_days': goal.target_weekly_days,
            'target_daily_lessons': goal.target_daily_lessons,
            'target_daily_exercises': goal.target_daily_exercises,
            'target_daily_revisions': goal.target_daily_revisions,
            'goal_type': goal.goal_type,
        }
    })


@login_required
def api_goal_progress(request):
    """Returns actual completed activities today and weekly progress."""
    goal, _ = StudyGoal.objects.get_or_create(learner=request.user)
    daily = goal.get_daily_progress()
    streak, _ = LearningStreak.objects.get_or_create(learner=request.user)
    weekly_map = streak.get_weekly_activity()
    return JsonResponse({
        'status': 'success',
        'daily_progress': daily,
        'current_streak_days': streak.current_streak_days,
        'longest_streak_days': streak.longest_streak_days,
        'weekly_activity': weekly_map,
    })


@login_required
@require_POST
def api_milestone_create(request):
    """Creates a custom learner learning milestone."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title', '').strip()
    target_metric = data.get('target_metric', CustomMilestone.Metric.LESSONS_COMPLETED)
    target_value = int(data.get('target_value', 10) or 10)
    deadline = data.get('deadline') or None

    if not title:
        return JsonResponse({'status': 'error', 'message': 'Title is required'}, status=400)

    ms = CustomMilestone.objects.create(
        learner=request.user,
        title=title,
        target_metric=target_metric,
        target_value=max(1, target_value),
        deadline=deadline
    )
    ms.update_progress()

    return JsonResponse({
        'status': 'success',
        'milestone': {
            'id': ms.id,
            'title': ms.title,
            'target_metric': ms.target_metric,
            'target_value': ms.target_value,
            'current_value': ms.current_value,
            'is_completed': ms.is_completed,
            'deadline': ms.deadline.isoformat() if ms.deadline else None,
        }
    })


@login_required
def api_milestones_list(request):
    """Lists learner custom milestones with updated real-time progress."""
    milestones = CustomMilestone.objects.filter(learner=request.user)
    data = []
    for ms in milestones:
        ms.update_progress()
        data.append({
            'id': ms.id,
            'title': ms.title,
            'target_metric': ms.target_metric,
            'target_value': ms.target_value,
            'current_value': ms.current_value,
            'is_completed': ms.is_completed,
            'deadline': ms.deadline.isoformat() if ms.deadline else None,
        })
    return JsonResponse({'status': 'success', 'milestones': data})


@login_required
def api_planner_daily(request):
    """Fetches daily study plan tasks, goal progress, and active timer state."""
    date_str = request.GET.get('date')
    target_date = timezone.datetime.fromisoformat(date_str).date() if date_str else timezone.now().date()
    status_filter = request.GET.get('status', 'ALL').upper()
    sort_by = request.GET.get('sort', 'due_date')
    priority_filter = request.GET.get('priority')

    plan = StudyPlannerService.get_daily_plan(
        learner=request.user,
        target_date=target_date,
        status_filter=status_filter,
        sort_by=sort_by,
        priority_filter=priority_filter
    )
    return JsonResponse({'status': 'success', 'plan': plan})


@login_required
def api_planner_weekly(request):
    """Fetches weekly study plan calendar and scheduled tasks."""
    start_str = request.GET.get('start_date')
    start_date = timezone.datetime.fromisoformat(start_str).date() if start_str else None
    plan = StudyPlannerService.get_weekly_plan(request.user, start_date=start_date)
    return JsonResponse({'status': 'success', 'weekly_plan': plan})


@login_required
@require_POST
def api_planner_task_create(request):
    """Creates a new scheduled study task with title, description, priority, and due date."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title', '').strip()
    if not title:
        return JsonResponse({'status': 'error', 'message': 'Title is required'}, status=400)

    task_type = data.get('task_type', StudyTask.TaskType.CUSTOM)
    description = data.get('description', '').strip()
    priority = data.get('priority', StudyTask.Priority.MEDIUM)
    due_str = data.get('due_date') or data.get('scheduled_date')
    due_date = timezone.datetime.fromisoformat(due_str).date() if due_str else timezone.now().date()
    estimated_minutes = int(data.get('estimated_minutes', 20) or 20)
    course_id = data.get('course_id') or None
    lesson_id = data.get('lesson_id') or None

    try:
        task = StudyPlannerService.create_task(
            learner=request.user,
            title=title,
            description=description,
            task_type=task_type,
            priority=priority,
            scheduled_date=due_date,
            due_date=due_date,
            course_id=course_id,
            lesson_id=lesson_id,
            estimated_minutes=estimated_minutes
        )
        return JsonResponse({
            'status': 'success',
            'task': {
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'priority': task.priority,
                'priority_display': task.get_priority_display(),
                'task_type': task.task_type,
                'task_type_display': task.get_task_type_display(),
                'due_date': task.due_date.isoformat() if task.due_date else task.scheduled_date.isoformat(),
                'scheduled_date': task.scheduled_date.isoformat(),
                'estimated_minutes': task.estimated_minutes,
                'is_completed': task.is_completed,
                'status': task.status,
            }
        })
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
@require_POST
def api_planner_task_update(request, task_id):
    """Updates an existing personal study task."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title')
    description = data.get('description')
    priority = data.get('priority')
    task_type = data.get('task_type')
    estimated_minutes = data.get('estimated_minutes')
    course_id = data.get('course_id')
    lesson_id = data.get('lesson_id')
    is_completed = data.get('is_completed')

    due_date = None
    due_str = data.get('due_date') or data.get('scheduled_date')
    if due_str:
        due_date = timezone.datetime.fromisoformat(due_str).date()

    try:
        task = StudyPlannerService.update_task(
            learner=request.user,
            task_id=task_id,
            title=title,
            description=description,
            due_date=due_date,
            priority=priority,
            task_type=task_type,
            course_id=course_id,
            lesson_id=lesson_id,
            estimated_minutes=estimated_minutes,
            is_completed=is_completed
        )
        return JsonResponse({
            'status': 'success',
            'task': {
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'priority': task.priority,
                'priority_display': task.get_priority_display(),
                'task_type': task.task_type,
                'due_date': task.due_date.isoformat() if task.due_date else task.scheduled_date.isoformat(),
                'estimated_minutes': task.estimated_minutes,
                'is_completed': task.is_completed,
                'status': task.status,
            }
        })
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
@require_POST
def api_planner_task_toggle(request, task_id):
    """Toggles completion of a task, logs study session, and awards points."""
    try:
        task = StudyPlannerService.toggle_task_completion(request.user, task_id)
        try:
            from .services.challenge_service import ChallengeService
            ChallengeService.evaluate_and_update_challenges(request.user)
        except Exception:
            pass
        return JsonResponse({
            'status': 'success',
            'task_id': task.id,
            'is_completed': task.is_completed,
            'status_label': task.status,
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
        })
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
@require_POST
def api_planner_task_delete(request, task_id):
    """Deletes a personal study task."""
    try:
        StudyPlannerService.delete_task(request.user, task_id)
        return JsonResponse({'status': 'success', 'task_id': task_id})
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
def api_planner_goal_get(request):
    """Gets daily study goal and actual progress for a given date."""
    date_str = request.GET.get('date')
    target_date = timezone.datetime.fromisoformat(date_str).date() if date_str else timezone.now().date()
    goal = StudyPlannerService.get_or_create_daily_goal(request.user, target_date=target_date)
    return JsonResponse({
        'status': 'success',
        'goal': goal.get_progress()
    })


@login_required
@require_POST
def api_planner_goal_set(request):
    """Sets or updates target study minutes and lesson goals for a date."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    date_str = data.get('date')
    target_date = timezone.datetime.fromisoformat(date_str).date() if date_str else timezone.now().date()
    target_study_minutes = data.get('target_study_minutes')
    target_lessons = data.get('target_lessons')

    progress = StudyPlannerService.update_daily_goal(
        learner=request.user,
        target_date=target_date,
        target_study_minutes=target_study_minutes,
        target_lessons=target_lessons
    )
    return JsonResponse({
        'status': 'success',
        'goal': progress,
        'goal_progress': progress
    })


# --- Study Session Tracking APIs ---

@login_required
def api_planner_session_status(request):
    """Checks for an active or paused study session and returns today's total study minutes."""
    data = StudyPlannerService.get_active_session(request.user)
    return JsonResponse({'status': 'success', **data})


@login_required
@require_POST
def api_planner_session_start(request):
    """Starts a study session (or resumes existing active session)."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    course_id = data.get('course_id') or None
    task_id = data.get('task_id') or None
    session_type = data.get('session_type', 'GENERAL_STUDY')

    session = StudyPlannerService.start_session(
        learner=request.user,
        course_id=course_id,
        task_id=task_id,
        session_type=session_type
    )

    return JsonResponse({
        'status': 'success',
        'session_id': session.id,
        'session_status': session.status,
        'elapsed_seconds': session.get_duration_seconds(),
        'started_at': session.started_at.isoformat(),
    })


@login_required
@require_POST
def api_planner_session_pause(request):
    """Pauses an active study session."""
    try:
        session = StudyPlannerService.pause_session(request.user)
        return JsonResponse({
            'status': 'success',
            'session_id': session.id,
            'session_status': session.status,
            'elapsed_seconds': session.get_duration_seconds(),
        })
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
@require_POST
def api_planner_session_resume(request):
    """Resumes a paused study session."""
    try:
        session = StudyPlannerService.resume_session(request.user)
        return JsonResponse({
            'status': 'success',
            'session_id': session.id,
            'session_status': session.status,
            'elapsed_seconds': session.get_duration_seconds(),
        })
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
@require_POST
def api_planner_session_end(request):
    """Ends the study session, records duration and streak activity."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    notes = data.get('notes', '')
    try:
        session = StudyPlannerService.end_session(request.user, notes=notes)
        try:
            from .services.challenge_service import ChallengeService
            ChallengeService.evaluate_and_update_challenges(request.user)
        except Exception:
            pass
        return JsonResponse({
            'status': 'success',
            'session_id': session.id,
            'duration_seconds': session.duration_seconds,
            'duration_minutes': session.duration_minutes,
            'today_study_minutes': int(sum(
                s.get_duration_seconds() for s in StudySession.objects.filter(
                    learner=request.user, started_at__date=timezone.now().date()
                )
            ) / 60)
        })
    except ValueError as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=404)


@login_required
@require_POST
def api_planner_session_log(request):
    """Logs actual study duration and updates user learning hours."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    duration_seconds = int(data.get('duration_seconds', 0) or 0)
    session_type = data.get('session_type', 'GENERAL_STUDY')
    course_id = data.get('course_id')
    notes = data.get('notes', '')

    session = StudyPlannerService.log_study_session(
        learner=request.user,
        duration_seconds=duration_seconds,
        session_type=session_type,
        course_id=course_id,
        notes=notes
    )

    return JsonResponse({
        'status': 'success',
        'session_id': session.id,
        'duration_seconds': session.duration_seconds,
        'total_study_hours': request.user.learner_profile.total_study_hours(),
    })


@login_required
def planner_history_view(request):
    """Renders the learner study history page with previous activity and goal records."""
    history = StudyPlannerService.get_study_history(request.user, days=30)
    return render(request, 'learner_app/planner_history.html', {
        'history': history,
    })


@login_required
def api_progression_summary(request):
    """Returns user level, XP, level threshold, and points ledger history."""
    summary = LevelService.get_progression_summary(request.user)
    return JsonResponse({'status': 'success', 'progression': summary})


@login_required
def api_leaderboard_weekly_points(request):
    """Returns top learners ranked by points earned in the past 7 days."""
    limit = _safe_int(request.GET.get('limit', 10) or 10, default=10, min_val=1, max_val=100)
    data = LeaderboardService.get_weekly_points_leaderboard(limit=limit)
    return JsonResponse({'status': 'success', 'leaderboard': data})


@login_required
def api_leaderboard_consistency(request):
    """Returns top learners ranked by learning streaks and active days."""
    limit = _safe_int(request.GET.get('limit', 10) or 10, default=10, min_val=1, max_val=100)
    data = LeaderboardService.get_consistency_leaderboard(limit=limit)
    return JsonResponse({'status': 'success', 'leaderboard': data})


@login_required
def api_leaderboard_achievements(request):
    """Returns top learners ranked by course completions and badges."""
    limit = _safe_int(request.GET.get('limit', 10) or 10, default=10, min_val=1, max_val=100)
    data = LeaderboardService.get_course_achievements_leaderboard(limit=limit)
    return JsonResponse({'status': 'success', 'leaderboard': data})


@login_required
@require_POST
def api_leaderboard_toggle_opt_in(request):
    """Toggles learner participation in community leaderboards."""
    profile = request.user.learner_profile
    profile.opt_in_leaderboard = not profile.opt_in_leaderboard
    profile.save(update_fields=['opt_in_leaderboard'])
    return JsonResponse({'status': 'success', 'opt_in_leaderboard': profile.opt_in_leaderboard})

def certificate_verify(request, certificate_code=None):
    code = (certificate_code or request.GET.get('code', '')).strip()
    if not code:
        return render(request, 'learner_app/certificate_verify.html', {
            'certificate': None,
            'verification': None,
            'searched': False,
        })
    result = CommunityService.verify_certificate(code)
    cert = Certificate.objects.filter(certificate_code__iexact=code).select_related('learner', 'course', 'course__instructor').first()
    return render(request, 'learner_app/certificate_verify.html', {
        'certificate': cert,
        'verification': result,
        'searched': True,
        'searched_code': code,
    })


def certificate_download_pdf(request, certificate_code):
    """Secure PDF download endpoint verifying learner ownership, instructor ownership, or admin privileges."""
    cert = get_object_or_404(
        Certificate.objects.select_related('learner', 'course', 'course__instructor'),
        certificate_code__iexact=certificate_code.strip()
    )
    if not request.user.is_authenticated:
        messages.error(request, "Please sign in to download course certificates.")
        return redirect(f"/login/?next=/certificates/{cert.certificate_code}/download/")

    is_owner = (request.user == cert.learner)
    is_instructor = (cert.course.instructor == request.user)
    is_admin = getattr(request.user, 'is_admin_user', lambda: False)()

    if not (is_owner or is_instructor or is_admin):
        return HttpResponseForbidden("You do not have permission to download this certificate.")

    from .services.certificate_pdf_service import CertificatePdfService
    return CertificatePdfService.get_pdf_response(cert, request=request)


def learner_portfolio(request, username):
    target_user = get_object_or_404(User, username=username)
    profile, _ = LearnerProfile.objects.get_or_create(user=target_user)
    streak, _ = LearningStreak.objects.get_or_create(learner=target_user)

    is_owner = (request.user.is_authenticated and request.user == target_user)
    is_admin = (request.user.is_authenticated and getattr(request.user, 'is_admin_user', lambda: False)())

    if not profile.is_portfolio_public and not is_owner and not is_admin:
        raise Http404("This learner portfolio is private.")

    # Completed enrollments
    completed_enrollments = Enrollment.objects.filter(
        learner=target_user, completed=True
    ).select_related('course', 'course__instructor').order_by('-completed_at', '-enrolled_at')

    # If public visitor and learner configured featured courses, display only featured courses
    if not is_owner and profile.featured_courses.exists():
        completed_enrollments = completed_enrollments.filter(course__in=profile.featured_courses.all())

    # Certificates
    if profile.show_certificates_public or is_owner or is_admin:
        certificates = Certificate.objects.filter(
            learner=target_user, is_revoked=False
        ).select_related('course', 'course__instructor').order_by('-issued_at')
        if not is_owner and profile.featured_courses.exists():
            certificates = certificates.filter(course__in=profile.featured_courses.all())
    else:
        certificates = []

    # Accurate lifetime totals
    total_completed_count = Enrollment.objects.filter(learner=target_user, completed=True).count()
    total_certificates_count = Certificate.objects.filter(learner=target_user, is_revoked=False).count()

    achievements = LearnerAchievement.objects.filter(learner=target_user).select_related('achievement') if (profile.show_achievements_public or is_owner or is_admin) else []
    projects = LearnerProject.objects.filter(learner=target_user)
    if not is_owner and not is_admin:
        projects = projects.filter(is_public=True)

    skills_list = profile.skills_list if (profile.show_skills_public or is_owner or is_admin) else []

    return render(request, 'learner_app/portfolio.html', {
        'portfolio_user': target_user,
        'profile': profile,
        'streak': streak,
        'certificates': certificates,
        'completed_courses': completed_enrollments,
        'total_completed_count': total_completed_count,
        'total_certificates_count': total_certificates_count,
        'achievements': achievements,
        'projects': projects,
        'skills_list': skills_list,
        'is_owner': is_owner,
        'is_admin': is_admin,
    })


# =========================================================================
# SPRINT 6: LEARNING ANALYTICS & PERSONALIZED RECOMMENDATIONS APIS
# =========================================================================

@login_required
def api_learner_analytics(request):
    """
    Returns personal analytics for the authenticated learner:
    - Total learning time, weekly & monthly activity buckets.
    - Courses enrolled & completed, lessons completed.
    - Practice attempts & accuracy, assessment scores, revision retention.
    - Consistency metrics (streak, active days) and achievements.
    """
    days = _safe_int(request.GET.get('days', 30) or 30, default=30, min_val=1, max_val=365)
    data = LearningAnalyticsService.get_learner_analytics(request.user, time_range_days=days)
    if request.GET.get('format') == 'json' or request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'analytics': data})
    return render(request, 'learner_app/learner_analytics.html', {'analytics': data, 'days': days})


@login_required
def api_topic_performance(request):
    """
    Topic performance diagnostics for the authenticated learner:
    - Strong topics, weak topics, concepts requiring revision.
    - Frequently incorrect concepts, improving topics, insufficient data.
    """
    course_id = request.GET.get('course_id')
    course = None
    if course_id:
        course = get_object_or_404(Course, id=course_id)
        denied = _enrolled_or_403(request.user, course)
        if denied:
            return denied

    data = LearningAnalyticsService.get_topic_performance(request.user, course=course)
    return JsonResponse({'status': 'success', 'topics': data})


@login_required
def api_course_analytics(request, course_id):
    """
    Course completion rate, drop-off points, and engagement analytics.
    Accessible to enrolled learners, course instructor, or platform admin.
    """
    course = get_object_or_404(Course, id=course_id)
    denied = _enrolled_or_403(request.user, course)
    if denied:
        return denied

    data = LearningAnalyticsService.get_course_analytics(course)
    return JsonResponse({'status': 'success', 'course_analytics': data})


@login_required
def api_personalized_recommendations(request):
    """
    Multi-faceted personalized learning recommendations:
    - Next lessons in enrolled courses.
    - Weak-topic practice exercises.
    - Due/overdue spaced revision activities.
    - Discovery course recommendations matching interests.
    - Priority action stream with transparent explanations.
    """
    limit = _safe_int(request.GET.get('limit', 5) or 5, default=5, min_val=1, max_val=100)
    data = PersonalizedRecommendationService.get_personalized_recommendations(request.user, limit=limit)
    return JsonResponse({'status': 'success', 'recommendations': data})


# =========================================================================
# SPRINT 7: COMMUNITY, PEER LEARNING, PORTFOLIO & MODERATION APIS
# =========================================================================

@login_required
@require_POST
def api_discussion_vote(request, discussion_id):
    """Upvote or remove upvote on a discussion question."""
    disc = get_object_or_404(Discussion, id=discussion_id)
    denied = _enrolled_or_403(request.user, disc.course)
    if denied:
        return denied
    result = CommunityService.toggle_vote(request.user, discussion=disc)
    return JsonResponse({'status': 'success', **result})


@login_required
@require_POST
def api_discussion_reply_vote(request, reply_id):
    """Upvote or remove upvote on a discussion reply."""
    reply = get_object_or_404(DiscussionReply, id=reply_id)
    denied = _enrolled_or_403(request.user, reply.discussion.course)
    if denied:
        return denied
    result = CommunityService.toggle_vote(request.user, reply=reply)
    return JsonResponse({'status': 'success', **result})


@login_required
@require_POST
def api_discussion_accept_answer(request, reply_id):
    """Mark a reply as the accepted answer for the discussion."""
    reply = get_object_or_404(DiscussionReply, id=reply_id)
    success, msg = CommunityService.mark_accepted_answer(reply, request.user)
    if not success:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            return JsonResponse({'status': 'error', 'message': msg}, status=403)
        messages.error(request, msg)
        return redirect('learner:discussion_detail', course_slug=reply.discussion.course.slug, discussion_id=reply.discussion.id)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({'status': 'success', 'message': msg})
    messages.success(request, msg)
    return redirect('learner:discussion_detail', course_slug=reply.discussion.course.slug, discussion_id=reply.discussion.id)


@login_required
@require_POST
def api_report_content(request):
    """Learners or instructors can report abusive content, discussions, or reviews for moderation."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    content_type_name = data.get('content_type_name', '').strip()
    content_id = _safe_int(data.get('content_id', 0) or 0, default=0, min_val=0)
    reason = data.get('reason', '').strip()

    if not content_type_name or not content_id or not reason:
        return JsonResponse({'status': 'error', 'message': 'Missing required report fields.'}, status=400)

    report = CommunityService.submit_moderation_report(request.user, content_type_name, content_id, reason)
    return JsonResponse({'status': 'success', 'report_id': report.id, 'message': 'Content reported for administrator review.'})


@login_required
def api_learner_projects(request):
    """List or create portfolio projects for the authenticated learner."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST

        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        skills = data.get('skills_demonstrated', '').strip()
        project_url = data.get('project_url', '').strip()
        github_url = data.get('github_url', '').strip()
        is_public = data.get('is_public', True)

        if not title or not description:
            return JsonResponse({'status': 'error', 'message': 'Title and description are required.'}, status=400)

        project = LearnerProject.objects.create(
            learner=request.user,
            title=title,
            description=description,
            skills_demonstrated=skills,
            project_url=project_url,
            github_url=github_url,
            is_public=bool(is_public)
        )
        return JsonResponse({'status': 'success', 'project_id': project.id})

    projects = LearnerProject.objects.filter(learner=request.user)
    data = []
    for p in projects:
        data.append({
            'id': p.id,
            'title': p.title,
            'description': p.description,
            'skills': p.skills_demonstrated,
            'project_url': p.project_url,
            'github_url': p.github_url,
            'is_public': p.is_public,
        })
    return JsonResponse({'status': 'success', 'projects': data})


@login_required
@require_POST
def api_learner_profile_privacy(request):
    """Configure granular public profile and portfolio visibility."""
    profile, _ = LearnerProfile.objects.get_or_create(user=request.user)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    if 'is_portfolio_public' in data:
        profile.is_portfolio_public = bool(data['is_portfolio_public'])
    if 'show_certificates_public' in data:
        profile.show_certificates_public = bool(data['show_certificates_public'])
    if 'show_projects_public' in data:
        profile.show_projects_public = bool(data['show_projects_public'])
    if 'show_skills_public' in data:
        profile.show_skills_public = bool(data['show_skills_public'])
    if 'show_achievements_public' in data:
        profile.show_achievements_public = bool(data['show_achievements_public'])
    if 'skills' in data:
        profile.skills = str(data['skills']).strip()

    profile.save()
    return JsonResponse({'status': 'success', 'message': 'Profile privacy preferences saved.'})


@login_required
def api_peer_review_assignment_detail(request, assignment_id):
    """View details of a peer-review assignment and learner submission status."""
    assignment = get_object_or_404(PeerReviewAssignment, id=assignment_id)
    denied = _enrolled_or_403(request.user, assignment.course)
    if denied:
        return denied

    my_sub = PeerReviewSubmission.objects.filter(assignment=assignment, author=request.user).first()
    assigned_evals = PeerReviewEvaluation.objects.filter(submission__assignment=assignment, reviewer=request.user).select_related('submission')

    return JsonResponse({
        'status': 'success',
        'assignment': {
            'id': assignment.id,
            'title': assignment.title,
            'instructions': assignment.instructions,
            'rubric_criteria': assignment.rubric_criteria,
            'deadline': assignment.deadline.isoformat() if assignment.deadline else None,
            'has_submitted': my_sub is not None,
            'submission_id': my_sub.id if my_sub else None,
            'assigned_reviews_count': assigned_evals.count(),
            'completed_reviews_count': assigned_evals.filter(status=PeerReviewEvaluation.Status.COMPLETED).count(),
        }
    })


@login_required
@require_POST
def api_peer_review_submit(request, assignment_id):
    """Learner submits work for peer review."""
    assignment = get_object_or_404(PeerReviewAssignment, id=assignment_id)
    denied = _enrolled_or_403(request.user, assignment.course)
    if denied:
        return denied

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    content = data.get('content', '').strip()
    att_url = data.get('attachment_url', '').strip()
    if len(content) < assignment.min_word_count:
        return JsonResponse({'status': 'error', 'message': f'Submission content must be at least {assignment.min_word_count} characters.'}, status=400)

    sub = CommunityService.submit_peer_work(assignment, request.user, content, att_url)
    return JsonResponse({'status': 'success', 'submission_id': sub.id, 'message': 'Work submitted and routed for peer evaluation.'})


@login_required
@require_POST
def api_peer_review_evaluate(request, submission_id):
    """Eligible peer evaluates submitted peer work."""
    sub = get_object_or_404(PeerReviewSubmission, id=submission_id)
    denied = _enrolled_or_403(request.user, sub.assignment.course)
    if denied:
        return denied

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    score = int(data.get('score', 0) or 0)
    feedback = data.get('feedback', '').strip()
    rubric_scores = data.get('rubric_scores', {})

    if not feedback:
        return JsonResponse({'status': 'error', 'message': 'Feedback text is required.'}, status=400)

    success, msg = CommunityService.submit_peer_evaluation(sub, request.user, score, feedback, rubric_scores)
    if not success:
        return JsonResponse({'status': 'error', 'message': msg}, status=400)
    return JsonResponse({'status': 'success', 'message': msg})


@login_required
@require_POST
def api_certificate_issue(request, course_id):
    """Generates or retrieves certificate if course completion criteria is fulfilled."""
    course = get_object_or_404(Course, id=course_id)
    cert, msg = CommunityService.issue_course_certificate(request.user, course)
    if not cert:
        return JsonResponse({'status': 'error', 'message': msg}, status=400)
    return JsonResponse({
        'status': 'success',
        'certificate_code': cert.certificate_code,
        'verification_url': f"/certificate/verify/{cert.certificate_code}/",
        'issued_at': cert.issued_at.isoformat()
    })


# =========================================================================
# LEARNER ASSESSMENTS & ASSIGNMENTS
# =========================================================================

@login_required
def take_module_assessment(request, course_slug, assessment_id):
    """Take a module section assessment, submit answers, evaluate score, and track progress."""
    course = get_object_or_404(Course, slug=course_slug)
    denied = _enrolled_or_403(request.user, course)
    if denied:
        return denied

    assessment = get_object_or_404(ModuleAssessment, id=assessment_id, module__course=course)
    exercises = Exercise.objects.filter(module=assessment.module).order_by('order', 'id')
    if not exercises.exists():
        exercises = Exercise.objects.filter(lesson__module=assessment.module).order_by('order', 'id')

    previous_attempts = ModuleAssessmentAttempt.objects.filter(
        learner=request.user, assessment=assessment
    ).order_by('-started_at')

    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST

        submitted_answers = {}
        earned_points = 0
        total_possible_points = 0
        breakdown = []

        for ex in exercises:
            ans_key = f"answer_{ex.id}"
            user_ans = data.get(ans_key) or data.get(str(ex.id)) or ''
            user_ans = str(user_ans).strip()
            submitted_answers[str(ex.id)] = user_ans

            pts = ex.points or 10
            total_possible_points += pts

            is_correct = False
            if ex.correct_answer:
                is_correct = (user_ans.lower() == ex.correct_answer.strip().lower())
            elif ex.solution_code:
                is_correct = (user_ans.strip() == ex.solution_code.strip())
            elif user_ans:
                is_correct = True

            if is_correct:
                earned_points += pts
                feedback = 'Correct!'
            else:
                feedback = f"Incorrect. {ex.complete_explanation or ''}".strip()

            breakdown.append({
                'exercise_id': ex.id,
                'title': ex.title,
                'activity_type': ex.activity_type,
                'submitted_answer': user_ans,
                'is_correct': is_correct,
                'points_earned': pts if is_correct else 0,
                'max_points': pts,
                'feedback': feedback
            })

        if total_possible_points == 0:
            total_possible_points = 100
            earned_points = 100

        score_pct = round((earned_points / total_possible_points) * 100, 2)
        passed = score_pct >= float(assessment.passing_percentage)

        attempt = ModuleAssessmentAttempt.objects.create(
            learner=request.user,
            assessment=assessment,
            score=score_pct,
            passed=passed,
            answers=submitted_answers,
            feedback=f"Score: {score_pct}%. {'Passed' if passed else 'Did not pass'}. Required passing threshold: {assessment.passing_percentage}%.",
            completed_at=timezone.now()
        )

        if passed:
            LevelService.award_points(
                learner=request.user,
                points=50,
                transaction_type=PointsTransaction.TransactionType.EXERCISE_PASS,
                description=f"Passed Section Assessment: {assessment.title}",
                reference_id=f"ASSESSMENT_{assessment.id}_{attempt.id}"
            )
            if hasattr(request.user, 'streak'):
                request.user.streak.record_meaningful_activity(
                    activity_type='ASSESSMENT_PASSED',
                    reference_id=attempt.id,
                    points=50
                )
            AchievementService.evaluate_learner_achievements(request.user)

        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            return JsonResponse({
                'status': 'success',
                'attempt_id': attempt.id,
                'score': float(score_pct),
                'passed': passed,
                'passing_percentage': assessment.passing_percentage,
                'feedback': attempt.feedback,
                'breakdown': breakdown,
            })

        messages.success(request, f"Assessment submitted! Score: {score_pct}% ({'PASSED' if passed else 'NOT PASSED'}).")
        return render(request, 'learner_app/module_assessment.html', {
            'course': course,
            'assessment': assessment,
            'exercises': exercises,
            'latest_attempt': attempt,
            'previous_attempts': previous_attempts,
            'breakdown': breakdown,
        })

    return render(request, 'learner_app/module_assessment.html', {
        'course': course,
        'assessment': assessment,
        'exercises': exercises,
        'previous_attempts': previous_attempts,
    })


@login_required
@require_POST
def api_submit_assessment(request, assessment_id):
    """JSON API endpoint for submitting a module assessment."""
    assessment = get_object_or_404(ModuleAssessment, id=assessment_id)
    denied = _enrolled_or_403(request.user, assessment.module.course)
    if denied:
        return denied

    exercises = Exercise.objects.filter(module=assessment.module).order_by('order', 'id')
    if not exercises.exists():
        exercises = Exercise.objects.filter(lesson__module=assessment.module).order_by('order', 'id')

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    submitted_answers = {}
    earned_points = 0
    total_possible = 0
    breakdown = []

    for ex in exercises:
        ans_key = f"answer_{ex.id}"
        user_ans = data.get(ans_key) or data.get(str(ex.id)) or ''
        user_ans = str(user_ans).strip()
        submitted_answers[str(ex.id)] = user_ans

        pts = ex.points or 10
        total_possible += pts
        is_correct = False
        if ex.correct_answer:
            is_correct = (user_ans.lower() == ex.correct_answer.strip().lower())
        elif ex.solution_code:
            is_correct = (user_ans.strip() == ex.solution_code.strip())
        elif user_ans:
            is_correct = True

        if is_correct:
            earned_points += pts

        breakdown.append({
            'exercise_id': ex.id,
            'title': ex.title,
            'is_correct': is_correct,
            'points_earned': pts if is_correct else 0,
            'max_points': pts,
        })

    if total_possible == 0:
        total_possible = 100
        earned_points = 100

    score_pct = round((earned_points / total_possible) * 100, 2)
    passed = score_pct >= float(assessment.passing_percentage)

    attempt = ModuleAssessmentAttempt.objects.create(
        learner=request.user,
        assessment=assessment,
        score=score_pct,
        passed=passed,
        answers=submitted_answers,
        feedback=f"Score: {score_pct}%. Passed: {passed}. Passing threshold: {assessment.passing_percentage}%.",
        completed_at=timezone.now()
    )

    if passed:
        LevelService.award_points(
            learner=request.user,
            points=50,
            transaction_type=PointsTransaction.TransactionType.EXERCISE_PASS,
            description=f"Passed Section Assessment: {assessment.title}",
            reference_id=f"ASSESSMENT_{assessment.id}_{attempt.id}"
        )
        if hasattr(request.user, 'streak'):
            request.user.streak.record_meaningful_activity(
                activity_type='ASSESSMENT_PASSED',
                reference_id=attempt.id,
                points=50
            )
        AchievementService.evaluate_learner_achievements(request.user)

    return JsonResponse({
        'status': 'success',
        'attempt_id': attempt.id,
        'score': float(score_pct),
        'passed': passed,
        'passing_percentage': assessment.passing_percentage,
        'feedback': attempt.feedback,
        'breakdown': breakdown,
    })


@login_required
def submit_lesson_assignment(request, course_slug, lesson_id):
    """Submit or view a lesson assignment."""
    course = get_object_or_404(Course, slug=course_slug)
    denied = _enrolled_or_403(request.user, course)
    if denied:
        return denied

    lesson = get_object_or_404(Lesson, id=lesson_id, module__course=course)
    submission, created = LessonAssignmentSubmission.objects.get_or_create(
        learner=request.user,
        lesson=lesson
    )

    if request.method == 'POST':
        submission_text = request.POST.get('submission_text', '').strip()
        attachment_url = request.POST.get('attachment_url', '').strip()
        attachment_file = request.FILES.get('attachment_file')

        if not submission_text and not attachment_url and not attachment_file:
            messages.error(request, 'Please provide text, an attachment URL, or upload a file for your assignment.')
        else:
            submission.submission_text = submission_text
            submission.attachment_url = attachment_url
            if attachment_file:
                submission.attachment_file = attachment_file
            submission.status = LessonAssignmentSubmission.Status.SUBMITTED
            submission.save()

            try:
                from .services.reward_service import RewardService
                RewardService.on_assignment_submitted(request.user, lesson, submission.id, is_lesson_assignment=True)
            except Exception:
                if hasattr(request.user, 'streak'):
                    request.user.streak.record_meaningful_activity(
                        activity_type='ASSIGNMENT_SUBMITTED',
                        reference_id=submission.id,
                        points=30
                    )

            messages.success(request, 'Assignment submitted successfully for instructor review!')

            if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
                return JsonResponse({
                    'status': 'success',
                    'message': 'Assignment submitted successfully.',
                    'submission_id': submission.id,
                    'status_display': submission.get_status_display()
                })

            return redirect('learner:submit_lesson_assignment', course_slug=course.slug, lesson_id=lesson.id)

    return render(request, 'learner_app/lesson_assignment.html', {
        'course': course,
        'lesson': lesson,
        'submission': submission,
    })


@login_required
@require_POST
def api_submit_lesson_assignment(request, lesson_id):
    """API endpoint to submit a lesson assignment."""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    denied = _enrolled_or_403(request.user, lesson.module.course)
    if denied:
        return denied

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    submission_text = data.get('submission_text', '').strip()
    attachment_url = data.get('attachment_url', '').strip()

    if not submission_text and not attachment_url:
        return JsonResponse({'status': 'error', 'message': 'Please provide submission text or an attachment URL.'}, status=400)

    submission, created = LessonAssignmentSubmission.objects.get_or_create(
        learner=request.user,
        lesson=lesson
    )
    submission.submission_text = submission_text
    submission.attachment_url = attachment_url
    submission.status = LessonAssignmentSubmission.Status.SUBMITTED
    submission.save()

    try:
        from .services.reward_service import RewardService
        RewardService.on_assignment_submitted(request.user, lesson, submission.id, is_lesson_assignment=True)
    except Exception:
        if hasattr(request.user, 'streak'):
            request.user.streak.record_meaningful_activity(
                activity_type='ASSIGNMENT_SUBMITTED',
                reference_id=submission.id,
                points=30
            )

    return JsonResponse({
        'status': 'success',
        'message': 'Assignment submitted successfully.',
        'submission_id': submission.id,
        'status_display': submission.get_status_display()
    })


# =========================================================================
# DISCUSSION POST & REPLY EDIT/DELETE
# =========================================================================

@login_required
@require_POST
def api_discussion_edit(request, discussion_id):
    """Edit title/content of an existing discussion post (author, course instructor, or admin)."""
    disc = get_object_or_404(Discussion, id=discussion_id)
    is_author = request.user == disc.author
    is_instructor = request.user == disc.course.instructor
    is_admin = request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser
    if not (is_author or is_instructor or is_admin):
        return JsonResponse({'status': 'error', 'message': 'You do not have permission to edit this discussion post.'}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title', '').strip()
    content = data.get('content', '').strip()

    if not content:
        return JsonResponse({'status': 'error', 'message': 'Discussion content cannot be empty.'}, status=400)

    if title:
        disc.title = title
    disc.content = content
    disc.save()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '') or request.content_type == 'application/json':
        return JsonResponse({
            'status': 'success',
            'message': 'Discussion post updated successfully.',
            'discussion': {
                'id': disc.id,
                'title': disc.title,
                'content': disc.content,
            }
        })
    messages.success(request, 'Discussion post updated successfully.')
    return redirect('learner:discussion_detail', course_slug=disc.course.slug, discussion_id=disc.id)


@login_required
@require_POST
def api_discussion_delete(request, discussion_id):
    """Delete an existing discussion post (author, course instructor, or admin)."""
    disc = get_object_or_404(Discussion, id=discussion_id)
    is_author = request.user == disc.author
    is_instructor = request.user == disc.course.instructor
    is_admin = request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser
    if not (is_author or is_instructor or is_admin):
        return JsonResponse({'status': 'error', 'message': 'You do not have permission to delete this discussion post.'}, status=403)

    course_slug = disc.course.slug
    disc.delete()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '') or request.content_type == 'application/json':
        return JsonResponse({'status': 'success', 'message': 'Discussion post deleted successfully.'})
    messages.success(request, 'Discussion post deleted successfully.')
    return redirect('learner:course_discussions', course_slug=course_slug)


@login_required
@require_POST
def api_discussion_reply_edit(request, reply_id):
    """Edit content of a discussion reply (author, course instructor, or admin)."""
    reply = get_object_or_404(DiscussionReply, id=reply_id)
    is_author = request.user == reply.author
    is_instructor = request.user == reply.discussion.course.instructor
    is_admin = request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser
    if not (is_author or is_instructor or is_admin):
        return JsonResponse({'status': 'error', 'message': 'You do not have permission to edit this reply.'}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    content = data.get('content', '').strip()
    if not content:
        return JsonResponse({'status': 'error', 'message': 'Reply content cannot be empty.'}, status=400)

    reply.content = content
    reply.save()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '') or request.content_type == 'application/json':
        return JsonResponse({
            'status': 'success',
            'message': 'Reply updated successfully.',
            'reply': {
                'id': reply.id,
                'content': reply.content,
            }
        })
    messages.success(request, 'Reply updated successfully.')
    return redirect('learner:discussion_detail', course_slug=reply.discussion.course.slug, discussion_id=reply.discussion.id)


@login_required
@require_POST
def api_discussion_reply_delete(request, reply_id):
    """Delete a discussion reply (author, course instructor, or admin)."""
    reply = get_object_or_404(DiscussionReply, id=reply_id)
    is_author = request.user == reply.author
    is_instructor = request.user == reply.discussion.course.instructor
    is_admin = request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser
    if not (is_author or is_instructor or is_admin):
        return JsonResponse({'status': 'error', 'message': 'You do not have permission to delete this reply.'}, status=403)

    discussion = reply.discussion
    reply.delete()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '') or request.content_type == 'application/json':
        return JsonResponse({'status': 'success', 'message': 'Reply deleted successfully.'})
    messages.success(request, 'Reply deleted successfully.')
    return redirect('learner:discussion_detail', course_slug=discussion.course.slug, discussion_id=discussion.id)


# =========================================================================
# BASIC QUIZ SYSTEM — LEARNER VIEWS
# =========================================================================

@login_required
def learner_quiz_list(request):
    """My Quizzes: list quizzes for all courses the learner is actively enrolled in."""
    enrolled_courses = Course.objects.filter(enrollments__learner=request.user, enrollments__status='ACTIVE')
    if not enrolled_courses.exists() and request.user.is_admin_user():
        enrolled_courses = Course.objects.filter(status=Course.Status.PUBLISHED)
    quizzes = Quiz.objects.filter(course__in=enrolled_courses, is_published=True).select_related('course', 'lesson').prefetch_related('questions')

    quiz_data = []
    for q in quizzes:
        latest_attempt = q.attempts.filter(learner=request.user).order_by('-started_at').first()
        status_label = 'Not Attempted'
        if latest_attempt:
            status_label = 'Passed' if latest_attempt.passed else 'Failed'
        quiz_data.append({
            'quiz': q,
            'latest_attempt': latest_attempt,
            'status_label': status_label,
            'can_attempt': q.allow_retakes or (latest_attempt is None),
        })

    return render(request, 'learner_app/quiz_list.html', {
        'quizzes': quiz_data,
        'enrolled_courses': enrolled_courses,
    })


@login_required
def learner_quiz_detail(request, quiz_id):
    """Quiz instructions page."""
    quiz = get_object_or_404(Quiz, id=quiz_id, is_published=True)
    denied = _enrolled_or_403(request.user, quiz.course)
    if denied:
        return denied

    attempts = quiz.attempts.filter(learner=request.user).order_by('-started_at')
    latest_attempt = attempts.first()
    can_attempt = quiz.allow_retakes or (latest_attempt is None)

    return render(request, 'learner_app/quiz_detail.html', {
        'quiz': quiz,
        'course': quiz.course,
        'attempts': attempts,
        'latest_attempt': latest_attempt,
        'can_attempt': can_attempt,
    })


@login_required
def learner_quiz_take(request, quiz_id):
    """Take a quiz, answer questions via radio buttons, calculate score on backend immediately."""
    quiz = get_object_or_404(Quiz, id=quiz_id, is_published=True)
    denied = _enrolled_or_403(request.user, quiz.course)
    if denied:
        return denied

    previous_attempt = quiz.attempts.filter(learner=request.user).first()
    if previous_attempt and not quiz.allow_retakes:
        messages.info(request, "This quiz does not allow retakes. Viewing your previous result.")
        return redirect('learner:learner_quiz_result', quiz_id=quiz.id, attempt_id=previous_attempt.id)

    questions = quiz.questions.all().order_by('order', 'id')

    if request.method == 'POST':
        total_marks = 0
        marks_obtained = 0
        correct_count = 0
        incorrect_count = 0
        answers_to_create = []

        for q in questions:
            total_marks += q.marks
            user_ans = request.POST.get(f"question_{q.id}", '').strip()
            is_correct = q.check_answer(user_ans)
            awarded = q.marks if is_correct else 0
            marks_obtained += awarded

            if is_correct:
                correct_count += 1
            else:
                incorrect_count += 1

            answers_to_create.append({
                'question': q,
                'selected_answer': user_ans,
                'is_correct': is_correct,
                'marks_awarded': awarded,
            })

        percentage = round((marks_obtained / total_marks) * 100, 2) if total_marks > 0 else 100.0
        passed = percentage >= float(quiz.pass_percentage)

        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            learner=request.user,
            total_marks=total_marks,
            marks_obtained=marks_obtained,
            percentage=percentage,
            passed=passed,
            correct_count=correct_count,
            incorrect_count=incorrect_count,
            completed_at=timezone.now()
        )

        for ans in answers_to_create:
            QuizAnswer.objects.create(
                attempt=attempt,
                question=ans['question'],
                selected_answer=ans['selected_answer'],
                is_correct=ans['is_correct'],
                marks_awarded=ans['marks_awarded']
            )

        if passed:
            LevelService.award_points(
                learner=request.user,
                points=30,
                transaction_type=PointsTransaction.TransactionType.EXERCISE_PASS,
                description=f"Passed Quiz: {quiz.title}",
                reference_id=f"QUIZ_{quiz.id}_{attempt.id}"
            )
            if hasattr(request.user, 'streak'):
                request.user.streak.record_meaningful_activity(
                    activity_type='QUIZ_PASSED',
                    reference_id=attempt.id,
                    points=30
                )
            AchievementService.evaluate_learner_achievements(request.user)

        try:
            from .services.reward_service import RewardService
            RewardService.on_quiz_submitted(request.user, quiz, attempt, passed=passed)
        except Exception:
            pass

        messages.success(request, f"Quiz submitted! You scored {marks_obtained}/{total_marks} ({percentage}%).")
        return redirect('learner:learner_quiz_result', quiz_id=quiz.id, attempt_id=attempt.id)

    return render(request, 'learner_app/quiz_take.html', {
        'quiz': quiz,
        'course': quiz.course,
        'questions': questions,
    })


@login_required
def learner_quiz_result(request, quiz_id, attempt_id):
    """View quiz results: score, percentage, correct/incorrect count, and question breakdown with explanations."""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, quiz=quiz)

    is_owner = attempt.learner == request.user
    is_instructor = quiz.instructor == request.user
    is_admin = request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser
    if not (is_owner or is_instructor or is_admin):
        raise Http404("You are not authorized to view this quiz attempt result.")

    answers = attempt.answers.all().select_related('question').order_by('question__order', 'id')

    return render(request, 'learner_app/quiz_result.html', {
        'quiz': quiz,
        'attempt': attempt,
        'course': quiz.course,
        'answers': answers,
    })


# =========================================================================
# BASIC ASSIGNMENT SYSTEM — LEARNER VIEWS
# =========================================================================

ALLOWED_ASSIGNMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.txt'}
MAX_ASSIGNMENT_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

def _validate_assignment_upload(uploaded_file):
    if not uploaded_file:
        return True, ""
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_ASSIGNMENT_EXTENSIONS:
        return False, f"Unsupported file format '{ext}'. Allowed formats: PDF, DOC, DOCX, TXT."
    if uploaded_file.size > MAX_ASSIGNMENT_FILE_SIZE:
        size_mb = round(uploaded_file.size / (1024 * 1024), 1)
        return False, f"File size ({size_mb} MB) exceeds maximum allowed size of 10 MB."
    return True, ""


@login_required
def learner_assignment_list(request):
    """My Assignments: list assignments for enrolled courses with status (Not Submitted, Submitted, Reviewed)."""
    enrolled_courses = Course.objects.filter(enrollments__learner=request.user, enrollments__status='ACTIVE')
    if not enrolled_courses.exists() and request.user.is_admin_user():
        enrolled_courses = Course.objects.filter(status=Course.Status.PUBLISHED)
    assignments = Assignment.objects.filter(course__in=enrolled_courses, is_published=True).select_related('course', 'lesson')

    assignment_data = []
    for a in assignments:
        submission = a.submissions.filter(learner=request.user).first()
        status_label = submission.status if submission else AssignmentSubmission.Status.NOT_SUBMITTED
        assignment_data.append({
            'assignment': a,
            'submission': submission,
            'status_label': status_label,
            'is_overdue': a.deadline and timezone.now() > a.deadline and (not submission or submission.status == AssignmentSubmission.Status.NOT_SUBMITTED),
        })

    return render(request, 'learner_app/assignment_list.html', {
        'assignments': assignment_data,
        'enrolled_courses': enrolled_courses,
    })


@login_required
def learner_assignment_detail(request, assignment_id):
    """View assignment instructions and submit text or upload file."""
    assignment = get_object_or_404(Assignment, id=assignment_id, is_published=True)
    denied = _enrolled_or_403(request.user, assignment.course)
    if denied:
        return denied

    submission = assignment.submissions.filter(learner=request.user).first()

    return render(request, 'learner_app/assignment_detail.html', {
        'assignment': assignment,
        'course': assignment.course,
        'submission': submission,
    })


@login_required
@require_POST
def learner_assignment_submit(request, assignment_id):
    """Submit an assignment with text response and optional file upload."""
    assignment = get_object_or_404(Assignment, id=assignment_id, is_published=True)
    denied = _enrolled_or_403(request.user, assignment.course)
    if denied:
        return denied

    submission_text = request.POST.get('submission_text', '').strip()
    uploaded_file = request.FILES.get('file')

    # Validate file type and size
    valid, err_msg = _validate_assignment_upload(uploaded_file)
    if not valid:
        messages.error(request, err_msg)
        return redirect('learner:learner_assignment_detail', assignment_id=assignment.id)

    if not submission_text and not uploaded_file:
        messages.error(request, "Please enter your submission text or upload a document file (PDF, DOC, DOCX, TXT).")
        return redirect('learner:learner_assignment_detail', assignment_id=assignment.id)

    submission, created = AssignmentSubmission.objects.get_or_create(
        assignment=assignment,
        learner=request.user,
        defaults={'status': AssignmentSubmission.Status.SUBMITTED}
    )

    submission.submission_text = submission_text
    if uploaded_file:
        submission.file = uploaded_file
    submission.status = AssignmentSubmission.Status.SUBMITTED
    submission.submitted_at = timezone.now()
    submission.save()

    # Record streak activity & award coins
    try:
        from .services.reward_service import RewardService
        RewardService.on_assignment_submitted(request.user, assignment, submission.id, is_lesson_assignment=False)
    except Exception:
        if hasattr(request.user, 'streak'):
            request.user.streak.record_meaningful_activity(
                activity_type='ASSIGNMENT_SUBMITTED',
                reference_id=submission.id,
                points=25
            )

    messages.success(request, f"Assignment '{assignment.title}' submitted successfully!")
    return redirect('learner:learner_assignment_result', assignment_id=assignment.id)


@login_required
def learner_assignment_result(request, assignment_id):
    """View submission status, marks, and instructor feedback."""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    submission = get_object_or_404(AssignmentSubmission, assignment=assignment, learner=request.user)

    return render(request, 'learner_app/assignment_result.html', {
        'assignment': assignment,
        'submission': submission,
        'course': assignment.course,
    })


# =========================================================================
# PERSONAL LEARNING NOTES SYSTEM
# =========================================================================

@login_required
def my_notes(request):
    """
    My Notes dashboard: displays learner's personal notes across enrolled courses.
    Supports full-text search, course filtering, and sorting (recent, oldest, title).
    Strictly private to the authenticated learner.
    """
    notes = PersonalNote.objects.filter(learner=request.user).select_related('course', 'lesson', 'lesson__module')

    # Search filter (title or content)
    q = request.GET.get('q', '').strip()
    if q:
        notes = notes.filter(Q(title__icontains=q) | Q(content__icontains=q))

    # Course filter (by course id or slug)
    course_filter = request.GET.get('course', '').strip()
    selected_course = None
    if course_filter:
        if course_filter.isdigit():
            notes = notes.filter(course_id=int(course_filter))
            selected_course = Course.objects.filter(id=int(course_filter)).first()
        else:
            notes = notes.filter(course__slug=course_filter)
            selected_course = Course.objects.filter(slug=course_filter).first()

    # Lesson filter
    lesson_filter = request.GET.get('lesson', '').strip()
    selected_lesson = None
    if lesson_filter and lesson_filter.isdigit():
        notes = notes.filter(lesson_id=int(lesson_filter))
        selected_lesson = Lesson.objects.filter(id=int(lesson_filter)).first()

    # Sorting
    sort_by = request.GET.get('sort', 'recent')
    if sort_by == 'oldest':
        notes = notes.order_by('created_at')
    elif sort_by == 'title':
        notes = notes.order_by('title')
    else:  # recent (default)
        notes = notes.order_by('-updated_at')

    # All enrolled courses for dropdowns
    enrolled_courses = Course.objects.filter(
        enrollments__learner=request.user
    ).order_by('title').distinct()
    if not enrolled_courses.exists() and request.user.is_admin_user():
        enrolled_courses = Course.objects.filter(status=Course.Status.PUBLISHED).order_by('title')

    total_notes_count = PersonalNote.objects.filter(learner=request.user).count()

    return render(request, 'learner_app/my_notes.html', {
        'notes': notes,
        'enrolled_courses': enrolled_courses,
        'selected_course': selected_course,
        'selected_lesson': selected_lesson,
        'search_query': q,
        'sort_by': sort_by,
        'total_notes_count': total_notes_count,
    })


@login_required
def note_detail(request, note_id):
    """
    View personal note details.
    Strictly private to the owner (raises Http404 for any other user).
    Returns JSON if requested via AJAX or API Accept header.
    """
    note = get_object_or_404(
        PersonalNote.objects.select_related('course', 'lesson', 'lesson__module'),
        id=note_id,
        learner=request.user
    )

    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest' or
        request.content_type == 'application/json' or
        'application/json' in request.headers.get('Accept', '')
    )
    if is_ajax:
        return JsonResponse({
            'status': 'success',
            'note': {
                'id': note.id,
                'title': note.title,
                'content': note.content,
                'course_id': note.course.id,
                'course_title': note.course.title,
                'course_slug': note.course.slug,
                'lesson_id': note.lesson.id if note.lesson else None,
                'lesson_title': note.lesson.title if note.lesson else None,
                'created_at': note.created_at.strftime('%b %d, %Y %H:%M'),
                'updated_at': note.updated_at.strftime('%b %d, %Y %H:%M'),
            }
        })

    return render(request, 'learner_app/note_detail.html', {'note': note})


@login_required
@require_POST
def note_create(request):
    """
    Create a new personal note.
    Validates learner enrollment and lesson-course relationship.
    Supports both JSON payload and standard form data.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    course_id = data.get('course_id') or data.get('course')
    lesson_id = data.get('lesson_id') or data.get('lesson')
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    next_url = data.get('next') or request.POST.get('next')

    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest' or
        request.content_type == 'application/json' or
        'application/json' in request.headers.get('Accept', '')
    )

    if not course_id:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': 'Course is required.'}, status=400)
        messages.error(request, 'Course is required.')
        return redirect('learner:my_notes')

    # Resolve course (by ID or slug)
    if str(course_id).isdigit():
        course = get_object_or_404(Course, id=int(course_id))
    else:
        course = get_object_or_404(Course, slug=str(course_id))

    # Validate learner enrollment in the course
    is_enrolled = Enrollment.objects.filter(learner=request.user, course=course).exists()
    if not is_enrolled and not (request.user.role == User.Role.ADMIN or request.user.is_superuser):
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': 'You must be enrolled in this course to add notes.'}, status=403)
        messages.error(request, 'You must be enrolled in this course to add notes.')
        return redirect('learner:my_notes')

    lesson = None
    if lesson_id:
        lesson = get_object_or_404(Lesson, id=int(lesson_id))
        # Validate that the lesson belongs to the selected course
        if hasattr(lesson, 'module') and lesson.module.course_id != course.id:
            if is_ajax:
                return JsonResponse({'status': 'error', 'message': 'Selected lesson does not belong to the selected course.'}, status=400)
            messages.error(request, 'Selected lesson does not belong to the selected course.')
            return redirect('learner:my_notes')

    if not title:
        title = f"Note - {lesson.title}" if lesson else f"Note - {course.title}"

    if not content:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': 'Note content cannot be empty.'}, status=400)
        messages.error(request, 'Note content cannot be empty.')
        return redirect('learner:my_notes')

    note = PersonalNote.objects.create(
        learner=request.user,
        course=course,
        lesson=lesson,
        title=title,
        content=content
    )

    if is_ajax:
        return JsonResponse({
            'status': 'success',
            'message': 'Note created successfully.',
            'note': {
                'id': note.id,
                'title': note.title,
                'content': note.content,
                'course_id': note.course.id,
                'course_title': note.course.title,
                'lesson_id': note.lesson.id if note.lesson else None,
                'lesson_title': note.lesson.title if note.lesson else None,
                'created_at': note.created_at.strftime('%b %d, %Y %H:%M'),
                'updated_at': note.updated_at.strftime('%b %d, %Y %H:%M'),
            }
        }, status=201)

    messages.success(request, 'Personal note created successfully.')
    return redirect(next_url or 'learner:my_notes')


@login_required
def note_edit(request, note_id):
    """
    Edit an existing personal note.
    Strictly private to the owner (raises Http404 for unauthorized users).
    """
    note = get_object_or_404(PersonalNote, id=note_id, learner=request.user)

    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest' or
        request.content_type == 'application/json' or
        'application/json' in request.headers.get('Accept', '')
    )

    if request.method == 'GET':
        if is_ajax:
            return JsonResponse({
                'status': 'success',
                'note': {
                    'id': note.id,
                    'title': note.title,
                    'content': note.content,
                    'course_id': note.course.id,
                    'course_title': note.course.title,
                    'lesson_id': note.lesson.id if note.lesson else None,
                    'lesson_title': note.lesson.title if note.lesson else None,
                }
            })
        return render(request, 'learner_app/note_edit.html', {'note': note})

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    lesson_id = data.get('lesson_id') or data.get('lesson')
    next_url = data.get('next') or request.POST.get('next')

    if not title:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': 'Note title cannot be empty.'}, status=400)
        messages.error(request, 'Note title cannot be empty.')
        return render(request, 'learner_app/note_edit.html', {'note': note})

    if not content:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': 'Note content cannot be empty.'}, status=400)
        messages.error(request, 'Note content cannot be empty.')
        return render(request, 'learner_app/note_edit.html', {'note': note})

    if lesson_id:
        lesson = get_object_or_404(Lesson, id=int(lesson_id))
        if hasattr(lesson, 'module') and lesson.module.course_id != note.course_id:
            if is_ajax:
                return JsonResponse({'status': 'error', 'message': 'Lesson does not belong to this course.'}, status=400)
            messages.error(request, 'Lesson does not belong to this course.')
            return render(request, 'learner_app/note_edit.html', {'note': note})
        note.lesson = lesson
    elif 'lesson' in data or 'lesson_id' in data:
        note.lesson = None

    note.title = title
    note.content = content
    note.save()

    if is_ajax:
        return JsonResponse({
            'status': 'success',
            'message': 'Note updated successfully.',
            'note': {
                'id': note.id,
                'title': note.title,
                'content': note.content,
                'course_id': note.course.id,
                'course_title': note.course.title,
                'lesson_id': note.lesson.id if note.lesson else None,
                'lesson_title': note.lesson.title if note.lesson else None,
                'updated_at': note.updated_at.strftime('%b %d, %Y %H:%M'),
            }
        })

    messages.success(request, 'Personal note updated successfully.')
    return redirect(next_url or 'learner:my_notes')


@login_required
@require_POST
def note_delete(request, note_id):
    """
    Delete an existing personal note.
    Strictly private to the owner.
    """
    note = get_object_or_404(PersonalNote, id=note_id, learner=request.user)
    note.delete()

    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest' or
        request.content_type == 'application/json' or
        'application/json' in request.headers.get('Accept', '')
    )
    if is_ajax:
        return JsonResponse({'status': 'success', 'message': 'Note deleted successfully.'})

    messages.success(request, 'Personal note deleted successfully.')
    next_url = request.POST.get('next')
    return redirect(next_url or 'learner:my_notes')


@login_required
@require_POST
def note_to_flashcard(request, note_id):
    """
    Create an active-recall flashcard directly from a personal note.
    Integrates with the existing Flashcard model.
    """
    note = get_object_or_404(PersonalNote, id=note_id, learner=request.user)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    front = data.get('front', '').strip()
    back = data.get('back', '').strip()

    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest' or
        request.content_type == 'application/json' or
        'application/json' in request.headers.get('Accept', '')
    )

    if not front or not back:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': 'Both question (front) and answer (back) are required.'}, status=400)
        messages.error(request, 'Both question (front) and answer (back) are required to create a flashcard.')
        return redirect('learner:my_notes')

    card = Flashcard.objects.create(
        created_by=request.user,
        course=note.course,
        module=note.lesson.module if (note.lesson and hasattr(note.lesson, 'module')) else None,
        lesson=note.lesson,
        topic=note.title[:150],
        front=front,
        back=back
    )

    if is_ajax:
        return JsonResponse({
            'status': 'success',
            'message': 'Flashcard created from note successfully.',
            'flashcard': {
                'id': card.id,
                'topic': card.topic,
                'front': card.front,
                'back': card.back,
            }
        })

    messages.success(request, 'Flashcard created from note successfully.')
    next_url = request.POST.get('next')
    return redirect(next_url or 'learner:my_notes')


@login_required
def api_lesson_notes(request, lesson_id):
    """
    API endpoint for the lesson learning player:
    GET: returns JSON list of notes created by the learner for this lesson.
    POST: creates a new personal note for this lesson.
    """
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = lesson.module.course

    is_enrolled = Enrollment.objects.filter(learner=request.user, course=course).exists()
    if not is_enrolled and not (request.user.role == User.Role.ADMIN or request.user.is_superuser):
        return JsonResponse({'status': 'error', 'message': 'You must be enrolled to access notes.'}, status=403)

    if request.method == 'GET':
        notes = PersonalNote.objects.filter(learner=request.user, lesson=lesson).order_by('-updated_at')
        notes_data = [
            {
                'id': n.id,
                'title': n.title,
                'content': n.content,
                'created_at': n.created_at.strftime('%b %d, %Y %H:%M'),
                'updated_at': n.updated_at.strftime('%b %d, %Y %H:%M'),
            }
            for n in notes
        ]
        return JsonResponse({'status': 'success', 'notes': notes_data})

    # POST - create note for this lesson
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    title = data.get('title', '').strip()
    content = data.get('content', '').strip()

    if not title:
        title = f"Note: {lesson.title}"

    if not content:
        return JsonResponse({'status': 'error', 'message': 'Note content cannot be empty.'}, status=400)

    note = PersonalNote.objects.create(
        learner=request.user,
        course=course,
        lesson=lesson,
        title=title,
        content=content
    )

    return JsonResponse({
        'status': 'success',
        'message': 'Note saved successfully.',
        'note': {
            'id': note.id,
            'title': note.title,
            'content': note.content,
            'created_at': note.created_at.strftime('%b %d, %Y %H:%M'),
            'updated_at': note.updated_at.strftime('%b %d, %Y %H:%M'),
        }
    }, status=201)


@login_required
def course_resource_library(request, course_slug):
    """
    Dedicated Course Resource Library & Download Manager for enrolled learners.
    Displays course-wide and lesson-specific resources, organized hierarchically
    or flat, with filtering by file type and keyword search.
    """
    course = get_object_or_404(Course, slug=course_slug)

    # Permission check: superuser, platform admin, course instructor, or enrolled learner
    is_staff = (
        request.user.role == User.Role.ADMIN or
        request.user.is_staff or
        request.user.is_superuser or
        course.instructor == request.user
    )
    enrollment = Enrollment.objects.filter(learner=request.user, course=course).first()
    if not enrollment and not is_staff and course.access_type != Course.AccessType.FREE and course.price > 0:
        raise Http404("You must be enrolled in this course to access its learning resources.")

    search_query = request.GET.get('q', '').strip()
    file_type = request.GET.get('type', 'all').strip()
    view_mode = request.GET.get('view', 'grouped').strip()

    resources = ResourceService.get_course_resources(
        course=course,
        search_query=search_query,
        file_type=file_type
    )
    stats = ResourceService.get_course_resource_stats(course)

    # Modules with prefetched resources for hierarchical browsing
    modules = course.modules.prefetch_related(
        Prefetch('resources', queryset=LessonResource.objects.filter(lesson__isnull=True).order_by('-created_at')),
        Prefetch('lessons__resources', queryset=LessonResource.objects.order_by('-created_at')),
        'lessons'
    ).all().order_by('order', 'id')

    course_wide_resources = resources.filter(module__isnull=True, lesson__isnull=True)

    # Resume lesson link
    resume_lesson = None
    if enrollment and enrollment.last_accessed_lesson:
        resume_lesson = enrollment.last_accessed_lesson
    else:
        first_mod = modules.first()
        if first_mod:
            resume_lesson = first_mod.lessons.filter(is_published=True).order_by('order', 'id').first()

    return render(request, 'learner_app/course_resources.html', {
        'course': course,
        'enrollment': enrollment,
        'resources': resources,
        'course_wide_resources': course_wide_resources,
        'modules': modules,
        'stats': stats,
        'search_query': search_query,
        'current_type': file_type,
        'view_mode': view_mode,
        'resume_lesson': resume_lesson,
    })


@login_required
def download_resource(request, resource_id):
    """
    Secure download endpoint enforcing learner enrollment / instructor permissions.
    Safely streams file as attachment and increments download counters.
    """
    resource = get_object_or_404(
        LessonResource.objects.select_related('course', 'module', 'lesson__module__course'),
        id=resource_id
    )

    if not ResourceService.can_access_resource(request.user, resource):
        raise Http404("You do not have permission to download this resource.")

    if not resource.file or not os.path.exists(resource.file.path):
        raise Http404("Resource file is unavailable on the server.")

    resource.download_count += 1
    resource.save(update_fields=['download_count'])
    filename = resource.file_name or os.path.basename(resource.file.name)
    return FileResponse(open(resource.file.path, 'rb'), as_attachment=True, filename=filename)


@login_required
def preview_resource(request, resource_id):
    """
    Browser-native preview endpoint for supported file types (PDF, images, plain text).
    If file type cannot be previewed in browser, gracefully falls back to download.
    """
    resource = get_object_or_404(
        LessonResource.objects.select_related('course', 'module', 'lesson__module__course'),
        id=resource_id
    )

    if not ResourceService.can_access_resource(request.user, resource):
        raise Http404("You do not have permission to preview this resource.")

    if not resource.file or not os.path.exists(resource.file.path):
        raise Http404("Resource file is unavailable on the server.")

    filename = resource.file_name or os.path.basename(resource.file.name)

    if not resource.is_previewable:
        # Fallback to download for unsupported preview formats (e.g. DOCX, PPTX, ZIP)
        return redirect('learner:resource_download', resource_id=resource.id)

    content_type, _ = mimetypes.guess_type(filename)
    if not content_type:
        ext = (resource.file_type or '').lower()
        if ext == 'pdf':
            content_type = 'application/pdf'
        elif ext in ('png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'):
            content_type = f'image/{ext}'
        elif ext in ('txt', 'md', 'json', 'csv'):
            content_type = 'text/plain; charset=utf-8'
        else:
            content_type = 'application/octet-stream'

    response = FileResponse(open(resource.file.path, 'rb'), as_attachment=False, filename=filename, content_type=content_type)
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


# -------------------------------------------------------------
# Phase 31: Learner Coins, Daily Streaks & Rewards System
# -------------------------------------------------------------

@login_required
def learner_rewards_view(request):
    """
    Renders the Learner Rewards & Daily Streaks page.
    Displays virtual coin balance, transaction history, current and longest streaks,
    streak calendar/heatmap, and achieved + upcoming streak milestones.
    """
    from .services.reward_service import RewardService
    summary = RewardService.get_rewards_summary(request.user)

    context = {
        'view': 'learner:rewards',
        'summary': summary,
        'current_balance': summary['current_balance'],
        'total_earned': summary['total_earned'],
        'current_streak': summary['current_streak'],
        'display_streak': summary['display_streak'],
        'longest_streak': summary['longest_streak'],
        'total_active_days': summary['total_active_days'],
        'is_active_today': summary['is_active_today'],
        'streak_at_risk': summary['streak_at_risk'],
        'streak_broken': summary['streak_broken'],
        'milestones': summary['milestones'],
        'next_milestone': summary['next_milestone'],
        'calendar_days': summary['calendar_days'],
        'recent_transactions': summary['recent_transactions'],
        'coin_rewards_config': summary['coin_rewards_config'],
    }
    return render(request, 'learner_app/rewards.html', context)


@login_required
def api_rewards_summary(request):
    """
    JSON API endpoint returning the learner's current coin and streak summary.
    """
    from .services.reward_service import RewardService
    summary = RewardService.get_rewards_summary(request.user)

    milestones_json = [
        {
            'days': m['days'],
            'title': m['title'],
            'coins': m['coins'],
            'badge': m['badge'],
            'is_achieved': m['is_achieved'],
            'awarded_at': m['awarded_at'].isoformat() if m['awarded_at'] else None,
            'progress_pct': m['progress_pct'],
            'days_remaining': m['days_remaining'],
        }
        for m in summary['milestones']
    ]

    transactions_json = [
        {
            'id': tx.id,
            'amount': tx.amount,
            'transaction_type': tx.transaction_type,
            'description': tx.description,
            'balance_after': tx.balance_after,
            'created_at': tx.created_at.isoformat(),
        }
        for tx in summary['recent_transactions']
    ]

    payload = {
        'status': 'success',
        'coin_balance': summary['current_balance'],
        'total_earned': summary['total_earned'],
        'current_streak': summary['current_streak'],
        'display_streak': summary['display_streak'],
        'longest_streak': summary['longest_streak'],
        'total_active_days': summary['total_active_days'],
        'is_active_today': summary['is_active_today'],
        'streak_at_risk': summary['streak_at_risk'],
        'streak_broken': summary['streak_broken'],
        'milestones': milestones_json,
        'next_milestone': {
            'days': summary['next_milestone']['days'],
            'title': summary['next_milestone']['title'],
            'coins': summary['next_milestone']['coins'],
            'progress_pct': summary['next_milestone']['progress_pct'],
            'days_remaining': summary['next_milestone']['days_remaining'],
        } if summary['next_milestone'] else None,
        'calendar_days': summary['calendar_days'],
        'recent_transactions': transactions_json,
    }
    return JsonResponse(payload)


# -------------------------------------------------------------
# Phase 32: Learner Achievements & Badges System
# -------------------------------------------------------------

@login_required
def learner_achievements_view(request):
    """
    Renders the Learner Achievements & Badges page.
    Presents categorized unlocked and locked badges, milestone requirements,
    progress indicators, and recently earned badges.
    """
    from .services.achievement_engine import AchievementService
    summary = AchievementService.get_learner_achievements_summary(request.user)

    context = {
        'view': 'learner:achievements',
        'summary': summary,
        'total_available': summary['total_available'],
        'total_earned': summary['total_earned'],
        'completion_pct': summary['completion_pct'],
        'categories_data': summary['categories_data'],
        'recently_earned': summary['recently_earned'],
        'next_achievements': summary['next_achievements'],
        'primary_next': summary['primary_next'],
    }
    return render(request, 'learner_app/achievements.html', context)


@login_required
def api_achievements_summary(request):
    """
    JSON API endpoint returning the learner's achievement progress summary.
    """
    from .services.achievement_engine import AchievementService
    summary = AchievementService.get_learner_achievements_summary(request.user)

    categories_json = []
    for cat in summary['categories_data']:
        categories_json.append({
            'key': cat['key'],
            'label': cat['label'],
            'earned_count': cat['earned_count'],
            'total_count': cat['total_count'],
            'pct': cat['pct'],
            'achievements': [
                {
                    'id': a['id'],
                    'code': a['code'],
                    'title': a['title'],
                    'description': a['description'],
                    'badge_icon': a['badge_icon'],
                    'badge_color': a['badge_color'],
                    'unlock_requirement': a['unlock_requirement'],
                    'current_progress': a['current_progress'],
                    'target_value': a['target_value'],
                    'progress_pct': a['progress_pct'],
                    'points_reward': a['points_reward'],
                    'coin_reward': a['coin_reward'],
                    'is_unlocked': a['is_unlocked'],
                    'unlocked_at': a['unlocked_at'].isoformat() if a['unlocked_at'] else None,
                }
                for a in cat['achievements']
            ]
        })

    payload = {
        'status': 'success',
        'total_available': summary['total_available'],
        'total_earned': summary['total_earned'],
        'completion_pct': summary['completion_pct'],
        'categories': categories_json,
        'primary_next': {
            'code': summary['primary_next']['achievement'].code,
            'title': summary['primary_next']['achievement'].title,
            'current_progress': summary['primary_next']['current_progress'],
            'target_value': summary['primary_next']['target_value'],
            'progress_pct': summary['primary_next']['progress_pct'],
            'remaining': summary['primary_next']['remaining'],
        } if summary['primary_next'] else None,
    }
    return JsonResponse(payload)


# -------------------------------------------------------------
# Phase 33: Learner Coins Redemption & Perks System Views
# -------------------------------------------------------------

@login_required
def learner_perks_view(request):
    """
    Renders the Perks Catalogue and My Perks management page.
    Shows available coin balance, categorized perks with locked/unlocked state,
    unlock actions, active/deactive toggles, and customization slots.
    """
    from .services.perk_service import PerkService
    from .models import LearnerProfile, LearnerPerk

    profile = LearnerProfile.objects.filter(user=request.user).first()
    coin_balance = profile.coin_balance if profile else 0

    catalog = PerkService.get_learner_catalog(request.user)
    my_perks = LearnerPerk.objects.filter(learner=request.user).select_related('perk').order_by('-unlocked_at')

    context = {
        'view': 'learner:perks',
        'coin_balance': coin_balance,
        'catalog': catalog,
        'my_perks': my_perks,
        'active_customizations': PerkService.get_learner_active_customizations(request.user),
    }
    return render(request, 'learner_app/perks.html', context)


@login_required
@require_POST
def api_redeem_perk(request, perk_id):
    """
    POST endpoint to redeem a virtual perk using coins.
    Atomically verifies balance, deducts coins, logs ledger, and grants ownership.
    """
    from .services.perk_service import PerkService
    from .models import LearnerProfile

    success, message = PerkService.redeem_perk(request.user, perk_id)

    profile = LearnerProfile.objects.filter(user=request.user).first()
    balance = profile.coin_balance if profile else 0

    if success:
        return JsonResponse({
            'status': 'success',
            'message': message,
            'new_coin_balance': balance,
        })
    else:
        return JsonResponse({
            'status': 'error',
            'message': message,
            'coin_balance': balance,
        }, status=400)


@login_required
@require_POST
def api_toggle_perk(request, perk_id):
    """
    POST endpoint to activate or deactivate an owned perk.
    Enforces slot mutual exclusivity and updates active state.
    """
    from .services.perk_service import PerkService

    success, message = PerkService.toggle_perk_activation(request.user, perk_id)
    if success:
        active_customizations = PerkService.get_learner_active_customizations(request.user)
        return JsonResponse({
            'status': 'success',
            'message': message,
            'active_customizations': {k: v.name if v else None for k, v in active_customizations.items()}
        })
    else:
        return JsonResponse({
            'status': 'error',
            'message': message,
        }, status=400)


@login_required
def api_perks_summary(request):
    """
    JSON API endpoint returning the learner's perks summary for async widgets.
    """
    from .services.perk_service import PerkService
    summary = PerkService.get_learner_perks_summary(request.user)
    return JsonResponse({
        'status': 'success',
        **summary
    })


# ============================================================================
# Phase 34: Learner Daily & Weekly Learning Challenges
# ============================================================================

@login_required
def learner_challenges_view(request):
    """
    Learner-facing Daily & Weekly Learning Challenges page.
    Displays active daily challenges, weekly challenges, completion history,
    and current coin rewards summary.
    """
    from .services.challenge_service import ChallengeService
    from .models import LearnerProfile

    # Ensure defaults and evaluate progress for today
    ChallengeService.evaluate_and_update_challenges(request.user)
    summary = ChallengeService.get_learner_challenges_overview(request.user)
    profile = LearnerProfile.objects.filter(user=request.user).first()
    coin_balance = profile.coin_balance if profile else 0

    context = {
        'coin_balance': coin_balance,
        'today_date': summary['today'],
        'week_start': summary['week_start'],
        'week_end': summary['week_end'],
        'days_left_in_week': summary['days_left_in_week'],
        'daily_challenges': summary['daily_challenges'],
        'weekly_challenges': summary['weekly_challenges'],
        'completed_history': summary['completed_history'],
        'total_completed_count': summary['total_completed_count'],
        'total_coins_earned': summary['total_coins_earned'],
        'daily_completed_count': summary['daily_completed_count'],
        'daily_total_count': summary['daily_total_count'],
        'weekly_completed_count': summary['weekly_completed_count'],
        'weekly_total_count': summary['weekly_total_count'],
        'newly_completed': summary.get('newly_completed', []),
    }
    return render(request, 'learner_app/challenges.html', context)


@login_required
def api_challenges_summary(request):
    """
    JSON API returning current daily and weekly challenges status for the learner.
    Useful for widgets, dashboard refresh, and mobile clients.
    """
    from .services.challenge_service import ChallengeService
    from .models import LearnerProfile

    summary = ChallengeService.get_learner_challenges_overview(request.user)
    profile = LearnerProfile.objects.filter(user=request.user).first()
    coin_balance = profile.coin_balance if profile else 0

    def serialize_item(item):
        ch = item.challenge
        return {
            'id': item.id,
            'code': ch.code,
            'title': ch.title,
            'description': ch.description,
            'frequency': ch.frequency,
            'target_metric': ch.target_metric,
            'target_value': ch.target_value,
            'coin_reward': ch.coin_reward,
            'icon_class': ch.icon_class,
            'accent_color': ch.accent_color,
            'current_progress': item.current_progress,
            'status': item.status,
            'is_rewarded': item.is_rewarded,
            'progress_percentage': item.progress_percentage,
            'completed_at': item.completed_at.isoformat() if item.completed_at else None,
        }

    return JsonResponse({
        'status': 'success',
        'coin_balance': coin_balance,
        'today': summary['today'].isoformat(),
        'week_start': summary['week_start'].isoformat(),
        'week_end': summary['week_end'].isoformat(),
        'days_left_in_week': summary['days_left_in_week'],
        'daily_completed_count': summary['daily_completed_count'],
        'daily_total_count': summary['daily_total_count'],
        'weekly_completed_count': summary['weekly_completed_count'],
        'weekly_total_count': summary['weekly_total_count'],
        'total_completed_count': summary['total_completed_count'],
        'total_coins_earned': summary['total_coins_earned'],
        'daily_challenges': [serialize_item(p) for p in summary['daily_challenges']],
        'weekly_challenges': [serialize_item(p) for p in summary['weekly_challenges']],
    })


@login_required
@require_POST
def api_evaluate_challenges(request):
    """
    POST API to explicitly re-evaluate learning challenges against genuine database records.
    Returns refreshed challenges state and any newly completed challenge awards.
    """
    from .services.challenge_service import ChallengeService
    newly_completed_list = ChallengeService.evaluate_and_update_challenges(request.user)
    return JsonResponse({
        'status': 'success',
        'message': 'Challenges evaluated successfully.',
        'newly_completed_count': len(newly_completed_list),
        'newly_completed': [
            {
                'code': p.challenge.code,
                'title': p.challenge.title,
                'coins': p.challenge.coin_reward,
            }
            for p in newly_completed_list
        ]
    })







