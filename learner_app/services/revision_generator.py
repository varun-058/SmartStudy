from datetime import timedelta
from django.utils import timezone
from ..models import RevisionItem, RevisionSchedule, RevisionCard
from instructor_app.models import Exercise


class AutomaticRevisionGenerator:
    """
    Automated Revision Creation Service.
    
    Principles:
    - Extracts structured revision items only from validated course lessons,
      learning activities, and instructor-configured questions.
    - Respects instructor revision eligibility toggles (is_revision_eligible).
    - Avoids generating meaningless flashcards from arbitrary binary/video uploads.
    - Idempotent and duplicate-safe using get_or_create.
    """

    @staticmethod
    def create_revision_items_from_lesson(lesson, learner=None):
        """
        Creates RevisionItem records from a completed lesson:
        1. Concept-level recall item based on lesson title and intro challenge/summary.
        2. Exercise-level revision items for each eligible attached practice exercise.
        3. If learner is provided, automatically schedules initial reviews.
        """
        if not getattr(lesson, 'is_revision_eligible', True):
            return []

        course = lesson.module.course
        module = lesson.module
        created_items = []

        # 1. Lesson Concept Revision Item
        concept_title = f"Concept: {lesson.title}"
        concept_prompt = lesson.intro_challenge_prompt or f"Explain the core concept and purpose of {lesson.title}."
        concept_answer = (
            lesson.intro_challenge_expected_answer
            or lesson.summary_takeaways
            or f"Key concepts and engineering patterns taught in '{lesson.title}'."
        )

        concept_item, _ = RevisionItem.objects.get_or_create(
            course=course,
            lesson=lesson,
            origin_type=RevisionItem.OriginType.LESSON,
            title=concept_title,
            defaults={
                'module': module,
                'item_type': RevisionItem.ItemType.SHORT_ANSWER,
                'prompt': concept_prompt,
                'answer': concept_answer,
                'code_snippet': lesson.intro_challenge_code or '',
                'difficulty': 'MEDIUM',
                'topic_tag': module.title[:100],
                'is_active': True,
            }
        )
        created_items.append(concept_item)

        # 2. Activity / Exercise Revision Items
        exercises = lesson.exercises.filter(is_revision_eligible=True)
        for ex in exercises:
            # Map exercise activity type to revision item type
            if ex.activity_type == Exercise.ActivityType.MCQ:
                rev_type = RevisionItem.ItemType.MCQ
            elif ex.activity_type in (Exercise.ActivityType.DEBUG_ERROR, Exercise.ActivityType.FIND_ERROR):
                rev_type = RevisionItem.ItemType.DEBUG_ERROR
            elif ex.activity_type == Exercise.ActivityType.PREDICT_OUTPUT:
                rev_type = RevisionItem.ItemType.PREDICT_OUTPUT
            elif ex.activity_type == Exercise.ActivityType.EXPLAIN_ANSWER:
                rev_type = RevisionItem.ItemType.EXPLAIN_ANSWER
            else:
                rev_type = RevisionItem.ItemType.FLASHCARD

            ex_answer = ex.correct_answer or ex.solution_code or ex.correct_reasoning or "Consult canonical lesson explanation."
            
            ex_item, _ = RevisionItem.objects.get_or_create(
                course=course,
                lesson=lesson,
                exercise=ex,
                origin_type=RevisionItem.OriginType.EXERCISE,
                title=f"Practice: {ex.title}",
                defaults={
                    'module': module,
                    'item_type': rev_type,
                    'prompt': ex.prompt,
                    'answer': ex_answer,
                    'options_json': ex.options_json or '[]',
                    'code_snippet': ex.starter_code or ex.flawed_solution or '',
                    'difficulty': ex.difficulty or 'MEDIUM',
                    'topic_tag': module.title[:100],
                    'is_active': True,
                }
            )
            created_items.append(ex_item)

        # 3. Schedule for Learner if specified
        if learner:
            today = timezone.now().date()
            for item in created_items:
                # Create or get personalized RevisionSchedule
                RevisionSchedule.objects.get_or_create(
                    learner=learner,
                    revision_item=item,
                    defaults={
                        'state': RevisionSchedule.State.NEW,
                        'interval_days': 1,
                        'ease_factor': 2.50,
                        'next_review_date': today + timedelta(days=1),
                    }
                )
                # Synchronize legacy RevisionCard
                RevisionCard.objects.get_or_create(
                    learner=learner,
                    course=course,
                    concept_title=item.title,
                    defaults={
                        'prompt_question': item.prompt,
                        'expected_answer': item.answer,
                        'code_snippet': item.code_snippet,
                        'state': RevisionCard.State.NEW,
                        'interval_days': 1,
                        'ease_factor': 2.50,
                        'next_review_date': today + timedelta(days=1),
                    }
                )

        return created_items
