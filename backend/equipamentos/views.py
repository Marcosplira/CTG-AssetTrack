import csv
import secrets

from datetime import timedelta
from functools import wraps
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import (
    Http404,
    HttpResponse,
    HttpResponseForbidden,
    JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
)
from uuid import UUID

from .forms import (
    ColaboradorForm,
    LiberacaoManutencaoForm,
    ManutencaoForm,
    RetiradaForm,
)

from .models import (
    Colaborador,
    Ferramenta,
    Manutencao,
    Movimentacao,
)

# ============================================================
# PAGINAS PUBLICAS
# ============================================================


@require_GET
def inicio_view(request):
    return render(
        request,
        "equipamentos/inicio.html",
    )


@require_GET
def documentacao_view(request):
    return render(
        request,
        "equipamentos/documentacao.html",
    )


# ============================================================
# PERMISSOES
# ============================================================


def usuario_pode_movimentar(usuario):
    """
    Verifica se o usuario pode alterar ferramentas.

    Superusuarios possuem acesso.
    Demais usuarios precisam da permissao change_ferramenta.
    """

    return (
        usuario.is_authenticated
        and usuario.is_active
        and (usuario.is_superuser or usuario.has_perm("equipamentos.change_ferramenta"))
    )


# ============================================================
# FILTROS DO INVENTARIO
# ============================================================


def filtrar_ferramentas(request):

    ferramentas = Ferramenta.objects.all()

    busca = request.GET.get("q", "").strip()
    situacao = request.GET.get("situacao", "").strip()
    categoria = request.GET.get("categoria", "").strip()

    if busca:

        ferramentas = ferramentas.filter(
            Q(codigo_identificacao__icontains=busca)
            | Q(nome__icontains=busca)
            | Q(numero_patrimonio__icontains=busca)
            | Q(localizacao__icontains=busca)
            | Q(responsavel__icontains=busca)
        )

    situacoes_validas = {valor for valor, _ in Ferramenta.SITUACAO_CHOICES}

    if situacao in situacoes_validas:

        ferramentas = ferramentas.filter(situacao=situacao)

    if categoria:

        ferramentas = ferramentas.filter(categoria=categoria)

    return ferramentas.order_by(
        "nome",
        "codigo_identificacao",
    )


# ============================================================
# FUNCOES AUXILIARES
# ============================================================


def obter_nome_usuario(usuario, padrao=""):

    if usuario is None:
        return padrao

    return usuario.get_full_name() or usuario.get_username()


def valor_csv_seguro(valor):

    texto = "" if valor is None else str(valor)

    if texto.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{texto}"

    return texto


def obter_ferramenta_bloqueada(ferramenta_id):

    try:

        return Ferramenta.objects.select_for_update().get(pk=ferramenta_id)

    except (
        Ferramenta.DoesNotExist,
        TypeError,
        ValueError,
    ) as erro:

        raise Http404("Ferramenta não encontrada.") from erro


def redirecionar_para_ferramenta(codigo, identificador_qr=None):

    if not codigo:
        return redirect("scanner")

    parametros = {
        "codigo": codigo,
    }

    if identificador_qr:
        parametros["identificador_qr"] = identificador_qr

    query_string = urlencode(parametros)

    return redirect(f"{reverse('scanner')}?{query_string}")

def formatar_data_csv(data):

    if data is None:
        return ""

    if timezone.is_aware(data):
        data = timezone.localtime(data)

    return data.strftime("%d/%m/%Y %H:%M")


# ============================================================
# EXPORTACAO CSV
# ============================================================


def criar_resposta_csv(
    nome_arquivo,
    cabecalhos,
    linhas,
):

    resposta = HttpResponse(content_type="text/csv; charset=utf-8")

    resposta["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'

    resposta["Cache-Control"] = "no-store"

    # BOM para melhorar compatibilidade com Excel.
    resposta.write("\ufeff")

    escritor = csv.writer(resposta)

    escritor.writerow(cabecalhos)

    for linha in linhas:

        escritor.writerow([valor_csv_seguro(valor) for valor in linha])

    return resposta


def exportar_inventario_csv(ferramentas):

    linhas = (
        (
            ferramenta.codigo_identificacao,
            ferramenta.nome,
            ferramenta.categoria,
            ferramenta.numero_patrimonio,
            ferramenta.localizacao,
            ferramenta.responsavel,
            ferramenta.get_situacao_display(),
        )
        for ferramenta in ferramentas
    )

    return criar_resposta_csv(
        "inventario-ctg-assettrack.csv",
        [
            "Código",
            "Ferramenta",
            "Categoria",
            "Patrimônio",
            "Localização",
            "Responsável",
            "Situação",
        ],
        linhas,
    )


def exportar_movimentacoes_csv(movimentacoes):

    linhas = (
        (
            movimentacao.ferramenta.codigo_identificacao,
            movimentacao.ferramenta.nome,
            movimentacao.ferramenta.numero_patrimonio,
            movimentacao.colaborador,
            movimentacao.setor_destino,
            formatar_data_csv(movimentacao.data_retirada),
            formatar_data_csv(movimentacao.data_devolucao),
            obter_nome_usuario(movimentacao.devolvido_por),
            obter_nome_usuario(
                movimentacao.registrado_por,
                "Registro legado",
            ),
        )
        for movimentacao in movimentacoes
    )

    return criar_resposta_csv(
        "movimentacoes-ctg-assettrack-30-dias.csv",
        [
            "Código",
            "Ferramenta",
            "Patrimônio",
            "Colaborador",
            "Setor de destino",
            "Retirada",
            "Devolução",
            "Devolvido por",
            "Registrado por",
        ],
        linhas,
    )


def exportar_manutencoes_csv(manutencoes):

    linhas = (
        (
            manutencao.ferramenta.codigo_identificacao,
            manutencao.ferramenta.nome,
            manutencao.ferramenta.numero_patrimonio,
            manutencao.descricao_defeito,
            formatar_data_csv(manutencao.registrada_em),
            obter_nome_usuario(
                manutencao.registrada_por,
                "Registro legado",
            ),
            formatar_data_csv(manutencao.concluida_em),
            obter_nome_usuario(manutencao.liberada_por),
            manutencao.observacao_conclusao,
        )
        for manutencao in manutencoes
    )

    return criar_resposta_csv(
        "manutencoes-ctg-assettrack-30-dias.csv",
        [
            "Código",
            "Ferramenta",
            "Patrimônio",
            "Defeito ou motivo",
            "Enviada em",
            "Registrada por",
            "Concluída em",
            "Liberada por",
            "Serviço realizado",
        ],
        linhas,
    )


# ============================================================
# MOVIMENTACOES E MANUTENCOES
# ============================================================


def processar_movimentacao(request):

    if request.method != "POST":
        return HttpResponse(status=405)

    if not usuario_pode_movimentar(request.user):
        return HttpResponseForbidden(
            "Você não possui permissão para movimentar ferramentas."
        )

    acao = request.POST.get("acao", "").strip()
    ferramenta_id = request.POST.get("ferramenta_id")
    codigo = request.POST.get("codigo", "").strip()

    identificador_qr_retorno = (
        request.POST.get("identificador_qr", "").strip()
        if acao == "retirar"
        else None
    )

    acoes_validas = {
        "retirar",
        "devolver",
        "manutencao",
        "liberar_manutencao",
    }

    if acao not in acoes_validas:
        messages.error(request, "Ação inválida.")
        return redirecionar_para_ferramenta(codigo)

    if not ferramenta_id:
        messages.error(
            request,
            "Identificação da ferramenta não informada."
        )
        return redirecionar_para_ferramenta(
            codigo,
            identificador_qr_retorno,
        )

    # --------------------------------------------------------
    # VALIDACAO DOS FORMULARIOS
    # --------------------------------------------------------

    formulario = None

    if acao == "retirar":
        formulario = RetiradaForm(request.POST)

    elif acao == "manutencao":
        formulario = ManutencaoForm(request.POST)

    elif acao == "liberar_manutencao":
        formulario = LiberacaoManutencaoForm(request.POST)

    if formulario is not None and not formulario.is_valid():
        messages.error(
            request,
            "Revise os dados informados no formulário."
        )

        return redirecionar_para_ferramenta(
            codigo,
            identificador_qr_retorno,
        )

    # --------------------------------------------------------
    # TRANSACAO ATOMICA
    # --------------------------------------------------------

    retirada_registrada = False

    with transaction.atomic():

        ferramenta = obter_ferramenta_bloqueada(ferramenta_id)

        codigo_ferramenta = ferramenta.codigo_identificacao

        # ====================================================
        # RETIRADA
        # ====================================================

        if acao == "retirar":

            if ferramenta.situacao != "DISPONIVEL":

                messages.error(
                    request,
                    "Esta ferramenta não está disponível para retirada."
                )

            elif ferramenta.movimentacoes.filter(
                data_devolucao__isnull=True
            ).exists():

                messages.error(
                    request,
                    "Já existe uma retirada em aberto para esta ferramenta."
                )

            else:

                identificador_qr = formulario.cleaned_data[
                    "identificador_qr"
                ]

                setor = formulario.cleaned_data["setor"]

                try:

                    colaborador_cadastrado = (
                        Colaborador.objects.select_for_update().get(
                            identificador_qr=identificador_qr
                        )
                    )

                except Colaborador.DoesNotExist:

                    messages.error(
                        request,
                        "Colaborador não encontrado. "
                        "Verifique o QR Code e tente novamente."
                    )

                else:

                    Movimentacao.objects.create(
                        ferramenta=ferramenta,
                        colaborador=colaborador_cadastrado.nome,
                        colaborador_cadastrado=colaborador_cadastrado,
                        setor_destino=setor,
                        registrado_por=request.user,
                    )

                    ferramenta.situacao = "EMPRESTADA"
                    ferramenta.responsavel = colaborador_cadastrado.nome
                    ferramenta.localizacao = setor

                    ferramenta.save(
                        update_fields=[
                            "situacao",
                            "responsavel",
                            "localizacao",
                        ]
                    )

                    retirada_registrada = True

                    messages.success(
                        request,
                        (
                            f"Retirada registrada para "
                            f"{colaborador_cadastrado.nome} ({setor})."
                        )
                    )

        # ====================================================
        # DEVOLUCAO
        # ====================================================

        elif acao == "devolver":

            if ferramenta.situacao != "EMPRESTADA":

                messages.error(
                    request,
                    "Esta ferramenta não está registrada como emprestada."
                )

            else:

                movimentacao = (
                    ferramenta.movimentacoes.filter(
                        data_devolucao__isnull=True
                    )
                    .order_by("-data_retirada")
                    .first()
                )

                if movimentacao is None:

                    messages.error(
                        request,
                        "Não foi encontrada uma retirada em aberto."
                    )

                else:

                    movimentacao.data_devolucao = timezone.now()
                    movimentacao.devolvido_por = request.user

                    movimentacao.save(
                        update_fields=[
                            "data_devolucao",
                            "devolvido_por",
                        ]
                    )

                    ferramenta.situacao = "DISPONIVEL"
                    ferramenta.responsavel = "Almoxarifado"
                    ferramenta.localizacao = "Almoxarifado Central"

                    ferramenta.save(
                        update_fields=[
                            "situacao",
                            "responsavel",
                            "localizacao",
                        ]
                    )

                    messages.success(
                        request,
                        "Devolução registrada com sucesso."
                    )

        # ====================================================
        # ENVIAR PARA MANUTENCAO
        # ====================================================

        elif acao == "manutencao":

            manutencao_aberta = ferramenta.manutencoes.filter(
                concluida_em__isnull=True
            ).exists()

            if ferramenta.situacao != "DISPONIVEL":

                messages.error(
                    request,
                    "Somente ferramentas disponíveis "
                    "podem ser enviadas para manutenção."
                )

            elif manutencao_aberta:

                messages.error(
                    request,
                    "Já existe uma manutenção aberta para esta ferramenta."
                )

            else:

                Manutencao.objects.create(
                    ferramenta=ferramenta,
                    descricao_defeito=formulario.cleaned_data[
                        "descricao_defeito"
                    ],
                    registrada_por=request.user,
                )

                ferramenta.situacao = "MANUTENCAO"

                ferramenta.save(
                    update_fields=["situacao"]
                )

                messages.success(
                    request,
                    "Ferramenta enviada para manutenção."
                )

        # ====================================================
        # LIBERAR MANUTENCAO
        # ====================================================

        elif acao == "liberar_manutencao":

            manutencao = (
                ferramenta.manutencoes.select_for_update()
                .filter(concluida_em__isnull=True)
                .order_by("-registrada_em")
                .first()
            )

            if ferramenta.situacao != "MANUTENCAO":

                messages.error(
                    request,
                    "Esta ferramenta não está em manutenção."
                )

            elif manutencao is None:

                messages.error(
                    request,
                    "Não existe manutenção aberta para esta ferramenta."
                )

            else:

                manutencao.concluida_em = timezone.now()
                manutencao.liberada_por = request.user

                manutencao.observacao_conclusao = (
                    formulario.cleaned_data["observacao_conclusao"]
                )

                manutencao.save(
                    update_fields=[
                        "concluida_em",
                        "liberada_por",
                        "observacao_conclusao",
                    ]
                )

                ferramenta.situacao = "DISPONIVEL"

                ferramenta.save(
                    update_fields=["situacao"]
                )

                messages.success(
                    request,
                    "Manutenção concluída. Ferramenta disponível novamente."
                )

    # --------------------------------------------------------
    # REDIRECIONAMENTO FINAL
    # --------------------------------------------------------

    if retirada_registrada:
        identificador_qr_retorno = None

    return redirecionar_para_ferramenta(
        codigo_ferramenta,
        identificador_qr_retorno,
    )

    # --------------------------------------------------------
    # VALIDACAO DOS FORMULARIOS
    # --------------------------------------------------------

    formulario = None

    if acao == "retirar":

        formulario = RetiradaForm(request.POST)

    elif acao == "manutencao":

        formulario = ManutencaoForm(request.POST)

    elif acao == "liberar_manutencao":

        formulario = LiberacaoManutencaoForm(request.POST)

    if formulario is not None and not formulario.is_valid():

        messages.error(request, "Revise os dados informados no formulário.")

        return redirecionar_para_ferramenta(codigo)

    # --------------------------------------------------------
    # TRANSACAO ATOMICA
    # --------------------------------------------------------

    with transaction.atomic():

        ferramenta = obter_ferramenta_bloqueada(ferramenta_id)

        codigo_ferramenta = ferramenta.codigo_identificacao

    
        # ====================================================
        # RETIRADA
        # ====================================================

        if acao == "retirar":

            if ferramenta.situacao != "DISPONIVEL":

                messages.error(
                    request,
                    "Esta ferramenta não está disponível para retirada."
                )

            elif ferramenta.movimentacoes.filter(
                data_devolucao__isnull=True
            ).exists():

                messages.error(
                    request,
                    "Já existe uma retirada em aberto para esta ferramenta."
                )

            else:

                identificador_qr = formulario.cleaned_data[
                    "identificador_qr"
                ]

                setor = formulario.cleaned_data["setor"]

                try:

                    colaborador_cadastrado = (
                        Colaborador.objects.select_for_update().get(
                            identificador_qr=identificador_qr
                        )
                    )

                except Colaborador.DoesNotExist:

                    messages.error(
                        request,
                        "Colaborador não encontrado. "
                        "Verifique o QR Code e tente novamente."
                    )

                else:

                    Movimentacao.objects.create(
                        ferramenta=ferramenta,
                        colaborador=colaborador_cadastrado.nome,
                        colaborador_cadastrado=colaborador_cadastrado,
                        setor_destino=setor,
                        registrado_por=request.user,
                    )

                    ferramenta.situacao = "EMPRESTADA"
                    ferramenta.responsavel = colaborador_cadastrado.nome
                    ferramenta.localizacao = setor

                    ferramenta.save(
                        update_fields=[
                            "situacao",
                            "responsavel",
                            "localizacao",
                        ]
                    )

                    messages.success(
                        request,
                        (
                            f"Retirada registrada para "
                            f"{colaborador_cadastrado.nome} ({setor})."
                        )
                    )

        # ====================================================
        # DEVOLUCAO
        # ====================================================

        elif acao == "devolver":

            if ferramenta.situacao != "EMPRESTADA":

                messages.error(
                    request, "Esta ferramenta não está registrada " "como emprestada."
                )

            else:

                movimentacao = (
                    ferramenta.movimentacoes.filter(data_devolucao__isnull=True)
                    .order_by("-data_retirada")
                    .first()
                )

                if movimentacao is None:

                    messages.error(
                        request, "Não foi encontrada uma retirada " "em aberto."
                    )

                else:

                    movimentacao.data_devolucao = timezone.now()

                    movimentacao.devolvido_por = request.user

                    movimentacao.save(
                        update_fields=[
                            "data_devolucao",
                            "devolvido_por",
                        ]
                    )

                    ferramenta.situacao = "DISPONIVEL"

                    ferramenta.responsavel = "Almoxarifado"

                    ferramenta.localizacao = "Almoxarifado Central"

                    ferramenta.save(
                        update_fields=[
                            "situacao",
                            "responsavel",
                            "localizacao",
                        ]
                    )

                    messages.success(request, "Devolução registrada com sucesso.")

        # ====================================================
        # ENVIAR PARA MANUTENCAO
        # ====================================================

        elif acao == "manutencao":

            manutencao_aberta = ferramenta.manutencoes.filter(
                concluida_em__isnull=True
            ).exists()

            if ferramenta.situacao != "DISPONIVEL":

                messages.error(
                    request,
                    "Somente ferramentas disponíveis "
                    "podem ser enviadas para manutenção.",
                )

            elif manutencao_aberta:

                messages.error(
                    request, "Já existe uma manutenção aberta " "para esta ferramenta."
                )

            else:

                Manutencao.objects.create(
                    ferramenta=ferramenta,
                    descricao_defeito=(formulario.cleaned_data["descricao_defeito"]),
                    registrada_por=request.user,
                )

                ferramenta.situacao = "MANUTENCAO"

                ferramenta.save(update_fields=["situacao"])

                messages.success(request, "Ferramenta enviada para manutenção.")

        # ====================================================
        # LIBERAR MANUTENCAO
        # ====================================================

        elif acao == "liberar_manutencao":

            manutencao = (
                ferramenta.manutencoes.select_for_update()
                .filter(concluida_em__isnull=True)
                .order_by("-registrada_em")
                .first()
            )

            if ferramenta.situacao != "MANUTENCAO":

                messages.error(request, "Esta ferramenta não está em manutenção.")

            elif manutencao is None:

                messages.error(
                    request, "Não existe manutenção aberta " "para esta ferramenta."
                )

            else:

                manutencao.concluida_em = timezone.now()

                manutencao.liberada_por = request.user

                manutencao.observacao_conclusao = formulario.cleaned_data[
                    "observacao_conclusao"
                ]

                manutencao.save(
                    update_fields=[
                        "concluida_em",
                        "liberada_por",
                        "observacao_conclusao",
                    ]
                )

                ferramenta.situacao = "DISPONIVEL"

                ferramenta.save(update_fields=["situacao"])

                messages.success(
                    request, "Manutenção concluída. " "Ferramenta disponível novamente."
                )

    return redirecionar_para_ferramenta(codigo_ferramenta)


# ============================================================
# PAINEL PRINCIPAL
# ============================================================


@login_required
@require_http_methods(["GET", "POST"])
def scanner_view(request):

    if request.method == "POST":
        return processar_movimentacao(request)

    busca = request.GET.get("q", "").strip()
    situacao_filtro = request.GET.get("situacao", "").strip()
    categoria_filtro = request.GET.get("categoria", "").strip()

    ferramentas = filtrar_ferramentas(request)

    data_limite = timezone.now() - timedelta(days=30)

    # --------------------------------------------------------
    # EXPORTACOES
    # --------------------------------------------------------

    exportar = request.GET.get("exportar", "")

    if exportar == "csv":
        return exportar_inventario_csv(ferramentas)

    if exportar == "movimentacoes":

        movimentacoes = (
            Movimentacao.objects.filter(
                data_retirada__gte=data_limite
            )
            .select_related(
                "ferramenta",
                "registrado_por",
                "devolvido_por",
            )
            .order_by("-data_retirada")
        )

        return exportar_movimentacoes_csv(movimentacoes)

    if exportar == "manutencoes":

        manutencoes = (
            Manutencao.objects.filter(
                registrada_em__gte=data_limite
            )
            .select_related(
                "ferramenta",
                "registrada_por",
                "liberada_por",
            )
            .order_by("-registrada_em")
        )

        return exportar_manutencoes_csv(manutencoes)

    # --------------------------------------------------------
    # CONSULTA POR CODIGO E IDENTIFICACAO DO COLABORADOR
    # --------------------------------------------------------

    codigo = request.GET.get("codigo", "").strip()

    identificador_qr = request.GET.get(
        "identificador_qr",
        "",
    ).strip()

    colaborador_identificado = None

    if identificador_qr:

        try:

            identificador_uuid = UUID(identificador_qr)

        except (ValueError, TypeError, AttributeError):

            messages.error(
                request,
                "Identificador do colaborador inválido.",
            )

        else:

            colaborador_identificado = (
                Colaborador.objects.filter(
                    identificador_qr=identificador_uuid,
                ).first()
            )

            if colaborador_identificado is None:

                messages.error(
                    request,
                    "Colaborador não encontrado. Faça a leitura novamente.",
                )

    ferramenta_selecionada = None

    if codigo:

        ferramenta_selecionada = Ferramenta.objects.filter(
            codigo_identificacao=codigo
        ).first()

        if ferramenta_selecionada is None:

            messages.error(
                request,
                f'Ferramenta com código "{codigo}" não encontrada.',
            )

    # --------------------------------------------------------
    # IDENTIFICACAO CONCLUIDA
    # --------------------------------------------------------

    identificacao_qr_concluida = (
        colaborador_identificado is not None
        and ferramenta_selecionada is not None
    )

    # --------------------------------------------------------
    # INDICADORES
    # --------------------------------------------------------

    contagens = {
        item["situacao"]: item["total"]
        for item in (
            Ferramenta.objects.values("situacao")
            .annotate(total=Count("pk"))
        )
    }

    # --------------------------------------------------------
    # PAGINACAO
    # --------------------------------------------------------

    pagina = Paginator(
        ferramentas,
        25,
    ).get_page(request.GET.get("pagina"))

    # --------------------------------------------------------
    # MANUTENCAO ABERTA
    # --------------------------------------------------------

    manutencao_aberta = None

    if ferramenta_selecionada is not None:

        manutencao_aberta = (
            ferramenta_selecionada.manutencoes.filter(
                concluida_em__isnull=True
            ).first()
        )

    # --------------------------------------------------------
    # URLS DE EXPORTACAO
    # --------------------------------------------------------

    parametros_exportacao = request.GET.copy()

    parametros_exportacao.pop(
        "pagina",
        None,
    )

    parametros_exportacao["exportar"] = "csv"

    url_exportacao = (
        f"{reverse('scanner')}?"
        f"{parametros_exportacao.urlencode()}"
    )

    url_exportacao_movimentacoes = (
        f"{reverse('scanner')}?"
        f"{urlencode({'exportar': 'movimentacoes'})}"
    )

    url_exportacao_manutencoes = (
        f"{reverse('scanner')}?"
        f"{urlencode({'exportar': 'manutencoes'})}"
    )

    # --------------------------------------------------------
    # HISTORICOS
    # --------------------------------------------------------

    movimentacoes_recentes = (
        Movimentacao.objects.filter(
            data_retirada__gte=data_limite
        )
        .select_related(
            "ferramenta",
            "registrado_por",
            "devolvido_por",
        )
        .order_by("-data_retirada")[:50]
    )

    manutencoes_recentes = (
        Manutencao.objects.filter(
            registrada_em__gte=data_limite
        )
        .select_related(
            "ferramenta",
            "registrada_por",
            "liberada_por",
        )
        .order_by("-registrada_em")[:50]
    )

    # --------------------------------------------------------
    # CONTEXTO DO TEMPLATE
    # --------------------------------------------------------

    contexto = {
        "colaborador_identificado": colaborador_identificado,
        "identificacao_qr_concluida": identificacao_qr_concluida,
        "ferramenta": ferramenta_selecionada,
        "manutencao_aberta": manutencao_aberta,
        "ferramentas": pagina.object_list,
        "pagina": pagina,
        "busca": busca,
        "situacao_filtro": situacao_filtro,
        "categoria_filtro": categoria_filtro,

        "categorias": (
            Ferramenta.objects.order_by("categoria")
            .values_list(
                "categoria",
                flat=True,
            )
            .distinct()
        ),

        "situacoes": Ferramenta.SITUACAO_CHOICES,

        "total_ferramentas": sum(contagens.values()),

        "disponiveis": contagens.get("DISPONIVEL", 0),
        "emprestadas": contagens.get("EMPRESTADA", 0),
        "em_manutencao": contagens.get("MANUTENCAO", 0),
        "baixadas": contagens.get("BAIXADA", 0),

        "movimentacoes_recentes": movimentacoes_recentes,
        "manutencoes_recentes": manutencoes_recentes,

        "url_exportacao": url_exportacao,
        "url_exportacao_movimentacoes": url_exportacao_movimentacoes,
        "url_exportacao_manutencoes": url_exportacao_manutencoes,

        "url_etiquetas_lote": reverse("etiquetas_lote"),

        "pode_movimentar": usuario_pode_movimentar(request.user),
    }

    return render(
        request,
        "equipamentos/scanner.html",
        contexto,
    )

    # --------------------------------------------------------
    # EXPORTACOES
    # --------------------------------------------------------

    exportar = request.GET.get("exportar", "")

    if exportar == "csv":

        return exportar_inventario_csv(ferramentas)

    if exportar == "movimentacoes":

        movimentacoes = (
            Movimentacao.objects.filter(data_retirada__gte=data_limite)
            .select_related(
                "ferramenta",
                "registrado_por",
                "devolvido_por",
            )
            .order_by("-data_retirada")
        )

        return exportar_movimentacoes_csv(movimentacoes)

    if exportar == "manutencoes":

        manutencoes = (
            Manutencao.objects.filter(registrada_em__gte=data_limite)
            .select_related(
                "ferramenta",
                "registrada_por",
                "liberada_por",
            )
            .order_by("-registrada_em")
        )

        return exportar_manutencoes_csv(manutencoes)

        # --------------------------------------------------------
    # CONSULTA POR CODIGO E IDENTIFICACAO DO COLABORADOR
    # --------------------------------------------------------

    codigo = request.GET.get("codigo", "").strip()

    identificador_qr = request.GET.get(
        "identificador_qr",
        "",
    ).strip()

    colaborador_identificado = None

    if identificador_qr:

        try:

            identificador_uuid = UUID(identificador_qr)

        except (ValueError, TypeError, AttributeError):

            messages.error(
                request,
                "Identificador do colaborador inválido.",
            )

        else:

            colaborador_identificado = Colaborador.objects.filter(
                identificador_qr=identificador_uuid,
            ).first()

            if colaborador_identificado is None:

                messages.error(
                    request,
                    "Colaborador não encontrado. Faça a leitura novamente.",
                )

    ferramenta_selecionada = None

    if codigo:

        ferramenta_selecionada = Ferramenta.objects.filter(
            codigo_identificacao=codigo
        ).first()

        if ferramenta_selecionada is None:

            messages.error(
                request,
                f'Ferramenta com código "{codigo}" não encontrada.',
            )
    # --------------------------------------------------------
    # INDICADORES
    # --------------------------------------------------------

    contagens = {
        item["situacao"]: item["total"]
        for item in (Ferramenta.objects.values("situacao").annotate(total=Count("pk")))
    }

    # --------------------------------------------------------
    # PAGINACAO
    # --------------------------------------------------------

    pagina = Paginator(
        ferramentas,
        25,
    ).get_page(request.GET.get("pagina"))

    # --------------------------------------------------------
    # MANUTENCAO ABERTA
    # --------------------------------------------------------

    manutencao_aberta = None

    if ferramenta_selecionada is not None:

        manutencao_aberta = ferramenta_selecionada.manutencoes.filter(
            concluida_em__isnull=True
        ).first()

    # --------------------------------------------------------
    # URLS DE EXPORTACAO
    # --------------------------------------------------------

    parametros_exportacao = request.GET.copy()

    parametros_exportacao.pop(
        "pagina",
        None,
    )

    parametros_exportacao["exportar"] = "csv"

    url_exportacao = f"{reverse('scanner')}?" f"{parametros_exportacao.urlencode()}"

    url_exportacao_movimentacoes = (
        f"{reverse('scanner')}?" f"{urlencode({'exportar': 'movimentacoes'})}"
    )

    url_exportacao_manutencoes = (
        f"{reverse('scanner')}?" f"{urlencode({'exportar': 'manutencoes'})}"
    )

    # --------------------------------------------------------
    # HISTORICOS
    # --------------------------------------------------------

    movimentacoes_recentes = (
        Movimentacao.objects.filter(data_retirada__gte=data_limite)
        .select_related(
            "ferramenta",
            "registrado_por",
            "devolvido_por",
        )
        .order_by("-data_retirada")[:50]
    )

    manutencoes_recentes = (
        Manutencao.objects.filter(registrada_em__gte=data_limite)
        .select_related(
            "ferramenta",
            "registrada_por",
            "liberada_por",
        )
        .order_by("-registrada_em")[:50]
    )

    # --------------------------------------------------------
    # CONTEXTO DO TEMPLATE
    # --------------------------------------------------------

    contexto = {
        "colaborador_identificado": colaborador_identificado,
        "ferramenta": ferramenta_selecionada,
        "manutencao_aberta": manutencao_aberta,
        "ferramentas": pagina.object_list,
        "pagina": pagina,
        "busca": busca,
        "situacao_filtro": situacao_filtro,
        "categoria_filtro": categoria_filtro,
        "categorias": (
            Ferramenta.objects.order_by("categoria")
            .values_list(
                "categoria",
                flat=True,
            )
            .distinct()
        ),
        "situacoes": (Ferramenta.SITUACAO_CHOICES),
        "total_ferramentas": sum(contagens.values()),
        "disponiveis": contagens.get(
            "DISPONIVEL",
            0,
        ),
        "emprestadas": contagens.get(
            "EMPRESTADA",
            0,
        ),
        "em_manutencao": contagens.get(
            "MANUTENCAO",
            0,
        ),
        "baixadas": contagens.get(
            "BAIXADA",
            0,
        ),
        "movimentacoes_recentes": (movimentacoes_recentes),
        "manutencoes_recentes": (manutencoes_recentes),
        "url_exportacao": url_exportacao,
        "url_exportacao_movimentacoes": (url_exportacao_movimentacoes),
        "url_exportacao_manutencoes": (url_exportacao_manutencoes),
        "url_etiquetas_lote": reverse("etiquetas_lote"),
        "pode_movimentar": (usuario_pode_movimentar(request.user)),
    }

    return render(
        request,
        "equipamentos/scanner.html",
        contexto,
    )


# ============================================================
# PERMISSOES DE COLABORADORES
# ============================================================


def usuario_pode_gerenciar_colaboradores(usuario, permissao):
    """
    Verifica as permissões de gerenciamento de colaboradores.
    Superusuários possuem acesso completo.
    """

    return (
        usuario.is_authenticated
        and usuario.is_active
        and (
            usuario.is_superuser
            or usuario.has_perm(f"equipamentos.{permissao}_colaborador")
        )
    )


# ============================================================
# LISTAGEM DE COLABORADORES
# ============================================================


@login_required
@require_GET
def colaboradores_lista_view(request):

    if not usuario_pode_gerenciar_colaboradores(
        request.user,
        "view",
    ):
        return HttpResponseForbidden(
            "Você não possui permissão para visualizar colaboradores."
        )

    busca = request.GET.get("q", "").strip()

    colaboradores = Colaborador.objects.all()

    if busca:
        colaboradores = colaboradores.filter(
            Q(nome__icontains=busca) | Q(matricula__icontains=busca)
        )

    colaboradores = colaboradores.order_by("nome")

    pagina = Paginator(
        colaboradores,
        25,
    ).get_page(request.GET.get("pagina"))

    return render(
        request,
        "equipamentos/colaboradores/lista.html",
        {
            "colaboradores": pagina.object_list,
            "pagina": pagina,
            "busca": busca,
            "total_colaboradores": colaboradores.count(),
            "pode_adicionar": (
                usuario_pode_gerenciar_colaboradores(
                    request.user,
                    "add",
                )
            ),
        },
    )


# ============================================================
# CADASTRO DE COLABORADOR
# ============================================================


@login_required
@require_http_methods(["GET", "POST"])
def colaborador_criar_view(request):

    if not usuario_pode_gerenciar_colaboradores(
        request.user,
        "add",
    ):
        return HttpResponseForbidden(
            "Você não possui permissão para cadastrar colaboradores."
        )

    if request.method == "POST":
        formulario = ColaboradorForm(request.POST)

        if formulario.is_valid():

            colaborador = formulario.save()

            messages.success(
                request,
                f"Colaborador {colaborador.nome} cadastrado com sucesso. "
                "O QR Code foi gerado automaticamente.",
            )

            return redirect(
                "colaborador_detalhe",
                colaborador_id=colaborador.pk,
            )

        messages.error(
            request,
            "Não foi possível cadastrar. Revise os dados informados.",
        )

    else:
        formulario = ColaboradorForm()

    return render(
        request,
        "equipamentos/colaboradores/formulario.html",
        {
            "formulario": formulario,
            "titulo": "Cadastrar colaborador",
            "acao": "Cadastrar",
        },
    )


# ============================================================
# DETALHES DO COLABORADOR E QR CODE
# ============================================================


@login_required
@require_GET
def colaborador_detalhe_view(request, colaborador_id):

    if not usuario_pode_gerenciar_colaboradores(
        request.user,
        "view",
    ):
        return HttpResponseForbidden(
            "Você não possui permissão para visualizar colaboradores."
        )

    colaborador = get_object_or_404(
        Colaborador,
        pk=colaborador_id,
    )

    movimentacoes = (
        Movimentacao.objects.filter(colaborador_cadastrado=colaborador)
        .select_related("ferramenta")
        .order_by("-data_retirada")[:20]
    )

    return render(
        request,
        "equipamentos/colaboradores/detalhe.html",
        {
            "colaborador": colaborador,
            "movimentacoes": movimentacoes,
            "pode_editar": (
                usuario_pode_gerenciar_colaboradores(
                    request.user,
                    "change",
                )
            ),
        },
    )


# ============================================================
# EDICAO DE COLABORADOR
# ============================================================


@login_required
@require_http_methods(["GET", "POST"])
def colaborador_editar_view(request, colaborador_id):

    if not usuario_pode_gerenciar_colaboradores(
        request.user,
        "change",
    ):
        return HttpResponseForbidden(
            "Você não possui permissão para editar colaboradores."
        )

    colaborador = get_object_or_404(
        Colaborador,
        pk=colaborador_id,
    )

    if request.method == "POST":

        formulario = ColaboradorForm(
            request.POST,
            instance=colaborador,
        )

        if formulario.is_valid():

            colaborador = formulario.save()

            messages.success(
                request,
                "Cadastro do colaborador atualizado com sucesso.",
            )

            return redirect(
                "colaborador_detalhe",
                colaborador_id=colaborador.pk,
            )

        messages.error(
            request,
            "Não foi possível atualizar. Revise os dados informados.",
        )

    else:
        formulario = ColaboradorForm(
            instance=colaborador,
        )

    return render(
        request,
        "equipamentos/colaboradores/formulario.html",
        {
            "formulario": formulario,
            "colaborador": colaborador,
            "titulo": "Editar colaborador",
            "acao": "Salvar alterações",
        },
    )


# ============================================================
# EXCLUSAO DE COLABORADOR
# ============================================================


@login_required
@require_http_methods(["POST"])
def colaborador_excluir_view(request, colaborador_id):

    if not usuario_pode_gerenciar_colaboradores(
        request.user,
        "delete",
    ):
        return HttpResponseForbidden(
            "Você não possui permissão para excluir colaboradores."
        )

    colaborador = get_object_or_404(
        Colaborador,
        pk=colaborador_id,
    )

    nome = colaborador.nome

    # Guarda o arquivo para removê-lo após excluir o registro.
    arquivo_qr = colaborador.qr_code

    colaborador.delete()

    if arquivo_qr:
        arquivo_qr.storage.delete(arquivo_qr.name)

    messages.success(
        request,
        f"Cadastro de {nome} excluído com sucesso.",
    )

    return redirect("colaboradores_lista")


# ============================================================
# ETIQUETAS EM LOTE
# ============================================================


@login_required
@require_GET
def etiquetas_lote_view(request):

    folhas = []
    folha_atual = []
    total = 0

    ferramentas = Ferramenta.objects.order_by("codigo_identificacao")

    for ferramenta in ferramentas.iterator(chunk_size=100):

        folha_atual.append(ferramenta)

        total += 1

        if len(folha_atual) == 10:

            folhas.append(folha_atual)

            folha_atual = []

    if folha_atual:

        folhas.append(folha_atual)

    return render(
        request,
        "equipamentos/etiquetas_lote.html",
        {
            "folhas": folhas,
            "total_etiquetas": total,
        },
    )


# ============================================================
# FICHA DA FERRAMENTA
# ============================================================


@login_required
@require_GET
def ficha_ferramenta_view(
    request,
    ferramenta_id,
):

    ferramenta = Ferramenta.objects.filter(pk=ferramenta_id).first()

    if ferramenta is None:

        raise Http404("Ferramenta não encontrada.")

    manutencao_aberta = (
        ferramenta.manutencoes.filter(concluida_em__isnull=True)
        .select_related("registrada_por")
        .first()
    )

    movimentacoes = ferramenta.movimentacoes.select_related(
        "registrado_por",
        "devolvido_por",
    ).order_by("-data_retirada")[:10]

    manutencoes = ferramenta.manutencoes.select_related(
        "registrada_por",
        "liberada_por",
    ).order_by("-registrada_em")[:10]

    return render(
        request,
        "equipamentos/ficha_ferramenta.html",
        {
            "ferramenta": ferramenta,
            "manutencao_aberta": manutencao_aberta,
            "movimentacoes": movimentacoes,
            "manutencoes": manutencoes,
        },
    )


# ============================================================
# AUTENTICACAO DA API
# ============================================================


def exigir_token_api(view):

    @wraps(view)
    def _view(request, *args, **kwargs):

        token_configurado = getattr(
            settings,
            "ASSETTRACK_API_TOKEN",
            "",
        )

        if not token_configurado:

            return JsonResponse(
                {"erro": ("A API não está configurada.")},
                status=503,
            )

        autorizacao = request.headers.get(
            "Authorization",
            "",
        )

        esquema, separador, token_recebido = autorizacao.partition(" ")

        if (
            not separador
            or esquema.lower() != "bearer"
            or not secrets.compare_digest(
                str(token_configurado),
                token_recebido.strip(),
            )
        ):

            return JsonResponse(
                {"erro": ("Token de API inválido.")},
                status=401,
            )

        return view(
            request,
            *args,
            **kwargs,
        )

    return _view

# ============================================================
# API DE IDENTIFICACAO DE COLABORADORES POR QR CODE
# ============================================================


@login_required
@require_GET
def api_colaborador_qr(request):

    identificador = request.GET.get(
        "identificador",
        "",
    ).strip()

    if not identificador:

        return JsonResponse(
            {
                "encontrado": False,
                "erro": "Identificador do colaborador não informado.",
            },
            status=400,
        )

    try:

        identificador_uuid = UUID(identificador)

    except (ValueError, TypeError, AttributeError):

        return JsonResponse(
            {
                "encontrado": False,
                "erro": "Identificador do QR Code inválido.",
            },
            status=400,
        )

    colaborador = Colaborador.objects.filter(
        identificador_qr=identificador_uuid,
    ).only(
        "nome",
        "identificador_qr",
    ).first()

    if colaborador is None:

        return JsonResponse(
            {
                "encontrado": False,
                "erro": "Colaborador não encontrado.",
            },
            status=404,
        )

    resposta = JsonResponse(
        {
            "encontrado": True,
            "nome": colaborador.nome,
            "identificador": str(colaborador.identificador_qr),
        }
    )

    resposta["Cache-Control"] = "no-store"

    return resposta


# ============================================================
# API DE FERRAMENTAS
# ============================================================


@require_GET
@exigir_token_api
def api_ferramentas(request):

    ferramentas = list(
        Ferramenta.objects.values(
            "codigo_identificacao",
            "nome",
            "categoria",
            "numero_patrimonio",
            "localizacao",
            "responsavel",
            "situacao",
        ).order_by(
            "nome",
            "codigo_identificacao",
        )
    )

    resposta = JsonResponse(
        {
            "empresa": "CTG Brasil",
            "total": len(ferramentas),
            "ferramentas": ferramentas,
        }
    )

    resposta["Cache-Control"] = "no-store"

    return resposta
