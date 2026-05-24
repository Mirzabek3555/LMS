"""Course, Module, Lesson, and Material models."""
from django.db import models
from core.models import BaseModel


class CourseLevel(models.TextChoices):
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"
    ALL = "all", "All Levels"


class Course(BaseModel):
    """Top-level educational course."""

    center = models.ForeignKey("centers.EducationalCenter", on_delete=models.CASCADE, related_name="courses")
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    short_description = models.CharField(max_length=300, blank=True)
    cover_image = models.ImageField(upload_to="courses/covers/", null=True, blank=True)
    level = models.CharField(max_length=15, choices=CourseLevel.choices, default=CourseLevel.BEGINNER)
    duration_weeks = models.PositiveSmallIntegerField(default=12)
    is_active = models.BooleanField(default=True)

    # AI-generated roadmap
    roadmap = models.JSONField(default=list, blank=True)
    prerequisites = models.JSONField(default=list, blank=True)
    skills_gained = models.JSONField(default=list, blank=True)

    # Price (base price)
    base_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        db_table = "courses_course"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Module(BaseModel):
    """A chapter/module within a course."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    duration_weeks = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "courses_module"
        ordering = ["order"]

    def __str__(self):
        return f"{self.course.name} — {self.title}"


class Lesson(BaseModel):
    """A single lesson session."""

    group = models.ForeignKey("groups.Group", on_delete=models.CASCADE, related_name="lessons")
    module = models.ForeignKey(Module, on_delete=models.SET_NULL, null=True, blank=True, related_name="lessons")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    lesson_number = models.PositiveSmallIntegerField(default=1)

    # Scheduling
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=90)

    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ("scheduled", "Scheduled"),
            ("in_progress", "In Progress"),
            ("completed", "Completed"),
            ("cancelled", "Cancelled"),
            ("postponed", "Postponed"),
        ],
        default="scheduled",
    )

    # Content
    lesson_notes = models.TextField(blank=True)
    homework_description = models.TextField(blank=True)
    homework_deadline = models.DateTimeField(null=True, blank=True)

    # Online lesson
    recording_url = models.URLField(blank=True)
    meeting_url = models.URLField(blank=True)

    # AI-generated plan
    ai_lesson_plan = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "courses_lesson"
        ordering = ["scheduled_date", "scheduled_time"]
        indexes = [
            models.Index(fields=["group", "scheduled_date"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"Lesson {self.lesson_number}: {self.title} ({self.group.name})"


class LessonMaterial(BaseModel):
    """Files and resources attached to a lesson."""

    MATERIAL_TYPES = [
        ("document", "Document"),
        ("video", "Video"),
        ("presentation", "Presentation"),
        ("code", "Code Sample"),
        ("link", "External Link"),
        ("image", "Image"),
    ]

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="materials")
    title = models.CharField(max_length=200)
    material_type = models.CharField(max_length=20, choices=MATERIAL_TYPES)
    file = models.FileField(upload_to="lessons/materials/%Y/%m/", null=True, blank=True)
    external_url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "courses_lesson_material"
        ordering = ["order"]
