from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # Built-in Django Admin (accessible if needed for raw DB management)
    path('django-admin/', admin.site.urls),
    
    # Custom ExamAI Routes (including /admin/ and /admin/users/)
    path('', include('exam_app.urls')),
]