"""Notifications WebSocket consumer and routing."""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.urls import re_path


class NotificationConsumer(AsyncWebsocketConsumer):
    """Push real-time in-app notifications to authenticated users."""

    async def connect(self):
        self.user = self.scope["user"]
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        self.group_name = f"notifications_{self.user.id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Send unread count on connect
        count = await self._get_unread_count()
        await self.send(text_data=json.dumps({"type": "unread_count", "count": count}))

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        if data.get("type") == "mark_read":
            notification_id = data.get("notification_id")
            if notification_id:
                await self._mark_read(notification_id)

    async def send_notification(self, event):
        """Called by Celery task via channel layer to push notification."""
        await self.send(text_data=json.dumps({"type": "notification", **event}))

    @database_sync_to_async
    def _get_unread_count(self):
        from .models import Notification
        return Notification.objects.filter(recipient=self.user, is_read=False).count()

    @database_sync_to_async
    def _mark_read(self, notification_id):
        from .models import Notification
        try:
            n = Notification.objects.get(id=notification_id, recipient=self.user)
            n.mark_read()
        except Notification.DoesNotExist:
            pass


websocket_urlpatterns = [
    re_path(r"ws/notifications/$", NotificationConsumer.as_asgi()),
]
