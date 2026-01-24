from django.apps import AppConfig


class OrdersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'orders'
    verbose_name = 'Order Management'

    def ready(self):
        """
        Perform initialization tasks when the app is ready.
        This is called when Django starts.
        """
        # Import signals here to ensure they're registered
        # from . import signals  # Uncomment when signals are added
