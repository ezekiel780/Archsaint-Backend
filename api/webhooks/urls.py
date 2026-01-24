from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WebhookEventViewSet,
    WebhookConfigurationViewSet,
    webhook_receiver
)


api_router = DefaultRouter()
api_router.register(r'events', WebhookEventViewSet, basename='webhook-event')
api_router.register(r'configurations', WebhookConfigurationViewSet, basename='webhook-configuration')

# URL patterns
urlpatterns = [

    path('api/', include(api_router.urls)),

    path('<uuid:company_id>/<str:platform>/', webhook_receiver, name='webhook-receiver'),
]
