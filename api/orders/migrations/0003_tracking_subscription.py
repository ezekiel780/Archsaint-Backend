from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0002_order_status_history'),
    ]

    operations = [
        migrations.CreateModel(
            name='TrackingSubscription',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('active', models.BooleanField(default=True)),
                ('activated_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('order', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='tracking_subscription', to='orders.order')),
            ],
            options={
                'verbose_name': 'Tracking Subscription',
                'verbose_name_plural': 'Tracking Subscriptions',
                'db_table': 'tracking_subscriptions',
                'ordering': ['-activated_at'],
            },
        ),
    ]
