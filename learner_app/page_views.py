"""
Frontend page views for SmartStudy learner pages whose data is loaded by the
JSON APIs in views.py (notifications, planner, leaderboard) or assembled here
(flashcard manager, topic mastery, certificates, peer review, practice history).

These views contain NO business logic: they query existing models / services and
render templates. The three small flashcard APIs at the bottom exist because the
original backend could create decks/cards but not edit or delete them.
"""
import json

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone

from instructor_app.models import Course
from .models import (
    Certificate, Enrollment, ExerciseAttempt, Flashcard, FlashcardDeck, FlashcardProgress, FlashcardReview, LearnerProfile,
    PeerReviewAssignment, PeerReviewEvaluation, PeerReviewSubmission, RevisionAttempt, RevisionItem,
    RevisionSession, TopicMastery, DailyStudyGoal, StudyTask, StudySession,
)
from .services.study_planner_service import StudyPlannerService


def _enrolled_courses(user):
    qs = Course.objects.filter(enrollments__learner=user).select_related('category')
    if not qs.exists() and user.is_admin_user():
        return Course.objects.filter(status=Course.Status.PUBLISHED).select_related('category').distinct()
    return qs.distinct()


@login_required
def planner_page(request):
    today = timezone.now().date()
    daily_plan = StudyPlannerService.get_daily_plan(request.user, target_date=today)
    return render(request, 'learner_app/planner.html', {
        'courses': _enrolled_courses(request.user),
        'task_types': [('LESSON', 'Complete lesson'), ('PRACTICE', 'Solve exercises'), ('REVISION', 'Revision session'),
                       ('ASSIGNMENT', 'Assignment'), ('READING', 'Reading'), ('CUSTOM', 'Custom task')],
        'priorities': [('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High')],
        'today': today,
        'today_plan': daily_plan,
        'daily_goal': daily_plan.get('goal_progress'),
        'active_session_data': daily_plan.get('active_session'),
    })


@login_required
def leaderboard_page(request):
    profile = getattr(request.user, 'learner_profile', None)
    return render(request, 'learner_app/leaderboard.html', {
        'profile': profile,
        'opt_in': bool(profile and profile.opt_in_leaderboard),
        'is_learner': profile is not None,
    })


@login_required
def flashcards_page(request):
    user = request.user
    decks = (FlashcardDeck.objects
             .filter(Q(creator=user) | Q(is_public=True, course__enrollments__learner=user))
             .distinct().select_related('course', 'creator').prefetch_related('cards'))
    if user.is_admin_user():
        courses = Course.objects.all().select_related('category').distinct()
    elif user.is_instructor_user():
        courses = Course.objects.filter(Q(enrollments__learner=user) | Q(instructor=user)).select_related('category').distinct()
    else:
        courses = _enrolled_courses(user)

    # Separate personal flashcards from course/instructor flashcards
    personal_flashcards = Flashcard.objects.filter(
        created_by=user
    ).select_related('course', 'module', 'lesson').order_by('-created_at')

    course_flashcards = Flashcard.objects.filter(
        course__in=courses
    ).exclude(
        created_by=user
    ).select_related('course', 'module', 'lesson', 'created_by').order_by('course__title', '-created_at')

    # Distinct topics
    topics = list(Flashcard.objects.filter(
        Q(created_by=user) | Q(course__in=courses)
    ).exclude(topic='').values_list('topic', flat=True).distinct().order_by('topic'))

    return render(request, 'learner_app/flashcards.html', {
        'decks': decks,
        'courses': courses,
        'personal_flashcards': personal_flashcards,
        'course_flashcards': course_flashcards,
        'topics': topics,
        'is_admin': user.is_admin_user(),
    })


@login_required
@require_POST
def personal_flashcard_create(request):
    """Allows a learner to create a private personal flashcard with optional course or topic."""
    user = request.user
    data = _json(request)
    front = (data.get('front') or data.get('question') or '').strip()
    back = (data.get('back') or data.get('answer') or '').strip()
    topic = (data.get('topic') or '').strip()
    course_id = data.get('course_id') or None

    if not front or not back:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.META.get('HTTP_ACCEPT', ''):
            return JsonResponse({'status': 'error', 'message': 'Question and Answer are required.'}, status=400)
        messages.error(request, 'Question and Answer are required.')
        return redirect('learner:flashcards')

    course = None
    if course_id:
        if user.is_admin_user():
            course = Course.objects.filter(id=course_id).first()
        else:
            course = Course.objects.filter(id=course_id).filter(Q(enrollments__learner=user) | Q(instructor=user)).first()

    card = Flashcard.objects.create(
        created_by=user,
        course=course,
        topic=topic,
        front=front,
        back=back,
        code_snippet=(data.get('code_snippet') or '').strip(),
        hint=(data.get('hint') or '').strip()
    )

    # Initialize progress for immediate review scheduling
    FlashcardProgress.objects.get_or_create(
        learner=user,
        flashcard=card,
        defaults={'next_review_at': timezone.now(), 'interval_minutes': 1440}
    )

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.META.get('HTTP_ACCEPT', ''):
        return JsonResponse({'status': 'success', 'card_id': card.id, 'message': 'Personal flashcard created successfully.'})

    messages.success(request, 'Personal flashcard created successfully!')
    return redirect('learner:flashcards')


@login_required
def mastery_page(request):
    user = request.user
    courses = []
    for course in _enrolled_courses(user):
        topics = list(TopicMastery.objects.filter(learner=user, course=course).order_by('-mastery_score'))
        courses.append({
            'course': course,
            'topics': topics,
            'strong': [t for t in topics if t.mastery_score >= 70],
            'needs_work': [t for t in topics if t.mastery_score < 70],
        })
    attempts = RevisionAttempt.objects.filter(learner=user).select_related('revision_item', 'revision_item__course')[:30]
    sessions = []
    for s in RevisionSession.objects.filter(learner=user, is_completed=True).select_related('course')[:10]:
        sessions.append({'session': s, 'stats': s.calculate_stats()})
    return render(request, 'learner_app/mastery.html', {
        'course_topics': courses,
        'attempts': attempts,
        'sessions': sessions,
        'total_reviews': RevisionAttempt.objects.filter(learner=user).count(),
    })


@login_required
def certificates_page(request):
    certs = Certificate.objects.filter(learner=request.user).select_related('course', 'course__instructor')
    issued_ids = certs.values_list('course_id', flat=True)
    claimable = (Enrollment.objects.filter(learner=request.user, completed=True)
                 .exclude(course_id__in=issued_ids).select_related('course'))
    return render(request, 'learner_app/certificates.html', {'certificates': certs, 'claimable': claimable})


@login_required
def peer_review_page(request):
    user = request.user
    items = []
    assignments = (PeerReviewAssignment.objects.filter(course__enrollments__learner=user, is_active=True)
                   .distinct().select_related('course'))
    for a in assignments:
        mine = PeerReviewSubmission.objects.filter(assignment=a, author=user).first()
        to_review = list(PeerReviewEvaluation.objects.filter(submission__assignment=a, reviewer=user)
                         .select_related('submission', 'submission__author'))
        received = []
        if mine:
            received = list(PeerReviewEvaluation.objects.filter(
                submission=mine, status=PeerReviewEvaluation.Status.COMPLETED).select_related('reviewer'))
        items.append({
            'assignment': a, 'mine': mine, 'to_review': to_review, 'received': received,
            'done_reviews': sum(1 for e in to_review if e.status == PeerReviewEvaluation.Status.COMPLETED),
        })
    return render(request, 'learner_app/peer_review.html', {'items': items})


@login_required
def practice_history_page(request):
    qs = ExerciseAttempt.objects.filter(learner=request.user).select_related(
        'exercise', 'exercise__lesson', 'exercise__lesson__module', 'exercise__lesson__module__course', 'exercise__course')
    result = request.GET.get('result', '')
    if result == 'correct':
        qs = qs.filter(is_correct=True)
    elif result == 'incorrect':
        qs = qs.filter(is_correct=False)
    total = ExerciseAttempt.objects.filter(learner=request.user).count()
    correct = ExerciseAttempt.objects.filter(learner=request.user, is_correct=True).count()
    page_obj = Paginator(qs, 15).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'learner_app/practice_history.html', {
        'attempts': page_obj, 'page_obj': page_obj, 'query_string': params.urlencode(),
        'selected_result': result, 'total': total, 'correct': correct,
        'accuracy': round(100 * correct / total) if total else None,
    })


# ------------------------------------------------------------------ flashcard management APIs

def _json(request):
    try:
        return json.loads(request.body.decode('utf-8'))
    except Exception:
        return request.POST


def _can_edit_deck(user, deck):
    return deck.creator_id == user.id or user.is_admin_user()


def _can_edit_card(user, card):
    if user.is_admin_user():
        return True
    if card.created_by_id == user.id:
        return True
    if card.deck and card.deck.creator_id == user.id:
        return True
    if card.course and card.course.instructor_id == user.id:
        return True
    return False


@login_required
@require_POST
def api_flashcard_update(request, card_id):
    card = Flashcard.objects.select_related('deck', 'course', 'created_by').filter(id=card_id).first()
    if not card:
        return JsonResponse({'status': 'error', 'message': 'Card not found'}, status=404)
    if not _can_edit_card(request.user, card):
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)
    data = _json(request)
    front = (data.get('front') or data.get('question') or '').strip()
    back = (data.get('back') or data.get('answer') or '').strip()
    if not front or not back:
        return JsonResponse({'status': 'error', 'message': 'Front and back are required'}, status=400)
    card.front = front
    card.back = back
    if 'topic' in data:
        card.topic = (data.get('topic') or '').strip()
    card.code_snippet = (data.get('code_snippet') or '').strip()
    card.hint = (data.get('hint') or '').strip()
    card.save()
    RevisionItem.objects.filter(flashcard=card).update(
        prompt=front, answer=back, code_snippet=card.code_snippet, title='Flashcard: %s' % front[:40])
    return JsonResponse({'status': 'success', 'card_id': card.id})


@login_required
@require_POST
def api_flashcard_delete(request, card_id):
    card = Flashcard.objects.select_related('deck', 'course', 'created_by').filter(id=card_id).first()
    if not card:
        return JsonResponse({'status': 'error', 'message': 'Card not found'}, status=404)
    if not _can_edit_card(request.user, card):
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)
    RevisionItem.objects.filter(flashcard=card).update(is_active=False)
    card.delete()
    return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'success'})


@login_required
@require_POST
def api_flashcard_deck_delete(request, deck_id):
    deck = FlashcardDeck.objects.filter(id=deck_id).first()
    if not deck:
        return JsonResponse({'status': 'error', 'message': 'Deck not found'}, status=404)
    if not _can_edit_deck(request.user, deck):
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)
    RevisionItem.objects.filter(flashcard__deck=deck).update(is_active=False)
    deck.delete()
    return JsonResponse({'status': 'success'})



# ------------------------------------------------------------------ payments: history + receipt (read-only pages)

@login_required
def my_payments_page(request):
    """Learner's own payment history. Pure read-only listing of Payment rows; no payment logic lives here."""
    from decimal import Decimal
    from django.db.models import Sum
    from django.core.paginator import Paginator
    from django.db.models import Q
    from .models import Payment

    qs = Payment.objects.filter(learner=request.user).select_related('course')
    status = request.GET.get('status', '').strip().upper()
    q = request.GET.get('q', '').strip()
    valid_status = {c[0] for c in Payment.Status.choices}
    if status in valid_status:
        qs = qs.filter(status=status)
    else:
        status = ''
    if q:
        qs = qs.filter(
            Q(course__title__icontains=q) | Q(razorpay_order_id__icontains=q)
            | Q(razorpay_payment_id__icontains=q) | Q(receipt_number__icontains=q)
        )
    paid = Payment.objects.filter(learner=request.user, status=Payment.Status.PAID)
    total_paise = paid.aggregate(t=Sum('amount_paise'))['t'] or 0
    page_obj = Paginator(qs, 10).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'learner_app/my_payments.html', {
        'payments': page_obj,
        'page_obj': page_obj,
        'query_string': params.urlencode(),
        'search_query': q,
        'selected_status': status,
        'status_choices': Payment.Status.choices,
        'total_paid': Decimal(total_paise) / Decimal(100),
        'paid_count': paid.count(),
        'total_count': Payment.objects.filter(learner=request.user).count(),
    })


@login_required
def payment_receipt_page(request, order_id):
    """Printable receipt for a PAID payment. Owner or administrator only."""
    from django.contrib import messages
    from django.shortcuts import get_object_or_404, redirect
    from .models import Payment

    payment = get_object_or_404(Payment.objects.select_related('course', 'course__instructor', 'learner'), razorpay_order_id=order_id)
    if payment.learner_id != request.user.id and not (request.user.is_superuser or request.user.is_admin_user()):
        from django.http import Http404
        raise Http404("Receipt not found")
    if payment.status != Payment.Status.PAID:
        messages.info(request, "A receipt is only available for completed payments.")
        return redirect('learner:payment_result', order_id=payment.razorpay_order_id)
    return render(request, 'learner_app/payment_receipt.html', {'payment': payment})
