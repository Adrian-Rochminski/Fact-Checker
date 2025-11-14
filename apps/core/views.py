from http import HTTPStatus
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.urls import get_resolver
from apps.core.models import ArticleCheckInput, PostCheckInput, ErrorEnum, UserPostsInput
from apps.core.services import FactCheckerService
import requests

@api_view(['POST'])
def review_article(request) -> Response:
    factchecker = FactCheckerService()
    articleinput = ArticleCheckInput(**request.data)
    output = factchecker.review_article(article_input=articleinput)
    return Response(output, status=HTTPStatus.OK)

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

@api_view(['POST'])
def review_post(request) -> Response:
    try:
        factchecker = FactCheckerService()
        post_input = PostCheckInput(**request.data)
        output = factchecker.review_post(post_input=post_input)
        return Response(output.dict(), status=HTTPStatus.OK)
    except Exception as e:
        logger.error(f"Error in review_post endpoint: {str(e)}")
        return Response(
            {'error': str(e), 'errors': [ErrorEnum.PROCESSING_ERROR]},
            status=HTTPStatus.INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
def review_user_posts(request) -> Response:
    try:
        factchecker = FactCheckerService()
        user_input = UserPostsInput(**request.data)
        output = factchecker.review_user_posts(user_input=user_input)
        return Response(output.dict(), status=HTTPStatus.OK)
    except Exception as e:
        logger.error(f"Error in review_user_posts endpoint: {str(e)}")
        return Response(
            {'error': str(e), 'errors': [ErrorEnum.PROCESSING_ERROR]},
            status=HTTPStatus.INTERNAL_SERVER_ERROR
        )