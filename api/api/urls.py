"""
URL configuration for api project.
"""
from django.contrib import admin
from django.urls import include, path
from django.conf.urls.static import static
from django.conf import settings
from django.shortcuts import redirect
from drf_spectacular.views import SpectacularSwaggerView, SpectacularRedocView, SpectacularAPIView

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # ==================== SEPARATE API ENDPOINTS ====================

    # Accounts API - Authentication & User Management
    path('accounts/', include('accounts.urls')),

    # KYC API - Know Your Customer
    path('kyc/', include('kyc.urls')),

    # Orders API - Order Tracking & Management
    path('orders/', include('orders.urls')),

    # Webhooks API - External Integrations Management & Receivers
    # /webhooks/api/ - Management endpoints (authenticated)
    # /webhooks/{company_id}/{platform}/ - Receiver endpoints (no auth)
    path('webhooks/', include('webhooks.urls')),

    # Notifications API - Notification Templates, Preferences & Logs
    path('notifications/', include('notifications.urls')),

    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', lambda request: redirect('swagger-ui'), name='docs-redirect'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
    