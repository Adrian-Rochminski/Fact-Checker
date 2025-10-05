from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.urls import get_resolver
from streamlit import status

from apps.core.services import FactCheckerService


@api_view(['POST'])
def review_article(request) -> Response:
    FactCheckerService()
    output = FactCheckerService.review_article()
    return Response(output, status=status.HTTP_200_OK)

@api_view(['GET'])
def health_check(request):
    return Response({'status': 'ok'})

@api_view(['GET'])
def list_endpoints(request):
    resolver = get_resolver()
    endpoints = []

    def extract_urls(patterns, prefix=''):
        for pattern in patterns:
            if hasattr(pattern, 'url_patterns'):
                extract_urls(pattern.url_patterns, prefix + str(pattern.pattern))
            else:
                endpoints.append({
                    'path': prefix + str(pattern.pattern),
                    'name': pattern.name,
                    'callback': str(pattern.callback)
                })

    extract_urls(resolver.url_patterns)
    return Response({'endpoints': endpoints})
