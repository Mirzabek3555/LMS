"""Educational Centers & Branches."""
import uuid
from django.db import models
from core.models import BaseModel


class EducationalCenter(BaseModel):
    """Top-level educational organization."""

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=100)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to="centers/logos/", null=True, blank=True)
    website = models.URLField(blank=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=300, blank=True)
    city = models.CharField(max_length=100, default="Tashkent")
    country = models.CharField(max_length=100, default="Uzbekistan")
    is_active = models.BooleanField(default=True)

    # Subscription/billing
    plan = models.CharField(
        max_length=20,
        choices=[("free", "Free"), ("basic", "Basic"), ("pro", "Pro"), ("enterprise", "Enterprise")],
        default="free",
    )
    max_students = models.PositiveIntegerField(default=100)
    max_mentors = models.PositiveIntegerField(default=10)

    # Settings
    settings = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "centers_educational_center"
        verbose_name = "Educational Center"

    def __str__(self):
        return self.name

    @property
    def active_student_count(self):
        return self.users.filter(role="student", is_active=True).count()


class Branch(BaseModel):
    """Physical branch of an educational center."""

    center = models.ForeignKey(EducationalCenter, on_delete=models.CASCADE, related_name="branches")
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300)
    phone = models.CharField(max_length=20, blank=True)
    manager = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_branches",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "centers_branch"
        verbose_name = "Branch"
        verbose_name_plural = "Branches"

    def __str__(self):
        return f"{self.center.name} — {self.name}"
