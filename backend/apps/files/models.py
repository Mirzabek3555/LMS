"""
Files models for uploads.
"""
from django.db import models
from core.models import BaseModel

class FileUpload(BaseModel):
    """Generic file upload model for attachments, materials, etc."""
    file = models.FileField(upload_to="uploads/%Y/%m/")
    original_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=100)
    size_bytes = models.BigIntegerField()
    uploaded_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.original_name
