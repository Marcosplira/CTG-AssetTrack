from django import forms


class RetiradaForm(forms.Form):
    colaborador = forms.CharField(
        label='Colaborador',
        max_length=100,
        strip=True,
    )
    setor = forms.CharField(
        label='Setor de destino',
        max_length=100,
        strip=True,
    )


class ManutencaoForm(forms.Form):
    descricao_defeito = forms.CharField(
        label='Defeito ou motivo da manutenção',
        max_length=500,
        strip=True,
        widget=forms.Textarea(attrs={'rows': 3}),
    )


class LiberacaoManutencaoForm(forms.Form):
    observacao_conclusao = forms.CharField(
        label='Serviço realizado (opcional)',
        max_length=500,
        required=False,
        strip=True,
        widget=forms.Textarea(attrs={'rows': 2}),
    )
