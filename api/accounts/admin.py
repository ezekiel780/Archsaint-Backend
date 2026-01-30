from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CompanyUser, ActivationCode


@admin.register(CompanyUser)
class CompanyUserAdmin(UserAdmin):
    """
    Admin configuration for CompanyUser model
    """
    list_display = ('email', 'company_name', 'is_kyc_approved', 'is_active', 'created_at')
    list_filter = ('is_kyc_approved', 'is_active', 'user_type', 'created_at')
    search_fields = ('email', 'company_name', 'first_name', 'last_name')
    ordering = ('-created_at',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'company_name')}),
        ('KYC Information', {'fields': ('is_kyc_submitted', 'is_kyc_approved')}),
        ('Security', {'fields': ('webhook_secret', 'failed_login_attempts', 'login_limit', 'user_type')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'created_at', 'updated_at')}),  # ✅ Removed date_joined
    )

    readonly_fields = ('webhook_secret', 'created_at', 'updated_at')
    
    # ✅ Add this to fix the "add user" page
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'company_name', 'user_type'),
        }),
    )


@admin.register(ActivationCode)
class ActivationCodeAdmin(admin.ModelAdmin):
    """
    Admin configuration for ActivationCode model
    """
    list_display = ('user', 'code', 'verified', 'count', 'expiry_date')
    list_filter = ('verified', 'updated_at', 'expiry_date')
    search_fields = ('user__email', 'code')
    readonly_fields = ('code', 'count', 'updated_at', 'expiry_date')
    ordering = ('-updated_at',)
       