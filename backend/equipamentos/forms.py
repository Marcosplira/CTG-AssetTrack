
from django import forms

from .models import Colaborador


class RetiradaForm(forms.Form):
    identificador_qr = forms.UUIDField(
        label='Identificador do colaborador',
        required=True,
        widget=forms.HiddenInput(),
        error_messages={
            'required': 'Identifique o colaborador pelo QR Code.',
            'invalid': 'O QR Code do colaborador é inválido.',
        },
    )

    setor = forms.CharField(
        label='Setor de destino',
        max_length=100,
        strip=True,
    )


class ColaboradorForm(forms.ModelForm):
    class Meta:
        model = Colaborador
        fields = ['nome', 'matricula']

        widgets = {
            'nome': forms.TextInput(attrs={
                'placeholder': 'Digite o nome completo',
                'autocomplete': 'name',
            }),
            'matricula': forms.TextInput(attrs={
                'placeholder': 'Digite a matrícula',
                'autocomplete': 'off',
            }),
        }

    def clean_nome(self):
        nome = self.cleaned_data['nome'].strip()

        if not nome:
            raise forms.ValidationError(
                'Informe o nome do colaborador.'
            )

        return nome

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula'].strip()

        if not matricula:
            raise forms.ValidationError(
                'Informe a matrícula do colaborador.'
            )

        return matricula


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
