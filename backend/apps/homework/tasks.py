"""
Celery tasks for homework — AI feedback, plagiarism checks.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_ai_feedback(self, submission_id: str):
    """Generate AI feedback for a homework submission."""
    try:
        from .models import HomeworkSubmission
        from apps.ai_assistant.services import check_plagiarism

        submission = HomeworkSubmission.objects.select_related("homework", "student").get(id=submission_id)

        # Plagiarism check
        if submission.github_url or submission.notes:
            content = submission.notes or ""
            if len(content) > 100:
                result = check_plagiarism(content)
                submission.plagiarism_score = result.get("score", 0.0)
                submission.ai_feedback = result.get("feedback", "")
                submission.save(update_fields=["plagiarism_score", "ai_feedback"])
                logger.info(f"AI feedback generated for submission {submission_id}")
    except Exception as exc:
        logger.error(f"AI feedback failed for {submission_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task
def send_homework_deadline_reminders():
    """Send reminders to students who haven't submitted homework near deadline."""
    from datetime import timedelta
    from django.utils import timezone
    from .models import Homework, HomeworkSubmission
    from apps.notifications.services import dispatch_notification

    upcoming = Homework.objects.filter(
        deadline__gte=timezone.now(),
        deadline__lte=timezone.now() + timedelta(hours=24),
    ).prefetch_related("lesson__module__course")

    for hw in upcoming:
        # Find students in the group who haven't submitted
        from apps.groups.models import GroupEnrollment
        enrollments = GroupEnrollment.objects.filter(
            group__lessons__module__lessons=hw.lesson,
            is_active=True
        ).select_related("student")

        submitted_ids = set(
            HomeworkSubmission.objects.filter(homework=hw).values_list("student_id", flat=True)
        )

        for enrollment in enrollments:
            if enrollment.student_id not in submitted_ids:
                dispatch_notification.delay(
                    user_id=str(enrollment.student_id),
                    title="Homework Deadline Approaching",
                    message=f"You have {hw.title} due in less than 24 hours!",
                    notification_type="homework_reminder",
                    channels=["websocket", "telegram"],
                )
