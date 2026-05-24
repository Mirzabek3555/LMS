"""Celery tasks for accounts — OTP emails, welcome emails."""
import logging

from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings

User = get_user_model()
logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_otp_email(self, user_id, code, otp_type):
    """Send OTP code via email."""
    try:
        user = User.objects.get(id=user_id)
        subject_map = {
            "email_verify": "Verify your EduPlatform account",
            "phone_verify": "Phone verification — EduPlatform",
            "password_reset": "Password reset — EduPlatform",
        }
        subject = subject_map.get(otp_type, "EduPlatform OTP")
        message = f"""
Hello {user.first_name},

Your verification code is: {code}

This code expires in 10 minutes. Do not share it with anyone.

— EduPlatform Team
        """
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
        logger.info("OTP email sent to %s (%s)", user.email, otp_type)
    except Exception as exc:
        logger.error("Failed to send OTP email: %s", exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_welcome_email(self, user_id):
    """Send welcome email after registration."""
    try:
        user = User.objects.get(id=user_id)
        send_mail(
            "Welcome to EduPlatform! 🎓",
            f"Hello {user.first_name},\n\nWelcome to EduPlatform! Your educational journey starts here.\n\n— EduPlatform Team",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
    except Exception as exc:
        logger.error("Failed to send welcome email: %s", exc)
        raise self.retry(exc=exc)
