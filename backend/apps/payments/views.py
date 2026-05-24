"""
Payments — views, serializers, and URL routing.
"""
from rest_framework import viewsets, permissions, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from django.utils import timezone

from core.permissions import IsAdmin, IsSuperAdmin
from core.pagination import StandardResultsPagination
from .models import (
    PaymentPlan, Payment, PaymentStatus, PaymentMethod, Discount, DebtRecord
)


# ── Serializers ─────────────────────────────────────────────────────────────

class PaymentPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentPlan
        fields = ["id", "group", "monthly_fee", "currency", "billing_day",
                  "discount", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class DiscountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Discount
        fields = ["id", "center", "name", "discount_type", "value",
                  "valid_from", "valid_until", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class PaymentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True)
    processed_by_name = serializers.CharField(source="processed_by.get_full_name", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id", "student", "student_name", "group", "group_name",
            "amount", "currency", "payment_method", "status",
            "billing_month", "billing_year", "transaction_id",
            "paid_at", "notes", "processed_by", "processed_by_name",
            "payme_transaction_id", "click_transaction_id", "created_at"
        ]
        read_only_fields = ["id", "processed_by", "paid_at", "created_at"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be positive.")
        return value


class RecordPaymentSerializer(serializers.Serializer):
    student = serializers.UUIDField()
    group = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    payment_method = serializers.ChoiceField(choices=PaymentMethod.choices)
    billing_month = serializers.IntegerField(min_value=1, max_value=12)
    billing_year = serializers.IntegerField(min_value=2020, max_value=2100)
    notes = serializers.CharField(required=False, allow_blank=True)


class DebtRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)

    class Meta:
        model = DebtRecord
        fields = ["id", "student", "student_name", "group", "amount",
                  "month", "year", "is_paid", "created_at"]
        read_only_fields = ["id", "created_at"]


# ── ViewSets ────────────────────────────────────────────────────────────────

class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["student", "group", "status", "payment_method", "billing_month", "billing_year"]
    ordering_fields = ["paid_at", "amount", "created_at"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.role in ["super_admin", "admin"]:
            return Payment.objects.all().select_related("student", "group", "processed_by")
        if user.role == "student":
            return Payment.objects.filter(student=user)
        return Payment.objects.none()

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    @action(detail=False, methods=["post"], url_path="record")
    def record_payment(self, request):
        """Admin records a manual payment."""
        if request.user.role not in ["super_admin", "admin"]:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        serializer = RecordPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        from apps.accounts.models import User
        from apps.groups.models import Group
        try:
            student = User.objects.get(id=data["student"])
            group = Group.objects.get(id=data["group"])
        except (User.DoesNotExist, Group.DoesNotExist):
            return Response({"detail": "Student or group not found."}, status=404)

        payment = Payment.objects.create(
            student=student,
            group=group,
            amount=data["amount"],
            payment_method=data["payment_method"],
            billing_month=data["billing_month"],
            billing_year=data["billing_year"],
            status=PaymentStatus.PAID,
            paid_at=timezone.now(),
            processed_by=request.user,
            notes=data.get("notes", ""),
        )
        return Response(PaymentSerializer(payment, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """Monthly payment summary for admin."""
        from django.db.models import Sum, Count
        from django.db.models.functions import TruncMonth
        qs = Payment.objects.filter(status=PaymentStatus.PAID)
        if request.user.role not in ["super_admin", "admin"]:
            return Response({"detail": "Forbidden."}, status=403)
        monthly = (
            qs.annotate(month=TruncMonth("paid_at"))
            .values("month")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-month")[:12]
        )
        return Response(list(monthly))


class DebtRecordViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DebtRecordSerializer
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["student", "group", "is_paid", "month", "year"]

    def get_queryset(self):
        user = self.request.user
        if user.role in ["super_admin", "admin"]:
            return DebtRecord.objects.all().select_related("student", "group")
        return DebtRecord.objects.filter(student=user)

    def get_permissions(self):
        return [permissions.IsAuthenticated()]


class PaymentPlanViewSet(viewsets.ModelViewSet):
    queryset = PaymentPlan.objects.all().select_related("group", "discount")
    serializer_class = PaymentPlanSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["group", "is_active"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), (IsAdmin() | IsSuperAdmin())]
