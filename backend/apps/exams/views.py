"""
Exams, Questions, Answers, and Results — views and serializers.
"""
from django.utils import timezone
from rest_framework import viewsets, permissions, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from drf_spectacular.utils import extend_schema

from core.permissions import IsMentor, IsAdmin, IsSuperAdmin, IsStudent
from core.pagination import StandardResultsPagination
from .models import Exam, Question, Answer, ExamAttempt, StudentAnswer, Certificate


# ── Serializers ─────────────────────────────────────────────────────────────

class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = ["id", "text", "is_correct", "order"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Hide correct answers from students during an active exam
        request = self.context.get("request")
        if request and hasattr(request, "hide_answers") and request.hide_answers:
            data.pop("is_correct", None)
        return data


class QuestionSerializer(serializers.ModelSerializer):
    answers = AnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = [
            "id", "exam", "text", "question_type", "points", "order",
            "time_limit_seconds", "code_language", "answers", "created_at"
        ]
        read_only_fields = ["id", "created_at"]


class ExamListSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = Exam
        fields = [
            "id", "title", "description", "exam_type", "group", "group_name",
            "start_time", "end_time", "duration_minutes", "passing_score",
            "total_points", "is_active", "is_published", "question_count", "created_at"
        ]
        read_only_fields = ["id", "created_at", "total_points"]

    def get_question_count(self, obj):
        return obj.questions.count()


class ExamDetailSerializer(ExamListSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta(ExamListSerializer.Meta):
        fields = ExamListSerializer.Meta.fields + ["questions", "instructions", "allow_review"]


class StudentAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentAnswer
        fields = ["question", "selected_answer", "text_answer", "code_answer", "is_correct", "points_earned"]


class ExamAttemptSerializer(serializers.ModelSerializer):
    answers = StudentAnswerSerializer(many=True, read_only=True)
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    exam_title = serializers.CharField(source="exam.title", read_only=True)

    class Meta:
        model = ExamAttempt
        fields = [
            "id", "exam", "exam_title", "student", "student_name",
            "started_at", "submitted_at", "score", "percentage",
            "passed", "time_spent_minutes", "answers", "created_at"
        ]
        read_only_fields = ["id", "started_at", "score", "percentage", "passed", "created_at"]


class CertificateSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    exam_title = serializers.CharField(source="attempt.exam.title", read_only=True)

    class Meta:
        model = Certificate
        fields = ["id", "student", "student_name", "attempt", "exam_title",
                  "certificate_number", "issued_at", "certificate_file"]
        read_only_fields = ["id", "certificate_number", "issued_at"]


# ── ViewSets ────────────────────────────────────────────────────────────────

class ExamViewSet(viewsets.ModelViewSet):
    queryset = Exam.objects.filter(is_deleted=False).select_related("group").prefetch_related("questions")
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["group", "exam_type", "is_active", "is_published"]
    search_fields = ["title"]
    ordering_fields = ["start_time", "created_at"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ExamDetailSerializer
        return ExamListSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsMentor() | IsAdmin() | IsSuperAdmin())]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        exam = self.get_object()
        exam.is_published = True
        exam.save(update_fields=["is_published"])
        return Response({"status": "exam published"})

    @action(detail=True, methods=["get"])
    def results(self, request, pk=None):
        """All attempt results for this exam."""
        exam = self.get_object()
        attempts = ExamAttempt.objects.filter(exam=exam).select_related("student").order_by("-score")
        serializer = ExamAttemptSerializer(attempts, many=True, context={"request": request})
        return Response(serializer.data)

    @action(detail=True, methods=["get"])
    def my_attempt(self, request, pk=None):
        """Get the current student's attempt for this exam."""
        exam = self.get_object()
        try:
            attempt = ExamAttempt.objects.get(exam=exam, student=request.user)
            serializer = ExamAttemptSerializer(attempt, context={"request": request})
            return Response(serializer.data)
        except ExamAttempt.DoesNotExist:
            return Response({"detail": "No attempt found."}, status=status.HTTP_404_NOT_FOUND)


class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all().prefetch_related("answers")
    serializer_class = QuestionSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["exam", "question_type"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsMentor() | IsAdmin())]


class ExamAttemptViewSet(viewsets.ModelViewSet):
    serializer_class = ExamAttemptSerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.role in ["super_admin", "admin", "mentor"]:
            return ExamAttempt.objects.all().select_related("student", "exam")
        return ExamAttempt.objects.filter(student=user).select_related("exam")

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        """Start an exam attempt."""
        exam = serializer.validated_data["exam"]
        # Check if exam is active and published
        now = timezone.now()
        if not exam.is_published or not exam.is_active:
            raise serializers.ValidationError("Exam is not available.")
        if exam.start_time and exam.start_time > now:
            raise serializers.ValidationError("Exam has not started yet.")
        if exam.end_time and exam.end_time < now:
            raise serializers.ValidationError("Exam has already ended.")
        # Prevent duplicate attempts
        if ExamAttempt.objects.filter(exam=exam, student=self.request.user).exists():
            raise serializers.ValidationError("You have already attempted this exam.")
        serializer.save(student=self.request.user)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Submit answers and auto-grade the exam."""
        attempt = self.get_object()
        if attempt.submitted_at:
            return Response({"detail": "Already submitted."}, status=status.HTTP_400_BAD_REQUEST)

        answers_data = request.data.get("answers", [])
        total_score = 0
        max_score = 0

        for ans_data in answers_data:
            question_id = ans_data.get("question")
            try:
                question = Question.objects.get(id=question_id, exam=attempt.exam)
            except Question.DoesNotExist:
                continue

            max_score += question.points
            is_correct = False
            points_earned = 0

            if question.question_type == "multiple_choice":
                answer_id = ans_data.get("selected_answer")
                try:
                    answer = Answer.objects.get(id=answer_id, question=question)
                    is_correct = answer.is_correct
                    points_earned = question.points if is_correct else 0
                except Answer.DoesNotExist:
                    pass

            StudentAnswer.objects.create(
                attempt=attempt,
                question=question,
                selected_answer_id=ans_data.get("selected_answer"),
                text_answer=ans_data.get("text_answer", ""),
                code_answer=ans_data.get("code_answer", ""),
                is_correct=is_correct,
                points_earned=points_earned,
            )
            total_score += points_earned

        # Calculate and save final score
        now = timezone.now()
        percentage = (total_score / max_score * 100) if max_score > 0 else 0
        attempt.score = total_score
        attempt.percentage = percentage
        attempt.passed = percentage >= attempt.exam.passing_score
        attempt.submitted_at = now
        if attempt.started_at:
            attempt.time_spent_minutes = int((now - attempt.started_at).total_seconds() / 60)
        attempt.save()

        return Response({
            "score": total_score,
            "max_score": max_score,
            "percentage": round(percentage, 2),
            "passed": attempt.passed,
        })


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CertificateSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role in ["super_admin", "admin"]:
            return Certificate.objects.all().select_related("student", "attempt__exam")
        return Certificate.objects.filter(student=user)

    def get_permissions(self):
        return [permissions.IsAuthenticated()]
