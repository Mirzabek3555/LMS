"""Exam and Test System models."""
from django.db import models
from django.utils import timezone
from core.models import BaseModel


class QuestionType(models.TextChoices):
    MULTIPLE_CHOICE = "multiple_choice", "Multiple Choice"
    SINGLE_CHOICE = "single_choice", "Single Choice"
    SHORT_TEXT = "short_text", "Short Text"
    LONG_TEXT = "long_text", "Long Text"
    CODE = "code", "Code"
    FILE_UPLOAD = "file_upload", "File Upload"
    MATCHING = "matching", "Matching"
    TRUE_FALSE = "true_false", "True / False"


class DifficultyLevel(models.TextChoices):
    EASY = "easy", "Easy"
    MEDIUM = "medium", "Medium"
    HARD = "hard", "Hard"


class Exam(BaseModel):
    """An exam or quiz within a group/course."""

    group = models.ForeignKey("groups.Group", on_delete=models.CASCADE, related_name="exams")
    lesson = models.ForeignKey("courses.Lesson", on_delete=models.SET_NULL, null=True, blank=True, related_name="exams")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    exam_type = models.CharField(
        max_length=20,
        choices=[("quiz", "Quiz"), ("midterm", "Midterm"), ("final", "Final"), ("mock", "Mock"), ("coding", "Coding")],
        default="quiz",
    )
    difficulty = models.CharField(max_length=10, choices=DifficultyLevel.choices, default=DifficultyLevel.MEDIUM)

    # Scheduling
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=60)

    # Settings
    max_score = models.PositiveSmallIntegerField(default=100)
    passing_score = models.PositiveSmallIntegerField(default=60)
    shuffle_questions = models.BooleanField(default=True)
    shuffle_answers = models.BooleanField(default=True)
    show_results_immediately = models.BooleanField(default=True)
    allow_review = models.BooleanField(default=True)
    max_attempts = models.PositiveSmallIntegerField(default=1)

    # AI-generated
    is_ai_generated = models.BooleanField(default=False)
    ai_generation_prompt = models.TextField(blank=True)

    class Meta:
        db_table = "exams_exam"
        ordering = ["-start_datetime"]

    def __str__(self):
        return f"{self.title} — {self.group.name}"

    @property
    def is_active(self):
        now = timezone.now()
        return self.start_datetime <= now <= self.end_datetime

    @property
    def is_upcoming(self):
        return timezone.now() < self.start_datetime


class Question(BaseModel):
    """A single question in an exam."""

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions")
    question_type = models.CharField(max_length=20, choices=QuestionType.choices)
    text = models.TextField()
    explanation = models.TextField(blank=True)
    points = models.PositiveSmallIntegerField(default=1)
    order = models.PositiveSmallIntegerField(default=0)
    difficulty = models.CharField(max_length=10, choices=DifficultyLevel.choices, default=DifficultyLevel.MEDIUM)

    # Code question settings
    programming_language = models.CharField(max_length=30, blank=True)
    starter_code = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)

    # Matching pairs (JSON: [{"left": "...", "right": "..."}])
    matching_pairs = models.JSONField(default=list, blank=True)

    # Media
    image = models.ImageField(upload_to="exams/questions/", null=True, blank=True)

    class Meta:
        db_table = "exams_question"
        ordering = ["order"]


class AnswerChoice(BaseModel):
    """An answer option for multiple/single choice questions."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.TextField()
    is_correct = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)
    explanation = models.TextField(blank=True)

    class Meta:
        db_table = "exams_answer_choice"
        ordering = ["order"]


class ExamSession(BaseModel):
    """A student's attempt at an exam."""

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="sessions")
    student = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="exam_sessions")
    attempt_number = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(
        max_length=15,
        choices=[("started", "Started"), ("submitted", "Submitted"), ("grading", "Grading"), ("graded", "Graded"), ("timed_out", "Timed Out")],
        default="started",
    )
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    time_spent_seconds = models.PositiveIntegerField(default=0)

    # Scores
    total_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_passed = models.BooleanField(null=True, blank=True)

    # AI-generated feedback
    ai_feedback = models.TextField(blank=True)

    class Meta:
        db_table = "exams_session"
        unique_together = ["exam", "student", "attempt_number"]
        ordering = ["-started_at"]


class StudentAnswer(BaseModel):
    """A student's answer to a specific question in an exam session."""

    session = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="student_answers")

    # Choice answers
    selected_choices = models.ManyToManyField(AnswerChoice, blank=True)

    # Text/code answers
    text_answer = models.TextField(blank=True)
    file_upload = models.FileField(upload_to="exams/submissions/", null=True, blank=True)

    # Grading
    points_earned = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    grader_feedback = models.TextField(blank=True)

    class Meta:
        db_table = "exams_student_answer"
        unique_together = ["session", "question"]
