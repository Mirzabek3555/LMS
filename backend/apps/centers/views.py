"""
Centers and Branches views + serializers.
"""
from rest_framework import viewsets, permissions, serializers
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend

from core.permissions import IsSuperAdmin, IsAdmin
from core.pagination import StandardResultsPagination
from .models import EducationalCenter, Branch


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "center", "name", "address", "phone", "manager", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class CenterListSerializer(serializers.ModelSerializer):
    branch_count = serializers.SerializerMethodField()

    class Meta:
        model = EducationalCenter
        fields = [
            "id", "name", "slug", "description", "logo", "website",
            "email", "phone", "address", "city", "country",
            "subscription_plan", "max_students", "max_mentors",
            "is_active", "branch_count", "created_at"
        ]
        read_only_fields = ["id", "slug", "created_at"]

    def get_branch_count(self, obj):
        return obj.branches.count()


class CenterDetailSerializer(CenterListSerializer):
    branches = BranchSerializer(many=True, read_only=True)

    class Meta(CenterListSerializer.Meta):
        fields = CenterListSerializer.Meta.fields + ["branches"]


class EducationalCenterViewSet(viewsets.ModelViewSet):
    queryset = EducationalCenter.objects.filter(is_deleted=False).prefetch_related("branches")
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ["is_active", "city", "subscription_plan"]
    search_fields = ["name", "city"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return CenterDetailSerializer
        return CenterListSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), IsSuperAdmin()]


class BranchViewSet(viewsets.ModelViewSet):
    queryset = Branch.objects.filter(is_deleted=False).select_related("center", "manager")
    serializer_class = BranchSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["center", "is_active"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsSuperAdmin() | IsAdmin())]
