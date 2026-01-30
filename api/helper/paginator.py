from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class CustomPagination(PageNumberPagination):
    """
    Custom pagination class for API views.

    Attributes:
    - page_size (int): The number of items to include per page.
    - page_size_query_param (str): The query parameter to control the page size.
    - max_page_size (int): The maximum allowed page size.

    Methods:
    - get_paginated_response(data): Returns the paginated response data.
    - get_numbered_links(): Returns a list of numbered page links.

    """

    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        """
        Returns the paginated response data.

        Parameters:
        - data (list): The serialized data for the current page.

        Returns:
        - Response: The paginated response object.

        """

        return Response({
            'links': {
                'previous': self.get_previous_link(),
                'next': self.get_next_link(),
                'numbered': list(self.get_numbered_links())
            },
            'count': self.page.paginator.count,
            'results': data
        })

    def get_numbered_links(self):
        """
        Returns a list of numbered page links.

        Returns:
        - range: A range of page numbers for the pagination links.

        """

        if not self.page.paginator.num_pages:
            return []
        current_page = self.page.number
        start_page = max(current_page - 4, 1)
        end_page = min(current_page + 4, self.page.paginator.num_pages)
        return range(start_page, end_page + 1)
    