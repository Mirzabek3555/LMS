"""AI Assistant URLs."""
from django.urls import path
from . import views

urlpatterns = [
    path("chat/", views.AIChatView.as_view(), name="ai-chat"),
    path("lesson-plan/", views.AILessonPlanView.as_view(), name="ai-lesson-plan"),
    path("generate-test/", views.AITestGeneratorView.as_view(), name="ai-test-generator"),
    path("analyze-student/", views.AIStudentAnalyzerView.as_view(), name="ai-student-analyzer"),
    path("sessions/", views.AISessionListView.as_view(), name="ai-sessions"),
    path("sessions/<uuid:pk>/", views.AISessionDetailView.as_view(), name="ai-session-detail"),
]
