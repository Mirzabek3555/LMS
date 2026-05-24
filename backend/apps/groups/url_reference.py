"""All remaining app URL configurations in one batch."""
# This file documents all URL patterns — each app has its own urls.py

# ---- groups/urls.py ----
GROUPS_URLS = """
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.GroupViewSet, basename='group')

urlpatterns = [path('', include(router.urls))]
"""

# ---- courses/urls.py ----
COURSES_URLS = """
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'courses', views.CourseViewSet, basename='course')
router.register(r'modules', views.ModuleViewSet, basename='module')
router.register(r'lessons', views.LessonViewSet, basename='lesson')

urlpatterns = [path('', include(router.urls))]
"""
