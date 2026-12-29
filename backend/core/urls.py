"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from equipamentos.views import (
    api_ferramentas,
    documentacao_view,
    etiquetas_lote_view,
    ficha_ferramenta_view,
    inicio_view,
    scanner_view,
)

urlpatterns = [
    path('', inicio_view, name='inicio'),
    path('painel/', scanner_view, name='scanner'),
    path('etiquetas/', etiquetas_lote_view, name='etiquetas_lote'),
    path(
        'ferramentas/<int:ferramenta_id>/ficha/',
        ficha_ferramenta_view,
        name='ficha_ferramenta',
    ),
    path('documentacao/', documentacao_view, name='documentacao'),
    path('sair/', LogoutView.as_view(next_page='inicio'), name='logout'),
    path('api/ferramentas/', api_ferramentas, name='api_ferramentas'),
    path('admin/', admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
