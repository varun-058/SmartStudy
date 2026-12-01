from django.db.models import Avg, Count, Q
from instructor_app.models import Exercise
from learner_app.models import ExerciseAttempt


class AdaptiveLearningService:
    """
    Performance-based adaptive difficulty recommendation service.
    Analyzes multiple performance dimensions:
    - Accuracy rate
    - Consecutive errors (requires >= 2 errors to recommend easier; never adjusts on a single failure)
    - Hint usage frequency
    - Response time
    - Topic / module mastery
    """

    @classmethod
    def recommend_next_activity(cls, learner, current_exercise: Exercise, course=None) -> dict:
        target_course = course or (current_exercise.course if current_exercise else None)
        if not target_course and current_exercise and current_exercise.lesson:
            target_course = current_exercise.lesson.module.course

        # 1. Fetch recent attempts by this learner
        attempts_qs = ExerciseAttempt.objects.filter(learner=learner)
        if target_course:
            attempts_qs = attempts_qs.filter(exercise__course=target_course)
        recent_attempts = list(attempts_qs.order_by('-created_at')[:8])

        total_recent = len(recent_attempts)
        if total_recent == 0:
            return {
                'recommended_difficulty': current_exercise.difficulty if current_exercise else Exercise.Difficulty.MEDIUM,
                'recommendation_type': 'REINFORCE',
                'reason': "Welcome! Start with foundational practice to calibrate your skill baseline.",
                'suggested_exercise_id': None,
                'suggested_exercise_title': None,
                'signals': {
                    'accuracy_rate': 0.0,
                    'consecutive_errors': 0,
                    'avg_hints_used': 0.0,
                    'avg_response_time': 0.0,
                    'topic_mastery_pct': 0.0
                }
            }

        correct_count = sum(1 for a in recent_attempts if a.is_correct)
        accuracy_rate = round(correct_count / total_recent, 2)
        avg_hints = round(sum(a.hints_viewed for a in recent_attempts) / total_recent, 1)
        avg_time = round(sum(a.response_time_seconds for a in recent_attempts) / total_recent, 1)

        # Count consecutive errors from the most recent attempt backwards
        consecutive_errors = 0
        for att in recent_attempts:
            if not att.is_correct:
                consecutive_errors += 1
            else:
                break

        # Calculate module/topic mastery
        topic_mastery_pct = 0.0
        if current_exercise and current_exercise.module:
            total_module_exercises = current_exercise.module.exercises.count()
            if total_module_exercises > 0:
                passed_ids = set(
                    ExerciseAttempt.objects.filter(
                        learner=learner,
                        exercise__module=current_exercise.module,
                        is_correct=True
                    ).values_list('exercise_id', flat=True)
                )
                topic_mastery_pct = round((len(passed_ids) / total_module_exercises) * 100, 1)

        # Current difficulty index (0: EASY, 1: MEDIUM, 2: HARD)
        curr_diff = current_exercise.difficulty if current_exercise else Exercise.Difficulty.MEDIUM
        diff_order = [Exercise.Difficulty.EASY, Exercise.Difficulty.MEDIUM, Exercise.Difficulty.HARD]
        curr_idx = diff_order.index(curr_diff) if curr_diff in diff_order else 1

        rec_type = 'REINFORCE'
        reason = ""
        target_diff = curr_diff

        # RULE: Never make difficulty decisions based on a single incorrect answer alone!
        if consecutive_errors == 1 and total_recent >= 2 and accuracy_rate >= 0.5:
            rec_type = 'REINFORCE'
            target_diff = curr_diff
            reason = "A single misstep is a natural part of learning. Solidify the concept with another problem at this level."

        # RULE: Recommend EASIER if consecutive errors >= 2, or accuracy < 40% with hints >= 2.5
        elif consecutive_errors >= 2 or (total_recent >= 3 and accuracy_rate < 0.4) or (avg_hints >= 3.0 and accuracy_rate < 0.5):
            rec_type = 'REMEDIATE'
            new_idx = max(0, curr_idx - 1)
            target_diff = diff_order[new_idx]
            reason = f"Multiple recent attempts encountered hurdles ({consecutive_errors} consecutive misses). Stepping back to {target_diff} to rebuild foundational confidence."

        # RULE: Recommend HARDER if accuracy >= 85%, 0 recent errors, and minimal hints used
        elif total_recent >= 3 and accuracy_rate >= 0.85 and consecutive_errors == 0 and avg_hints < 1.0:
            rec_type = 'ADVANCE'
            new_idx = min(len(diff_order) - 1, curr_idx + 1)
            target_diff = diff_order[new_idx]
            reason = f"Outstanding mastery! You solved recent challenges with {int(accuracy_rate * 100)}% accuracy and minimal hints. Leveling up to {target_diff}."

        else:
            rec_type = 'REINFORCE'
            target_diff = curr_diff
            reason = f"Steady progress. Continue reinforcing key skills with {target_diff} level challenges."

        # 2. Find suggested exercise matching target difficulty
        suggested_ex = None
        if current_exercise and current_exercise.module:
            passed_ex_ids = ExerciseAttempt.objects.filter(
                learner=learner, is_correct=True
            ).values_list('exercise_id', flat=True)

            candidate_qs = current_exercise.module.exercises.exclude(id=current_exercise.id).exclude(id__in=passed_ex_ids)
            suggested_ex = candidate_qs.filter(difficulty=target_diff).first()
            if not suggested_ex and target_course:
                suggested_ex = target_course.exercises.exclude(id=current_exercise.id).exclude(id__in=passed_ex_ids).filter(difficulty=target_diff).first()

        return {
            'recommended_difficulty': target_diff,
            'recommendation_type': rec_type,
            'reason': reason,
            'suggested_exercise_id': suggested_ex.id if suggested_ex else None,
            'suggested_exercise_title': suggested_ex.title if suggested_ex else None,
            'signals': {
                'accuracy_rate': accuracy_rate,
                'consecutive_errors': consecutive_errors,
                'avg_hints_used': avg_hints,
                'avg_response_time': avg_time,
                'topic_mastery_pct': topic_mastery_pct
            }
        }
