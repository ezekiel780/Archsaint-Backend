from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
from . import password

app_name = 'accounts'

urlpatterns = [
    # ===== Registration & Email Verification =====
    path('register/', views.RegisterView.as_view(), name='register'),
    path('verify-email/', views.VerifyEmailView.as_view(), name='verify-email'),
    path('resend-verification/', views.ResendActivationCodeView.as_view(), name='resend-verification'),
    
    # ===== Login & Logout =====
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    
    # ===== Password Management =====
    path('password-reset/request/', password.PasswordResetRequestView.as_view(), name='password-reset-request'),
    path('password-reset/verify/', password.PasswordResetVerifyView.as_view(), name='password-reset-verify'),
    path('password-reset/confirm/', password.PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('password-change/', views.PasswordChangeView.as_view(), name='password-change'),
    
    # ===== Profile Management =====
    path('profile/', views.GetCurrentUserView.as_view(), name='get-profile'),
    path('profile/update/', views.UpdateProfileView.as_view(), name='update-profile'),
    
    # ===== Admin - User Management =====
    path('users/', views.UserListView.as_view(), name='user-list'),
    path('users/<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),
    path('users/<int:pk>/activate/', views.ActivateUserView.as_view(), name='activate-user'),
    path('users/<int:pk>/deactivate/', views.DeactivateUserView.as_view(), name='deactivate-user'),
]
