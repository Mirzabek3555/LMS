"""
Analytics views — student progress, mentor performance, financial data.
"""
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Avg, Count, Sum, Q
from django.db.models.functions import TruncWeek, TruncMonth
from django.utils import timezone
from datetime import timedelta

from core.permissions import IsAdmin, IsSuperAdmin, IsMentor


class DashboardStatsView(APIView):
    """Unified stats endpoint — returns context-appropriate data per role."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role in ["super_admin", "admin"]:
            return Response(self._admin_stats())
        elif user.role in ["mentor", "assistant_mentor"]:
            return Response(self._mentor_stats(user))
        else:
            return Response(self._student_stats(user))

    def _admin_stats(self):
        from apps.accounts.models import User
        from apps.groups.models import Group, GroupEnrollment
        from apps.payments.models import Payment, PaymentStatus

        now = timezone.now()
        this_month_start = now.replace(day=1, hour=0, minute=0, second=0)

        total_students = User.objects.filter(role="student", is_active=True).count()
        total_mentors = User.objects.filter(role="mentor", is_active=True).count()
        active_groups = Group.objects.filter(status="active").count()
        revenue_this_month = Payment.objects.filter(
            status=PaymentStatus.PAID,
            paid_at__gte=this_month_start
        ).aggregate(total=Sum("amount"))["total"] or 0

        # Monthly revenue trend (last 6 months)
        revenue_trend = list(
            Payment.objects.filter(status=PaymentStatus.PAID)
            .annotate(month=TruncMonth("paid_at"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("-month")[:6]
        )

        return {
            "total_students": total_students,
            "total_mentors": total_mentors,
            "active_groups": active_groups,
            "revenue_this_month": float(revenue_this_month),
            "revenue_trend": revenue_trend,
        }

    def _mentor_stats(self, user):
        from apps.groups.models import Group, GroupEnrollment
        from apps.attendance.models import Attendance, AttendanceStatus

        groups = Group.objects.filter(mentor=user, status="active")
        total_students = GroupEnrollment.objects.filter(group__in=groups, is_active=True).count()

        # Attendance rate for this week
        week_start = timezone.now() - timedelta(days=7)
        attendance_qs = Attendance.objects.filter(
            lesson__module__course__groups__in=groups,
            created_at__gte=week_start
        )
        total = attendance_qs.count()
        present = attendance_qs.filter(status=AttendanceStatus.PRESENT).count()
        attendance_rate = (present / total * 100) if total > 0 else 0

        return {
            "groups_count": groups.count(),
            "total_students": total_students,
            "attendance_rate_week": round(attendance_rate, 1),
        }

    def _student_stats(self, user):
        from apps.attendance.models import Attendance, AttendanceStatus
        from apps.homework.models import HomeworkSubmission, HomeworkStatus
        from apps.exams.models import ExamAttempt

        total_attendance = Attendance.objects.filter(student=user).count()
        present_count = Attendance.objects.filter(student=user, status=AttendanceStatus.PRESENT).count()
        attendance_rate = (present_count / total_attendance * 100) if total_attendance > 0 else 0

        homework_submitted = HomeworkSubmission.objects.filter(student=user).count()
        avg_hw_score = HomeworkSubmission.objects.filter(
            student=user, status=HomeworkStatus.GRADED
        ).aggregate(avg=Avg("score"))["avg"] or 0

        avg_exam_score = ExamAttempt.objects.filter(
            student=user, submitted_at__isnull=False
        ).aggregate(avg=Avg("percentage"))["avg"] or 0

        return {
            "attendance_rate": round(attendance_rate, 1),
            "homework_submitted": homework_submitted,
            "avg_homework_score": round(avg_hw_score, 1),
            "avg_exam_score": round(avg_exam_score, 1),
            "present_days": present_count,
            "total_days": total_attendance,
        }


class StudentProgressView(APIView):
    """Detailed analytics for a specific student."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, student_id=None):
        from apps.accounts.models import User
        from apps.attendance.models import Attendance, AttendanceStatus
        from apps.homework.models import HomeworkSubmission
        from apps.exams.models import ExamAttempt
        from apps.gamification.models import XPLog

        target_id = student_id or request.user.id
        # Permission check
        if str(request.user.id) != str(target_id):
            if request.user.role not in ["super_admin", "admin", "mentor", "assistant_mentor"]:
                return Response({"detail": "Forbidden."}, status=403)

        try:
            student = User.objects.get(id=target_id, role="student")
        except User.DoesNotExist:
            return Response({"detail": "Student not found."}, status=404)

        # Weekly attendance trend (last 8 weeks)
        attendance_trend = list(
            Attendance.objects.filter(student=student)
            .annotate(week=TruncWeek("created_at"))
            .values("week")
            .annotate(
                total=Count("id"),
                present=Count("id", filter=Q(status=AttendanceStatus.PRESENT))
            )
            .order_by("-week")[:8]
        )

        # Homework scores trend
        hw_trend = list(
            HomeworkSubmission.objects.filter(student=student, score__isnull=False)
            .values("homework__lesson__title")
            .annotate(score=Avg("score"))
            .order_by("-created_at")[:10]
        )

        # Exam results
        exam_results = list(
            ExamAttempt.objects.filter(student=student, submitted_at__isnull=False)
            .values("exam__title", "score", "percentage", "passed", "submitted_at")
            .order_by("-submitted_at")[:10]
        )

        # XP history
        xp_total = XPLog.objects.filter(student=student).aggregate(total=Sum("points"))["total"] or 0

        return Response({
            "student": {
                "id": str(student.id),
                "name": student.get_full_name(),
                "email": student.email,
            },
            "attendance_trend": attendance_trend,
            "homework_trend": hw_trend,
            "exam_results": exam_results,
            "total_xp": xp_total,
        })


class AttendanceAnalyticsView(APIView):
    """Group-level attendance analytics."""
    permission_classes = [permissions.IsAuthenticated, IsMentor | IsAdmin | IsSuperAdmin]

    def get(self, request):
        from apps.attendance.models import Attendance, AttendanceStatus
        from apps.groups.models import Group
        import datetime

        group_id = request.query_params.get("group")
        month = request.query_params.get("month", timezone.now().month)
        year = request.query_params.get("year", timezone.now().year)

        qs = Attendance.objects.filter(
            created_at__month=month,
            created_at__year=year,
        )
        if group_id:
            qs = qs.filter(lesson__module__course__groups__id=group_id)

        stats = qs.aggregate(
            total=Count("id"),
            present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
            absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
            late=Count("id", filter=Q(status=AttendanceStatus.LATE)),
        )
        rate = (stats["present"] / stats["total"] * 100) if stats["total"] else 0
        return Response({**stats, "attendance_rate": round(rate, 1), "month": month, "year": year})
