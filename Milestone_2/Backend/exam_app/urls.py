from django.urls import path
from . import views, proctor_views

urlpatterns = [
    path('', views.home, name='home'),
    
    # Student Routes
    path('student/register/', views.student_register, name='student_register'),
    path('student/login/', views.student_login, name='student_login'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/my-tests/', proctor_views.student_my_tests, name='student_my_tests'),

    # Teacher-assigned tests (Dual int and UUID routing for test_detail)
    path('student/tests/<uuid:assignment_id>/', proctor_views.test_detail, name='test_detail'),
    path('student/tests/<int:assignment_id>/', proctor_views.test_detail, name='test_detail'),
    
    path('student/tests/<uuid:assignment_id>/start/', proctor_views.test_start, name='test_start'),
    path('student/tests/<int:assignment_id>/start/', proctor_views.test_start, name='test_start'),
    
    path('student/tests/<uuid:assignment_id>/exam/', proctor_views.exam_page, name='exam_page'),
    path('student/tests/<int:assignment_id>/exam/', proctor_views.exam_page, name='exam_page'),
    
    path('api/student/tests/<uuid:assignment_id>/session/', proctor_views.api_exam_session, name='api_exam_session'),
    path('api/student/tests/<int:assignment_id>/session/', proctor_views.api_exam_session, name='api_exam_session'),
    
    path('api/student/tests/<uuid:assignment_id>/sync/', proctor_views.api_exam_sync, name='api_exam_sync'),
    path('api/student/tests/<int:assignment_id>/sync/', proctor_views.api_exam_sync, name='api_exam_sync'),
    
    path('api/student/tests/<uuid:assignment_id>/event/', proctor_views.api_exam_event, name='api_exam_event'),
    path('api/student/tests/<int:assignment_id>/event/', proctor_views.api_exam_event, name='api_exam_event'),
    
    path('api/student/tests/<uuid:assignment_id>/submit/', proctor_views.api_exam_submit, name='api_exam_submit'),
    path('api/student/tests/<int:assignment_id>/submit/', proctor_views.api_exam_submit, name='api_exam_submit'),
    
    path('student/results/', views.student_results, name='student_results'),
    
    # Student Practice Portal Routes
    path('student/practice/', views.student_practice, name='student_practice'),
    path('student/practice/take/<uuid:assignment_id>/', views.take_test, name='take_test'),
    path('student/practice/take/<int:assignment_id>/', views.take_test, name='take_test'),
    
    path('student/practice/results/<uuid:assignment_id>/', views.practice_results, name='practice_results'),
    path('student/practice/results/<int:assignment_id>/', views.practice_results, name='practice_results'),
    
    # Teacher Routes
    path('teacher/register/', views.teacher_register, name='teacher_register'),
    path('teacher/login/', views.teacher_login, name='teacher_login'),
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    
    # Dedicated sidebar section endpoints
    path('teacher/results/', views.teacher_dashboard, name='teacher_results_overview'),
    path('teacher/students/', views.teacher_dashboard, name='teacher_students_overview'),

    path('teacher/tests/<uuid:test_id>/results/', proctor_views.test_results, name='test_results'),
    path('teacher/tests/<int:test_id>/results/', proctor_views.test_results, name='test_results'),
    
    path('teacher/tests/<uuid:test_id>/results/export/', proctor_views.teacher_export_csv, name='teacher_export_csv'),
    path('teacher/tests/<int:test_id>/results/export/', proctor_views.teacher_export_csv, name='teacher_export_csv'),
    
    path('teacher/tests/<uuid:test_id>/finalise-all/', proctor_views.teacher_finalise_all, name='teacher_finalise_all'),
    path('teacher/tests/<int:test_id>/finalise-all/', proctor_views.teacher_finalise_all, name='teacher_finalise_all'),
    
    path('teacher/attempts/<uuid:assignment_id>/', proctor_views.teacher_attempt, name='teacher_attempt'),
    path('teacher/attempts/<int:assignment_id>/', proctor_views.teacher_attempt, name='teacher_attempt'),
    
    path('teacher/attempts/<uuid:assignment_id>/grade/', proctor_views.teacher_grade, name='teacher_grade'),
    path('teacher/attempts/<int:assignment_id>/grade/', proctor_views.teacher_grade, name='teacher_grade'),
    
    path('teacher/attempts/<uuid:assignment_id>/finalise/', proctor_views.teacher_finalise, name='teacher_finalise'),
    path('teacher/attempts/<int:assignment_id>/finalise/', proctor_views.teacher_finalise, name='teacher_finalise'),

    # Test Assessment & Management Routes (Teacher Portal)
    path('teacher/tests/new/', views.create_test, name='create_test'),
    
    path('teacher/tests/<uuid:test_id>/edit/', views.edit_test, name='edit_test'),
    path('teacher/tests/<int:test_id>/edit/', views.edit_test, name='edit_test'),
    
    path('teacher/tests/<uuid:test_id>/questions/', views.manage_questions, name='manage_questions'),
    path('teacher/tests/<int:test_id>/questions/', views.manage_questions, name='manage_questions'),
    
    path('teacher/tests/<uuid:test_id>/students/', views.assign_students, name='assign_students'),
    path('teacher/tests/<int:test_id>/students/', views.assign_students, name='assign_students'),
    
    path('teacher/tests/<uuid:test_id>/publish/', views.publish_test, name='publish_test'),
    path('teacher/tests/<int:test_id>/publish/', views.publish_test, name='publish_test'),
    
    # Question Detail & AI Question Generator API Routes
    path('api/question/<uuid:question_id>/', views.api_question_detail, name='api_question_detail'),
    path('api/question/<int:question_id>/', views.api_question_detail, name='api_question_detail'),
    
    path('api/teacher/tests/<uuid:test_id>/generate-ai/', views.api_generate_questions, name='api_generate_questions'),
    path('api/teacher/tests/<int:test_id>/generate-ai/', views.api_generate_questions, name='api_generate_questions'),
    
    # Session & Queue Routes
    path('logout/', views.user_logout, name='user_logout'),
    path('waiting/', views.waiting_list, name='waiting_list'),
    
    # Admin Routes
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard_alt'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/approve/<str:user_type>/<int:user_id>/', views.approve_user, name='approve_user'),
    path('admin/reject/<str:user_type>/<int:user_id>/', views.reject_user, name='reject_user'),
    path('admin/approve-all/', views.approve_all, name='approve_all'),
    path('admin/toggle-active/<str:user_type>/<int:user_id>/', views.toggle_active, name='toggle_active'),
]