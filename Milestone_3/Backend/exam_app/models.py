import uuid
from django.db import models

STATUS_CHOICES = (
    ('pending', 'Pending'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
)


class Student(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    institute = models.CharField(max_length=255)
    roll_number = models.CharField(max_length=50, unique=True)
    class_year = models.CharField(max_length=50)
    password = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.roll_number})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def initials(self):
        return f"{self.first_name[0] if self.first_name else ''}{self.last_name[0] if self.last_name else ''}".upper()


class Teacher(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    institute = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    password = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Profile (editable by the teacher)
    phone = models.CharField(max_length=20, blank=True, default='')
    designation = models.CharField(max_length=100, blank=True, default='')
    bio = models.TextField(max_length=600, blank=True, default='')

    def __str__(self):
        return f"Prof. {self.first_name} {self.last_name} ({self.department})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def initials(self):
        return f"{self.first_name[0] if self.first_name else ''}{self.last_name[0] if self.last_name else ''}".upper()


# ==========================================
# ASSESSMENT & QUESTION MANAGEMENT MODELS
# ==========================================

class Test(models.Model):
    TEST_STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('PUBLISHED', 'Published'),
        ('CLOSED', 'Closed'),
    ]
    DIFFICULTY_CHOICES = [
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    teacher = models.ForeignKey(Teacher, related_name='created_tests', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    topic = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    instructions = models.TextField(blank=True, null=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Medium')
    duration_minutes = models.IntegerField(default=30)
    max_tab_switches = models.IntegerField(default=3)
    opens_at = models.DateTimeField(blank=True, null=True)
    closes_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=TEST_STATUS_CHOICES, default='DRAFT')

    # Rules & Integrity Toggles
    proctoring_enabled = models.BooleanField(default=True)
    negative_marking = models.BooleanField(default=False)
    shuffle_questions = models.BooleanField(default=True)
    shuffle_options = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.status})"


class Question(models.Model):
    TYPE_CHOICES = [
        ('MULTIPLE_CHOICE', 'Multiple choice'),
        ('MULTI_SELECT', 'Multi-select'),
        ('SHORT_ANSWER', 'Short answer'),
        ('LONG_ANSWER', 'Long answer'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    test = models.ForeignKey(Test, related_name='questions', on_delete=models.CASCADE)
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='MULTIPLE_CHOICE')
    prompt = models.TextField()
    difficulty = models.CharField(max_length=20, default='Medium')
    marks = models.FloatField(default=1.0)
    negative_marks = models.FloatField(default=0.0)
    explanation = models.TextField(blank=True, null=True)
    is_ai_generated = models.BooleanField(default=False)

    def __str__(self):
        return self.prompt[:50]


class Option(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, related_name='options', on_delete=models.CASCADE)
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class StudentAssignment(models.Model):
    test = models.ForeignKey(Test, related_name='assigned_students', on_delete=models.CASCADE)
    student = models.ForeignKey(Student, related_name='assigned_tests', on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)
    
    # Tracking fields for student attempt progress, responses, and score
    score = models.FloatField(default=0.0)
    is_completed = models.BooleanField(default=False)
    user_responses = models.JSONField(default=dict, blank=True)

    # Timed / proctored attempt tracking (teacher-assigned tests)
    started_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    session_token = models.CharField(max_length=64, blank=True, default='')
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    flagged_questions = models.JSONField(default=list, blank=True)
    manual_marks = models.JSONField(default=dict, blank=True)
    objective_score = models.FloatField(default=0.0)
    is_finalised = models.BooleanField(default=False)
    suspicion_score = models.IntegerField(default=0)

    class Meta:
        unique_together = ('test', 'student')

    def __str__(self):
        return f"{self.student.full_name} -> {self.test.title}"


class ProctorEvent(models.Model):
    """One proctoring signal (client-side AI or browser behaviour) for an attempt."""
    assignment = models.ForeignKey(StudentAssignment, related_name='proctor_events', on_delete=models.CASCADE)
    event_type = models.CharField(max_length=30)
    detail = models.JSONField(default=dict, blank=True)
    seconds_in = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"{self.event_type} @ {self.seconds_in}s ({self.assignment_id})"

    @property
    def offset_label(self):
        m, s = divmod(int(self.seconds_in), 60)
        return f"{m}m {s}s in" if m else f"{s}s in"

    @property
    def label(self):
        from .proctoring import event_label
        return event_label(self.event_type)

    @property
    def severity(self):
        """high / medium / low / info — drives the colour of the timeline dot."""
        if self.event_type in ('PHONE_DETECTED', 'MULTIPLE_FACES', 'SESSION_CONFLICT'):
            return 'high'
        if self.event_type in ('GADGET_DETECTED', 'NO_FACE', 'TAB_HIDDEN', 'FULLSCREEN_EXIT'):
            return 'medium'
        if self.event_type in ('LOOKING_AWAY', 'WINDOW_BLUR', 'PAGE_RELOADED'):
            return 'low'
        return 'info'

    @property
    def detail_text(self):
        d = self.detail if isinstance(self.detail, dict) else {}
        if self.event_type == 'MULTIPLE_FACES' and d.get('count'):
            return f"{d['count']} people in view"
        if self.event_type in ('PHONE_DETECTED', 'GADGET_DETECTED') and d.get('items'):
            return ', '.join(d['items'])
        if self.event_type == 'NO_FACE' and d.get('seconds'):
            return f"away for {d['seconds']}s"
        if self.event_type == 'WINDOW_FOCUS' and d.get('away_seconds') is not None:
            return f"was away {d['away_seconds']}s"
        return ''
