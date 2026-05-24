"""Gamification system — XP, badges, leaderboard."""
from django.db import models
from core.models import BaseModel


class Badge(BaseModel):
    """Achievable badges for students."""

    BADGE_CATEGORIES = [
        ("attendance", "Attendance"),
        ("homework", "Homework"),
        ("exam", "Exam"),
        ("streak", "Streak"),
        ("special", "Special"),
    ]

    name = models.CharField(max_length=100)
    description = models.TextField()
    icon = models.ImageField(upload_to="gamification/badges/", null=True, blank=True)
    icon_emoji = models.CharField(max_length=10, blank=True)
    category = models.CharField(max_length=20, choices=BADGE_CATEGORIES)
    xp_reward = models.PositiveSmallIntegerField(default=50)
    is_active = models.BooleanField(default=True)

    # Trigger conditions (JSON rules engine)
    trigger_condition = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "gamification_badge"
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.icon_emoji} {self.name}"


class StudentBadge(BaseModel):
    """Badge awarded to a student."""

    student = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="badges")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="earned_by")
    awarded_at = models.DateTimeField(auto_now_add=True)
    awarded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="awarded_badges"
    )
    group = models.ForeignKey("groups.Group", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        db_table = "gamification_student_badge"
        unique_together = ["student", "badge", "group"]
        ordering = ["-awarded_at"]


class XPLog(BaseModel):
    """XP points earned by a student."""

    XP_SOURCES = [
        ("attendance", "Attendance"),
        ("homework", "Homework Submitted"),
        ("homework_score", "Homework Score"),
        ("exam", "Exam Passed"),
        ("exam_perfect", "Perfect Exam Score"),
        ("badge", "Badge Earned"),
        ("streak", "Daily Streak"),
        ("participation", "Class Participation"),
        ("manual", "Manual Award"),
    ]

    student = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="xp_logs")
    source = models.CharField(max_length=30, choices=XP_SOURCES)
    xp_amount = models.IntegerField()  # can be negative
    description = models.CharField(max_length=200, blank=True)
    reference_id = models.UUIDField(null=True, blank=True)  # links to lesson, exam, etc.
    group = models.ForeignKey("groups.Group", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        db_table = "gamification_xp_log"
        ordering = ["-created_at"]


class LeaderboardEntry(models.Model):
    """Current leaderboard position for a student in a group."""

    group = models.ForeignKey("groups.Group", on_delete=models.CASCADE, related_name="leaderboard")
    student = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="leaderboard_entries")
    total_xp = models.PositiveIntegerField(default=0)
    rank = models.PositiveSmallIntegerField(default=0)
    badges_count = models.PositiveSmallIntegerField(default=0)
    avg_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "gamification_leaderboard"
        unique_together = ["group", "student"]
        ordering = ["rank"]
