from django.contrib import admin
from .models import Ferramenta, Movimentacao

@admin.register(Ferramenta)
class FerramentaAdmin(admin.ModelAdmin):
    list_display = ('codigo_identificacao', 'nome', 'categoria', 'numero_patrimonio', 'localizacao', 'situacao')
    search_fields = ('codigo_identificacao', 'nome', 'numero_patrimonio')
    list_filter = ('situacao', 'categoria', 'localizacao')

@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = ('ferramenta', 'colaborador', 'setor_destino', 'data_retirada', 'data_devolucao')
    list_filter = ('setor_destino', 'data_retirada')


