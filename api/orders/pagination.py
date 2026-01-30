"""
Custom pagination classes for orders app.
"""
from rest_framework.pagination import PageNumberPagination, CursorPagination
from rest_framework.response import Response
from collections import OrderedDict


class OrderPageNumberPagination(PageNumberPagination):
    """
    Custom pagination for orders list view with additional metadata.
    """
    page_size = 25
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        """Return paginated response with additional order statistics."""
        response = super().get_paginated_response(data)

        # Add pagination metadata
        response.data['pagination'] = OrderedDict([
            ('count', self.page.paginator.count),
            ('total_pages', self.page.paginator.num_pages),
            ('current_page', self.page.number),
            ('next', self.get_next_link()),
            ('previous', self.get_previous_link()),
            ('page_size', self.get_page_size(self.request)),
            ('has_next', self.page.has_next()),
            ('has_previous', self.page.has_previous()),
        ])

        # Remove the duplicate count field
        if 'count' in response.data:
            del response.data['count']

        return response


class OrderCursorPagination(CursorPagination):
    """
    Cursor-based pagination for high-volume order queries.
    Useful for real-time order feeds and large datasets.
    """
    page_size = 50
    ordering = '-order_date'  # Most recent orders first
    cursor_query_param = 'cursor'

    def get_paginated_response(self, data):
        """Return cursor paginated response."""
        return Response(OrderedDict([
            ('next', self.get_next_link()),
            ('previous', self.get_previous_link()),
            ('results', data),
            ('cursor', self.cursor),
        ]))


class OrderStatsPagination(PageNumberPagination):
    """
    Lightweight pagination for order statistics and summaries.
    """
    page_size = 10
    page_size_query_param = 'limit'
    max_page_size = 50

    def get_paginated_response(self, data):
        """Return simplified paginated response for stats."""
        return Response(OrderedDict([
            ('count', self.page.paginator.count),
            ('results', data),
            ('next', self.get_next_link()),
            ('previous', self.get_previous_link()),
        ]))


class OrderSearchPagination(PageNumberPagination):
    """
    Pagination optimized for order search results.
    """
    page_size = 20
    page_size_query_param = 'per_page'
    max_page_size = 100

    def get_paginated_response(self, data):
        """Return search-optimized paginated response."""
        response = super().get_paginated_response(data)

        # Add search metadata if available
        if hasattr(self.request, 'query_params'):
            query_params = self.request.query_params
            search_term = query_params.get('search', '')
            order_status = query_params.get('order_status', '')
            platform = query_params.get('platform', '')

            response.data['search_metadata'] = {
                'search_term': search_term,
                'filters_applied': {
                    'order_status': order_status,
                    'platform': platform,
                    'date_range': {
                        'start': query_params.get('start_date'),
                        'end': query_params.get('end_date'),
                    },
                    'overdue_only': query_params.get('overdue') == 'true',
                }
            }

        return response
    