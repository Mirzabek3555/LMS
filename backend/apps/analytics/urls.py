from django.urls import path
from . import views

urlpatterns = [
    path("dashboard/", views.DashboardStatsView.as_view(), name="dashboard-stats"),
    path("student-progress/", views.StudentProgressView.as_view(), name="student-progress"),
    path("student-progress/<uuid:student_id>/", views.StudentProgressView.as_view(), name="student-progress-detail"),
    path("attendance/", views.AttendanceAnalyticsView.as_view(), name="attendance-analytics"),
]
