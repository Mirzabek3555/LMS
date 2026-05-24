"""Analytics models — aggregated statistics and AI predictions."""
from django.db import models
from core.models import TimeStampedModel


class StudentAnalytics(TimeStampedModel):
    """Periodic snapshot of a student's performance metrics."""

    student = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="analytics")
    group = models.ForeignKey("groups.Group", on_delete=models.CASCADE, related_name="student_analytics")
    period_start = models.DateField()
    period_end = models.DateField()

    # Attendance
    total_lessons = models.PositiveSmallIntegerField(default=0)
    attended_lessons = models.PositiveSmallIntegerField(default=0)
    attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Homework
    total_homework = models.PositiveSmallIntegerField(default=0)
    submitted_homework = models.PositiveSmallIntegerField(default=0)
    avg_homework_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    # Exams
    total_exams = models.PositiveSmallIntegerField(default=0)
    passed_exams = models.PositiveSmallIntegerField(default=0)
    avg_exam_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    # Engagement
    chat_messages_count = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)

    # AI analysis
    ai_performance_summary = models.TextField(blank=True)
    ai_strengths = models.JSONField(default=list, blank=True)
    ai_weaknesses = models.JSONField(default=list, blank=True)
    ai_recommendations = models.JSONField(default=list, blank=True)
    ai_predicted_grade = models.CharField(max_length=5, blank=True)
    ai_risk_level = models.CharField(
        max_length=10,
        choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")],
        blank=True,
    )

    class Meta:
        db_table = "analytics_student"
        ordering = ["-period_end"]
        indexes = [models.Index(fields=["student", "group", "period_end"])]

    def __str__(self):
        return f"{self.student.full_name} — {self.period_start} to {self.period_end}"


class MentorPerformance(TimeStampedModel):
    """Aggregated mentor performance metrics."""

    mentor = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="performance_metrics")
    period_start = models.DateField()
    period_end = models.DateField()
    center = models.ForeignKey("centers.EducationalCenter", on_delete=models.CASCADE, related_name="mentor_metrics")

    total_lessons_conducted = models.PositiveSmallIntegerField(default=0)
    cancelled_lessons = models.PositiveSmallIntegerField(default=0)
    avg_attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    avg_student_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    homework_grading_time_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    student_satisfaction_score = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)

    class Meta:
        db_table = "analytics_mentor_performance"
        ordering = ["-period_end"]
