"""Chat — Real-time WebSocket messaging models."""
import uuid
from django.db import models
from core.models import BaseModel


class ChatRoom(BaseModel):
    """A chat room — can be direct (2 users) or group-based."""

    ROOM_TYPES = [
        ("direct", "Direct Message"),
        ("group", "Group Chat"),
        ("announcement", "Announcement"),
    ]

    name = models.CharField(max_length=200, blank=True)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES, default="direct")
    group = models.ForeignKey(
        "groups.Group", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="chat_rooms"
    )
    participants = models.ManyToManyField(
        "accounts.User", related_name="chat_rooms", blank=True
    )
    is_active = models.BooleanField(default=True)
    last_message_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "chat_room"
        ordering = ["-last_message_at"]

    def __str__(self):
        return self.name or f"Room {self.id}"


class Message(BaseModel):
    """A single chat message."""

    MESSAGE_TYPES = [
        ("text", "Text"),
        ("file", "File"),
        ("image", "Image"),
        ("voice", "Voice"),
        ("system", "System"),
    ]

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="sent_messages")
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default="text")
    content = models.TextField(blank=True)
    file = models.FileField(upload_to="chat/files/%Y/%m/", null=True, blank=True)
    reply_to = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replies"
    )
    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "chat_message"
        ordering = ["created_at"]
        indexes = [models.Index(fields=["room", "created_at"])]

    def __str__(self):
        return f"{self.sender.full_name}: {self.content[:50]}"


class MessageReadStatus(models.Model):
    """Track which messages each user has read."""

    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="read_by")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="read_messages")
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "chat_message_read_status"
        unique_together = ["message", "user"]
