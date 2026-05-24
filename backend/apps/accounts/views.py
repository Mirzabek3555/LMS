"""Accounts views — Auth, Profile, OTP, Password management."""
import logging

from django.contrib.auth import get_user_model
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from core.permissions import IsAdmin, IsAdminOrMentor
from .models import ActivityLog, OTPVerification
from .serializers import (
    ActivityLogSerializer,
    CustomTokenObtainPairSerializer,
    OTPVerifySerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UserDetailSerializer,
    UserListSerializer,
    UserRegistrationSerializer,
)
from .tasks import send_otp_email, send_welcome_email

User = get_user_model()
logger = logging.getLogger(__name__)


class LoginView(TokenObtainPairView):
    """JWT login — returns access + refresh tokens with user info."""
    serializer_class = CustomTokenObtainPairSerializer

    @extend_schema(tags=["Auth"], summary="Login with email and password")
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            # Log activity
            user = User.objects.filter(email=request.data.get("email")).first()
            if user:
                ActivityLog.objects.create(
                    user=user,
                    action="login",
                    description="User logged in",
                    ip_address=_get_client_ip(request),
                    user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
                )
        return response


class LogoutView(APIView):
    """Blacklist the refresh token on logout."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Logout and blacklist refresh token")
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"message": "Refresh token required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass
        ActivityLog.objects.create(
            user=request.user,
            action="logout",
            description="User logged out",
            ip_address=_get_client_ip(request),
        )
        return Response({"message": "Successfully logged out."}, status=status.HTTP_200_OK)


class RegisterView(generics.CreateAPIView):
    """Register a new user."""
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Register new user")
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Send OTP
        otp = OTPVerification.generate(user, "email_verify")
        send_otp_email.delay(user.id, otp.code, "email_verify")
        send_welcome_email.delay(user.id)

        return Response(
            {
                "status": "success",
                "message": "Registration successful. Please verify your email.",
                "user_id": str(user.id),
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyOTPView(APIView):
    """Verify OTP for email/phone verification."""
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Verify OTP code")
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.filter(email=data["email"]).first()
        if not user:
            return Response({"message": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        otp = OTPVerification.objects.filter(
            user=user,
            otp_type=data["otp_type"],
            is_used=False,
            expires_at__gt=timezone.now(),
        ).order_by("-created_at").first()

        if not otp:
            return Response({"message": "No valid OTP found."}, status=status.HTTP_400_BAD_REQUEST)

        valid, message = otp.is_valid(data["code"])
        if not valid:
            return Response({"message": message}, status=status.HTTP_400_BAD_REQUEST)

        if data["otp_type"] == "email_verify":
            user.is_verified = True
            user.save(update_fields=["is_verified"])

        return Response({"status": "success", "message": "OTP verified successfully."})


class ResendOTPView(APIView):
    """Resend OTP to user's email."""
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Resend OTP")
    def post(self, request):
        email = request.data.get("email")
        otp_type = request.data.get("otp_type", "email_verify")
        user = User.objects.filter(email=email).first()
        if not user:
            return Response({"message": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        otp = OTPVerification.generate(user, otp_type)
        send_otp_email.delay(user.id, otp.code, otp_type)
        return Response({"message": "OTP sent."})


class PasswordResetRequestView(APIView):
    """Request a password reset OTP."""
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Request password reset OTP")
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"]).first()
        if user:
            otp = OTPVerification.generate(user, "password_reset")
            send_otp_email.delay(user.id, otp.code, "password_reset")
        # Always return success to prevent email enumeration
        return Response({"message": "If this email is registered, an OTP has been sent."})


class PasswordResetConfirmView(APIView):
    """Confirm password reset using OTP."""
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Confirm password reset")
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.filter(email=data["email"]).first()
        if not user:
            return Response({"message": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        otp = OTPVerification.objects.filter(
            user=user, otp_type="password_reset", is_used=False,
            expires_at__gt=timezone.now()
        ).order_by("-created_at").first()

        if not otp:
            return Response({"message": "No valid OTP found."}, status=status.HTTP_400_BAD_REQUEST)

        valid, message = otp.is_valid(data["code"])
        if not valid:
            return Response({"message": message}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(data["new_password"])
        user.save(update_fields=["password"])
        return Response({"message": "Password reset successfully."})


class PasswordChangeView(APIView):
    """Change password for authenticated user."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Change password")
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response({"message": "Password changed successfully."})


class ProfileView(generics.RetrieveUpdateAPIView):
    """Get and update the current user's profile."""
    serializer_class = UserDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Get current user profile")
    def get_object(self):
        return self.request.user


class UserViewSet(ModelViewSet):
    """CRUD operations on Users — Admin only."""
    serializer_class = UserListSerializer
    permission_classes = [IsAdmin]
    filterset_fields = ["role", "is_active", "is_verified", "center"]
    search_fields = ["email", "first_name", "last_name", "phone"]
    ordering_fields = ["created_at", "first_name", "last_name"]

    def get_queryset(self):
        return User.objects.filter(center=self.request.user.center).select_related("profile")

    def get_serializer_class(self):
        if self.action == "retrieve":
            return UserDetailSerializer
        return UserListSerializer

    @action(detail=True, methods=["post"], url_path="deactivate")
    def deactivate(self, request, pk=None):
        user = self.get_object()
        user.is_active = False
        user.save(update_fields=["is_active"])
        return Response({"message": f"{user.full_name} deactivated."})

    @action(detail=True, methods=["post"], url_path="activate")
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save(update_fields=["is_active"])
        return Response({"message": f"{user.full_name} activated."})


class ActivityLogListView(generics.ListAPIView):
    """List activity logs for authenticated user."""
    serializer_class = ActivityLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_admin_or_above():
            return ActivityLog.objects.all().order_by("-created_at")
        return ActivityLog.objects.filter(user=self.request.user).order_by("-created_at")


def _get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")
