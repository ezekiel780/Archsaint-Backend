from django.urls import path
from . import views

app_name = 'kyc'

urlpatterns = [
    # Company KYC endpoints
    path('submit/', views.KYCSubmissionView.as_view(), name='kyc-submit'),      # POST - Submit KYC, GET - Check status
    path('resubmit/', views.KYCSubmissionView.as_view(), name='kyc-resubmit'),  # PUT - Resubmit after rejection

    # Admin KYC endpoints
    path('admin/list/', views.KYCAdminListView.as_view(), name='kyc-admin-list'),           # GET - List all KYC
    path('admin/stats/', views.KYCStatsView.as_view(), name='kyc-admin-stats'),             # GET - Statistics
    path('admin/<int:kyc_id>/', views.KYCAdminDetailView.as_view(), name='kyc-admin-detail'), # GET - View details, POST - Approve/Reject
]
