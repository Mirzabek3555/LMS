"""Attendance views."""
import uuid
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers
from drf_spectacular.utils import extend_schema
from core.permissions import IsAdminOrMentor
from .models import Attendance, QRAttendanceCode, AttendanceSession


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    class Meta:
        model = Attendance
        fields = [
            "id", "lesson", "student", "student_name",
            "status", "check_in_time", "check_in_method",
            "minutes_late", "notes", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class MarkAttendanceView(APIView):
    """Bulk mark attendance for a lesson."""
    permission_classes = [IsAdminOrMentor]

    @extend_schema(tags=["Attendance"], summary="Bulk mark attendance for a lesson")
    def post(self, request, lesson_id):
        records = request.data.get("records", [])
        if not records:
            return Response({"message": "No records provided."}, status=400)

        created, updated = 0, 0
        for rec in records:
            obj, was_created = Attendance.objects.update_or_create(
                lesson_id=lesson_id,
                student_id=rec["student_id"],
                defaults={
                    "status": rec.get("status", "present"),
                    "minutes_late": rec.get("minutes_late", 0),
                    "notes": rec.get("notes", ""),
                    "marked_by": request.user,
                    "check_in_method": "manual",
                    "check_in_time": timezone.now(),
                }
            )
            if was_created:
                created += 1
            else:
                updated += 1

        # Update session stats
        try:
            session = AttendanceSession.objects.get(lesson_id=lesson_id)
            session.calculate_stats()
        except AttendanceSession.DoesNotExist:
            pass

        return Response({"created": created, "updated": updated})


class GenerateQRView(APIView):
    """Generate a QR attendance code for a lesson."""
    permission_classes = [IsAdminOrMentor]

    @extend_schema(tags=["Attendance"], summary="Generate QR code for lesson attendance")
    def post(self, request, lesson_id):
        expires_minutes = int(request.data.get("expires_minutes", 15))
        expires_at = timezone.now() + timezone.timedelta(minutes=expires_minutes)

        qr, _ = QRAttendanceCode.objects.update_or_create(
            lesson_id=lesson_id,
            defaults={"expires_at": expires_at, "is_active": True, "code": uuid.uuid4()}
        )
        return Response({
            "qr_token": str(qr.code),
            "lesson_id": lesson_id,
            "expires_at": qr.expires_at.isoformat(),
        })


class ScanQRView(APIView):
    """Student scans QR code to mark their attendance."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Attendance"], summary="Scan QR code to mark own attendance")
    def post(self, request):
        token = request.data.get("token")
        if not token:
            return Response({"message": "Token required."}, status=400)

        try:
            qr = QRAttendanceCode.objects.get(code=token, is_active=True)
        except QRAttendanceCode.DoesNotExist:
            return Response({"message": "Invalid QR code."}, status=400)

        if qr.is_expired:
            return Response({"message": "QR code has expired."}, status=400)

        # Check student is enrolled
        lesson = qr.lesson
        enrolled = lesson.group.enrollments.filter(
            student=request.user, is_active=True
        ).exists()
        if not enrolled:
            return Response({"message": "Not enrolled in this group."}, status=403)

        now = timezone.now()
        scheduled = timezone.make_aware(
            timezone.datetime.combine(lesson.scheduled_date, lesson.scheduled_time)
        )
        minutes_late = max(0, int((now - scheduled).total_seconds() / 60))
        att_status = "late" if minutes_late > 10 else "present"

        attendance, created = Attendance.objects.update_or_create(
            lesson=lesson,
            student=request.user,
            defaults={
                "status": att_status,
                "check_in_time": now,
                "check_in_method": "qr",
                "minutes_late": minutes_late,
            }
        )
        qr.scan_count += 1
        qr.save(update_fields=["scan_count"])

        return Response({
            "status": att_status,
            "lesson": lesson.title,
            "minutes_late": minutes_late,
            "message": "Attendance marked successfully.",
        })


class AttendanceListView(generics.ListAPIView):
    """List attendance records for a lesson."""
    serializer_class = AttendanceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        lesson_id = self.kwargs.get("lesson_id")
        return Attendance.objects.filter(
            lesson_id=lesson_id
        ).select_related("student")


class StudentAttendanceSummaryView(APIView):
    """Get attendance summary for a student in a group."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, student_id):
        group_id = request.query_params.get("group_id")
        qs = Attendance.objects.filter(student_id=student_id)
        if group_id:
            qs = qs.filter(lesson__group_id=group_id)

        total = qs.count()
        present = qs.filter(status__in=["present", "late"]).count()
        absent = qs.filter(status="absent").count()
        late = qs.filter(status="late").count()
        excused = qs.filter(status="excused").count()

        return Response({
            "total_lessons": total,
            "present": present,
            "absent": absent,
            "late": late,
            "excused": excused,
            "attendance_rate": round(present / total * 100, 1) if total else 0,
        })
