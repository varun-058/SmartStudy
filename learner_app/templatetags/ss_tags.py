"""
SmartStudy frontend template library  ->  {% load ss_tags %}

Owned by the frontend. READ-ONLY helpers: filters for presentation and
simple_tags that read real data from the existing models so templates never
need hard-coded numbers. Nothing here writes to the database, and no model,
URL or view is defined here.
"""
import json
import re
from datetime import timedelta

from django import template
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


# --------------------------------------------------------------------------
# Presentation filters
# --------------------------------------------------------------------------

_FENCE = re.compile(r'```[a-zA-Z0-9_+-]*\n(.*?)```', re.S)


def _inline(s):
    codes = []

    def stash(m):
        codes.append(m.group(1))
        return '\x00%d\x00' % (len(codes) - 1)

    s = re.sub(r'`([^`\n]+)`', stash, s)
    s = re.sub(r'\*\*([^*\n]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![\w*])\*([^*\s][^*\n]*)\*(?![\w*])', r'<em>\1</em>', s)
    s = re.sub(r'\$([^$\n]+)\$', r'<span class="math">\1</span>', s)
    return re.sub(r'\x00(\d+)\x00', lambda m: '<code>%s</code>' % codes[int(m.group(1))], s)


@register.filter(name='md')
def md(value):
    """Tiny, XSS-safe markdown renderer: headings, lists, bold/italic, `code`,
    fenced blocks and $inline math$. All input is HTML-escaped first."""
    if not value:
        return ''
    text = str(escape(str(value))).replace('\r\n', '\n').replace('\r', '\n')
    blocks = []

    def stash_block(m):
        blocks.append(m.group(1).rstrip('\n'))
        return '\n\x01%d\x01\n' % (len(blocks) - 1)

    text = _FENCE.sub(stash_block, text)
    out, para, list_tag = [], [], None

    def flush_para():
        if para:
            out.append('<p>%s</p>' % _inline(' '.join(para)))
            para.clear()

    def close_list():
        nonlocal list_tag
        if list_tag:
            out.append('</%s>' % list_tag)
            list_tag = None

    for raw in text.split('\n'):
        line = raw.rstrip()
        stripped = line.strip()
        blk = re.fullmatch(r'\x01(\d+)\x01', stripped)
        head = re.match(r'^(#{1,4})\s+(.*)$', stripped)
        ul = re.match(r'^[-*]\s+(.*)$', stripped)
        ol = re.match(r'^\d+[.)]\s+(.*)$', stripped)
        if blk:
            flush_para(); close_list()
            out.append('<pre><code>%s</code></pre>' % blocks[int(blk.group(1))])
        elif head:
            flush_para(); close_list()
            level = min(4, max(2, len(head.group(1))))
            out.append('<h%d>%s</h%d>' % (level, _inline(head.group(2)), level))
        elif ul or ol:
            flush_para()
            tag = 'ul' if ul else 'ol'
            if list_tag != tag:
                close_list()
                out.append('<%s>' % tag)
                list_tag = tag
            out.append('<li>%s</li>' % _inline((ul or ol).group(1)))
        elif not stripped:
            flush_para(); close_list()
        else:
            close_list()
            para.append(stripped)
    flush_para(); close_list()
    return mark_safe('\n'.join(out))


_FA = {
    'check-circle': 'circle-check', 'zap': 'bolt', 'flame': 'fire', 'award': 'award',
    'code': 'code', 'brain': 'brain', 'book': 'book', 'terminal': 'terminal',
    'database': 'database', 'chart': 'chart-line', 'cpu': 'microchip', 'globe': 'globe',
    'palette': 'palette', 'shield': 'shield-halved', 'users': 'users', 'star': 'star',
}


@register.filter
def fa_icon(name):
    """Map backend icon identifiers (Category.icon_name, Achievement.badge_icon) to Font Awesome names."""
    name = (name or '').strip().lower()
    if name in _FA:
        return _FA[name]
    return name if re.fullmatch(r'[a-z0-9-]+', name or '') else 'book'


_LESSON_ICON = {
    'CONCEPT': 'lightbulb',
    'VIDEO': 'circle-play',
    'TEXT': 'file-lines',
    'PDF': 'file-pdf',
    'PRESENTATION': 'person-chalkboard',
    'DOWNLOADABLE': 'file-arrow-down',
    'ARTICLE': 'book-open',
    'LAB': 'flask',
    'PROJECT': 'diagram-project',
    'QUIZ': 'circle-question',
    'ASSIGNMENT': 'clipboard-list',
}
_ACTIVITY_ICON = {
    'CODE': 'code', 'PREDICT_OUTPUT': 'eye', 'FIND_ERROR': 'bug', 'MCQ': 'list-check',
    'FILL_BLANKS': 'pen-to-square', 'MATCHING': 'shuffle', 'ORDER_STEPS': 'list-ol', 'EXPLAIN_ANSWER': 'comments',
}


@register.filter
def lesson_icon(t):
    return _LESSON_ICON.get(t, 'file-lines')


@register.filter
def activity_icon(t):
    return _ACTIVITY_ICON.get(t, 'circle-question')


@register.filter
def diff_level(d):
    return {'EASY': 1, 'MEDIUM': 2, 'HARD': 3, 'BEGINNER': 1, 'INTERMEDIATE': 2, 'ADVANCED': 3}.get(d, 2)


@register.filter
def get_item(d, key):
    try:
        if isinstance(d, dict):
            if key in d:
                return d[key]
            # Try integer conversion if key is digit
            if isinstance(key, str) and key.isdigit():
                int_key = int(key)
                if int_key in d:
                    return d[int_key]
            # Try string conversion if key is integer
            str_key = str(key)
            if str_key in d:
                return d[str_key]
        return d.get(key)
    except (AttributeError, TypeError, KeyError):
        return None


@register.simple_tag
def exercise_attempt(attempts_dict, exercise_id):
    """Lookup prior attempt for an exercise from past_attempts dictionary."""
    if isinstance(attempts_dict, dict):
        return attempts_dict.get(exercise_id)
    return None


@register.filter
def json_list(value):
    """Parse a JSON array stored in a text field into a list of strings ([] on any problem)."""
    try:
        data = json.loads(value or '[]')
    except (TypeError, ValueError):
        return []
    return [str(x) for x in data] if isinstance(data, list) else []


@register.filter
def split_lines(value):
    return [l.strip() for l in (value or '').splitlines() if l.strip()]


@register.filter
def mod(value, arg):
    try:
        return int(value) % int(arg)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0


@register.filter
def mul(value, arg):
    try:
        return float(value) * float(arg)
    except (TypeError, ValueError):
        return 0


@register.filter
def initials(user):
    name = getattr(user, 'username', '') or str(user or '')
    return name[:2]


@register.filter
def duration_label(minutes):
    try:
        m = int(minutes or 0)
    except (TypeError, ValueError):
        m = 0
    if m <= 0:
        return '—'
    h, rem = divmod(m, 60)
    if h and rem:
        return '%dh %dm' % (h, rem)
    return '%dh' % h if h else '%d min' % m


# --------------------------------------------------------------------------
# Data tags (read-only)
# --------------------------------------------------------------------------

def _user(context):
    u = context.get('user') or getattr(context.get('request'), 'user', None)
    return u if (u is not None and getattr(u, 'is_authenticated', False)) else None


@register.simple_tag
def course_meta(course):
    from instructor_app.models import Exercise, Lesson
    lessons = Lesson.objects.filter(module__course=course)
    agg = lessons.aggregate(n=Count('id'), m=Sum('estimated_duration_minutes'))
    return {
        'lessons': agg['n'] or 0,
        'minutes': agg['m'] or 0,
        'modules': course.modules.count(),
        'exercises': Exercise.objects.filter(lesson__module__course=course).count(),
    }


@register.simple_tag(takes_context=True)
def enrolled_ids(context):
    u = _user(context)
    if not u:
        return set()
    from learner_app.models import Enrollment
    return set(Enrollment.objects.filter(learner=u).values_list('course_id', flat=True))


def _activity_by_day(user, since):
    """{date: number_of_meaningful_learning_events} using real timestamps."""
    from learner_app.models import ExerciseAttempt, LessonProgress, RevisionCard
    counts = {}
    sources = (
        (LessonProgress.objects.filter(learner=user, is_completed=True, completed_at__date__gte=since), 'completed_at'),
        (ExerciseAttempt.objects.filter(learner=user, created_at__date__gte=since), 'created_at'),
        (RevisionCard.objects.filter(learner=user, last_reviewed_at__date__gte=since), 'last_reviewed_at'),
    )
    for qs, field in sources:
        for row in qs.annotate(d=TruncDate(field)).values('d').annotate(c=Count('id')):
            counts[row['d']] = counts.get(row['d'], 0) + row['c']
    return counts


@register.simple_tag
def weekly_activity(user):
    today = timezone.localdate()
    start = today - timedelta(days=6)
    counts = _activity_by_day(user, start)
    days = [start + timedelta(days=i) for i in range(7)]
    peak = max([counts.get(d, 0) for d in days] + [1])
    return [{
        'label': d.strftime('%a'), 'count': counts.get(d, 0), 'is_today': d == today,
        'height': 8 + int(92 * counts.get(d, 0) / peak) if counts.get(d, 0) else 8,
    } for d in days]


@register.simple_tag
def activity_calendar(user, weeks=5):
    today = timezone.localdate()
    start = today - timedelta(days=weeks * 7 - 1)
    counts = _activity_by_day(user, start)
    cells = [{'blank': True} for _ in range(start.weekday())]
    d = start
    while d <= today:
        c = counts.get(d, 0)
        cells.append({'blank': False, 'date': d, 'day': d.day, 'count': c,
                      'level': 0 if c == 0 else 1 if c == 1 else 2 if c < 4 else 3, 'is_today': d == today})
        d += timedelta(days=1)
    return cells


@register.simple_tag(takes_context=True)
def learner_snapshot(context):
    """Everything the personalised learner home needs, from real records."""
    u = _user(context)
    if not u:
        return None
    from instructor_app.models import Lesson
    from learner_app.models import (Enrollment, LearnerAchievement, LearningStreak, LessonProgress,
                                    RevisionCard, StudyGoal)
    today = timezone.now().date()  # matches the backend's own date logic
    enrollments = []
    for enr in Enrollment.objects.filter(learner=u).select_related('course', 'course__category', 'course__instructor'):
        lessons = list(Lesson.objects.filter(module__course=enr.course).order_by('module__order', 'order', 'id'))
        done = set(LessonProgress.objects.filter(learner=u, lesson__module__course=enr.course, is_completed=True)
                   .values_list('lesson_id', flat=True))
        resume = next((l for l in lessons if l.id not in done), lessons[0] if lessons else None)
        enrollments.append({'enrollment': enr, 'course': enr.course, 'resume': resume,
                            'total': len(lessons), 'done': len(done & {l.id for l in lessons})})
    active = [e for e in enrollments if not e['enrollment'].completed]
    cards = RevisionCard.objects.filter(learner=u)
    due = cards.filter(next_review_date=today).count()
    overdue = cards.filter(next_review_date__lt=today).count()
    upcoming = cards.filter(next_review_date__gt=today, next_review_date__lte=today + timedelta(days=7)).count()
    streak = LearningStreak.objects.filter(learner=u).first()
    goal = StudyGoal.objects.filter(learner=u, is_active=True).first()
    today_count = _activity_by_day(u, today).get(today, 0)
    return {
        'enrollments': enrollments,
        'active': active,
        'completed': [e for e in enrollments if e['enrollment'].completed],
        'continue': active[0] if active else None,
        'due': due, 'overdue': overdue, 'due_total': due + overdue, 'upcoming': upcoming,
        'streak': streak,
        'streak_alive': bool(streak and streak.last_active_date and streak.last_active_date >= today - timedelta(days=1)),
        'did_today': bool(streak and streak.last_active_date == today),
        'goal': goal,
        'today_count': today_count,
        'achievements': LearnerAchievement.objects.filter(learner=u).select_related('achievement').order_by('-unlocked_at')[:3],
    }


@register.simple_tag(takes_context=True)
def daily_study_planner_summary(context):
    """Provides a compact summary of today's study goals, tasks, and timer session for the dashboard."""
    u = _user(context)
    if not u:
        return None
    from learner_app.services.study_planner_service import StudyPlannerService
    today = timezone.localdate()
    goal = StudyPlannerService.get_or_create_daily_goal(u, date=today)
    progress = goal.get_progress()
    plan = StudyPlannerService.get_daily_plan(u, target_date=today)
    active_session = StudyPlannerService.get_active_session(u)
    return {
        'goal': goal,
        'progress': progress,
        'total_tasks': plan.get('total_tasks', 0),
        'completed_tasks': plan.get('completed_tasks', 0),
        'pending_tasks': plan.get('total_tasks', 0) - plan.get('completed_tasks', 0),
        'active_session': active_session,
    }


@register.simple_tag(takes_context=True)
def learner_achievements_compact(context):
    """Provides a compact summary of earned achievements and next progress for dashboard."""
    u = _user(context)
    if not u:
        return None
    from learner_app.services.achievement_engine import AchievementService
    return AchievementService.get_learner_achievements_summary(u)


@register.simple_tag(takes_context=True)
def learner_perks_compact(context):
    """Provides a compact summary of owned perks, balance, and recent unlock for dashboard."""
    u = _user(context)
    if not u:
        return None
    from learner_app.services.perk_service import PerkService
    return PerkService.get_learner_perks_summary(u)




@register.simple_tag
def performance_summary(user):
    from learner_app.models import ExerciseAttempt
    attempts = ExerciseAttempt.objects.filter(learner=user)
    total = attempts.count()
    correct = attempts.filter(is_correct=True).count()
    rows = []
    for r in (attempts.values('exercise__lesson_id', 'exercise__lesson__title', 'exercise__lesson__module__course__title')
              .annotate(n=Count('id'), ok=Count('id', filter=Q(is_correct=True)))):
        rows.append({'lesson': r['exercise__lesson__title'], 'course': r['exercise__lesson__module__course__title'],
                     'attempts': r['n'], 'accuracy': round(100 * r['ok'] / r['n'])})
    rows.sort(key=lambda x: (-x['accuracy'], -x['attempts']))
    return {
        'total': total, 'correct': correct,
        'accuracy': round(100 * correct / total) if total else None,
        'avg_hints': attempts.aggregate(a=Avg('hints_viewed'))['a'] or 0,
        'strong': [r for r in rows if r['accuracy'] >= 75][:4],
        'weak': sorted([r for r in rows if r['accuracy'] < 60], key=lambda x: x['accuracy'])[:4],
        'recent': list(attempts.select_related('exercise')[:6]),
    }


@register.simple_tag
def revision_by_course(user):
    from learner_app.models import RevisionCard
    today = timezone.now().date()
    rows = []
    for r in (RevisionCard.objects.filter(learner=user).values('course__title')
              .annotate(total=Count('id'), mastered=Count('id', filter=Q(state='MASTERED')),
                        due=Count('id', filter=Q(next_review_date__lte=today)))):
        rows.append({'course': r['course__title'], 'total': r['total'], 'mastered': r['mastered'], 'due': r['due'],
                     'pct': round(100 * r['mastered'] / r['total']) if r['total'] else 0})
    return rows


@register.simple_tag
def featured_instructors(limit=3):
    from instructor_app.models import InstructorProfile
    return list(InstructorProfile.objects.filter(is_verified=True).select_related('user')[:limit])


@register.simple_tag
def recent_reviews(limit=3):
    from learner_app.models import CourseReview
    return list(CourseReview.objects.filter(rating__gte=4).select_related('learner', 'course')[:limit])


# ---- studio (instructor) ----

@register.simple_tag
def instructor_overview(user):
    from instructor_app.models import Course, Exercise
    from learner_app.models import Enrollment, ExerciseAttempt
    courses = Course.objects.filter(instructor=user)
    attempts = ExerciseAttempt.objects.filter(exercise__lesson__module__course__instructor=user)
    n, ok = attempts.count(), attempts.filter(is_correct=True).count()
    return {
        'attempts': n,
        'accuracy': round(100 * ok / n) if n else None,
        'completions': Enrollment.objects.filter(course__instructor=user, completed=True).count(),
        'exercises': Exercise.objects.filter(lesson__module__course__instructor=user).count(),
    }


@register.simple_tag
def course_analytics(course):
    from instructor_app.models import Lesson
    from learner_app.models import Enrollment, ExerciseAttempt, LessonProgress
    enrs = Enrollment.objects.filter(course=course)
    total = enrs.count()
    stats = []
    for l in Lesson.objects.filter(module__course=course).select_related('module').order_by('module__order', 'order', 'id'):
        done = LessonProgress.objects.filter(lesson=l, is_completed=True).count()
        stats.append({'lesson': l, 'completed': done, 'rate': round(100 * done / total) if total else 0})
    att = ExerciseAttempt.objects.filter(exercise__lesson__module__course=course)
    n, ok = att.count(), att.filter(is_correct=True).count()
    return {
        'enrollments': total,
        'completed': enrs.filter(completed=True).count(),
        'avg_progress': round(enrs.aggregate(a=Avg('progress_percentage'))['a'] or 0),
        'lesson_stats': stats,
        'attempts': n,
        'accuracy': round(100 * ok / n) if n else None,
    }


# ---- admin ----

@register.simple_tag
def platform_series(days=14):
    from admin_app.models import User
    from learner_app.models import Enrollment
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    users = {r['d']: r['c'] for r in User.objects.filter(created_at__date__gte=start).annotate(d=TruncDate('created_at')).values('d').annotate(c=Count('id'))}
    enrs = {r['d']: r['c'] for r in Enrollment.objects.filter(enrolled_at__date__gte=start).annotate(d=TruncDate('enrolled_at')).values('d').annotate(c=Count('id'))}
    ds = [start + timedelta(days=i) for i in range(days)]
    return {'labels': [d.strftime('%d %b') for d in ds], 'signups': [users.get(d, 0) for d in ds], 'enrollments': [enrs.get(d, 0) for d in ds]}


@register.simple_tag
def course_status_counts():
    from instructor_app.models import Course
    base = {'DRAFT': 0, 'SUBMITTED': 0, 'PUBLISHED': 0, 'REJECTED': 0, 'ARCHIVED': 0}
    for r in Course.objects.values('status').annotate(c=Count('id')):
        base[r['status']] = r['c']
    return base


@register.simple_tag
def category_course_counts():
    from admin_app.models import Category
    return {c.id: c.courses.count() for c in Category.objects.all()}


@register.simple_tag
def related_courses(course, limit=3):
    from instructor_app.models import Course
    qs = Course.objects.filter(status=Course.Status.PUBLISHED).exclude(pk=course.pk).select_related('instructor', 'category')
    same = list(qs.filter(category=course.category).order_by('-total_enrollments')[:limit]) if course.category_id else []
    if len(same) < limit:
        extra = qs.exclude(pk__in=[c.pk for c in same]).order_by('-total_enrollments')[:limit - len(same)]
        same += list(extra)
    return same


@register.filter
def embed_url(url):
    """Return an iframe-able URL for YouTube/Vimeo links, or '' for anything else."""
    url = (url or '').strip()
    m = re.match(r'https?://(?:www\.)?(?:youtube\.com/watch\?(?:.*&)?v=|youtu\.be/|youtube\.com/embed/)([\w-]{6,})', url)
    if m:
        return 'https://www.youtube-nocookie.com/embed/%s' % m.group(1)
    m = re.match(r'https?://(?:www\.)?vimeo\.com/(?:video/)?(\d+)', url)
    if m:
        return 'https://player.vimeo.com/video/%s' % m.group(1)
    return ''


@register.filter
def count_active(days):
    """Number of days in a weekly_activity() list that had any activity."""
    try:
        return sum(1 for d in days if d.get('count'))
    except (TypeError, AttributeError):
        return 0


@register.filter
def pct_of(value, total):
    """value as a whole-number percentage of total, capped at 100."""
    try:
        return min(100, int(round(100 * float(value) / float(total)))) if float(total) else 0
    except (TypeError, ValueError):
        return 0


@register.simple_tag
def admin_pending():
    from admin_app.models import ContentModerationReport
    from instructor_app.models import Course, InstructorApplication
    return {
        'applications': InstructorApplication.objects.filter(status=InstructorApplication.Status.PENDING).count(),
        'courses': Course.objects.filter(status=Course.Status.SUBMITTED).count(),
        'reports': ContentModerationReport.objects.filter(status=ContentModerationReport.Status.PENDING).count(),
    }


@register.simple_tag(takes_context=True)
def studio_course(context):
    """The course the studio sidebar should show, whichever page-level object the view passed."""
    for key in ('course', 'module', 'lesson'):
        obj = context.get(key)
        if obj is None:
            continue
        if key == 'course':
            return obj
        if key == 'module':
            return obj.course
        return obj.module.course
    return None


@register.filter
def json_data(value):
    """Parse a JSON text field into native data (list/dict) — unlike json_list, keeps dict items intact."""
    try:
        return json.loads(value or '[]')
    except (TypeError, ValueError):
        return []


@register.filter
def shuffled(items):
    """Return a shuffled copy of a list (guaranteed to differ from the input order when possible).
    Used so ordering/matching activities never reveal the answer in their initial layout."""
    import random
    items = list(items or [])
    if len(items) < 2:
        return items
    out = items[:]
    for _ in range(8):
        random.shuffle(out)
        if out != items:
            break
    return out


@register.filter
def match_rights(pairs):
    """Shuffled list of the right-hand values of matching pairs (dicts with 'left'/'right')."""
    if not isinstance(pairs, list):
        return []
    rights = [str(p.get('right', '')) for p in pairs if isinstance(p, dict)]
    return shuffled(rights)


@register.simple_tag
def trending_courses(limit=3):
    from instructor_app.models import Course
    return list(Course.objects.filter(status=Course.Status.PUBLISHED).select_related('instructor', 'category')
                .order_by('-total_enrollments', '-created_at')[:limit])


@register.simple_tag(takes_context=True)
def recommended_courses(context, limit=3):
    """Published courses in categories the learner already studies (or top rated if they are new), minus enrolled."""
    from instructor_app.models import Course
    from learner_app.models import Enrollment
    u = _user(context)
    qs = Course.objects.filter(status=Course.Status.PUBLISHED).select_related('instructor', 'category')
    if u:
        mine = Enrollment.objects.filter(learner=u)
        qs = qs.exclude(pk__in=mine.values('course_id'))
        cats = set(mine.values_list('course__category_id', flat=True)) - {None}
        picks = list(qs.filter(category_id__in=cats).order_by('-average_rating', '-total_enrollments')[:limit]) if cats else []
        if len(picks) < limit:
            picks += list(qs.exclude(pk__in=[c.pk for c in picks]).order_by('-average_rating', '-total_enrollments')[:limit - len(picks)])
        return picks
    return list(qs.order_by('-average_rating', '-total_enrollments')[:limit])


@register.filter
def split_csv(value):
    """'Python, SQL , Django' -> ['Python', 'SQL', 'Django']"""
    return [p.strip() for p in str(value or '').split(',') if p.strip()]


@register.simple_tag(takes_context=True)
def learner_challenges_compact(context, limit=3):
    """
    Returns active daily and weekly learning challenges for the compact dashboard card.
    """
    u = _user(context)
    if not u or not u.is_authenticated:
        return {'daily': [], 'weekly': [], 'completed_today': 0, 'total_today': 0}
    try:
        from learner_app.services.challenge_service import ChallengeService
        summary = ChallengeService.get_learner_challenges_overview(u)
        return {
            'daily': list(summary.get('daily_challenges', []))[:limit],
            'weekly': list(summary.get('weekly_challenges', []))[:limit],
            'completed_today': summary.get('daily_completed_count', 0),
            'total_today': summary.get('daily_total_count', 0),
            'days_left_in_week': summary.get('days_left_in_week', 0),
        }
    except Exception:
        return {'daily': [], 'weekly': [], 'completed_today': 0, 'total_today': 0}

