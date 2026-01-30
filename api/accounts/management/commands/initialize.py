import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import UserType

User = get_user_model()


class Command(BaseCommand):
    help = 'Initialize the application with default admin user and basic data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--admin-email',
            type=str,
            default=os.getenv('ADMIN_EMAIL'),
            help='Admin email address (required: set ADMIN_EMAIL in .env)'
        )
        parser.add_argument(
            '--admin-password',
            type=str,
            default=os.getenv('ADMIN_PASSWORD'),
            help='Admin password (required: set ADMIN_PASSWORD in .env)'
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Starting application initialization...')
        )

        # Validate required environment variables
        admin_email = options['admin_email']
        admin_password = options['admin_password']

        if not admin_email or not admin_password:
            self.stdout.write(
                self.style.ERROR('❌ Missing required environment variables!')
            )
            self.stdout.write(
                self.style.ERROR('Set ADMIN_EMAIL and ADMIN_PASSWORD in your .env file')
            )
            return

        if not User.objects.filter(email=admin_email).exists():
            admin_user = User.objects.create_superuser(
                email=admin_email,
                password=admin_password,
                first_name='System',
                last_name='Administrator',
                user_type=UserType.ADMIN.value
            )
            self.stdout.write(
                self.style.SUCCESS(f'Created admin user: {admin_email}')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'Admin user already exists: {admin_email}')
            )

        # Validate company credentials
        company_admin_email = os.getenv('COMPANY_EMAIL')
        company_admin_password = os.getenv('COMPANY_PASSWORD')

        if not company_admin_email or not company_admin_password:
            self.stdout.write(
                self.style.ERROR('❌ Missing company environment variables!')
            )
            self.stdout.write(
                self.style.ERROR('Set COMPANY_EMAIL and COMPANY_PASSWORD in your .env file')
            )
            return

        # Create default admin company user if needed
        if not User.objects.filter(email=company_admin_email).exists():
            company_admin = User.objects.create_user(
                email=company_admin_email,
                password=company_admin_password,
                company_name='Demo E-commerce Company',
                first_name='Company',
                last_name='Admin',
                user_type=UserType.COMPANY.value
            )
            self.stdout.write(
                self.style.SUCCESS(f'Created demo company user: {company_admin_email}')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'Demo company user already exists: {company_admin_email}')
            )

        self.stdout.write(
            self.style.SUCCESS('Application initialization completed!')
        )
        self.stdout.write(
            self.style.WARNING(f'Admin login: {admin_email} / {admin_password}')
        )
        self.stdout.write(
            self.style.WARNING(f'Demo company: {company_admin_email} / {company_admin_password}')
        )
        