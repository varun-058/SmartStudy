import json
import re
from instructor_app.models import Exercise
from .code_sandbox import execute_python_code_safely
from .rubric_evaluator import evaluate_explanation_with_rubric


class PracticeEvaluator:
    """
    Central evaluation engine for all 13 SmartStudy learning activity types.
    Handles automatic evaluation, test case execution, rubric scoring,
    and returns a structured evaluation package.
    """

    @classmethod
    def evaluate_submission(cls, exercise: Exercise, submitted_data: dict) -> dict:
        activity_type = exercise.activity_type
        submitted_code = submitted_data.get('code', '')
        submitted_answer = submitted_data.get('answer', '').strip()
        hints_viewed = int(submitted_data.get('hints_viewed', 0) or 0)

        is_correct = False
        score = 0
        feedback = ""
        stdout = ""
        stderr = ""
        test_case_results = []
        rubric_breakdown = {}
        status = 'EVALUATED'

        # 1. Programming Exercises (CODE / CODE_RUN)
        if activity_type in (Exercise.ActivityType.CODE_RUN, 'CODE'):
            test_cases = exercise.test_cases.all()
            if not test_cases.exists():
                exec_res = execute_python_code_safely(
                    submitted_code,
                    timeout_seconds=exercise.time_limit_seconds,
                    memory_limit_mb=exercise.memory_limit_mb
                )
                stdout = exec_res.get('stdout', '')
                stderr = exec_res.get('stderr', '')
                is_correct = exec_res.get('success', False) and not exec_res.get('timed_out', False)
                feedback = "Code ran successfully!" if is_correct else (stderr or "Execution failed.")
                score = exercise.points if is_correct else 0
                test_case_results.append({
                    'test_id': 0,
                    'input': '',
                    'expected': '',
                    'actual': stdout,
                    'passed': is_correct,
                    'is_hidden': False,
                    'error': stderr
                })
            else:
                all_passed = True
                for idx, tc in enumerate(test_cases, start=1):
                    exec_res = execute_python_code_safely(
                        submitted_code,
                        stdin_data=tc.input_data,
                        timeout_seconds=exercise.time_limit_seconds,
                        memory_limit_mb=exercise.memory_limit_mb
                    )
                    actual_out = (exec_res.get('stdout') or '').strip()
                    expected_out = (tc.expected_output or '').strip()
                    passed = (actual_out == expected_out) and exec_res.get('success', False)

                    if not passed:
                        all_passed = False

                    # For hidden tests, do not reveal actual expected output
                    test_case_results.append({
                        'test_id': idx,
                        'input': tc.input_data if not tc.is_hidden else '[Hidden Test Input]',
                        'expected': expected_out if not tc.is_hidden else '[Hidden Test Output]',
                        'actual': actual_out if not tc.is_hidden else ('Passed' if passed else 'Failed'),
                        'passed': passed,
                        'is_hidden': tc.is_hidden,
                        'error': exec_res.get('stderr', '') if not tc.is_hidden else ''
                    })

                is_correct = all_passed
                passed_count = sum(1 for t in test_case_results if t['passed'])
                total_count = len(test_case_results)
                score = round((passed_count / total_count) * exercise.points) if total_count > 0 else 0
                if is_correct:
                    feedback = f"All {total_count} test cases passed! Clean execution."
                else:
                    feedback = f"Passed {passed_count} of {total_count} test cases. Review failing inputs or edge cases."

        # 2. Explain Your Answer (Structured 5-Part Rubric)
        elif activity_type == Exercise.ActivityType.EXPLAIN_ANSWER:
            explain_payload = {
                'mistake_identified': submitted_data.get('mistake_identified', ''),
                'problem_explanation': submitted_answer or submitted_data.get('problem_explanation', ''),
                'corrected_solution': submitted_data.get('corrected_solution', ''),
            }
            rubric_res = evaluate_explanation_with_rubric(explain_payload, exercise)
            is_correct = rubric_res['is_correct']
            score = rubric_res['score']
            feedback = rubric_res['feedback']
            rubric_breakdown = rubric_res['rubric_breakdown']
            status = 'PENDING_REVIEW' if not is_correct else 'EVALUATED'

        # 3. Multiple Choice Questions
        elif activity_type == Exercise.ActivityType.MCQ:
            is_correct = (submitted_answer.lower() == exercise.correct_answer.strip().lower())
            score = exercise.points if is_correct else 0
            feedback = "Correct! Well chosen." if is_correct else "Incorrect choice. Re-read the options carefully."

        # 4. True / False
        elif activity_type == Exercise.ActivityType.TRUE_FALSE:
            sub_norm = 'true' if submitted_answer.lower() in ('true', 't', '1', 'yes') else 'false'
            exp_norm = 'true' if exercise.correct_answer.strip().lower() in ('true', 't', '1', 'yes') else 'false'
            is_correct = (sub_norm == exp_norm)
            score = exercise.points if is_correct else 0
            feedback = "Correct!" if is_correct else f"Incorrect. The statement is actually {exp_norm.capitalize()}."

        # 5. Short Answer
        elif activity_type == Exercise.ActivityType.SHORT_ANSWER:
            # Check against semicolon or comma separated accepted synonyms in correct_answer
            accepted_answers = [a.strip().lower() for a in re.split(r'[,;]', exercise.correct_answer) if a.strip()]
            sub_clean = submitted_answer.strip().lower()
            is_correct = (sub_clean in accepted_answers) if accepted_answers else (sub_clean == exercise.correct_answer.strip().lower())
            score = exercise.points if is_correct else 0
            feedback = "Correct short answer!" if is_correct else "Not quite right. Check spelling and terminology."

        # 6. Fill in the Blanks
        elif activity_type == Exercise.ActivityType.FILL_BLANKS:
            sub_clean = re.sub(r'\s+', ' ', submitted_answer).strip().lower()
            exp_clean = re.sub(r'\s+', ' ', exercise.correct_answer).strip().lower()
            is_correct = (sub_clean == exp_clean)
            score = exercise.points if is_correct else 0
            feedback = "Blanks accurately filled!" if is_correct else "One or more blanks are incorrect. Try again."

        # 7. Code Output Prediction
        elif activity_type == Exercise.ActivityType.PREDICT_OUTPUT:
            sub_clean = "\n".join(line.rstrip() for line in submitted_answer.strip().splitlines())
            exp_clean = "\n".join(line.rstrip() for line in exercise.correct_answer.strip().splitlines())
            is_correct = (sub_clean.lower() == exp_clean.lower())
            score = exercise.points if is_correct else 0
            feedback = "Prediction exact! You traced the program flow accurately." if is_correct else "Output prediction differed from actual runtime output."

        # 8. Find & Fix / Debugging Exercises
        elif activity_type in (Exercise.ActivityType.FIND_ERROR, Exercise.ActivityType.DEBUG_ERROR):
            # Check if learner submitted line number, error description, or corrected code
            sub_clean = submitted_answer.strip().lower()
            exp_clean = exercise.correct_answer.strip().lower()
            is_correct = (exp_clean in sub_clean or sub_clean == exp_clean)
            score = exercise.points if is_correct else 0
            feedback = "Bug successfully located and fixed!" if is_correct else "The identified error or fix is not correct."

        # 9. Matching Pairs
        elif activity_type == Exercise.ActivityType.MATCHING:
            is_correct = False
            try:
                sub_dict = json.loads(submitted_answer) if submitted_answer.startswith('{') else dict(item.split('=') for item in submitted_answer.split(';') if '=' in item)
                pairs = json.loads(exercise.options_json or '[]')
                all_match = True
                for p in pairs:
                    l = str(p.get('left')).strip()
                    r = str(p.get('right')).strip().lower()
                    if str(sub_dict.get(l, '')).strip().lower() != r:
                        all_match = False
                        break
                is_correct = all_match and len(pairs) > 0
            except Exception:
                is_correct = False
            score = exercise.points if is_correct else 0
            feedback = "All pairs correctly matched!" if is_correct else "Some pairs are mismatched. Try again."

        # 10. Order Steps
        elif activity_type == Exercise.ActivityType.ORDER_STEPS:
            is_correct = False
            try:
                sub_list = json.loads(submitted_answer) if submitted_answer.startswith('[') else [s.strip() for s in submitted_answer.split(',') if s.strip()]
                correct_list = json.loads(exercise.options_json or '[]')
                is_correct = ([str(x).strip().lower() for x in sub_list] == [str(x).strip().lower() for x in correct_list]) and len(correct_list) > 0
            except Exception:
                is_correct = False
            score = exercise.points if is_correct else 0
            feedback = "Correct sequence! The steps are in exact chronological order." if is_correct else "The sequence is not in the correct order."

        # 11. Scenario-Based Question
        elif activity_type == Exercise.ActivityType.SCENARIO:
            is_correct = (submitted_answer.lower() == exercise.correct_answer.strip().lower())
            score = exercise.points if is_correct else 0
            feedback = "Sound scenario decision! Matches professional best practices." if is_correct else "This decision carries unintended trade-offs. Review the context."

        # 12. Case Study Analysis
        elif activity_type == Exercise.ActivityType.CASE_STUDY:
            # Case studies combine scenario judgment and depth
            is_correct = (submitted_answer.lower() == exercise.correct_answer.strip().lower()) or (len(submitted_answer.split()) >= 15 and exercise.correct_answer.strip().lower() in submitted_answer.lower())
            score = exercise.points if is_correct else round(exercise.points * 0.5)
            feedback = "Comprehensive case study evaluation submitted." if is_correct else "Case analysis submitted. Pending instructor review for nuanced credit."
            status = 'PENDING_REVIEW'

        # 13. Initial Challenge
        elif activity_type == Exercise.ActivityType.INITIAL_CHALLENGE:
            is_correct = (submitted_answer.lower() == exercise.correct_answer.strip().lower())
            score = exercise.points if is_correct else round(exercise.points * 0.3)  # Partial credit for initial intuition
            feedback = "Initial prediction recorded! Review the lecture explanation to solidify your understanding."

        # Fallback
        else:
            is_correct = (submitted_answer.lower() == exercise.correct_answer.strip().lower())
            score = exercise.points if is_correct else 0
            feedback = "Answer submitted."

        # Apply hint penalty: if learner used 3 or more hints, deduct minor points (minimum 50% credit if correct)
        if is_correct and hints_viewed >= 3:
            deduction = min(round(exercise.points * 0.2), score // 2)
            score = max(score - deduction, 1)

        return {
            'is_correct': is_correct,
            'score': score,
            'feedback': feedback,
            'stdout': stdout,
            'stderr': stderr,
            'test_case_results': test_case_results,
            'rubric_breakdown': rubric_breakdown,
            'status': status
        }
