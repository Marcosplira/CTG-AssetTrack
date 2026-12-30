
from io import BytesIO
import uuid

import qrcode

from django.conf import settings
from django.core.files import File
from django.db import models
from django.db.models import Q
from django.utils.text import slugify


class Ferramenta(models.Model):
    SITUACAO_CHOICES = [
        ('DISPONIVEL', 'Disponível'),
        ('EMPRESTADA', 'Emprestada'),
        ('MANUTENCAO', 'Em Manutenção'),
        ('BAIXADA', 'Baixada'),
    ]

    codigo_identificacao = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Código de Identificação",
    )
    nome = models.CharField(
        max_length=100,
        verbose_name="Nome da Ferramenta",
    )
    categoria = models.CharField(
        max_length=50,
        verbose_name="Categoria",
    )
    marca_modelo = models.CharField(
        max_length=100,
        verbose_name="Marca e Modelo",
    )
    numero_patrimonio = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Número de Patrimônio",
    )
    estado_conservacao = models.CharField(
        max_length=50,
        verbose_name="Estado de Conservação",
    )
    localizacao = models.CharField(
        max_length=100,
        verbose_name="Localização / Setor",
    )
    responsavel = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Responsável Atual",
    )
    situacao = models.CharField(
        max_length=20,
        choices=SITUACAO_CHOICES,
        default='DISPONIVEL',
        verbose_name="Situação",
    )
    qr_code = models.ImageField(
        upload_to='qrcodes/',
        blank=True,
        null=True,
        verbose_name="QR Code",
    )

    def __str__(self):
        return f"{self.codigo_identificacao} - {self.nome}"

    def save(self, *args, **kwargs):
        campos_qr = (
            'codigo_identificacao',
            'nome',
            'numero_patrimonio',
        )

        update_fields = kwargs.get('update_fields')
        campos_atualizados = (
            set(update_fields) if update_fields is not None else None
        )

        registro_anterior = None

        if self.pk:
            registro_anterior = type(self).objects.filter(
                pk=self.pk
            ).values(
                *campos_qr,
                'qr_code',
            ).first()

        dados_alterados = registro_anterior and any(
            registro_anterior[campo] != getattr(self, campo)
            for campo in campos_qr
            if (
                campos_atualizados is None
                or campo in campos_atualizados
            )
        )

        precisa_gerar_qr = not self.qr_code or dados_alterados

        nome_qr_anterior = (
            registro_anterior['qr_code']
            if registro_anterior
            else ''
        )

        if precisa_gerar_qr:
            dados_qr = (
                f"CTG BRASIL | ID: {self.codigo_identificacao} | "
                f"Item: {self.nome} | "
                f"Patrimônio: {self.numero_patrimonio}"
            )

            qr_img = qrcode.make(dados_qr)

            buffer = BytesIO()
            qr_img.save(buffer, format='PNG')

            identificador_seguro = (
                slugify(self.codigo_identificacao) or 'ferramenta'
            )

            self.qr_code.save(
                f'qr_{identificador_seguro}.png',
                File(buffer),
                save=False,
            )

            if campos_atualizados is not None:
                kwargs['update_fields'] = (
                    campos_atualizados | {'qr_code'}
                )

        super().save(*args, **kwargs)

        if (
            nome_qr_anterior
            and nome_qr_anterior != self.qr_code.name
        ):
            self.qr_code.storage.delete(nome_qr_anterior)


class Colaborador(models.Model):
    nome = models.CharField(
        max_length=100,
        verbose_name="Nome completo",
    )
    matricula = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Matrícula",
    )
    identificador_qr = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name="Identificador do QR Code",
    )
    qr_code = models.ImageField(
        upload_to='qrcodes/colaboradores/',
        blank=True,
        null=True,
        verbose_name="QR Code",
    )

    class Meta:
        ordering = ('nome',)
        verbose_name = "Colaborador"
        verbose_name_plural = "Colaboradores"

    def __str__(self):
        return f"{self.nome} - {self.matricula}"

    def save(self, *args, **kwargs):
        if not self.qr_code:
            dados_qr = f"COLABORADOR:{self.identificador_qr}"

            qr_img = qrcode.make(dados_qr)

            buffer = BytesIO()
            qr_img.save(buffer, format='PNG')

            self.qr_code.save(
                f'qr_colaborador_{self.identificador_qr}.png',
                File(buffer),
                save=False,
            )

            update_fields = kwargs.get('update_fields')

            if update_fields is not None:
                kwargs['update_fields'] = (
                    set(update_fields) | {'qr_code'}
                )

        super().save(*args, **kwargs)


class Movimentacao(models.Model):
    ferramenta = models.ForeignKey(
        Ferramenta,
        on_delete=models.CASCADE,
        related_name='movimentacoes',
    )

    # Campo textual preservado para compatibilidade com registros antigos.
    colaborador = models.CharField(
        max_length=100,
        verbose_name="Colaborador que Retirou",
    )

    # Novo relacionamento com o cadastro de colaboradores.
    colaborador_cadastrado = models.ForeignKey(
        Colaborador,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='movimentacoes',
        verbose_name="Colaborador cadastrado",
    )

    setor_destino = models.CharField(
        max_length=100,
        verbose_name="Setor CTG Brasil",
    )
    data_retirada = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Data/Hora de Retirada",
    )
    data_devolucao = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Data/Hora de Devolução",
    )
    observacao = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observações",
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='movimentacoes_registradas',
        verbose_name="Registrado por",
    )
    devolvido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='movimentacoes_devolvidas',
        verbose_name="Devolvido por",
    )

    def __str__(self):
        return f"{self.ferramenta.nome} - {self.colaborador}"


class Manutencao(models.Model):
    ferramenta = models.ForeignKey(
        Ferramenta,
        on_delete=models.CASCADE,
        related_name='manutencoes',
    )
    descricao_defeito = models.TextField(
        max_length=500,
        verbose_name="Defeito ou motivo",
    )
    registrada_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Enviada para manutenção em",
    )
    registrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='manutencoes_registradas',
        verbose_name="Registrada por",
    )
    concluida_em = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Concluída em",
    )
    liberada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='manutencoes_liberadas',
        verbose_name="Liberada por",
    )
    observacao_conclusao = models.TextField(
        blank=True,
        verbose_name="Serviço realizado",
    )

    class Meta:
        ordering = ('-registrada_em',)
        constraints = [
            models.UniqueConstraint(
                fields=('ferramenta',),
                condition=Q(concluida_em__isnull=True),
                name='uniq_open_maintenance_tool',
            ),
        ]

    def __str__(self):
        if self.registrada_em:
            return (
                f"{self.ferramenta.codigo_identificacao} - "
                f"{self.registrada_em:%d/%m/%Y}"
            )

        return (
            f"{self.ferramenta.codigo_identificacao} - "
            "Nova manutenção"
        )
