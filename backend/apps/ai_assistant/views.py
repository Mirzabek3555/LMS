"""AI Assistant views."""
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import permissions, serializers
from drf_spectacular.utils import extend_schema
from .models import AISession, AIMessage
from .services import (
    chat_with_assistant,
    generate_lesson_plan,
    generate_exam_questions,
    analyze_student_performance,
)


class AISessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AISession
        fields = ["id", "session_type", "title", "total_tokens_used", "is_active", "created_at"]
        read_only_fields = ["id", "total_tokens_used", "created_at"]


class AIMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIMessage
        fields = ["id", "role", "content", "language_detected", "created_at"]


class AIChatView(APIView):
    """Send a message to the AI assistant."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"], summary="Chat with AI assistant")
    def post(self, request):
        session_id = request.data.get("session_id")
        message = request.data.get("message", "").strip()
        session_type = request.data.get("session_type", "general")

        if not message:
            return Response({"message": "Message is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Get or create session
        if session_id:
            session = AISession.objects.filter(id=session_id, user=request.user).first()
            if not session:
                return Response({"message": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = AISession.objects.create(
                user=request.user,
                session_type=session_type,
                title=message[:80],
            )

        # Build message history
        history = list(
            AIMessage.objects.filter(session=session).values("role", "content")
        )
        history.append({"role": "user", "content": message})

        # Get AI response
        try:
            ai_response = chat_with_assistant(history, system_role="assistant")
        except Exception as e:
            return Response(
                {"message": f"AI service error: {str(e)}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Save messages
        AIMessage.objects.create(session=session, role="user", content=message)
        AIMessage.objects.create(session=session, role="assistant", content=ai_response)

        return Response({
            "session_id": str(session.id),
            "response": ai_response,
        })


class AILessonPlanView(APIView):
    """Generate an AI lesson plan."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"], summary="Generate AI lesson plan")
    def post(self, request):
        topic = request.data.get("topic", "")
        level = request.data.get("level", "beginner")
        duration = request.data.get("duration_minutes", 90)
        language = request.data.get("language", request.user.language)

        if not topic:
            return Response({"message": "Topic is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            plan = generate_lesson_plan(topic, level, duration, language)
            return Response({"status": "success", "lesson_plan": plan})
        except Exception as e:
            return Response({"message": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AITestGeneratorView(APIView):
    """Generate exam questions using AI."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"], summary="Generate exam questions with AI")
    def post(self, request):
        topic = request.data.get("topic", "")
        count = min(int(request.data.get("count", 10)), 30)
        difficulty = request.data.get("difficulty", "medium")
        question_types = request.data.get("question_types", ["multiple_choice"])
        language = request.data.get("language", request.user.language)

        if not topic:
            return Response({"message": "Topic is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            questions = generate_exam_questions(topic, count, difficulty, question_types, language)
            return Response({"status": "success", "questions": questions, "count": len(questions)})
        except Exception as e:
            return Response({"message": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AIStudentAnalyzerView(APIView):
    """Generate AI performance analysis for a student."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"], summary="AI student performance analysis")
    def post(self, request):
        student_id = request.data.get("student_id")
        group_id = request.data.get("group_id")

        from apps.accounts.models import User
        from apps.attendance.models import Attendance
        from apps.homework.models import HomeworkSubmission
        from apps.exams.models import ExamSession
        from django.db.models import Avg

        try:
            student = User.objects.get(id=student_id, role="student")
        except User.DoesNotExist:
            return Response({"message": "Student not found."}, status=status.HTTP_404_NOT_FOUND)

        # Build performance data
        attendance_qs = Attendance.objects.filter(student=student)
        if group_id:
            attendance_qs = attendance_qs.filter(lesson__group_id=group_id)

        total = attendance_qs.count()
        present = attendance_qs.filter(status__in=["present", "late"]).count()
        hw_avg = HomeworkSubmission.objects.filter(student=student).aggregate(a=Avg("score"))["a"]
        exam_avg = ExamSession.objects.filter(student=student).aggregate(a=Avg("percentage"))["a"]

        student_data = {
            "name": student.full_name,
            "attendance_rate": round(present / total * 100, 1) if total else 0,
            "homework_avg_score": round(hw_avg, 1) if hw_avg else None,
            "exam_avg_score": round(exam_avg, 1) if exam_avg else None,
            "total_lessons": total,
        }

        try:
            analysis = analyze_student_performance(student_data)
            return Response({"status": "success", "analysis": analysis, "student": student_data})
        except Exception as e:
            return Response({"message": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AISessionListView(generics.ListAPIView):
    """List AI sessions for the current user."""
    serializer_class = AISessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AISession.objects.filter(user=self.request.user)


class AISessionDetailView(generics.RetrieveAPIView):
    """Get messages in an AI session."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        session = AISession.objects.filter(id=pk, user=request.user).first()
        if not session:
            return Response({"message": "Not found."}, status=404)
        messages = AIMessage.objects.filter(session=session)
        return Response({
            "session": AISessionSerializer(session).data,
            "messages": AIMessageSerializer(messages, many=True).data,
        })
