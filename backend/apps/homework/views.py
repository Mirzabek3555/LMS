"""
Homework views and serializers.
"""
from rest_framework import viewsets, permissions, status, serializers, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from django.utils import timezone

from core.permissions import IsMentor, IsAdmin, IsSuperAdmin, IsStudent
from core.pagination import StandardResultsPagination
from .models import Homework, HomeworkSubmission, HomeworkStatus


# ── Serializers ─────────────────────────────────────────────────────────────

class HomeworkSerializer(serializers.ModelSerializer):
    lesson_title = serializers.CharField(source="lesson.title", read_only=True)
    submission_count = serializers.SerializerMethodField()

    class Meta:
        model = Homework
        fields = [
            "id", "lesson", "lesson_title", "title", "description", "deadline",
            "max_score", "allow_late", "late_penalty_percent",
            "github_required", "file_required", "submission_count", "created_at"
        ]
        read_only_fields = ["id", "created_at"]

    def get_submission_count(self, obj):
        return obj.submissions.count()


class HomeworkSubmissionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    homework_title = serializers.CharField(source="homework.title", read_only=True)
    is_late = serializers.SerializerMethodField()

    class Meta:
        model = HomeworkSubmission
        fields = [
            "id", "homework", "homework_title", "student", "student_name",
            "submitted_at", "status", "file", "github_url", "notes",
            "score", "feedback", "is_late", "plagiarism_score",
            "ai_feedback", "reviewed_at", "reviewed_by", "created_at"
        ]
        read_only_fields = [
            "id", "student", "submitted_at", "status", "plagiarism_score",
            "ai_feedback", "reviewed_at", "reviewed_by", "created_at"
        ]

    def get_is_late(self, obj):
        if obj.submitted_at and obj.homework.deadline:
            return obj.submitted_at > obj.homework.deadline
        return False


class SubmitHomeworkSerializer(serializers.Serializer):
    homework = serializers.UUIDField()
    file = serializers.FileField(required=False)
    github_url = serializers.URLField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class GradeSubmissionSerializer(serializers.Serializer):
    score = serializers.FloatField(min_value=0)
    feedback = serializers.CharField()


# ── ViewSets ────────────────────────────────────────────────────────────────

class HomeworkViewSet(viewsets.ModelViewSet):
    queryset = Homework.objects.filter(is_deleted=False).select_related("lesson")
    serializer_class = HomeworkSerializer
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["lesson", "lesson__module__course"]
    ordering_fields = ["deadline", "created_at"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsMentor() | IsAdmin())]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["get"])
    def submissions(self, request, pk=None):
        """All submissions for this homework (mentor/admin only)."""
        homework = self.get_object()
        subs = HomeworkSubmission.objects.filter(homework=homework).select_related("student")
        serializer = HomeworkSubmissionSerializer(subs, many=True, context={"request": request})
        return Response(serializer.data)


class HomeworkSubmissionViewSet(viewsets.ModelViewSet):
    serializer_class = HomeworkSubmissionSerializer
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["homework", "status"]
    ordering_fields = ["submitted_at", "score"]

    def get_queryset(self):
        user = self.request.user
        if user.role in ["super_admin", "admin", "mentor", "assistant_mentor"]:
            return HomeworkSubmission.objects.all().select_related("student", "homework")
        return HomeworkSubmission.objects.filter(student=user).select_related("homework")

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        """Student submitting homework."""
        homework_id = self.request.data.get("homework")
        try:
            homework = Homework.objects.get(id=homework_id)
        except Homework.DoesNotExist:
            raise serializers.ValidationError("Homework not found.")

        # Check deadline
        now = timezone.now()
        is_late = homework.deadline and now > homework.deadline
        if is_late and not homework.allow_late:
            raise serializers.ValidationError("Submission deadline has passed.")

        status_val = HomeworkStatus.LATE if is_late else HomeworkStatus.SUBMITTED

        # Check for existing submission
        if HomeworkSubmission.objects.filter(homework=homework, student=self.request.user).exists():
            raise serializers.ValidationError("You have already submitted this homework.")

        serializer.save(
            student=self.request.user,
            homework=homework,
            status=status_val,
        )

        # Trigger AI feedback async
        from .tasks import generate_ai_feedback
        generate_ai_feedback.delay(str(serializer.instance.id))

    @action(detail=True, methods=["post"])
    def grade(self, request, pk=None):
        """Mentor grades a submission."""
        submission = self.get_object()
        serializer = GradeSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        max_score = submission.homework.max_score
        score = min(serializer.validated_data["score"], max_score)

        # Apply late penalty
        if submission.status == HomeworkStatus.LATE:
            penalty = submission.homework.late_penalty_percent / 100
            score = score * (1 - penalty)

        submission.score = score
        submission.feedback = serializer.validated_data["feedback"]
        submission.status = HomeworkStatus.GRADED
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.save()

        return Response(HomeworkSubmissionSerializer(submission, context={"request": request}).data)
