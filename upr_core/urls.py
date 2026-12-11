"""
URL configuration for UPR Affiliated Colleges Examination & LMS project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from django.views.static import serve as static_serve
from django.views.decorators.cache import never_cache
from django.urls import re_path

def asset_serve(request, path, document_root=None):
    """Serve frontend assets; browsers re-check cheaply (304) for CSS/JS and keep images for a day."""
    resp = static_serve(request, path, document_root=document_root)
    resp['Cache-Control'] = 'no-cache' if path.endswith(('.css', '.js', '.html')) else 'public, max-age=86400'
    return resp


urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/login/', RedirectView.as_view(pattern_name='accounts:login', permanent=False)),
    path('accounts/logout/', RedirectView.as_view(pattern_name='accounts:logout', permanent=False)),
    path('', include('apps.accounts.urls', namespace='accounts')),
    path('', include('apps.academics.urls', namespace='academics')),
    path('', include('apps.exams.urls', namespace='exams')),
    path('templates/login.html', RedirectView.as_view(pattern_name='accounts:login', permanent=False)),
    path('', RedirectView.as_view(pattern_name='accounts:login', permanent=False)),
    # Frontend assets are referenced as ../../assets/... by the existing templates.
    re_path(r'^assets/(?P<path>.*)$', asset_serve, {'document_root': settings.BASE_DIR / 'frontend' / 'assets'}),
]

# Serve media and static files in development mode
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
