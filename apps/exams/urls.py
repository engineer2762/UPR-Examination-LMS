from django.urls import path
from apps.exams import views, views_extra as vx

app_name = 'exams'

urlpatterns = [
    path('api/me/', views.api_me, name='api_me'),
    path('api/bootstrap/', views.api_bootstrap, name='api_bootstrap'),
    path('api/password/', views.api_password, name='api_password'),
    path('api/action/', views.api_action, name='api_action'),
    path('api/export/<str:kind>.csv', views.api_export, name='api_export'),
    path('apply/', vx.apply_form, name='apply'),
    path('apply/status/', vx.apply_status, name='apply_status'),
    path('api/admissions/<int:pk>/documents/', vx.api_admission_upload, name='api_admission_upload'),
    path('api/admissions/document/<int:pk>/', vx.api_admission_document, name='api_admission_document'),
    path('api/notices/<int:pk>/attachments/', vx.api_notice_upload, name='api_notice_upload'),
    path('api/notices/attachment/<int:pk>/', vx.api_notice_attachment, name='api_notice_attachment'),
    path('api/students/<int:pk>/photo/', vx.api_student_photo, name='api_student_photo'),
    path('api/students/import/', vx.api_student_import, name='api_student_import'),
    path('api/students/import-template.xlsx', vx.api_student_import_template, name='api_student_import_template'),
    path('templates/<str:folder>/<str:page>', views.frontend_page, name='page'),
]
