from django.urls import path
from . import views

urlpatterns = [
    path("<uuid:lesson_id>/mark/", views.MarkAttendanceView.as_view(), name="mark-attendance"),
    path("<uuid:lesson_id>/list/", views.AttendanceListView.as_view(), name="attendance-list"),
    path("<uuid:lesson_id>/qr/generate/", views.GenerateQRView.as_view(), name="generate-qr"),
    path("qr/scan/", views.ScanQRView.as_view(), name="scan-qr"),
    path("student/<uuid:student_id>/summary/", views.StudentAttendanceSummaryView.as_view(), name="attendance-summary"),
]
