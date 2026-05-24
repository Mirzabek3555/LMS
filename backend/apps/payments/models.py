"""Payment system models."""
from django.db import models
from core.models import BaseModel


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    OVERDUE = "overdue", "Overdue"
    CANCELLED = "cancelled", "Cancelled"
    REFUNDED = "refunded", "Refunded"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    CARD = "card", "Card"
    PAYME = "payme", "Payme"
    CLICK = "click", "Click"
    TRANSFER = "transfer", "Bank Transfer"


class Payment(BaseModel):
    """Monthly payment record for a student's enrollment."""

    enrollment = models.ForeignKey(
        "groups.GroupEnrollment", on_delete=models.CASCADE, related_name="payments"
    )
    student = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="payments"
    )
    center = models.ForeignKey(
        "centers.EducationalCenter", on_delete=models.CASCADE, related_name="payments"
    )

    # Amount
    amount_due = models.DecimalField(max_digits=14, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    penalty_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    # Period
    period_year = models.PositiveSmallIntegerField()
    period_month = models.PositiveSmallIntegerField()
    due_date = models.DateField()

    # Status
    status = models.CharField(max_length=15, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    # Transaction references
    transaction_id = models.CharField(max_length=200, blank=True)
    receipt_url = models.URLField(blank=True)

    # Who collected
    collected_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collected_payments",
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "payments_payment"
        unique_together = ["enrollment", "period_year", "period_month"]
        ordering = ["-period_year", "-period_month"]
        indexes = [
            models.Index(fields=["student", "status"]),
            models.Index(fields=["center", "status", "due_date"]),
        ]

    def __str__(self):
        return f"{self.student.full_name} — {self.period_year}/{self.period_month} — {self.status}"

    @property
    def balance_due(self):
        return self.amount_due - self.amount_paid + self.penalty_amount - self.discount_amount

    @property
    def is_fully_paid(self):
        return self.balance_due <= 0

    def mark_paid(self, method, collected_by=None, transaction_id=""):
        from django.utils import timezone
        self.status = PaymentStatus.PAID
        self.paid_at = timezone.now()
        self.payment_method = method
        self.amount_paid = self.amount_due
        if collected_by:
            self.collected_by = collected_by
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()


class Debt(BaseModel):
    """Tracks accumulated student debt."""

    student = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="debt")
    center = models.ForeignKey("centers.EducationalCenter", on_delete=models.CASCADE, related_name="debts")
    total_debt = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_debt"

    def recalculate(self):
        from django.db.models import Sum
        result = Payment.objects.filter(
            student=self.student,
            status__in=[PaymentStatus.PENDING, PaymentStatus.OVERDUE]
        ).aggregate(total=Sum("amount_due"))
        self.total_debt = result["total"] or 0
        self.save(update_fields=["total_debt"])
