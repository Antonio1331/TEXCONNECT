from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('buyers/', views.buyers, name='buyers'),
    path('factories/', views.factories, name='factories'),
    path('workforce/', views.workforce, name='workforce'),
    path('directory/', views.directory, name='directory'),
    path('analytics/', views.analytics, name='analytics'),
    path('api/calculate/', views.api_calculate, name='api_calculate'),
]