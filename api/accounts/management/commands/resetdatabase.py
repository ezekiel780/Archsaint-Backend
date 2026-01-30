from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import connection
from django.contrib.auth import get_user_model
import os

User = get_user_model()


class Command(BaseCommand):
    help = 'Reset the database by clearing all data and recreating initial setup'

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-input',
            action='store_true',
            help='Skip confirmation prompts'
        )
        parser.add_argument(
            '--keep-admin',
            action='store_true',
            help='Keep the admin user after reset'
        )

    def handle(self, *args, **options):
        if not options['no_input']:
            confirm = input(
                self.style.WARNING(
                    '⚠️  WARNING: This will DELETE ALL DATA in the database!\n'
                    'Are you sure you want to continue? (yes/no): '
                )
            )
            if confirm.lower() not in ['yes', 'y']:
                self.stdout.write(self.style.ERROR('Operation cancelled.'))
                return

        self.stdout.write(
            self.style.WARNING('Starting database reset...')
        )

        # Store admin credentials if keeping admin
        admin_credentials = None
        if options['keep_admin']:
            try:
                admin_user = User.objects.filter(is_superuser=True).first()
                if admin_user:
                    admin_credentials = {
                        'email': admin_user.email,
                        'password': 'admin123!'  # Default password assumption
                    }
                    self.stdout.write(
                        self.style.INFO(f'Storing admin credentials: {admin_user.email}')
                    )
            except:
                pass

        # Reset database based on environment
        debug = os.getenv('DEBUG', 'False').lower() == 'true'

        if debug:
            # SQLite: Delete and recreate database file
            db_path = connection.settings_dict['NAME']
            if os.path.exists(db_path):
                os.remove(db_path)
                self.stdout.write(
                    self.style.INFO(f'Removed SQLite database: {db_path}')
                )
        else:
            # PostgreSQL: Drop and recreate tables
            with connection.cursor() as cursor:
                # Get all table names
                cursor.execute(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public';"
                )
                tables = cursor.fetchall()

                if tables:
                    # Disable foreign key checks
                    cursor.execute("SET CONSTRAINTS ALL DEFERRED;")

                    # Drop all tables
                    for table in tables:
                        table_name = table[0]
                        if not table_name.startswith('pg_') and not table_name.startswith('sql_'):
                            try:
                                cursor.execute(f'DROP TABLE IF EXISTS "{table_name}" CASCADE;')
                                self.stdout.write(
                                    self.style.INFO(f'Dropped table: {table_name}')
                                )
                            except Exception as e:
                                self.stdout.write(
                                    self.style.WARNING(f'Could not drop {table_name}: {e}')
                                )

                    # Re-enable foreign key checks
                    cursor.execute("SET CONSTRAINTS ALL IMMEDIATE;")

        # Run migrations to recreate tables
        self.stdout.write(self.style.INFO('Running migrations...'))
        call_command('migrate', verbosity=1, interactive=False)

        # Collect static files
        self.stdout.write(self.style.INFO('Collecting static files...'))
        call_command('collectstatic', verbosity=0, interactive=False)

        # Reinitialize with default data
        if admin_credentials:
            self.stdout.write(self.style.INFO('Recreating admin user...'))
            call_command(
                'initialize',
                admin_email=admin_credentials['email'],
                admin_password=admin_credentials['password'],
                verbosity=1
            )
        else:
            self.stdout.write(self.style.INFO('Creating default users...'))
            call_command('initialize', verbosity=1)

        self.stdout.write(
            self.style.SUCCESS('Database reset completed successfully!')
        )

        if admin_credentials:
            self.stdout.write(
                self.style.WARNING(f'Admin user preserved: {admin_credentials["email"]}')
            )
        else:
            # Get the actual credentials from environment
            admin_email = os.getenv('ADMIN_EMAIL')
            admin_password = os.getenv('ADMIN_PASSWORD')
            company_email = os.getenv('COMPANY_EMAIL')
            company_password = os.getenv('COMPANY_PASSWORD')

            if not all([admin_email, admin_password, company_email, company_password]):
                self.stdout.write(
                    self.style.ERROR('❌ Missing required environment variables!')
                )
                self.stdout.write(
                    self.style.ERROR('Set ADMIN_EMAIL, ADMIN_PASSWORD, COMPANY_EMAIL, and COMPANY_PASSWORD in your .env file')
                )
                return

            self.stdout.write(
                self.style.WARNING(f'Admin login: {admin_email} / {admin_password}')
            )
            self.stdout.write(
                self.style.WARNING(f'Demo company: {company_email} / {company_password}')
            )
            