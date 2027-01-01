"""
URL configuration for web_smknj project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
import os

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.urls import re_path
from django.core.exceptions import SuspiciousFileOperation
from django.http import Http404
from django.utils._os import safe_join
from django.views.static import serve

from otak_aplikasi import views

handler400 = views.error_400
handler403 = views.error_403
handler404 = views.error_404
handler500 = views.error_500


def serve_media(request, path):
    """Serve public media; announcement attachments go through the authorized download view."""
    try:
        resolved_path = os.path.realpath(safe_join(settings.MEDIA_ROOT, path))
    except SuspiciousFileOperation:
        raise Http404("File tidak ditemukan.")

    # Resolve per request so test/override MEDIA_ROOT and config changes apply.
    sensitive_dir = os.path.realpath(
        os.path.join(settings.MEDIA_ROOT, 'pengumuman', 'files')
    )
    if resolved_path == sensitive_dir or resolved_path.startswith(sensitive_dir + os.sep):
        raise Http404("File tidak ditemukan.")

    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response['Cache-Control'] = 'public, max-age=604800'
    return response


urlpatterns = [
    path('superlog/dashboard-data/', views.admin_dashboard_api, name='admin_dashboard_api'),
    path('superlog/', admin.site.urls),
    path('ckeditor5/image_upload/', views.ckeditor_image_upload, name='ckeditor5_image_upload'),
    path('ckeditor5/', include('django_ckeditor_5.urls')),
    path('', include('otak_aplikasi.urls')),
]

# Serve public media files only
urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve_media)]




