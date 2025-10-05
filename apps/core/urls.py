from django.urls import path
from . import views

urlpatterns = [
    path('review-article/', views.review_article, name='review_article'),
    path('health/', views.health_check, name='health_check'),
    path('endpoints/', views.list_endpoints, name='list_endpoints'),
]