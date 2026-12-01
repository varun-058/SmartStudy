from datetime import timedelta
from django.utils import timezone
from django.core.management.base import BaseCommand
from admin_app.models import User, Category, PlatformSettings, Tag
from instructor_app.models import (
    Course, CourseModule, Lesson, Exercise, ExerciseTestCase, InstructorProfile, InstructorApplication,
    Quiz, QuizQuestion, Assignment
)
from learner_app.models import (
    Achievement, RevisionCard, LearnerProfile, LearningStreak, StudyGoal,
    RevisionItem, RevisionSchedule, TopicMastery, FlashcardDeck, Flashcard,
    CustomMilestone, StudyTask, PointsTransaction, Enrollment, Certificate, Payment
)

class Command(BaseCommand):
    help = 'Populates the SmartStudy platform with comprehensive realistic production seed data'

    def handle(self, *args, **options):
        self.stdout.write("Seeding SmartStudy database...")

        # 1. Platform Settings
        PlatformSettings.objects.get_or_create(
            id=1,
            defaults={
                'site_name': 'SmartStudy',
                'site_tagline': 'Master Practical Skills with Interactive Learning & Spaced Revision',
                'contact_email': 'support@smartstudy.edu',
                'allow_instructor_registration': True,
                'maintenance_mode': False,
            }
        )

        # 2. Categories
        cat_cs, _ = Category.objects.get_or_create(
            name='Computer Science & Algorithms',
            defaults={'icon_name': 'code', 'description': 'Data structures, algorithms, runtime analysis, and clean architecture.'}
        )
        cat_python, _ = Category.objects.get_or_create(
            name='Python Backend Engineering',
            defaults={'icon_name': 'terminal', 'description': 'Full-stack Python, Django web frameworks, REST APIs, and system design.'}
        )
        cat_ds, _ = Category.objects.get_or_create(
            name='Data Science & Analytics',
            defaults={'icon_name': 'database', 'description': 'Applied analytics, feature engineering, and statistical modeling.'}
        )

        # 3. Achievements
        achievements_data = [
            (Achievement.Code.FIRST_LESSON, 'First Steps', 'Completed your very first lesson on SmartStudy.', 'check-circle', 50),
            (Achievement.Code.CODE_MASTER, 'Code Explorer', 'Successfully solved 5 practical coding challenges.', 'code', 100),
            (Achievement.Code.STREAK_3, 'Habit Former', 'Maintained a 3-day active learning streak.', 'zap', 75),
            (Achievement.Code.STREAK_7, 'Unstoppable Momentum', 'Maintained an incredible 7-day study streak!', 'flame', 200),
            (Achievement.Code.MEMORY_WIZARD, 'Memory Wizard', 'Retained and mastered 10 spaced repetition concepts.', 'brain', 150),
            (Achievement.Code.COURSE_GRADUATE, 'Course Finisher', 'Completed 100% of a course and earned a verified certificate.', 'award', 250),
        ]
        for code, title, desc, icon, pts in achievements_data:
            Achievement.objects.get_or_create(
                code=code,
                defaults={'title': title, 'description': desc, 'badge_icon': icon, 'points_reward': pts}
            )

        # 4. Users: Admin, Instructor, Learner
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@smartstudy.edu',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
                'first_name': 'Principal',
                'last_name': 'Architect',
            }
        )
        admin_user.set_password('admin1234')
        admin_user.save()

        instructor_user, _ = User.objects.get_or_create(
            username='alex_instructor',
            defaults={
                'email': 'alex@smartstudy.edu',
                'role': User.Role.INSTRUCTOR,
                'first_name': 'Alex',
                'last_name': 'Rivera',
                'bio': 'Senior Software Architect with 12+ years building distributed backend engines and mentoring thousands of developers.',
            }
        )
        instructor_user.set_password('instructor1234')
        instructor_user.save()

        InstructorProfile.objects.get_or_create(
            user=instructor_user,
            defaults={
                'headline': 'Principal Software Architect & Lead Python Specialist',
                'bio': instructor_user.bio,
                'is_verified': True,
                'average_rating': 4.95,
                'total_students': 120
            }
        )

        InstructorApplication.objects.get_or_create(
            user=instructor_user,
            defaults={
                'expertise_area': 'Principal Software Architect & Lead Python Specialist',
                'experience_years': 12,
                'motivation': instructor_user.bio,
                'sample_topic': 'Applied Python Algorithms & Problem Solving',
                'status': InstructorApplication.Status.APPROVED
            }
        )

        learner_user, _ = User.objects.get_or_create(
            username='student_sam',
            defaults={
                'email': 'sam@smartstudy.edu',
                'role': User.Role.LEARNER,
                'first_name': 'Sam',
                'last_name': 'Taylor',
                'bio': 'Aspiring backend engineer learning algorithms and real-world system patterns.',
            }
        )
        learner_user.set_password('learner1234')
        learner_user.save()

        LearnerProfile.objects.get_or_create(user=learner_user)
        LearningStreak.objects.get_or_create(learner=learner_user, defaults={'current_streak_days': 4, 'longest_streak_days': 4, 'total_active_days': 12})
        StudyGoal.objects.get_or_create(learner=learner_user, defaults={'target_daily_minutes': 35, 'target_weekly_days': 5})

        # 5. Course: "Applied Python Algorithms & Problem Solving"
        course, _ = Course.objects.get_or_create(
            title='Applied Python Algorithms & Problem Solving',
            defaults={
                'instructor': instructor_user,
                'category': cat_python,
                'subtitle': 'Learn computational thinking and algorithmic problem solving with isolated code execution and progressive hints.',
                'description': 'Master practical computer science through active practice. Predict outputs, identify logic bugs, write robust Python code in an isolated sandbox, and solidify your retention through automated spaced repetition.',
                'difficulty': Course.Difficulty.INTERMEDIATE,
                'status': Course.Status.PUBLISHED,
                'learning_outcomes': 'Predict runtime outcomes with mental models\nIdentify and rectify subtle off-by-one errors\nImplement optimized recursive and iterative algorithms\nExplain complex algorithmic concepts with technical clarity',
                'prerequisites': 'Basic familiarity with Python syntax\nPassion for hands-on interactive problem solving',
                'total_enrollments': 35,
                'average_rating': 4.90,
            }
        )

        # Module 1
        mod1, _ = CourseModule.objects.get_or_create(
            course=course,
            title='Core Logic & Algorithmic Patterns',
            defaults={'order': 1, 'description': 'Building intuitive mental models for program execution and recursion.'}
        )

        # Lesson 1: Two Sum
        l1, _ = Lesson.objects.get_or_create(
            module=mod1,
            title='The Two-Sum Pattern: Hash Map Optimization',
            defaults={
                'order': 1,
                'lesson_type': Lesson.LessonType.INTERACTIVE_CONCEPT,
                'intro_challenge_enabled': True,
                'intro_challenge_prompt': 'Consider the following list: [2, 7, 11, 15] and target = 9. How many iterations would a naive nested loop take versus a single-pass hash map?',
                'intro_challenge_code': 'nums = [2, 7, 11, 15]\ntarget = 9\n# Predict the time complexity improvement (e.g. O(n^2) to O(n))',
                'intro_challenge_expected_answer': 'O(n)',
                'content': """### The Power of Hash Maps in Algorithmic Optimization

When solving search problems, the most common beginner instinct is nested looping (quadratic $O(n^2)$ time). 

By leveraging a hash table (in Python, a standard `dict`), we trade $O(n)$ additional memory to achieve $O(1)$ amortized lookups. As we iterate over each number `num`, we calculate its complement:
`complement = target - num`

If `complement` already exists in our dictionary, we have found our pair! If not, we store `num` and its index into the dictionary for subsequent lookups.""",
                'summary_takeaways': '1. Trade space for time: Hash maps reduce quadratic searches to linear time.\n2. In Python, dictionary lookups run in O(1) amortized time.\n3. Always consider edge cases like identical elements adding up to the target.',
                'estimated_duration_minutes': 15
            }
        )

        # Code Exercise for Lesson 1
        ex1, _ = Exercise.objects.get_or_create(
            lesson=l1,
            title='Implement Two-Sum Optimization',
            defaults={
                'activity_type': Exercise.ActivityType.CODE_RUN,
                'difficulty': Exercise.Difficulty.MEDIUM,
                'points': 20,
                'prompt': 'Write a Python function `two_sum(nums, target)` that returns the two 0-based indices whose elements sum to `target`. Print the indices separated by a space.',
                'starter_code': """def two_sum(nums, target):
    # Implement linear hash map search here
    seen = {}
    for idx, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            print(f"{seen[complement]} {idx}")
            return
        seen[num] = idx

# Test your code
nums = [2, 7, 11, 15]
target = 9
two_sum(nums, target)
""",
                'solution_code': """def two_sum(nums, target):
    seen = {}
    for idx, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            print(f"{seen[complement]} {idx}")
            return
        seen[num] = idx

nums = [2, 7, 11, 15]
target = 9
two_sum(nums, target)
""",
                'hint_1': 'Store elements you have visited in a dictionary where keys are values and values are indices.',
                'hint_2': 'For each element x, look up if (target - x) exists in your dictionary.',
                'hint_3': 'Check the complement BEFORE adding the current element into the dictionary to avoid pairing an element with itself.',
                'worked_example': 'seen = {}\nif (9 - 7) in seen: return [seen[2], 1]',
                'complete_explanation': 'A single-pass dictionary lookup reduces the search time from O(n^2) to O(n) because each lookup in a hash table takes O(1) time.'
            }
        )

        # TestCase for ex1
        ExerciseTestCase.objects.get_or_create(
            exercise=ex1,
            defaults={
                'input_data': '',
                'expected_output': '0 1',
                'is_hidden': False
            }
        )

        # Lesson 2: Explain Your Answer Rubric Lesson
        l2, _ = Lesson.objects.get_or_create(
            module=mod1,
            title='Recursive Call Stacks & Stack Overflow',
            defaults={
                'order': 2,
                'lesson_type': Lesson.LessonType.INTERACTIVE_CONCEPT,
                'intro_challenge_enabled': True,
                'intro_challenge_prompt': 'What happens if a recursive function lacks a base case?',
                'intro_challenge_code': 'def countdown(n):\n    print(n)\n    return countdown(n - 1)',
                'intro_challenge_expected_answer': 'RecursionError',
                'content': """### Understanding the Execution Call Stack

Whenever a function is invoked, the Python runtime allocates a new **stack frame** containing local variables and return addresses.

In recursion, functions invoke themselves repeatedly. Without an explicit **base case**, new stack frames are continuously pushed onto the memory call stack until the maximum recursion depth is exceeded, triggering a `RecursionError` (stack overflow).""",
                'summary_takeaways': '1. Every recursive function must have at least one reachable base case.\n2. Stack frames consume call stack memory until the base case returns.',
                'estimated_duration_minutes': 12
            }
        )

        # Explain Answer Exercise for Lesson 2
        Exercise.objects.get_or_create(
            lesson=l2,
            title='Explain: How Base Cases Guard Against Stack Overflow',
            defaults={
                'activity_type': Exercise.ActivityType.EXPLAIN_ANSWER,
                'difficulty': Exercise.Difficulty.MEDIUM,
                'points': 15,
                'prompt': 'In your own words, explain how a base case prevents stack overflow in recursive algorithms, and what happens to the call stack when the base case is reached.',
                'flawed_solution': 'def factorial(n):\n    return n * factorial(n - 1)  # Missing base case',
                'correct_reasoning': 'The function calls itself indefinitely without checking if n <= 1, causing a stack overflow.',
                'rubric_keywords': 'base case, stack, recursion, memory, return',
                'hint_1': 'Mention the function call stack and stack frames.',
                'hint_2': 'Explain what happens when a base case is hit vs when it is missing.',
                'hint_3': 'Focus on how the call stack unwinds upon reaching the base case.',
                'worked_example': 'Without a base case, frames keep accumulating on the call stack until memory limit is exceeded. The base case stops recursion and allows frames to unwind.',
                'complete_explanation': 'When a function calls itself, each call adds a frame to the execution call stack. A base case stops further recursive calls and begins returning values, unwinding the stack.'
            }
        )

        # True/False Activity
        Exercise.objects.get_or_create(
            lesson=l1,
            title='Hash Map Space Complexity',
            defaults={
                'activity_type': Exercise.ActivityType.TRUE_FALSE,
                'difficulty': Exercise.Difficulty.EASY,
                'points': 5,
                'prompt': 'In Python, a hash map lookup runs in O(1) average time, but requires O(n) auxiliary space to store elements.',
                'correct_answer': 'True',
                'hint_1': 'Recall the space-time trade-off discussed in the lesson.',
                'complete_explanation': 'True. A hash map trades O(n) memory to achieve O(1) average lookup times.'
            }
        )

        # Predict Output Activity
        Exercise.objects.get_or_create(
            lesson=l1,
            title='Predict Hash Map Get Output',
            defaults={
                'activity_type': Exercise.ActivityType.PREDICT_OUTPUT,
                'difficulty': Exercise.Difficulty.EASY,
                'points': 10,
                'prompt': 'Predict the exact console output of the following code snippet:',
                'starter_code': 'lookup = {"a": 1, "b": 2}\nprint(lookup.get("c", 0))',
                'correct_answer': '0',
                'hint_1': 'Check the default fallback parameter passed to dictionary .get().',
                'complete_explanation': 'dict.get(key, default) returns default (0) when key "c" is missing from the dictionary.'
            }
        )

        # Debugging Activity
        Exercise.objects.get_or_create(
            lesson=l1,
            title='Debug Off-By-One Complement Lookup',
            defaults={
                'activity_type': Exercise.ActivityType.DEBUG_ERROR,
                'difficulty': Exercise.Difficulty.MEDIUM,
                'points': 15,
                'prompt': 'Find the bug in this complement lookup that allows numbers to pair with themselves.',
                'flawed_solution': 'def two_sum(nums, target):\n    seen = {num: i for i, num in enumerate(nums)}\n    for i, num in enumerate(nums):\n        if target - num in seen:\n            return [i, seen[target - num]]',
                'correct_answer': 'seen[target - num] != i',
                'hint_1': 'What happens if target is 6 and nums contains [3, 4]?',
                'complete_explanation': 'The code matches 3 with itself unless an index check (seen[complement] != i) is enforced.'
            }
        )

        # 6. Seed Revision Card & Spaced Revision Schedules for Learner Sam
        rev_card, _ = RevisionCard.objects.get_or_create(
            learner=learner_user,
            course=course,
            concept_title='Two-Sum Time Complexity',
            defaults={
                'prompt_question': 'Why does using a hash table in the Two-Sum problem yield O(n) runtime instead of O(n^2)?',
                'expected_answer': 'Because looking up the complement (target - num) in a hash table takes O(1) amortized time, allowing a single pass through the list.',
                'repetitions': 1,
                'interval_days': 1,
                'ease_factor': 2.50
            }
        )

        rev_item_concept, _ = RevisionItem.objects.get_or_create(
            course=course,
            lesson=l1,
            origin_type=RevisionItem.OriginType.LESSON,
            title='Two-Sum Time Complexity',
            defaults={
                'module': mod1,
                'item_type': RevisionItem.ItemType.SHORT_ANSWER,
                'prompt': 'Why does using a hash table in the Two-Sum problem yield O(n) runtime instead of O(n^2)?',
                'answer': 'Because looking up the complement (target - num) in a hash table takes O(1) amortized time, allowing a single pass through the list.',
                'topic_tag': 'Hash Tables & Two-Pointer Patterns',
                'difficulty': 'MEDIUM'
            }
        )

        RevisionSchedule.objects.get_or_create(
            learner=learner_user,
            revision_item=rev_item_concept,
            defaults={
                'state': RevisionSchedule.State.REVIEW,
                'repetitions': 1,
                'interval_days': 1,
                'ease_factor': 2.50,
                'successful_recalls': 1,
                'next_review_date': timezone.now().date(),
                'last_response': RevisionSchedule.ResponseRating.GOOD
            }
        )

        # 7. Seed Topic Mastery for Learner Sam
        TopicMastery.objects.get_or_create(
            learner=learner_user,
            course=course,
            topic_name='Hash Tables & Two-Pointer Patterns',
            defaults={
                'mastery_score': 78.5,
                'confidence_score': 0.72,
                'total_attempts': 6,
                'successful_attempts': 5,
                'failed_attempts': 1,
                'recent_accuracy': 80.0,
                'status_level': TopicMastery.Level.PROFICIENT,
                'last_reviewed_at': timezone.now(),
                'estimated_decay_date': timezone.now().date() + timedelta(days=21)
            }
        )

        # 8. Seed Flashcard Deck
        deck, _ = FlashcardDeck.objects.get_or_create(
            title='Algorithmic Complexity Essentials',
            defaults={
                'course': course,
                'creator': instructor_user,
                'description': 'Rapid recall cards for Big-O notation, amortized costs, and memory footprints.',
                'is_public': True
            }
        )
        card1, _ = Flashcard.objects.get_or_create(
            deck=deck,
            front='What is the worst-case lookup time of a hash table with severe hash collisions?',
            defaults={
                'course': course,
                'lesson': l1,
                'created_by': instructor_user,
                'topic': 'Hash Tables & Complexity',
                'back': 'O(n), when all keys hash to the same bucket in separate chaining or linear probing.',
                'code_snippet': '# All keys produce hash(k) % capacity == 0',
                'hint': 'Think about linked list traversal inside a single bucket.'
            }
        )
        # Update fields if it already existed
        if not card1.course:
            card1.course = course
            card1.lesson = l1
            card1.created_by = instructor_user
            card1.topic = 'Hash Tables & Complexity'
            card1.save()

        # Seed personal flashcard for learner
        Flashcard.objects.get_or_create(
            created_by=learner_user,
            front='What is the Python keyword used to define a generator function?',
            defaults={
                'topic': 'Python Core',
                'back': 'The yield keyword. When executed, it produces a value and suspends function execution state.',
                'code_snippet': 'def count_up():\n    yield 1\n    yield 2',
                'hint': 'Starts with y'
            }
        )

        # 9. Seed Study Tasks, Custom Milestone, and Progression for Sam
        StudyTask.objects.get_or_create(
            learner=learner_user,
            title='Master Two-Sum Hash Map Implementation',
            scheduled_date=timezone.now().date(),
            defaults={
                'task_type': StudyTask.TaskType.PRACTICE,
                'course': course,
                'lesson': l1,
                'estimated_minutes': 25,
                'is_completed': True,
                'completed_at': timezone.now()
            }
        )
        StudyTask.objects.get_or_create(
            learner=learner_user,
            title='Daily Spaced Revision: Two-Sum Time Complexity',
            scheduled_date=timezone.now().date(),
            defaults={
                'task_type': StudyTask.TaskType.REVISION,
                'course': course,
                'estimated_minutes': 10,
                'is_completed': False
            }
        )

        CustomMilestone.objects.get_or_create(
            learner=learner_user,
            title='Solve 10 Practical Algorithm Challenges',
            defaults={
                'target_metric': CustomMilestone.Metric.EXERCISES_SOLVED,
                'target_value': 10,
                'current_value': 4,
                'deadline': timezone.now().date() + timedelta(days=14)
            }
        )

        PointsTransaction.objects.get_or_create(
            learner=learner_user,
            reference_id='SEED_FIRST_LESSON',
            defaults={
                'points': 50,
                'transaction_type': PointsTransaction.TransactionType.LESSON_COMPLETE,
                'description': 'Completed lesson: Two-Sum and Hash Lookups'
            }
        )

        profile = learner_user.learner_profile
        profile.xp = 180
        profile.level = 2
        profile.save(update_fields=['xp', 'level'])

        # 6. Paid Course: "Full-Stack Django & Production Architecture"
        paid_course, _ = Course.objects.get_or_create(
            title='Full-Stack Django & Production Architecture',
            defaults={
                'instructor': instructor_user,
                'category': cat_python,
                'subtitle': 'Design, secure, scale, and deploy production-grade Django applications with clean architecture.',
                'description': 'Go beyond tutorials and master production Django engineering: query optimization, custom authentication, secure payment workflows, caching, background jobs, and automated testing.',
                'difficulty': Course.Difficulty.ADVANCED,
                'access_type': Course.AccessType.PAID,
                'is_free': False,
                'price': 1499.00,
                'status': Course.Status.PUBLISHED,
                'is_featured': True,
                'published_at': timezone.now(),
                'learning_outcomes': 'Eliminate N+1 queries with select_related and prefetch_related\nArchitect secure role-based access control and payment verification\nWrite fast, reliable automated test suites for Django views and models\nPrepare Django deployments with proper static, media, and security hardening',
                'prerequisites': 'Comfortable with Python and basic web concepts\nPrior experience building a small Django or Flask project',
                'estimated_hours': 8.5,
                'estimated_duration_hours': 8,
                'estimated_duration_minutes': 30,
                'total_enrollments': 18,
                'average_rating': 4.95,
            }
        )

        paid_mod1, _ = CourseModule.objects.get_or_create(
            course=paid_course,
            title='ORM Performance & Query Optimization',
            defaults={'order': 1, 'description': 'Profiling queries and eliminating database bottlenecks in Django.'}
        )

        paid_l1, _ = Lesson.objects.get_or_create(
            module=paid_mod1,
            title='Solving N+1 Queries with select_related & prefetch_related',
            defaults={
                'order': 1,
                'lesson_type': Lesson.LessonType.INTERACTIVE_CONCEPT,
                'is_published': True,
                'is_preview': True,
                'content': """### Why N+1 Queries Happen in Django

When iterating over a queryset and accessing related foreign keys inside a loop or template, Django executes an extra SQL query for every single row unless relationships are eager-loaded.

Use **`select_related()`** for single-valued relationships (`ForeignKey`, `OneToOneField`) via SQL `JOIN`, and **`prefetch_related()`** for multi-valued relationships (`ManyToManyField`, reverse `ForeignKey`).""",
                'summary_takeaways': '1. Use select_related for ForeignKey and OneToOneField.\n2. Use prefetch_related for ManyToManyField and reverse relations.\n3. Verify query counts in tests using assertNumQueries.',
                'estimated_duration_minutes': 20,
            }
        )

        paid_l2, _ = Lesson.objects.get_or_create(
            module=paid_mod1,
            title='Atomic Transactions & Idempotent Payment Flows',
            defaults={
                'order': 2,
                'lesson_type': Lesson.LessonType.INTERACTIVE_CONCEPT,
                'is_published': True,
                'is_preview': False,
                'content': """### Protecting Financial State Transitions

Payment verification endpoints must be idempotent and wrapped in `transaction.atomic()` so duplicate callbacks never double-credit enrollments or leave partial database writes behind.""",
                'summary_takeaways': '1. Wrap state changes in transaction.atomic().\n2. Always verify payment signatures server-side.\n3. Handle duplicate webhook or verify requests idempotently.',
                'estimated_duration_minutes': 25,
            }
        )

        Exercise.objects.get_or_create(
            lesson=paid_l1,
            title='Identify the Eager-Loading Method',
            defaults={
                'activity_type': Exercise.ActivityType.MCQ,
                'difficulty': Exercise.Difficulty.MEDIUM,
                'points': 15,
                'prompt': 'Which QuerySet method uses a SQL JOIN to fetch a related ForeignKey object in the same query?',
                'options_json': '["select_related()", "prefetch_related()", "only()", "defer()"]',
                'correct_answer': 'select_related()',
                'hint_1': 'Think about single-valued relationships like ForeignKey.',
                'complete_explanation': 'select_related() performs a SQL JOIN and includes the related object fields in the SELECT statement.'
            }
        )

        # 6b. Additional Paid Courses (total 6 paid courses)
        extra_paid_courses = [
            {
                'title': 'System Design & Scalable Microservices',
                'category': cat_cs,
                'subtitle': 'Architect resilient distributed systems with caching, queues, sharding, and rate limiting.',
                'description': 'Learn how to design high-throughput backend systems from first principles: load balancing, consistent hashing, event-driven messaging, and fault-tolerant data stores.',
                'difficulty': Course.Difficulty.INTERMEDIATE,
                'price': 1999.00,
                'hours': 12.0,
                'd_hours': 12,
                'd_mins': 0,
                'enrollments': 42,
                'rating': 4.88,
                'outcomes': 'Design horizontally scalable APIs and microservices\nApply caching strategies and message queues effectively\nReason about CAP theorem, partitioning, and replication trade-offs',
                'prereqs': 'Basic backend web development experience\nFamiliarity with HTTP and relational databases',
                'mod_title': 'Scalability Foundations & Caching',
                'l1_title': 'Consistent Hashing & Load Balancing',
                'l1_body': '### Distributing Traffic Predictably\n\nConsistent hashing minimizes key remapping when nodes join or leave a cluster, keeping cache hit rates high under scaling events.',
                'l2_title': 'Asynchronous Queues & Backpressure',
                'l2_body': '### Decoupling Slow Workloads\n\nMoving email, PDF generation, and webhooks into background workers keeps request latency predictable.',
            },
            {
                'title': 'Applied Machine Learning & Scikit-Learn',
                'category': cat_ds,
                'subtitle': 'Build, evaluate, and tune real-world supervised and unsupervised ML pipelines in Python.',
                'description': 'Master feature engineering, cross-validation, regularization, tree ensembles, and model evaluation metrics without falling into data leakage traps.',
                'difficulty': Course.Difficulty.INTERMEDIATE,
                'price': 1799.00,
                'hours': 10.5,
                'd_hours': 10,
                'd_mins': 30,
                'enrollments': 31,
                'rating': 4.92,
                'outcomes': 'Prevent data leakage with Scikit-Learn Pipelines\nCompare linear models, random forests, and gradient boosting\nInterpret precision, recall, ROC-AUC, and calibration curves',
                'prereqs': 'Intermediate Python\nHigh-school algebra and basic probability',
                'mod_title': 'Pipelines, Validation & Leakage Prevention',
                'l1_title': 'Building Leak-Free Scikit-Learn Pipelines',
                'l1_body': '### Why Preprocessing Must Live Inside CV\n\nFitting scalers or encoders on the full dataset leaks test distribution statistics into training.',
                'l2_title': 'Precision-Recall Trade-offs on Imbalanced Data',
                'l2_body': '### Beyond Accuracy\n\nWhen positive classes are rare, accuracy misleads; use PR-AUC and calibrated decision thresholds.',
            },
            {
                'title': 'PostgreSQL Query Tuning & Indexing Mastery',
                'category': cat_python,
                'subtitle': 'Read EXPLAIN ANALYZE plans, design composite B-Tree & GIN indexes, and eliminate slow queries.',
                'description': 'Deep dive into PostgreSQL internals: query planner cost estimation, index-only scans, partial indexes, locking, and vacuuming.',
                'difficulty': Course.Difficulty.ADVANCED,
                'price': 1299.00,
                'hours': 6.5,
                'd_hours': 6,
                'd_mins': 30,
                'enrollments': 24,
                'rating': 4.94,
                'outcomes': 'Diagnose sequential scans using EXPLAIN (ANALYZE, BUFFERS)\nDesign selective composite and partial B-Tree indexes\nAvoid lock contention during production schema migrations',
                'prereqs': 'Comfort writing SQL JOINs and aggregations',
                'mod_title': 'Execution Plans & Index Design',
                'l1_title': 'Reading EXPLAIN ANALYZE Like a Pro',
                'l1_body': '### Buffers, Rows & Actual Time\n\nCompare estimated vs actual row counts to spot stale statistics and suboptimal join strategies.',
                'l2_title': 'Composite Index Column Ordering',
                'l2_body': '### Equality First, Range Second\n\nPlace equality predicates before range predicates in multi-column B-Tree indexes for maximum selectivity.',
            },
            {
                'title': 'RESTful APIs & Authentication Security with DRF',
                'category': cat_python,
                'subtitle': 'Build clean, versioned Django REST Framework APIs with JWT, throttling, and object-level permissions.',
                'description': 'Design production-ready REST APIs with Django REST Framework: serializers, viewsets, pagination, rate limiting, and defense-in-depth authorization.',
                'difficulty': Course.Difficulty.INTERMEDIATE,
                'price': 999.00,
                'hours': 5.0,
                'd_hours': 5,
                'd_mins': 0,
                'enrollments': 29,
                'rating': 4.86,
                'outcomes': 'Structure clean DRF serializers and nested endpoints\nImplement strict object-level permissions and rate throttling\nWrite automated API contract tests',
                'prereqs': 'Basic Django views and models',
                'mod_title': 'Serializers, Permissions & Throttling',
                'l1_title': 'Object-Level Permissions & IDOR Prevention',
                'l1_body': '### Never Trust Client-Supplied IDs\n\nAlways scope querysets and object permissions to `request.user` on the server.',
                'l2_title': 'Cursor vs Page-Number Pagination',
                'l2_body': '### Keeping Large Feeds Fast\n\nCursor pagination avoids expensive `OFFSET` scans on deep result pages.',
            },
            {
                'title': 'Data Structures & Dynamic Programming Bootcamp',
                'category': cat_cs,
                'subtitle': 'Conquer trees, graphs, heaps, and dynamic programming through structured pattern recognition.',
                'description': 'Stop memorizing solutions and learn the core state-transition frameworks behind memoization, tabulation, BFS/DFS, and union-find.',
                'difficulty': Course.Difficulty.ADVANCED,
                'price': 2499.00,
                'hours': 14.0,
                'd_hours': 14,
                'd_mins': 0,
                'enrollments': 53,
                'rating': 4.97,
                'outcomes': 'Identify overlapping subproblems and define DP states cleanly\nTraverse graphs with BFS, DFS, Dijkstra, and topological sort\nSolve complex interview problems with confidence',
                'prereqs': 'Basic recursion and arrays/hash maps in Python',
                'mod_title': 'State Transitions & Graph Traversals',
                'l1_title': 'Top-Down Memoization to Bottom-Up Tabulation',
                'l1_body': '### Turning Recurrence Relations into Iterative DP\n\nStart with the recursive state definition, add memoization, and then invert dependencies into a bottom-up table.',
                'l2_title': 'Shortest Paths with BFS & Dijkstra',
                'l2_body': '### Unweighted vs Weighted Graphs\n\nUse a queue for unweighted shortest paths and a min-heap priority queue for non-negative edge weights.',
            },
        ]

        for spec in extra_paid_courses:
            pc, _ = Course.objects.get_or_create(
                title=spec['title'],
                defaults={
                    'instructor': instructor_user,
                    'category': spec['category'],
                    'subtitle': spec['subtitle'],
                    'description': spec['description'],
                    'difficulty': spec['difficulty'],
                    'access_type': Course.AccessType.PAID,
                    'is_free': False,
                    'price': spec['price'],
                    'status': Course.Status.PUBLISHED,
                    'is_featured': True,
                    'published_at': timezone.now(),
                    'learning_outcomes': spec['outcomes'],
                    'prerequisites': spec['prereqs'],
                    'estimated_hours': spec['hours'],
                    'estimated_duration_hours': spec['d_hours'],
                    'estimated_duration_minutes': spec['d_mins'],
                    'total_enrollments': spec['enrollments'],
                    'average_rating': spec['rating'],
                }
            )
            pm, _ = CourseModule.objects.get_or_create(
                course=pc,
                title=spec['mod_title'],
                defaults={'order': 1, 'description': spec['subtitle']}
            )
            Lesson.objects.get_or_create(
                module=pm,
                title=spec['l1_title'],
                defaults={
                    'order': 1,
                    'lesson_type': Lesson.LessonType.INTERACTIVE_CONCEPT,
                    'is_published': True,
                    'is_preview': True,
                    'content': spec['l1_body'],
                    'estimated_duration_minutes': 15,
                }
            )
            Lesson.objects.get_or_create(
                module=pm,
                title=spec['l2_title'],
                defaults={
                    'order': 2,
                    'lesson_type': Lesson.LessonType.INTERACTIVE_CONCEPT,
                    'is_published': True,
                    'is_preview': False,
                    'content': spec['l2_body'],
                    'estimated_duration_minutes': 20,
                }
            )

        # 7. Quiz & Assignment on Free Course
        quiz, _ = Quiz.objects.get_or_create(
            course=course,
            title='Algorithmic Complexity & Hash Maps Quiz',
            defaults={
                'instructor': instructor_user,
                'lesson': l1,
                'description': 'Assess your understanding of time complexity and hash map lookups.',
                'pass_percentage': 50,
                'allow_retakes': True,
                'is_published': True,
            }
        )
        QuizQuestion.objects.get_or_create(
            quiz=quiz,
            order=1,
            defaults={
                'question_type': QuizQuestion.QuestionType.MCQ,
                'question_text': 'What is the average-case time complexity of a Python dict lookup?',
                'option_a': 'O(1)',
                'option_b': 'O(log n)',
                'option_c': 'O(n)',
                'option_d': 'O(n^2)',
                'correct_answer': 'A',
                'marks': 2,
                'explanation': 'Hash tables provide O(1) amortized lookup time.',
            }
        )
        QuizQuestion.objects.get_or_create(
            quiz=quiz,
            order=2,
            defaults={
                'question_type': QuizQuestion.QuestionType.TRUE_FALSE,
                'question_text': 'Using a hash map in Two-Sum trades O(n) space to achieve O(n) time.',
                'correct_answer': 'True',
                'marks': 1,
                'explanation': 'Storing seen values in a dict requires O(n) auxiliary space.',
            }
        )

        Assignment.objects.get_or_create(
            course=course,
            title='Hash Map Optimization Write-up',
            defaults={
                'instructor': instructor_user,
                'lesson': l1,
                'description': 'Submit a brief explanation comparing brute-force O(n^2) vs hash map O(n) approaches with edge cases.',
                'total_marks': 100,
                'deadline': timezone.now() + timedelta(days=7),
                'is_published': True,
            }
        )

        # 8. Completed Enrollment & Certificate for Demo Learner
        completed_enr, _ = Enrollment.objects.get_or_create(
            learner=learner_user,
            course=course,
            defaults={
                'status': Enrollment.Status.ACTIVE,
                'payment_status': Enrollment.PaymentStatus.FREE,
                'progress_percentage': 100.0,
                'completed': True,
                'completed_at': timezone.now() - timedelta(days=2),
            }
        )
        if not completed_enr.completed:
            completed_enr.progress_percentage = 100.0
            completed_enr.completed = True
            completed_enr.completed_at = timezone.now() - timedelta(days=2)
            completed_enr.save(update_fields=['progress_percentage', 'completed', 'completed_at'])

        Certificate.objects.get_or_create(
            learner=learner_user,
            course=course,
            defaults={
                'certificate_code': 'SS-CERT-DEMO-2026',
                'grade_percentage': 96.0,
            }
        )

        # 9. Demo Payments in Different Statuses (PAID, CREATED, FAILED)
        paid_enr, _ = Enrollment.objects.get_or_create(
            learner=learner_user,
            course=paid_course,
            defaults={
                'status': Enrollment.Status.ACTIVE,
                'payment_status': Enrollment.PaymentStatus.PAID,
                'transaction_reference': 'pay_demo_paid_001',
            }
        )
        Payment.objects.get_or_create(
            razorpay_order_id='order_demo_paid_001',
            defaults={
                'learner': learner_user,
                'course': paid_course,
                'razorpay_payment_id': 'pay_demo_paid_001',
                'razorpay_signature': 'simulated_demo_sig_001',
                'amount_paise': int(paid_course.price * 100),
                'currency': 'INR',
                'status': Payment.Status.PAID,
                'receipt_number': 'SS-DEMO0001',
                'paid_at': timezone.now() - timedelta(days=1),
            }
        )

        second_learner, _ = User.objects.get_or_create(
            username='student_priya',
            defaults={
                'email': 'priya@smartstudy.edu',
                'role': User.Role.LEARNER,
                'first_name': 'Priya',
                'last_name': 'Nair',
            }
        )
        second_learner.set_password('learner1234')
        second_learner.save()
        LearnerProfile.objects.get_or_create(user=second_learner)

        Payment.objects.get_or_create(
            razorpay_order_id='order_demo_created_002',
            defaults={
                'learner': second_learner,
                'course': paid_course,
                'amount_paise': int(paid_course.price * 100),
                'currency': 'INR',
                'status': Payment.Status.CREATED,
                'receipt_number': None,
            }
        )
        Payment.objects.get_or_create(
            razorpay_order_id='order_demo_failed_003',
            defaults={
                'learner': second_learner,
                'course': paid_course,
                'amount_paise': int(paid_course.price * 100),
                'currency': 'INR',
                'status': Payment.Status.FAILED,
                'receipt_number': None,
                'failure_reason': 'Card declined by issuing bank.',
            }
        )

        self.stdout.write(self.style.SUCCESS("SmartStudy database successfully seeded with realistic production entities!"))
