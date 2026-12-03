from django.urls import path
from apps.exams import views

app_name = 'exams'

urlpatterns = [
    path('api/me/', views.api_me, name='api_me'),
    path('api/bootstrap/', views.api_bootstrap, name='api_bootstrap'),
    path('api/password/', views.api_password, name='api_password'),
    path('api/action/', views.api_action, name='api_action'),
    path('templates/<str:folder>/<str:page>', views.frontend_page, name='page'),
]
