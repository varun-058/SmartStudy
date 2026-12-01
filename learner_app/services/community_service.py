import uuid
from django.db import models, transaction
from django.utils import timezone
from admin_app.models import User, ContentModerationReport, AuditLog
from instructor_app.models import Course, Lesson
from learner_app.models import (
    Enrollment, Certificate, LessonProgress, Discussion, DiscussionReply, DiscussionVote,
    StudyGroup, StudyGroupMessage, PeerReviewAssignment, PeerReviewSubmission,
    PeerReviewEvaluation, LearnerProfile, LearnerProject
)
from .level_service import LevelService


class CommunityService:
    """
    Central service for Community, Peer Learning, Discussions,
    Study Groups, Certificates, Portfolios, and Content Moderation.
    """

    # =========================================================================
    # 1. COURSE DISCUSSIONS & REPLIES
    # =========================================================================

    @classmethod
    def list_course_discussions(cls, course, lesson=None, search_query=''):
        qs = Discussion.objects.filter(course=course).select_related('author', 'lesson').prefetch_related('replies')
        if lesson:
            qs = qs.filter(lesson=lesson)
        if search_query:
            qs = qs.filter(title__icontains=search_query) | qs.filter(content__icontains=search_query)
        return qs.order_by('-is_solved', '-created_at')

    @classmethod
    @transaction.atomic
    def create_discussion(cls, course, author, title: str, content: str, lesson=None):
        disc = Discussion.objects.create(
            course=course,
            author=author,
            lesson=lesson,
            title=title.strip(),
            content=content.strip()
        )
        return disc

    @classmethod
    @transaction.atomic
    def create_reply(cls, discussion, author, content: str, parent=None):
        is_inst = (author == discussion.course.instructor or author.is_admin_user())
        reply = DiscussionReply.objects.create(
            discussion=discussion,
            author=author,
            parent=parent,
            content=content.strip(),
            is_instructor_answer=is_inst
        )
        # Award participation XP
        LevelService.award_points(
            learner=author,
            points=5,
            transaction_type='DISCUSSION_PARTICIPATION',
            description=f"Replied to discussion: {discussion.title[:40]}",
            reference_id=f"REPLY_{reply.id}"
        )
        return reply

    @classmethod
    @transaction.atomic
    def toggle_vote(cls, user, discussion=None, reply=None):
        """Transaction-safe upvoting for discussions or replies."""
        if discussion:
            existing = DiscussionVote.objects.filter(user=user, discussion=discussion).first()
            if existing:
                existing.delete()
                discussion.upvotes = max(0, discussion.upvotes - 1)
                discussion.save(update_fields=['upvotes'])
                return {'voted': False, 'upvotes': discussion.upvotes}
            else:
                DiscussionVote.objects.create(user=user, discussion=discussion)
                discussion.upvotes += 1
                discussion.save(update_fields=['upvotes'])
                return {'voted': True, 'upvotes': discussion.upvotes}
        elif reply:
            existing = DiscussionVote.objects.filter(user=user, reply=reply).first()
            if existing:
                existing.delete()
                reply.upvotes = max(0, reply.upvotes - 1)
                reply.save(update_fields=['upvotes'])
                return {'voted': False, 'upvotes': reply.upvotes}
            else:
                DiscussionVote.objects.create(user=user, reply=reply)
                reply.upvotes += 1
                reply.save(update_fields=['upvotes'])
                return {'voted': True, 'upvotes': reply.upvotes}
        return {'status': 'error', 'message': 'Missing target'}

    @classmethod
    @transaction.atomic
    def mark_accepted_answer(cls, reply, user):
        """Discussion author or instructor can mark a reply as accepted."""
        disc = reply.discussion
        if user != disc.author and user != disc.course.instructor and not user.is_admin_user():
            return False, "Permission denied"

        # Clear any prior accepted answer in this discussion
        DiscussionReply.objects.filter(discussion=disc, is_accepted_answer=True).update(is_accepted_answer=False)
        reply.is_accepted_answer = True
        reply.save(update_fields=['is_accepted_answer'])
        disc.is_solved = True
        disc.save(update_fields=['is_solved'])

        # Award bonus XP to accepted answer author
        LevelService.award_points(
            learner=reply.author,
            points=25,
            transaction_type='ACCEPTED_ANSWER',
            description=f"Your answer was accepted on: {disc.title[:40]}",
            reference_id=f"ACCEPT_{reply.id}"
        )
        # Notify reply author
        return True, "Accepted answer marked successfully"

    # =========================================================================
    # 2. PEER LEARNING & STUDY GROUPS
    # =========================================================================

    @classmethod
    def list_study_groups(cls, course):
        return StudyGroup.objects.filter(course=course).annotate(member_count=models.Count('members')).order_by('-created_at')

    @classmethod
    @transaction.atomic
    def create_study_group(cls, course, creator, name: str, description: str = '', max_members: int = 10):
        group = StudyGroup.objects.create(
            course=course,
            creator=creator,
            name=name.strip(),
            description=description.strip(),
            max_members=max_members
        )
        group.members.add(creator)
        return group

    @classmethod
    @transaction.atomic
    def join_study_group(cls, group, user):
        if group.members.filter(pk=user.pk).exists():
            return False, "Already a member of this study group"
        if group.members.count() >= group.max_members:
            return False, "Study group is currently full"
        group.members.add(user)
        # Notify creator
        return True, "Joined study group successfully"

    @classmethod
    @transaction.atomic
    def leave_study_group(cls, group, user):
        if not group.members.filter(pk=user.pk).exists():
            return False, "Not a member of this group"
        group.members.remove(user)
        return True, "Left study group successfully"

    @classmethod
    @transaction.atomic
    def post_group_message(cls, group, author, content: str):
        if not group.members.filter(pk=author.pk).exists():
            return None, "Must be a group member to post"
        msg = StudyGroupMessage.objects.create(
            group=group,
            author=author,
            content=content.strip()
        )
        return msg, "Message posted"

    # =========================================================================
    # 3. PEER REVIEW ASSIGNMENTS & EVALUATION
    # =========================================================================

    @classmethod
    @transaction.atomic
    def submit_peer_work(cls, assignment: PeerReviewAssignment, author, content: str, attachment_url: str = ''):
        """Learner submits work for peer review, automatically assigning eligible peers."""
        submission, _ = PeerReviewSubmission.objects.get_or_create(
            assignment=assignment,
            author=author,
            defaults={'content': content.strip(), 'attachment_url': attachment_url.strip()}
        )
        submission.content = content.strip()
        submission.attachment_url = attachment_url.strip()
        submission.save()

        # Find eligible peers enrolled in the same course (excluding author), randomized
        peer_ids = list(
            Enrollment.objects.filter(course=assignment.course)
            .exclude(learner=author)
            .values_list('learner_id', flat=True)
            .distinct()
            .order_by('?')[:assignment.reviews_required_per_student]
        )

        for pid in peer_ids:
            peer_user = User.objects.get(id=pid)
            eval_record, _ = PeerReviewEvaluation.objects.get_or_create(
                submission=submission,
                reviewer=peer_user,
                defaults={'status': PeerReviewEvaluation.Status.ASSIGNED}
            )

        return submission

    @classmethod
    @transaction.atomic
    def submit_peer_evaluation(cls, submission: PeerReviewSubmission, reviewer, score: int, feedback: str, rubric_scores: dict = None):
        """Eligible peer evaluates work according to rubric."""
        if reviewer == submission.author:
            return False, "Learners cannot review their own submissions"

        eval_record, _ = PeerReviewEvaluation.objects.get_or_create(
            submission=submission,
            reviewer=reviewer
        )
        eval_record.score = max(0, min(100, int(score)))
        eval_record.feedback_text = feedback.strip()
        eval_record.rubric_scores = rubric_scores or {}
        eval_record.status = PeerReviewEvaluation.Status.COMPLETED
        eval_record.completed_at = timezone.now()
        eval_record.save()

        # Award points for providing helpful peer review
        LevelService.award_points(
            learner=reviewer,
            points=20,
            transaction_type='PEER_REVIEW_COMPLETED',
            description=f"Completed peer review for: {submission.assignment.title}",
            reference_id=f"PEER_EVAL_{eval_record.id}"
        )

        return True, "Peer review submitted successfully"

    # =========================================================================
    # 4. CERTIFICATES OF COMPLETION
    # =========================================================================

    @classmethod
    @transaction.atomic
    def issue_course_certificate(cls, learner, course, grade: float = 100.0):
        """
        Awards verified certificate upon satisfied completion requirements.
        Prevents duplicate certificate issuance.
        """
        # Verify enrollment exists and course is active
        enrollment = Enrollment.objects.filter(learner=learner, course=course).first()
        if not enrollment:
            return None, "Learner is not enrolled in this course"

        total_lessons = course.total_lessons(published_only=True)
        if total_lessons == 0 and not enrollment.completed:
            return None, "Course has no published lessons"

        if not enrollment.completed:
            completed_lessons = LessonProgress.objects.filter(
                learner=learner,
                lesson__module__course=course,
                lesson__is_published=True,
                is_completed=True
            ).count()

            if completed_lessons < total_lessons:
                return None, f"Course completion criteria not satisfied ({completed_lessons}/{total_lessons} lessons completed)"

            enrollment.completed = True
            enrollment.status = Enrollment.Status.COMPLETED
            enrollment.progress_percentage = 100.0
            enrollment.completed_at = timezone.now()
            enrollment.save(update_fields=['completed', 'status', 'progress_percentage', 'completed_at'])

        cert, created = Certificate.objects.get_or_create(
            learner=learner,
            course=course,
            defaults={
                'certificate_code': f"SS-{uuid.uuid4().hex[:10].upper()}",
                'grade_percentage': round(grade, 1),
                'is_revoked': False
            }
        )

        return cert, "Certificate issued successfully"

    @classmethod
    def verify_certificate(cls, certificate_code: str):
        """Public certificate verification lookup."""
        if not certificate_code or not str(certificate_code).strip():
            return {'valid': False, 'message': 'Please provide a certificate number.'}

        clean_code = str(certificate_code).strip()
        cert = (
            Certificate.objects.filter(certificate_code__iexact=clean_code)
            .select_related('learner', 'course', 'course__instructor')
            .first()
        )
        if not cert:
            return {'valid': False, 'message': f"Certificate '{clean_code}' was not found in our verification registry."}
        if cert.is_revoked:
            return {
                'valid': False,
                'is_revoked': True,
                'certificate_code': cert.certificate_code,
                'learner_name': cert.learner.get_full_display_name(),
                'course_title': cert.course.title,
                'instructor_name': cert.course.instructor.get_full_display_name() if cert.course.instructor else 'SmartStudy Instructor',
                'issued_at': cert.issued_at.strftime('%B %d, %Y'),
                'revoked_at': cert.revoked_at.strftime('%B %d, %Y') if cert.revoked_at else None,
                'revocation_reason': cert.revocation_reason or 'Policy violation or academic review',
                'message': 'This certificate has been revoked by platform administrators.'
            }
        return {
            'valid': True,
            'is_revoked': False,
            'certificate_code': cert.certificate_code,
            'learner_name': cert.learner.get_full_display_name(),
            'course_title': cert.course.title,
            'instructor_name': cert.course.instructor.get_full_display_name() if cert.course.instructor else 'SmartStudy Instructor',
            'issued_at': cert.issued_at.strftime('%B %d, %Y'),
            'grade_percentage': cert.grade_percentage,
            'verification_url': f"/certificates/verify/{cert.certificate_code}/"
        }

    # =========================================================================
    # 5. CONTENT & USER MODERATION
    # =========================================================================

    @classmethod
    @transaction.atomic
    def submit_moderation_report(cls, reported_by, content_type_name: str, content_id: int, reason: str):
        report = ContentModerationReport.objects.create(
            reported_by=reported_by,
            content_type_name=content_type_name.strip(),
            content_id=content_id,
            reason=reason.strip(),
            status=ContentModerationReport.Status.PENDING
        )
        AuditLog.objects.create(
            actor=reported_by,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Report #{report.id} on {content_type_name} #{content_id}",
            details=f"Reason: {reason[:100]}"
        )
        return report

    @classmethod
    @transaction.atomic
    def resolve_moderation_report(cls, report: ContentModerationReport, reviewer, status: str, resolution_notes: str = ''):
        report.status = status
        report.reviewed_by = reviewer
        report.resolution_notes = resolution_notes.strip()
        report.save()

        AuditLog.objects.create(
            actor=reviewer,
            action=AuditLog.Action.MODERATION_ACTION,
            target_repr=f"Report #{report.id} resolved as {status}",
            details=resolution_notes
        )
        return report
