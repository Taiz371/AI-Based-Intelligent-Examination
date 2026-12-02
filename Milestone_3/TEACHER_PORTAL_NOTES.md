# Teacher portal - what changed

## Run it
    cd Backend
    python manage.py migrate        # applies 0006_teacher_profile (phone, designation, bio)
    python manage.py test exam_app  # teacher-portal tests (tests.py)
    python manage.py runserver

## New pages (all share one layout: `teacher_base.html`)
| Page | URL | What it does |
|---|---|---|
| Dashboard | /teacher/dashboard/ | KPIs, "needs attention" queue (flagged first), live sessions (auto-refresh 30s), recent tests, score distribution |
| Tests | /teacher/tests/ | Card grid, status tabs with counts, search, publish / close / back-to-draft / duplicate / delete |
| Results | /teacher/results/ | Cross-test summary (average, pass rate, to-review, flagged), per-test table, latest submissions |
| Students | /teacher/students/ | Every student on my tests: progress, average, flags, last active; filters (needs attention / top) and search |
| Student detail | /teacher/students/<id>/ | One student's attempts across my tests |
| My profile | /teacher/profile/ | View + edit details (phone, designation, bio), change password, account stats |

Sidebar badges (to review / flagged / live) come from `context_processors.teacher_portal`, so no view passes them by hand.

## Bugs fixed
- **Profile**: there was no teacher profile at all - added (with validation: phone format, blank names, current-password check, 8+ chars).
- **Security / ownership**: any teacher could open, edit, publish or delete another teacher's test, questions and roster by URL. Every teacher view now uses `owned_test()` (404 for someone else's). Question API checks ownership too.
- **Data loss**: saving the roster used to delete *all* assignments, wiping started/submitted attempts and scores. It now adds/removes only the difference and never deletes a started attempt.
- **Publishing via a link (GET)**: now POST-only; a test needs at least one question; added Close and Back-to-draft. `next` redirects are whitelisted.
- **CSRF**: removed `@csrf_exempt` from the question and AI APIs (the page JS already sends the token).
- **Crashes on bad input**: `int()/float()` on form fields replaced with clamped parsers; closing time must be after opening time; empty title/subject/question rejected.
- **Scores kept fair**: questions are locked (add/edit/delete/AI) once any student has started.
- **Registration/login**: passwords really require 8+ chars; emails are case-insensitive and de-duplicated.

## Things that were repeated, now in one place
- Sidebar/header: copied into each page (with different brands "ExamAI/ExamIQ" and colours) -> `teacher_base.html`.
- Test tabs + actions: three copies; the roster page had **two Publish buttons** and a "Details & rules" link that opened Questions -> `_test_header.html`.
- Test field parsing (create vs edit) and MCQ option saving (add vs edit) were duplicated -> `_test_fields_from_post()`, `_save_options()`.
- Sidebar "Results" and "Students" both pointed at the dashboard -> real pages.
- Duplicate URL routes (uuid + int for every route) -> one route each (tests are UUID, attempts/students are int).
- AI generation could add the same question again on a second click -> duplicates are skipped.
- Dashboard numbers were computed separately per page -> `teacher_portal._collect()`.

## Not done
- Profile photo upload (initials avatar is used).
- Student-side templates were not touched.
