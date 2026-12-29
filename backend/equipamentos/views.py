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
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from .forms import LiberacaoManutencaoForm, ManutencaoForm, RetiradaForm
from .models import Ferramenta, Manutencao, Movimentacao


def inicio_view(request):
    return render(request, 'equipamentos/inicio.html')


def documentacao_view(request):
    return render(request, 'equipamentos/documentacao.html')


def filtrar_ferramentas(request):
    ferramentas = Ferramenta.objects.all()
    busca = request.GET.get('q', '').strip()
    situacao = request.GET.get('situacao', '').strip()
    categoria = request.GET.get('categoria', '').strip()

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

    return ferramentas.order_by('nome', 'codigo_identificacao')


def valor_csv_seguro(valor):
    texto = '' if valor is None else str(valor)
    if texto.lstrip().startswith(('=', '+', '-', '@')):
        return f"'{texto}"
    return texto


def obter_ferramenta_bloqueada(ferramenta_id):
    try:
        return Ferramenta.objects.select_for_update().get(pk=ferramenta_id)
    except (Ferramenta.DoesNotExist, TypeError, ValueError) as erro:
        raise Http404('Ferramenta não encontrada.') from erro


def redirecionar_para_ferramenta(codigo):
    if not codigo:
        return redirect('scanner')
    return redirect(f"{reverse('scanner')}?{urlencode({'codigo': codigo})}")


def formatar_data_csv(data):
    if data is None:
        return ''
    return timezone.localtime(data).strftime('%d/%m/%Y %H:%M')


def criar_resposta_csv(nome_arquivo, cabecalhos, linhas):
    resposta = HttpResponse(content_type='text/csv; charset=utf-8')
    resposta['Content-Disposition'] = f'attachment; filename="{nome_arquivo}"'
    resposta.write('\ufeff')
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
        'inventario-ctg-assettrack.csv',
        [
            'Código', 'Ferramenta', 'Categoria', 'Patrimônio',
            'Localização', 'Responsável', 'Situação',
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
            (
                movimentacao.devolvido_por.get_full_name()
                or movimentacao.devolvido_por.get_username()
                if movimentacao.devolvido_por else ''
            ),
            (
                movimentacao.registrado_por.get_full_name()
                or movimentacao.registrado_por.get_username()
                if movimentacao.registrado_por else 'Registro legado'
            ),
        )
        for movimentacao in movimentacoes
    )
    return criar_resposta_csv(
        'movimentacoes-ctg-assettrack-30-dias.csv',
        [
            'Código', 'Ferramenta', 'Patrimônio', 'Colaborador',
            'Setor de destino', 'Retirada', 'Devolução', 'Devolvido por',
            'Registrado por',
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
            (
                manutencao.registrada_por.get_full_name()
                or manutencao.registrada_por.get_username()
                if manutencao.registrada_por else 'Registro legado'
            ),
            formatar_data_csv(manutencao.concluida_em),
            (
                manutencao.liberada_por.get_full_name()
                or manutencao.liberada_por.get_username()
                if manutencao.liberada_por else ''
            ),
            manutencao.observacao_conclusao,
        )
        for manutencao in manutencoes
    )
    return criar_resposta_csv(
        'manutencoes-ctg-assettrack-30-dias.csv',
        [
            'Código', 'Ferramenta', 'Patrimônio', 'Defeito ou motivo',
            'Enviada em', 'Registrada por', 'Concluída em',
            'Liberada por', 'Serviço realizado',
        ],
        linhas,
    )


def processar_movimentacao(request):
    acao = request.POST.get('acao', '')
    ferramenta_id = request.POST.get('ferramenta_id')
    codigo = request.POST.get('codigo', '').strip()

    if acao == 'retirar':
        formulario = RetiradaForm(request.POST)
        if not formulario.is_valid():
            messages.error(request, 'Informe um colaborador e um setor válidos.')
            return redirecionar_para_ferramenta(codigo)

        with transaction.atomic():
            ferramenta = obter_ferramenta_bloqueada(ferramenta_id)
            if ferramenta.situacao != 'DISPONIVEL':
                messages.error(request, 'Esta ferramenta não está disponível para retirada.')
            else:
                colaborador = formulario.cleaned_data['colaborador']
                setor = formulario.cleaned_data['setor']
                Movimentacao.objects.create(
                    ferramenta=ferramenta,
                    colaborador=colaborador,
                    setor_destino=setor,
                    registrado_por=request.user,
                )
                ferramenta.situacao = 'EMPRESTADA'
                ferramenta.responsavel = colaborador
                ferramenta.localizacao = setor
                ferramenta.save(update_fields=('situacao', 'responsavel', 'localizacao'))
                messages.success(
                    request,
                    f'Retirada registrada para {colaborador} ({setor}).',
                )
        return redirecionar_para_ferramenta(ferramenta.codigo_identificacao)

    if acao == 'devolver':
        with transaction.atomic():
            ferramenta = obter_ferramenta_bloqueada(ferramenta_id)
            if ferramenta.situacao != 'EMPRESTADA':
                messages.error(request, 'Esta ferramenta não está registrada como emprestada.')
            else:
                movimentacao = ferramenta.movimentacoes.filter(
                    data_devolucao__isnull=True
                ).order_by('-data_retirada').first()
                if movimentacao is None:
                    messages.error(
                        request,
                        'Não foi encontrada uma retirada em aberto para esta ferramenta.',
                    )
                else:
                    movimentacao.data_devolucao = timezone.now()
                    movimentacao.devolvido_por = request.user
                    movimentacao.save(update_fields=('data_devolucao', 'devolvido_por'))
                    ferramenta.situacao = 'DISPONIVEL'
                    ferramenta.responsavel = 'Almoxarifado'
                    ferramenta.localizacao = 'Almoxarifado Central'
                    ferramenta.save(
                        update_fields=('situacao', 'responsavel', 'localizacao')
                    )
                    messages.success(request, 'Devolução registrada com sucesso.')
        return redirecionar_para_ferramenta(ferramenta.codigo_identificacao)

    if acao == 'manutencao':
        formulario = ManutencaoForm(request.POST)
        if not formulario.is_valid():
            messages.error(request, 'Descreva o defeito ou o motivo da manutenção.')
            return redirecionar_para_ferramenta(codigo)

        with transaction.atomic():
            ferramenta = obter_ferramenta_bloqueada(ferramenta_id)
            manutencao_aberta = ferramenta.manutencoes.filter(
                concluida_em__isnull=True
            ).exists()
            if ferramenta.situacao != 'DISPONIVEL':
                messages.error(
                    request,
                    'Somente ferramentas disponíveis podem ser enviadas para manutenção.',
                )
            elif manutencao_aberta:
                messages.error(request, 'Já existe uma manutenção aberta para esta ferramenta.')
            else:
                Manutencao.objects.create(
                    ferramenta=ferramenta,
                    descricao_defeito=formulario.cleaned_data['descricao_defeito'],
                    registrada_por=request.user,
                )
                ferramenta.situacao = 'MANUTENCAO'
                ferramenta.save(update_fields=('situacao',))
                messages.success(
                    request,
                    'Ferramenta enviada para manutenção e bloqueada para retirada.',
                )
        return redirecionar_para_ferramenta(ferramenta.codigo_identificacao)

    if acao == 'liberar_manutencao':
        formulario = LiberacaoManutencaoForm(request.POST)
        if not formulario.is_valid():
            messages.error(request, 'Revise os dados da conclusão da manutenção.')
            return redirecionar_para_ferramenta(codigo)

        with transaction.atomic():
            ferramenta = obter_ferramenta_bloqueada(ferramenta_id)
            manutencao = ferramenta.manutencoes.select_for_update().filter(
                concluida_em__isnull=True
            ).order_by('-registrada_em').first()
            if ferramenta.situacao != 'MANUTENCAO':
                messages.error(request, 'Esta ferramenta não está em manutenção.')
            elif manutencao is None:
                messages.error(
                    request,
                    'Não há registro de manutenção aberto para liberar esta ferramenta.',
                )
            else:
                manutencao.concluida_em = timezone.now()
                manutencao.liberada_por = request.user
                manutencao.observacao_conclusao = formulario.cleaned_data[
                    'observacao_conclusao'
                ]
                manutencao.save(update_fields=(
                    'concluida_em',
                    'liberada_por',
                    'observacao_conclusao',
                ))
                ferramenta.situacao = 'DISPONIVEL'
                ferramenta.save(update_fields=('situacao',))
                messages.success(
                    request,
                    'Manutenção concluída. A ferramenta está disponível novamente.',
                )
        return redirecionar_para_ferramenta(ferramenta.codigo_identificacao)

    messages.error(request, 'Ação inválida. Atualize a página e tente novamente.')
    return redirecionar_para_ferramenta(codigo)


@login_required
@require_http_methods(['GET', 'POST'])
def scanner_view(request):
    if request.method == 'POST':
        return processar_movimentacao(request)

    busca = request.GET.get('q', '').strip()
    situacao_filtro = request.GET.get('situacao', '').strip()
    categoria_filtro = request.GET.get('categoria', '').strip()
    ferramentas = filtrar_ferramentas(request)
    data_limite = timezone.now() - timedelta(days=30)

    if request.GET.get('exportar') == 'csv':
        return exportar_inventario_csv(ferramentas)
    if request.GET.get('exportar') == 'movimentacoes':
        movimentacoes = Movimentacao.objects.filter(
            data_retirada__gte=data_limite
        ).select_related(
            'ferramenta', 'registrado_por', 'devolvido_por'
        ).order_by('-data_retirada')
        return exportar_movimentacoes_csv(movimentacoes)
    if request.GET.get('exportar') == 'manutencoes':
        manutencoes = Manutencao.objects.filter(
            registrada_em__gte=data_limite
        ).select_related(
            'ferramenta', 'registrada_por', 'liberada_por'
        ).order_by('-registrada_em')
        return exportar_manutencoes_csv(manutencoes)

    codigo = request.GET.get('codigo', '').strip()
    ferramenta_selecionada = None
    if codigo:
        ferramenta_selecionada = Ferramenta.objects.filter(
            codigo_identificacao=codigo
        ).first()
        if ferramenta_selecionada is None:
            messages.error(request, f'Ferramenta com código "{codigo}" não encontrada.')

    contagens = {
        item['situacao']: item['total']
        for item in Ferramenta.objects.values('situacao').annotate(total=Count('pk'))
    }
    parametros_exportacao = request.GET.copy()
    parametros_exportacao['exportar'] = 'csv'
    pagina = Paginator(ferramentas, 25).get_page(request.GET.get('pagina'))
    manutencao_aberta = None
    if ferramenta_selecionada is not None:
        manutencao_aberta = ferramenta_selecionada.manutencoes.filter(
            concluida_em__isnull=True
        ).first()

    return render(request, 'equipamentos/scanner.html', {
        'ferramenta': ferramenta_selecionada,
        'manutencao_aberta': manutencao_aberta,
        'ferramentas': pagina.object_list,
        'pagina': pagina,
        'busca': busca,
        'situacao_filtro': situacao_filtro,
        'categoria_filtro': categoria_filtro,
        'categorias': Ferramenta.objects.order_by('categoria')
            .values_list('categoria', flat=True).distinct(),
        'situacoes': Ferramenta.SITUACAO_CHOICES,
        'total_ferramentas': sum(contagens.values()),
        'disponiveis': contagens.get('DISPONIVEL', 0),
        'emprestadas': contagens.get('EMPRESTADA', 0),
        'em_manutencao': contagens.get('MANUTENCAO', 0),
        'baixadas': contagens.get('BAIXADA', 0),
        'movimentacoes_recentes': Movimentacao.objects.filter(
            data_retirada__gte=data_limite
        ).select_related('ferramenta', 'registrado_por', 'devolvido_por')
            .order_by('-data_retirada')[:50],
        'manutencoes_recentes': Manutencao.objects.filter(
            registrada_em__gte=data_limite
        ).select_related(
            'ferramenta', 'registrada_por', 'liberada_por'
        ).order_by('-registrada_em')[:50],
        'url_exportacao': f"{reverse('scanner')}?{parametros_exportacao.urlencode()}",
        'url_exportacao_movimentacoes': (
            f"{reverse('scanner')}?{urlencode({'exportar': 'movimentacoes'})}"
        ),
        'url_exportacao_manutencoes': (
            f"{reverse('scanner')}?{urlencode({'exportar': 'manutencoes'})}"
        ),
        'url_etiquetas_lote': reverse('etiquetas_lote'),
    })


@login_required
@require_GET
def etiquetas_lote_view(request):
    folhas = []
    folha_atual = []
    total = 0
    ferramentas = Ferramenta.objects.order_by('codigo_identificacao')

    for ferramenta in ferramentas.iterator(chunk_size=100):
        folha_atual.append(ferramenta)
        total += 1
        if len(folha_atual) == 10:
            folhas.append(folha_atual)
            folha_atual = []
    if folha_atual:
        folhas.append(folha_atual)

    return render(request, 'equipamentos/etiquetas_lote.html', {
        'folhas': folhas,
        'total_etiquetas': total,
    })


@login_required
@require_GET
def ficha_ferramenta_view(request, ferramenta_id):
    ferramenta = Ferramenta.objects.filter(pk=ferramenta_id).first()
    if ferramenta is None:
        raise Http404('Ferramenta não encontrada.')
    manutencao_aberta = ferramenta.manutencoes.filter(
        concluida_em__isnull=True
    ).select_related('registrada_por').first()
    return render(request, 'equipamentos/ficha_ferramenta.html', {
        'ferramenta': ferramenta,
        'manutencao_aberta': manutencao_aberta,
        'movimentacoes': ferramenta.movimentacoes.select_related(
            'registrado_por', 'devolvido_por'
        ).order_by('-data_retirada')[:10],
        'manutencoes': ferramenta.manutencoes.select_related(
            'registrada_por', 'liberada_por'
        ).order_by('-registrada_em')[:10],
    })


def exigir_token_api(view):
    @wraps(view)
    def _view(request, *args, **kwargs):
        token_configurado = settings.ASSETTRACK_API_TOKEN
        esquema, _, token_recebido = request.headers.get('Authorization', '').partition(' ')
        if not token_configurado:
            return JsonResponse({'erro': 'A API não está configurada.'}, status=503)
        if esquema.lower() != 'bearer' or not secrets.compare_digest(
            token_configurado, token_recebido
        ):
            return JsonResponse({'erro': 'Token de API inválido.'}, status=401)
        return view(request, *args, **kwargs)

    return _view


@require_GET
@exigir_token_api
def api_ferramentas(request):
    ferramentas = list(Ferramenta.objects.values(
        'codigo_identificacao', 'nome', 'categoria',
        'numero_patrimonio', 'localizacao', 'responsavel', 'situacao'
    ).order_by('nome', 'codigo_identificacao'))
    resposta = JsonResponse({
        'empresa': 'CTG Brasil',
        'total': len(ferramentas),
        'ferramentas': ferramentas,
    })
    resposta['Cache-Control'] = 'no-store'
    return resposta

