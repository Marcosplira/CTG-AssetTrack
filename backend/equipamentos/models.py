from io import BytesIO

import qrcode

from django.core.files import File
from django.db import models
from django.utils.text import slugify


class Ferramenta(models.Model):
    SITUACAO_CHOICES = [
        ('DISPONIVEL', 'Disponível'),
        ('EMPRESTADA', 'Emprestada'),
        ('MANUTENCAO', 'Em Manutenção'),
        ('BAIXADA', 'Baixada'),
    ]

    codigo_identificacao = models.CharField(max_length=50, unique=True, verbose_name="Código de Identificação")
    nome = models.CharField(max_length=100, verbose_name="Nome da Ferramenta")
    categoria = models.CharField(max_length=50, verbose_name="Categoria")
    marca_modelo = models.CharField(max_length=100, verbose_name="Marca e Modelo")
    numero_patrimonio = models.CharField(max_length=50, unique=True, verbose_name="Número de Patrimônio")
    estado_conservacao = models.CharField(max_length=50, verbose_name="Estado de Conservação")
    localizacao = models.CharField(max_length=100, verbose_name="Localização / Setor")
    responsavel = models.CharField(max_length=100, blank=True, null=True, verbose_name="Responsável Atual")
    situacao = models.CharField(
        max_length=20,
        choices=SITUACAO_CHOICES,
        default='DISPONIVEL',
        verbose_name="Situação",
    )
    qr_code = models.ImageField(upload_to='qrcodes/', blank=True, null=True, verbose_name="QR Code")

    def __str__(self):
        return f"{self.codigo_identificacao} - {self.nome}"

    def save(self, *args, **kwargs):
        campos_qr = ('codigo_identificacao', 'nome', 'numero_patrimonio')
        update_fields = kwargs.get('update_fields')
        campos_atualizados = set(update_fields) if update_fields is not None else None
        registro_anterior = None
        if self.pk:
            registro_anterior = type(self).objects.filter(pk=self.pk).values(
                *campos_qr, 'qr_code'
            ).first()

        dados_alterados = registro_anterior and any(
            registro_anterior[campo] != getattr(self, campo)
            for campo in campos_qr
            if campos_atualizados is None or campo in campos_atualizados
        )
        precisa_gerar_qr = not self.qr_code or dados_alterados
        nome_qr_anterior = registro_anterior['qr_code'] if registro_anterior else ''

        if precisa_gerar_qr:
            dados_qr = (
                f"CTG BRASIL | ID: {self.codigo_identificacao} | "
                f"Item: {self.nome} | Patrimônio: {self.numero_patrimonio}"
            )
            qr_img = qrcode.make(dados_qr)
            buffer = BytesIO()
            qr_img.save(buffer, format='PNG')
            identificador_seguro = slugify(self.codigo_identificacao) or 'ferramenta'
            self.qr_code.save(f'qr_{identificador_seguro}.png', File(buffer), save=False)

            if campos_atualizados is not None:
                kwargs['update_fields'] = campos_atualizados | {'qr_code'}

        super().save(*args, **kwargs)
        if nome_qr_anterior and nome_qr_anterior != self.qr_code.name:
            self.qr_code.storage.delete(nome_qr_anterior)


class Movimentacao(models.Model):
    ferramenta = models.ForeignKey(
        Ferramenta,
        on_delete=models.CASCADE,
        related_name='movimentacoes',
    )
    colaborador = models.CharField(max_length=100, verbose_name="Colaborador que Retirou")
    setor_destino = models.CharField(max_length=100, verbose_name="Setor CTG Brasil")
    data_retirada = models.DateTimeField(auto_now_add=True, verbose_name="Data/Hora de Retirada")
    data_devolucao = models.DateTimeField(blank=True, null=True, verbose_name="Data/Hora de Devolução")
    observacao = models.TextField(blank=True, null=True, verbose_name="Observações")

    def __str__(self):
        return f"{self.ferramenta.nome} - {self.colaborador}"
