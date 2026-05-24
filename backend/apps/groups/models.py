"""Group Management models."""
import uuid
from django.db import models
from django.utils import timezone
from core.models import BaseModel


class GroupStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"
    UPCOMING = "upcoming", "Upcoming"
    COMPLETED = "completed", "Completed"


class GroupType(models.TextChoices):
    ONLINE = "online", "Online"
    OFFLINE = "offline", "Offline"
    HYBRID = "hybrid", "Hybrid"


class DayOfWeek(models.IntegerChoices):
    MONDAY = 0, "Monday"
    TUESDAY = 1, "Tuesday"
    WEDNESDAY = 2, "Wednesday"
    THURSDAY = 3, "Thursday"
    FRIDAY = 4, "Friday"
    SATURDAY = 5, "Saturday"
    SUNDAY = 6, "Sunday"


class Group(BaseModel):
    """A teaching group within a course."""

    center = models.ForeignKey("centers.EducationalCenter", on_delete=models.CASCADE, related_name="groups")
    branch = models.ForeignKey("centers.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="groups")
    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="groups")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    group_type = models.CharField(max_length=10, choices=GroupType.choices, default=GroupType.OFFLINE)
    status = models.CharField(max_length=15, choices=GroupStatus.choices, default=GroupStatus.UPCOMING)

    # Mentors
    mentor = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mentored_groups",
        limit_choices_to={"role__in": ["mentor", "assistant_mentor"]},
    )
    assistant_mentor = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assistant_groups",
    )

    # Capacity
    max_students = models.PositiveSmallIntegerField(default=20)

    # Timing
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    lesson_duration_minutes = models.PositiveSmallIntegerField(default=90)

    # Online meeting
    meeting_url = models.URLField(blank=True)
    meeting_platform = models.CharField(
        max_length=30,
        choices=[("zoom", "Zoom"), ("google_meet", "Google Meet"), ("teams", "Teams"), ("other", "Other")],
        blank=True,
    )

    # Price per month
    monthly_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Stats (denormalized for performance)
    current_student_count = models.PositiveSmallIntegerField(default=0)
    total_lessons_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "groups_group"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["center", "status"]),
            models.Index(fields=["mentor"]),
            models.Index(fields=["course"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.course.name})"

    def update_student_count(self):
        self.current_student_count = self.enrollments.filter(is_active=True).count()
        self.save(update_fields=["current_student_count"])


class GroupSchedule(BaseModel):
    """Weekly recurring schedule for a group."""

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="schedules")
    day_of_week = models.IntegerField(choices=DayOfWeek.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "groups_schedule"
        unique_together = ["group", "day_of_week"]
        ordering = ["day_of_week", "start_time"]

    def __str__(self):
        return f"{self.group.name} — {self.get_day_of_week_display()} {self.start_time}"


class GroupEnrollment(BaseModel):
    """Student enrollment in a group."""

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="enrollments",
        limit_choices_to={"role": "student"},
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    is_trial = models.BooleanField(default=False)

    # Transfer tracking
    transferred_from = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transfers_out",
    )

    # Financial
    discount_percent = models.PositiveSmallIntegerField(default=0)
    monthly_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        db_table = "groups_enrollment"
        unique_together = ["group", "student"]
        indexes = [models.Index(fields=["student", "is_active"])]

    def __str__(self):
        return f"{self.student.full_name} → {self.group.name}"

    def save(self, *args, **kwargs):
        if not self.monthly_price:
            self.monthly_price = self.group.monthly_price * (1 - self.discount_percent / 100)
        super().save(*args, **kwargs)
        self.group.update_student_count()
