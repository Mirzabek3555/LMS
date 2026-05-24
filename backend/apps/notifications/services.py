"""Notification service — multi-channel dispatcher."""
import logging
from celery import shared_task
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.conf import settings

logger = logging.getLogger(__name__)


def send_notification(recipient, notification_type, title, body, data=None, channels=None):
    """
    Create and dispatch a notification to one or more channels.
    Channels default to user's preferences.
    """
    from .models import Notification, NotificationChannel
    n = Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        body=body,
        data=data or {},
    )
    # Push in-app immediately
    _push_to_websocket(n)

    # Queue other channels
    channels = channels or _get_user_channels(recipient)
    for ch in channels:
        dispatch_notification_channel.delay(str(n.id), ch)

    return n


def _push_to_websocket(notification):
    channel_layer = get_channel_layer()
    group_name = f"notifications_{notification.recipient.id}"
    try:
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                "type": "send_notification",
                "id": str(notification.id),
                "notification_type": notification.notification_type,
                "title": notification.title,
                "body": notification.body,
                "data": notification.data,
                "created_at": notification.created_at.isoformat(),
            },
        )
    except Exception as e:
        logger.warning("WebSocket push failed: %s", e)


def _get_user_channels(user):
    from .models import NotificationChannel
    channels = [NotificationChannel.IN_APP]
    profile = getattr(user, "profile", None)
    if profile:
        if profile.email_notifications:
            channels.append(NotificationChannel.EMAIL)
        if profile.sms_notifications:
            channels.append(NotificationChannel.SMS)
        if profile.telegram_notifications and user.telegram_chat_id:
            channels.append(NotificationChannel.TELEGRAM)
    return channels


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def dispatch_notification_channel(self, notification_id, channel):
    """Dispatch notification to a specific channel."""
    from .models import Notification, NotificationLog, NotificationChannel
    try:
        notification = Notification.objects.get(id=notification_id)
        log = NotificationLog.objects.create(notification=notification, channel=channel)

        if channel == NotificationChannel.EMAIL:
            _send_email(notification, log)
        elif channel == NotificationChannel.TELEGRAM:
            _send_telegram(notification, log)
        elif channel == NotificationChannel.SMS:
            _send_sms(notification, log)

    except Exception as exc:
        logger.error("Notification dispatch failed: %s", exc)
        raise self.retry(exc=exc)


def _send_email(notification, log):
    from django.core.mail import send_mail
    from django.utils import timezone
    try:
        send_mail(
            notification.title,
            notification.body,
            settings.DEFAULT_FROM_EMAIL,
            [notification.recipient.email],
        )
        log.status = "sent"
        log.sent_at = timezone.now()
    except Exception as e:
        log.status = "failed"
        log.error_message = str(e)
    finally:
        log.save(update_fields=["status", "sent_at", "error_message"])


def _send_telegram(notification, log):
    import requests
    from django.utils import timezone
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = notification.recipient.telegram_chat_id
    if not token or not chat_id:
        log.status = "skipped"
        log.save(update_fields=["status"])
        return
    try:
        text = f"*{notification.title}*\n\n{notification.body}"
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            timeout=10,
        )
        if resp.status_code == 200:
            log.status = "sent"
            log.sent_at = timezone.now()
        else:
            log.status = "failed"
            log.error_message = resp.text
    except Exception as e:
        log.status = "failed"
        log.error_message = str(e)
    finally:
        log.save(update_fields=["status", "sent_at", "error_message"])


def _send_sms(notification, log):
    """SMS via Eskiz.uz (Uzbekistan)."""
    from django.utils import timezone
    import requests
    phone = notification.recipient.phone
    if not phone:
        log.status = "skipped"
        log.save(update_fields=["status"])
        return
    try:
        # Simplified SMS send (would need auth token in production)
        log.status = "skipped"
        log.error_message = "SMS not configured"
    except Exception as e:
        log.status = "failed"
        log.error_message = str(e)
    finally:
        log.save(update_fields=["status", "sent_at", "error_message"])
