
from django.contrib import admin
from .models import Ferramenta, Colaborador, Manutencao, Movimentacao


@admin.register(Ferramenta)
class FerramentaAdmin(admin.ModelAdmin):
    list_display = (
        'codigo_identificacao',
        'nome',
        'categoria',
        'numero_patrimonio',
        'localizacao',
        'situacao',
    )
    search_fields = (
        'codigo_identificacao',
        'nome',
        'numero_patrimonio',
    )
    list_filter = ('situacao', 'categoria', 'localizacao')


@admin.register(Colaborador)
class ColaboradorAdmin(admin.ModelAdmin):
    list_display = ('nome', 'matricula')
    search_fields = ('nome', 'matricula')
    readonly_fields = ('identificador_qr', 'qr_code')


@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = (
        'ferramenta',
        'colaborador',
        'colaborador_cadastrado',
        'setor_destino',
        'data_retirada',
        'data_devolucao',
        'registrado_por',
        'devolvido_por',
    )
    list_filter = ('setor_destino', 'data_retirada')
    search_fields = (
        'colaborador',
        'colaborador_cadastrado__nome',
        'ferramenta__nome',
    )


@admin.register(Manutencao)
class ManutencaoAdmin(admin.ModelAdmin):
    list_display = (
        'ferramenta',
        'registrada_em',
        'registrada_por',
        'concluida_em',
        'liberada_por',
    )
    list_filter = ('registrada_em', 'concluida_em')
    search_fields = (
        'ferramenta__codigo_identificacao',
        'ferramenta__nome',
        'descricao_defeito',
    )
