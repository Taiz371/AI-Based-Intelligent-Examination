"""Teacher portal pages: dashboard, tests, results overview, students, profile.

All numbers are computed in one place (`_collect`) so the dashboard, tests list, results and students
pages always agree with each other.
"""
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import proctoring as pr
from .forms import TeacherProfileForm, ChangePasswordForm
from .models import Teacher, Student, Test, Question, Option, StudentAssignment
from .views import teacher_required, owned_test


# ----------------------------------------------------------------------------------------------
# shared data collection
# ----------------------------------------------------------------------------------------------
def _pct(score, total):
    return int(round(score / total * 100)) if total else 0


def _collect(teacher):
    """One pass over the teacher's tests + attempts. Returns (test_rows, attempts)."""
    tests = list(Test.objects.filter(teacher=teacher).prefetch_related('questions').order_by('-created_at'))
    attempts = list(StudentAssignment.objects.filter(test__teacher=teacher)
                    .select_related('student', 'test').prefetch_related('proctor_events'))
    by_test = {}
    for a in attempts:
        by_test.setdefault(a.test_id, []).append(a)

    rows = []
    for t in tests:
        group = by_test.get(t.id, [])
        marks = pr.total_marks(t)
        done = [a for a in group if a.is_completed]
        scores = [_pct(a.score, marks) for a in done]
        flagged = [a for a in group if (a.started_at or a.is_completed) and pr.is_flagged(a)]
        rows.append({
            'test': t, 'questions': len(t.questions.all()), 'marks': marks,
            'assigned': len(group), 'submitted': len(done),
            'in_progress': sum(1 for a in group if a.started_at and not a.is_completed),
            'awaiting': sum(1 for a in done if not a.is_finalised),
            'flagged': len(flagged), 'flagged_attempts': flagged,
            'avg': int(sum(scores) / len(scores)) if scores else None,
            'highest': max(scores) if scores else None,
            'lowest': min(scores) if scores else None,
            'completion': int(len(done) / len(group) * 100) if group else 0,
            'scores': scores,
        })
    return rows, attempts


def _buckets(scores):
    counts = [0] * 5
    for s in scores:
        counts[min(max(int(s) - 1, 0) // 20, 4) if s > 0 else 0] += 1
    top = max(counts) or 1
    labels = ['0-20', '21-40', '41-60', '61-80', '81-100']
    return [{'label': l, 'count': c, 'pct': int(c / top * 100)} for l, c in zip(labels, counts)]


# ----------------------------------------------------------------------------------------------
# dashboard
# ----------------------------------------------------------------------------------------------
@teacher_required
def teacher_dashboard(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    rows, attempts = _collect(teacher)

    attention, live = [], []
    for a in attempts:
        if a.is_completed and not a.is_finalised:
            attention.append({'kind': 'grade', 'a': a, 'when': a.submitted_at, 'text': 'Waiting for review'})
        if (a.started_at or a.is_completed) and pr.is_flagged(a):
            attention.append({'kind': 'flag', 'a': a, 'when': a.submitted_at or a.started_at,
                              'text': f'Suspicion {a.suspicion_score}/100'})
        if a.started_at and not a.is_completed and pr.remaining_seconds(a) > 0:
            live.append(a)
    attention.sort(key=lambda x: (x['kind'] != 'flag', -(x['when'].timestamp() if x['when'] else 0)))
    all_scores = [s for r in rows for s in r['scores']]

    return render(request, 'exam_app/teacher_dashboard.html', {
        'teacher': teacher, 'active_nav': 'dashboard', 'today': timezone.now(),
        'published_tests_count': sum(1 for r in rows if r['test'].status == 'PUBLISHED'),
        'draft_tests_count': sum(1 for r in rows if r['test'].status == 'DRAFT'),
        'total_students': len({a.student_id for a in attempts}),
        'pending_submissions': sum(r['awaiting'] for r in rows),
        'flagged_total': sum(r['flagged'] for r in rows),
        'class_average': int(sum(all_scores) / len(all_scores)) if all_scores else None,
        'submissions_total': len(all_scores),
        'live_count': len(live), 'live_now': live[:6],
        'attention': attention[:8], 'attention_total': len(attention),
        'test_rows': rows[:6], 'test_total': len(rows),
        'score_buckets': _buckets(all_scores),
    })


# ----------------------------------------------------------------------------------------------
# tests list (search / filter / actions)
# ----------------------------------------------------------------------------------------------
@teacher_required
def teacher_tests(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    rows, _ = _collect(teacher)
    status = request.GET.get('status', 'all').upper()
    q = (request.GET.get('q') or '').strip().lower()
    counts = {'ALL': len(rows)}
    for r in rows:
        counts[r['test'].status] = counts.get(r['test'].status, 0) + 1
    shown = [r for r in rows
             if (status == 'ALL' or r['test'].status == status)
             and (not q or q in r['test'].title.lower() or q in (r['test'].subject or '').lower())]
    return render(request, 'exam_app/teacher_tests.html', {
        'rows': shown, 'counts': counts, 'status': status, 'q': request.GET.get('q', ''),
        'active_nav': 'tests',
    })


@teacher_required
@require_POST
def duplicate_test(request, test_id):
    src = owned_test(request, test_id)
    with transaction.atomic():
        copy = Test.objects.get(pk=src.pk)
        copy.pk = None
        copy.id = None          # UUID default regenerates
        copy._state.adding = True
        copy.title = f'Copy of {src.title}'[:255]
        copy.status = 'DRAFT'
        copy.opens_at = copy.closes_at = None
        copy.save()
        for q in src.questions.prefetch_related('options'):
            opts = list(q.options.all())
            q.pk = None
            q.id = None
            q._state.adding = True
            q.test = copy
            q.save()
            Option.objects.bulk_create([Option(question=q, text=o.text, is_correct=o.is_correct) for o in opts])
    messages.success(request, f'Duplicated as "{copy.title}" (draft, no students assigned).')
    return redirect('manage_questions', test_id=copy.id)


@teacher_required
@require_POST
def delete_test(request, test_id):
    test = owned_test(request, test_id)
    if test.assigned_students.exclude(started_at=None).exists():
        messages.error(request, 'This test has student attempts, so it cannot be deleted. Close it instead.')
        return redirect('teacher_tests')
    title = test.title
    test.delete()
    messages.success(request, f'"{title}" was deleted.')
    return redirect('teacher_tests')


# ----------------------------------------------------------------------------------------------
# results overview (all tests)
# ----------------------------------------------------------------------------------------------
@teacher_required
def teacher_results(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    rows, attempts = _collect(teacher)
    with_data = [r for r in rows if r['submitted'] or r['in_progress']]
    all_scores = [s for r in rows for s in r['scores']]
    recent = sorted([a for a in attempts if a.is_completed and a.submitted_at],
                    key=lambda a: a.submitted_at, reverse=True)[:10]
    for a in recent:
        a.pct = _pct(a.score, pr.total_marks(a.test))
    return render(request, 'exam_app/teacher_results.html', {
        'rows': with_data, 'recent': recent, 'active_nav': 'results',
        'score_buckets': _buckets(all_scores),
        'stats': {
            'submissions': len(all_scores),
            'average': int(sum(all_scores) / len(all_scores)) if all_scores else None,
            'pass_rate': int(sum(1 for s in all_scores if s >= 40) / len(all_scores) * 100) if all_scores else None,
            'to_review': sum(r['awaiting'] for r in rows), 'flagged': sum(r['flagged'] for r in rows),
        },
    })


# ----------------------------------------------------------------------------------------------
# students (everyone who has been assigned one of my tests)
# ----------------------------------------------------------------------------------------------
@teacher_required
def teacher_students(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    _, attempts = _collect(teacher)
    people = {}
    for a in attempts:
        s = people.setdefault(a.student_id, {'student': a.student, 'assigned': 0, 'done': 0, 'scores': [],
                                             'flags': 0, 'last': None})
        s['assigned'] += 1
        if a.is_completed:
            s['done'] += 1
            s['scores'].append(_pct(a.score, pr.total_marks(a.test)))
        if (a.started_at or a.is_completed) and pr.is_flagged(a):
            s['flags'] += 1
        when = a.submitted_at or a.started_at
        if when and (s['last'] is None or when > s['last']):
            s['last'] = when
    rows = []
    for s in people.values():
        s['avg'] = int(sum(s['scores']) / len(s['scores'])) if s['scores'] else None
        s['at_risk'] = (s['avg'] is not None and s['avg'] < 40) or s['flags'] > 0
        rows.append(s)

    q = (request.GET.get('q') or '').strip().lower()
    f = request.GET.get('filter', 'all')
    if q:
        rows = [r for r in rows if q in r['student'].full_name.lower() or q in r['student'].roll_number.lower()
                or q in r['student'].email.lower()]
    if f == 'risk':
        rows = [r for r in rows if r['at_risk']]
    elif f == 'top':
        rows = [r for r in rows if r['avg'] is not None and r['avg'] >= 75]
    rows.sort(key=lambda r: r['student'].first_name.lower())
    return render(request, 'exam_app/teacher_students.html', {
        'rows': rows, 'q': request.GET.get('q', ''), 'filter': f, 'total': len(people),
        'active_nav': 'students',
    })


@teacher_required
def teacher_student_detail(request, student_id):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    student = get_object_or_404(Student, id=student_id)
    attempts = list(StudentAssignment.objects.filter(student=student, test__teacher=teacher)
                    .select_related('test').prefetch_related('test__questions', 'proctor_events')
                    .order_by('-assigned_at'))
    if not attempts:
        messages.error(request, 'That student has not been assigned any of your tests.')
        return redirect('teacher_students')
    items = []
    for a in attempts:
        marks = pr.total_marks(a.test)
        items.append({'a': a, 'pct': _pct(a.score, marks) if a.is_completed else None, 'marks': marks,
                      'state': pr.assignment_state(a), 'flagged': pr.is_flagged(a) if (a.started_at or a.is_completed) else False})
    scores = [i['pct'] for i in items if i['pct'] is not None]
    return render(request, 'exam_app/teacher_student_detail.html', {
        'student': student, 'items': items, 'active_nav': 'students',
        'avg': int(sum(scores) / len(scores)) if scores else None,
        'flags': sum(1 for i in items if i['flagged']),
    })


# ----------------------------------------------------------------------------------------------
# profile
# ----------------------------------------------------------------------------------------------
@teacher_required
def teacher_profile(request):
    teacher = get_object_or_404(Teacher, id=request.session['user_id'])
    profile_form = TeacherProfileForm(instance=teacher)
    password_form = ChangePasswordForm(teacher=teacher)

    if request.method == 'POST':
        which = request.POST.get('form')
        if which == 'profile':
            profile_form = TeacherProfileForm(request.POST, instance=teacher)
            if profile_form.is_valid():
                profile_form.save()
                request.session['user_name'] = teacher.full_name
                messages.success(request, 'Profile updated.')
                return redirect('teacher_profile')
        elif which == 'password':
            password_form = ChangePasswordForm(request.POST, teacher=teacher)
            if password_form.is_valid():
                teacher.password = make_password(password_form.cleaned_data['new_password'])
                teacher.save(update_fields=['password'])
                messages.success(request, 'Password changed.')
                return redirect('teacher_profile')

    rows, attempts = _collect(teacher)
    return render(request, 'exam_app/teacher_profile.html', {
        'teacher': teacher, 'profile_form': profile_form, 'password_form': password_form,
        'active_nav': 'profile', 'open_form': request.POST.get('form') if request.method == 'POST' else '',
        'totals': {
            'tests': len(rows), 'questions': sum(r['questions'] for r in rows),
            'students': len({a.student_id for a in attempts}),
            'graded': sum(1 for a in attempts if a.is_completed and a.is_finalised),
        },
    })
