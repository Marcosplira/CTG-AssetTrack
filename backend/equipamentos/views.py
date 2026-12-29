import csv
import secrets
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

from .forms import RetiradaForm
from .models import Ferramenta, Movimentacao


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


def exportar_inventario_csv(ferramentas):
    resposta = HttpResponse(content_type='text/csv; charset=utf-8')
    resposta['Content-Disposition'] = 'attachment; filename="inventario-ctg-assettrack.csv"'
    resposta.write('\ufeff')
    escritor = csv.writer(resposta)
    escritor.writerow([
        'Código', 'Ferramenta', 'Categoria', 'Patrimônio',
        'Localização', 'Responsável', 'Situação',
    ])
    for ferramenta in ferramentas:
        escritor.writerow([
            valor_csv_seguro(ferramenta.codigo_identificacao),
            valor_csv_seguro(ferramenta.nome),
            valor_csv_seguro(ferramenta.categoria),
            valor_csv_seguro(ferramenta.numero_patrimonio),
            valor_csv_seguro(ferramenta.localizacao),
            valor_csv_seguro(ferramenta.responsavel),
            valor_csv_seguro(ferramenta.get_situacao_display()),
        ])
    return resposta


def processar_movimentacao(request):
    acao = request.POST.get('acao', '')
    ferramenta_id = request.POST.get('ferramenta_id')

    if acao == 'retirar':
        formulario = RetiradaForm(request.POST)
        if not formulario.is_valid():
            messages.error(request, 'Informe um colaborador e um setor válidos.')
            return redirect('scanner')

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
                )
                ferramenta.situacao = 'EMPRESTADA'
                ferramenta.responsavel = colaborador
                ferramenta.localizacao = setor
                ferramenta.save(update_fields=('situacao', 'responsavel', 'localizacao'))
                messages.success(
                    request,
                    f'Retirada registrada para {colaborador} ({setor}).',
                )
        return redirect(
            f"{reverse('scanner')}?{urlencode({'codigo': ferramenta.codigo_identificacao})}"
        )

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
                    movimentacao.save(update_fields=('data_devolucao',))
                    ferramenta.situacao = 'DISPONIVEL'
                    ferramenta.responsavel = 'Almoxarifado'
                    ferramenta.localizacao = 'Almoxarifado Central'
                    ferramenta.save(
                        update_fields=('situacao', 'responsavel', 'localizacao')
                    )
                    messages.success(request, 'Devolução registrada com sucesso.')
        return redirect(
            f"{reverse('scanner')}?{urlencode({'codigo': ferramenta.codigo_identificacao})}"
        )

    messages.error(request, 'Ação inválida. Atualize a página e tente novamente.')
    return redirect('scanner')


@login_required
@require_http_methods(['GET', 'POST'])
def scanner_view(request):
    if request.method == 'POST':
        return processar_movimentacao(request)

    busca = request.GET.get('q', '').strip()
    situacao_filtro = request.GET.get('situacao', '').strip()
    categoria_filtro = request.GET.get('categoria', '').strip()
    ferramentas = filtrar_ferramentas(request)

    if request.GET.get('exportar') == 'csv':
        return exportar_inventario_csv(ferramentas)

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

    return render(request, 'equipamentos/scanner.html', {
        'ferramenta': ferramenta_selecionada,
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
        'movimentacoes_recentes': Movimentacao.objects.select_related('ferramenta')
            .order_by('-data_retirada')[:8],
        'url_exportacao': f"{reverse('scanner')}?{parametros_exportacao.urlencode()}",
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

