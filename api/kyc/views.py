from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from helper.response import CustomResponse
from accounts.models import UserType
from .models import KYCDocument, KYCReviewHistory, KYCStatus
from .serializers import (
    KYCDocumentSerializer,
    KYCStatusUpdateSerializer,
    KYCAdminListSerializer,
    KYCAdminDetailSerializer,
    KYCStatsSerializer
)


class KYCSubmissionView(APIView):
    """
    KYC submission and management for companies
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Submit or update KYC documents",
        description="Submit KYC information for business verification. Companies can resubmit if previously rejected.",
        request=KYCDocumentSerializer,
        responses={
            201: OpenApiResponse(
                description="KYC submitted successfully",
                examples=[
                    OpenApiExample(
                        'Success Response',
                        value={
                            'success': True,
                            'message': 'KYC submitted successfully. We will review your application within 2-3 business days.',
                            'data': {
                                'kyc_id': 1,
                                'status': 'PENDING',
                                'submitted_at': '2024-01-17T10:30:00Z'
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Validation error or cannot submit"),
            403: OpenApiResponse(description="User not authorized")
        }
    )
    def post(self, request):
        """Submit KYC documents"""
        serializer = KYCDocumentSerializer(data=request.data, context={'request': request})

        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors
            )

        kyc_document = serializer.save()

        # Update user's KYC submitted flag
        user = request.user
        user.is_kyc_submitted = True
        user.save(update_fields=['is_kyc_submitted'])

        return CustomResponse(
            True,
            "KYC submitted successfully. We will review your application within 2-3 business days.",
            status.HTTP_201_CREATED,
            {
                'kyc_id': kyc_document.id,
                'status': kyc_document.status,
                'submitted_at': kyc_document.submitted_at
            }
        )

    @extend_schema(
        summary="Resubmit KYC documents",
        description="Update and resubmit KYC documents after rejection or resubmission request.",
        request=KYCDocumentSerializer,
        responses={
            200: OpenApiResponse(
                description="KYC resubmitted successfully",
                examples=[
                    OpenApiExample(
                        'Resubmit Response',
                        value={
                            'success': True,
                            'message': 'KYC resubmitted successfully. We will review your updated application.',
                            'data': {
                                'kyc_id': 1,
                                'status': 'PENDING',
                                'submitted_at': '2024-01-17T10:30:00Z'
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Validation error or cannot resubmit"),
            404: OpenApiResponse(description="No KYC submission found")
        }
    )
    def put(self, request):
        """Resubmit KYC documents"""
        try:
            kyc_document = request.user.kyc_document
            if not kyc_document.can_be_edited():
                return CustomResponse(
                    False,
                    "Cannot resubmit KYC at this time. Please contact support.",
                    status.HTTP_400_BAD_REQUEST
                )
        except KYCDocument.DoesNotExist:
            return CustomResponse(
                False,
                "No KYC submission found. Please submit your KYC documents first.",
                status.HTTP_404_NOT_FOUND
            )

        serializer = KYCDocumentSerializer(kyc_document, data=request.data, context={'request': request})

        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors
            )

        kyc_document = serializer.save()

        return CustomResponse(
            True,
            "KYC resubmitted successfully. We will review your updated application.",
            status.HTTP_200_OK,
            {
                'kyc_id': kyc_document.id,
                'status': kyc_document.status,
                'submitted_at': kyc_document.submitted_at
            }
        )

    @extend_schema(
        summary="Get current user's KYC status",
        description="Retrieve the current KYC submission status and details.",
        responses={
            200: OpenApiResponse(
                response=KYCDocumentSerializer,
                description="KYC details retrieved successfully"
            ),
            404: OpenApiResponse(description="No KYC submission found")
        }
    )
    def get(self, request):
        """Get user's KYC status"""
        try:
            kyc_document = request.user.kyc_document
            serializer = KYCDocumentSerializer(kyc_document)
            return CustomResponse(
                True,
                "KYC details retrieved successfully",
                status.HTTP_200_OK,
                serializer.data
            )
        except KYCDocument.DoesNotExist:
            return CustomResponse(
                False,
                "No KYC submission found. Please submit your KYC documents.",
                status.HTTP_404_NOT_FOUND
            )


class KYCAdminListView(APIView):
    """
    Admin view for listing all KYC submissions
    """
    permission_classes = [IsAuthenticated]
    serializer_class = None  # No input serializer needed for GET request

    def get(self, request):
        """List all KYC submissions for admin review"""
        # Check if user is admin
        if request.user.user_type != UserType.ADMIN.value:
            return CustomResponse(
                False,
                "Access denied. Admin privileges required.",
                status.HTTP_403_FORBIDDEN
            )

        # Get filter parameters
        status_filter = request.query_params.get('status', None)
        search = request.query_params.get('search', None)

        queryset = KYCDocument.objects.select_related('user').all()

        if status_filter:
            queryset = queryset.filter(status=status_filter)

        if search:
            queryset = queryset.filter(
                user__company_name__icontains=search
            ) | queryset.filter(
                user__email__icontains=search
            ) | queryset.filter(
                business_registration_number__icontains=search
            )

        serializer = KYCAdminListSerializer(queryset, many=True)
        return CustomResponse(
            True,
            f"Found {len(serializer.data)} KYC submissions",
            status.HTTP_200_OK,
            serializer.data
        )


class KYCAdminDetailView(APIView):
    """
    Admin view for detailed KYC review and actions
    """
    permission_classes = [IsAuthenticated]
    serializer_class = None  # No input serializer needed for GET request

    def get(self, request, kyc_id):
        """Get detailed KYC information"""
        if request.user.user_type != UserType.ADMIN.value:
            return CustomResponse(
                False,
                "Access denied. Admin privileges required.",
                status.HTTP_403_FORBIDDEN
            )

        kyc_document = get_object_or_404(KYCDocument, id=kyc_id)
        serializer = KYCAdminDetailSerializer(kyc_document)
        return CustomResponse(
            True,
            "KYC details retrieved successfully",
            status.HTTP_200_OK,
            serializer.data
        )

    @extend_schema(
        summary="Update KYC status (Admin)",
        description="Approve, reject, or request resubmission of KYC documents.",
        request=KYCStatusUpdateSerializer,
        responses={
            200: OpenApiResponse(
                description="KYC status updated successfully",
                examples=[
                    OpenApiExample(
                        'Approval Response',
                        value={
                            'success': True,
                            'message': 'KYC approved successfully. User can now use webhooks.',
                            'data': {
                                'new_status': 'APPROVED',
                                'reviewed_at': '2024-01-17T10:30:00Z'
                            }
                        }
                    ),
                    OpenApiExample(
                        'Rejection Response',
                        value={
                            'success': True,
                            'message': 'KYC rejected. User notified of the decision.',
                            'data': {
                                'new_status': 'REJECTED',
                                'reason': 'Invalid business registration number'
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(description="Invalid action or missing reason"),
            403: OpenApiResponse(description="Admin access required"),
            404: OpenApiResponse(description="KYC submission not found")
        }
    )
    def post(self, request, kyc_id):
        """Update KYC status (approve/reject/request resubmission)"""
        if request.user.user_type != UserType.ADMIN.value:
            return CustomResponse(
                False,
                "Access denied. Admin privileges required.",
                status.HTTP_403_FORBIDDEN
            )

        kyc_document = get_object_or_404(KYCDocument, id=kyc_id)

        serializer = KYCStatusUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return CustomResponse(
                False,
                "Validation error",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors
            )

        action = serializer.validated_data['action']
        reason = serializer.validated_data.get('reason', '')
        notes = serializer.validated_data.get('notes', '')

        try:
            if action == 'approve':
                kyc_document.approve(request.user, notes)
                message = "KYC approved successfully. User can now use webhooks."

                # Generate webhook secret for approved user
                webhook_secret = kyc_document.user.generate_webhook_secret()

            elif action == 'reject':
                kyc_document.reject(request.user, reason, notes)
                message = "KYC rejected. User notified of the decision."

            elif action == 'request_resubmission':
                kyc_document.request_resubmission(request.user, reason, notes)
                message = "Resubmission requested. User can update their KYC documents."

            # Create review history entry
            KYCReviewHistory.objects.create(
                kyc_document=kyc_document,
                reviewer=request.user,
                action=kyc_document.status,
                notes=notes,
                reason=reason
            )

            return CustomResponse(
                True,
                message,
                status.HTTP_200_OK,
                {
                    'new_status': kyc_document.status,
                    'reviewed_at': kyc_document.reviewed_at,
                    'reason': reason if action != 'approve' else None
                }
            )

        except Exception as e:
            return CustomResponse(
                False,
                f"Error updating KYC status: {str(e)}",
                status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class KYCStatsView(APIView):
    """
    Admin dashboard statistics for KYC
    """
    permission_classes = [IsAuthenticated]
    serializer_class = KYCStatsSerializer

    def get(self, request):
        """Get KYC statistics"""
        if request.user.user_type != UserType.ADMIN.value:
            return CustomResponse(
                False,
                "Access denied. Admin privileges required.",
                status.HTTP_403_FORBIDDEN
            )

        total_submissions = KYCDocument.objects.count()
        pending_count = KYCDocument.objects.filter(status=KYCStatus.PENDING).count()
        under_review_count = KYCDocument.objects.filter(status=KYCStatus.UNDER_REVIEW).count()
        approved_count = KYCDocument.objects.filter(status=KYCStatus.APPROVED).count()
        rejected_count = KYCDocument.objects.filter(status=KYCStatus.REJECTED).count()
        resubmission_count = KYCDocument.objects.filter(status=KYCStatus.RESUBMISSION_REQUIRED).count()

        return CustomResponse(
            True,
            "KYC statistics retrieved successfully",
            status.HTTP_200_OK,
            {
                'total_submissions': total_submissions,
                'pending': pending_count,
                'under_review': under_review_count,
                'approved': approved_count,
                'rejected': rejected_count,
                'resubmission_required': resubmission_count,
                'approval_rate': round((approved_count / total_submissions * 100), 1) if total_submissions > 0 else 0
            }
        )
    