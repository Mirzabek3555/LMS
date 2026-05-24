"""Groups app views."""
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import serializers
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from drf_spectacular.utils import extend_schema
from core.permissions import IsAdminOrMentor, IsAdmin
from .models import Group, GroupEnrollment, GroupSchedule


class GroupScheduleSerializer(serializers.ModelSerializer):
    day_name = serializers.CharField(source="get_day_of_week_display", read_only=True)
    class Meta:
        model = GroupSchedule
        fields = ["id", "day_of_week", "day_name", "start_time", "end_time", "room"]


class GroupSerializer(serializers.ModelSerializer):
    mentor_name = serializers.CharField(source="mentor.full_name", read_only=True)
    course_name = serializers.CharField(source="course.name", read_only=True)
    schedules = GroupScheduleSerializer(many=True, read_only=True)
    class Meta:
        model = Group
        fields = [
            "id", "name", "description", "course", "course_name",
            "mentor", "mentor_name", "group_type", "status",
            "start_date", "end_date", "monthly_price",
            "max_students", "current_student_count",
            "meeting_url", "meeting_platform", "schedules", "created_at",
        ]
        read_only_fields = ["id", "current_student_count", "created_at"]


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    student_email = serializers.CharField(source="student.email", read_only=True)
    class Meta:
        model = GroupEnrollment
        fields = [
            "id", "student", "student_name", "student_email",
            "is_active", "is_trial", "discount_percent",
            "monthly_price", "enrolled_at",
        ]
        read_only_fields = ["id", "enrolled_at", "monthly_price"]


class GroupViewSet(viewsets.ModelViewSet):
    serializer_class = GroupSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "group_type", "mentor", "course"]
    search_fields = ["name", "course__name", "mentor__first_name", "mentor__last_name"]
    ordering_fields = ["created_at", "start_date", "name"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [IsAdminOrMentor()]

    def get_queryset(self):
        return Group.objects.filter(
            center=self.request.user.center,
            is_deleted=False
        ).select_related("mentor", "course", "branch").prefetch_related("schedules")

    def perform_create(self, serializer):
        serializer.save(center=self.request.user.center, created_by=self.request.user)

    @extend_schema(tags=["Groups"], summary="Enroll a student in this group")
    @action(detail=True, methods=["post"], permission_classes=[IsAdminOrMentor])
    def enroll(self, request, pk=None):
        group = self.get_object()
        student_id = request.data.get("student_id")
        discount = request.data.get("discount_percent", 0)
        if not student_id:
            return Response({"message": "student_id required."}, status=400)
        if group.current_student_count >= group.max_students:
            return Response({"message": "Group is full."}, status=400)
        enrollment, created = GroupEnrollment.objects.get_or_create(
            group=group, student_id=student_id,
            defaults={"discount_percent": discount, "created_by": request.user}
        )
        if not created:
            enrollment.is_active = True
            enrollment.save(update_fields=["is_active"])
        return Response(EnrollmentSerializer(enrollment).data, status=201)

    @extend_schema(tags=["Groups"], summary="Archive this group")
    @action(detail=True, methods=["post"], permission_classes=[IsAdmin])
    def archive(self, request, pk=None):
        group = self.get_object()
        group.status = "archived"
        group.save(update_fields=["status"])
        return Response({"message": f"Group '{group.name}' archived."})

    @extend_schema(tags=["Groups"], summary="List students in this group")
    @action(detail=True, methods=["get"])
    def students(self, request, pk=None):
        group = self.get_object()
        enrollments = group.enrollments.filter(is_active=True).select_related("student")
        return Response(EnrollmentSerializer(enrollments, many=True).data)

    @extend_schema(tags=["Groups"], summary="Group statistics")
    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        group = self.get_object()
        from apps.attendance.models import Attendance
        from django.db.models import Avg, Count
        stats = {
            "student_count": group.current_student_count,
            "total_lessons": group.lessons.count(),
            "completed_lessons": group.lessons.filter(status="completed").count(),
            "avg_attendance_rate": group.lessons.filter(
                attendances__status__in=["present", "late"]
            ).aggregate(r=Avg("attendances__minutes_late"))["r"],
        }
        return Response(stats)
