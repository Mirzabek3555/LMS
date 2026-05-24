"""AI Assistant models."""
from django.db import models
from core.models import BaseModel


class AISession(BaseModel):
    """A conversation session with the AI assistant."""

    SESSION_TYPES = [
        ("general", "General Assistant"),
        ("lesson_help", "Lesson Help"),
        ("exam_prep", "Exam Preparation"),
        ("code_review", "Code Review"),
        ("mentor_tool", "Mentor Tool"),
    ]

    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="ai_sessions")
    session_type = models.CharField(max_length=20, choices=SESSION_TYPES, default="general")
    title = models.CharField(max_length=200, blank=True)
    total_tokens_used = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "ai_session"
        ordering = ["-created_at"]


class AIMessage(BaseModel):
    """A single message in an AI session."""

    session = models.ForeignKey(AISession, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=[("user", "User"), ("assistant", "Assistant")])
    content = models.TextField()
    tokens_used = models.PositiveIntegerField(default=0)
    language_detected = models.CharField(max_length=5, blank=True)

    class Meta:
        db_table = "ai_message"
        ordering = ["created_at"]
