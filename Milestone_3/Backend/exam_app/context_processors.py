"""Shared teacher-portal context (profile + sidebar badges) so no view has to pass it by hand."""
from .models import Teacher, StudentAssignment
from . import proctoring as pr


def teacher_portal(request):
    if request.session.get('user_role') != 'teacher' or not request.session.get('user_id'):
        return {}
    teacher = Teacher.objects.filter(id=request.session['user_id']).first()
    if not teacher:
        return {}
    # One query: every started/submitted attempt on this teacher's tests.
    attempts = (StudentAssignment.objects.filter(test__teacher=teacher)
                .exclude(started_at=None).select_related('test')
                .prefetch_related('proctor_events'))
    to_review = flagged = live = 0
    for a in attempts:
        if a.is_completed and not a.is_finalised:
            to_review += 1
        if not a.is_completed:
            live += 1
        if pr.is_flagged(a):
            flagged += 1
    return {'portal_teacher': teacher,
            'portal_badges': {'to_review': to_review, 'flagged': flagged, 'live': live}}
