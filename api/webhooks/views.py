import json
import logging
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from drf_spectacular.utils import extend_schema, extend_schema_view
from orders.models import Order
from orders.services import OrderService
from accounts.models import CompanyUser
from .models import WebhookEvent, WebhookConfiguration
from .serializers import (
    WebhookEventSerializer,
    WebhookEventDetailSerializer,
    WebhookConfigurationSerializer,
    WebhookConfigurationCreateSerializer
)
from .permissions import CanViewWebhookEvents
from .tasks import process_webhook_async

logger = logging.getLogger(__name__)


@extend_schema_view(
    retrieve=extend_schema(
        summary="Get webhook event details",
        description="Retrieve detailed information about a specific webhook event",
        tags=["Webhooks"],
    ),
    list=extend_schema(
        summary="List webhook events",
        description="Get a list of webhook events with optional filtering",
        tags=["Webhooks"],
    ),
)
class WebhookEventViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing webhook events"""

    queryset = WebhookEvent.objects.all()
    serializer_class = WebhookEventSerializer
    permission_classes = [IsAuthenticated, CanViewWebhookEvents]

    def get_queryset(self):
        """Filter events by company for non-admin users"""
        queryset = WebhookEvent.objects.select_related('company')

        # Admins can see all events, company users only their own
        if self.request.user.user_type != 1:  # Not admin
            queryset = queryset.filter(company=self.request.user)

        return queryset

    def get_serializer_class(self):
        """Use detailed serializer for retrieve action"""
        if self.action == 'retrieve':
            return WebhookEventDetailSerializer
        return WebhookEventSerializer

    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None):
        """Retry processing a failed webhook event"""
        webhook_event = self.get_object()

        if not webhook_event.can_retry():
            return Response(
                {'error': 'Webhook cannot be retried'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mark for retry and queue for processing
        webhook_event.mark_for_retry()

        # Here you would typically queue the webhook for processing
        # For now, we'll just mark it as retried
        logger.info(f"Webhook {webhook_event.id} marked for retry")

        return Response({'status': 'Webhook marked for retry'})


@extend_schema_view(
    list=extend_schema(
        summary="List webhook configurations",
        description="Get a list of webhook configurations",
        tags=["Webhooks"],
    ),
    create=extend_schema(
        summary="Create webhook configuration",
        description="Create a new webhook configuration",
        tags=["Webhooks"],
    ),
    retrieve=extend_schema(
        summary="Get webhook configuration details",
        description="Retrieve detailed information about a webhook configuration",
        tags=["Webhooks"],
    ),
    update=extend_schema(
        summary="Update webhook configuration",
        description="Update an existing webhook configuration",
        tags=["Webhooks"],
    ),
    partial_update=extend_schema(
        summary="Partial update webhook configuration",
        description="Partially update a webhook configuration",
        tags=["Webhooks"],
    ),
    destroy=extend_schema(
        summary="Delete webhook configuration",
        description="Delete a webhook configuration",
        tags=["Webhooks"],
    ),
)
class WebhookConfigurationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing webhook configurations"""

    queryset = WebhookConfiguration.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter configurations by company for non-admin users"""
        queryset = WebhookConfiguration.objects.select_related('company', 'created_by')

        # Admins can see all configurations, company users only their own
        if self.request.user.user_type != 1:  # Not admin
            queryset = queryset.filter(company=self.request.user)

        return queryset

    def get_serializer_class(self):
        """Use create serializer for create action"""
        if self.action == 'create':
            return WebhookConfigurationCreateSerializer
        return WebhookConfigurationSerializer

    def perform_create(self, serializer):
        """Set the company to the current user if not admin"""
        if self.request.user.user_type != 1:  # Not admin
            serializer.save(company=self.request.user)
        else:
            serializer.save()


@extend_schema(
    summary="Receive webhook",
    description="Generic webhook receiver endpoint that validates webhook signature and processes the event",
    tags=["Webhooks"],
    request={
        "application/json": {
            "type": "object",
            "description": "Webhook payload (varies by platform)"
        }
    },
    responses={
        200: {
            "type": "object",
            "properties": {
                "status": {"type": "string", "example": "Webhook received"},
                "event_id": {"type": "string", "format": "uuid", "example": "123e4567-e89b-12d3-a456-426614174000"}
            }
        },
        404: {
            "type": "object",
            "properties": {
                "error": {"type": "string", "example": "Webhook configuration not found"}
            }
        },
        401: {
            "type": "object",
            "properties": {
                "error": {"type": "string", "example": "Invalid signature"}
            }
        },
        500: {
            "type": "object",
            "properties": {
                "error": {"type": "string", "example": "Internal server error"}
            }
        }
    }
)
@api_view(['POST'])
@permission_classes([])  # No authentication required for webhook endpoints
@throttle_classes([ScopedRateThrottle])
def webhook_receiver(request, company_id, platform):
    """
    Generic webhook receiver endpoint.
    Validates webhook signature and processes the event.
    """
    from .serializers import WebhookEventSerializer  # Import for DRF Spectacular
    try:
        # Get the company
        company = get_object_or_404(CompanyUser, id=company_id)

        # Enforce KYC approval for webhook usage
        if not company.can_use_webhooks():
            return Response(
                {'error': 'Company not authorized to receive webhooks'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get webhook configuration
        try:
            config = WebhookConfiguration.objects.get(
                company=company,
                platform=platform,
                is_active=True
            )
        except WebhookConfiguration.DoesNotExist:
            logger.warning(f"No active webhook configuration found for company {company_id}, platform {platform}")
            return Response(
                {'error': 'Webhook configuration not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Extract request data
        payload = request.body.decode('utf-8')
        headers = dict(request.headers)
        signature = headers.get('X-Hub-Signature-256') or headers.get('X-Shopify-Hmac-SHA256')

        # Signature is required
        if not signature:
            logger.warning(f"Missing webhook signature for company {company_id}")
            return Response(
                {'error': 'Missing signature'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Validate signature
        if not config.validate_signature(payload, signature):
            logger.warning(f"Invalid webhook signature for company {company_id}")
            return Response(
                {'error': 'Invalid signature'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Parse payload
        try:
            payload_data = json.loads(payload) if payload else {}
        except json.JSONDecodeError:
            payload_data = {}

        # Determine event type
        event_type = _extract_event_type(payload_data, headers, platform)

        # Create webhook event record
        webhook_event = WebhookEvent.objects.create(
            company=company,
            event_type=event_type,
            platform=platform,
            headers=headers,
            payload=payload_data,
            signature=signature,
            ip_address=_get_client_ip(request),
            user_agent=headers.get('User-Agent')
        )

        # Process the webhook asynchronously
        process_webhook_async.delay(str(webhook_event.id))

        logger.info(f"Webhook received: {event_type} from {platform} for company {company.company_name}")

        return Response({'status': 'Webhook received', 'event_id': str(webhook_event.id)})

    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        return Response(
            {'error': 'Internal server error'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def _extract_event_type(payload_data, headers, platform):
    """Extract event type from webhook payload based on platform"""
    if platform.lower() == 'shopify':
        return headers.get('X-Shopify-Topic', 'unknown')
    elif platform.lower() == 'woocommerce':
        return payload_data.get('webhook_event', 'unknown')
    elif platform.lower() == 'stripe':
        return payload_data.get('type', 'unknown')
    else:
        return payload_data.get('event_type', 'unknown')


def _get_client_ip(request):
    """Get the client IP address from the request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# Throttle scope for webhook receiver
webhook_receiver.throttle_scope = 'webhook'
