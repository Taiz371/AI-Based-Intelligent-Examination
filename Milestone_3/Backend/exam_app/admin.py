from django.contrib import admin
from .models import Student, Teacher, ProctorEvent

# Customize Admin Header & Title
admin.site.site_header = "Administrator"
admin.site.site_title = "Administrator Portal"
admin.site.index_title = "Welcome to Administrator Portal"

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'institute', 'roll_number', 'class_year')

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):    list_display = ('first_name', 'last_name', 'email', 'institute', 'department')

@admin.register(ProctorEvent)
class ProctorEventAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'event_type', 'seconds_in', 'created_at')
    list_filter = ('event_type',)
