from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q, Count, Prefetch, Sum
from datetime import datetime
from .models import User, PlatformSettings, Category, Subcategory, Tag, AuditLog, ContentModerationReport
from instructor_app.models import Course, InstructorApplication, InstructorProfile, CourseReviewHistory, Quiz, QuizQuestion, Assignment
from learner_app.models import (
    Enrollment, QuizAttempt, AssignmentSubmission, Flashcard, FlashcardProgress, FlashcardReview,
    Discussion, DiscussionReply, Certificate, CourseReview, Payment
)
from learner_app.services.learning_analytics_service import LearningAnalyticsService
from instructor_app.services.performance_report_service import PerformanceReportService

def is_platform_admin(user):
    return user.is_authenticated and (user.role == User.Role.ADMIN or user.is_superuser)

@login_required
@user_passes_test(is_platform_admin)
def admin_dashboard(request):
    total_users = User.objects.count()
    total_learners = User.objects.filter(role=User.Role.LEARNER).count()
    total_instructors = User.objects.filter(role=User.Role.INSTRUCTOR).count()
    approved_instructors = InstructorApplication.objects.filter(status=InstructorApplication.Status.APPROVED).count()
    pending_instructors = InstructorApplication.objects.filter(status=InstructorApplication.Status.PENDING).count()
    total_courses = Course.objects.count()
    published_courses = Course.objects.filter(status=Course.Status.PUBLISHED).count()
    draft_courses = Course.objects.filter(status=Course.Status.DRAFT).count()
    pending_courses = Course.objects.filter(status=Course.Status.SUBMITTED).count()
    total_enrollments = Enrollment.objects.count()

    # Verified Razorpay Payments
    successful_payments = Payment.objects.filter(status=Payment.Status.PAID)
    successful_purchases_count = successful_payments.count()
    total_verified_revenue_paise = successful_payments.aggregate(tot=Sum('amount_paise'))['tot'] or 0
    total_verified_revenue_inr = round(total_verified_revenue_paise / 100.0, 2)
    recent_transactions = successful_payments.select_related('learner', 'course').order_by('-created_at')[:6]
    recent_course_publications = Course.objects.filter(status=Course.Status.PUBLISHED).select_related('instructor', 'category').order_by('-published_at', '-updated_at')[:5]

    recent_users = User.objects.order_by('-created_at')[:8]
    recent_logs = AuditLog.objects.order_by('-timestamp')[:8]
    pending_apps = InstructorApplication.objects.filter(status=InstructorApplication.Status.PENDING).select_related('user')[:5]
    pending_course_list = Course.objects.filter(status=Course.Status.SUBMITTED).select_related('instructor', 'category')[:5]

    context = {
        'total_users': total_users,
        'total_learners': total_learners,
        'total_instructors': total_instructors,
        'approved_instructors': approved_instructors,
        'pending_instructors': pending_instructors,
        'total_courses': total_courses,
        'published_courses': published_courses,
        'draft_courses': draft_courses,
        'pending_courses': pending_courses,
        'total_enrollments': total_enrollments,
        'successful_purchases_count': successful_purchases_count,
        'total_verified_revenue_inr': total_verified_revenue_inr,
        'recent_transactions': recent_transactions,
        'recent_course_publications': recent_course_publications,
        'recent_users': recent_users,
        'recent_logs': recent_logs,
        'pending_apps': pending_apps,
        'pending_courses_list': pending_course_list,
    }
    return render(request, 'admin_app/dashboard.html', context)

@login_required
@user_passes_test(is_platform_admin)
def user_management(request):
    role_filter = request.GET.get('role', '')
    search = request.GET.get('q', '').strip()
    
    users = User.objects.all().select_related('learner_profile', 'instructor_profile').order_by('-created_at')
    if role_filter in [User.Role.ADMIN, User.Role.INSTRUCTOR, User.Role.LEARNER]:
        users = users.filter(role=role_filter)
    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    return render(request, 'admin_app/user_list.html', {
        'users': users,
        'role_filter': role_filter,
        'search': search,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_user_profile_detail(request, user_id):
    """
    Allows administrators to view complete learner and instructor profiles,
    check portfolio visibility, inspect completed courses and certificates,
    and moderate inappropriate public content with AuditLog tracking.
    """
    target_user = get_object_or_404(User, id=user_id)
    learner_profile = getattr(target_user, 'learner_profile', None)
    instructor_profile = getattr(target_user, 'instructor_profile', None)

    if request.method == 'POST':
        action = request.POST.get('moderate_action')
        if action == 'set_private' and learner_profile:
            learner_profile.is_portfolio_public = False
            learner_profile.save(update_fields=['is_portfolio_public'])
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.MODERATION_ACTION,
                target_repr=f"User #{target_user.id} ({target_user.username})",
                details=f"Admin set public portfolio visibility to Private for @{target_user.username}"
            )
            messages.success(request, f"Public portfolio for @{target_user.username} has been set to Private.")
        elif action == 'clear_bio':
            target_user.bio = ''
            target_user.save(update_fields=['bio'])
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.MODERATION_ACTION,
                target_repr=f"User #{target_user.id} ({target_user.username})",
                details=f"Admin cleared inappropriate biography for @{target_user.username}"
            )
            messages.success(request, f"Biography for @{target_user.username} has been cleared.")
        return redirect('admin_app:user_profile_detail', user_id=target_user.id)

    completed_enrollments = Enrollment.objects.filter(learner=target_user, completed=True).select_related('course')
    earned_certificates = Certificate.objects.filter(learner=target_user).select_related('course')
    authored_courses = Course.objects.filter(instructor=target_user).order_by('-created_at')

    return render(request, 'admin_app/user_profile_detail.html', {
        'target_user': target_user,
        'learner_profile': learner_profile,
        'instructor_profile': instructor_profile,
        'completed_enrollments': completed_enrollments,
        'earned_certificates': earned_certificates,
        'authored_courses': authored_courses,
    })

@login_required
@user_passes_test(is_platform_admin)
def toggle_user_active(request, user_id):
    if request.method == 'POST':
        target_user = get_object_or_404(User, id=user_id)
        if target_user == request.user:
            messages.error(request, "You cannot deactivate your own administrative account.")
        else:
            target_user.is_active = not target_user.is_active
            target_user.save()
            status_str = "activated" if target_user.is_active else "deactivated"
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.MODERATION_ACTION,
                target_repr=f"User: {target_user.username}",
                details=f"Admin {status_str} account {target_user.username}"
            )
            messages.success(request, f"User {target_user.username} has been {status_str}.")
    return redirect('admin_app:user_list')

@login_required
@user_passes_test(is_platform_admin)
def instructor_applications(request):
    apps = InstructorApplication.objects.select_related('user').order_by('-created_at')
    return render(request, 'admin_app/instructor_applications.html', {'applications': apps})

@login_required
@user_passes_test(is_platform_admin)
def review_instructor_application(request, app_id):
    app = get_object_or_404(InstructorApplication, id=app_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        reviewer_notes = request.POST.get('reviewer_notes', '')
        
        if action == 'approve':
            app.status = InstructorApplication.Status.APPROVED
            app.reviewer_notes = reviewer_notes
            app.reviewed_at = timezone.now()
            app.save()
            
            # Elevate user role to INSTRUCTOR and create instructor profile
            user = app.user
            user.role = User.Role.INSTRUCTOR
            user.save()
            
            profile, _ = InstructorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'headline': f"Instructor of {app.expertise_area}",
                    'bio': app.motivation,
                    'is_verified': True
                }
            )
            profile.is_verified = True
            profile.save()
            
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.INSTRUCTOR_APPROVE,
                target_repr=f"Instructor: {user.username}",
                details=f"Approved application for {user.username}. Notes: {reviewer_notes}"
            )
            messages.success(request, f"Instructor {user.username} successfully approved.")
            
        elif action == 'reject':
            app.status = InstructorApplication.Status.REJECTED
            app.reviewer_notes = reviewer_notes
            app.reviewed_at = timezone.now()
            app.save()
            
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.INSTRUCTOR_REJECT,
                target_repr=f"Instructor App: {app.user.username}",
                details=f"Rejected application for {app.user.username}. Notes: {reviewer_notes}"
            )
            messages.info(request, f"Application for {app.user.username} marked as rejected.")
            
    return redirect('admin_app:instructor_applications')

@login_required
@user_passes_test(is_platform_admin)
def course_approval_list(request):
    courses = Course.objects.select_related('instructor', 'category').order_by('-created_at')
    return render(request, 'admin_app/course_list.html', {'courses': courses})

@login_required
@user_passes_test(is_platform_admin)
def review_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        rejection_reason = request.POST.get('rejection_reason', '').strip()
        
        if action in ['publish', 'approve']:
            course.status = Course.Status.PUBLISHED
            course.rejection_reason = ''
            course.published_at = timezone.now()
            course.save()
            CourseReviewHistory.objects.create(
                course=course,
                reviewer=request.user,
                action=CourseReviewHistory.ReviewAction.PUBLISHED,
                notes=rejection_reason or "Approved and published to marketplace."
            )
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.COURSE_PUBLISH,
                target_repr=f"Course: {course.title}",
                details=f"Course '{course.title}' approved/published by {request.user.username}"
            )
            messages.success(request, f"Course '{course.title}' is now live and published on the marketplace.")
        elif action == 'request_modifications':
            course.status = Course.Status.CHANGES_REQUESTED
            course.rejection_reason = rejection_reason or "Modifications requested by administrator before publishing."
            course.save()
            CourseReviewHistory.objects.create(
                course=course,
                reviewer=request.user,
                action=CourseReviewHistory.ReviewAction.CHANGES_REQUESTED,
                notes=course.rejection_reason
            )
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.COURSE_REJECT,
                target_repr=f"Course: {course.title}",
                details=f"Course '{course.title}' modifications requested by {request.user.username}. Reason: {course.rejection_reason}"
            )
            messages.warning(request, f"Modifications requested for course '{course.title}'.")
        elif action == 'reject':
            course.status = Course.Status.REJECTED
            course.rejection_reason = rejection_reason or "Course content requires modifications before publishing."
            course.save()
            CourseReviewHistory.objects.create(
                course=course,
                reviewer=request.user,
                action=CourseReviewHistory.ReviewAction.REJECTED,
                notes=course.rejection_reason
            )
            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.COURSE_REJECT,
                target_repr=f"Course: {course.title}",
                details=f"Course '{course.title}' rejected by {request.user.username}. Reason: {course.rejection_reason}"
            )
            messages.warning(request, f"Course '{course.title}' marked as rejected with feedback.")
        elif action == 'archive':
            course.status = Course.Status.ARCHIVED
            course.save()
            CourseReviewHistory.objects.create(
                course=course,
                reviewer=request.user,
                action=CourseReviewHistory.ReviewAction.ARCHIVED,
                notes=rejection_reason or "Course archived."
            )
            messages.info(request, f"Course '{course.title}' archived.")
        elif action == 'unpublish':
            course.status = Course.Status.DRAFT
            course.save()
            CourseReviewHistory.objects.create(
                course=course,
                reviewer=request.user,
                action=CourseReviewHistory.ReviewAction.UNPUBLISHED,
                notes=rejection_reason or "Course unpublished to draft."
            )
            messages.info(request, f"Course '{course.title}' status changed to Draft.")
    return redirect('admin_app:course_list')

@login_required
@user_passes_test(is_platform_admin)
def course_history(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    history = course.review_history.select_related('reviewer').order_by('-created_at')
    return render(request, 'admin_app/course_history.html', {'course': course, 'history': history})

@login_required
@user_passes_test(is_platform_admin)
def category_list(request):
    """
    List categories and subcategories with course counts,
    and handle new category creation.
    """
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        icon = request.POST.get('icon_name', 'book').strip()
        desc = request.POST.get('description', '').strip()
        if not name:
            messages.error(request, "Category name cannot be empty.")
            return redirect('admin_app:categories')
            
        if Category.objects.filter(name__iexact=name).exists():
            messages.error(request, f"A category named '{name}' already exists.")
            return redirect('admin_app:categories')

        cat = Category.objects.create(name=name, icon_name=icon, description=desc)
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Category: {cat.name}",
            details=f"Admin created category '{cat.name}' with icon '{icon}'"
        )
        messages.success(request, f"Category '{name}' created successfully.")
        return redirect('admin_app:categories')
        
    categories = Category.objects.all().prefetch_related(
        Prefetch('subcategories', queryset=Subcategory.objects.all().order_by('name'))
    ).order_by('name')

    total_categories = categories.count()
    active_categories = categories.filter(is_active=True).count()
    total_subcategories = Subcategory.objects.count()
    active_subcategories = Subcategory.objects.filter(is_active=True).count()

    return render(request, 'admin_app/categories.html', {
        'categories': categories,
        'total_categories': total_categories,
        'active_categories': active_categories,
        'total_subcategories': total_subcategories,
        'active_subcategories': active_subcategories,
    })


@login_required
@user_passes_test(is_platform_admin)
def category_edit(request, category_id):
    """Edit existing category."""
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        icon = request.POST.get('icon_name', category.icon_name).strip()
        desc = request.POST.get('description', '').strip()
        is_active = (request.POST.get('is_active') in ['on', '1', 'true', True])
        
        if not name:
            messages.error(request, "Category name cannot be empty.")
            return redirect('admin_app:categories')

        if Category.objects.filter(name__iexact=name).exclude(id=category.id).exists():
            messages.error(request, f"Another category named '{name}' already exists.")
            return redirect('admin_app:categories')

        old_name = category.name
        category.name = name
        category.icon_name = icon
        category.description = desc
        category.is_active = is_active
        category.save()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Category: {category.name}",
            details=f"Admin updated category '{old_name}' -> '{name}', active={is_active}"
        )
        messages.success(request, f"Category '{category.name}' updated successfully.")
        return redirect('admin_app:categories')

    return render(request, 'admin_app/category_edit.html', {'category': category})


@login_required
@user_passes_test(is_platform_admin)
def category_toggle_active(request, category_id):
    """Toggle is_active on category."""
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        category.is_active = not category.is_active
        category.save(update_fields=['is_active'])
        status_label = "activated" if category.is_active else "deactivated"
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Category: {category.name}",
            details=f"Admin {status_label} category '{category.name}'"
        )
        messages.success(request, f"Category '{category.name}' {status_label}.")
    return redirect('admin_app:categories')


@login_required
@user_passes_test(is_platform_admin)
def category_delete(request, category_id):
    """
    Safely delete a category.
    Prevents deletion if category contains courses or subcategories.
    """
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        sub_count = category.subcategories.count()
        course_count = category.courses.count()

        if sub_count > 0 or course_count > 0:
            reasons = []
            if sub_count > 0:
                reasons.append(f"{sub_count} subcategor{'ies' if sub_count > 1 else 'y'}")
            if course_count > 0:
                reasons.append(f"{course_count} course{'s' if course_count > 1 else ''}")
            
            error_msg = (
                f"Cannot delete category '{category.name}' because it contains {' and '.join(reasons)}. "
                "Please reassign or delete them first, or deactivate this category instead."
            )
            messages.error(request, error_msg)
            return redirect('admin_app:categories')

        name = category.name
        category.delete()
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Deleted Category: {name}",
            details=f"Admin deleted empty category '{name}'"
        )
        messages.success(request, f"Category '{name}' deleted successfully.")
    return redirect('admin_app:categories')


@login_required
@user_passes_test(is_platform_admin)
def subcategory_create(request):
    """Create a new subcategory linked to a category."""
    if request.method == 'POST':
        cat_id = request.POST.get('category_id')
        name = request.POST.get('name', '').strip()
        desc = request.POST.get('description', '').strip()

        if not cat_id or not name:
            messages.error(request, "Category and Subcategory name are required.")
            return redirect('admin_app:categories')

        category = get_object_or_404(Category, id=cat_id)
        if Subcategory.objects.filter(category=category, name__iexact=name).exists():
            messages.error(request, f"A subcategory named '{name}' already exists under '{category.name}'.")
            return redirect('admin_app:categories')

        sub = Subcategory.objects.create(category=category, name=name, description=desc)
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Subcategory: {sub}",
            details=f"Admin created subcategory '{name}' under '{category.name}'"
        )
        messages.success(request, f"Subcategory '{name}' created under '{category.name}'.")
    return redirect('admin_app:categories')


@login_required
@user_passes_test(is_platform_admin)
def subcategory_edit(request, subcategory_id):
    """Edit existing subcategory."""
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        desc = request.POST.get('description', '').strip()
        is_active = (request.POST.get('is_active') in ['on', '1', 'true', True])
        new_cat_id = request.POST.get('category_id')

        if not name:
            messages.error(request, "Subcategory name cannot be empty.")
            return redirect('admin_app:categories')

        target_category = subcategory.category
        if new_cat_id and str(new_cat_id) != str(subcategory.category_id):
            target_category = get_object_or_404(Category, id=new_cat_id)

        if Subcategory.objects.filter(category=target_category, name__iexact=name).exclude(id=subcategory.id).exists():
            messages.error(request, f"A subcategory named '{name}' already exists under '{target_category.name}'.")
            return redirect('admin_app:categories')

        old_name = subcategory.name
        subcategory.category = target_category
        subcategory.name = name
        subcategory.description = desc
        subcategory.is_active = is_active
        subcategory.save()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Subcategory: {subcategory}",
            details=f"Admin updated subcategory '{old_name}' -> '{name}'"
        )
        messages.success(request, f"Subcategory '{name}' updated successfully.")
        return redirect('admin_app:categories')

    categories = Category.objects.all().order_by('name')
    return render(request, 'admin_app/subcategory_edit.html', {
        'subcategory': subcategory,
        'categories': categories,
    })


@login_required
@user_passes_test(is_platform_admin)
def subcategory_toggle_active(request, subcategory_id):
    """Toggle is_active on subcategory."""
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)
    if request.method == 'POST':
        subcategory.is_active = not subcategory.is_active
        subcategory.save(update_fields=['is_active'])
        status_label = "activated" if subcategory.is_active else "deactivated"
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Subcategory: {subcategory}",
            details=f"Admin {status_label} subcategory '{subcategory.name}'"
        )
        messages.success(request, f"Subcategory '{subcategory.name}' {status_label}.")
    return redirect('admin_app:categories')


@login_required
@user_passes_test(is_platform_admin)
def subcategory_delete(request, subcategory_id):
    """
    Safely delete a subcategory.
    Prevents deletion if subcategory contains courses.
    """
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)
    if request.method == 'POST':
        course_count = subcategory.courses.count()
        if course_count > 0:
            error_msg = (
                f"Cannot delete subcategory '{subcategory.name}' because it is assigned to {course_count} "
                f"course{'s' if course_count > 1 else ''}. Please reassign or remove courses first, "
                "or deactivate this subcategory instead."
            )
            messages.error(request, error_msg)
            return redirect('admin_app:categories')

        name = subcategory.name
        parent_name = subcategory.category.name
        subcategory.delete()
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.SETTINGS_UPDATE,
            target_repr=f"Deleted Subcategory: {name}",
            details=f"Admin deleted empty subcategory '{name}' from '{parent_name}'"
        )
        messages.success(request, f"Subcategory '{name}' deleted successfully.")
    return redirect('admin_app:categories')

@login_required
@user_passes_test(is_platform_admin)
def audit_logs(request):
    logs = AuditLog.objects.select_related('actor').order_by('-timestamp')[:50]
    return render(request, 'admin_app/audit_logs.html', {'logs': logs})

@login_required
@user_passes_test(is_platform_admin)
def platform_settings_view(request):
    settings_obj = PlatformSettings.get_settings()
    if request.method == 'POST':
        settings_obj.site_name = request.POST.get('site_name', settings_obj.site_name)
        settings_obj.site_tagline = request.POST.get('site_tagline', settings_obj.site_tagline)
        settings_obj.contact_email = request.POST.get('contact_email', settings_obj.contact_email)
        settings_obj.allow_instructor_registration = 'allow_instructor_registration' in request.POST
        settings_obj.maintenance_mode = 'maintenance_mode' in request.POST
        settings_obj.save()
        messages.success(request, "Platform settings successfully updated.")
        return redirect('admin_app:settings')
    return render(request, 'admin_app/settings.html', {'settings': settings_obj})


@login_required
@user_passes_test(is_platform_admin)
def platform_reports_view(request):
    """
    Admin Platform-Level Reports:
    - User registration growth, active users, instructor count.
    - Course catalog, popular courses, completion trends.
    - Date-range filtering and paginated detailed enrollment audit log.
    """
    date_from_str = request.GET.get('date_from', '').strip()
    date_to_str = request.GET.get('date_to', '').strip()
    page = int(request.GET.get('page', 1) or 1)

    date_from = None
    date_to = None
    if date_from_str:
        try:
            date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    if date_to_str:
        try:
            date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    reports = LearningAnalyticsService.get_admin_platform_reports(
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=15
    )

    if request.GET.get('format') == 'json' or request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'reports': reports})

    return render(request, 'admin_app/platform_reports.html', {
        'reports': reports,
        'date_from': date_from_str,
        'date_to': date_to_str
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_course_performance_report(request, course_id=None):
    """
    Administrative Course Performance Report view:
    Allows administrators to inspect detailed performance, participation, progress,
    ratings, and assessment metrics for any course on the platform.
    """
    all_courses = Course.objects.all().select_related('instructor', 'category').order_by('title')
    
    selected_course = None
    if course_id:
        selected_course = get_object_or_404(Course, id=course_id)
    elif request.GET.get('course_id'):
        selected_course = get_object_or_404(Course, id=request.GET.get('course_id'))
    elif all_courses.exists():
        selected_course = all_courses.first()

    date_range = request.GET.get('range', 'all')
    if date_range not in ['current_month', '3_months', '6_months', 'all']:
        date_range = 'all'

    report = None
    if selected_course:
        report = PerformanceReportService.get_course_performance_report(selected_course, date_range=date_range)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        if report:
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
        return JsonResponse({'status': 'error', 'message': 'No course found.'}, status=404)

    return render(request, 'admin_app/course_performance_report.html', {
        'all_courses': all_courses,
        'selected_course': selected_course,
        'report': report,
        'date_range': date_range,
    })


@login_required
@user_passes_test(is_platform_admin)
def moderation_list(request):
    """Admin view for inspecting user and content moderation reports."""
    status_filter = request.GET.get('status', ContentModerationReport.Status.PENDING)
    reports = ContentModerationReport.objects.select_related('reported_by', 'reviewed_by').order_by('-created_at')
    if status_filter in ContentModerationReport.Status.values:
        reports = reports.filter(status=status_filter)

    return render(request, 'admin_app/moderation_list.html', {
        'reports': reports[:50],
        'status_filter': status_filter,
    })


@login_required
@user_passes_test(is_platform_admin)
def resolve_moderation_report_view(request, report_id):
    """Resolve, dismiss, or permanently remove reported content."""
    report = get_object_or_404(ContentModerationReport, id=report_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        notes = request.POST.get('resolution_notes', '').strip()
        removed_target = False

        if action == 'REMOVE':
            ct = (report.content_type_name or '').strip().lower()
            target_desc = f"{report.content_type_name} #{report.content_id}"

            from learner_app.models import (
                Discussion, DiscussionReply, CourseReview, StudyGroupMessage,
                PeerReviewSubmission, PeerReviewEvaluation
            )
            if ct in ('discussion', 'post', 'topic', 'question'):
                del_count, _ = Discussion.objects.filter(id=report.content_id).delete()
                removed_target = del_count > 0
            elif ct in ('discussionreply', 'reply', 'comment', 'answer'):
                del_count, _ = DiscussionReply.objects.filter(id=report.content_id).delete()
                removed_target = del_count > 0
            elif ct in ('coursereview', 'review', 'rating'):
                del_count, _ = CourseReview.objects.filter(id=report.content_id).delete()
                removed_target = del_count > 0
            elif ct in ('studygroupmessage', 'message', 'chat'):
                del_count, _ = StudyGroupMessage.objects.filter(id=report.content_id).delete()
                removed_target = del_count > 0
            elif ct in ('peerreviewsubmission', 'peersubmission', 'submission'):
                del_count, _ = PeerReviewSubmission.objects.filter(id=report.content_id).delete()
                removed_target = del_count > 0
            elif ct in ('peerreviewevaluation', 'evaluation', 'peerevaluation'):
                del_count, _ = PeerReviewEvaluation.objects.filter(id=report.content_id).delete()
                removed_target = del_count > 0

            report.status = ContentModerationReport.Status.RESOLVED
            report.reviewed_by = request.user
            report.resolution_notes = notes or f"Content ({target_desc}) was permanently removed for policy violations."
            report.save()

            AuditLog.objects.create(
                actor=request.user,
                action=AuditLog.Action.MODERATION_ACTION,
                target_repr=f"Removed {target_desc}",
                details=f"Report #{report.id} resolved with REMOVE. Content deleted: {removed_target}. Notes: {notes}"
            )
            messages.success(request, f"Report #{report.id} resolved: {target_desc} has been permanently removed.")
            if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
                return JsonResponse({'status': 'success', 'action': 'REMOVE', 'removed': removed_target, 'report_id': report.id})
            return redirect('admin_app:moderation_list')

        elif action == 'RESOLVE':
            report.status = ContentModerationReport.Status.RESOLVED
            messages.success(request, f"Report #{report.id} resolved.")
        elif action == 'DISMISS':
            report.status = ContentModerationReport.Status.DISMISSED
            messages.info(request, f"Report #{report.id} dismissed.")

        report.reviewed_by = request.user
        report.resolution_notes = notes
        report.save()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Report #{report.id} ({report.content_type_name})",
            details=f"Status: {report.status}. Notes: {notes}"
        )
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            return JsonResponse({'status': 'success', 'action': action, 'report_id': report.id})
        return redirect('admin_app:moderation_list')

    return render(request, 'admin_app/moderation_review.html', {'report': report})


@login_required
@user_passes_test(is_platform_admin)
def admin_certificate_list(request):
    """Platform-wide certificate management and verification dashboard."""
    from learner_app.models import Certificate
    certs = Certificate.objects.all().select_related('learner', 'course', 'course__instructor').order_by('-issued_at')

    # Status filter
    status = request.GET.get('status', 'all')
    if status == 'valid':
        certs = certs.filter(is_revoked=False)
    elif status == 'revoked':
        certs = certs.filter(is_revoked=True)

    # Search filter (learner name/username/email, course title, certificate code)
    q = request.GET.get('q', '').strip()
    if q:
        certs = certs.filter(
            Q(certificate_code__icontains=q) |
            Q(learner__username__icontains=q) |
            Q(learner__first_name__icontains=q) |
            Q(learner__last_name__icontains=q) |
            Q(learner__email__icontains=q) |
            Q(course__title__icontains=q)
        )

    # Platform KPIs
    total_certificates = Certificate.objects.count()
    valid_certificates = Certificate.objects.filter(is_revoked=False).count()
    revoked_certificates = Certificate.objects.filter(is_revoked=True).count()
    unique_learners = Certificate.objects.values('learner').distinct().count()

    paginator = Paginator(certs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_app/certificate_list.html', {
        'certificates': page_obj,
        'page_obj': page_obj,
        'total_certificates': total_certificates,
        'valid_certificates': valid_certificates,
        'revoked_certificates': revoked_certificates,
        'unique_learners': unique_learners,
        'status': status,
        'q': q,
    })


@login_required
@user_passes_test(is_platform_admin)
def certificate_revoke_view(request, certificate_code):
    """Admin endpoint to revoke a certificate due to academic dishonesty or policy violations."""
    from learner_app.models import Certificate
    cert = get_object_or_404(Certificate, certificate_code=certificate_code)
    if request.method == 'POST':
        reason = request.POST.get('reason', 'Policy violation or academic dishonesty').strip()
        cert.is_revoked = True
        cert.revocation_reason = reason
        cert.revoked_at = timezone.now()
        cert.save(update_fields=['is_revoked', 'revocation_reason', 'revoked_at'])

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Certificate {cert.certificate_code} revoked",
            details=f"Learner: {cert.learner.username}. Reason: {reason}"
        )
        messages.warning(request, f"Certificate {cert.certificate_code} has been revoked.")
        return redirect('admin_app:certificate_list')

    return render(request, 'admin_app/certificate_revoke.html', {'certificate': cert})


# =========================================================================
# BASIC QUIZ & ASSIGNMENT MANAGEMENT (ADMIN)
# =========================================================================

@login_required
@user_passes_test(is_platform_admin)
def admin_quiz_list(request):
    """View all quizzes across the platform."""
    quizzes = Quiz.objects.all().select_related('course', 'instructor').prefetch_related('questions', 'attempts').order_by('-created_at')
    q = request.GET.get('q', '').strip()
    if q:
        quizzes = quizzes.filter(title__icontains=q) | quizzes.filter(course__title__icontains=q)

    return render(request, 'admin_app/quiz_list.html', {
        'quizzes': quizzes,
        'search_query': q,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_quiz_attempts(request, quiz_id):
    """View attempts and results for a quiz."""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    attempts = quiz.attempts.all().select_related('learner').order_by('-started_at')
    return render(request, 'admin_app/quiz_attempts.html', {
        'quiz': quiz,
        'attempts': attempts,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_quiz_delete(request, quiz_id):
    """Delete inappropriate or invalid quiz content."""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.method == 'POST':
        quiz_title = quiz.title
        course_title = quiz.course.title
        quiz.delete()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Deleted Quiz: {quiz_title}",
            details=f"Admin deleted quiz from course '{course_title}'."
        )
        messages.success(request, f"Quiz '{quiz_title}' was successfully deleted.")
        return redirect('admin_app:admin_quiz_list')

    return render(request, 'admin_app/confirm_delete.html', {
        'item_type': 'Quiz',
        'item_title': quiz.title,
        'cancel_url': 'admin_app:admin_quiz_list'
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_assignment_list(request):
    """View all assignments across courses."""
    assignments = Assignment.objects.all().select_related('course', 'instructor').prefetch_related('submissions').order_by('-created_at')
    q = request.GET.get('q', '').strip()
    if q:
        assignments = assignments.filter(title__icontains=q) | assignments.filter(course__title__icontains=q)

    return render(request, 'admin_app/assignment_list.html', {
        'assignments': assignments,
        'search_query': q,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_assignment_submissions(request, assignment_id):
    """View learner submissions for an assignment."""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    submissions = assignment.submissions.all().select_related('learner').order_by('-submitted_at')
    return render(request, 'admin_app/assignment_submissions.html', {
        'assignment': assignment,
        'submissions': submissions,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_assignment_delete(request, assignment_id):
    """Delete inappropriate assignment content."""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    if request.method == 'POST':
        title = assignment.title
        course_title = assignment.course.title
        assignment.delete()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Deleted Assignment: {title}",
            details=f"Admin deleted assignment from course '{course_title}'."
        )
        messages.success(request, f"Assignment '{title}' was successfully deleted.")
        return redirect('admin_app:admin_assignment_list')

    return render(request, 'admin_app/confirm_delete.html', {
        'item_type': 'Assignment',
        'item_title': assignment.title,
        'cancel_url': 'admin_app:admin_assignment_list'
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_assessment_activity(request):
    """Overview of platform-wide assessment, quiz, and assignment activity."""
    total_quizzes = Quiz.objects.count()
    published_quizzes = Quiz.objects.filter(is_published=True).count()
    total_quiz_attempts = QuizAttempt.objects.count()
    passed_quiz_attempts = QuizAttempt.objects.filter(passed=True).count()
    quiz_pass_rate = round((passed_quiz_attempts / total_quiz_attempts * 100), 1) if total_quiz_attempts > 0 else 0.0

    total_assignments = Assignment.objects.count()
    total_submissions = AssignmentSubmission.objects.count()
    reviewed_submissions = AssignmentSubmission.objects.filter(status=AssignmentSubmission.Status.REVIEWED).count()
    review_rate = round((reviewed_submissions / total_submissions * 100), 1) if total_submissions > 0 else 0.0

    recent_attempts = QuizAttempt.objects.select_related('learner', 'quiz', 'quiz__course').order_by('-started_at')[:10]
    recent_submissions = AssignmentSubmission.objects.select_related('learner', 'assignment', 'assignment__course').order_by('-submitted_at')[:10]

    return render(request, 'admin_app/assessment_activity.html', {
        'total_quizzes': total_quizzes,
        'published_quizzes': published_quizzes,
        'total_quiz_attempts': total_quiz_attempts,
        'quiz_pass_rate': quiz_pass_rate,
        'total_assignments': total_assignments,
        'total_submissions': total_submissions,
        'reviewed_submissions': reviewed_submissions,
        'review_rate': review_rate,
        'recent_attempts': recent_attempts,
        'recent_submissions': recent_submissions,
    })



# =========================================================================
# COURSE PROGRESS TRACKING MANAGEMENT (ADMIN)
# =========================================================================

@login_required
@user_passes_test(is_platform_admin)
def admin_course_progress_list(request):
    """
    Admin course progress tracking management:
    - View all course enrollments and progress records
    - Filter by specific course and completion status (Completed, In Progress, Not Started)
    - Search by learner username, email, or course title
    """
    from learner_app.models import Enrollment

    enrollments = Enrollment.objects.all().select_related(
        'learner', 'course', 'course__instructor', 'last_accessed_lesson'
    ).order_by('-last_accessed_at')

    # Filtering
    course_id = request.GET.get('course_id')
    status_filter = request.GET.get('status', 'ALL')
    q = request.GET.get('q', '').strip()

    if course_id:
        enrollments = enrollments.filter(course_id=course_id)

    if q:
        enrollments = enrollments.filter(
            Q(learner__username__icontains=q) |
            Q(learner__email__icontains=q) |
            Q(course__title__icontains=q)
        )

    if status_filter == 'COMPLETED':
        enrollments = enrollments.filter(Q(completed=True) | Q(progress_percentage__gte=100))
    elif status_filter == 'IN_PROGRESS':
        enrollments = enrollments.filter(progress_percentage__gt=0, progress_percentage__lt=100, completed=False)
    elif status_filter == 'NOT_STARTED':
        enrollments = enrollments.filter(progress_percentage=0, completed=False)

    total_enrollments = Enrollment.objects.count()
    completed_enrollments = Enrollment.objects.filter(Q(completed=True) | Q(progress_percentage__gte=100)).count()
    in_progress_enrollments = Enrollment.objects.filter(progress_percentage__gt=0, progress_percentage__lt=100, completed=False).count()
    not_started_enrollments = Enrollment.objects.filter(progress_percentage=0, completed=False).count()

    avg_completion = round(
        sum(e.progress_percentage for e in Enrollment.objects.all()) / total_enrollments, 1
    ) if total_enrollments > 0 else 0.0

    all_courses = Course.objects.all().order_by('title')

    return render(request, 'admin_app/course_progress_list.html', {
        'enrollments': enrollments,
        'all_courses': all_courses,
        'selected_course_id': int(course_id) if course_id and course_id.isdigit() else None,
        'status_filter': status_filter,
        'search_query': q,
        'total_enrollments': total_enrollments,
        'completed_enrollments': completed_enrollments,
        'in_progress_enrollments': in_progress_enrollments,
        'not_started_enrollments': not_started_enrollments,
        'avg_completion': avg_completion,
    })


# =========================================================================
# STUDY PLANNER & DAILY LEARNING GOALS MANAGEMENT (ADMIN)
# =========================================================================

@login_required
@user_passes_test(is_platform_admin)
def admin_study_planner_activity(request):
    """
    Admin study planner and daily learning goals management:
    - Platform-wide KPIs: total tasks, completed tasks, goals set, study sessions logged, total study hours
    - Search & filter tasks by learner, status, and priority
    - View recent study sessions and daily goals
    """
    from learner_app.models import StudyTask, DailyStudyGoal, StudySession

    tasks_qs = StudyTask.objects.select_related('learner', 'course', 'lesson').all()
    sessions_qs = StudySession.objects.select_related('learner', 'course', 'task').all()
    goals_qs = DailyStudyGoal.objects.select_related('learner').all()

    # Search & filters
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'ALL')
    priority_filter = request.GET.get('priority', 'ALL')

    if q:
        tasks_qs = tasks_qs.filter(
            Q(learner__username__icontains=q) |
            Q(learner__email__icontains=q) |
            Q(title__icontains=q) |
            Q(course__title__icontains=q)
        )

    if status_filter == 'COMPLETED':
        tasks_qs = tasks_qs.filter(is_completed=True)
    elif status_filter == 'PENDING':
        tasks_qs = tasks_qs.filter(is_completed=False)

    if priority_filter in ('LOW', 'MEDIUM', 'HIGH'):
        tasks_qs = tasks_qs.filter(priority=priority_filter)

    total_tasks = StudyTask.objects.count()
    completed_tasks = StudyTask.objects.filter(is_completed=True).count()
    task_completion_rate = round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0.0

    total_goals = DailyStudyGoal.objects.count()
    today = timezone.localdate()
    today_goals = DailyStudyGoal.objects.filter(date=today).count()

    total_sessions = StudySession.objects.count()
    all_sessions = StudySession.objects.all()
    total_study_minutes = sum(s.duration_minutes for s in all_sessions)
    total_study_hours = round(total_study_minutes / 60.0, 1)

    recent_tasks = tasks_qs.order_by('-created_at')[:30]
    recent_sessions = sessions_qs.order_by('-started_at')[:20]
    recent_goals = goals_qs.order_by('-date')[:20]

    return render(request, 'admin_app/study_activity.html', {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'task_completion_rate': task_completion_rate,
        'total_goals': total_goals,
        'today_goals': today_goals,
        'total_sessions': total_sessions,
        'total_study_hours': total_study_hours,
        'recent_tasks': recent_tasks,
        'recent_sessions': recent_sessions,
        'recent_goals': recent_goals,
        'search_query': q,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_flashcard_list(request):
    """
    Platform administrator view for all instructor and learner flashcards.
    Allows monitoring revision activity and deleting inappropriate content.
    """
    flashcards_qs = Flashcard.objects.select_related('course', 'module', 'lesson', 'created_by').prefetch_related('reviews')

    courses = Course.objects.all().order_by('title')
    q = request.GET.get('q', '').strip()
    if q:
        flashcards_qs = flashcards_qs.filter(
            Q(front__icontains=q) |
            Q(back__icontains=q) |
            Q(topic__icontains=q) |
            Q(created_by__username__icontains=q) |
            Q(created_by__first_name__icontains=q) |
            Q(created_by__last_name__icontains=q)
        )

    course_filter = request.GET.get('course', '').strip()
    if course_filter:
        flashcards_qs = flashcards_qs.filter(course_id=course_filter)

    type_filter = request.GET.get('type', '').strip()
    if type_filter == 'instructor':
        flashcards_qs = flashcards_qs.filter(course__isnull=False)
    elif type_filter == 'personal':
        flashcards_qs = flashcards_qs.filter(course__isnull=True)

    today = timezone.now().date()
    total_flashcards = Flashcard.objects.count()
    instructor_card_count = Flashcard.objects.filter(course__isnull=False).count()
    personal_card_count = Flashcard.objects.filter(course__isnull=True).count()
    total_reviews = FlashcardReview.objects.count()
    today_reviews = FlashcardReview.objects.filter(reviewed_at__date=today).count()

    return render(request, 'admin_app/flashcard_list.html', {
        'flashcards': flashcards_qs.order_by('-created_at')[:100],
        'courses': courses,
        'search_query': q,
        'selected_course': course_filter,
        'selected_type': type_filter,
        'total_flashcards': total_flashcards,
        'instructor_card_count': instructor_card_count,
        'personal_card_count': personal_card_count,
        'total_reviews': total_reviews,
        'today_reviews': today_reviews,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_flashcard_delete(request, card_id):
    """
    Allows administrators to permanently remove inappropriate flashcards.
    """
    card = get_object_or_404(Flashcard, id=card_id)
    prompt_snippet = card.front[:30]
    owner_name = card.created_by.username if card.created_by else 'Unknown'

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"Flashcard #{card.id}",
        details=f"Admin deleted flashcard '{prompt_snippet}...' by @{owner_name}"
    )

    card.delete()
    messages.success(request, f"Flashcard '{prompt_snippet}...' was deleted successfully.")
    return redirect('admin_app:flashcard_list')


# -----------------------------------------------------------------------------
# Course Discussion and Q&A Moderation (Admin Portal)
# -----------------------------------------------------------------------------

@login_required
@user_passes_test(is_platform_admin)
def admin_discussion_list(request):
    """
    Platform-wide moderation and oversight of Course Discussions and Q&A.
    """
    discussions = Discussion.objects.all().select_related('course', 'author', 'lesson').prefetch_related('replies__author')

    # Search filter
    q = request.GET.get('q', '').strip()
    if q:
        discussions = discussions.filter(
            Q(title__icontains=q) |
            Q(content__icontains=q) |
            Q(author__username__icontains=q) |
            Q(author__first_name__icontains=q) |
            Q(author__last_name__icontains=q) |
            Q(course__title__icontains=q)
        )

    # Course filter
    course_filter = request.GET.get('course')
    selected_course = None
    if course_filter:
        try:
            cid = int(course_filter)
            selected_course = Course.objects.filter(id=cid).first()
            if selected_course:
                discussions = discussions.filter(course=selected_course)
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

    discussions = discussions.order_by('-created_at')

    # Platform statistics
    total_discussions = Discussion.objects.count()
    total_replies = DiscussionReply.objects.count()
    unanswered_discussions = Discussion.objects.annotate(r_count=Count('replies')).filter(r_count=0).count()
    solved_discussions = Discussion.objects.filter(is_solved=True).count()

    paginator = Paginator(discussions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    params = request.GET.copy()
    if 'page' in params:
        del params['page']
    query_string = params.urlencode()

    courses = Course.objects.all().order_by('title')

    return render(request, 'admin_app/discussion_list.html', {
        'page_obj': page_obj,
        'discussions': page_obj,
        'courses': courses,
        'selected_course': selected_course,
        'total_discussions': total_discussions,
        'total_replies': total_replies,
        'unanswered_discussions': unanswered_discussions,
        'solved_discussions': solved_discussions,
        'status_filter': status_filter,
        'q': q,
        'query_string': query_string,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_discussion_delete(request, discussion_id):
    """
    Allows administrators to permanently remove inappropriate discussion questions with AuditLog.
    """
    discussion = get_object_or_404(Discussion, id=discussion_id)
    title_snippet = discussion.title[:40]
    author_name = discussion.author.username if discussion.author else 'Unknown'

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"Discussion #{discussion.id}",
        details=f"Admin deleted discussion question '{title_snippet}' by @{author_name} in course '{discussion.course.title}'"
    )

    discussion.delete()
    messages.success(request, f"Discussion '{title_snippet}' was deleted successfully.")
    return redirect('admin_app:discussion_list')


@login_required
@user_passes_test(is_platform_admin)
def admin_discussion_reply_delete(request, reply_id):
    """
    Allows administrators to permanently remove inappropriate discussion replies with AuditLog.
    """
    reply = get_object_or_404(DiscussionReply, id=reply_id)
    discussion = reply.discussion
    author_name = reply.author.username if reply.author else 'Unknown'

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"DiscussionReply #{reply.id}",
        details=f"Admin deleted reply #{reply.id} by @{author_name} in Discussion #{discussion.id}"
    )

    reply.delete()
    messages.success(request, "Discussion reply was deleted successfully.")
    return redirect('admin_app:discussion_list')


# -------------------------------------------------------------
# Phase 31: Learner Coins & Daily Streaks Governance
# -------------------------------------------------------------

@login_required
@user_passes_test(is_platform_admin)
def admin_coins_and_streaks(request):
    """
    Staff / Admin dashboard for learner coins, streak monitoring,
    milestone awards, and ledger audit inspection.
    """
    from django.db.models import Sum
    from learner_app.models import LearnerProfile, LearningStreak, CoinTransaction, StreakMilestoneAward
    from learner_app.services.reward_service import STREAK_MILESTONES

    q = request.GET.get('q', '').strip()
    selected_learner_id = request.GET.get('learner_id')

    learners_qs = User.objects.filter(role=User.Role.LEARNER).select_related('learner_profile', 'streak')
    if q:
        learners_qs = learners_qs.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )

    learners_qs = learners_qs.order_by('-learner_profile__coin_balance', '-streak__current_streak_days', 'username')

    # Aggregated platform stats
    total_coins_distributed = (
        CoinTransaction.objects.filter(amount__gt=0)
        .aggregate(total=Sum('amount'))['total'] or 0
    )
    current_circulating_coins = (
        LearnerProfile.objects.aggregate(total=Sum('coin_balance'))['total'] or 0
    )
    active_streaks_count = LearningStreak.objects.filter(current_streak_days__gt=0).count()
    milestones_awarded_count = StreakMilestoneAward.objects.count()

    paginator = Paginator(learners_qs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Transactions query
    transactions_qs = CoinTransaction.objects.select_related('learner').order_by('-created_at')
    selected_learner = None
    if selected_learner_id and selected_learner_id.isdigit():
        selected_learner = User.objects.filter(id=int(selected_learner_id)).first()
        if selected_learner:
            transactions_qs = transactions_qs.filter(learner=selected_learner)

    recent_transactions = transactions_qs[:40]

    context = {
        'view': 'admin_app:admin_coins_and_streaks',
        'q': q,
        'page_obj': page_obj,
        'selected_learner': selected_learner,
        'recent_transactions': recent_transactions,
        'total_coins_distributed': total_coins_distributed,
        'current_circulating_coins': current_circulating_coins,
        'active_streaks_count': active_streaks_count,
        'milestones_awarded_count': milestones_awarded_count,
        'streak_milestones_config': STREAK_MILESTONES,
    }
    return render(request, 'admin_app/coins_and_streaks.html', context)


@login_required
@user_passes_test(is_platform_admin)
def admin_adjust_coins(request, learner_id):
    """
    Allows platform administrators to make auditable coin adjustments (add/deduct).
    """
    if request.method != 'POST':
        return redirect('admin_app:admin_coins_and_streaks')

    learner = get_object_or_404(User, id=learner_id, role=User.Role.LEARNER)
    from learner_app.services.reward_service import RewardService

    try:
        amount = int(request.POST.get('amount', 0))
    except (ValueError, TypeError):
        messages.error(request, "Invalid coin adjustment amount.")
        return redirect('admin_app:admin_coins_and_streaks')

    description = request.POST.get('description', '').strip()
    if not description:
        messages.error(request, "A reason/description is required for coin adjustments.")
        return redirect('admin_app:admin_coins_and_streaks')

    try:
        tx = RewardService.adjust_coins(
            learner=learner,
            amount=amount,
            description=description,
            actor=request.user
        )
        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Learner @{learner.username}",
            details=f"Admin adjusted coins by {amount:+d} (Reason: {description}). New balance: {tx.balance_after}"
        )
        messages.success(
            request,
            f"Successfully adjusted {amount:+d} coins for @{learner.username}. New balance: {tx.balance_after} coins."
        )
    except ValueError as e:
        messages.error(request, str(e))
    except Exception as e:
        messages.error(request, f"Error adjusting coins: {str(e)}")

    return redirect('admin_app:admin_coins_and_streaks')


# -------------------------------------------------------------
# Phase 32: Learner Achievements & Badges Administration
# -------------------------------------------------------------

@login_required
@user_passes_test(is_platform_admin)
def admin_achievement_list(request):
    """
    Displays all achievement definitions with filtering by category and status.
    Allows staff/admins to create, edit, toggle, and view earners.
    """
    from learner_app.models import Achievement, LearnerAchievement
    from learner_app.services.achievement_engine import AchievementService

    AchievementService.ensure_default_achievements()

    category_filter = request.GET.get('category', '').strip()
    status_filter = request.GET.get('status', '').strip()
    q = request.GET.get('q', '').strip()

    qs = Achievement.objects.annotate(earners_count=Count('award_records'))

    if category_filter:
        qs = qs.filter(category=category_filter)
    if status_filter == 'active':
        qs = qs.filter(is_active=True)
    elif status_filter == 'inactive':
        qs = qs.filter(is_active=False)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(code__icontains=q) | Q(description__icontains=q))

    achievements = qs.order_by('category', 'order', 'target_value')

    total_achievements = Achievement.objects.count()
    active_achievements = Achievement.objects.filter(is_active=True).count()
    total_awards_granted = LearnerAchievement.objects.count()

    context = {
        'view': 'admin_app:admin_achievement_list',
        'achievements': achievements,
        'category_filter': category_filter,
        'status_filter': status_filter,
        'q': q,
        'categories': Achievement.Category.choices,
        'total_achievements': total_achievements,
        'active_achievements': active_achievements,
        'total_awards_granted': total_awards_granted,
    }
    return render(request, 'admin_app/achievement_list.html', context)


@login_required
@user_passes_test(is_platform_admin)
def admin_achievement_create(request):
    """Allows administrators to define a new achievement badge."""
    from learner_app.models import Achievement

    if request.method == 'POST':
        code = request.POST.get('code', '').strip().upper()
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        category = request.POST.get('category', Achievement.Category.LEARNING)
        badge_icon = request.POST.get('badge_icon', 'fa-award').strip()
        badge_color = request.POST.get('badge_color', '#3b82f6').strip()
        unlock_requirement = request.POST.get('unlock_requirement', '').strip()
        target_metric = request.POST.get('target_metric', '').strip()
        
        try:
            target_value = max(1, int(request.POST.get('target_value', 1)))
            coin_reward = max(0, int(request.POST.get('coin_reward', 0)))
            points_reward = max(0, int(request.POST.get('points_reward', 50)))
            order = int(request.POST.get('order', 0))
        except (ValueError, TypeError):
            messages.error(request, "Invalid numeric values provided.")
            return redirect('admin_app:admin_achievement_create')

        is_active = request.POST.get('is_active') in ('on', 'true', '1')

        if not code or not title:
            messages.error(request, "Achievement code and title are required.")
            return redirect('admin_app:admin_achievement_create')

        if Achievement.objects.filter(code=code).exists():
            messages.error(request, f"An achievement with code '{code}' already exists.")
            return redirect('admin_app:admin_achievement_create')

        ach = Achievement.objects.create(
            code=code,
            title=title,
            description=description,
            category=category,
            badge_icon=badge_icon,
            badge_color=badge_color,
            unlock_requirement=unlock_requirement,
            target_metric=target_metric,
            target_value=target_value,
            coin_reward=coin_reward,
            points_reward=points_reward,
            is_active=is_active,
            order=order,
        )

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Achievement #{ach.id} ({ach.code})",
            details=f"Admin created achievement '{ach.title}' with target {ach.target_metric}={ach.target_value}"
        )
        messages.success(request, f"Achievement '{ach.title}' created successfully.")
        return redirect('admin_app:admin_achievement_list')

    return render(request, 'admin_app/achievement_form.html', {
        'view': 'admin_app:admin_achievement_list',
        'is_edit': False,
        'categories': Achievement.Category.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_achievement_edit(request, achievement_id):
    """Allows administrators to edit an existing achievement definition."""
    from learner_app.models import Achievement

    ach = get_object_or_404(Achievement, id=achievement_id)

    if request.method == 'POST':
        ach.title = request.POST.get('title', '').strip() or ach.title
        ach.description = request.POST.get('description', '').strip()
        ach.category = request.POST.get('category', ach.category)
        ach.badge_icon = request.POST.get('badge_icon', ach.badge_icon).strip()
        ach.badge_color = request.POST.get('badge_color', ach.badge_color).strip()
        ach.unlock_requirement = request.POST.get('unlock_requirement', '').strip()
        ach.target_metric = request.POST.get('target_metric', ach.target_metric).strip()

        try:
            ach.target_value = max(1, int(request.POST.get('target_value', ach.target_value)))
            ach.coin_reward = max(0, int(request.POST.get('coin_reward', ach.coin_reward)))
            ach.points_reward = max(0, int(request.POST.get('points_reward', ach.points_reward)))
            ach.order = int(request.POST.get('order', ach.order))
        except (ValueError, TypeError):
            messages.error(request, "Invalid numeric values provided.")
            return redirect('admin_app:admin_achievement_edit', achievement_id=ach.id)

        ach.is_active = request.POST.get('is_active') in ('on', 'true', '1')
        ach.save()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Achievement #{ach.id} ({ach.code})",
            details=f"Admin updated achievement '{ach.title}'"
        )
        messages.success(request, f"Achievement '{ach.title}' updated successfully.")
        return redirect('admin_app:admin_achievement_list')

    return render(request, 'admin_app/achievement_form.html', {
        'view': 'admin_app:admin_achievement_list',
        'is_edit': True,
        'achievement': ach,
        'categories': Achievement.Category.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_achievement_toggle(request, achievement_id):
    """Quick toggle for achievement active status."""
    from learner_app.models import Achievement

    if request.method != 'POST':
        return redirect('admin_app:admin_achievement_list')

    ach = get_object_or_404(Achievement, id=achievement_id)
    ach.is_active = not ach.is_active
    ach.save(update_fields=['is_active'])

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"Achievement #{ach.id} ({ach.code})",
        details=f"Admin set active status to {ach.is_active}"
    )
    status_label = "enabled" if ach.is_active else "disabled"
    messages.success(request, f"Achievement '{ach.title}' is now {status_label}.")
    return redirect('admin_app:admin_achievement_list')


@login_required
@user_passes_test(is_platform_admin)
def admin_achievement_earners(request, achievement_id):
    """View learners who have earned a specific achievement along with award dates."""
    from learner_app.models import Achievement, LearnerAchievement

    ach = get_object_or_404(Achievement, id=achievement_id)
    earners_qs = LearnerAchievement.objects.filter(achievement=ach).select_related('learner', 'learner__learner_profile').order_by('-unlocked_at')

    paginator = Paginator(earners_qs, 30)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_app/achievement_earners.html', {
        'view': 'admin_app:admin_achievement_list',
        'achievement': ach,
        'page_obj': page_obj,
        'total_earners': earners_qs.count(),
    })


# -------------------------------------------------------------
# Phase 33: Admin Perks Governance Views
# -------------------------------------------------------------

@login_required
@user_passes_test(is_platform_admin)
def admin_perk_list(request):
    """
    Displays all virtual perks with category and status filters.
    Includes KPI metrics on circulating perks, total purchases, and earners.
    """
    from learner_app.models import Perk, LearnerPerk
    from learner_app.services.perk_service import PerkService

    PerkService.ensure_default_perks()

    qs = Perk.objects.all()

    category = request.GET.get('category', '').strip()
    status = request.GET.get('status', '').strip()
    q = request.GET.get('q', '').strip()

    if category:
        qs = qs.filter(category=category)
    if status == 'active':
        qs = qs.filter(is_active=True)
    elif status == 'disabled':
        qs = qs.filter(is_active=False)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(description__icontains=q))

    # Compute purchases/earners count
    perks_list = []
    for p in qs:
        earners_count = LearnerPerk.objects.filter(perk=p).count()
        total_purchased = LearnerPerk.objects.filter(perk=p).aggregate(s=Sum('purchase_count'))['s'] or 0
        perks_list.append({
            'perk': p,
            'earners_count': earners_count,
            'total_purchased': total_purchased,
        })

    total_perks = Perk.objects.count()
    active_perks = Perk.objects.filter(is_active=True).count()
    total_redemptions = LearnerPerk.objects.aggregate(s=Sum('purchase_count'))['s'] or 0

    return render(request, 'admin_app/perk_list.html', {
        'view': 'admin_app:admin_perk_list',
        'perks_list': perks_list,
        'categories': Perk.Category.choices,
        'total_perks': total_perks,
        'active_perks': active_perks,
        'total_redemptions': total_redemptions,
        'selected_category': category,
        'selected_status': status,
        'search_query': q,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_perk_create(request):
    """Allows administrators to define a new perk."""
    from learner_app.models import Perk

    if request.method == 'POST':
        code = request.POST.get('code', '').strip().upper()
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        category = request.POST.get('category', Perk.Category.PROFILE)
        perk_type = request.POST.get('perk_type', Perk.PerkType.PERMANENT)
        customization_slot = request.POST.get('customization_slot', Perk.CustomizationSlot.NONE)
        icon_class = request.POST.get('icon_class', 'fa-gift').strip()
        preview_css = request.POST.get('preview_css', '').strip()
        accent_color = request.POST.get('accent_color', '#5b4bf5').strip()

        try:
            coin_price = max(1, int(request.POST.get('coin_price', 50)))
            order = int(request.POST.get('order', 0))
        except (ValueError, TypeError):
            messages.error(request, "Invalid numeric value for price or order.")
            return redirect('admin_app:admin_perk_create')

        is_active = request.POST.get('is_active') in ('on', 'true', '1')

        if not code or not name:
            messages.error(request, "Perk code and name are required.")
            return redirect('admin_app:admin_perk_create')

        if Perk.objects.filter(code=code).exists():
            messages.error(request, f"A perk with code '{code}' already exists.")
            return redirect('admin_app:admin_perk_create')

        image_file = request.FILES.get('image')

        perk = Perk.objects.create(
            code=code,
            name=name,
            description=description,
            category=category,
            perk_type=perk_type,
            customization_slot=customization_slot,
            coin_price=coin_price,
            icon_class=icon_class,
            preview_css=preview_css,
            accent_color=accent_color,
            order=order,
            is_active=is_active,
            image=image_file if image_file else None,
        )

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Perk #{perk.id} ({perk.code})",
            details=f"Admin created perk '{perk.name}' with price {perk.coin_price} coins"
        )
        messages.success(request, f"Perk '{perk.name}' created successfully.")
        return redirect('admin_app:admin_perk_list')

    return render(request, 'admin_app/perk_form.html', {
        'view': 'admin_app:admin_perk_list',
        'is_edit': False,
        'categories': Perk.Category.choices,
        'perk_types': Perk.PerkType.choices,
        'slots': Perk.CustomizationSlot.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_perk_edit(request, perk_id):
    """Allows administrators to edit an existing perk definition."""
    from learner_app.models import Perk

    perk = get_object_or_404(Perk, id=perk_id)

    if request.method == 'POST':
        perk.name = request.POST.get('name', '').strip() or perk.name
        perk.description = request.POST.get('description', '').strip()
        perk.category = request.POST.get('category', perk.category)
        perk.perk_type = request.POST.get('perk_type', perk.perk_type)
        perk.customization_slot = request.POST.get('customization_slot', perk.customization_slot)
        perk.icon_class = request.POST.get('icon_class', perk.icon_class).strip()
        perk.preview_css = request.POST.get('preview_css', perk.preview_css).strip()
        perk.accent_color = request.POST.get('accent_color', perk.accent_color).strip()

        try:
            perk.coin_price = max(1, int(request.POST.get('coin_price', perk.coin_price)))
            perk.order = int(request.POST.get('order', perk.order))
        except (ValueError, TypeError):
            messages.error(request, "Invalid numeric value for price or order.")
            return redirect('admin_app:admin_perk_edit', perk_id=perk.id)

        perk.is_active = request.POST.get('is_active') in ('on', 'true', '1')

        if request.FILES.get('image'):
            perk.image = request.FILES.get('image')

        perk.save()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Perk #{perk.id} ({perk.code})",
            details=f"Admin updated perk '{perk.name}'"
        )
        messages.success(request, f"Perk '{perk.name}' updated successfully.")
        return redirect('admin_app:admin_perk_list')

    return render(request, 'admin_app/perk_form.html', {
        'view': 'admin_app:admin_perk_list',
        'is_edit': True,
        'perk': perk,
        'categories': Perk.Category.choices,
        'perk_types': Perk.PerkType.choices,
        'slots': Perk.CustomizationSlot.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_perk_toggle(request, perk_id):
    """Quick toggle to enable or disable new purchases for a perk."""
    from learner_app.models import Perk

    if request.method != 'POST':
        return redirect('admin_app:admin_perk_list')

    perk = get_object_or_404(Perk, id=perk_id)
    perk.is_active = not perk.is_active
    perk.save(update_fields=['is_active'])

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"Perk #{perk.id} ({perk.code})",
        details=f"Admin toggled perk active status to {perk.is_active}"
    )
    status_label = "enabled for purchases" if perk.is_active else "disabled for new purchases"
    messages.success(request, f"Perk '{perk.name}' is now {status_label}.")
    return redirect('admin_app:admin_perk_list')


@login_required
@user_passes_test(is_platform_admin)
def admin_perk_earners(request, perk_id):
    """View learners who own a specific perk, purchase counts, and activation status."""
    from learner_app.models import Perk, LearnerPerk

    perk = get_object_or_404(Perk, id=perk_id)
    earners_qs = LearnerPerk.objects.filter(perk=perk).select_related('learner', 'learner__learner_profile').order_by('-unlocked_at')

    paginator = Paginator(earners_qs, 30)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_app/perk_earners.html', {
        'view': 'admin_app:admin_perk_list',
        'perk': perk,
        'page_obj': page_obj,
        'total_earners': earners_qs.count(),
    })


# ============================================================================
# Phase 34: Learner Daily & Weekly Learning Challenges Administration
# ============================================================================

@login_required
@user_passes_test(is_platform_admin)
def admin_challenge_list(request):
    """
    Overview list of all learning challenges, configuration parameters,
    active statuses, and learner completion metrics.
    """
    from learner_app.models import LearningChallenge, LearnerChallengeProgress
    from learner_app.services.challenge_service import ChallengeService

    # Ensure baseline challenges exist
    ChallengeService.ensure_default_challenges()

    frequency_filter = request.GET.get('frequency', '').strip()
    status_filter = request.GET.get('status', '').strip()
    search = request.GET.get('q', '').strip()

    qs = LearningChallenge.objects.annotate(
        total_assignments=Count('learner_progresses'),
        total_completions=Count('learner_progresses', filter=Q(learner_progresses__status=LearnerChallengeProgress.Status.COMPLETED)),
        total_rewards_given=Sum('learner_progresses__coins_awarded', filter=Q(learner_progresses__is_rewarded=True))
    ).order_by('frequency', 'order', 'title')

    if frequency_filter in [LearningChallenge.Frequency.DAILY, LearningChallenge.Frequency.WEEKLY]:
        qs = qs.filter(frequency=frequency_filter)

    if status_filter == 'active':
        qs = qs.filter(is_active=True)
    elif status_filter == 'inactive':
        qs = qs.filter(is_active=False)

    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search) | Q(code__icontains=search))

    total_challenges = LearningChallenge.objects.count()
    active_challenges = LearningChallenge.objects.filter(is_active=True).count()
    total_completions_all = LearnerChallengeProgress.objects.filter(status=LearnerChallengeProgress.Status.COMPLETED).count()
    total_coins_distributed = LearnerChallengeProgress.objects.filter(is_rewarded=True).aggregate(s=Sum('coins_awarded'))['s'] or 0

    return render(request, 'admin_app/challenge_list.html', {
        'view': 'admin_app:admin_challenge_list',
        'challenges': qs,
        'frequency_filter': frequency_filter,
        'status_filter': status_filter,
        'search': search,
        'total_challenges': total_challenges,
        'active_challenges': active_challenges,
        'total_completions_all': total_completions_all,
        'total_coins_distributed': total_coins_distributed,
        'frequencies': LearningChallenge.Frequency.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_challenge_create(request):
    """Create a new custom daily or weekly learning challenge definition."""
    from learner_app.models import LearningChallenge

    if request.method == 'POST':
        code = request.POST.get('code', '').strip().upper().replace(' ', '_')
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        frequency = request.POST.get('frequency', LearningChallenge.Frequency.DAILY)
        target_metric = request.POST.get('target_metric', LearningChallenge.TargetMetric.LESSONS_COMPLETED)
        icon_class = request.POST.get('icon_class', 'fa-trophy').strip()
        accent_color = request.POST.get('accent_color', '#3b82f6').strip()

        if not code or not title:
            messages.error(request, "Code and Title are required.")
            return redirect('admin_app:admin_challenge_create')

        if LearningChallenge.objects.filter(code=code).exists():
            messages.error(request, f"A challenge with code '{code}' already exists.")
            return redirect('admin_app:admin_challenge_create')

        try:
            target_value = max(1, int(request.POST.get('target_value', 1)))
            coin_reward = max(1, int(request.POST.get('coin_reward', 5)))
            order = int(request.POST.get('order', 10))
        except (ValueError, TypeError):
            messages.error(request, "Target value and Coin reward must be valid positive integers.")
            return redirect('admin_app:admin_challenge_create')

        is_active = request.POST.get('is_active') in ('on', 'true', '1')

        ch = LearningChallenge.objects.create(
            code=code,
            title=title,
            description=description,
            frequency=frequency,
            target_metric=target_metric,
            target_value=target_value,
            coin_reward=coin_reward,
            icon_class=icon_class,
            accent_color=accent_color,
            is_active=is_active,
            order=order,
        )

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Challenge #{ch.id} ({ch.code})",
            details=f"Admin created learning challenge '{ch.title}' ({ch.frequency})"
        )
        messages.success(request, f"Challenge '{ch.title}' created successfully.")
        return redirect('admin_app:admin_challenge_list')

    return render(request, 'admin_app/challenge_form.html', {
        'view': 'admin_app:admin_challenge_list',
        'is_edit': False,
        'frequencies': LearningChallenge.Frequency.choices,
        'metrics': LearningChallenge.TargetMetric.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_challenge_edit(request, challenge_id):
    """Edit an existing learning challenge definition."""
    from learner_app.models import LearningChallenge

    ch = get_object_or_404(LearningChallenge, id=challenge_id)

    if request.method == 'POST':
        ch.title = request.POST.get('title', '').strip() or ch.title
        ch.description = request.POST.get('description', '').strip()
        ch.frequency = request.POST.get('frequency', ch.frequency)
        ch.target_metric = request.POST.get('target_metric', ch.target_metric)
        ch.icon_class = request.POST.get('icon_class', ch.icon_class).strip()
        ch.accent_color = request.POST.get('accent_color', ch.accent_color).strip()

        try:
            ch.target_value = max(1, int(request.POST.get('target_value', ch.target_value)))
            ch.coin_reward = max(1, int(request.POST.get('coin_reward', ch.coin_reward)))
            ch.order = int(request.POST.get('order', ch.order))
        except (ValueError, TypeError):
            messages.error(request, "Invalid numeric values provided.")
            return redirect('admin_app:admin_challenge_edit', challenge_id=ch.id)

        ch.is_active = request.POST.get('is_active') in ('on', 'true', '1')
        ch.save()

        AuditLog.objects.create(
            actor=request.user,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Challenge #{ch.id} ({ch.code})",
            details=f"Admin updated learning challenge '{ch.title}'"
        )
        messages.success(request, f"Challenge '{ch.title}' updated successfully.")
        return redirect('admin_app:admin_challenge_list')

    return render(request, 'admin_app/challenge_form.html', {
        'view': 'admin_app:admin_challenge_list',
        'is_edit': True,
        'challenge': ch,
        'frequencies': LearningChallenge.Frequency.choices,
        'metrics': LearningChallenge.TargetMetric.choices,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_challenge_toggle(request, challenge_id):
    """Quick toggle to activate or deactivate a learning challenge."""
    from learner_app.models import LearningChallenge

    if request.method != 'POST':
        return redirect('admin_app:admin_challenge_list')

    ch = get_object_or_404(LearningChallenge, id=challenge_id)
    ch.is_active = not ch.is_active
    ch.save(update_fields=['is_active'])

    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"Challenge #{ch.id} ({ch.code})",
        details=f"Admin set challenge active status to {ch.is_active}"
    )
    status_label = "enabled" if ch.is_active else "disabled"
    messages.success(request, f"Challenge '{ch.title}' is now {status_label}.")
    return redirect('admin_app:admin_challenge_list')


@login_required
@user_passes_test(is_platform_admin)
def admin_challenge_earners(request, challenge_id):
    """View learner completion records and coin rewards for a specific challenge."""
    from learner_app.models import LearningChallenge, LearnerChallengeProgress

    ch = get_object_or_404(LearningChallenge, id=challenge_id)
    progress_qs = LearnerChallengeProgress.objects.filter(challenge=ch).select_related('learner', 'learner__learner_profile').order_by('-completed_at', '-created_at')

    paginator = Paginator(progress_qs, 30)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_app/challenge_earners.html', {
        'view': 'admin_app:admin_challenge_list',
        'challenge': ch,
        'page_obj': page_obj,
        'total_completions': progress_qs.filter(status=LearnerChallengeProgress.Status.COMPLETED).count(),
        'total_assigned': progress_qs.count(),
        'total_coins_awarded': progress_qs.filter(is_rewarded=True).aggregate(s=Sum('coins_awarded'))['s'] or 0,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_payment_list(request):
    """
    Platform-wide payment transaction management view.
    Displays verified Razorpay transactions, order IDs, payment IDs, amounts,
    statuses, and associated course/learner details.
    """
    status_filter = request.GET.get('status', '').strip()
    search = request.GET.get('q', '').strip()
    course_id = request.GET.get('course_id', '').strip()

    payments = Payment.objects.select_related('learner', 'course').order_by('-created_at')

    if status_filter and status_filter in Payment.Status.values:
        payments = payments.filter(status=status_filter)

    if course_id and course_id.isdigit():
        payments = payments.filter(course_id=int(course_id))

    if search:
        payments = payments.filter(
            Q(razorpay_order_id__icontains=search) |
            Q(razorpay_payment_id__icontains=search) |
            Q(learner__username__icontains=search) |
            Q(learner__email__icontains=search) |
            Q(course__title__icontains=search)
        )

    all_courses = Course.objects.all().order_by('title')

    # Aggregates
    paid_payments = Payment.objects.filter(status=Payment.Status.PAID)
    total_successful_count = paid_payments.count()
    total_verified_revenue_paise = paid_payments.aggregate(tot=Sum('amount_paise'))['tot'] or 0
    total_verified_revenue_inr = round(total_verified_revenue_paise / 100.0, 2)

    total_pending_count = Payment.objects.filter(status__in=[Payment.Status.CREATED, Payment.Status.PENDING]).count()
    total_failed_count = Payment.objects.filter(status__in=[Payment.Status.FAILED, Payment.Status.CANCELLED]).count()

    paginator = Paginator(payments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_app/payment_list.html', {
        'page_obj': page_obj,
        'payments': page_obj.object_list,
        'status_filter': status_filter,
        'search': search,
        'course_id': course_id,
        'all_courses': all_courses,
        'total_successful_count': total_successful_count,
        'total_verified_revenue_inr': total_verified_revenue_inr,
        'total_pending_count': total_pending_count,
        'total_failed_count': total_failed_count,
    })


@login_required
@user_passes_test(is_platform_admin)
def admin_review_list(request):
    """
    Platform-wide course reviews & ratings moderation view.
    Allows administrators to inspect submitted reviews, approve or hide reviews,
    and monitor rating distribution.
    """
    course_id = request.GET.get('course_id', '').strip()
    status_filter = request.GET.get('status', 'ALL').strip()
    search = request.GET.get('q', '').strip()

    reviews = CourseReview.objects.select_related('learner', 'course').order_by('-created_at')

    if course_id and course_id.isdigit():
        reviews = reviews.filter(course_id=int(course_id))

    if status_filter == 'APPROVED':
        reviews = reviews.filter(is_approved=True)
    elif status_filter == 'HIDDEN':
        reviews = reviews.filter(is_approved=False)

    if search:
        reviews = reviews.filter(
            Q(learner__username__icontains=search) |
            Q(course__title__icontains=search) |
            Q(comment__icontains=search)
        )

    all_courses = Course.objects.all().order_by('title')

    total_reviews = CourseReview.objects.count()
    approved_count = CourseReview.objects.filter(is_approved=True).count()
    hidden_count = CourseReview.objects.filter(is_approved=False).count()

    paginator = Paginator(reviews, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'admin_app/review_list.html', {
        'page_obj': page_obj,
        'reviews': page_obj.object_list,
        'all_courses': all_courses,
        'course_id': course_id,
        'status_filter': status_filter,
        'search': search,
        'total_reviews': total_reviews,
        'approved_count': approved_count,
        'hidden_count': hidden_count,
    })


@login_required
@user_passes_test(is_platform_admin)
@require_POST
def admin_review_toggle_approval(request, review_id):
    """Toggle a course review's approved status (hide or show)."""
    review = get_object_or_404(CourseReview, id=review_id)
    review.is_approved = not review.is_approved
    review.save(update_fields=['is_approved'])

    status_str = "approved" if review.is_approved else "hidden"
    messages.success(request, f"Review by {review.learner.username} for '{review.course.title}' has been {status_str}.")

    # Log action
    AuditLog.objects.create(
        actor=request.user,
        action=AuditLog.Action.MODERATION_ACTION,
        target_repr=f"Review #{review.id} for {review.course.title}",
        details=f"Review by {review.learner.username} set to {status_str}."
    )
    return redirect('admin_app:review_list')








