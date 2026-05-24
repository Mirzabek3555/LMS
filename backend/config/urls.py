"""EduPlatform URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

admin.site.site_header = "EduPlatform Administration"
admin.site.site_title = "EduPlatform"
admin.site.index_title = "Welcome to EduPlatform Admin"

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),

    # API v1
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/centers/", include("apps.centers.urls")),
    path("api/v1/groups/", include("apps.groups.urls")),
    path("api/v1/courses/", include("apps.courses.urls")),
    path("api/v1/attendance/", include("apps.attendance.urls")),
    path("api/v1/homework/", include("apps.homework.urls")),
    path("api/v1/exams/", include("apps.exams.urls")),
    path("api/v1/chat/", include("apps.chat.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/payments/", include("apps.payments.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/ai/", include("apps.ai_assistant.urls")),
    path("api/v1/files/", include("apps.files.urls")),
    path("api/v1/gamification/", include("apps.gamification.urls")),

    # API Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

    import debug_toolbar
    urlpatterns = [path("__debug__/", include(debug_toolbar.urls))] + urlpatterns
