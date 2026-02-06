from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Order CRUD operations
    path('', views.OrderListCreateView.as_view(), name='order-list-create'),
    path('<uuid:pk>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('<uuid:pk>/tracking/', views.OrderTrackingView.as_view(), name='order-tracking'),

    # Order statistics
    path('stats/', views.OrderStatsView.as_view(), name='order-stats'),

    # Order search and filtering
    path('search/', views.OrderSearchView.as_view(), name='order-search'),

    # Bulk operations
    path('bulk-update/', views.OrderBulkUpdateView.as_view(), name='order-bulk-update'),

    # Webhook endpoint
    path('webhook/', views.order_webhook_view, name='order-webhook'),
    path('status-webhook/', views.order_status_webhook_view, name='order-status-webhook'),
]
