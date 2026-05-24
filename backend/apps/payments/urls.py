from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r"payments", views.PaymentViewSet, basename="payment")
router.register(r"debts", views.DebtRecordViewSet, basename="debt")
router.register(r"plans", views.PaymentPlanViewSet, basename="payment-plan")

urlpatterns = [
    path("", include(router.urls)),
]
