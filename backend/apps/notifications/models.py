"""Notifications system — multi-channel (email, SMS, Telegram, push)."""
from django.db import models
from core.models import BaseModel


class NotificationChannel(models.TextChoices):
    EMAIL = "email", "Email"
    SMS = "sms", "SMS"
    TELEGRAM = "telegram", "Telegram"
    PUSH = "push", "Push Notification"
    IN_APP = "in_app", "In-App"


class NotificationType(models.TextChoices):
    LESSON_REMINDER = "lesson_reminder", "Lesson Reminder"
    ATTENDANCE_MARKED = "attendance_marked", "Attendance Marked"
    HOMEWORK_ASSIGNED = "homework_assigned", "Homework Assigned"
    HOMEWORK_DEADLINE = "homework_deadline", "Homework Deadline"
    EXAM_SCHEDULED = "exam_scheduled", "Exam Scheduled"
    EXAM_RESULT = "exam_result", "Exam Result"
    PAYMENT_DUE = "payment_due", "Payment Due"
    PAYMENT_RECEIVED = "payment_received", "Payment Received"
    NEW_MESSAGE = "new_message", "New Message"
    ANNOUNCEMENT = "announcement", "Announcement"
    SYSTEM = "system", "System"


class Notification(BaseModel):
    """Notification record for a user."""

    recipient = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="notifications"
    )
    notification_type = models.CharField(max_length=30, choices=NotificationType.choices)
    title = models.CharField(max_length=200)
    body = models.TextField()
    data = models.JSONField(default=dict, blank=True)  # extra payload
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    action_url = models.CharField(max_length=300, blank=True)

    class Meta:
        db_table = "notifications_notification"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["notification_type"]),
        ]

    def __str__(self):
        return f"{self.recipient.full_name} — {self.title}"

    def mark_read(self):
        from django.utils import timezone
        self.is_read = True
        self.read_at = timezone.now()
        self.save(update_fields=["is_read", "read_at"])


class NotificationLog(BaseModel):
    """Log of every notification dispatch attempt."""

    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name="logs")
    channel = models.CharField(max_length=15, choices=NotificationChannel.choices)
    status = models.CharField(
        max_length=10,
        choices=[("pending", "Pending"), ("sent", "Sent"), ("failed", "Failed"), ("skipped", "Skipped")],
        default="pending",
    )
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notifications_log"
        ordering = ["-created_at"]
