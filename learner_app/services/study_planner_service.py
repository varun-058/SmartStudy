from datetime import timedelta
from django.utils import timezone
from django.db.models import Case, When, Value, IntegerField, Q
from ..models import StudyTask, StudySession, StudyGoal, DailyStudyGoal, PointsTransaction
from .level_service import LevelService
from .achievement_engine import AchievementService


class StudyPlannerService:
    """
    Manages daily and weekly study plans, task scheduling, session logging,
    study time tracking, and goal progress synchronization.
    """

    @staticmethod
    def get_or_create_daily_goal(learner, target_date=None, date=None):
        """Returns or creates a DailyStudyGoal for a specific date with sensible defaults."""
        today = target_date or date or timezone.now().date()
        goal, created = DailyStudyGoal.objects.get_or_create(
            learner=learner,
            date=today,
            defaults={
                'target_study_minutes': 30,
                'target_lessons': 1,
            }
        )
        if created:
            # Check if learner has general StudyGoal defaults
            overall = StudyGoal.objects.filter(learner=learner, is_active=True).first()
            if overall:
                goal.target_study_minutes = overall.target_daily_minutes or 30
                goal.target_lessons = overall.target_daily_lessons or 1
                goal.save(update_fields=['target_study_minutes', 'target_lessons'])
        return goal

    @staticmethod
    def update_daily_goal(learner, target_date=None, target_study_minutes=None, target_lessons=None):
        """Updates target study minutes and lesson goals for a specific date."""
        today = target_date or timezone.now().date()
        goal = StudyPlannerService.get_or_create_daily_goal(learner, target_date=today)
        update_fields = ['updated_at']

        if target_study_minutes is not None:
            goal.target_study_minutes = max(5, int(target_study_minutes))
            update_fields.append('target_study_minutes')
        if target_lessons is not None:
            goal.target_lessons = max(0, int(target_lessons))
            update_fields.append('target_lessons')

        goal.save(update_fields=update_fields)

        # If updating today's goal, keep learner's general StudyGoal aligned
        if today == timezone.now().date():
            overall, _ = StudyGoal.objects.get_or_create(learner=learner)
            if target_study_minutes is not None:
                overall.target_daily_minutes = goal.target_study_minutes
            if target_lessons is not None:
                overall.target_daily_lessons = goal.target_lessons
            overall.save()

        return goal.get_progress()

    @staticmethod
    def get_daily_plan(learner, target_date=None, status_filter='ALL', sort_by='due_date', priority_filter=None):
        """Returns scheduled tasks, goal progress, and active session status for a specific day."""
        today = target_date or timezone.now().date()
        tasks_qs = StudyTask.objects.filter(
            learner=learner,
            scheduled_date=today
        ).select_related('course', 'lesson')

        # Status filtering
        if status_filter == 'PENDING':
            tasks_qs = tasks_qs.filter(is_completed=False)
        elif status_filter == 'COMPLETED':
            tasks_qs = tasks_qs.filter(is_completed=True)

        # Priority filtering
        if priority_filter in StudyTask.Priority.values:
            tasks_qs = tasks_qs.filter(priority=priority_filter)

        # Sorting
        if sort_by == 'priority':
            # HIGH (1) -> MEDIUM (2) -> LOW (3)
            tasks_qs = tasks_qs.annotate(
                p_rank=Case(
                    When(priority=StudyTask.Priority.HIGH, then=Value(1)),
                    When(priority=StudyTask.Priority.MEDIUM, then=Value(2)),
                    When(priority=StudyTask.Priority.LOW, then=Value(3)),
                    default=Value(4),
                    output_field=IntegerField()
                )
            ).order_by('is_completed', 'p_rank', 'id')
        else:
            tasks_qs = tasks_qs.order_by('is_completed', 'scheduled_date', 'id')

        all_day_tasks = StudyTask.objects.filter(learner=learner, scheduled_date=today)
        completed_count = all_day_tasks.filter(is_completed=True).count()
        total_count = all_day_tasks.count()
        remaining_count = total_count - completed_count

        daily_goal = StudyPlannerService.get_or_create_daily_goal(learner, target_date=today)
        goal_progress = daily_goal.get_progress()

        active_session = StudyPlannerService.get_active_session(learner)

        return {
            'date': today.isoformat(),
            'formatted_date': today.strftime('%A, %b %d, %Y'),
            'tasks': [
                {
                    'id': t.id,
                    'title': t.title,
                    'description': t.description,
                    'task_type': t.task_type,
                    'task_type_display': t.get_task_type_display(),
                    'priority': t.priority,
                    'priority_display': t.get_priority_display(),
                    'course_id': t.course_id,
                    'course_title': t.course.title if t.course else None,
                    'lesson_id': t.lesson_id,
                    'lesson_title': t.lesson.title if t.lesson else None,
                    'due_date': t.due_date.isoformat() if t.due_date else t.scheduled_date.isoformat(),
                    'scheduled_date': t.scheduled_date.isoformat(),
                    'estimated_minutes': t.estimated_minutes,
                    'is_completed': t.is_completed,
                    'status': t.status,
                    'completed_at': t.completed_at.isoformat() if t.completed_at else None,
                }
                for t in tasks_qs
            ],
            'total_tasks': total_count,
            'completed_tasks': completed_count,
            'remaining_tasks': remaining_count,
            'completion_percentage': round((completed_count / total_count * 100), 1) if total_count > 0 else 0.0,
            'goal_progress': goal_progress,
            'active_session': active_session,
        }

    @staticmethod
    def get_weekly_plan(learner, start_date=None):
        """Returns 7-day schedule map with tasks and completion status."""
        today = timezone.now().date()
        ref_date = start_date or today
        week_start = ref_date - timedelta(days=ref_date.weekday())  # Monday
        week_end = week_start + timedelta(days=6)

        tasks = StudyTask.objects.filter(
            learner=learner,
            scheduled_date__gte=week_start,
            scheduled_date__lte=week_end
        ).select_related('course')

        tasks_by_date = {}
        for t in tasks:
            d_str = t.scheduled_date.isoformat()
            if d_str not in tasks_by_date:
                tasks_by_date[d_str] = []
            tasks_by_date[d_str].append({
                'id': t.id,
                'title': t.title,
                'task_type': t.task_type,
                'priority': t.priority,
                'is_completed': t.is_completed,
                'estimated_minutes': t.estimated_minutes,
            })

        days = []
        for i in range(7):
            day_d = week_start + timedelta(days=i)
            d_str = day_d.isoformat()
            day_tasks = tasks_by_date.get(d_str, [])
            done_count = sum(1 for t in day_tasks if t['is_completed'])
            days.append({
                'date': d_str,
                'day_name': day_d.strftime('%a'),
                'is_today': day_d == today,
                'tasks': day_tasks,
                'task_count': len(day_tasks),
                'completed_count': done_count,
            })

        return {
            'week_start': week_start.isoformat(),
            'week_end': week_end.isoformat(),
            'days': days,
        }

    @staticmethod
    def create_task(learner, title: str, task_type: str = 'CUSTOM', scheduled_date=None, due_date=None,
                    course_id=None, lesson_id=None, estimated_minutes=20, description='', priority='MEDIUM'):
        """Creates a scheduled study task on the learner's personal plan."""
        from instructor_app.models import Course, Lesson

        title_clean = (title or '').strip()
        if not title_clean:
            raise ValueError("Task title is required.")

        target_date = due_date or scheduled_date or timezone.now().date()

        course = None
        if course_id and str(course_id).isdigit():
            course = Course.objects.filter(id=int(course_id)).first()

        lesson = None
        if lesson_id and str(lesson_id).isdigit():
            lesson = Lesson.objects.filter(id=int(lesson_id)).first()
            if lesson and not course and hasattr(lesson, 'module') and hasattr(lesson.module, 'course'):
                course = lesson.module.course

        if priority not in StudyTask.Priority.values:
            priority = StudyTask.Priority.MEDIUM

        if task_type not in StudyTask.TaskType.values:
            task_type = StudyTask.TaskType.CUSTOM

        task = StudyTask.objects.create(
            learner=learner,
            title=title_clean,
            description=(description or '').strip(),
            task_type=task_type,
            priority=priority,
            course=course,
            lesson=lesson,
            scheduled_date=target_date,
            due_date=target_date,
            estimated_minutes=max(5, int(estimated_minutes or 20))
        )
        return task

    @staticmethod
    def update_task(learner, task_id: int, title=None, description=None, due_date=None, priority=None,
                    task_type=None, course_id=None, lesson_id=None, estimated_minutes=None, is_completed=None):
        """Updates a study task owned by the learner."""
        from instructor_app.models import Course, Lesson
        task = StudyTask.objects.filter(id=task_id, learner=learner).first()
        if not task:
            raise ValueError(f"Task {task_id} not found for this learner.")

        if title is not None:
            clean_title = title.strip()
            if clean_title:
                task.title = clean_title

        if description is not None:
            task.description = description.strip()

        if due_date is not None:
            task.due_date = due_date
            task.scheduled_date = due_date

        if priority in StudyTask.Priority.values:
            task.priority = priority

        if task_type in StudyTask.TaskType.values:
            task.task_type = task_type

        if course_id is not None:
            task.course = Course.objects.filter(id=int(course_id)).first() if (course_id and str(course_id).isdigit()) else None

        if lesson_id is not None:
            task.lesson = Lesson.objects.filter(id=int(lesson_id)).first() if (lesson_id and str(lesson_id).isdigit()) else None

        if estimated_minutes is not None:
            task.estimated_minutes = max(5, int(estimated_minutes or 20))

        if is_completed is not None:
            if is_completed and not task.is_completed:
                StudyPlannerService.toggle_task_completion(learner, task.id)
                task.refresh_from_db()
            elif not is_completed and task.is_completed:
                StudyPlannerService.toggle_task_completion(learner, task.id)
                task.refresh_from_db()

        task.save()
        return task

    @staticmethod
    def toggle_task_completion(learner, task_id: int):
        """Toggles completion state of a task, logs study session activity, and awards points."""
        task = StudyTask.objects.filter(id=task_id, learner=learner).first()
        if not task:
            raise ValueError(f"Task {task_id} not found for learner {learner}")

        task.is_completed = not task.is_completed
        if task.is_completed:
            task.completed_at = timezone.now()
            # Award points once per task to prevent XP inflation on repeated toggles
            task_ref = f"TASK_{task.id}"
            if not PointsTransaction.objects.filter(learner=learner, reference_id=task_ref).exists():
                LevelService.award_points(
                    learner=learner,
                    points=25,
                    transaction_type=PointsTransaction.TransactionType.DAILY_GOAL_MET,
                    description=f"Completed Study Task: {task.title}",
                    reference_id=task_ref
                )
            # Log study session duration once to prevent double-counting
            if not StudySession.objects.filter(learner=learner, task=task, is_completed=True).exists():
                StudySession.objects.create(
                    learner=learner,
                    task=task,
                    course=task.course,
                    session_type=StudySession.SessionType.GENERAL_STUDY,
                    duration_seconds=task.estimated_minutes * 60,
                    accumulated_seconds=task.estimated_minutes * 60,
                    status=StudySession.Status.COMPLETED,
                    is_completed=True,
                    ended_at=timezone.now(),
                    notes=f"Completed task '{task.title}'"
                )
            # Record meaningful activity in streak
            if hasattr(learner, 'streak'):
                learner.streak.record_meaningful_activity(
                    activity_type='STUDY_SESSION',
                    reference_id=task.id,
                    points=25
                )
            # Check achievements
            AchievementService.evaluate_learner_achievements(learner)
        else:
            task.completed_at = None

        task.save()
        return task

    @staticmethod
    def delete_task(learner, task_id: int):
        """Deletes a study task owned by the learner."""
        task = StudyTask.objects.filter(id=task_id, learner=learner).first()
        if not task:
            raise ValueError(f"Task {task_id} not found for learner {learner}")
        task.delete()
        return True

    # ---------------- Study Time Tracking ----------------

    @staticmethod
    def get_active_session(learner):
        """
        Retrieves the learner's active or paused session, safely computing elapsed time.
        Also returns today's total study minutes.
        """
        session = StudySession.objects.filter(
            learner=learner,
            status__in=[StudySession.Status.ACTIVE, StudySession.Status.PAUSED],
            is_completed=False
        ).select_related('course', 'task').first()

        today = timezone.now().date()
        today_sessions = StudySession.objects.filter(learner=learner, started_at__date=today)
        today_seconds = sum(s.get_duration_seconds() for s in today_sessions)

        if not session:
            return {
                'has_active_session': False,
                'today_study_minutes': int(today_seconds / 60),
                'session': None,
            }

        elapsed = session.get_duration_seconds()

        return {
            'has_active_session': True,
            'today_study_minutes': int(today_seconds / 60),
            'session': {
                'id': session.id,
                'status': session.status,
                'session_type': session.session_type,
                'course_id': session.course_id,
                'course_title': session.course.title if session.course else None,
                'task_id': session.task_id,
                'task_title': session.task.title if session.task else None,
                'elapsed_seconds': elapsed,
                'started_at': session.started_at.isoformat(),
            }
        }

    @staticmethod
    def start_session(learner, course_id=None, task_id=None, session_type='GENERAL_STUDY'):
        """
        Starts a study session on the backend.
        Prevents multiple active sessions: returns existing active/paused session if present.
        """
        from instructor_app.models import Course

        existing = StudySession.objects.filter(
            learner=learner,
            status__in=[StudySession.Status.ACTIVE, StudySession.Status.PAUSED],
            is_completed=False
        ).first()

        if existing:
            # If paused, resume it; if already active, return it
            if existing.status == StudySession.Status.PAUSED:
                existing.status = StudySession.Status.ACTIVE
                existing.last_resumed_at = timezone.now()
                existing.save(update_fields=['status', 'last_resumed_at'])
            return existing

        course = Course.objects.filter(id=int(course_id)).first() if (course_id and str(course_id).isdigit()) else None
        task = StudyTask.objects.filter(id=int(task_id), learner=learner).first() if (task_id and str(task_id).isdigit()) else None
        if task and not course:
            course = task.course

        if session_type not in StudySession.SessionType.values:
            session_type = StudySession.SessionType.GENERAL_STUDY

        now = timezone.now()
        session = StudySession.objects.create(
            learner=learner,
            course=course,
            task=task,
            session_type=session_type,
            status=StudySession.Status.ACTIVE,
            started_at=now,
            last_resumed_at=now,
            accumulated_seconds=0,
            duration_seconds=0,
            is_completed=False
        )
        return session

    @staticmethod
    def pause_session(learner, session_id=None):
        """Pauses an active study session, safely accumulating active time and excluding paused time."""
        qs = StudySession.objects.filter(
            learner=learner,
            status=StudySession.Status.ACTIVE,
            is_completed=False
        )
        if session_id:
            qs = qs.filter(id=session_id)
        session = qs.first()

        if not session:
            # Check if already paused
            paused = StudySession.objects.filter(
                learner=learner,
                status=StudySession.Status.PAUSED,
                is_completed=False
            ).first()
            if paused:
                return paused
            raise ValueError("No active study session to pause.")

        now = timezone.now()
        if session.last_resumed_at:
            delta = int((now - session.last_resumed_at).total_seconds())
            if delta > 0:
                session.accumulated_seconds += delta

        session.status = StudySession.Status.PAUSED
        session.last_resumed_at = None
        session.save(update_fields=['status', 'accumulated_seconds', 'last_resumed_at'])
        return session

    @staticmethod
    def resume_session(learner, session_id=None):
        """Resumes a paused study session."""
        qs = StudySession.objects.filter(
            learner=learner,
            status=StudySession.Status.PAUSED,
            is_completed=False
        )
        if session_id:
            qs = qs.filter(id=session_id)
        session = qs.first()

        if not session:
            # Check if already active
            active = StudySession.objects.filter(
                learner=learner,
                status=StudySession.Status.ACTIVE,
                is_completed=False
            ).first()
            if active:
                return active
            raise ValueError("No paused study session to resume.")

        session.status = StudySession.Status.ACTIVE
        session.last_resumed_at = timezone.now()
        session.save(update_fields=['status', 'last_resumed_at'])
        return session

    @staticmethod
    def end_session(learner, session_id=None, notes=''):
        """Ends the active or paused study session and stores final duration."""
        qs = StudySession.objects.filter(
            learner=learner,
            status__in=[StudySession.Status.ACTIVE, StudySession.Status.PAUSED],
            is_completed=False
        )
        if session_id:
            qs = qs.filter(id=session_id)
        session = qs.first()

        if not session:
            raise ValueError("No active or paused session to end.")

        now = timezone.now()
        if session.status == StudySession.Status.ACTIVE and session.last_resumed_at:
            delta = int((now - session.last_resumed_at).total_seconds())
            if delta > 0:
                session.accumulated_seconds += delta

        total_secs = session.accumulated_seconds
        session.duration_seconds = total_secs
        session.ended_at = now
        session.status = StudySession.Status.COMPLETED
        session.is_completed = True
        session.last_resumed_at = None
        if notes:
            session.notes = notes.strip()
        session.save()

        # Update LearnerProfile total study time
        if hasattr(learner, 'learner_profile'):
            profile = learner.learner_profile
            profile.total_study_time_seconds += total_secs
            profile.save(update_fields=['total_study_time_seconds', 'updated_at'])

        # Record streak activity if >= 5 minutes (300s)
        if total_secs >= 300 and hasattr(learner, 'streak'):
            learner.streak.record_meaningful_activity(
                activity_type='STUDY_SESSION',
                reference_id=session.id
            )

        return session

    @staticmethod
    def log_study_session(learner, duration_seconds: int, session_type: str = 'GENERAL_STUDY', course_id=None, notes=''):
        """Logs a completed study session directly."""
        from instructor_app.models import Course
        course = Course.objects.filter(id=course_id).first() if course_id else None

        duration = max(0, int(duration_seconds or 0))
        now = timezone.now()

        session = StudySession.objects.create(
            learner=learner,
            course=course,
            session_type=session_type,
            status=StudySession.Status.COMPLETED,
            duration_seconds=duration,
            accumulated_seconds=duration,
            started_at=now - timedelta(seconds=duration),
            ended_at=now,
            is_completed=True,
            notes=notes or ''
        )

        if hasattr(learner, 'learner_profile'):
            profile = learner.learner_profile
            profile.total_study_time_seconds += duration
            profile.save(update_fields=['total_study_time_seconds', 'updated_at'])

        if duration >= 300 and hasattr(learner, 'streak'):
            learner.streak.record_meaningful_activity(
                activity_type='STUDY_SESSION',
                reference_id=session.id
            )

        return session

    # ---------------- Study History ----------------

    @staticmethod
    def get_study_history(learner, days=30):
        """
        Gathers daily historical summary of study time, lessons completed,
        tasks completed, and goal completion status for the past `days`.
        """
        from ..models import LessonProgress
        today = timezone.now().date()
        history = []

        for i in range(days):
            target_date = today - timedelta(days=i)

            # Query database records
            lessons_done = LessonProgress.objects.filter(
                learner=learner,
                completed_at__date=target_date,
                is_completed=True
            ).count()

            sessions = StudySession.objects.filter(
                learner=learner,
                started_at__date=target_date
            )
            total_seconds = sum(s.get_duration_seconds() for s in sessions)
            study_minutes = int(total_seconds / 60)

            tasks_done = StudyTask.objects.filter(
                learner=learner,
                completed_at__date=target_date,
                is_completed=True
            ).count()

            goal = DailyStudyGoal.objects.filter(learner=learner, date=target_date).first()
            if goal:
                target_min = goal.target_study_minutes
                target_les = goal.target_lessons
                goal_met = (study_minutes >= target_min and lessons_done >= target_les)
            else:
                target_min = 30
                target_les = 1
                goal_met = (study_minutes >= target_min and lessons_done >= target_les)

            # Only include days that had some activity or goals, or the past 7 days unconditionally
            has_activity = (study_minutes > 0 or lessons_done > 0 or tasks_done > 0 or goal is not None)
            if has_activity or i < 7:
                history.append({
                    'date': target_date.isoformat(),
                    'formatted_date': target_date.strftime('%a, %b %d, %Y'),
                    'is_today': target_date == today,
                    'study_minutes': study_minutes,
                    'lessons_completed': lessons_done,
                    'tasks_completed': tasks_done,
                    'target_study_minutes': target_min,
                    'target_lessons': target_les,
                    'goal_met': goal_met,
                })

        return history
