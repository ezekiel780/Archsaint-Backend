templates_data = [
            # Order Created Templates
            {
                'name': 'Order Created - Email',
                'event': NotificationEvent.ORDER_CREATED,
                'notification_type': NotificationType.EMAIL,
                'subject': 'New Order Received - {order_id}',
                'message': self.get_template_content('order_created_email.html'),
                'is_html': True,
                'variables': {
                    'company_name': 'Company Name',
                    'order_id': 'Order ID',
                    'customer_name': 'Customer Name',
                    'customer_email': 'Customer Email',
                    'total_amount': 'Order Total',
                    'currency': 'Currency',
                    'order_status': 'Order Status'
                }
            },
            {
                'name': 'Order Created - SMS',
                'event': NotificationEvent.ORDER_CREATED,
                'notification_type': NotificationType.SMS,
                'message': 'New order {order_id} received from {customer_name}. Total: {total_amount} {currency}. Status: {order_status}',
                'variables': {
                    'order_id': 'Order ID',
                    'customer_name': 'Customer Name',
                    'total_amount': 'Order Total',
                    'currency': 'Currency',
                    'order_status': 'Order Status'
                }
            },

            # Order Status Update Templates
            {
                'name': 'Order Status Update - Email',
                'event': NotificationEvent.ORDER_STATUS_UPDATE,
                'notification_type': NotificationType.EMAIL,
                'subject': 'Order {order_id} Status Update',
                'message': self.get_template_content('order_status_update_email.html'),
                'is_html': True,
                'variables': {
                    'company_name': 'Company Name',
                    'order_id': 'Order ID',
                    'customer_name': 'Customer Name',
                    'old_status': 'Previous Status',
                    'new_status': 'New Status',
                    'tracking_info': 'Tracking Information (optional)'
                }
            },
            {
                'name': 'Order Status Update - SMS',
                'event': NotificationEvent.ORDER_STATUS_UPDATE,
                'notification_type': NotificationType.SMS,
                'message': 'Order {order_id} status changed from {old_status} to {new_status}. {tracking_info}',
                'variables': {
                    'order_id': 'Order ID',
                    'old_status': 'Previous Status',
                    'new_status': 'New Status',
                    'tracking_info': 'Tracking Information (optional)'
                }
            },

            # Order Delivered Templates
            {
                'name': 'Order Delivered - Email',
                'event': NotificationEvent.ORDER_DELIVERED,
                'notification_type': NotificationType.EMAIL,
                'subject': 'Order {order_id} Delivered Successfully',
                'message': self.get_template_content('order_delivered_email.html'),
                'is_html': True,
                'variables': {
                    'company_name': 'Company Name',
                    'order_id': 'Order ID',
                    'customer_name': 'Customer Name',
                    'tracking_number': 'Tracking Number',
                    'carrier': 'Shipping Carrier'
                }
            },

            # Order Cancelled Templates
            {
                'name': 'Order Cancelled - Email',
                'event': NotificationEvent.ORDER_CANCELLED,
                'notification_type': NotificationType.EMAIL,
                'subject': 'Order {order_id} Cancelled',
                'message': self.get_template_content('order_cancelled_email.html'),
                'is_html': True,
                'variables': {
                    'company_name': 'Company Name',
                    'order_id': 'Order ID',
                    'customer_name': 'Customer Name',
                    'total_amount': 'Order Total',
                    'currency': 'Currency'
                }
            },

            # KYC Approved Templates
            {
                'name': 'KYC Approved - Email',
                'event': NotificationEvent.KYC_APPROVED,
                'notification_type': NotificationType.EMAIL,
                'subject': 'KYC Verification Approved',
                'message': self.get_template_content('kyc_approved_email.html'),
                'is_html': True,
                'variables': {
                    'first_name': 'First Name',
                    'last_name': 'Last Name',
                    'company_name': 'Company Name'
                }
            },

            # KYC Rejected Templates
            {
                'name': 'KYC Rejected - Email',
                'event': NotificationEvent.KYC_REJECTED,
                'notification_type': NotificationType.EMAIL,
                'subject': 'KYC Verification Update',
                'message': self.get_template_content('kyc_rejected_email.html'),
                'is_html': True,
                'variables': {
                    'first_name': 'First Name',
                    'last_name': 'Last Name',
                    'company_name': 'Company Name'
                }
            },

            # Webhook Failed Templates
            {
                'name': 'Webhook Failed - Email',
                'event': NotificationEvent.WEBHOOK_FAILED,
                'notification_type': NotificationType.EMAIL,
                'subject': 'Webhook Delivery Failed',
                'message': self.get_template_content('webhook_failed_email.html'),
                'is_html': True,
                'variables': {
                    'company_name': 'Company Name',
                    'webhook_event_id': 'Webhook Event ID',
                    'error_message': 'Error Message',
                    'webhook_url': 'Webhook URL'
                }
            },
        ]
