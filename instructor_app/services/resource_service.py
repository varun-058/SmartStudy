import os
from django.db.models import Q, Sum
from django.core.exceptions import ValidationError
from django.template.defaultfilters import filesizeformat
from instructor_app.models import Course, CourseModule, Lesson, LessonResource
from instructor_app.services.media_service import MediaService
from learner_app.models import Enrollment
from admin_app.models import User


class ResourceService:
    """
    Encapsulates core business logic, permissions, file lifecycle,
    and aggregation queries for Course Resources.
    """

    @classmethod
    def validate_file(cls, uploaded_file):
        """
        Validates file size, extension, dangerous content, and path safety.
        Returns: (is_valid: bool, error_message: str or None)
        """
        return MediaService.validate_uploaded_file(uploaded_file, category='resource')

    @classmethod
    def create_resource(cls, course, title, file, description='', module=None, lesson=None):
        """
        Creates a new course/module/lesson resource record with validation.
        """
        is_valid, err = cls.validate_file(file)
        if not is_valid:
            raise ValidationError(err)

        if not title or not title.strip():
            title = os.path.splitext(file.name)[0]

        # Ensure module belongs to course if provided
        if module and module.course_id != course.id:
            raise ValidationError("The selected module does not belong to this course.")

        # Ensure lesson belongs to module/course if provided
        if lesson:
            if module and lesson.module_id != module.id:
                raise ValidationError("The selected lesson does not belong to the selected module.")
            if not module:
                module = lesson.module
            if lesson.module.course_id != course.id:
                raise ValidationError("The selected lesson does not belong to this course.")

        resource = LessonResource(
            course=course,
            module=module,
            lesson=lesson,
            title=title.strip(),
            description=(description or '').strip(),
            file=file,
            file_name=os.path.basename(file.name),
        )
        resource.full_clean()
        resource.save()
        return resource

    @classmethod
    def update_resource(cls, resource, title=None, description=None, module=None, lesson=None, clear_scope=False, new_file=None):
        """
        Updates resource metadata and safely replaces the uploaded file if provided.
        """
        if title is not None:
            clean_title = title.strip()
            if not clean_title:
                raise ValidationError("Resource title cannot be empty.")
            resource.title = clean_title

        if description is not None:
            resource.description = description.strip()

        if clear_scope:
            resource.module = None
            resource.lesson = None
        else:
            if module is not None:
                if module and module.course_id != resource.course_id:
                    raise ValidationError("The selected module does not belong to this course.")
                resource.module = module
            if lesson is not None:
                if lesson:
                    if resource.module and lesson.module_id != resource.module_id:
                        raise ValidationError("The selected lesson does not belong to the selected module.")
                    resource.module = lesson.module
                    if lesson.module.course_id != resource.course_id:
                        raise ValidationError("The selected lesson does not belong to this course.")
                resource.lesson = lesson

        if new_file:
            is_valid, err = cls.validate_file(new_file)
            if not is_valid:
                raise ValidationError(err)

            # Safely remove old physical file if it exists and path differs
            old_file_path = resource.file.path if (resource.file and os.path.exists(resource.file.path)) else None
            
            resource.file = new_file
            resource.file_name = os.path.basename(new_file.name)
            ext = os.path.splitext(resource.file_name)[1].lower()
            resource.file_type = ext.replace('.', '')
            if hasattr(new_file, 'size'):
                resource.file_size_bytes = new_file.size

            if old_file_path and os.path.exists(old_file_path):
                try:
                    os.remove(old_file_path)
                except Exception:
                    pass

        resource.full_clean()
        resource.save()
        return resource

    @classmethod
    def delete_resource(cls, resource):
        """
        Deletes the resource record and safely purges the physical file from disk.
        """
        file_path = resource.file.path if (resource.file and os.path.exists(resource.file.path)) else None
        resource.delete()
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        return True

    @classmethod
    def get_course_resources(cls, course, search_query=None, file_type=None, module_id=None, lesson_id=None):
        """
        Returns a filtered queryset of resources for a course with related models prefetched.
        """
        qs = LessonResource.objects.filter(
            Q(course=course) | Q(lesson__module__course=course) | Q(module__course=course)
        ).select_related('course', 'module', 'lesson').distinct()

        if search_query:
            q = search_query.strip()
            qs = qs.filter(
                Q(title__icontains=q) |
                Q(description__icontains=q) |
                Q(file_name__icontains=q)
            )

        if file_type and file_type != 'all':
            ft = file_type.lower().strip()
            if ft == 'pdf':
                qs = qs.filter(file_type='pdf')
            elif ft in ('ppt', 'presentation', 'slides'):
                qs = qs.filter(file_type__in=['ppt', 'pptx'])
            elif ft in ('doc', 'document'):
                qs = qs.filter(file_type__in=['doc', 'docx'])
            elif ft in ('xls', 'spreadsheet', 'data'):
                qs = qs.filter(file_type__in=['xls', 'xlsx', 'csv'])
            elif ft in ('zip', 'archive'):
                qs = qs.filter(file_type__in=['zip', 'tar', 'gz', 'rar', '7z'])
            elif ft in ('image', 'img'):
                qs = qs.filter(file_type__in=['png', 'jpg', 'jpeg', 'webp', 'svg', 'gif'])
            elif ft in ('txt', 'notes', 'text'):
                qs = qs.filter(file_type__in=['txt', 'md', 'json'])
            else:
                qs = qs.filter(file_type=ft)

        if module_id:
            try:
                mod_id = int(module_id)
                qs = qs.filter(Q(module_id=mod_id) | Q(lesson__module_id=mod_id))
            except (ValueError, TypeError):
                pass

        if lesson_id:
            try:
                les_id = int(lesson_id)
                qs = qs.filter(lesson_id=les_id)
            except (ValueError, TypeError):
                pass

        return qs.order_by('-created_at')

    @classmethod
    def get_course_resource_stats(cls, course):
        """
        Calculates aggregate statistics for course resources.
        """
        resources = cls.get_course_resources(course)
        total_count = resources.count()
        total_bytes = resources.aggregate(total=Sum('file_size_bytes'))['total'] or 0
        total_downloads = resources.aggregate(total=Sum('download_count'))['total'] or 0

        # Type counts
        pdf_count = resources.filter(file_type='pdf').count()
        slide_count = resources.filter(file_type__in=['ppt', 'pptx']).count()
        doc_count = resources.filter(file_type__in=['doc', 'docx']).count()
        sheet_count = resources.filter(file_type__in=['xls', 'xlsx', 'csv']).count()
        archive_count = resources.filter(file_type__in=['zip', 'tar', 'gz', 'rar', '7z']).count()
        image_count = resources.filter(file_type__in=['png', 'jpg', 'jpeg', 'webp', 'svg', 'gif']).count()
        text_count = resources.filter(file_type__in=['txt', 'md', 'json']).count()
        other_count = max(0, total_count - (pdf_count + slide_count + doc_count + sheet_count + archive_count + image_count + text_count))

        return {
            'total_count': total_count,
            'total_bytes': total_bytes,
            'formatted_size': filesizeformat(total_bytes),
            'total_downloads': total_downloads,
            'pdf_count': pdf_count,
            'slide_count': slide_count,
            'doc_count': doc_count,
            'sheet_count': sheet_count,
            'archive_count': archive_count,
            'image_count': image_count,
            'text_count': text_count,
            'other_count': other_count,
        }

    @classmethod
    def can_access_resource(cls, user, resource):
        """
        Checks if a user is permitted to view or download a resource.
        Authorized users:
        - Superusers or Platform Admins
        - The course instructor
        - Learners actively enrolled in the course
        - Free access courses if learner is authenticated
        """
        if not user or not user.is_authenticated:
            return False

        if user.is_superuser or user.role == User.Role.ADMIN:
            return True

        course = resource.course or (resource.lesson.module.course if resource.lesson else None)
        if not course:
            return False

        if course.instructor_id == user.id:
            return True

        # Check active enrollment
        has_enrollment = Enrollment.objects.filter(
            learner=user,
            course=course,
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.COMPLETED]
        ).exists()

        if has_enrollment:
            return True

        if course.access_type == Course.AccessType.FREE or course.price == 0:
            return True

        return False

    @classmethod
    def can_manage_resource(cls, user, resource):
        """
        Checks if a user has permission to edit or delete a resource.
        Only the course instructor or superuser/admin can manage it.
        """
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or user.role == User.Role.ADMIN:
            return True
        course = resource.course or (resource.lesson.module.course if resource.lesson else None)
        return course and course.instructor_id == user.id
