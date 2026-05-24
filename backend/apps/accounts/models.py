"""
Accounts App — User model, roles, JWT auth, OTP verification.
"""
import random
import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from core.models import TimeStampedModel


class UserRole(models.TextChoices):
    SUPER_ADMIN = "super_admin", "Super Admin"
    ADMIN = "admin", "Admin"
    MENTOR = "mentor", "Mentor"
    ASSISTANT_MENTOR = "assistant_mentor", "Assistant Mentor"
    STUDENT = "student", "Student"
    PARENT = "parent", "Parent"


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", UserRole.SUPER_ADMIN)
        extra_fields.setdefault("is_verified", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    """Custom user model with role-based access control."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.STUDENT)
    center = models.ForeignKey(
        "centers.EducationalCenter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )

    # Status
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    # Preferences
    language = models.CharField(
        max_length=5,
        choices=[("en", "English"), ("uz", "Uzbek"), ("ru", "Russian")],
        default="en",
    )
    timezone = models.CharField(max_length=50, default="Asia/Tashkent")

    # Telegram
    telegram_chat_id = models.CharField(max_length=50, null=True, blank=True)
    telegram_username = models.CharField(max_length=100, null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        db_table = "accounts_user"
        verbose_name = "User"
        verbose_name_plural = "Users"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["role"]),
            models.Index(fields=["center"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.role})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def is_mentor_or_above(self):
        return self.role in [
            UserRole.SUPER_ADMIN, UserRole.ADMIN,
            UserRole.MENTOR, UserRole.ASSISTANT_MENTOR,
        ]

    def is_admin_or_above(self):
        return self.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]


class UserProfile(TimeStampedModel):
    """Extended profile information for users."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", null=True, blank=True)
    bio = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="Uzbekistan")

    # Social links
    github_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)

    # Student-specific
    skills = models.JSONField(default=list, blank=True)  # ["Python", "Django", ...]
    technologies = models.JSONField(default=list, blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0)

    # Mentor-specific
    specialization = models.CharField(max_length=200, blank=True)
    certifications = models.JSONField(default=list, blank=True)

    # Notifications preferences
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=True)
    telegram_notifications = models.BooleanField(default=True)

    class Meta:
        db_table = "accounts_user_profile"

    def __str__(self):
        return f"Profile: {self.user.full_name}"


class OTPVerification(TimeStampedModel):
    """OTP for phone/email verification and password reset."""

    OTP_TYPE_CHOICES = [
        ("email_verify", "Email Verification"),
        ("phone_verify", "Phone Verification"),
        ("password_reset", "Password Reset"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="otps")
    otp_type = models.CharField(max_length=20, choices=OTP_TYPE_CHOICES)
    code = models.CharField(max_length=6)
    is_used = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "accounts_otp_verification"
        ordering = ["-created_at"]

    @classmethod
    def generate(cls, user, otp_type):
        code = str(random.randint(100000, 999999))
        expires_at = timezone.now() + timezone.timedelta(minutes=10)
        return cls.objects.create(
            user=user, otp_type=otp_type, code=code, expires_at=expires_at
        )

    def is_valid(self, code):
        if self.is_used:
            return False, "OTP already used."
        if timezone.now() > self.expires_at:
            return False, "OTP expired."
        if self.attempts >= 5:
            return False, "Too many attempts."
        self.attempts += 1
        self.save(update_fields=["attempts"])
        if self.code != code:
            return False, "Invalid OTP."
        self.is_used = True
        self.save(update_fields=["is_used"])
        return True, "Valid."


class ActivityLog(TimeStampedModel):
    """Audit log for all significant user actions."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="activity_logs")
    action = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_activity_log"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "action", "created_at"])]

    def __str__(self):
        return f"{self.user} — {self.action}"
