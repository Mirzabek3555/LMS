from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r"centers", views.EducationalCenterViewSet, basename="center")
router.register(r"branches", views.BranchViewSet, basename="branch")

urlpatterns = [
    path("", include(router.urls)),
]
