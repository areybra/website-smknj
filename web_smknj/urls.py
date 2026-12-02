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
import posixpath

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.urls import re_path
from django.http import Http404
from django.views.static import serve


def serve_media(request, path):
    """Serve public media; announcement attachments go through the authorized download view."""
    normalized_path = posixpath.normpath(path).lstrip('/')
    if normalized_path.lower().startswith('pengumuman/files/'):
        raise Http404("File tidak ditemukan.")
    return serve(request, path, document_root=settings.MEDIA_ROOT)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('ckeditor/', include('ckeditor_uploader.urls')),
    path('', include('otak_aplikasi.urls')),
]

# Serve public media files only
urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve_media)]




