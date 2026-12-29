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
