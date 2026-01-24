from django.urls import path
from .views import (
    NotificationTemplateViewSet,
    NotificationPreferenceViewSet,
    NotificationLogViewSet
)

# URL patterns using explicit paths
urlpatterns = [
    # ==================== NOTIFICATION API ENDPOINTS ====================

    # Templates endpoints
    path('templates/', NotificationTemplateViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='notification-template-list'),
    path('templates/<uuid:pk>/', NotificationTemplateViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='notification-template-detail'),
    path('templates/<uuid:pk>/test/', NotificationTemplateViewSet.as_view({
        'post': 'test'
    }), name='notification-template-test'),

    # Preferences endpoints
    path('preferences/', NotificationPreferenceViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='notification-preference-list'),
    path('preferences/<uuid:pk>/', NotificationPreferenceViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='notification-preference-detail'),
    path('preferences/<uuid:pk>/reset/', NotificationPreferenceViewSet.as_view({
        'post': 'reset'
    }), name='notification-preference-reset'),

    # Logs endpoints (read-only)
    path('logs/', NotificationLogViewSet.as_view({
        'get': 'list'
    }), name='notification-log-list'),
    path('logs/<uuid:pk>/', NotificationLogViewSet.as_view({
        'get': 'retrieve'
    }), name='notification-log-detail'),
    path('logs/<uuid:pk>/retry/', NotificationLogViewSet.as_view({
        'post': 'retry'
    }), name='notification-log-retry'),
]
