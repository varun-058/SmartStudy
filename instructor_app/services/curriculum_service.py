from django.db import transaction
from instructor_app.models import (
    Course, CourseModule, Lesson, LessonResource, Exercise, ExerciseTestCase, ModuleAssessment
)

class CurriculumService:
    @classmethod
    def validate_course_curriculum(cls, course: Course):
        """
        Validates curriculum readiness before submission for approval.
        Returns: (is_valid: bool, issues: list[str])
        """
        issues = []
        modules = course.modules.prefetch_related('lessons__exercises').all()
        
        if not modules.exists():
            issues.append("The course must contain at least one module / section.")
            return False, issues
            
        total_lessons = sum(m.lessons.count() for m in modules)
        if total_lessons == 0:
            issues.append("The course must contain at least one lesson before submitting for review.")
            
        for module in modules:
            if not module.lessons.exists():
                issues.append(f"Module '{module.title}' has no lessons.")
            for lesson in module.lessons.all():
                if not lesson.content and not lesson.video_url and not lesson.video_file:
                    issues.append(f"Lesson '{lesson.title}' has neither explanation content nor video.")
                    
        return len(issues) == 0, issues

    @classmethod
    def get_publishing_checklist(cls, course: Course):
        """
        Evaluates course readiness against publishing requirements.
        Returns: dict with items, can_publish, missing_count, completed_count, total_count.
        """
        modules = list(course.modules.prefetch_related('lessons').all())
        total_lessons = sum(len(m.lessons.all()) for m in modules)

        # Check that all lessons have explanation content or video
        all_lessons_have_content = True
        lessons_missing_content = []
        for m in modules:
            for l in m.lessons.all():
                if not l.content and not l.video_url and not l.video_file:
                    all_lessons_have_content = False
                    lessons_missing_content.append(l.title)

        items = [
            {
                'key': 'title',
                'label': 'Course title provided',
                'is_met': bool(course.title and course.title.strip()),
                'help_text': 'A clear, descriptive course title is required.'
            },
            {
                'key': 'description',
                'label': 'Course description written',
                'is_met': bool(course.description and course.description.strip()),
                'help_text': 'Provide a summary and overview of what students will learn.'
            },
            {
                'key': 'thumbnail',
                'label': 'Course thumbnail uploaded',
                'is_met': bool(course.thumbnail),
                'help_text': 'Upload a cover image for the course card and landing page.'
            },
            {
                'key': 'category',
                'label': 'Course category selected',
                'is_met': bool(course.category_id),
                'help_text': 'Assign the course to a topic category.'
            },
            {
                'key': 'modules',
                'label': 'At least one module / section',
                'is_met': len(modules) > 0,
                'help_text': f"{len(modules)} module{'s' if len(modules) != 1 else ''} created."
            },
            {
                'key': 'lessons',
                'label': 'At least one lesson created',
                'is_met': total_lessons > 0,
                'help_text': f"{total_lessons} lesson{'s' if total_lessons != 1 else ''} created."
            },
            {
                'key': 'lesson_content',
                'label': 'All lessons have learning materials',
                'is_met': total_lessons > 0 and all_lessons_have_content,
                'help_text': 'All lessons have video or written explanation.' if (total_lessons > 0 and all_lessons_have_content) else (f"Missing content in: {', '.join(lessons_missing_content[:3])}" if lessons_missing_content else "No lessons created yet.")
            },
        ]

        completed_count = sum(1 for i in items if i['is_met'])
        can_publish = (completed_count == len(items))

        return {
            'items': items,
            'can_publish': can_publish,
            'missing_count': len(items) - completed_count,
            'completed_count': completed_count,
            'total_count': len(items),
        }

    @classmethod
    @transaction.atomic
    def duplicate_lesson_tree(cls, lesson: Lesson, target_module=None):
        """
        Duplicates a single lesson along with its exercises, test cases, and resources.
        """
        module = target_module or lesson.module
        new_order = module.lessons.count() + 1
        
        new_lesson = Lesson.objects.create(
            module=module,
            title=f"{lesson.title} (Copy)",
            lesson_type=lesson.lesson_type,
            order=new_order,
            intro_challenge_enabled=lesson.intro_challenge_enabled,
            intro_challenge_prompt=lesson.intro_challenge_prompt,
            intro_challenge_code=lesson.intro_challenge_code,
            intro_challenge_expected_answer=lesson.intro_challenge_expected_answer,
            content=lesson.content,
            video_url=lesson.video_url,
            video_file=lesson.video_file,
            summary_takeaways=lesson.summary_takeaways,
            estimated_duration_minutes=lesson.estimated_duration_minutes,
        )
        
        # Duplicate exercises & test cases
        for ex in lesson.exercises.prefetch_related('test_cases').all():
            new_ex = Exercise.objects.create(
                lesson=new_lesson,
                title=ex.title,
                activity_type=ex.activity_type,
                difficulty=ex.difficulty,
                prompt=ex.prompt,
                points=ex.points,
                starter_code=ex.starter_code,
                solution_code=ex.solution_code,
                programming_language=ex.programming_language,
                options_json=ex.options_json,
                correct_answer=ex.correct_answer,
                hint_1=ex.hint_1,
                hint_2=ex.hint_2,
                hint_3=ex.hint_3,
                worked_example=ex.worked_example,
                complete_explanation=ex.complete_explanation,
                rubric_keywords=ex.rubric_keywords,
                order=ex.order,
            )
            for tc in ex.test_cases.all():
                ExerciseTestCase.objects.create(
                    exercise=new_ex,
                    input_data=tc.input_data,
                    expected_output=tc.expected_output,
                    is_hidden=tc.is_hidden,
                )
                
        # Duplicate lesson resources
        for res in lesson.resources.all():
            LessonResource.objects.create(
                lesson=new_lesson,
                title=res.title,
                file=res.file,
                file_name=res.file_name,
                file_type=res.file_type,
                file_size_bytes=res.file_size_bytes,
            )
            
        return new_lesson

    @classmethod
    @transaction.atomic
    def duplicate_module_tree(cls, module: CourseModule):
        """
        Duplicates an entire module including all its lessons, exercises, resources, and assessment.
        """
        course = module.course
        new_order = course.modules.count() + 1
        
        new_module = CourseModule.objects.create(
            course=course,
            title=f"{module.title} (Copy)",
            description=module.description,
            order=new_order,
        )
        
        # Duplicate all lessons
        for lesson in module.lessons.all():
            cls.duplicate_lesson_tree(lesson, target_module=new_module)
            
        # Duplicate assessment if exists
        if hasattr(module, 'assessment') and module.assessment:
            ModuleAssessment.objects.create(
                module=new_module,
                title=f"{module.assessment.title} (Copy)",
                instructions=module.assessment.instructions,
                passing_percentage=module.assessment.passing_percentage,
                time_limit_minutes=module.assessment.time_limit_minutes,
                is_active=module.assessment.is_active,
            )
            
        return new_module
