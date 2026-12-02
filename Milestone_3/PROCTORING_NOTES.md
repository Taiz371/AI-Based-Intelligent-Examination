# My Tests + AI Proctoring — what was added

## Run it
    cd Backend
    python manage.py migrate          # applies 0005_proctoring (new fields + ProctorEvent table)
    python manage.py runserver
The browser needs internet for the CDN scripts/models (Tailwind, TensorFlow.js, MediaPipe models) and a webcam.
Camera access works on http://localhost or https only.

## Student flow
1. **My Tests** (`/student/my-tests/`) — To do / Upcoming / Completed tabs with counts. Only teacher-assigned
   tests appear here (AI practice tests stay under Practice).
2. **Details + camera check** (`/student/tests/<id>/`) — Start stays disabled until a face is detected and the rules box is ticked.
3. **Start** — the server starts the timer (`started_at`). It keeps running if the student leaves; an expired attempt is auto-submitted.
4. **Exam** (`/student/tests/<id>/exam/`) — "Ready when you are" gate -> fullscreen + webcam, timer, autosave (800 ms + every 5 s),
   question palette, flag for review, arrow-key navigation, submit confirmation.
5. Results: MCQ / multi-select are auto-graded on submit; written answers wait for the teacher.
   Completed cards show **Provisional** until finalised, then **Final** (auto-final when a test has no written questions).

## Proctoring (all analysis runs in the student's browser — no video is uploaded, only small event records)
| Requirement | How |
|---|---|
| (a) Face present at start + continuously; prolonged absence | MediaPipe Face Detection (TF.js runtime). Camera check blocks Start until a face is seen. No face for 5 s -> `NO_FACE`. |
| (b) Gaze direction | MediaPipe FaceMesh (468 landmarks + iris). Head yaw/pitch + iris position ratios; sustained ~2 s off-screen -> `LOOKING_AWAY` (repeats are logged and scored). |
| (c) Multiple people | >1 face for ~2 s -> `MULTIPLE_FACES`. |
| (d) Browser signals | `visibilitychange` -> `TAB_HIDDEN`, window `blur`/`focus` -> `WINDOW_BLUR`/`WINDOW_FOCUS`, `fullscreenchange` -> `FULLSCREEN_EXIT`, reloads -> `PAGE_RELOADED`. A warning modal is shown each time. |
| (e) Phones & electronic gadgets | COCO-SSD object detection (in-browser). Phone seen on 2 consecutive checks -> `PHONE_DETECTED` (+15 each, cap 45). Laptop / monitor / remote / keyboard / mouse / book -> `GADGET_DETECTED` (+10, cap 30). Camera check also blocks Start while a phone is visible. |
| Multiple people (improved) | Face count is now the max of the face detector and COCO 'person' bodies, so a second person whose face is cut off at the frame edge is still counted. Status shows "Multiple people (N)". |
| Single active session per student-exam pair | Server-side `session_token` + heartbeat. A second window/device is refused (409, logged as `SESSION_CONFLICT`) while the first is alive; a reload keeps its token (sessionStorage) and resumes. A stale session (no heartbeat for 20 s) can be taken over. |

Thresholds live at the top of `Frontend/templates/exam_app/proctor_engine.html` (`CFG`); event weights/caps and the
flag threshold are in `Backend/exam_app/proctoring.py` (`EVENT_META`, `FLAG_THRESHOLD`).
Suspicion score never changes marks — it is for the teacher's judgement only.

## Teacher side
- `/teacher/tests/<id>/results/` — submitted/average/highest/flagged cards, student table (status, score, suspicion, time taken), search, CSV export, "Finalise all graded".
- `/teacher/attempts/<id>/` — per-question review, marks + feedback for written answers, proctoring report (score, breakdown, timeline), score breakdown, "Finalise result".

## Files
New: `exam_app/proctoring.py`, `exam_app/proctor_views.py`, `migrations/0005_proctoring.py`, templates `student_test_detail.html`,
`student_exam.html`, `proctor_engine.html`, `teacher_attempt.html`.
Changed: `models.py`, `urls.py`, `views.py` (ownership checks; teacher tests route into the proctored flow; written-answer grading),
`admin.py`, `student_my_tests.html`, `test_results.html`.

## Not included (from the reference screenshots)
Photo/handwriting-to-text answers, the "Use AI" grading button, and the score-distribution / question-insight charts.


## Teacher section (revised)
- Dashboard: KPI strip (published, students, class average, to review, integrity alerts), "Needs your attention" queue (flagged first),
  "Live now" panel, per-test table with submission progress bar, average, alert badges and search.
- Attempt review: integrity verdict banner (clean / minor / needs a look / high risk) with reasons, phone / extra-people / gadget counters,
  colour-coded timeline with details (e.g. "2 people in view", "Mobile phone").
- Tunables: `CFG` in proctor_engine.html (phoneMinScore, gadgetFrames, personMinArea...), `EVENT_META` in proctoring.py.
- No migration needed for this change. Object detection needs internet for the COCO-SSD model on first load.
