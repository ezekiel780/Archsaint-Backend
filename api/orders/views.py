from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from django.db import models
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Count, Sum, Q
from datetime import timedelta

from .models import Order
from .serializers import (
    OrderSerializer, OrderCreateSerializer, OrderUpdateSerializer,
    OrderWebhookSerializer, OrderStatsSerializer
)
from accounts.models import CompanyUser
from helper.paginator import CustomPagination


class OrderListCreateView(generics.ListCreateAPIView):
    """List and create orders for authenticated company users"""

    serializer_class = OrderSerializer
    pagination_class = CustomPagination
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter orders by authenticated user's company"""
        return Order.objects.filter(company=self.request.user).select_related('company')

    def get_serializer_class(self):
        """Use different serializer for create vs list"""
        if self.request.method == 'POST':
            return OrderCreateSerializer
        return OrderSerializer

    def perform_create(self, serializer):
        """Set company when creating order"""
        serializer.save(company=self.request.user)


class OrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, and delete specific orders"""

    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter orders by authenticated user's company"""
        return Order.objects.filter(company=self.request.user)

    def get_serializer_class(self):
        """Use update serializer for PATCH/PUT"""
        if self.request.method in ['PATCH', 'PUT']:
            return OrderUpdateSerializer
        return OrderSerializer


@extend_schema(
    summary="Get Order Statistics",
    description="Retrieve comprehensive statistics for the authenticated company's orders",
    responses={200: OrderStatsSerializer}
)
class OrderStatsView(APIView):
    """Get order statistics for authenticated company"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Return order statistics"""
        company = request.user

        # Get date range (default to last 30 days, max 365 days)
        days = min(int(request.query_params.get('days', 30)), 365)
        start_date = timezone.now() - timedelta(days=days)

        # Use select_related and only fetch needed fields for better performance
        orders = Order.objects.filter(
            company=company,
            created_at__gte=start_date
        ).only('id', 'order_status', 'payment_status', 'total_amount', 'platform', 'order_date', 'created_at')

        # Calculate statistics with optimized queries
        total_orders = orders.count()

        # Use conditional aggregation for revenue
        revenue_agg = orders.filter(payment_status=Order.PaymentStatus.PAID).aggregate(
            total=Sum('total_amount')
        )
        total_revenue = revenue_agg['total'] or 0

        # Orders by status - use values() for efficiency
        orders_by_status = list(orders.values('order_status').annotate(
            count=Count('id')
        ).order_by('-count'))

        # Orders by platform - use values() for efficiency
        orders_by_platform = list(orders.values('platform').annotate(
            count=Count('id')
        ).order_by('-count'))

        # Recent orders (last 10) - optimize query
        recent_orders = Order.objects.filter(company=company).select_related('company').only(
            'id', 'order_id', 'customer_name', 'customer_email', 'total_amount',
            'order_status', 'payment_status', 'platform', 'order_date', 'created_at'
        )[:10]
        recent_orders_data = OrderSerializer(recent_orders, many=True).data

        # Overdue orders count - optimize with exists check first
        overdue_orders_count = orders.filter(
            Q(order_status__in=[Order.OrderStatus.PENDING, Order.OrderStatus.CONFIRMED]) &
            Q(order_date__lt=timezone.now() - timedelta(days=1))
        ).count()

        data = {
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'orders_by_status': {item['order_status']: item['count'] for item in orders_by_status},
            'orders_by_platform': {item['platform']: item['count'] for item in orders_by_platform},
            'recent_orders': recent_orders_data,
            'overdue_orders_count': overdue_orders_count
        }

        serializer = OrderStatsSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        return Response(serializer.validated_data)


@extend_schema(
    summary="Order Webhook",
    description="Receive order data from e-commerce platforms via webhooks",
    request=OrderWebhookSerializer,
    responses={
        200: {"description": "Order updated successfully"},
        201: {"description": "Order created successfully"},
        400: {"description": "Invalid webhook data"},
        401: {"description": "Invalid webhook signature"},
        403: {"description": "Company not authorized for webhooks"}
    }
)
@api_view(['POST'])
@permission_classes([permissions.AllowAny])  # Webhooks may come from external sources
def order_webhook_view(request):
    """
    Handle incoming webhooks from e-commerce platforms.
    Authenticates using webhook_secret in header.
    """
    # Get webhook signature from headers
    signature = request.headers.get('X-Webhook-Signature')
    if not signature:
        return Response(
            {'error': 'Missing webhook signature'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    # Validate serializer first
    serializer = OrderWebhookSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # Find company by webhook secret
    try:
        company = CompanyUser.objects.get(webhook_secret=signature)
    except CompanyUser.DoesNotExist:
        return Response(
            {'error': 'Invalid webhook signature'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    # Check if company can use webhooks
    if not company.can_use_webhooks():
        return Response(
            {'error': 'Company not authorized to receive webhooks'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Extract validated data
    order_data = serializer.validated_data
    order_id = order_data.pop('order_id')
    platform = order_data.pop('platform')

    # Try to get existing order or create new one
    order, created = Order.objects.get_or_create(
        company=company,
        order_id=order_id,
        platform=platform,
        defaults=order_data
    )

    if not created:
        # Update existing order
        for field, value in order_data.items():
            setattr(order, field, value)
        order.save()

    # Record webhook attempt
    order.record_webhook_attempt(success=True)

    # Trigger any post-webhook processing (notifications, etc.)
    # This could be implemented later with signals or celery tasks

    return Response({
        'message': 'Order processed successfully',
        'order_id': str(order.id),
        'created': created
    }, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)


@extend_schema(
    summary="Bulk Update Orders",
    description="Update multiple orders with the same data",
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "order_ids": {
                    "type": "array",
                    "items": {"type": "string", "format": "uuid"},
                    "description": "List of order UUIDs to update"
                },
                "update_data": {
                    "type": "object",
                    "description": "Data to update on all orders"
                }
            },
            "required": ["order_ids", "update_data"]
        }
    },
    responses={
        200: {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "updated_count": {"type": "integer"}
            }
        }
    }
)
class OrderBulkUpdateView(APIView):
    """Bulk update orders"""

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request):
        """Bulk update order status or other fields"""
        order_ids = request.data.get('order_ids', [])
        update_data = request.data.get('update_data', {})

        if not order_ids:
            return Response(
                {'error': 'order_ids is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not update_data:
            return Response(
                {'error': 'update_data is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Filter orders by company
        orders = Order.objects.filter(
            company=request.user,
            id__in=order_ids
        )

        # Validate update data
        allowed_fields = ['order_status', 'payment_status', 'notes', 'tags']
        invalid_fields = [field for field in update_data.keys() if field not in allowed_fields]

        if invalid_fields:
            return Response(
                {'error': f'Invalid fields: {", ".join(invalid_fields)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Update orders
        updated_count = orders.update(**update_data)

        return Response({
            'message': f'Successfully updated {updated_count} orders',
            'updated_count': updated_count
        })


class OrderTrackingView(APIView):
    """Get tracking history for an order"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = None  # No input serializer needed for GET request

    def get(self, request, pk):
        """Return tracking history for the order"""
        try:
            order = Order.objects.get(id=pk, company=request.user)
        except Order.DoesNotExist:
            return Response(
                {'error': 'Order not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        tracking_history = []

        # Add order creation
        tracking_history.append({
            'status': 'Order Created',
            'timestamp': order.created_at,
            'description': f'Order {order.order_id} was created'
        })

        # Add status changes based on available data
        if order.shipped_date:
            tracking_history.append({
                'status': 'Shipped',
                'timestamp': order.shipped_date,
                'description': f'Order shipped{f" via {order.carrier}" if order.carrier else ""}',
                'tracking_number': order.tracking_number,
                'carrier': order.carrier
            })

        if order.delivered_date:
            tracking_history.append({
                'status': 'Delivered',
                'timestamp': order.delivered_date,
                'description': 'Order delivered successfully'
            })

        # Sort by timestamp
        tracking_history.sort(key=lambda x: x['timestamp'], reverse=True)

        return Response({
            'order_id': str(order.id),
            'tracking_history': tracking_history
        })



class OrderSearchView(generics.ListAPIView):
    """Search orders with filters"""

    serializer_class = OrderSerializer
    pagination_class = CustomPagination
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter orders based on query parameters"""
        queryset = Order.objects.filter(company=self.request.user).select_related('company')

        # Search by order_id, customer_email, customer_name
        search = self.request.query_params.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(order_id__icontains=search) |
                Q(customer_email__icontains=search) |
                Q(customer_name__icontains=search) |
                Q(platform_order_id__icontains=search)
            )

        # Filter by status
        order_status = self.request.query_params.get('order_status')
        if order_status:
            queryset = queryset.filter(order_status=order_status)

        # Filter by payment status
        payment_status = self.request.query_params.get('payment_status')
        if payment_status:
            queryset = queryset.filter(payment_status=payment_status)

        # Filter by platform
        platform = self.request.query_params.get('platform')
        if platform:
            queryset = queryset.filter(platform=platform)

        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')

        if start_date:
            queryset = queryset.filter(order_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(order_date__lte=end_date)

        # Filter overdue orders
        overdue = self.request.query_params.get('overdue')
        if overdue == 'true':
            queryset = queryset.filter(
                Q(order_status__in=[Order.OrderStatus.PENDING, Order.OrderStatus.CONFIRMED]) &
                Q(order_date__lt=timezone.now() - timedelta(days=1))
            )

        # Filter by tags
        tags = self.request.query_params.getlist('tags')
        if tags:
            # Orders that contain any of the specified tags
            tag_filters = Q()
            for tag in tags:
                tag_filters |= Q(tags__contains=[tag])
            queryset = queryset.filter(tag_filters)

        return queryset.order_by('-order_date')
    