"""Teacher-portal tests. Run with:  python manage.py test exam_app"""
from django.contrib.auth.hashers import make_password, check_password
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Teacher, Student, Test, Question, Option, StudentAssignment


def make_teacher(email='a@school.edu', name='Asha'):
    return Teacher.objects.create(first_name=name, last_name='Rao', email=email, institute='MIT',
                                  department='CSE', password=make_password('password123'), status='approved')


def make_student(n):
    return Student.objects.create(first_name=f'S{n}', last_name='Kumar', email=f's{n}@x.edu', institute='MIT',
                                  roll_number=f'R{n}', class_year='Y1', password=make_password('pw'), status='approved')


class TeacherPortalTests(TestCase):
    def setUp(self):
        self.t1, self.t2 = make_teacher(), make_teacher('b@school.edu', 'Bina')
        self.test = Test.objects.create(teacher=self.t1, title='SQL', subject='DB', topic='joins')
        q = Question.objects.create(test=self.test, prompt='What is JOIN?', type='SHORT_ANSWER', marks=5)
        self.login(self.t1)

    def login(self, teacher):
        s = self.client.session
        s['user_id'], s['user_role'] = teacher.id, 'teacher'
        s.save()

    # ---- pages render ----
    def test_all_portal_pages_render(self):
        for name in ('teacher_dashboard', 'teacher_tests', 'teacher_results_overview',
                     'teacher_students_overview', 'teacher_profile', 'create_test'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        for name in ('edit_test', 'manage_questions', 'assign_students', 'test_results'):
            self.assertEqual(self.client.get(reverse(name, args=[self.test.id])).status_code, 200, name)

    # ---- ownership ----
    def test_other_teacher_cannot_touch_my_test(self):
        self.login(self.t2)
        for name in ('edit_test', 'manage_questions', 'assign_students', 'test_results'):
            self.assertEqual(self.client.get(reverse(name, args=[self.test.id])).status_code, 404, name)
        self.assertEqual(self.client.post(reverse('publish_test', args=[self.test.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse('delete_test', args=[self.test.id])).status_code, 404)

    # ---- publishing is POST-only ----
    def test_publish_requires_post(self):
        self.client.get(reverse('publish_test', args=[self.test.id]))
        self.test.refresh_from_db(); self.assertEqual(self.test.status, 'DRAFT')
        self.client.post(reverse('publish_test', args=[self.test.id]), {'action': 'publish'})
        self.test.refresh_from_db(); self.assertEqual(self.test.status, 'PUBLISHED')

    def test_cannot_publish_without_questions(self):
        empty = Test.objects.create(teacher=self.t1, title='Empty', subject='x', topic='x')
        self.client.post(reverse('publish_test', args=[empty.id]), {'action': 'publish'})
        empty.refresh_from_db(); self.assertEqual(empty.status, 'DRAFT')

    # ---- roster save must never wipe started attempts ----
    def test_assign_keeps_started_attempts(self):
        s1, s2 = make_student(1), make_student(2)
        StudentAssignment.objects.create(test=self.test, student=s1, started_at=timezone.now(), score=4, is_completed=True)
        StudentAssignment.objects.create(test=self.test, student=s2)
        self.client.post(reverse('assign_students', args=[self.test.id]), {'student_ids': []})
        remaining = set(self.test.assigned_students.values_list('student_id', flat=True))
        self.assertEqual(remaining, {s1.id})                    # started one kept, untouched one removed
        self.assertEqual(self.test.assigned_students.get().score, 4)

    # ---- duplicate / delete ----
    def test_duplicate_copies_questions_as_draft(self):
        self.client.post(reverse('duplicate_test', args=[self.test.id]))
        copy = Test.objects.exclude(pk=self.test.pk).get()
        self.assertEqual(copy.status, 'DRAFT'); self.assertEqual(copy.questions.count(), 1)

    def test_cannot_delete_test_with_attempts(self):
        StudentAssignment.objects.create(test=self.test, student=make_student(3), started_at=timezone.now())
        self.client.post(reverse('delete_test', args=[self.test.id]))
        self.assertTrue(Test.objects.filter(pk=self.test.pk).exists())

    # ---- questions locked once students start ----
    def test_questions_locked_after_start(self):
        StudentAssignment.objects.create(test=self.test, student=make_student(4), started_at=timezone.now())
        self.client.post(reverse('manage_questions', args=[self.test.id]),
                         {'add_question': '1', 'prompt': 'New?', 'type': 'SHORT_ANSWER', 'marks': '2'})
        self.assertEqual(self.test.questions.count(), 1)

    # ---- profile ----
    def test_profile_update_and_password_change(self):
        self.client.post(reverse('teacher_profile'), {'form': 'profile', 'first_name': 'Asha', 'last_name': 'Rao',
                         'institute': 'IIT', 'department': 'CSE', 'designation': 'Professor', 'phone': '+91 98765 43210', 'bio': 'Hi'})
        self.t1.refresh_from_db(); self.assertEqual(self.t1.institute, 'IIT'); self.assertEqual(self.t1.designation, 'Professor')
        self.client.post(reverse('teacher_profile'), {'form': 'password', 'current_password': 'wrong',
                         'new_password': 'newpassword1', 'confirm_password': 'newpassword1'})
        self.t1.refresh_from_db(); self.assertTrue(check_password('password123', self.t1.password))
        self.client.post(reverse('teacher_profile'), {'form': 'password', 'current_password': 'password123',
                         'new_password': 'newpassword1', 'confirm_password': 'newpassword1'})
        self.t1.refresh_from_db(); self.assertTrue(check_password('newpassword1', self.t1.password))

    def test_bad_phone_rejected(self):
        self.client.post(reverse('teacher_profile'), {'form': 'profile', 'first_name': 'A', 'last_name': 'R',
                         'institute': 'I', 'department': 'D', 'phone': 'abc'})
        self.t1.refresh_from_db(); self.assertEqual(self.t1.phone, '')
