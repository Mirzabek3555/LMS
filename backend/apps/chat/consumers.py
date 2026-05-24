"""WebSocket consumer for real-time chat."""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    """Handles WebSocket connections for a chat room."""

    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"chat_{self.room_id}"
        self.user = self.scope["user"]

        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        # Verify user is a participant
        is_participant = await self._check_participant()
        if not is_participant:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        # Notify others user joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {"type": "user_status", "user_id": str(self.user.id), "status": "online"},
        )
        logger.info("User %s connected to room %s", self.user.id, self.room_id)

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_send(
                self.room_group_name,
                {"type": "user_status", "user_id": str(self.user.id), "status": "offline"},
            )
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            msg_type = data.get("type", "message")

            if msg_type == "message":
                await self._handle_message(data)
            elif msg_type == "typing":
                await self._handle_typing(data)
            elif msg_type == "read":
                await self._handle_read(data)
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({"error": "Invalid JSON"}))

    async def _handle_message(self, data):
        content = data.get("content", "").strip()
        if not content:
            return

        message = await self._save_message(content, data.get("reply_to"))
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message_id": str(message.id),
                "content": content,
                "sender_id": str(self.user.id),
                "sender_name": self.user.full_name,
                "reply_to": data.get("reply_to"),
                "timestamp": message.created_at.isoformat(),
            },
        )

    async def _handle_typing(self, data):
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "typing_indicator",
                "user_id": str(self.user.id),
                "user_name": self.user.full_name,
                "is_typing": data.get("is_typing", False),
            },
        )

    async def _handle_read(self, data):
        message_id = data.get("message_id")
        if message_id:
            await self._mark_read(message_id)

    # ---- Channel layer event handlers ----
    async def chat_message(self, event):
        await self.send(text_data=json.dumps({"type": "message", **event}))

    async def typing_indicator(self, event):
        if event["user_id"] != str(self.user.id):
            await self.send(text_data=json.dumps({"type": "typing", **event}))

    async def user_status(self, event):
        await self.send(text_data=json.dumps({"type": "status", **event}))

    # ---- DB operations ----
    @database_sync_to_async
    def _check_participant(self):
        from .models import ChatRoom
        return ChatRoom.objects.filter(
            id=self.room_id, participants=self.user
        ).exists()

    @database_sync_to_async
    def _save_message(self, content, reply_to_id=None):
        from .models import ChatRoom, Message
        room = ChatRoom.objects.get(id=self.room_id)
        msg = Message.objects.create(
            room=room,
            sender=self.user,
            content=content,
            reply_to_id=reply_to_id,
        )
        room.last_message_at = timezone.now()
        room.save(update_fields=["last_message_at"])
        return msg

    @database_sync_to_async
    def _mark_read(self, message_id):
        from .models import Message, MessageReadStatus
        try:
            msg = Message.objects.get(id=message_id)
            MessageReadStatus.objects.get_or_create(message=msg, user=self.user)
        except Message.DoesNotExist:
            pass
