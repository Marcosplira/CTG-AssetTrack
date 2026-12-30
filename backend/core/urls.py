
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from equipamentos.views import (
    api_colaborador_qr,
    api_ferramentas,
    colaborador_criar_view,
    colaborador_detalhe_view,
    colaborador_editar_view,
    colaborador_excluir_view,
    colaboradores_lista_view,
    documentacao_view,
    etiquetas_lote_view,
    ficha_ferramenta_view,
    inicio_view,
    scanner_view,
)


urlpatterns = [

    # ========================================================
    # PAGINAS PRINCIPAIS
    # ========================================================

    path(
        "",
        inicio_view,
        name="inicio",
    ),

    path(
        "painel/",
        scanner_view,
        name="scanner",
    ),

    path(
        "documentacao/",
        documentacao_view,
        name="documentacao",
    ),

    # ========================================================
    # FERRAMENTAS
    # ========================================================

    path(
        "etiquetas/",
        etiquetas_lote_view,
        name="etiquetas_lote",
    ),

    path(
        "ferramentas/<int:ferramenta_id>/ficha/",
        ficha_ferramenta_view,
        name="ficha_ferramenta",
    ),

    # ========================================================
    # COLABORADORES
    # ========================================================

    path(
        "colaboradores/",
        colaboradores_lista_view,
        name="colaboradores_lista",
    ),

    path(
        "colaboradores/cadastrar/",
        colaborador_criar_view,
        name="colaborador_criar",
    ),

    path(
        "colaboradores/<int:colaborador_id>/",
        colaborador_detalhe_view,
        name="colaborador_detalhe",
    ),

    path(
        "colaboradores/<int:colaborador_id>/editar/",
        colaborador_editar_view,
        name="colaborador_editar",
    ),

    path(
        "colaboradores/<int:colaborador_id>/excluir/",
        colaborador_excluir_view,
        name="colaborador_excluir",
    ),

    # ========================================================
    # AUTENTICACAO
    # ========================================================

    path(
        "sair/",
        LogoutView.as_view(next_page="inicio"),
        name="logout",
    ),

    # ========================================================
    # API
    # ========================================================

    path(
        "api/ferramentas/",
        api_ferramentas,
        name="api_ferramentas",
    ),

    path(
        "api/colaboradores/qr/",
        api_colaborador_qr,
        name="api_colaborador_qr",
    ),

    # ========================================================
    # ADMINISTRACAO
    # ========================================================

    path(
        "admin/",
        admin.site.urls,
    ),

]


if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
