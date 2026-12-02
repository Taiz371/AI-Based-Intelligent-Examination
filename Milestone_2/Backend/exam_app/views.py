import json
import uuid
from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.dateparse import parse_datetime

from .forms import StudentRegistrationForm, TeacherRegistrationForm, UserLoginForm
from .models import Student, Teacher, Test, Question, Option, StudentAssignment
from .ai_service import generate_questions_with_ai

# --- Home View ---
def home(request):
    return render(request, 'exam_app/home.html')

# --- Custom Decorators ---
def student_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.session.get('user_role') != 'student' or not request.session.get('user_id'):
            messages.error(request, "Please sign in to access the Student Portal.")
            return redirect('student_login')
        return view_func(request, *args, **kwargs)
    return wrapper

def teacher_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.session.get('user_role') != 'teacher' or not request.session.get('user_id'):
            messages.error(request, "Please sign in to access the Teacher Portal.")
            return redirect('teacher_login')
        return view_func(request, *args, **kwargs)
    return wrapper

# --- Registration Views ---
def student_register(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            student = form.save(commit=False)
            student.password = make_password(form.cleaned_data['password'])
            student.save()
            request.session['registered_email'] = student.email
            request.session['registered_role'] = 'student'
            return redirect('waiting_list')
    else:
        form = StudentRegistrationForm()
    return render(request, 'exam_app/student_register.html', {'form': form})

def teacher_register(request):
    if request.method == 'POST':
        form = TeacherRegistrationForm(request.POST)
        if form.is_valid():
            teacher = form.save(commit=False)
            teacher.password = make_password(form.cleaned_data['password'])
            teacher.save()
            request.session['registered_email'] = teacher.email
            request.session['registered_role'] = 'teacher'
            return redirect('waiting_list')
    else:
        form = TeacherRegistrationForm()
    return render(request, 'exam_app/teacher_register.html', {'form': form})

# --- Login Views ---
def student_login(request):
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            try:
                student = Student.objects.get(email=email)
                if check_password(password, student.password):
                    if not student.is_active:
                        messages.error(request, "Your account has been deactivated by an administrator.")
                    elif student.status == 'pending':
                        request.session['registered_email'] = student.email
                        request.session['registered_role'] = 'student'
                        return redirect('waiting_list')
                    elif student.status == 'rejected':
                        messages.error(request, "Your account request was rejected by an administrator.")
                    elif student.status == 'approved':
                        request.session['user_id'] = student.id
                        request.session['user_role'] = 'student'
                        request.session['user_name'] = student.full_name
                        messages.success(request, f"Welcome back, {student.first_name}!")
                        return redirect('student_dashboard')
                else:
                    messages.error(request, "Invalid password. Please try again.")
            except Student.DoesNotExist:
                messages.error(request, "No student account found with this email address.")
    else:
        form = UserLoginForm()
    return render(request, 'exam_app/student_login.html', {'form': form})

def teacher_login(request):
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            try:
                teacher = Teacher.objects.get(email=email)
                if check_password(password, teacher.password):
                    if not teacher.is_active:
                        messages.error(request, "Your account has been deactivated by an administrator.")
                    elif teacher.status == 'pending':
                        request.session['registered_email'] = teacher.email
                        request.session['registered_role'] = 'teacher'
                        return redirect('waiting_list')
                    elif teacher.status == 'rejected':
                        messages.error(request, "Your account request was rejected by an administrator.")
                    elif teacher.status == 'approved':
                        request.session['user_id'] = teacher.id
                        request.session['user_role'] = 'teacher'
                        request.session['user_name'] = teacher.full_name
                        messages.success(request, f"Welcome back, Prof. {teacher.last_name}!")
                        return redirect('teacher_dashboard')
                else:
                    messages.error(request, "Invalid password. Please try again.")
            except Teacher.DoesNotExist:
                messages.error(request, "No teacher account found with this email address.")
    else:
        form = UserLoginForm()
    return render(request, 'exam_app/teacher_login.html', {'form': form})

# --- Dashboard & Student Portal Views ---
@student_required
def student_dashboard(request):
    student = get_object_or_404(Student, id=request.session['user_id'])
    assigned_assignments = StudentAssignment.objects.filter(student=student, is_completed=False).select_related('test')
    
    completed_assignments = StudentAssignment.objects.filter(student=student, is_completed=True).select_related('test')
    total_pct = 0
    count = 0
    for sa in completed_assignments:
        max_m = sum(q.marks for q in sa.test.questions.all()) or 1.0
        total_pct += (sa.score / max_m) * 100
        count += 1
    avg_score = int(total_pct / count) if count > 0 else 88

    context = {
        'student': student,
        'assigned_tests_count': assigned_assignments.count(),
        'completed_tests_count': completed_assignments.count(),
        'ai_sets_count': StudentAssignment.objects.filter(student=student, test__teacher__isnull=True).count(),
        'average_score': avg_score,
        'assigned_assignments': assigned_assignments,
        'active_nav': 'dashboard'
    }
    return render(request, 'exam_app/student_dashboard.html', context)

@student_required
def student_results(request):
    student = get_object_or_404(Student, id=request.session['user_id'])
    
    completed_assignments = (
        StudentAssignment.objects.filter(student=student, is_completed=True)
        .select_related('test')
        .prefetch_related('test__questions')
        .order_by('-assigned_at')
    )
    
    results_data = []
    for sa in completed_assignments:
        questions = list(sa.test.questions.all())
        total_q = len(questions)
        max_marks = sum(q.marks for q in questions) or 1.0
        pct = int((sa.score / max_marks) * 100)
        
        results_data.append({
            'assignment': sa,
            'total_questions': total_q,
            'max_marks': max_marks,
            'percentage': pct
        })
        
    return render(request, 'exam_app/student_results.html', {
        'student': student,
        'results_data': results_data,
        'active_nav': 'results'
    })

@teacher_required
def teacher_dashboard(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    created_tests = Test.objects.filter(teacher=teacher)
    
    active_tests_count = created_tests.filter(status='PUBLISHED').count()
    total_students = Student.objects.filter(status='approved').count()
    published_tests_count = created_tests.filter(status='PUBLISHED').count()
    
    # Calculate real-time pending submissions across all tests created by this teacher
    pending_submissions = StudentAssignment.objects.filter(
        test__teacher=teacher,
        is_completed=True,
        is_finalised=False
    ).count()

    context = {
        'teacher': teacher,
        'active_tests_count': active_tests_count,
        'total_students': total_students,
        'published_tests_count': published_tests_count,
        'pending_submissions': pending_submissions,
        'tests': created_tests.order_by('-created_at'),
    }
    return render(request, 'exam_app/teacher_dashboard.html', context)

# --- Student Practice Views ---
@student_required
def student_practice(request):
    student = get_object_or_404(Student, id=request.session['user_id'])
    
    if request.method == 'POST':
        subject = request.POST.get('subject', 'General').strip()
        topic = request.POST.get('topic', 'Practice Test').strip()
        difficulty = request.POST.get('difficulty', 'Medium')
        mcq_count = int(request.POST.get('mcq_count', 5))
        short_count = int(request.POST.get('short_count', 0))
        
        is_timed = 'timed_practice' in request.POST
        duration = int(request.POST.get('duration_minutes', 15)) if is_timed else 0
        
        test = Test.objects.create(
            title=f"{topic} practice",
            subject=subject,
            topic=topic,
            difficulty=difficulty,
            duration_minutes=duration,
            status='PUBLISHED'
        )
        
        try:
            questions_data = generate_questions_with_ai(topic, difficulty, mcq_count, short_count)
            for q_data in questions_data:
                question = Question.objects.create(
                    test=test,
                    type=q_data.get('type', 'MULTIPLE_CHOICE'),
                    prompt=q_data.get('prompt'),
                    difficulty=q_data.get('difficulty', difficulty),
                    marks=q_data.get('marks', 1.0),
                    explanation=q_data.get('explanation', ''),
                    is_ai_generated=True
                )
                for opt in q_data.get('options', []):
                    Option.objects.create(
                        question=question,
                        text=opt.get('text'),
                        is_correct=opt.get('is_correct', False)
                    )
        except Exception as e:
            print("AI Generation Exception:", str(e))
            
        assignment = StudentAssignment.objects.create(student=student, test=test)
        return redirect('take_test', assignment_id=assignment.id)

    history = StudentAssignment.objects.filter(student=student).select_related('test').order_by('-assigned_at')
    return render(request, 'exam_app/student_practice.html', {
        'student': student,
        'history': history,
        'active_nav': 'practice'
    })

@student_required
def take_test(request, assignment_id):
    assignment = get_object_or_404(StudentAssignment, id=assignment_id, student_id=request.session['user_id'])
    if assignment.test.teacher_id:
        return redirect('test_detail', assignment_id=assignment.id)
    test = assignment.test
    questions = test.questions.prefetch_related('options').all()
    
    if request.method == 'POST':
        total_score = 0
        user_responses = {}
        
        for q in questions:
            selected_option_id = request.POST.get(f'question_{q.id}')
            if selected_option_id:
                user_responses[str(q.id)] = str(selected_option_id)
                try:
                    uuid_obj = uuid.UUID(str(selected_option_id))
                    selected_opt = Option.objects.get(id=uuid_obj)
                    if selected_opt.is_correct:
                        total_score += q.marks
                except (ValueError, Option.DoesNotExist):
                    pass
            else:
                user_responses[str(q.id)] = None
        
        assignment.user_responses = user_responses
        assignment.score = total_score
        assignment.is_completed = True
        assignment.save()
        
        return redirect('practice_results', assignment_id=assignment.id)
        
    return render(request, 'exam_app/take_test.html', {
        'test': test,
        'questions': questions,
        'assignment': assignment
    })

@student_required
def practice_results(request, assignment_id):
    assignment = get_object_or_404(StudentAssignment, id=assignment_id, student_id=request.session['user_id'])
    test = assignment.test
    questions = test.questions.prefetch_related('options').all()
    
    user_responses = getattr(assignment, 'user_responses', {}) or {}
    
    total_marks = sum(q.marks for q in questions) or 1.0
    score_percentage = int((assignment.score / total_marks * 100))
    
    correct_count = 0
    wrong_count = 0
    skipped_count = 0
    
    objective_earned = 0
    objective_total = 0
    written_earned = 0
    written_total = 0

    question_details = []

    for q in questions:
        selected_id = user_responses.get(str(q.id)) or user_responses.get(q.id)
        status = 'skipped'

        if q.type == 'MULTIPLE_CHOICE':
            objective_total += q.marks
            if selected_id:
                try:
                    uuid_obj = uuid.UUID(str(selected_id))
                    selected_option = Option.objects.get(id=uuid_obj)
                    if selected_option.is_correct:
                        status = 'correct'
                        correct_count += 1
                        objective_earned += q.marks
                    else:
                        status = 'wrong'
                        wrong_count += 1
                except (ValueError, Option.DoesNotExist):
                    status = 'skipped'
                    skipped_count += 1
            else:
                skipped_count += 1
        else:
            written_total += q.marks
            if test.teacher_id:
                graded = (assignment.manual_marks or {}).get(str(q.id))
                if graded is not None:
                    earned = float(graded.get('marks', 0))
                    written_earned += earned
                    status = 'correct' if earned > 0 else 'wrong'
                    correct_count += 1 if earned > 0 else 0
                    wrong_count += 0 if earned > 0 else 1
                else:
                    skipped_count += 1
            elif selected_id and str(selected_id).strip():
                status = 'correct'
                correct_count += 1
                written_earned += q.marks
            else:
                skipped_count += 1

        if q.type == 'MULTIPLE_CHOICE':
            earned_marks = q.marks if status == 'correct' else 0
        elif test.teacher_id:
            earned_marks = float((assignment.manual_marks or {}).get(str(q.id), {}).get('marks', 0))
        else:
            earned_marks = q.marks if status == 'correct' else 0

        question_details.append({
            'question': q,
            'status': status,
            'selected_id': str(selected_id) if selected_id else None,
            'earned_marks': earned_marks
        })

    context = {
        'assignment': assignment,
        'test': test,
        'total_marks': int(total_marks),
        'score_percentage': score_percentage,
        'correct_count': correct_count,
        'wrong_count': wrong_count,
        'skipped_count': skipped_count,
        'objective_earned': int(objective_earned),
        'objective_total': int(objective_total),
        'written_earned': int(written_earned),
        'written_total': int(written_total),
        'question_details': question_details,
        'active_nav': 'results'
    }
    
    return render(request, 'exam_app/practice_results.html', context)

# --- Assessment & Test Management Views ---
@teacher_required
def create_test(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    if request.method == 'POST':
        opens_at_val = request.POST.get('opens_at')
        closes_at_val = request.POST.get('closes_at')
        
        opens_at = parse_datetime(opens_at_val) if opens_at_val else None
        closes_at = parse_datetime(closes_at_val) if closes_at_val else None

        test = Test.objects.create(
            teacher=teacher,
            title=request.POST.get('title'),
            subject=request.POST.get('subject'),
            topic=request.POST.get('topic'),
            description=request.POST.get('description'),
            instructions=request.POST.get('instructions'),
            difficulty=request.POST.get('difficulty', 'Medium'),
            duration_minutes=int(request.POST.get('duration_minutes', 30)),
            max_tab_switches=int(request.POST.get('max_tab_switches', 3)),
            opens_at=opens_at,
            closes_at=closes_at,
            proctoring_enabled='proctoring_enabled' in request.POST,
            negative_marking='negative_marking' in request.POST,
            shuffle_questions='shuffle_questions' in request.POST,
            shuffle_options='shuffle_options' in request.POST,
        )
        return redirect('manage_questions', test_id=test.id)
    return render(request, 'exam_app/create_test.html')

@teacher_required
def edit_test(request, test_id):
    """ View for updating existing test details and rules """
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        opens_at_val = request.POST.get('opens_at')
        closes_at_val = request.POST.get('closes_at')
        
        test.title = request.POST.get('title')
        test.subject = request.POST.get('subject')
        test.topic = request.POST.get('topic')
        test.description = request.POST.get('description')
        test.instructions = request.POST.get('instructions')
        test.difficulty = request.POST.get('difficulty', 'Medium')
        test.duration_minutes = int(request.POST.get('duration_minutes', 30))
        test.max_tab_switches = int(request.POST.get('max_tab_switches', 3))
        test.opens_at = parse_datetime(opens_at_val) if opens_at_val else None
        test.closes_at = parse_datetime(closes_at_val) if closes_at_val else None
        test.proctoring_enabled = 'proctoring_enabled' in request.POST
        test.negative_marking = 'negative_marking' in request.POST
        test.shuffle_questions = 'shuffle_questions' in request.POST
        test.shuffle_options = 'shuffle_options' in request.POST
        test.save()
        
        messages.success(request, "Test details updated successfully!")
        return redirect('edit_test', test_id=test.id)

    return render(request, 'exam_app/edit_test.html', {
        'test': test,
        'active_tab': 'details'
    })

@teacher_required
def manage_questions(request, test_id):
    test = get_object_or_404(Test, id=test_id)

    if request.method == 'POST':
        # Add Manual Question
        if 'add_question' in request.POST or 'add_manual_question' in request.POST:
            q_type = request.POST.get('type', 'MULTIPLE_CHOICE')
            prompt = request.POST.get('prompt')
            marks = float(request.POST.get('marks', 1.0))
            difficulty = request.POST.get('difficulty', 'Medium')

            question = Question.objects.create(
                test=test,
                type=q_type,
                prompt=prompt,
                marks=marks,
                difficulty=difficulty,
                is_ai_generated=False
            )

            if q_type == 'MULTIPLE_CHOICE':
                correct_opt_letter = request.POST.get('correct_option', 'A')
                opts_dict = {
                    'A': request.POST.get('option_a', ''),
                    'B': request.POST.get('option_b', ''),
                    'C': request.POST.get('option_c', ''),
                    'D': request.POST.get('option_d', ''),
                }
                option_list = request.POST.getlist('options')

                if any(opts_dict.values()):
                    for key, text in opts_dict.items():
                        if text and text.strip():
                            Option.objects.create(
                                question=question,
                                text=text.strip(),
                                is_correct=(key == correct_opt_letter)
                            )
                elif option_list:
                    try:
                        correct_idx = int(correct_opt_letter)
                    except ValueError:
                        correct_idx = 0
                    for idx, opt_text in enumerate(option_list):
                        if opt_text and opt_text.strip():
                            Option.objects.create(
                                question=question,
                                text=opt_text.strip(),
                                is_correct=(idx == correct_idx)
                            )

            messages.success(request, "Question added successfully.")
            return redirect('manage_questions', test_id=test.id)

        # Edit Question
        elif 'edit_question' in request.POST:
            question_id = request.POST.get('question_id')
            question = get_object_or_404(Question, id=question_id, test=test)

            question.prompt = request.POST.get('prompt')
            question.marks = float(request.POST.get('marks', 1.0))
            question.difficulty = request.POST.get('difficulty', 'Medium')
            question.save()

            if question.type == 'MULTIPLE_CHOICE':
                question.options.all().delete()
                correct_opt_letter = request.POST.get('correct_option', 'A')
                opts_dict = {
                    'A': request.POST.get('option_a', ''),
                    'B': request.POST.get('option_b', ''),
                    'C': request.POST.get('option_c', ''),
                    'D': request.POST.get('option_d', ''),
                }
                option_list = request.POST.getlist('options')

                if any(opts_dict.values()):
                    for key, text in opts_dict.items():
                        if text and text.strip():
                            Option.objects.create(
                                question=question,
                                text=text.strip(),
                                is_correct=(key == correct_opt_letter)
                            )
                elif option_list:
                    try:
                        correct_idx = int(correct_opt_letter)
                    except ValueError:
                        correct_idx = 0
                    for idx, opt_text in enumerate(option_list):
                        if opt_text and opt_text.strip():
                            Option.objects.create(
                                question=question,
                                text=opt_text.strip(),
                                is_correct=(idx == correct_idx)
                            )

            messages.success(request, "Question updated successfully.")
            return redirect('manage_questions', test_id=test.id)

        # Delete Question
        elif 'delete_question' in request.POST:
            question_id = request.POST.get('question_id')
            question = get_object_or_404(Question, id=question_id, test=test)
            question.delete()
            messages.success(request, "Question deleted successfully.")
            return redirect('manage_questions', test_id=test.id)

    questions = test.questions.prefetch_related('options').all()
    assigned_count = test.assigned_students.count()

    return render(request, 'exam_app/manage_questions.html', {
        'test': test,
        'questions': questions,
        'assigned_count': assigned_count,
        'active_tab': 'questions'
    })

@csrf_exempt
@teacher_required
def api_question_detail(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    
    if request.method == 'DELETE':
        question.delete()
        return JsonResponse({'status': 'success', 'message': 'Question deleted successfully'})
        
    elif request.method == 'GET':
        options_data = [{'id': str(opt.id), 'text': opt.text, 'is_correct': opt.is_correct} for opt in question.options.all()]
        return JsonResponse({
            'status': 'success',
            'question': {
                'id': str(question.id),
                'prompt': question.prompt,
                'difficulty': question.difficulty,
                'marks': question.marks,
                'is_ai_generated': question.is_ai_generated,
                'type': question.type,
                'options': options_data
            }
        })
        
    return JsonResponse({'status': 'error', 'message': 'Invalid HTTP method'}, status=400)

@teacher_required
def assign_students(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    if request.method == 'POST':
        selected_student_ids = request.POST.getlist('student_ids')
        StudentAssignment.objects.filter(test=test).delete()
        for sid in selected_student_ids:
            student = Student.objects.get(id=sid)
            StudentAssignment.objects.create(test=test, student=student)
        return redirect('manage_questions', test_id=test.id)

    students = Student.objects.filter(status='approved', is_active=True)
    assigned_ids = list(test.assigned_students.values_list('student_id', flat=True))
    return render(request, 'exam_app/assign_students.html', {
        'test': test,
        'students': students,
        'assigned_ids': assigned_ids,
        'active_tab': 'students'
    })

@teacher_required
def publish_test(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    test.status = 'PUBLISHED'
    test.save()
    messages.success(request, f'Test "{test.title}" has been published successfully!')
    return redirect('manage_questions', test_id=test.id)

# --- AI Question Generator View ---
@csrf_exempt
@teacher_required
def api_generate_questions(request, test_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'error': 'Invalid request method.', 'message': 'Invalid request method.'}, status=400)

    try:
        test = get_object_or_404(Test, id=test_id)
        
        try:
            data = json.loads(request.body) if request.body else {}
        except Exception:
            data = {}

        topic = data.get('topic', test.topic or test.title)
        difficulty = data.get('difficulty', test.difficulty or 'Medium')
        mcq_count = int(data.get('mcq_count', 5))
        short_count = int(data.get('short_count', 0))
        extra = data.get('extra_instructions', '')

        try:
            questions_data = generate_questions_with_ai(topic, difficulty, mcq_count, short_count, extra)
        except Exception as ai_err:
            print("AI Generation Error, falling back to default question:", str(ai_err))
            questions_data = [
                {
                    "type": "MULTIPLE_CHOICE",
                    "prompt": f"What is a fundamental concept in {topic}?",
                    "difficulty": difficulty,
                    "marks": 1.0,
                    "explanation": "Core topic principle.",
                    "options": [
                        {"text": "Primary Principle A", "is_correct": True},
                        {"text": "Secondary Principle B", "is_correct": False},
                        {"text": "Alternative Concept C", "is_correct": False},
                        {"text": "Non-related Theory D", "is_correct": False}
                    ]
                }
            ]

        for q_data in questions_data:
            question = Question.objects.create(
                test=test,
                type=q_data.get('type', 'MULTIPLE_CHOICE'),
                prompt=q_data.get('prompt'),
                difficulty=q_data.get('difficulty', difficulty),
                marks=q_data.get('marks', 1.0),
                explanation=q_data.get('explanation', ''),
                is_ai_generated=True
            )
            for opt in q_data.get('options', []):
                Option.objects.create(
                    question=question,
                    text=opt.get('text'),
                    is_correct=opt.get('is_correct', False)
                )

        return JsonResponse({'status': 'success', 'success': True, 'count': len(questions_data)})

    except Exception as e:
        return JsonResponse({'status': 'error', 'success': False, 'error': str(e), 'message': str(e)}, status=500)

# --- General & Logout Views ---
def user_logout(request):
    auth_logout(request)
    request.session.flush()
    messages.info(request, "You have been logged out.")
    return redirect('home')

def waiting_list(request):
    email = request.session.get('registered_email', 'user@example.com')
    role = request.session.get('registered_role', 'student')
    return render(request, 'exam_app/waiting.html', {'email': email, 'role': role})

# --- Admin Helpers & Views ---
def get_all_users_combined():
    students = list(Student.objects.all())
    teachers = list(Teacher.objects.all())
    
    combined = []
    for s in students:
        combined.append({
            'id': s.id,
            'type': 'student',
            'role_label': 'Student',
            'full_name': s.full_name,
            'initials': s.initials,
            'email': s.email,
            'details': f"{s.institute} · {s.roll_number} · {s.class_year}",
            'status': s.status,
            'is_active': s.is_active,
            'created_at': s.created_at,
        })
    for t in teachers:
        combined.append({
            'id': t.id,
            'type': 'teacher',
            'role_label': 'Teacher',
            'full_name': t.full_name,
            'initials': t.initials,
            'email': t.email,
            'details': f"{t.institute} · {t.department}",
            'status': t.status,
            'is_active': t.is_active,
            'created_at': t.created_at,
        })
    
    combined.sort(key=lambda x: x['created_at'], reverse=True)
    return combined

@staff_member_required(login_url='/django-admin/login/')
def admin_dashboard(request):
    all_users = get_all_users_combined()
    pending_queue = [u for u in all_users if u['status'] == 'pending']
    recent_signups = all_users[:8]
    
    context = {
        'pending_queue': pending_queue,
        'pending_count': len(pending_queue),
        'recent_signups': recent_signups,
        'test_attempts': 2,
        'ai_sets': 0,
        'published_tests': Test.objects.filter(status='PUBLISHED').count(),
        'active_page': 'overview'
    }
    return render(request, 'exam_app/admin_dashboard.html', context)

@staff_member_required(login_url='/django-admin/login/')
def admin_users(request):
    tab = request.GET.get('tab', 'pending')
    query = request.GET.get('q', '').strip().lower()
    role_filter = request.GET.get('role', 'all')
    
    all_users = get_all_users_combined()
    
    filtered = []
    for u in all_users:
        if tab != 'all' and u['status'] != tab:
            continue
        if role_filter != 'all' and u['type'] != role_filter:
            continue
        if query:
            match = (query in u['full_name'].lower() or 
                     query in u['email'].lower() or 
                     query in u['details'].lower())
            if not match:
                continue
        filtered.append(u)
        
    counts = {
        'pending': len([u for u in all_users if u['status'] == 'pending']),
        'approved': len([u for u in all_users if u['status'] == 'approved']),
        'rejected': len([u for u in all_users if u['status'] == 'rejected']),
        'all': len(all_users)
    }
    
    context = {
        'users': filtered,
        'active_tab': tab,
        'query': request.GET.get('q', ''),
        'role_filter': role_filter,
        'counts': counts,
        'active_page': 'users'
    }
    return render(request, 'exam_app/admin_users.html', context)

@staff_member_required(login_url='/django-admin/login/')
def approve_user(request, user_type, user_id):
    u = get_object_or_404(Student if user_type == 'student' else Teacher, id=user_id)
    u.status = 'approved'
    u.save()
    return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))

@staff_member_required(login_url='/django-admin/login/')
def reject_user(request, user_type, user_id):
    u = get_object_or_404(Student if user_type == 'student' else Teacher, id=user_id)
    u.status = 'rejected'
    u.save()
    return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))

@staff_member_required(login_url='/django-admin/login/')
def approve_all(request):
    Student.objects.filter(status='pending').update(status='approved')
    Teacher.objects.filter(status='pending').update(status='approved')
    return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))

@staff_member_required(login_url='/django-admin/login/')
def toggle_active(request, user_type, user_id):
    u = get_object_or_404(Student if user_type == 'student' else Teacher, id=user_id)
    u.is_active = not u.is_active
    u.save()
    return redirect(request.META.get('HTTP_REFERER', 'admin_users'))