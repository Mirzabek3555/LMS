"""
Files views.
"""
import os
from rest_framework import viewsets, permissions, status, serializers
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from .models import FileUpload

class FileUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileUpload
        fields = ["id", "file", "original_name", "file_type", "size_bytes", "uploaded_by", "created_at"]
        read_only_fields = ["id", "original_name", "file_type", "size_bytes", "uploaded_by", "created_at"]

class FileUploadViewSet(viewsets.ModelViewSet):
    queryset = FileUpload.objects.all()
    serializer_class = FileUploadSerializer
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role in ["super_admin", "admin", "mentor"]:
            return FileUpload.objects.all()
        return FileUpload.objects.filter(uploaded_by=self.request.user)

    def perform_create(self, serializer):
        uploaded_file = self.request.data.get("file")
        if uploaded_file:
            serializer.save(
                uploaded_by=self.request.user,
                original_name=uploaded_file.name,
                file_type=uploaded_file.content_type or "application/octet-stream",
                size_bytes=uploaded_file.size
            )
        else:
            serializer.save(uploaded_by=self.request.user)
