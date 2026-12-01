import re


def evaluate_explanation_with_rubric(submission_data, exercise) -> dict:
    """
    Evaluates learner's 'Explain Your Answer' submission across the 5 configurable rubric dimensions:
    1. Accuracy (adherence to domain principles and technical truth).
    2. Concept Understanding (proper usage of relevant concepts / keywords).
    3. Clarity (well-structured, coherent sentences and causal reasoning).
    4. Identification of Mistakes (pinpointing the flawed logic/bugs in flawed_solution).
    5. Quality of Correction (providing an effective corrected solution/code).

    Returns a deterministic breakdown and emphasizes that automated heuristic
    evaluation provides formative guidance and does not replace human instructor review.
    """
    # Accept either dict with distinct fields or single string
    if isinstance(submission_data, dict):
        mistake_text = submission_data.get('mistake_identified', '').strip()
        explanation_text = submission_data.get('problem_explanation', '').strip()
        correction_text = submission_data.get('corrected_solution', '').strip()
        combined_text = f"{mistake_text} {explanation_text} {correction_text}".strip().lower()
    else:
        mistake_text = ""
        explanation_text = str(submission_data).strip()
        correction_text = ""
        combined_text = explanation_text.lower()

    max_points = exercise.points or 10

    # Configurable weights (default sum = 100)
    w_acc = getattr(exercise, 'rubric_accuracy_weight', 20) or 20
    w_con = getattr(exercise, 'rubric_concept_weight', 20) or 20
    w_cla = getattr(exercise, 'rubric_clarity_weight', 20) or 20
    w_mis = getattr(exercise, 'rubric_mistake_id_weight', 20) or 20
    w_cor = getattr(exercise, 'rubric_correction_weight', 20) or 20
    total_weights = max(w_acc + w_con + w_cla + w_mis + w_cor, 1)

    # 1. Concept Understanding: Check required keywords
    raw_keywords = [k.strip().lower() for k in (exercise.rubric_keywords or '').split(',') if k.strip()]
    matched_keywords = []
    missing_keywords = []
    for kw in raw_keywords:
        if re.search(r'\b' + re.escape(kw) + r'\b', combined_text):
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)

    kw_ratio = (len(matched_keywords) / max(len(raw_keywords), 1)) if raw_keywords else 1.0
    concept_score = round((w_con / total_weights) * max_points * kw_ratio, 1)

    # 2. Identification of Mistakes: Check if flawed solution flaws or pitfall avoidance are mentioned
    mistake_markers = ['error', 'bug', 'flaw', 'wrong', 'incorrect', 'fails to', 'misunderstands', 'misses', 'off-by-one', 'infinite loop', 'syntax', 'type', 'overflow', 'overflowing', 'avoid', 'prevent', 'guard', 'stop']
    mistake_found = any(m in combined_text for m in mistake_markers) or len(mistake_text) >= 15
    mistake_id_score = round((w_mis / total_weights) * max_points * (1.0 if mistake_found else 0.5), 1)

    # 3. Clarity & Structure: Causal reasoning connectors
    reasoning_connectors = ['because', 'since', 'therefore', 'due to', 'results in', 'causes', 'instead of', 'produces', 'leads to', 'meaning that', 'to avoid', 'so that']
    has_reasoning = any(conn in combined_text for conn in reasoning_connectors)
    word_count = len(combined_text.split())
    clarity_multiplier = 1.0 if (has_reasoning and word_count >= 15) else (0.8 if has_reasoning or word_count >= 10 else 0.4)
    clarity_score = round((w_cla / total_weights) * max_points * clarity_multiplier, 1)

    # 4. Quality of Correction: Learner supplied a correction or replacement fix
    has_correction = bool(correction_text) or any(term in combined_text for term in ['fix', 'corrected', 'should be', 'replace with', 'return', 'solution:', 'requires', 'needs', 'must', 'adds', 'base case'])
    correction_score = round((w_cor / total_weights) * max_points * (1.0 if has_correction else 0.5), 1)

    # 5. Technical Accuracy: Overall synthesis of accuracy and reasoning
    accuracy_ratio = (concept_score + mistake_id_score) / max((w_con + w_mis) / total_weights * max_points, 1.0)
    accuracy_score = round((w_acc / total_weights) * max_points * min(accuracy_ratio, 1.0), 1)

    total_score = round(min(accuracy_score + concept_score + clarity_score + mistake_id_score + correction_score, max_points))
    passing_threshold = round(max_points * 0.65)
    is_correct = total_score >= passing_threshold

    # Formative Feedback construction
    feedback_notes = []
    if is_correct:
        feedback_notes.append("Strong technical explanation! You clearly analyzed the problem and identified the core issues.")
    else:
        feedback_notes.append("Your explanation needs further conceptual depth and clearer identification of the bug.")

    if matched_keywords:
        feedback_notes.append(f"Mastered concepts identified: {', '.join(matched_keywords)}.")
    if missing_keywords:
        feedback_notes.append(f"Try to address these key concepts: {', '.join(missing_keywords)}.")

    rubric_breakdown = {
        'accuracy': {'score': accuracy_score, 'max': round((w_acc / total_weights) * max_points, 1), 'status': 'Satisfied' if accuracy_score >= (w_acc/total_weights*max_points*0.6) else 'Needs Work'},
        'concept_understanding': {'score': concept_score, 'max': round((w_con / total_weights) * max_points, 1), 'status': 'Satisfied' if kw_ratio >= 0.6 else 'Needs Work'},
        'clarity': {'score': clarity_score, 'max': round((w_cla / total_weights) * max_points, 1), 'status': 'Clear' if clarity_score >= (w_cla/total_weights*max_points*0.6) else 'Incomplete'},
        'mistake_identification': {'score': mistake_id_score, 'max': round((w_mis / total_weights) * max_points, 1), 'status': 'Identified' if mistake_found else 'Vague'},
        'correction_quality': {'score': correction_score, 'max': round((w_cor / total_weights) * max_points, 1), 'status': 'Good Fix' if has_correction else 'Missing Fix'},
    }

    return {
        'score': total_score,
        'max_score': max_points,
        'is_correct': is_correct,
        'feedback': " ".join(feedback_notes),
        'rubric_breakdown': rubric_breakdown,
        'matched_keywords': matched_keywords,
        'missing_keywords': missing_keywords,
        'disclaimer': "Automated rubric scoring provides immediate formative feedback; subjective responses remain accessible for instructor review."
    }
