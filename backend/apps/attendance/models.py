"""Attendance System models — daily marking, QR codes, analytics."""
import uuid
from django.db import models
from core.models import BaseModel


class AttendanceStatus(models.TextChoices):
    PRESENT = "present", "Present"
    ABSENT = "absent", "Absent"
    LATE = "late", "Late"
    EXCUSED = "excused", "Excused"
    REMOTE = "remote", "Remote"


class Attendance(BaseModel):
    """Individual student attendance record for a lesson."""

    lesson = models.ForeignKey("courses.Lesson", on_delete=models.CASCADE, related_name="attendances")
    student = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="attendances",
        limit_choices_to={"role": "student"},
    )
    status = models.CharField(max_length=10, choices=AttendanceStatus.choices, default=AttendanceStatus.ABSENT)
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_in_method = models.CharField(
        max_length=20,
        choices=[("manual", "Manual"), ("qr", "QR Code"), ("face", "Face Recognition")],
        default="manual",
    )
    minutes_late = models.PositiveSmallIntegerField(default=0)
    notes = models.CharField(max_length=300, blank=True)
    marked_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendances",
    )

    class Meta:
        db_table = "attendance_attendance"
        unique_together = ["lesson", "student"]
        indexes = [
            models.Index(fields=["lesson"]),
            models.Index(fields=["student", "status"]),
        ]

    def __str__(self):
        return f"{self.student.full_name} — {self.lesson} — {self.status}"


class QRAttendanceCode(BaseModel):
    """Temporary QR code for a lesson attendance session."""

    lesson = models.OneToOneField("courses.Lesson", on_delete=models.CASCADE, related_name="qr_code")
    code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    scan_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "attendance_qr_code"

    @property
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"QR for {self.lesson}"


class AttendanceSession(BaseModel):
    """Tracks an overall attendance-taking session for a lesson."""

    lesson = models.OneToOneField("courses.Lesson", on_delete=models.CASCADE, related_name="attendance_session")
    opened_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="+")
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    is_closed = models.BooleanField(default=False)
    total_present = models.PositiveSmallIntegerField(default=0)
    total_absent = models.PositiveSmallIntegerField(default=0)
    total_late = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "attendance_session"

    def calculate_stats(self):
        attendances = self.lesson.attendances.all()
        self.total_present = attendances.filter(status__in=["present", "late"]).count()
        self.total_absent = attendances.filter(status="absent").count()
        self.total_late = attendances.filter(status="late").count()
        self.save(update_fields=["total_present", "total_absent", "total_late"])
