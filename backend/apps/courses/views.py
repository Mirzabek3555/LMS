"""
Courses, modules, lessons, materials — views, serializers, and URLs.
"""
from django.db import models
from rest_framework import viewsets, permissions, status, generics, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from drf_spectacular.utils import extend_schema, extend_schema_view

from core.permissions import IsMentor, IsAdmin, IsSuperAdmin
from core.pagination import StandardResultsPagination
from .models import Course, Module, Lesson, LessonMaterial, LessonStatus


# ── Serializers ─────────────────────────────────────────────────────────────

class LessonMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonMaterial
        fields = ["id", "title", "material_type", "file", "url", "description", "order", "created_at"]
        read_only_fields = ["id", "created_at"]


class LessonSerializer(serializers.ModelSerializer):
    materials = LessonMaterialSerializer(many=True, read_only=True)
    attendance_count = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = [
            "id", "module", "title", "description", "lesson_number",
            "scheduled_date", "actual_date", "duration_minutes", "status",
            "topic", "learning_objectives", "homework_description", "homework_deadline",
            "ai_lesson_plan", "video_url", "is_online", "meeting_url",
            "materials", "attendance_count", "created_at",
        ]
        read_only_fields = ["id", "created_at", "ai_lesson_plan"]

    def get_attendance_count(self, obj):
        return obj.attendances.filter(status="present").count()


class ModuleSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)
    lesson_count = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ["id", "course", "title", "description", "order", "lesson_count", "lessons", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_lesson_count(self, obj):
        return obj.lessons.count()


class CourseListSerializer(serializers.ModelSerializer):
    module_count = serializers.SerializerMethodField()
    center_name = serializers.CharField(source="center.name", read_only=True)

    class Meta:
        model = Course
        fields = [
            "id", "title", "slug", "description", "level", "category",
            "duration_months", "price", "is_active", "thumbnail",
            "center_name", "module_count", "created_at",
        ]
        read_only_fields = ["id", "slug", "created_at"]

    def get_module_count(self, obj):
        return obj.modules.count()


class CourseDetailSerializer(CourseListSerializer):
    modules = ModuleSerializer(many=True, read_only=True)

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + ["modules", "requirements", "what_you_learn", "syllabus"]


# ── ViewSets ────────────────────────────────────────────────────────────────

@extend_schema_view(
    list=extend_schema(summary="List courses"),
    retrieve=extend_schema(summary="Get course detail"),
    create=extend_schema(summary="Create course (Admin/Mentor)"),
    update=extend_schema(summary="Update course"),
    destroy=extend_schema(summary="Delete course"),
)
class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.filter(is_deleted=False).select_related("center").prefetch_related("modules")
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["level", "category", "is_active", "center"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "price", "title"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return CourseDetailSerializer
        return CourseListSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsAdmin() | IsSuperAdmin() | IsMentor())]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["get"])
    def lessons(self, request, pk=None):
        """All lessons across all modules for this course."""
        course = self.get_object()
        lessons = Lesson.objects.filter(
            module__course=course, is_deleted=False
        ).select_related("module").prefetch_related("materials").order_by("module__order", "lesson_number")
        serializer = LessonSerializer(lessons, many=True, context={"request": request})
        return Response(serializer.data)


class ModuleViewSet(viewsets.ModelViewSet):
    queryset = Module.objects.filter(is_deleted=False).select_related("course")
    serializer_class = ModuleSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["course"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsAdmin() | IsSuperAdmin() | IsMentor())]


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.filter(is_deleted=False).select_related("module__course").prefetch_related("materials")
    serializer_class = LessonSerializer
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["module", "status", "is_online", "scheduled_date"]
    ordering_fields = ["scheduled_date", "lesson_number"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsAdmin() | IsSuperAdmin() | IsMentor())]

    @action(detail=True, methods=["post"], url_path="complete")
    def mark_complete(self, request, pk=None):
        """Mark a lesson as completed."""
        lesson = self.get_object()
        lesson.status = LessonStatus.COMPLETED
        lesson.save(update_fields=["status"])
        return Response({"status": "lesson marked as completed"})

    @action(detail=True, methods=["get"])
    def homework_submissions(self, request, pk=None):
        """List homework submissions for this lesson."""
        lesson = self.get_object()
        from apps.homework.models import HomeworkSubmission
        from apps.homework.views import HomeworkSubmissionSerializer
        submissions = HomeworkSubmission.objects.filter(
            homework__lesson=lesson
        ).select_related("student")
        serializer = HomeworkSubmissionSerializer(submissions, many=True, context={"request": request})
        return Response(serializer.data)


class LessonMaterialViewSet(viewsets.ModelViewSet):
    queryset = LessonMaterial.objects.all()
    serializer_class = LessonMaterialSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsMentor() | IsAdmin())]
