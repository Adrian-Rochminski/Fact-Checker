from django.urls import path
from . import views

urlpatterns = [
    path('review-article/', views.review_article, name='review_article'),
    path('review-article-test/', views.review_article_test, name='review_article_test'),
    path('health/', views.health_check, name='health_check'),
    path('endpoints/', views.list_endpoints, name='list_endpoints'),
    path('review-post/', views.review_post, name='review_post'),
    path('review-user-posts/', views.review_user_posts, name='review_user_posts'),
]