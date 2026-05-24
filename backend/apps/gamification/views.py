"""
Gamification views: Leaderboard, badges, and XP.
"""
from rest_framework import viewsets, permissions, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum
from .models import Badge, StudentBadge, XPLog

class BadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Badge
        fields = ["id", "name", "description", "icon_url", "category", "xp_reward", "created_at"]

class StudentBadgeSerializer(serializers.ModelSerializer):
    badge = BadgeSerializer(read_only=True)
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)

    class Meta:
        model = StudentBadge
        fields = ["id", "student", "student_name", "badge", "awarded_at"]

class XPLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = XPLog
        fields = ["id", "student", "points", "source", "description", "created_at"]

class GamificationViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["get"])
    def leaderboard(self, request):
        """Get the global or group leaderboard based on XP."""
        group_id = request.query_params.get("group_id")
        from apps.accounts.models import User
        qs = User.objects.filter(role="student", is_active=True)
        if group_id:
            qs = qs.filter(enrollments__group_id=group_id, enrollments__is_active=True)
        
        # Annotate total XP
        qs = qs.annotate(total_xp=Sum("xplog__points")).order_by("-total_xp")[:50]
        
        data = []
        for i, user in enumerate(qs):
            data.append({
                "rank": i + 1,
                "student_id": user.id,
                "name": user.get_full_name(),
                "avatar": user.profile.avatar.url if hasattr(user, 'profile') and user.profile.avatar else None,
                "total_xp": user.total_xp or 0
            })
        return Response(data)

    @action(detail=False, methods=["get"])
    def my_status(self, request):
        """Get current user's XP and badges."""
        if request.user.role != "student":
            return Response({"detail": "Only applicable for students."})
        
        xp_total = XPLog.objects.filter(student=request.user).aggregate(total=Sum("points"))["total"] or 0
        badges = StudentBadge.objects.filter(student=request.user).select_related("badge")
        badge_data = StudentBadgeSerializer(badges, many=True).data

        return Response({
            "total_xp": xp_total,
            "badges": badge_data
        })
