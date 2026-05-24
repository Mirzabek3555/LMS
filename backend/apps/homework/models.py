"""Homework system models."""
from django.db import models
from core.models import BaseModel


class HomeworkStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SUBMITTED = "submitted", "Submitted"
    LATE = "late", "Late Submitted"
    REVIEWED = "reviewed", "Reviewed"
    GRADED = "graded", "Graded"
    REJECTED = "rejected", "Rejected"


class Homework(BaseModel):
    """Homework assignment linked to a lesson."""

    lesson = models.ForeignKey("courses.Lesson", on_delete=models.CASCADE, related_name="homework_assignments")
    title = models.CharField(max_length=300)
    description = models.TextField()
    deadline = models.DateTimeField()
    max_score = models.PositiveSmallIntegerField(default=100)
    is_required = models.BooleanField(default=True)
    allow_late = models.BooleanField(default=True)
    late_penalty_percent = models.PositiveSmallIntegerField(default=20)

    # Files
    attachment = models.FileField(upload_to="homework/attachments/%Y/%m/", null=True, blank=True)

    # GitHub / coding tasks
    requires_github = models.BooleanField(default=False)
    github_template_url = models.URLField(blank=True)

    class Meta:
        db_table = "homework_homework"
        ordering = ["-deadline"]

    def __str__(self):
        return f"{self.title} — {self.lesson}"


class HomeworkSubmission(BaseModel):
    """Student submission for a homework assignment."""

    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="homework_submissions",
        limit_choices_to={"role": "student"},
    )
    status = models.CharField(max_length=15, choices=HomeworkStatus.choices, default=HomeworkStatus.PENDING)

    # Submission content
    text_answer = models.TextField(blank=True)
    github_url = models.URLField(blank=True)
    attachment = models.FileField(upload_to="homework/submissions/%Y/%m/", null=True, blank=True)

    # Grading
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="graded_submissions",
    )
    graded_at = models.DateTimeField(null=True, blank=True)

    # AI feedback
    ai_feedback = models.TextField(blank=True)
    ai_plagiarism_score = models.FloatField(null=True, blank=True)
    ai_code_quality_score = models.FloatField(null=True, blank=True)

    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "homework_submission"
        unique_together = ["homework", "student"]
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.student.full_name} → {self.homework.title}"

    @property
    def is_late(self):
        return self.submitted_at > self.homework.deadline

    @property
    def final_score(self):
        if self.score is None:
            return None
        if self.is_late and self.homework.allow_late:
            deduction = self.score * (self.homework.late_penalty_percent / 100)
            return max(0, float(self.score) - float(deduction))
        return float(self.score)
