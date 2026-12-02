import csv
import json
import random
from functools import wraps

from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Student, Test, StudentAssignment
from .views import student_required, teacher_required
from . import proctoring as pr


# ======================================================================
# Helpers
# ======================================================================
def api_student_required(view_func):
    """Like student_required, but answers JSON 401 instead of redirecting (used by fetch())."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.session.get('user_role') != 'student' or not request.session.get('user_id'):
            return JsonResponse({'status': 'unauthorized'}, status=401)
        return view_func(request, *args, **kwargs)
    return wrapper


def _own_assignment(request, assignment_id):
    """A teacher-assigned attempt that belongs to the logged-in student."""
    return get_object_or_404(
        StudentAssignment.objects.select_related('test', 'student'),
        id=assignment_id,
        student_id=request.session['user_id'],
        test__teacher__isnull=False,
    )


def _body(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return {}


def _result_url(a):
    return reverse('practice_results', args=[a.id])


def _token_error(a, token):
    """None when `token` is the one active session for this attempt, else a JSON error."""
    if a.is_completed:
        return JsonResponse({'status': 'submitted', 'redirect': _result_url(a)}, status=410)
    if not token or token != a.session_token:
        return JsonResponse({
            'status': 'conflict',
            'message': 'This exam was opened in another window or device.'
        }, status=409)
    return None


def _merge_progress(a, data):
    """Merge autosaved answers / flags from the client into the attempt (only this test's questions)."""
    valid = {str(i) for i in a.test.questions.values_list('id', flat=True)}
    answers = dict(a.user_responses or {})
    for qid, val in (data.get('answers') or {}).items():
        if qid not in valid:
            continue
        if isinstance(val, list):
            answers[qid] = [str(x) for x in val][:20]
        elif val in (None, ''):
            answers[qid] = None
        else:
            answers[qid] = str(val)[:20000]
    a.user_responses = answers
    flagged = data.get('flagged')
    if isinstance(flagged, list):
        a.flagged_questions = [q for q in map(str, flagged) if q in valid]
    a.last_heartbeat = timezone.now()


def _pct(score, total):
    return int(round(score / total * 100)) if total else 0


# ======================================================================
# Student: My Tests (To do / Upcoming / Completed)
# ======================================================================
@student_required
def student_my_tests(request):
    student = get_object_or_404(Student, id=request.session['user_id'])
    now = timezone.now()
    qs = (StudentAssignment.objects.filter(student=student, test__teacher__isnull=False)
          .select_related('test', 'test__teacher').prefetch_related('test__questions')
          .order_by('-assigned_at'))

    todo, upcoming, completed = [], [], []
    for a in qs:
        pr.auto_close_if_expired(a, now)
        state = pr.assignment_state(a, now)
        if a.test.status == 'DRAFT' and state != 'completed':
            continue
        marks = pr.total_marks(a.test)
        item = {
            'a': a, 'test': a.test, 'state': state,
            'total_q': len(a.test.questions.all()), 'total_marks': marks,
            'pct': _pct(a.score, marks), 'when': a.submitted_at or a.assigned_at,
        }
        if state in ('open', 'in_progress'):
            todo.append(item)
        elif state == 'upcoming':
            upcoming.append(item)
        else:
            completed.append(item)   # completed + missed

    tabs = [
        {'key': 'todo', 'label': 'To do', 'items': todo, 'empty': "You're all caught up — nothing to do right now."},
        {'key': 'upcoming', 'label': 'Upcoming', 'items': upcoming, 'empty': 'No tests are scheduled yet.'},
        {'key': 'completed', 'label': 'Completed', 'items': completed, 'empty': "You haven't completed any tests yet."},
    ]
    return render(request, 'exam_app/student_my_tests.html', {
        'student': student, 'tabs': tabs, 'active_nav': 'my_tests'
    })


# ======================================================================
# Student: test details + camera check, start, exam page
# ======================================================================
@student_required
def test_detail(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    pr.auto_close_if_expired(a)
    if a.is_completed:
        return redirect('practice_results', assignment_id=a.id)
    test = a.test
    return render(request, 'exam_app/student_test_detail.html', {
        'a': a, 'test': test, 'state': pr.assignment_state(a),
        'question_count': test.questions.count(), 'total_marks': pr.total_marks(test),
        'active_nav': 'my_tests',
    })


@student_required
@require_POST
def test_start(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    if a.is_completed:
        return redirect('practice_results', assignment_id=a.id)
    state = pr.assignment_state(a)
    if state in ('upcoming', 'missed'):
        messages.error(request, 'This test is not open right now.')
        return redirect('test_detail', assignment_id=a.id)
    if a.test.status != 'PUBLISHED':
        messages.error(request, 'This test is not available.')
        return redirect('student_my_tests')
    if not a.started_at:         # standard timer start
        a.started_at = timezone.now()
        a.save(update_fields=['started_at'])
    return redirect('exam_page', assignment_id=a.id)


@student_required
def exam_page(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    pr.auto_close_if_expired(a)
    if a.is_completed:
        return redirect('practice_results', assignment_id=a.id)
    if not a.started_at:
        return redirect('test_detail', assignment_id=a.id)

    test = a.test
    questions = list(test.questions.prefetch_related('options').all())
    rng = random.Random(str(a.id))       # converted to string to safely seed with int or UUID
    if test.shuffle_questions:
        rng.shuffle(questions)
    payload = []
    for q in questions:
        opts = [{'id': str(o.id), 'text': o.text} for o in q.options.all()]   # hide is_correct
        if test.shuffle_options:
            rng.shuffle(opts)
        payload.append({
            'id': str(q.id), 'type': q.type, 'prompt': q.prompt,
            'marks': q.marks, 'options': opts
        })
    data = {
        'title': test.title, 'proctoring': test.proctoring_enabled,
        'maxLeaves': test.max_tab_switches, 'questions': payload,
        'urls': {
            'session': reverse('api_exam_session', args=[a.id]),
            'sync': reverse('api_exam_sync', args=[a.id]),
            'event': reverse('api_exam_event', args=[a.id]),
            'submit': reverse('api_exam_submit', args=[a.id]),
            'list': reverse('student_my_tests'),
        },
        'tokenKey': f'exam_token_{a.id}',
    }
    return render(request, 'exam_app/student_exam.html', {'a': a, 'test': test, 'exam_data': data})


# ======================================================================
# Student: exam JSON APIs (session / autosave+heartbeat / events / submit)
# ======================================================================
@api_student_required
@require_POST
def api_exam_session(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    now = timezone.now()
    token = str(_body(request).get('token') or '')
    if a.is_completed:
        return JsonResponse({'status': 'submitted', 'redirect': _result_url(a)}, status=410)
    if not a.started_at:
        return JsonResponse({'status': 'not_started'}, status=400)
    if pr.remaining_seconds(a, now) <= 0:
        pr.finalize_submission(a)
        return JsonResponse({'status': 'submitted', 'redirect': _result_url(a)}, status=410)

    if a.session_token and token != a.session_token and pr.session_is_active(a, now):
        pr.log_event(a, 'SESSION_CONFLICT', {'ua': request.META.get('HTTP_USER_AGENT', '')[:120]})
        return JsonResponse({
            'status': 'conflict',
            'message': 'This exam is already open in another window or device. '
                       'Close it there, or wait about 20 seconds, then try again.'
        }, status=409)

    resumed = bool(a.session_token) and a.last_heartbeat is not None
    new_session = not (token and token == a.session_token)
    a.session_token = token if not new_session else pr.new_token()
    a.last_heartbeat = now
    a.save(update_fields=['session_token', 'last_heartbeat'])
    if resumed:
        pr.log_event(a, 'PAGE_RELOADED', {'new_session': new_session})
    return JsonResponse({
        'status': 'ok', 'token': a.session_token, 'remaining': pr.remaining_seconds(a, now),
        'answers': a.user_responses or {}, 'flagged': a.flagged_questions or [],
    })


@api_student_required
@require_POST
def api_exam_sync(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    data = _body(request)
    err = _token_error(a, str(data.get('token') or ''))
    if err:
        return err
    _merge_progress(a, data)
    remaining = pr.remaining_seconds(a)
    if remaining <= 0:
        pr.finalize_submission(a)
        return JsonResponse({'status': 'submitted', 'redirect': _result_url(a)})
    a.save(update_fields=['user_responses', 'flagged_questions', 'last_heartbeat'])
    return JsonResponse({'status': 'ok', 'remaining': remaining})


@api_student_required
@require_POST
def api_exam_event(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    data = _body(request)
    err = _token_error(a, str(data.get('token') or ''))
    if err:
        return err
    for ev in (data.get('events') or [])[:20]:
        if isinstance(ev, dict):
            pr.log_event(a, str(ev.get('type') or ''), ev.get('detail'))
    a.last_heartbeat = timezone.now()
    a.save(update_fields=['last_heartbeat'])
    _, leaves = pr.event_summary(a)
    return JsonResponse({
        'status': 'ok', 'leaves': leaves, 'max_leaves': a.test.max_tab_switches,
        'flagged': pr.is_flagged(a)
    })


@api_student_required
@require_POST
def api_exam_submit(request, assignment_id):
    a = _own_assignment(request, assignment_id)
    data = _body(request)
    err = _token_error(a, str(data.get('token') or ''))
    if err:
        return err
    _merge_progress(a, data)
    pr.finalize_submission(a)
    return JsonResponse({'status': 'submitted', 'redirect': _result_url(a)})


# ======================================================================
# Teacher: results table, attempt review, grading, finalising, CSV
# ======================================================================
def _teacher_test(request, test_id):
    return get_object_or_404(Test, id=test_id, teacher_id=request.session['user_id'])


def _row_status(a, has_written, now):
    state = pr.assignment_state(a, now)
    if state == 'completed':
        return ('Finalised', 'done') if a.is_finalised else (
            ('Ready to review', 'review') if has_written else ('Submitted', 'done'))
    return {'in_progress': ('In progress', 'live'), 'missed': ('Missed', 'bad'),
            'upcoming': ('Not started', 'idle'), 'open': ('Not started', 'idle')}[state]


@teacher_required
def test_results(request, test_id):
    test = _teacher_test(request, test_id)
    now = timezone.now()
    questions = list(test.questions.all())
    marks = sum(q.marks for q in questions) or 1.0
    has_written = any(q.type in ('SHORT_ANSWER', 'LONG_ANSWER') for q in questions)

    rows, scores = [], []
    in_progress = not_started = missed = flagged = awaiting = submitted = finalised = 0

    # Track per-question correctness for Accuracy analytics
    question_correct_counts = {q.id: 0 for q in questions}

    for a in test.assigned_students.select_related('student').order_by('student__first_name'):
        pr.auto_close_if_expired(a, now)
        label, tone = _row_status(a, has_written, now)
        is_flag = pr.is_flagged(a) if (a.started_at or a.is_completed) else False

        if a.is_completed:
            submitted += 1
            pct_score = _pct(a.score, marks)
            scores.append(pct_score)
            if a.is_finalised:
                finalised += 1
            else:
                awaiting += 1

            # Accumulate accurate answers for insights safely handling None / pending manual marks
            resp = a.user_responses or {}
            manual = a.manual_marks or {}
            for q in questions:
                ans = resp.get(str(q.id))
                earned, status = pr.grade_question(q, ans, test.negative_marking)
                if status == 'pending':
                    m = manual.get(str(q.id))
                    earned = float(m['marks']) if m else 0.0
                if earned is not None and earned > 0:
                    question_correct_counts[q.id] += 1
        elif tone == 'live':
            in_progress += 1
        elif tone == 'bad':
            missed += 1
        else:
            not_started += 1

        if is_flag:
            flagged += 1

        taken = None
        if a.started_at and a.submitted_at:
            m, s = divmod(int((a.submitted_at - a.started_at).total_seconds()), 60)
            taken = f'{m}m {s}s'

        rows.append({
            'a': a, 'label': label, 'tone': tone, 'flagged': is_flag, 'taken': taken,
            'pct': _pct(a.score, marks) if a.is_completed else None
        })

    # Generate 5 dynamic histogram percentage brackets (0–20%, 21–40%, 41–60%, 61–80%, 81–100%)
    bucket_counts = [0, 0, 0, 0, 0]
    for s in scores:
        if s <= 20:
            bucket_counts[0] += 1
        elif s <= 40:
            bucket_counts[1] += 1
        elif s <= 60:
            bucket_counts[2] += 1
        elif s <= 80:
            bucket_counts[3] += 1
        else:
            bucket_counts[4] += 1

    max_count = max(bucket_counts) or 1
    score_buckets = [{'count': c, 'height': int((c / max_count) * 120)} for c in bucket_counts]

    # Calculate Question Performance Insights
    question_insights = []
    for q in questions:
        correct_c = question_correct_counts.get(q.id, 0)
        acc_pct = int(round((correct_c / submitted) * 100)) if submitted else 0
        question_insights.append({
            'prompt': q.prompt,
            'type_label': q.type.replace('_', ' ').title(),
            'marks': q.marks,
            'accuracy': acc_pct,
        })

    ordered = sorted(scores)
    median = ordered[len(ordered) // 2] if ordered else None

    return render(request, 'exam_app/test_results.html', {
        'test': test, 'active_nav': 'results',
        'rows': rows,
        'total_marks': int(marks),
        'score_buckets': score_buckets,
        'question_insights': question_insights,
        'stats': {
            'submitted': submitted,
            'total': len(rows),
            'awaiting': awaiting,
            'finalised': finalised,
            'in_progress': in_progress,
            'not_started': not_started,
            'missed': missed,
            'flagged': flagged,
            'total_questions': len(questions),
            'average': int(sum(scores) / len(scores)) if scores else 0,
            'highest': max(scores) if scores else 0,
            'lowest': min(scores) if scores else 0,
            'median': median,
        },
    })


@teacher_required
def teacher_attempt(request, assignment_id):
    a = get_object_or_404(StudentAssignment.objects.select_related('test', 'student'), id=assignment_id)
    test = _teacher_test(request, a.test_id)
    events = list(a.proctor_events.all())
    summary, leaves = pr.event_summary(a, events)
    resp = a.user_responses or {}
    manual = a.manual_marks or {}

    q_rows, subjective_total, has_written = [], 0.0, False
    for i, q in enumerate(test.questions.prefetch_related('options').all(), start=1):
        ans = resp.get(str(q.id))
        earned, status = pr.grade_question(q, ans, test.negative_marking)
        row = {'n': i, 'q': q, 'written': status == 'pending', 'status': status, 'earned': earned,
               'answer': ans if status == 'pending' else None}
        if status == 'pending':
            has_written = True
            m = manual.get(str(q.id))
            row['graded'] = m is not None
            row['earned'] = float(m['marks']) if m else None
            row['feedback'] = (m or {}).get('feedback', '')
            subjective_total += row['earned'] or 0
        else:
            selected = {str(x) for x in ans} if isinstance(ans, list) else ({str(ans)} if ans else set())
            row['options'] = [{'text': o.text, 'correct': o.is_correct, 'selected': str(o.id) in selected}
                              for o in q.options.all()]
        q_rows.append(row)

    total = pr.total_marks(test)
    counts = {r['type']: r['count'] for r in summary}
    verdict = pr.integrity_verdict(a, counts, leaves)
    return render(request, 'exam_app/teacher_attempt.html', {
        'verdict': verdict, 'phone_count': counts.get('PHONE_DETECTED', 0),
        'gadget_count': counts.get('GADGET_DETECTED', 0), 'people_count': counts.get('MULTIPLE_FACES', 0),
        'face_count': counts.get('NO_FACE', 0) + counts.get('LOOKING_AWAY', 0),
        'a': a, 'test': test, 'q_rows': q_rows, 'summary': summary, 'leaves': leaves,
        'events': events, 'flagged': pr.is_flagged(a), 'total_marks': total,
        'pct': _pct(a.score, total), 'objective': a.objective_score, 'subjective': subjective_total,
        'has_written': has_written, 'active_nav': 'results',
        'taken': (int((a.submitted_at - a.started_at).total_seconds()) // 60) if a.submitted_at and a.started_at else None,
    })


@teacher_required
@require_POST
def teacher_grade(request, assignment_id):
    a = get_object_or_404(StudentAssignment.objects.select_related('test'), id=assignment_id)
    test = _teacher_test(request, a.test_id)
    q = get_object_or_404(test.questions, id=request.POST.get('question_id'))
    try:
        marks = float(request.POST.get('marks', 0))
    except ValueError:
        marks = 0.0
    marks = min(max(marks, 0.0), float(q.marks))
    mm = dict(a.manual_marks or {})
    mm[str(q.id)] = {'marks': marks, 'feedback': request.POST.get('feedback', '')[:2000]}
    a.manual_marks = mm
    a.score = max(a.objective_score + pr.manual_total(a), 0.0)
    a.save(update_fields=['manual_marks', 'score'])
    messages.success(request, 'Marks saved.')
    return redirect(reverse('teacher_attempt', args=[a.id]) + f'#q-{q.id}')


@teacher_required
@require_POST
def teacher_finalise(request, assignment_id):
    a = get_object_or_404(StudentAssignment.objects.select_related('test'), id=assignment_id)
    _teacher_test(request, a.test_id)
    if a.is_completed:
        a.is_finalised = True
        a.save(update_fields=['is_finalised'])
        messages.success(request, 'Result finalised — the student now sees it as Final.')
    return redirect('teacher_attempt', assignment_id=a.id)


@teacher_required
@require_POST
def teacher_finalise_all(request, test_id):
    test = _teacher_test(request, test_id)
    n = test.assigned_students.filter(is_completed=True, is_finalised=False).update(is_finalised=True)
    messages.success(request, f'Finalised {n} result(s).')
    return redirect('test_results', test_id=test.id)


@teacher_required
def teacher_export_csv(request, test_id):
    test = _teacher_test(request, test_id)
    marks = pr.total_marks(test)
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="results-{test.id}.csv"'
    w = csv.writer(resp)
    w.writerow(['Student', 'Email', 'Roll number', 'Status', 'Score', 'Out of', 'Percent',
                'Suspicion', 'Tab/window leaves', 'Submitted at', 'Finalised'])
    for a in test.assigned_students.select_related('student'):
        _, leaves = pr.event_summary(a)
        w.writerow([
            a.student.full_name, a.student.email, a.student.roll_number,
            'Submitted' if a.is_completed else ('In progress' if a.started_at else 'Not started'),
            a.score if a.is_completed else '', marks,
            _pct(a.score, marks) if a.is_completed else '', a.suspicion_score, leaves,
            a.submitted_at.isoformat() if a.submitted_at else '', 'yes' if a.is_finalised else 'no'
        ])
    return resp