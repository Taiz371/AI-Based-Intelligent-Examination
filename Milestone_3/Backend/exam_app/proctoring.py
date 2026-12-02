"""Shared helpers for timed / proctored attempts: state, grading, session rules, suspicion score."""
import uuid
from datetime import timedelta

from django.utils import timezone

from .models import ProctorEvent

SESSION_TIMEOUT_SECONDS = 20   # a session with no heartbeat for this long may be taken over
FLAG_THRESHOLD = 40            # suspicion score at/above which a session is flagged

# event_type -> (label, points per event, cap for that event type)
EVENT_META = {
    'LOOKING_AWAY':     ('Looking away', 3, 30),
    'NO_FACE':          ('No face detected', 8, 24),
    'MULTIPLE_FACES':   ('Multiple people', 12, 36),
    'PHONE_DETECTED':   ('Mobile phone detected', 15, 45),
    'GADGET_DETECTED':  ('Electronic gadget detected', 10, 30),
    'TAB_HIDDEN':       ('Tab switched', 6, 30),
    'WINDOW_BLUR':      ('Window lost focus', 4, 16),
    'FULLSCREEN_EXIT':  ('Exited fullscreen', 6, 18),
    'PAGE_RELOADED':    ('Page reloaded', 1, 5),
    'SESSION_CONFLICT': ('Second session blocked', 10, 20),
}
INFO_EVENTS = {
    'FACE_VERIFIED': 'Face verified',
    'WINDOW_FOCUS': 'Window focus regained',
    'MONITORING_UNAVAILABLE': 'Face monitoring unavailable',
}
ALLOWED_EVENT_TYPES = set(EVENT_META) | set(INFO_EVENTS)
LEAVE_TYPES = {'TAB_HIDDEN', 'WINDOW_BLUR', 'FULLSCREEN_EXIT'}


def event_label(event_type):
    if event_type in EVENT_META:
        return EVENT_META[event_type][0]
    return INFO_EVENTS.get(event_type, event_type)


# ---------- timing / state ----------
def total_marks(test):
    return sum(q.marks for q in test.questions.all()) or 0.0


def duration_seconds(test):
    return max(int(test.duration_minutes or 0), 1) * 60


def deadline(assignment):
    return assignment.started_at + timedelta(seconds=duration_seconds(assignment.test))


def remaining_seconds(assignment, now=None):
    now = now or timezone.now()
    if not assignment.started_at:
        return duration_seconds(assignment.test)
    return int((deadline(assignment) - now).total_seconds())


def auto_close_if_expired(assignment, now=None):
    """If the timer ran out while the student was away, submit what was saved."""
    if assignment.started_at and not assignment.is_completed and remaining_seconds(assignment, now) <= 0:
        finalize_submission(assignment)
    return assignment


def assignment_state(assignment, now=None):
    now = now or timezone.now()
    t = assignment.test
    if assignment.is_completed:
        return 'completed'
    if assignment.started_at:
        return 'in_progress'
    if t.opens_at and t.opens_at > now:
        return 'upcoming'
    if t.status == 'CLOSED' or (t.closes_at and t.closes_at < now):
        return 'missed'
    return 'open'


# ---------- grading ----------
def grade_question(question, answer, negative_marking=False):
    """Return (earned, status). Written answers are 'pending' (earned None) until a teacher grades them."""
    options = list(question.options.all())
    if question.type == 'MULTIPLE_CHOICE':
        if not answer:
            return 0.0, 'skipped'
        chosen = next((o for o in options if str(o.id) == str(answer)), None)
        if chosen is None:
            return 0.0, 'skipped'
        if chosen.is_correct:
            return float(question.marks), 'correct'
        return (-float(question.negative_marks) if negative_marking else 0.0), 'wrong'
    if question.type == 'MULTI_SELECT':
        selected = {str(x) for x in answer} if isinstance(answer, list) else set()
        if not selected:
            return 0.0, 'skipped'
        correct = {str(o.id) for o in options if o.is_correct}
        if selected == correct:
            return float(question.marks), 'correct'
        return (-float(question.negative_marks) if negative_marking else 0.0), 'wrong'
    return None, 'pending'


def manual_total(assignment):
    total = 0.0
    for v in (assignment.manual_marks or {}).values():
        try:
            total += float(v.get('marks', 0))
        except (TypeError, ValueError, AttributeError):
            pass
    return total


def finalize_submission(assignment, responses=None):
    """Grade objective questions, lock the attempt. Written answers wait for the teacher."""
    if assignment.is_completed:
        return assignment
    test = assignment.test
    questions = list(test.questions.prefetch_related('options').all())
    resp = (assignment.user_responses or {}) if responses is None else responses
    objective, has_written = 0.0, False
    for q in questions:
        earned, status = grade_question(q, resp.get(str(q.id)), test.negative_marking)
        if status == 'pending':
            has_written = True
        else:
            objective += earned
    assignment.user_responses = resp
    assignment.objective_score = objective
    assignment.score = max(objective + manual_total(assignment), 0.0)
    assignment.is_completed = True
    assignment.submitted_at = timezone.now()
    assignment.session_token = ''
    assignment.is_finalised = not has_written
    assignment.save()
    refresh_suspicion(assignment)
    return assignment


# ---------- sessions & events ----------
def new_token():
    return uuid.uuid4().hex


def session_is_active(assignment, now=None):
    now = now or timezone.now()
    return bool(assignment.session_token and assignment.last_heartbeat
                and (now - assignment.last_heartbeat).total_seconds() < SESSION_TIMEOUT_SECONDS)


def log_event(assignment, event_type, detail=None):
    if event_type not in ALLOWED_EVENT_TYPES:
        return None
    now = timezone.now()
    seconds = int((now - assignment.started_at).total_seconds()) if assignment.started_at else 0
    ev = ProctorEvent.objects.create(assignment=assignment, event_type=event_type,
                                     detail=detail if isinstance(detail, dict) else {},
                                     seconds_in=max(seconds, 0))
    refresh_suspicion(assignment)
    return ev


def event_summary(assignment, events=None):
    """Return (rows, leave_count). rows: [{type,label,count,points}] sorted by points desc."""
    events = list(assignment.proctor_events.all()) if events is None else events
    counts, leaves = {}, 0
    for e in events:
        counts[e.event_type] = counts.get(e.event_type, 0) + 1
        if e.event_type in LEAVE_TYPES and isinstance(e.detail, dict) and e.detail.get('leave'):
            leaves += 1
    rows = []
    for etype, n in counts.items():
        if etype in EVENT_META:
            label, weight, cap = EVENT_META[etype]
            rows.append({'type': etype, 'label': label, 'count': n, 'points': min(n * weight, cap)})
    rows.sort(key=lambda r: -r['points'])
    return rows, leaves


def refresh_suspicion(assignment):
    rows, _ = event_summary(assignment)
    assignment.suspicion_score = min(sum(r['points'] for r in rows), 100)
    assignment.save(update_fields=['suspicion_score'])
    return assignment.suspicion_score


def leave_count(assignment):
    return event_summary(assignment)[1]


def is_flagged(assignment):
    return (assignment.suspicion_score >= FLAG_THRESHOLD
            or leave_count(assignment) > assignment.test.max_tab_switches)


def integrity_verdict(assignment, counts, leaves):
    """Plain-language verdict for the teacher: (level, headline, [reasons]). Never changes marks."""
    reasons = []
    if counts.get('PHONE_DETECTED'):
        reasons.append(f"Mobile phone seen {counts['PHONE_DETECTED']}x")
    if counts.get('GADGET_DETECTED'):
        reasons.append(f"Other electronic device seen {counts['GADGET_DETECTED']}x")
    if counts.get('MULTIPLE_FACES'):
        reasons.append(f"More than one person in frame {counts['MULTIPLE_FACES']}x")
    if leaves > assignment.test.max_tab_switches:
        reasons.append(f"Left the exam {leaves}x (limit {assignment.test.max_tab_switches})")
    if counts.get('NO_FACE'):
        reasons.append(f"Face missing {counts['NO_FACE']}x")
    serious = counts.get('PHONE_DETECTED') or counts.get('MULTIPLE_FACES')
    if serious and assignment.suspicion_score >= FLAG_THRESHOLD:
        return 'high', 'High risk — review the timeline before finalising', reasons
    if is_flagged(assignment) or serious:
        return 'medium', 'Needs a look — some events were recorded', reasons
    if assignment.suspicion_score > 0:
        return 'low', 'Minor events only', reasons
    return 'clean', 'No integrity concerns recorded', reasons
