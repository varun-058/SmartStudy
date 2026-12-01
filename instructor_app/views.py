from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, Http404, FileResponse
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Q, Count, Avg, Sum
from .models import (
    Course, CourseModule, Lesson, LessonResource, Exercise, ExerciseTestCase,
    InstructorApplication, InstructorProfile, CourseAnnouncement, ModuleAssessment, CourseReviewHistory,
    Quiz, QuizQuestion, Assignment
)
from admin_app.models import User, Category, Subcategory, AuditLog
from learner_app.models import (
    ExerciseAttempt, Enrollment, PeerReviewAssignment, PeerReviewSubmission,
    PeerReviewEvaluation, ModuleAssessmentAttempt, LessonAssignmentSubmission,
    QuizAttempt, QuizAnswer, AssignmentSubmission, Flashcard, FlashcardProgress, FlashcardReview,
    Certificate, Discussion, DiscussionReply, CourseReview, Payment
)
from learner_app.services.analytics_service import PerformanceAnalyticsService
from learner_app.services.learning_analytics_service import LearningAnalyticsService
from .services.media_service import MediaService
from .services.curriculum_service import CurriculumService
from .services.performance_report_service import PerformanceReportService
from .services.resource_service import ResourceService
import json
import os
import mimetypes


def _apply_lesson_uploads(request, lesson):
    """Save optional video / resource uploads from a lesson form. Returns a list of error strings."""
    errors = []
    vf = request.FILES.get('video_file')
    if vf:
        valid, err = MediaService.validate_uploaded_file(vf, 'video')
        if not valid:
            errors.append(err)
        else:
            lesson.video_file = vf
            lesson.save(update_fields=['video_file'])
    rf = request.FILES.get('resource_file')
    if rf:
        valid, err = MediaService.validate_uploaded_file(rf, 'resource')
        if not valid:
            errors.append(err)
        else:
            res = LessonResource(
                lesson=lesson,
                title=request.POST.get('resource_title', '').strip() or rf.name,
                file=rf
            )
            res.save()
    return errors

def is_instructor(user):
    """Server-side check: must be active admin or verified/approved instructor."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.role == User.Role.ADMIN:
        return True
    if user.role == User.Role.INSTRUCTOR:
        if hasattr(user, 'instructor_profile') and user.instructor_profile.is_verified:
            return True
        if hasattr(user, 'instructor_application') and user.instructor_application.status == InstructorApplication.Status.APPROVED:
            return True
    return False


def instructor_required(view_func):
    """Strict authorization decorator: unapproved instructors are gated with pending notice."""
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if is_instructor(request.user):
            return view_func(request, *args, **kwargs)
        if hasattr(request.user, 'instructor_application') and request.user.instructor_application.status == InstructorApplication.Status.PENDING:
            messages.warning(request, "Your instructor application is pending admin review. You will receive studio access once approved.")
        else:
            messages.error(request, "You must be an approved instructor to access the Instructor Studio.")
        return redirect('instructor_app:apply')
    return _wrapped_view


def _get_course_or_404(user, course_id):
    """Retrieve course: admins have full access across all courses; instructors manage their own."""
    if user.is_admin_user():
        return get_object_or_404(Course, id=course_id)
    return get_object_or_404(Course, id=course_id, instructor=user)


def _get_module_or_404(user, module_id):
    """Retrieve module: admins have full access; instructors access their own."""
    if user.is_admin_user():
        return get_object_or_404(CourseModule, id=module_id)
    return get_object_or_404(CourseModule, id=module_id, course__instructor=user)


def _get_lesson_or_404(user, lesson_id):
    """Retrieve lesson: admins have full access; instructors access their own."""
    if user.is_admin_user():
        return get_object_or_404(Lesson, id=lesson_id)
    return get_object_or_404(Lesson, id=lesson_id, module__course__instructor=user)


def _get_quiz_or_404(user, quiz_id):
    """Retrieve quiz: admins have full access; instructors access their own."""
    if user.is_admin_user():
        return get_object_or_404(Quiz, id=quiz_id)
    return get_object_or_404(Quiz, id=quiz_id, instructor=user)


def _get_assignment_or_404(user, assignment_id):
    """Retrieve assignment: admins have full access; instructors access their own."""
    if user.is_admin_user():
        return get_object_or_404(Assignment, id=assignment_id)
    return get_object_or_404(Assignment, id=assignment_id, instructor=user)


def _get_courses_qs(user):
    """Retrieve courses queryset: admins have access to all courses; instructors to their own."""
    if user.is_admin_user():
        return Course.objects.all()
    return Course.objects.filter(instructor=user)



def instructor_register(request):
    """Dedicated registration workflow for Instructors."""
    if request.user.is_authenticated:
        if request.user.role in [User.Role.INSTRUCTOR, User.Role.ADMIN] or request.user.is_superuser:
            return redirect('instructor_app:dashboard')
        messages.info(request, "You are logged in as a learner. You can submit an instructor application below.")
        return redirect('instructor_app:apply')
        
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        expertise_area = request.POST.get('expertise_area', '').strip()
        experience_years = int(request.POST.get('experience_years', 1) or 1)
        motivation = request.POST.get('motivation', '').strip()
        sample_topic = request.POST.get('sample_topic', '').strip()
        portfolio_url = request.POST.get('portfolio_url', '').strip()
        
        form_data = {
            'username': username,
            'email': email,
            'expertise_area': expertise_area,
            'experience_years': experience_years,
            'motivation': motivation,
            'sample_topic': sample_topic,
            'portfolio_url': portfolio_url,
        }
        
        if not username or not email or not password or not expertise_area:
            messages.error(request, "Please fill in all required fields marked with an asterisk (*).")
            return render(request, 'instructor_app/register.html', {'form_data': form_data})
            
        if len(password) < 8:
            messages.error(request, "Password must be at least 8 characters long.")
            return render(request, 'instructor_app/register.html', {'form_data': form_data})
            
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'instructor_app/register.html', {'form_data': form_data})
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username is already taken. Please choose another.")
            return render(request, 'instructor_app/register.html', {'form_data': form_data})
            
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email address is already registered.")
            return render(request, 'instructor_app/register.html', {'form_data': form_data})
            
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=User.Role.INSTRUCTOR
        )
        
        InstructorProfile.objects.create(
            user=user,
            headline=expertise_area,
            bio=motivation or f"Instructor specializing in {expertise_area}.",
            website=portfolio_url if portfolio_url.startswith('http') else '',
            is_verified=False
        )
        
        InstructorApplication.objects.create(
            user=user,
            expertise_area=expertise_area,
            experience_years=experience_years,
            motivation=motivation or f"Teaching {expertise_area}",
            sample_topic=sample_topic,
            portfolio_url=portfolio_url,
            status=InstructorApplication.Status.PENDING
        )
        
        AuditLog.objects.create(
            actor=user,
            action=AuditLog.Action.USER_REGISTER,
            target_repr=f"Instructor: {user.username}",
            details=f"Direct instructor registration with expertise: {expertise_area}"
        )
        
        login(request, user)
        messages.info(request, f"Welcome to SmartStudy, {user.username}! Your instructor registration has been submitted and is pending administrator review. You will receive studio access once approved.")
        return redirect('instructor_app:apply')
        
    return render(request, 'instructor_app/register.html')


@login_required
def apply_as_instructor(request):
    if is_instructor(request.user):
        return redirect('instructor_app:dashboard')
        
    application = InstructorApplication.objects.filter(user=request.user).first()
    
    if request.method == 'POST':
        area = request.POST.get('expertise_area', '').strip()
        years = int(request.POST.get('experience_years', 1) or 1)
        motivation = request.POST.get('motivation', '').strip()
        sample = request.POST.get('sample_topic', '').strip()
        portfolio = request.POST.get('portfolio_url', '').strip()
        
        if application:
            application.expertise_area = area
            application.experience_years = years
            application.motivation = motivation
            application.sample_topic = sample
            application.portfolio_url = portfolio
            application.status = InstructorApplication.Status.PENDING
            application.save()
        else:
            application = InstructorApplication.objects.create(
                user=request.user,
                expertise_area=area,
                experience_years=years,
                motivation=motivation,
                sample_topic=sample,
                portfolio_url=portfolio
            )
        messages.success(request, "Your instructor application has been submitted and is under review.")
        return redirect('instructor_app:apply')
        
    return render(request, 'instructor_app/apply.html', {'application': application})

@instructor_required
def instructor_dashboard(request):
    courses = Course.objects.filter(instructor=request.user).order_by('-created_at')
    if not courses.exists() and request.user.is_admin_user():
        courses = Course.objects.all().order_by('-created_at')
    total_courses = courses.count()
    published_count = courses.filter(status=Course.Status.PUBLISHED).count()
    draft_count = courses.filter(status=Course.Status.DRAFT).count()
    total_students = sum(c.total_enrollments for c in courses)

    # Enrollments overview
    all_enrollments = Enrollment.objects.filter(course__in=courses).select_related('learner', 'course')
    total_enrollments_count = all_enrollments.count()
    completed_enrollments_count = all_enrollments.filter(completed=True).count()
    course_completion_rate = round((completed_enrollments_count / total_enrollments_count * 100), 1) if total_enrollments_count > 0 else 0.0

    # Recent enrollments
    recent_enrollments = all_enrollments.order_by('-enrolled_at')[:6]

    # Quiz performance summary
    quiz_attempts = QuizAttempt.objects.filter(quiz__course__in=courses)
    total_quiz_attempts = quiz_attempts.count()
    passed_quiz_attempts = quiz_attempts.filter(passed=True).count()
    quiz_pass_rate = round((passed_quiz_attempts / total_quiz_attempts * 100), 1) if total_quiz_attempts > 0 else 0.0

    # Assignment submissions summary
    assignment_subs = AssignmentSubmission.objects.filter(assignment__course__in=courses)
    total_assignment_submissions = assignment_subs.count()
    pending_assignment_reviews = assignment_subs.filter(status=AssignmentSubmission.Status.SUBMITTED).count()
    reviewed_assignment_submissions = assignment_subs.filter(status=AssignmentSubmission.Status.REVIEWED).count()

    # Course ratings and reviews summary
    approved_reviews = CourseReview.objects.filter(course__in=courses, is_approved=True)
    total_reviews_count = approved_reviews.count()
    avg_rating_val = approved_reviews.aggregate(avg=Avg('rating'))['avg']
    avg_rating = round(float(avg_rating_val), 2) if avg_rating_val else 5.00

    # Verified revenue and sales summary from verified successful payments
    successful_payments = Payment.objects.filter(course__in=courses, status=Payment.Status.PAID)
    total_paid_sales = successful_payments.count()
    total_revenue_paise = successful_payments.aggregate(total=Sum('amount_paise'))['total'] or 0
    total_revenue_inr = round(total_revenue_paise / 100.0, 2)
    
    return render(request, 'instructor_app/dashboard.html', {
        'courses': courses,
        'total_courses': total_courses,
        'published_count': published_count,
        'draft_count': draft_count,
        'total_students': total_students,
        'total_enrollments_count': total_enrollments_count,
        'completed_enrollments_count': completed_enrollments_count,
        'course_completion_rate': course_completion_rate,
        'recent_enrollments': recent_enrollments,
        'total_quiz_attempts': total_quiz_attempts,
        'quiz_pass_rate': quiz_pass_rate,
        'total_assignment_submissions': total_assignment_submissions,
        'pending_assignment_reviews': pending_assignment_reviews,
        'reviewed_assignment_submissions': reviewed_assignment_submissions,
        'total_reviews_count': total_reviews_count,
        'avg_rating': avg_rating,
        'total_paid_sales': total_paid_sales,
        'total_revenue_inr': total_revenue_inr,
    })

@instructor_required
def course_create(request):
    categories = Category.objects.filter(is_active=True).prefetch_related('subcategories')
    subcategories = Subcategory.objects.filter(is_active=True).select_related('category')
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subtitle = request.POST.get('subtitle', '').strip()
        cat_id = request.POST.get('category')
        subcat_id = request.POST.get('subcategory')
        desc = request.POST.get('description', '').strip()
        difficulty = request.POST.get('difficulty', Course.Difficulty.BEGINNER)
        language = request.POST.get('language', 'English').strip() or 'English'
        access_type = request.POST.get('access_type', Course.AccessType.FREE)
        target_audience = request.POST.get('target_audience', '').strip()
        outcomes = request.POST.get('learning_outcomes', '').strip()
        prereqs = request.POST.get('prerequisites', '').strip()
        promo_video_url = request.POST.get('promo_video_url', '').strip()
        
        try:
            duration_hours = int(request.POST.get('estimated_duration_hours', request.POST.get('estimated_hours', 2)) or 0)
        except (ValueError, TypeError):
            duration_hours = 2

        try:
            duration_minutes = int(request.POST.get('estimated_duration_minutes', 0) or 0)
        except (ValueError, TypeError):
            duration_minutes = 0

        if duration_hours < 0:
            duration_hours = 0
        if duration_minutes < 0:
            duration_minutes = 0
        elif duration_minutes >= 60:
            extra_h, duration_minutes = divmod(duration_minutes, 60)
            duration_hours += extra_h

        if duration_hours == 0 and duration_minutes == 0:
            duration_hours = 1

        estimated_hours = round(float(duration_hours) + (float(duration_minutes) / 60.0), 1)

        try:
            price = float(request.POST.get('price', 0.0) or 0.0)
        except ValueError:
            price = 0.0
        
        cat = Category.objects.filter(id=cat_id, is_active=True).first() if cat_id else None
        subcat = Subcategory.objects.filter(id=subcat_id, is_active=True).first() if subcat_id else None

        if subcat and not cat:
            messages.error(request, "A subcategory cannot be assigned without a parent category.")
            return render(request, 'instructor_app/course_form.html', {'categories': categories, 'subcategories': subcategories})

        if subcat and cat and subcat.category_id != cat.id:
            messages.error(request, f"The subcategory '{subcat.name}' does not belong to the selected category '{cat.name}'.")
            return render(request, 'instructor_app/course_form.html', {'categories': categories, 'subcategories': subcategories})
        
        course = Course.objects.create(
            instructor=request.user,
            title=title,
            subtitle=subtitle,
            category=cat,
            subcategory=subcat,
            description=desc,
            difficulty=difficulty,
            language=language,
            access_type=access_type,
            target_audience=target_audience,
            estimated_hours=estimated_hours,
            estimated_duration_hours=duration_hours,
            estimated_duration_minutes=duration_minutes,
            price=price,
            promo_video_url=promo_video_url,
            learning_outcomes=outcomes,
            prerequisites=prereqs,
            status=Course.Status.DRAFT
        )
        if 'thumbnail' in request.FILES:
            valid, err = MediaService.validate_uploaded_file(request.FILES['thumbnail'], 'image')
            if valid:
                course.thumbnail = request.FILES['thumbnail']
                course.save(update_fields=['thumbnail'])
            else:
                messages.error(request, err)

        if 'promo_video_file' in request.FILES:
            valid, err = MediaService.validate_uploaded_file(request.FILES['promo_video_file'], 'video')
            if valid:
                course.promo_video_file = request.FILES['promo_video_file']
                course.save(update_fields=['promo_video_file'])
            else:
                messages.error(request, err)
            
        messages.success(request, f"Course '{course.title}' created! Now add modules and interactive lessons.")
        return redirect('instructor_app:course_curriculum', course_id=course.id)
        
    return render(request, 'instructor_app/course_form.html', {'categories': categories, 'subcategories': subcategories})

@instructor_required
def course_edit(request, course_id):
    course = _get_course_or_404(request.user, course_id)
    categories = Category.objects.filter(is_active=True).prefetch_related('subcategories')
    subcategories = Subcategory.objects.filter(is_active=True).select_related('category')
    if request.method == 'POST':
        course.title = request.POST.get('title', course.title).strip()
        course.subtitle = request.POST.get('subtitle', course.subtitle).strip()
        cat_id = request.POST.get('category')
        subcat_id = request.POST.get('subcategory')

        cat = Category.objects.filter(id=cat_id, is_active=True).first() if cat_id else None
        subcat = Subcategory.objects.filter(id=subcat_id, is_active=True).first() if subcat_id else None

        if subcat and not cat:
            messages.error(request, "A subcategory cannot be assigned without a parent category.")
            return render(request, 'instructor_app/course_form.html', {'course': course, 'categories': categories, 'subcategories': subcategories})

        if subcat and cat and subcat.category_id != cat.id:
            messages.error(request, f"The subcategory '{subcat.name}' does not belong to the selected category '{cat.name}'.")
            return render(request, 'instructor_app/course_form.html', {'course': course, 'categories': categories, 'subcategories': subcategories})

        course.category = cat
        course.subcategory = subcat
        course.description = request.POST.get('description', course.description).strip()
        course.difficulty = request.POST.get('difficulty', course.difficulty)
        course.language = request.POST.get('language', course.language).strip() or 'English'
        course.access_type = request.POST.get('access_type', course.access_type)
        course.target_audience = request.POST.get('target_audience', course.target_audience).strip()
        course.learning_outcomes = request.POST.get('learning_outcomes', course.learning_outcomes)
        course.prerequisites = request.POST.get('prerequisites', course.prerequisites)
        course.promo_video_url = request.POST.get('promo_video_url', course.promo_video_url).strip()
        
        try:
            duration_hours = int(request.POST.get('estimated_duration_hours', course.estimated_duration_hours) or 0)
        except (ValueError, TypeError):
            duration_hours = course.estimated_duration_hours

        try:
            duration_minutes = int(request.POST.get('estimated_duration_minutes', course.estimated_duration_minutes) or 0)
        except (ValueError, TypeError):
            duration_minutes = course.estimated_duration_minutes

        if duration_hours < 0:
            duration_hours = 0
        if duration_minutes < 0:
            duration_minutes = 0
        elif duration_minutes >= 60:
            extra_h, duration_minutes = divmod(duration_minutes, 60)
            duration_hours += extra_h

        if duration_hours == 0 and duration_minutes == 0:
            duration_hours = 1

        course.estimated_duration_hours = duration_hours
        course.estimated_duration_minutes = duration_minutes
        course.estimated_hours = round(float(duration_hours) + (float(duration_minutes) / 60.0), 1)

        try:
            course.price = float(request.POST.get('price', course.price) or 0.0)
        except ValueError:
            pass

        if 'thumbnail' in request.FILES:
            valid, err = MediaService.validate_uploaded_file(request.FILES['thumbnail'], 'image')
            if valid:
                course.thumbnail = request.FILES['thumbnail']
            else:
                messages.error(request, err)

        if 'promo_video_file' in request.FILES:
            valid, err = MediaService.validate_uploaded_file(request.FILES['promo_video_file'], 'video')
            if valid:
                course.promo_video_file = request.FILES['promo_video_file']
            else:
                messages.error(request, err)

        course.save()
        messages.success(request, "Course details updated successfully.")
        return redirect('instructor_app:course_curriculum', course_id=course.id)
        
    return render(request, 'instructor_app/course_form.html', {'course': course, 'categories': categories, 'subcategories': subcategories})

@instructor_required
def course_requirements(request, course_id):
    """
    Dedicated view for instructors to manage Course Prerequisites,
    Learning Outcomes (What You Will Learn), and Target Audience personas.
    """
    course = get_object_or_404(Course, id=course_id)
    if course.instructor != request.user and not request.user.is_superuser and request.user.role != User.Role.ADMIN:
        raise Http404("You are not authorized to edit requirements for this course.")

    if request.method == 'POST':
        outcomes_raw = request.POST.get('learning_outcomes', '')
        prereqs_raw = request.POST.get('prerequisites', '')
        audience_raw = request.POST.get('target_audience', '')

        clean_outcomes = [o.strip()[:300] for o in outcomes_raw.splitlines() if o.strip()]
        clean_prereqs = [p.strip()[:300] for p in prereqs_raw.splitlines() if p.strip()]
        clean_audience = [a.strip()[:300] for a in audience_raw.splitlines() if a.strip()]

        course.set_outcomes_list(clean_outcomes)
        course.set_prerequisites_list(clean_prereqs)
        course.set_target_audience_list(clean_audience)
        course.save(update_fields=['learning_outcomes', 'prerequisites', 'target_audience', 'updated_at'])

        messages.success(request, "Course prerequisites, learning outcomes, and target audience updated successfully.")
        return redirect('instructor_app:course_requirements', course_id=course.id)

    return render(request, 'instructor_app/course_requirements.html', {
        'course': course,
        'prerequisites': course.get_prerequisites_list(),
        'outcomes': course.get_outcomes_list(),
        'target_audience': course.get_target_audience_list(),
        'has_prerequisites': course.has_prerequisites,
    })

@instructor_required
@require_POST
def api_course_requirement_action(request, course_id):
    """
    AJAX / Quick Action endpoint for adding, updating, or deleting individual
    prerequisite, learning outcome, or target audience entries.
    """
    course = get_object_or_404(Course, id=course_id)
    if course.instructor != request.user and not request.user.is_superuser and request.user.role != User.Role.ADMIN:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized.'}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    category = data.get('category')
    action = data.get('action')
    item_text = (data.get('item_text') or '').strip()[:300]
    index = data.get('index')

    if category == 'prerequisite':
        items = course.get_prerequisites_list()
    elif category == 'outcome':
        items = course.get_outcomes_list()
    elif category == 'audience':
        items = course.get_target_audience_list()
    else:
        return JsonResponse({'status': 'error', 'message': 'Invalid category.'}, status=400)

    if action == 'add':
        if not item_text:
            return JsonResponse({'status': 'error', 'message': 'Entry cannot be empty.'}, status=400)
        if item_text not in items:
            items.append(item_text)
    elif action == 'edit':
        if not item_text:
            return JsonResponse({'status': 'error', 'message': 'Entry cannot be empty.'}, status=400)
        try:
            idx = int(index)
            if 0 <= idx < len(items):
                items[idx] = item_text
            else:
                return JsonResponse({'status': 'error', 'message': 'Index out of bounds.'}, status=400)
        except (ValueError, TypeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid index.'}, status=400)
    elif action == 'delete':
        try:
            idx = int(index)
            if 0 <= idx < len(items):
                items.pop(idx)
            else:
                return JsonResponse({'status': 'error', 'message': 'Index out of bounds.'}, status=400)
        except (ValueError, TypeError):
            if item_text in items:
                items.remove(item_text)
            else:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
    else:
        return JsonResponse({'status': 'error', 'message': 'Invalid action.'}, status=400)

    if category == 'prerequisite':
        course.set_prerequisites_list(items)
        course.save(update_fields=['prerequisites', 'updated_at'])
    elif category == 'outcome':
        course.set_outcomes_list(items)
        course.save(update_fields=['learning_outcomes', 'updated_at'])
    elif category == 'audience':
        course.set_target_audience_list(items)
        course.save(update_fields=['target_audience', 'updated_at'])

    return JsonResponse({
        'status': 'success',
        'category': category,
        'items': items,
        'count': len(items),
        'has_prerequisites': course.has_prerequisites,
    })

@instructor_required
def course_curriculum(request, course_id):
    course = _get_course_or_404(request.user, course_id)
    modules = course.modules.prefetch_related('lessons__exercises').all()
    publishing_checklist = CurriculumService.get_publishing_checklist(course)
    return render(request, 'instructor_app/course_curriculum.html', {
        'course': course,
        'modules': modules,
        'publishing_checklist': publishing_checklist,
        'can_publish': publishing_checklist['can_publish'],
    })

@instructor_required
def module_create(request, course_id):
    course = _get_course_or_404(request.user, course_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        desc = request.POST.get('description', '').strip()
        order = int(request.POST.get('order', course.modules.count() + 1) or 1)
        if title:
            CourseModule.objects.create(course=course, title=title, description=desc, order=order)
            messages.success(request, f"Module '{title}' added.")
    return redirect('instructor_app:course_curriculum', course_id=course.id)

@instructor_required
def lesson_create(request, module_id):
    module = _get_module_or_404(request.user, module_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        lesson_type = request.POST.get('lesson_type', Lesson.LessonType.INTERACTIVE_CONCEPT)
        order = int(request.POST.get('order', module.lessons.count() + 1) or 1)
        content = request.POST.get('content', '')
        summary = request.POST.get('summary_takeaways', '')
        video_url = request.POST.get('video_url', '').strip()
        
        # Engine 1: Learn by Trying intro challenge
        intro_enabled = 'intro_challenge_enabled' in request.POST
        intro_prompt = request.POST.get('intro_challenge_prompt', '').strip()
        intro_code = request.POST.get('intro_challenge_code', '').strip()
        intro_expected = request.POST.get('intro_challenge_expected_answer', '').strip()
        followup_prompt = request.POST.get('followup_challenge_prompt', '').strip()
        followup_code = request.POST.get('followup_challenge_code', '').strip()
        followup_expected = request.POST.get('followup_challenge_expected_answer', '').strip()
        
        lesson = Lesson.objects.create(
            module=module,
            title=title,
            lesson_type=lesson_type,
            order=order,
            content=content,
            summary_takeaways=summary,
            video_url=video_url,
            intro_challenge_enabled=intro_enabled,
            intro_challenge_prompt=intro_prompt,
            intro_challenge_code=intro_code,
            intro_challenge_expected_answer=intro_expected,
            followup_challenge_prompt=followup_prompt,
            followup_challenge_code=followup_code,
            followup_challenge_expected_answer=followup_expected
        )
        try:
            lesson.estimated_duration_minutes = max(1, int(request.POST.get('estimated_duration_minutes', 15) or 15))
            lesson.save(update_fields=['estimated_duration_minutes'])
        except (TypeError, ValueError):
            pass
        for err in _apply_lesson_uploads(request, lesson):
            messages.error(request, err)
        messages.success(request, f"Lesson '{lesson.title}' created.")
        return redirect('instructor_app:course_curriculum', course_id=module.course.id)
        
    return render(request, 'instructor_app/lesson_form.html', {'module': module})

@instructor_required
def exercise_create(request, lesson_id):
    lesson = _get_lesson_or_404(request.user, lesson_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        activity_type = request.POST.get('activity_type', Exercise.ActivityType.CODE_RUN)
        difficulty = request.POST.get('difficulty', Exercise.Difficulty.MEDIUM)
        prompt = request.POST.get('prompt', '').strip()
        points = int(request.POST.get('points', 10) or 10)
        starter_code = request.POST.get('starter_code', '')
        solution_code = request.POST.get('solution_code', '')
        correct_answer = request.POST.get('correct_answer', '').strip()
        options_json = request.POST.get('options_json', '[]').strip() or '[]'
        
        # Engine 1: Progressive Guidance
        hint_1 = request.POST.get('hint_1', '').strip()
        hint_2 = request.POST.get('hint_2', '').strip()
        hint_3 = request.POST.get('hint_3', '').strip()
        worked_example = request.POST.get('worked_example', '').strip()
        complete_explanation = request.POST.get('complete_explanation', '').strip()
        rubric_keywords = request.POST.get('rubric_keywords', '').strip()
        
        flawed_solution = request.POST.get('flawed_solution', '').strip()
        correct_reasoning = request.POST.get('correct_reasoning', '').strip()
        input_format = request.POST.get('input_format', '').strip()
        output_format = request.POST.get('output_format', '').strip()
        try:
            time_limit = float(request.POST.get('time_limit_seconds', 2.0) or 2.0)
        except ValueError:
            time_limit = 2.0
        try:
            mem_limit = int(request.POST.get('memory_limit_mb', 128) or 128)
        except ValueError:
            mem_limit = 128
        
        ex = Exercise.objects.create(
            lesson=lesson,
            title=title,
            activity_type=activity_type,
            difficulty=difficulty,
            prompt=prompt,
            points=points,
            starter_code=starter_code,
            solution_code=solution_code,
            correct_answer=correct_answer,
            options_json=options_json,
            hint_1=hint_1,
            hint_2=hint_2,
            hint_3=hint_3,
            worked_example=worked_example,
            complete_explanation=complete_explanation,
            rubric_keywords=rubric_keywords,
            flawed_solution=flawed_solution,
            correct_reasoning=correct_reasoning,
            input_format=input_format,
            output_format=output_format,
            time_limit_seconds=time_limit,
            memory_limit_mb=mem_limit,
            order=lesson.exercises.count() + 1
        )
        
        # Create testcase if provided
        test_in = request.POST.get('testcase_input', '')
        test_out = request.POST.get('testcase_output', '').strip()
        if test_out:
            ExerciseTestCase.objects.create(
                exercise=ex,
                input_data=test_in,
                expected_output=test_out,
                is_hidden=False
            )
            
        messages.success(request, f"Exercise '{ex.title}' added to lesson.")
        return redirect('instructor_app:course_curriculum', course_id=lesson.module.course.id)
        
    return render(request, 'instructor_app/exercise_form.html', {'lesson': lesson})

@instructor_required
def module_edit(request, module_id):
    module = _get_module_or_404(request.user, module_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        desc = request.POST.get('description', '').strip()
        order = int(request.POST.get('order', module.order) or module.order)
        if title:
            module.title = title
            module.description = desc
            module.order = order
            module.save()
            messages.success(request, f"Module '{module.title}' updated successfully.")
            return redirect('instructor_app:course_curriculum', course_id=module.course.id)
    return redirect('instructor_app:course_curriculum', course_id=module.course.id)

@instructor_required
@require_POST
def module_delete(request, module_id):
    module = _get_module_or_404(request.user, module_id)
    course_id = module.course.id
    mod_title = module.title
    module.delete()
    messages.success(request, f"Module '{mod_title}' and its lessons were deleted.")
    return redirect('instructor_app:course_curriculum', course_id=course_id)

@instructor_required
def lesson_edit(request, lesson_id):
    lesson = _get_lesson_or_404(request.user, lesson_id)
    module = lesson.module
    if request.method == 'POST':
        lesson.title = request.POST.get('title', lesson.title).strip()
        lesson.lesson_type = request.POST.get('lesson_type', lesson.lesson_type)
        lesson.order = int(request.POST.get('order', lesson.order) or lesson.order)
        lesson.content = request.POST.get('content', lesson.content)
        lesson.summary_takeaways = request.POST.get('summary_takeaways', lesson.summary_takeaways)
        lesson.video_url = request.POST.get('video_url', lesson.video_url).strip()
        lesson.estimated_duration_minutes = int(request.POST.get('estimated_duration_minutes', lesson.estimated_duration_minutes) or 15)
        
        lesson.intro_challenge_enabled = 'intro_challenge_enabled' in request.POST
        lesson.intro_challenge_prompt = request.POST.get('intro_challenge_prompt', '').strip()
        lesson.intro_challenge_code = request.POST.get('intro_challenge_code', '').strip()
        lesson.intro_challenge_expected_answer = request.POST.get('intro_challenge_expected_answer', '').strip()
        lesson.followup_challenge_prompt = request.POST.get('followup_challenge_prompt', '').strip()
        lesson.followup_challenge_code = request.POST.get('followup_challenge_code', '').strip()
        lesson.followup_challenge_expected_answer = request.POST.get('followup_challenge_expected_answer', '').strip()

        lesson.save()
        for err in _apply_lesson_uploads(request, lesson):
            messages.error(request, err)

        messages.success(request, f"Lesson '{lesson.title}' updated successfully.")
        return redirect('instructor_app:course_curriculum', course_id=module.course.id)

    return render(request, 'instructor_app/lesson_form.html', {'module': module, 'lesson': lesson})

@instructor_required
@require_POST
def lesson_delete(request, lesson_id):
    lesson = _get_lesson_or_404(request.user, lesson_id)
    course_id = lesson.module.course.id
    l_title = lesson.title
    lesson.delete()
    messages.success(request, f"Lesson '{l_title}' was deleted.")
    return redirect('instructor_app:course_curriculum', course_id=course_id)

@instructor_required
def course_resource_list(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if course.instructor != request.user and not request.user.is_superuser and request.user.role != User.Role.ADMIN:
        raise Http404("You are not authorized to manage resources for this course.")

    search_query = request.GET.get('q', '').strip()
    file_type = request.GET.get('type', 'all').strip()
    module_id = request.GET.get('module', '').strip()

    resources = ResourceService.get_course_resources(
        course=course,
        search_query=search_query,
        file_type=file_type,
        module_id=module_id
    )
    stats = ResourceService.get_course_resource_stats(course)
    modules = course.modules.prefetch_related('lessons').all().order_by('order', 'id')

    return render(request, 'instructor_app/course_resources.html', {
        'course': course,
        'resources': resources,
        'stats': stats,
        'modules': modules,
        'search_query': search_query,
        'current_type': file_type,
        'current_module': module_id,
    })

@instructor_required
@require_POST
def course_resource_upload(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if course.instructor != request.user and not request.user.is_superuser and request.user.role != User.Role.ADMIN:
        raise Http404("You are not authorized to upload resources for this course.")

    title = request.POST.get('title', '').strip()
    description = request.POST.get('description', '').strip()
    module_id = request.POST.get('module_id')
    lesson_id = request.POST.get('lesson_id')
    file = request.FILES.get('resource_file')

    if not file:
        messages.error(request, "Please select a valid file to upload.")
        return redirect('instructor_app:course_resource_list', course_id=course.id)

    module = None
    if module_id:
        try:
            module = get_object_or_404(CourseModule, id=module_id, course=course)
        except Exception:
            messages.error(request, "Selected module is invalid.")
            return redirect('instructor_app:course_resource_list', course_id=course.id)

    lesson = None
    if lesson_id:
        try:
            lesson = get_object_or_404(Lesson, id=lesson_id, module__course=course)
            if not module:
                module = lesson.module
        except Exception:
            messages.error(request, "Selected lesson is invalid.")
            return redirect('instructor_app:course_resource_list', course_id=course.id)

    try:
        resource = ResourceService.create_resource(
            course=course,
            title=title,
            file=file,
            description=description,
            module=module,
            lesson=lesson,
        )
        messages.success(request, f"Resource “{resource.title}” uploaded successfully.")
    except Exception as e:
        messages.error(request, f"Upload failed: {e}")

    return redirect('instructor_app:course_resource_list', course_id=course.id)

@instructor_required
def course_resource_edit(request, resource_id):
    resource = get_object_or_404(LessonResource.objects.select_related('course', 'module', 'lesson'), id=resource_id)
    course = resource.course or (resource.lesson.module.course if resource.lesson else None)
    if not course or not ResourceService.can_manage_resource(request.user, resource):
        raise Http404("You do not have permission to edit this resource.")

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        scope_type = request.POST.get('scope_type', 'course')
        module_id = request.POST.get('module_id')
        lesson_id = request.POST.get('lesson_id')
        new_file = request.FILES.get('new_file')

        module = None
        lesson = None
        clear_scope = False

        if scope_type == 'course':
            clear_scope = True
        elif scope_type == 'module' and module_id:
            module = get_object_or_404(CourseModule, id=module_id, course=course)
        elif scope_type == 'lesson' and lesson_id:
            lesson = get_object_or_404(Lesson, id=lesson_id, module__course=course)
            module = lesson.module

        try:
            ResourceService.update_resource(
                resource=resource,
                title=title,
                description=description,
                module=module,
                lesson=lesson,
                clear_scope=clear_scope,
                new_file=new_file,
            )
            messages.success(request, f"Resource “{resource.title}” updated successfully.")
            return redirect('instructor_app:course_resource_list', course_id=course.id)
        except Exception as e:
            messages.error(request, f"Update failed: {e}")

    modules = course.modules.prefetch_related('lessons').all().order_by('order', 'id')
    return render(request, 'instructor_app/resource_edit.html', {
        'resource': resource,
        'course': course,
        'modules': modules,
    })

@instructor_required
@require_POST
def lesson_resource_delete(request, resource_id):
    resource = get_object_or_404(LessonResource.objects.select_related('course', 'module', 'lesson'), id=resource_id)
    course = resource.course or (resource.lesson.module.course if resource.lesson else None)
    if not course or not ResourceService.can_manage_resource(request.user, resource):
        raise Http404("You do not have permission to delete this resource.")

    lesson_id = resource.lesson_id
    course_id = course.id
    ResourceService.delete_resource(resource)
    messages.success(request, "Resource deleted successfully.")

    referer = request.META.get('HTTP_REFERER', '')
    if 'lessons' in referer and lesson_id:
        return redirect('instructor_app:lesson_edit', lesson_id=lesson_id)
    return redirect('instructor_app:course_resource_list', course_id=course_id)

@instructor_required
def exercise_edit(request, exercise_id):
    ex = get_object_or_404(Exercise, id=exercise_id) if request.user.is_admin_user() else get_object_or_404(Exercise, id=exercise_id, lesson__module__course__instructor=request.user)
    lesson = ex.lesson
    if request.method == 'POST':
        ex.title = request.POST.get('title', '').strip()
        ex.activity_type = request.POST.get('activity_type', ex.activity_type)
        ex.difficulty = request.POST.get('difficulty', ex.difficulty)
        ex.prompt = request.POST.get('prompt', '').strip()
        ex.points = int(request.POST.get('points', 10) or 10)
        ex.starter_code = request.POST.get('starter_code', '')
        ex.solution_code = request.POST.get('solution_code', '')
        ex.correct_answer = request.POST.get('correct_answer', '').strip()
        ex.options_json = request.POST.get('options_json', '[]').strip() or '[]'

        ex.hint_1 = request.POST.get('hint_1', '').strip()
        ex.hint_2 = request.POST.get('hint_2', '').strip()
        ex.hint_3 = request.POST.get('hint_3', '').strip()
        ex.worked_example = request.POST.get('worked_example', '').strip()
        ex.complete_explanation = request.POST.get('complete_explanation', '').strip()
        ex.rubric_keywords = request.POST.get('rubric_keywords', '').strip()
        ex.flawed_solution = request.POST.get('flawed_solution', ex.flawed_solution).strip()
        ex.correct_reasoning = request.POST.get('correct_reasoning', ex.correct_reasoning).strip()
        ex.input_format = request.POST.get('input_format', ex.input_format).strip()
        ex.output_format = request.POST.get('output_format', ex.output_format).strip()
        try:
            ex.time_limit_seconds = float(request.POST.get('time_limit_seconds', ex.time_limit_seconds) or 2.0)
        except ValueError:
            pass
        try:
            ex.memory_limit_mb = int(request.POST.get('memory_limit_mb', ex.memory_limit_mb) or 128)
        except ValueError:
            pass

        ex.save()

        # Update or create testcase
        test_in = request.POST.get('testcase_input', '')
        test_out = request.POST.get('testcase_output', '').strip()
        tc = ex.test_cases.first()
        if test_out:
            if tc:
                tc.input_data = test_in
                tc.expected_output = test_out
                tc.save()
            else:
                ExerciseTestCase.objects.create(exercise=ex, input_data=test_in, expected_output=test_out)
        elif tc:
            tc.delete()

        messages.success(request, f"Activity '{ex.title}' updated successfully.")
        return redirect('instructor_app:course_curriculum', course_id=lesson.module.course.id)

    tc = ex.test_cases.first()
    return render(request, 'instructor_app/exercise_form.html', {'lesson': lesson, 'exercise': ex, 'testcase': tc})

@instructor_required
@require_POST
def exercise_delete(request, exercise_id):
    ex = get_object_or_404(Exercise, id=exercise_id) if request.user.is_admin_user() else get_object_or_404(Exercise, id=exercise_id, lesson__module__course__instructor=request.user)
    course_id = ex.lesson.module.course.id
    ex_title = ex.title
    ex.delete()
    messages.success(request, f"Activity '{ex_title}' deleted.")
    return redirect('instructor_app:course_curriculum', course_id=course_id)

@instructor_required
@require_POST
def api_reorder_curriculum(request, course_id):
    """Drag-and-drop reordering endpoint for modules and lessons."""
    course = _get_course_or_404(request.user, course_id)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)

    # Reorder modules if provided: [ { id: 1, order: 1 }, { id: 2, order: 2 } ]
    if 'modules' in data:
        for item in data['modules']:
            CourseModule.objects.filter(id=item['id'], course=course).update(order=item['order'])

    # Reorder lessons if provided: [ { id: 10, module_id: 1, order: 1 }, ... ]
    if 'lessons' in data:
        for item in data['lessons']:
            update_kwargs = {'order': item['order']}
            if 'module_id' in item:
                mod = CourseModule.objects.filter(id=item['module_id'], course=course).first()
                if mod:
                    update_kwargs['module'] = mod
            Lesson.objects.filter(id=item['id'], module__course=course).update(**update_kwargs)

    return JsonResponse({'status': 'success'})

@instructor_required
def submit_course_for_review(request, course_id):
    course = _get_course_or_404(request.user, course_id)
    if course.status not in (Course.Status.DRAFT, Course.Status.REJECTED, Course.Status.CHANGES_REQUESTED):
        messages.info(request, "This course has already been submitted.")
        return redirect('instructor_app:course_curriculum', course_id=course.id)

    is_valid, issues = CurriculumService.validate_course_curriculum(course)
    if not is_valid:
        for issue in issues:
            messages.error(request, issue)
        return redirect('instructor_app:course_curriculum', course_id=course.id)

    course.status = Course.Status.SUBMITTED
    course.save()

    CourseReviewHistory.objects.create(
        course=course,
        reviewer=None,
        action=CourseReviewHistory.ReviewAction.SUBMITTED,
        notes="Course submitted by instructor for review."
    )
    messages.success(request, f"Course '{course.title}' submitted for administrative review.")
    return redirect('instructor_app:course_curriculum', course_id=course.id)

@instructor_required
@require_POST
def course_publish(request, course_id):
    """
    Direct publishing view for instructors.
    Evaluates publishing requirements checklist, verifies ownership, updates course status to PUBLISHED,
    sets published_at timestamp, logs to CourseReviewHistory and AuditLog.
    """
    course = _get_course_or_404(request.user, course_id)
    checklist = CurriculumService.get_publishing_checklist(course)

    if not checklist['can_publish']:
        for item in checklist['items']:
            if not item['is_met']:
                messages.error(request, f"Requirement not met: {item['label']}. {item['help_text']}")
        return redirect('instructor_app:course_curriculum', course_id=course.id)

    course.status = Course.Status.PUBLISHED
    if not course.published_at:
        course.published_at = timezone.now()
    course.save(update_fields=['status', 'published_at', 'updated_at'])

    CourseReviewHistory.objects.create(
        course=course,
        reviewer=request.user,
        action=CourseReviewHistory.ReviewAction.PUBLISHED,
        notes="Course published directly by instructor after satisfying publishing checklist."
    )

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.COURSE_PUBLISH,
        target_repr=course.title,
        details=f"Course '{course.title}' (ID {course.id}) published to marketplace by instructor {request.user.username}."
    )

    messages.success(request, f"Congratulations! Course '{course.title}' is now published and visible to learners on the marketplace.")
    return redirect('instructor_app:course_curriculum', course_id=course.id)

@instructor_required
@require_POST
def course_unpublish(request, course_id):
    """
    Unpublish view for instructors.
    Reverts course status to DRAFT, removes from marketplace discovery.
    Strictly preserves all existing student enrollments, payments, and progress.
    """
    course = _get_course_or_404(request.user, course_id)
    course.status = Course.Status.DRAFT
    course.save(update_fields=['status', 'updated_at'])

    CourseReviewHistory.objects.create(
        course=course,
        reviewer=request.user,
        action=CourseReviewHistory.ReviewAction.UNPUBLISHED,
        notes="Course unpublished by instructor; reverted to Draft status. Enrollments and progress preserved."
    )

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.COURSE_UNPUBLISH,
        target_repr=course.title,
        details=f"Course '{course.title}' (ID {course.id}) unpublished to Draft by instructor {request.user.username}. Existing enrollments preserved."
    )

    messages.info(request, f"Course '{course.title}' has been unpublished and returned to Draft. It is no longer visible in learner course discovery, but existing student enrollments and records are preserved.")
    return redirect('instructor_app:course_curriculum', course_id=course.id)

@instructor_required
def course_preview(request, course_id):
    """
    Redirects instructor to the learner-facing course detail page in preview mode.
    Does not require payment, does not create enrollment records.
    """
    course = _get_course_or_404(request.user, course_id)
    from django.urls import reverse
    return redirect(reverse('learner:course_detail', kwargs={'slug': course.slug}))

@instructor_required
def api_autosave_course(request, course_id):
    course = _get_course_or_404(request.user, course_id)
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method required.'}, status=405)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    if 'title' in data and data['title'].strip():
        course.title = data['title'].strip()
    if 'subtitle' in data:
        course.subtitle = data['subtitle'].strip()
    if 'description' in data:
        course.description = data['description'].strip()
    if 'difficulty' in data and data['difficulty'] in Course.Difficulty.values:
        course.difficulty = data['difficulty']
    if 'language' in data:
        course.language = data['language'].strip() or 'English'
    if 'access_type' in data and data['access_type'] in Course.AccessType.values:
        course.access_type = data['access_type']
    if 'category' in data or 'category_id' in data:
        raw_cat = data.get('category') or data.get('category_id')
        if raw_cat:
            cat = Category.objects.filter(id=raw_cat, is_active=True).first()
            if cat:
                course.category = cat
        else:
            course.category = None
            course.subcategory = None

    if 'subcategory' in data or 'subcategory_id' in data:
        raw_sub = data.get('subcategory') or data.get('subcategory_id')
        if raw_sub:
            subcat = Subcategory.objects.filter(id=raw_sub, is_active=True).first()
            if subcat and course.category and subcat.category_id == course.category.id:
                course.subcategory = subcat
        else:
            course.subcategory = None

    if 'target_audience' in data:
        course.target_audience = data['target_audience'].strip()
    if 'learning_outcomes' in data:
        course.learning_outcomes = data['learning_outcomes']
    if 'prerequisites' in data:
        course.prerequisites = data['prerequisites']
    if 'estimated_duration_hours' in data:
        try:
            h = int(data['estimated_duration_hours'])
            if h >= 0:
                course.estimated_duration_hours = h
        except (ValueError, TypeError):
            pass
    if 'estimated_duration_minutes' in data:
        try:
            m = int(data['estimated_duration_minutes'])
            if 0 <= m < 60:
                course.estimated_duration_minutes = m
        except (ValueError, TypeError):
            pass
    if 'estimated_hours' in data:
        try:
            eh = float(data['estimated_hours'])
            course.estimated_hours = eh
            h = int(eh)
            m = int(round((eh - h) * 60))
            if m >= 60:
                h += 1
                m = 0
            course.estimated_duration_hours = h
            course.estimated_duration_minutes = m
        except (ValueError, TypeError):
            pass
    if 'price' in data:
        try:
            course.price = float(data['price'])
        except (ValueError, TypeError):
            pass

    course.save()
    return JsonResponse({
        'status': 'success',
        'message': 'Course auto-saved successfully.',
        'saved_at': timezone.now().isoformat()
    })

@instructor_required
def duplicate_module(request, module_id):
    module = _get_module_or_404(request.user, module_id)
    course_id = module.course.id
    new_module = CurriculumService.duplicate_module_tree(module)
    messages.success(request, f"Module '{module.title}' duplicated as '{new_module.title}'.")
    return redirect('instructor_app:course_curriculum', course_id=course_id)

@instructor_required
def duplicate_lesson(request, lesson_id):
    lesson = _get_lesson_or_404(request.user, lesson_id)
    course_id = lesson.module.course.id
    new_lesson = CurriculumService.duplicate_lesson_tree(lesson)
    messages.success(request, f"Lesson '{lesson.title}' duplicated as '{new_lesson.title}'.")
    return redirect('instructor_app:course_curriculum', course_id=course_id)

@instructor_required
def module_assessment_edit(request, module_id):
    module = _get_module_or_404(request.user, module_id)
    assessment, _ = ModuleAssessment.objects.get_or_create(module=module, defaults={'title': f"{module.title} Assessment"})
    if request.method == 'POST':
        assessment.title = request.POST.get('title', assessment.title).strip()
        assessment.instructions = request.POST.get('instructions', assessment.instructions).strip()
        try:
            assessment.passing_percentage = int(request.POST.get('passing_percentage', assessment.passing_percentage) or 70)
        except ValueError:
            pass
        try:
            assessment.time_limit_minutes = int(request.POST.get('time_limit_minutes', assessment.time_limit_minutes) or 30)
        except ValueError:
            pass
        assessment.is_active = 'is_active' in request.POST
        assessment.save()
        messages.success(request, f"Section Assessment for '{module.title}' updated.")
        return redirect('instructor_app:course_curriculum', course_id=module.course.id)
    return render(request, 'instructor_app/module_assessment_form.html', {'module': module, 'assessment': assessment})

@instructor_required
def api_chunked_upload(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST required'}, status=405)
    return MediaService.handle_chunk_upload(request)

@login_required
def download_lesson_resource(request, resource_id):
    resource = get_object_or_404(LessonResource.objects.select_related('course', 'module', 'lesson'), id=resource_id)
    if not ResourceService.can_access_resource(request.user, resource):
        raise Http404("You do not have permission to download this resource.")

    if not resource.file or not os.path.exists(resource.file.path):
        raise Http404("Resource file is unavailable on the server.")

    resource.download_count += 1
    resource.save(update_fields=['download_count'])
    filename = resource.file_name or os.path.basename(resource.file.name)
    return FileResponse(open(resource.file.path, 'rb'), as_attachment=True, filename=filename)

@login_required
def preview_lesson_resource(request, resource_id):
    resource = get_object_or_404(LessonResource.objects.select_related('course', 'module', 'lesson'), id=resource_id)
    if not ResourceService.can_access_resource(request.user, resource):
        raise Http404("You do not have permission to preview this resource.")

    if not resource.file or not os.path.exists(resource.file.path):
        raise Http404("Resource file is unavailable on the server.")

    filename = resource.file_name or os.path.basename(resource.file.name)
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

    if not resource.is_previewable:
        return redirect('instructor_app:download_lesson_resource', resource_id=resource.id)

    response = FileResponse(open(resource.file.path, 'rb'), as_attachment=False, filename=filename, content_type=content_type)
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response

@instructor_required
def submission_list(request):
    """Instructor view to inspect and grade learner attempts."""
    courses = _get_courses_qs(request.user)
    course_id = request.GET.get('course')
    if request.user.is_admin_user():
        attempts = ExerciseAttempt.objects.all().select_related('learner', 'exercise', 'exercise__lesson', 'exercise__lesson__module__course').order_by('-created_at')
    else:
        attempts = ExerciseAttempt.objects.filter(exercise__lesson__module__course__instructor=request.user).select_related('learner', 'exercise', 'exercise__lesson', 'exercise__lesson__module__course').order_by('-created_at')
    
    if course_id:
        attempts = attempts.filter(exercise__lesson__module__course_id=course_id)

    return render(request, 'instructor_app/submission_list.html', {
        'attempts': attempts[:100],
        'courses': courses,
        'selected_course': course_id
    })

@instructor_required
def submission_grade(request, submission_id):
    if request.user.is_admin_user():
        attempt = get_object_or_404(ExerciseAttempt, id=submission_id)
    else:
        attempt = get_object_or_404(ExerciseAttempt, id=submission_id, exercise__lesson__module__course__instructor=request.user)
    if request.method == 'POST':
        score = int(request.POST.get('score', attempt.score) or 0)
        feedback = request.POST.get('feedback', attempt.feedback).strip()
        is_correct = 'is_correct' in request.POST
        attempt.score = score
        attempt.feedback = feedback
        attempt.is_correct = is_correct
        attempt.save()
        messages.success(request, f"Submission for {attempt.learner.username} graded successfully.")
        return redirect('instructor_app:submission_list')
    return render(request, 'instructor_app/submission_grade.html', {'attempt': attempt})

@instructor_required
def course_exercise_analytics(request, course_id):
    """Analytics view for instructors identifying bottlenecks, common errors, and topic mastery."""
    course = _get_course_or_404(request.user, course_id)
    analytics = LearningAnalyticsService.get_course_analytics(course)
    diagnostics = PerformanceAnalyticsService.get_instructor_course_analytics(course)
    analytics['bottlenecks'] = diagnostics.get('bottleneck_exercises', [])
    analytics['learn_by_trying_impact'] = diagnostics.get('learn_by_trying_improvement_rate', 0.0)

    if request.GET.get('format') == 'json' or request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'analytics': analytics})
    return render(request, 'instructor_app/course_analytics.html', {'course': course, 'analytics': analytics})


@instructor_required
def instructor_portfolio_analytics(request):
    """Portfolio-wide analytics for the authenticated instructor."""
    analytics = LearningAnalyticsService.get_instructor_analytics(request.user)
    if request.GET.get('format') == 'json' or request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'analytics': analytics})
    return render(request, 'instructor_app/portfolio_analytics.html', {'analytics': analytics})


@instructor_required
def course_performance_report(request, course_id=None):
    """
    Instructor Course Performance Report:
    Provides insights into learner participation, course progress, ratings, and assessment performance.
    Instructors can switch between their authored courses and apply date range filters.
    Strictly gates access to courses owned by the authenticated instructor.
    """
    courses = _get_courses_qs(request.user).select_related('category').order_by('-created_at')

    selected_course = None
    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)
    elif request.GET.get('course_id'):
        selected_course = _get_course_or_404(request.user, request.GET.get('course_id'))
    elif courses.exists():
        selected_course = courses.first()

    date_range = request.GET.get('range', 'all')
    if date_range not in ['current_month', '3_months', '6_months', 'all']:
        date_range = 'all'

    summary_list = PerformanceReportService.get_instructor_courses_summary(request.user)
    report = None
    if selected_course:
        report = PerformanceReportService.get_course_performance_report(selected_course, date_range=date_range)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        if report:
            # Serialize for JSON API consumers
            serializable_report = {
                'course_id': report['course'].id,
                'course_title': report['course'].title,
                'overview': report['overview'],
                'enrollment_report': {
                    'total_enrollments': report['enrollment_report']['total_enrollments'],
                    'free_enrollments': report['enrollment_report']['free_enrollments'],
                    'paid_enrollments': report['enrollment_report']['paid_enrollments'],
                    'current_month_enrollments': report['enrollment_report']['current_month_enrollments'],
                    'monthly_trend': report['enrollment_report']['monthly_trend'],
                },
                'progress_report': {
                    'total_enrolled': report['progress_report']['total_enrolled'],
                    'not_started_count': report['progress_report']['not_started_count'],
                    'started_count': report['progress_report']['started_count'],
                    'in_progress_count': report['progress_report']['in_progress_count'],
                    'completed_count': report['progress_report']['completed_count'],
                    'avg_completion_percentage': report['progress_report']['avg_completion_percentage'],
                    'highest_completion_lessons': report['progress_report']['highest_completion_lessons'],
                    'lowest_completion_lessons': report['progress_report']['lowest_completion_lessons'],
                },
                'quiz_report': {
                    'has_quizzes': report['quiz_report']['has_quizzes'],
                    'total_attempts': report['quiz_report']['total_attempts'],
                    'avg_score': report['quiz_report']['avg_score'],
                    'highest_score': report['quiz_report']['highest_score'],
                    'lowest_score': report['quiz_report']['lowest_score'],
                    'unique_learners': report['quiz_report']['unique_learners'],
                },
                'assignment_report': {
                    'has_assignments': report['assignment_report']['has_assignments'],
                    'total_submissions': report['assignment_report']['total_submissions'],
                    'reviewed_submissions': report['assignment_report']['reviewed_submissions'],
                    'pending_submissions': report['assignment_report']['pending_submissions'],
                    'avg_marks': report['assignment_report']['avg_marks'],
                },
                'review_report': {
                    'has_reviews': report['review_report']['has_reviews'],
                    'total_approved_reviews': report['review_report']['total_approved_reviews'],
                    'average_rating': report['review_report']['average_rating'],
                    'distribution': report['review_report']['distribution'],
                },
                'charts': report['charts'],
            }
            return JsonResponse({'status': 'success', 'report': serializable_report})
        return JsonResponse({'status': 'error', 'message': 'No course selected.'}, status=404)

    return render(request, 'instructor_app/course_performance_report.html', {
        'courses': courses,
        'selected_course': selected_course,
        'summary_list': summary_list,
        'report': report,
        'date_range': date_range,
    })


# =========================================================================
# PEER REVIEW ASSIGNMENT INSTRUCTOR TOOLS
# =========================================================================

@instructor_required
def peer_review_assignment_list(request, course_id):
    """List peer review assignments for a course."""
    course = _get_course_or_404(request.user, course_id)
    from django.db.models import Count
    assignments = PeerReviewAssignment.objects.filter(course=course).annotate(
        submission_count=Count('submissions')
    ).order_by('-created_at')

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        data = [{
            'id': a.id,
            'title': a.title,
            'instructions': a.instructions,
            'submission_count': a.submission_count,
            'reviews_required_per_student': a.reviews_required_per_student,
            'min_word_count': a.min_word_count,
            'deadline': a.deadline.isoformat() if a.deadline else None,
            'is_active': a.is_active,
        } for a in assignments]
        return JsonResponse({'status': 'success', 'assignments': data})

    return render(request, 'instructor_app/peer_review_list.html', {
        'course': course,
        'assignments': assignments,
    })


@instructor_required
def peer_review_assignment_create(request, course_id):
    """Create a new peer review assignment with structured rubric criteria."""
    course = _get_course_or_404(request.user, course_id)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        instructions = request.POST.get('instructions', '').strip()
        reviews_required = int(request.POST.get('reviews_required_per_student', 2) or 2)
        min_word_count = int(request.POST.get('min_word_count', 50) or 50)
        deadline = request.POST.get('deadline') or None
        is_active = 'is_active' in request.POST or request.POST.get('is_active') == 'true'

        # Parse rubric criteria: JSON string or form list
        rubric_raw = request.POST.get('rubric_criteria', '').strip()
        rubric_criteria = []
        if rubric_raw:
            try:
                rubric_criteria = json.loads(rubric_raw)
            except Exception:
                pass

        if not rubric_criteria:
            # Fallback to standard rubric items if not specified
            rubric_criteria = [
                {"name": "Concept Understanding", "max_points": 40, "description": "Demonstrates clear grasp of core concepts"},
                {"name": "Implementation Quality", "max_points": 40, "description": "Code or solution is robust, clean, and well structured"},
                {"name": "Clarity & Documentation", "max_points": 20, "description": "Explanation and notes are thorough and well presented"}
            ]

        if not title or not instructions:
            messages.error(request, 'Title and instructions are required.')
        else:
            assignment = PeerReviewAssignment.objects.create(
                course=course,
                title=title,
                instructions=instructions,
                rubric_criteria=rubric_criteria,
                reviews_required_per_student=reviews_required,
                min_word_count=min_word_count,
                deadline=deadline,
                is_active=is_active
            )
            messages.success(request, f"Peer review assignment '{assignment.title}' created successfully.")
            return redirect('instructor_app:peer_review_assignment_list', course_id=course.id)

    return render(request, 'instructor_app/peer_review_form.html', {
        'course': course,
        'assignment': None,
    })


@instructor_required
def peer_review_assignment_edit(request, assignment_id):
    """Edit an existing peer review assignment."""
    assignment = get_object_or_404(PeerReviewAssignment, id=assignment_id) if request.user.is_admin_user() else get_object_or_404(PeerReviewAssignment, id=assignment_id, course__instructor=request.user)
    course = assignment.course

    if request.method == 'POST':
        title = request.POST.get('title', assignment.title).strip()
        instructions = request.POST.get('instructions', assignment.instructions).strip()
        reviews_required = int(request.POST.get('reviews_required_per_student', assignment.reviews_required_per_student) or 2)
        min_word_count = int(request.POST.get('min_word_count', assignment.min_word_count) or 50)
        deadline = request.POST.get('deadline') or None
        is_active = 'is_active' in request.POST

        rubric_raw = request.POST.get('rubric_criteria', '').strip()
        if rubric_raw:
            try:
                assignment.rubric_criteria = json.loads(rubric_raw)
            except Exception:
                pass

        assignment.title = title
        assignment.instructions = instructions
        assignment.reviews_required_per_student = reviews_required
        assignment.min_word_count = min_word_count
        assignment.deadline = deadline
        assignment.is_active = is_active
        assignment.save()

        messages.success(request, f"Peer review assignment '{assignment.title}' updated successfully.")
        return redirect('instructor_app:peer_review_assignment_list', course_id=course.id)

    return render(request, 'instructor_app/peer_review_form.html', {
        'course': course,
        'assignment': assignment,
    })


@instructor_required
@require_POST
def peer_review_assignment_delete(request, assignment_id):
    """Delete a peer review assignment."""
    assignment = get_object_or_404(PeerReviewAssignment, id=assignment_id) if request.user.is_admin_user() else get_object_or_404(PeerReviewAssignment, id=assignment_id, course__instructor=request.user)
    course_id = assignment.course.id
    assignment.delete()
    messages.success(request, 'Peer review assignment deleted.')
    return redirect('instructor_app:peer_review_assignment_list', course_id=course_id)


@instructor_required
def peer_review_submissions(request, assignment_id):
    """View student submissions and peer review evaluations for an assignment."""
    assignment = get_object_or_404(PeerReviewAssignment, id=assignment_id) if request.user.is_admin_user() else get_object_or_404(PeerReviewAssignment, id=assignment_id, course__instructor=request.user)
    submissions = PeerReviewSubmission.objects.filter(assignment=assignment).select_related(
        'author'
    ).prefetch_related('evaluations__reviewer').order_by('-submitted_at')

    return render(request, 'instructor_app/peer_review_submissions.html', {
        'assignment': assignment,
        'course': assignment.course,
        'submissions': submissions,
    })


@instructor_required
@require_POST
def peer_review_evaluation_moderate(request, evaluation_id):
    """Instructor moderation of a peer review evaluation."""
    if request.user.is_admin_user():
        evaluation = get_object_or_404(PeerReviewEvaluation, id=evaluation_id)
    else:
        evaluation = get_object_or_404(PeerReviewEvaluation, id=evaluation_id, submission__assignment__course__instructor=request.user)
    score = request.POST.get('score')
    feedback = request.POST.get('feedback_text', evaluation.feedback_text).strip()
    status = request.POST.get('status', PeerReviewEvaluation.Status.COMPLETED)

    if score is not None:
        try:
            evaluation.score = max(0, min(100, int(score)))
        except ValueError:
            pass
    evaluation.feedback_text = feedback
    if status in PeerReviewEvaluation.Status.values:
        evaluation.status = status
    evaluation.save()

    messages.success(request, f"Evaluation moderated successfully (Score: {evaluation.score}).")
    return redirect('instructor_app:peer_review_submissions', assignment_id=evaluation.submission.assignment.id)


# =========================================================================
# COURSE LEARNER SUBMISSIONS & ASSIGNMENT GRADING
# =========================================================================

@instructor_required
def course_submissions(request, course_id):
    """Comprehensive submissions overview for a course: section assessments and assignments."""
    course = _get_course_or_404(request.user, course_id)
    assessment_attempts = ModuleAssessmentAttempt.objects.filter(
        assessment__module__course=course
    ).select_related('learner', 'assessment', 'assessment__module').order_by('-started_at')[:50]

    assignment_submissions = LessonAssignmentSubmission.objects.filter(
        lesson__module__course=course
    ).select_related('learner', 'lesson', 'lesson__module').order_by('-submitted_at')[:50]

    return render(request, 'instructor_app/course_submissions.html', {
        'course': course,
        'assessment_attempts': assessment_attempts,
        'assignment_submissions': assignment_submissions,
    })


@instructor_required
def grade_assignment_submission(request, submission_id):
    """Grade a learner's lesson assignment submission."""
    if request.user.is_admin_user():
        submission = get_object_or_404(LessonAssignmentSubmission, id=submission_id)
    else:
        submission = get_object_or_404(
            LessonAssignmentSubmission,
            id=submission_id,
            lesson__module__course__instructor=request.user
        )
    course = submission.lesson.module.course

    if request.method == 'POST':
        grade = request.POST.get('grade')
        status = request.POST.get('status', LessonAssignmentSubmission.Status.GRADED)
        feedback = (request.POST.get('instructor_feedback') or request.POST.get('feedback') or '').strip()

        if grade is not None and grade != '':
            try:
                submission.grade = max(0, min(100, int(grade)))
            except ValueError:
                pass
        if status in LessonAssignmentSubmission.Status.values:
            submission.status = status
        submission.instructor_feedback = feedback
        submission.save()

        messages.success(request, f"Assignment for {submission.learner.username} graded successfully.")
        return redirect('instructor_app:course_submissions', course_id=course.id)

    return render(request, 'instructor_app/assignment_grade.html', {
        'course': course,
        'submission': submission,
    })


# =========================================================================
# BASIC QUIZ SYSTEM — INSTRUCTOR MANAGEMENT
# =========================================================================

@instructor_required
def quiz_list(request):
    """Lists all quizzes created by the instructor."""
    courses = _get_courses_qs(request.user)
    course_id = request.GET.get('course')
    if request.user.is_admin_user():
        quizzes = Quiz.objects.all().select_related('course', 'lesson').prefetch_related('questions', 'attempts')
    else:
        quizzes = Quiz.objects.filter(instructor=request.user).select_related('course', 'lesson').prefetch_related('questions', 'attempts')

    if course_id:
        quizzes = quizzes.filter(course_id=course_id)

    return render(request, 'instructor_app/quiz_list.html', {
        'quizzes': quizzes,
        'courses': courses,
        'selected_course': course_id,
    })


@instructor_required
def quiz_create(request, course_id=None):
    """Create a new quiz for a course."""
    courses = _get_courses_qs(request.user)
    selected_course = None
    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)

    if request.method == 'POST':
        c_id = request.POST.get('course_id') or request.POST.get('course') or (selected_course.id if selected_course else None)
        course = _get_course_or_404(request.user, c_id)
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        lesson_id = request.POST.get('lesson_id')
        lesson = None
        if lesson_id:
            lesson = Lesson.objects.filter(id=lesson_id, module__course=course).first()

        try:
            pass_percentage = float(request.POST.get('pass_percentage', 50) or 50)
        except (ValueError, TypeError):
            pass_percentage = 50.0
        allow_retakes = 'allow_retakes' in request.POST
        is_published = 'is_published' in request.POST

        if not title:
            messages.error(request, 'Quiz title is required.')
        else:
            quiz = Quiz.objects.create(
                course=course,
                lesson=lesson,
                instructor=request.user,
                title=title,
                description=description,
                pass_percentage=pass_percentage,
                allow_retakes=allow_retakes,
                is_published=is_published
            )
            messages.success(request, f"Quiz '{quiz.title}' created! Now add your questions.")
            return redirect('instructor_app:quiz_question_manage', quiz_id=quiz.id)

    lessons = []
    if selected_course:
        lessons = Lesson.objects.filter(module__course=selected_course).order_by('module__order', 'order')

    return render(request, 'instructor_app/quiz_form.html', {
        'quiz': None,
        'courses': courses,
        'selected_course': selected_course,
        'lessons': lessons,
    })


@instructor_required
def quiz_edit(request, quiz_id):
    """Edit quiz settings."""
    quiz = _get_quiz_or_404(request.user, quiz_id)
    courses = _get_courses_qs(request.user)
    lessons = Lesson.objects.filter(module__course=quiz.course).order_by('module__order', 'order')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        lesson_id = request.POST.get('lesson_id')
        lesson = None
        if lesson_id:
            lesson = Lesson.objects.filter(id=lesson_id, module__course=quiz.course).first()

        try:
            pass_percentage = float(request.POST.get('pass_percentage', quiz.pass_percentage) or 50)
        except (ValueError, TypeError):
            pass_percentage = float(quiz.pass_percentage)
        allow_retakes = 'allow_retakes' in request.POST
        is_published = 'is_published' in request.POST

        if not title:
            messages.error(request, 'Quiz title cannot be empty.')
        else:
            quiz.title = title
            quiz.description = description
            quiz.lesson = lesson
            quiz.pass_percentage = pass_percentage
            quiz.allow_retakes = allow_retakes
            quiz.is_published = is_published
            quiz.save()
            messages.success(request, f"Quiz '{quiz.title}' updated successfully.")
            return redirect('instructor_app:quiz_list')

    return render(request, 'instructor_app/quiz_form.html', {
        'quiz': quiz,
        'courses': courses,
        'selected_course': quiz.course,
        'lessons': lessons,
    })


@instructor_required
@require_POST
def quiz_delete(request, quiz_id):
    """Delete a quiz."""
    quiz = _get_quiz_or_404(request.user, quiz_id)
    quiz.delete()
    messages.success(request, 'Quiz deleted successfully.')
    return redirect('instructor_app:quiz_list')


@instructor_required
def quiz_question_manage(request, quiz_id):
    """View and manage questions for a specific quiz."""
    quiz = _get_quiz_or_404(request.user, quiz_id)
    questions = quiz.questions.all().order_by('order', 'id')
    return render(request, 'instructor_app/quiz_questions.html', {
        'quiz': quiz,
        'questions': questions,
    })


@instructor_required
def quiz_question_create(request, quiz_id):
    """Add a new question (MCQ or True/False) to a quiz."""
    quiz = _get_quiz_or_404(request.user, quiz_id)

    if request.method == 'POST':
        q_type = request.POST.get('question_type', 'MCQ')
        q_text = request.POST.get('question_text', '').strip()
        marks = int(request.POST.get('marks', 1) or 1)
        explanation = request.POST.get('explanation', '').strip()
        order = int(request.POST.get('order', quiz.questions.count() + 1) or 1)

        if not q_text:
            messages.error(request, 'Question text is required.')
        elif q_type == 'MCQ':
            opt_a = request.POST.get('option_a', '').strip()
            opt_b = request.POST.get('option_b', '').strip()
            opt_c = request.POST.get('option_c', '').strip()
            opt_d = request.POST.get('option_d', '').strip()
            correct_ans = (request.POST.get('correct_answer_mcq') or request.POST.get('correct_answer') or 'A').strip().upper()

            if not (opt_a and opt_b and opt_c and opt_d):
                messages.error(request, 'All four options (A, B, C, D) are required for Multiple Choice questions.')
            else:
                QuizQuestion.objects.create(
                    quiz=quiz,
                    question_type=QuizQuestion.QuestionType.MCQ,
                    question_text=q_text,
                    option_a=opt_a,
                    option_b=opt_b,
                    option_c=opt_c,
                    option_d=opt_d,
                    correct_answer=correct_ans,
                    marks=marks,
                    explanation=explanation,
                    order=order
                )
                messages.success(request, 'MCQ Question added successfully.')
                return redirect('instructor_app:quiz_question_manage', quiz_id=quiz.id)

        elif q_type == 'TRUE_FALSE':
            correct_ans = (request.POST.get('correct_answer_tf') or request.POST.get('correct_answer') or 'True').strip()
            QuizQuestion.objects.create(
                quiz=quiz,
                question_type=QuizQuestion.QuestionType.TRUE_FALSE,
                question_text=q_text,
                correct_answer=correct_ans,
                marks=marks,
                explanation=explanation,
                order=order
            )
            messages.success(request, 'True/False Question added successfully.')
            return redirect('instructor_app:quiz_question_manage', quiz_id=quiz.id)

    return render(request, 'instructor_app/quiz_question_form.html', {
        'quiz': quiz,
        'question': None,
        'next_order': quiz.questions.count() + 1,
    })


@instructor_required
def quiz_question_edit(request, question_id):
    """Edit an existing quiz question."""
    if request.user.is_admin_user():
        question = get_object_or_404(QuizQuestion, id=question_id)
    else:
        question = get_object_or_404(QuizQuestion, id=question_id, quiz__instructor=request.user)
    quiz = question.quiz

    if request.method == 'POST':
        q_type = request.POST.get('question_type', question.question_type)
        q_text = request.POST.get('question_text', '').strip()
        marks = int(request.POST.get('marks', question.marks) or 1)
        explanation = request.POST.get('explanation', '').strip()
        order = int(request.POST.get('order', question.order) or 1)

        if not q_text:
            messages.error(request, 'Question text cannot be empty.')
        else:
            question.question_type = q_type
            question.question_text = q_text
            question.marks = marks
            question.explanation = explanation
            question.order = order

            if q_type == 'MCQ':
                question.option_a = request.POST.get('option_a', '').strip()
                question.option_b = request.POST.get('option_b', '').strip()
                question.option_c = request.POST.get('option_c', '').strip()
                question.option_d = request.POST.get('option_d', '').strip()
                question.correct_answer = (request.POST.get('correct_answer_mcq') or request.POST.get('correct_answer') or 'A').strip().upper()
            else:
                question.correct_answer = (request.POST.get('correct_answer_tf') or request.POST.get('correct_answer') or 'True').strip()

            question.save()
            messages.success(request, 'Question updated successfully.')
            return redirect('instructor_app:quiz_question_manage', quiz_id=quiz.id)

    return render(request, 'instructor_app/quiz_question_form.html', {
        'quiz': quiz,
        'question': question,
        'next_order': question.order,
    })


@instructor_required
@require_POST
def quiz_question_delete(request, question_id):
    """Delete a quiz question."""
    if request.user.is_admin_user():
        question = get_object_or_404(QuizQuestion, id=question_id)
    else:
        question = get_object_or_404(QuizQuestion, id=question_id, quiz__instructor=request.user)
    quiz_id = question.quiz.id
    question.delete()
    messages.success(request, 'Question deleted successfully.')
    return redirect('instructor_app:quiz_question_manage', quiz_id=quiz_id)


@instructor_required
def quiz_attempts_view(request, quiz_id):
    """View learner attempts and score breakdown for a quiz."""
    quiz = _get_quiz_or_404(request.user, quiz_id)
    attempts = quiz.attempts.all().select_related('learner').prefetch_related('answers__question').order_by('-started_at')
    return render(request, 'instructor_app/quiz_attempts.html', {
        'quiz': quiz,
        'attempts': attempts,
    })


# =========================================================================
# BASIC ASSIGNMENT SYSTEM — INSTRUCTOR MANAGEMENT
# =========================================================================

@instructor_required
def assignment_list(request):
    """List all course assignments created by the instructor."""
    courses = _get_courses_qs(request.user)
    course_id = request.GET.get('course')
    if request.user.is_admin_user():
        assignments = Assignment.objects.all().select_related('course', 'lesson').prefetch_related('submissions')
    else:
        assignments = Assignment.objects.filter(instructor=request.user).select_related('course', 'lesson').prefetch_related('submissions')

    if course_id:
        assignments = assignments.filter(course_id=course_id)

    return render(request, 'instructor_app/assignment_list.html', {
        'assignments': assignments,
        'courses': courses,
        'selected_course': course_id,
    })


@instructor_required
def assignment_create(request, course_id=None):
    """Create a new course assignment."""
    courses = _get_courses_qs(request.user)
    selected_course = None
    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)

    if request.method == 'POST':
        c_id = request.POST.get('course_id') or request.POST.get('course') or (selected_course.id if selected_course else None)
        course = _get_course_or_404(request.user, c_id)
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        total_marks = int(request.POST.get('total_marks', 100) or 100)
        deadline = request.POST.get('deadline') or None
        is_published = 'is_published' in request.POST

        lesson_id = request.POST.get('lesson_id')
        lesson = None
        if lesson_id:
            lesson = Lesson.objects.filter(id=lesson_id, module__course=course).first()

        if not title or not description:
            messages.error(request, 'Title and description/instructions are required.')
        else:
            assignment = Assignment.objects.create(
                course=course,
                lesson=lesson,
                instructor=request.user,
                title=title,
                description=description,
                total_marks=total_marks,
                deadline=deadline,
                is_published=is_published
            )
            messages.success(request, f"Assignment '{assignment.title}' created successfully.")
            return redirect('instructor_app:assignment_list')

    lessons = []
    if selected_course:
        lessons = Lesson.objects.filter(module__course=selected_course).order_by('module__order', 'order')

    return render(request, 'instructor_app/assignment_form.html', {
        'assignment': None,
        'courses': courses,
        'selected_course': selected_course,
        'lessons': lessons,
    })


@instructor_required
def assignment_edit(request, assignment_id):
    """Edit assignment details."""
    assignment = _get_assignment_or_404(request.user, assignment_id)
    courses = _get_courses_qs(request.user)
    lessons = Lesson.objects.filter(module__course=assignment.course).order_by('module__order', 'order')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        total_marks = int(request.POST.get('total_marks', assignment.total_marks) or 100)
        deadline = request.POST.get('deadline') or None
        is_published = 'is_published' in request.POST

        lesson_id = request.POST.get('lesson_id')
        lesson = None
        if lesson_id:
            lesson = Lesson.objects.filter(id=lesson_id, module__course=assignment.course).first()

        if not title or not description:
            messages.error(request, 'Title and instructions are required.')
        else:
            assignment.title = title
            assignment.description = description
            assignment.lesson = lesson
            assignment.total_marks = total_marks
            assignment.deadline = deadline
            assignment.is_published = is_published
            assignment.save()
            messages.success(request, f"Assignment '{assignment.title}' updated successfully.")
            return redirect('instructor_app:assignment_list')

    return render(request, 'instructor_app/assignment_form.html', {
        'assignment': assignment,
        'courses': courses,
        'selected_course': assignment.course,
        'lessons': lessons,
    })


@instructor_required
@require_POST
def assignment_delete(request, assignment_id):
    """Delete an assignment."""
    assignment = _get_assignment_or_404(request.user, assignment_id)
    assignment.delete()
    messages.success(request, 'Assignment deleted successfully.')
    return redirect('instructor_app:assignment_list')


@instructor_required
def assignment_submissions_view(request, assignment_id):
    """View learner submissions for an assignment."""
    assignment = _get_assignment_or_404(request.user, assignment_id)
    submissions = assignment.submissions.all().select_related('learner').order_by('-submitted_at')
    return render(request, 'instructor_app/assignment_submissions.html', {
        'assignment': assignment,
        'submissions': submissions,
    })


@instructor_required
def assignment_submission_review(request, submission_id):
    """Review and grade a learner's assignment submission."""
    if request.user.is_admin_user():
        submission = get_object_or_404(AssignmentSubmission, id=submission_id)
    else:
        submission = get_object_or_404(
            AssignmentSubmission,
            id=submission_id,
            assignment__instructor=request.user
        )
    assignment = submission.assignment

    if request.method == 'POST':
        marks = request.POST.get('marks_obtained')
        feedback = (request.POST.get('instructor_feedback') or request.POST.get('feedback') or '').strip()

        if marks is not None and marks != '':
            try:
                m_int = max(0, min(assignment.total_marks, int(marks)))
                submission.marks_obtained = m_int
            except ValueError:
                pass

        submission.instructor_feedback = feedback
        submission.status = AssignmentSubmission.Status.REVIEWED
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.save()

        messages.success(request, f"Submission for {submission.learner.username} reviewed successfully.")
        return redirect('instructor_app:assignment_submissions_view', assignment_id=assignment.id)

    return render(request, 'instructor_app/assignment_submission_review.html', {
        'submission': submission,
        'assignment': assignment,
    })




# =========================================================================
# COURSE PROGRESS TRACKING OVERVIEW (INSTRUCTOR)
# =========================================================================

@instructor_required
def course_progress_list(request):
    """
    Overview of learner progress across all instructor-owned courses.
    Displays:
    - Enrolled learners count
    - Started learners count
    - Completed learners count
    - Average course completion percentage
    """
    courses = _get_courses_qs(request.user).order_by('-created_at')
    
    course_progress_data = []
    for c in courses:
        enrollments = c.enrollments.all()
        enrolled_count = enrollments.count()
        started_count = enrollments.filter(Q(progress_percentage__gt=0) | Q(completed=True)).count()
        completed_count = enrollments.filter(completed=True).count()
        
        if enrolled_count > 0:
            avg_completion = round(sum(e.progress_percentage for e in enrollments) / enrolled_count, 1)
        else:
            avg_completion = 0.0

        course_progress_data.append({
            'course': c,
            'total_lessons': c.total_lessons(published_only=True),
            'enrolled_count': enrolled_count,
            'started_count': started_count,
            'completed_count': completed_count,
            'avg_completion': avg_completion,
        })

    return render(request, 'instructor_app/course_progress_list.html', {
        'course_progress_data': course_progress_data,
    })


@instructor_required
def course_learner_progress(request, course_id):
    """
    Detailed learner-by-learner progress for a specific instructor-owned course.
    Instructors cannot access progress for courses they do not own.
    """
    course = _get_course_or_404(request.user, course_id)
    enrollments = course.enrollments.select_related('learner', 'last_accessed_lesson').order_by('-last_accessed_at')

    # Update progress to ensure consistency
    for e in enrollments:
        e.update_progress()

    enrolled_count = enrollments.count()
    started_count = enrollments.filter(Q(progress_percentage__gt=0) | Q(completed=True)).count()
    completed_count = enrollments.filter(completed=True).count()
    avg_completion = round(sum(e.progress_percentage for e in enrollments) / enrolled_count, 1) if enrolled_count > 0 else 0.0

    return render(request, 'instructor_app/course_learner_progress.html', {
        'course': course,
        'enrollments': enrollments,
        'enrolled_count': enrolled_count,
        'started_count': started_count,
        'completed_count': completed_count,
        'avg_completion': avg_completion,
        'total_published_lessons': course.total_lessons(published_only=True),
    })


# ==============================================================================
# Flashcard Management Studio (Instructor)
# ==============================================================================

@instructor_required
def flashcard_list(request, course_id=None):
    """
    Lists flashcards for instructor-owned courses.
    Allows filtering by course and searching by prompt/answer text.
    """
    courses = _get_courses_qs(request.user).order_by('title')
    selected_course = None

    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)
        flashcards = Flashcard.objects.filter(course=selected_course)
    else:
        req_c = request.GET.get('course')
        if req_c:
            selected_course = _get_course_or_404(request.user, req_c)
            flashcards = Flashcard.objects.filter(course=selected_course)
        else:
            flashcards = Flashcard.objects.all() if request.user.is_admin_user() else Flashcard.objects.filter(course__in=courses)

    q = request.GET.get('q', '').strip()
    if q:
        flashcards = flashcards.filter(Q(front__icontains=q) | Q(back__icontains=q) | Q(topic__icontains=q))

    flashcards = flashcards.select_related('course', 'module', 'lesson').prefetch_related('reviews').order_by('-created_at')

    return render(request, 'instructor_app/flashcard_list.html', {
        'courses': courses,
        'selected_course': selected_course,
        'flashcards': flashcards,
        'q': q,
    })


@instructor_required
def flashcard_create(request, course_id=None):
    """
    Allows instructors to create flashcards for their own courses.
    Optionally associated with a course module and lesson.
    """
    courses = _get_courses_qs(request.user).order_by('title')
    if not courses.exists():
        messages.warning(request, "You must create a course before creating flashcards.")
        return redirect('instructor_app:course_create')

    selected_course = None
    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)
    else:
        req_c = request.GET.get('course')
        if req_c:
            selected_course = _get_course_or_404(request.user, req_c)
        else:
            selected_course = courses.first()

    modules = CourseModule.objects.filter(course__in=courses).select_related('course').order_by('course__title', 'order')
    lessons = Lesson.objects.filter(module__course__in=courses).select_related('module', 'module__course').order_by('module__order', 'order')

    if request.method == 'POST':
        c_id = request.POST.get('course_id')
        course = get_object_or_404(Course, id=c_id, instructor=request.user)

        mod_id = request.POST.get('module_id')
        module = CourseModule.objects.filter(id=mod_id, course=course).first() if mod_id else None

        les_id = request.POST.get('lesson_id')
        lesson = Lesson.objects.filter(id=les_id, module__course=course).first() if les_id else None

        front = request.POST.get('front', '').strip()
        back = request.POST.get('back', '').strip()
        topic = request.POST.get('topic', '').strip()
        code_snippet = request.POST.get('code_snippet', '').strip()

        if not front or not back:
            messages.error(request, "Front (Question) and Back (Answer) are both required.")
            return render(request, 'instructor_app/flashcard_form.html', {
                'courses': courses,
                'selected_course': course,
                'modules': modules,
                'lessons': lessons,
            })

        card = Flashcard.objects.create(
            course=course,
            module=module,
            lesson=lesson,
            created_by=request.user,
            front=front,
            back=back,
            topic=topic,
            code_snippet=code_snippet,
        )

        messages.success(request, f"Flashcard created successfully for '{course.title}'!")
        return redirect('instructor_app:flashcard_list')

    return render(request, 'instructor_app/flashcard_form.html', {
        'courses': courses,
        'selected_course': selected_course,
        'modules': modules,
        'lessons': lessons,
    })


@instructor_required
def flashcard_edit(request, card_id):
    """
    Edits an existing instructor flashcard.
    Guarantees course ownership permissions.
    """
    card = get_object_or_404(Flashcard, id=card_id)
    if card.course and card.course.instructor != request.user and not request.user.is_admin_user():
        messages.error(request, "You do not have permission to manage this flashcard.")
        return redirect('instructor_app:flashcard_list')

    courses = _get_courses_qs(request.user).order_by('title')
    modules = CourseModule.objects.filter(course=card.course).order_by('order') if card.course else CourseModule.objects.none()
    lessons = Lesson.objects.filter(module__course=card.course).order_by('module__order', 'order') if card.course else Lesson.objects.none()

    if request.method == 'POST':
        c_id = request.POST.get('course_id')
        course = get_object_or_404(Course, id=c_id, instructor=request.user)

        mod_id = request.POST.get('module_id')
        module = CourseModule.objects.filter(id=mod_id, course=course).first() if mod_id else None

        les_id = request.POST.get('lesson_id')
        lesson = Lesson.objects.filter(id=les_id, module__course=course).first() if les_id else None

        front = request.POST.get('front', '').strip()
        back = request.POST.get('back', '').strip()
        topic = request.POST.get('topic', '').strip()
        code_snippet = request.POST.get('code_snippet', '').strip()

        if not front or not back:
            messages.error(request, "Front (Question) and Back (Answer) are both required.")
            return render(request, 'instructor_app/flashcard_form.html', {
                'card': card,
                'courses': courses,
                'modules': modules,
                'lessons': lessons,
            })

        card.course = course
        card.module = module
        card.lesson = lesson
        card.front = front
        card.back = back
        card.topic = topic
        card.code_snippet = code_snippet
        card.save()

        messages.success(request, "Flashcard updated successfully!")
        return redirect('instructor_app:flashcard_list')

    return render(request, 'instructor_app/flashcard_form.html', {
        'card': card,
        'courses': courses,
        'modules': modules,
        'lessons': lessons,
    })


@instructor_required
@require_POST
def flashcard_delete(request, card_id):
    """
    Deletes an instructor-created flashcard.
    Guarantees course ownership verification.
    """
    card = get_object_or_404(Flashcard, id=card_id)
    if card.course and card.course.instructor != request.user and not request.user.is_admin_user():
        messages.error(request, "Permission denied.")
        return redirect('instructor_app:flashcard_list')

    card_prompt = card.front[:30]
    card.delete()
    messages.success(request, f"Flashcard '{card_prompt}...' was deleted.")
    return redirect('instructor_app:flashcard_list')


@instructor_required
def instructor_certificate_list(request, course_id=None):
    """
    View certificates issued for courses taught by the logged-in instructor.
    Strictly isolated by course instructor ownership.
    """
    from learner_app.models import Certificate, Enrollment
    instructor_courses = _get_courses_qs(request.user).order_by('title')

    selected_course = None
    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)
        certificates = Certificate.objects.filter(course=selected_course)
    else:
        certificates = Certificate.objects.all() if request.user.is_admin_user() else Certificate.objects.filter(course__instructor=request.user)

    certificates = certificates.select_related('learner', 'course').order_by('-issued_at')

    # Optional course filter from query param
    course_filter = request.GET.get('course')
    if course_filter and not selected_course:
        try:
            cid = int(course_filter)
            c_obj = instructor_courses.filter(id=cid).first()
            if c_obj:
                selected_course = c_obj
                certificates = certificates.filter(course=c_obj)
        except ValueError:
            pass

    # Search filter
    q = request.GET.get('q', '').strip()
    if q:
        certificates = certificates.filter(
            Q(certificate_code__icontains=q) |
            Q(learner__username__icontains=q) |
            Q(learner__first_name__icontains=q) |
            Q(learner__last_name__icontains=q) |
            Q(learner__email__icontains=q) |
            Q(course__title__icontains=q)
        )

    if request.user.is_admin_user():
        total_certificates = Certificate.objects.count()
        completed_learners = Enrollment.objects.filter(completed=True).count()
        valid_certificates = Certificate.objects.filter(is_revoked=False).count()
    else:
        total_certificates = Certificate.objects.filter(course__instructor=request.user).count()
        completed_learners = Enrollment.objects.filter(course__instructor=request.user, completed=True).count()
        valid_certificates = Certificate.objects.filter(course__instructor=request.user, is_revoked=False).count()

    paginator = Paginator(certificates, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'instructor_app/certificate_list.html', {
        'page_obj': page_obj,
        'certificates': page_obj,
        'instructor_courses': instructor_courses,
        'selected_course': selected_course,
        'total_certificates': total_certificates,
        'completed_learners': completed_learners,
        'valid_certificates': valid_certificates,
        'q': q,
    })


# -----------------------------------------------------------------------------
# Course Discussion and Q&A System (Instructor Studio)
# -----------------------------------------------------------------------------

@instructor_required
def instructor_discussion_list(request, course_id=None):
    """
    Studio Q&A management: lists discussions for courses authored by the current instructor.
    Supports filtering by course, unanswered status, keyword search, and direct reply authoring.
    """
    instructor_courses = _get_courses_qs(request.user)
    selected_course = None

    if course_id:
        selected_course = _get_course_or_404(request.user, course_id)
        discussions = Discussion.objects.filter(course=selected_course)
    else:
        course_filter = request.GET.get('course')
        if course_filter:
            try:
                cid = int(course_filter)
                c_obj = instructor_courses.filter(id=cid).first()
                if c_obj:
                    selected_course = c_obj
                    discussions = Discussion.objects.filter(course=c_obj)
                else:
                    discussions = Discussion.objects.filter(course__in=instructor_courses)
            except ValueError:
                discussions = Discussion.objects.filter(course__in=instructor_courses)
        else:
            discussions = Discussion.objects.filter(course__in=instructor_courses)

    # Keyword search across title, content, author, course
    q = request.GET.get('q', '').strip()
    if q:
        discussions = discussions.filter(
            Q(title__icontains=q) |
            Q(content__icontains=q) |
            Q(author__first_name__icontains=q) |
            Q(author__last_name__icontains=q) |
            Q(author__username__icontains=q) |
            Q(course__title__icontains=q)
        )

    # Status filter
    status_filter = request.GET.get('status', 'all').lower()
    if status_filter == 'unanswered':
        discussions = discussions.annotate(r_count=Count('replies')).filter(r_count=0)
    elif status_filter == 'answered':
        discussions = discussions.annotate(r_count=Count('replies')).filter(r_count__gt=0)
    elif status_filter == 'solved':
        discussions = discussions.filter(is_solved=True)

    discussions = discussions.select_related('course', 'author', 'lesson').prefetch_related('replies__author').order_by('-created_at')

    # Studio-wide metrics
    total_questions = Discussion.objects.filter(course__in=instructor_courses).count()
    unanswered_questions = Discussion.objects.filter(course__in=instructor_courses).annotate(r_count=Count('replies')).filter(r_count=0).count()
    solved_questions = Discussion.objects.filter(course__in=instructor_courses, is_solved=True).count()

    paginator = Paginator(discussions, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    params = request.GET.copy()
    if 'page' in params:
        del params['page']
    query_string = params.urlencode()

    return render(request, 'instructor_app/discussion_list.html', {
        'page_obj': page_obj,
        'discussions': page_obj,
        'instructor_courses': instructor_courses,
        'selected_course': selected_course,
        'total_questions': total_questions,
        'unanswered_questions': unanswered_questions,
        'solved_questions': solved_questions,
        'status_filter': status_filter,
        'q': q,
        'query_string': query_string,
    })


@instructor_required
@require_POST
def instructor_discussion_reply_create(request, discussion_id):
    """
    Allows the instructor to directly post an answer to a question on their course.
    Automatically marks is_instructor_answer=True and notifies the question author.
    """
    if request.user.is_admin_user():
        discussion = get_object_or_404(Discussion, id=discussion_id)
    else:
        discussion = get_object_or_404(Discussion, id=discussion_id, course__instructor=request.user)
    content = request.POST.get('content', '').strip()

    if not content:
        messages.error(request, "Reply content cannot be empty.")
        return redirect('instructor_app:discussion_list')

    reply = DiscussionReply.objects.create(
        discussion=discussion,
        author=request.user,
        content=content,
        is_instructor_answer=True
    )

    messages.success(request, "Your instructor reply has been posted successfully.")
    return redirect('instructor_app:discussion_list')


@instructor_required
@require_POST
def instructor_discussion_delete(request, discussion_id):
    """
    Allows instructors to moderate/delete inappropriate questions in their courses.
    """
    if request.user.is_admin_user():
        discussion = get_object_or_404(Discussion, id=discussion_id)
    else:
        discussion = get_object_or_404(Discussion, id=discussion_id, course__instructor=request.user)
    title = discussion.title
    discussion.delete()
    messages.success(request, f"Question '{title}' has been deleted.")
    return redirect('instructor_app:discussion_list')


@instructor_required
def instructor_reviews_list(request, course_id=None):
    """
    View course reviews and ratings for courses owned by the authenticated instructor.
    Instructors can view approved reviews, average rating, and rating distribution,
    but cannot modify or delete learner reviews.
    """
    courses = _get_courses_qs(request.user).order_by('-created_at')
    selected_course = None
    if course_id:
        selected_course = get_object_or_404(courses, id=course_id)
        reviews = CourseReview.objects.filter(course=selected_course, is_approved=True)
    else:
        cid = request.GET.get('course')
        if cid and cid.isdigit():
            c_obj = courses.filter(id=int(cid)).first()
            if c_obj:
                selected_course = c_obj
                reviews = CourseReview.objects.filter(course=c_obj, is_approved=True)
            else:
                reviews = CourseReview.objects.filter(course__in=courses, is_approved=True)
        else:
            reviews = CourseReview.objects.filter(course__in=courses, is_approved=True)

    reviews = reviews.select_related('learner', 'course').order_by('-created_at')

    # Calculate metrics
    total_reviews = reviews.count()
    avg_rating_val = reviews.aggregate(avg=Avg('rating'))['avg']
    avg_rating = round(float(avg_rating_val), 2) if avg_rating_val else 5.00

    rating_counts = {i: reviews.filter(rating=i).count() for i in range(1, 6)}
    rating_percentages = {
        i: round((rating_counts[i] / total_reviews * 100), 1) if total_reviews > 0 else 0.0
        for i in range(1, 6)
    }

    return render(request, 'instructor_app/reviews_list.html', {
        'courses': courses,
        'selected_course': selected_course,
        'reviews': reviews,
        'total_reviews': total_reviews,
        'avg_rating': avg_rating,
        'rating_counts': rating_counts,
        'rating_percentages': rating_percentages,
    })


@instructor_required
def instructor_sales_payments(request, course_id=None):
    """
    Displays instructor-specific course sales information using actual verified payment records.
    Filters by instructor-owned courses and Payment.Status.PAID.
    """
    courses = _get_courses_qs(request.user).order_by('-created_at')
    selected_course = None
    payments = Payment.objects.filter(course__in=courses, status=Payment.Status.PAID)

    if course_id:
        selected_course = get_object_or_404(courses, id=course_id)
        payments = payments.filter(course=selected_course)
    else:
        cid = request.GET.get('course')
        if cid and cid.isdigit():
            c_obj = courses.filter(id=int(cid)).first()
            if c_obj:
                selected_course = c_obj
                payments = payments.filter(course=c_obj)

    payments = payments.select_related('learner', 'course').order_by('-created_at')

    total_sales_count = payments.count()
    total_paise = payments.aggregate(tot=Sum('amount_paise'))['tot'] or 0
    gross_revenue = round(total_paise / 100.0, 2)

    return render(request, 'instructor_app/sales_payments.html', {
        'courses': courses,
        'selected_course': selected_course,
        'payments': payments,
        'total_sales_count': total_sales_count,
        'gross_revenue': gross_revenue,
    })



