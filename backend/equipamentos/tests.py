import tempfile

from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.test import Client, TestCase, override_settings

from .models import Ferramenta, Movimentacao


class AssetTrackTestCase(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)

        self.client.force_login(
            get_user_model().objects.create_user(username='operador', password='senha-teste')
        )
        self.ferramenta = Ferramenta.objects.create(
            codigo_identificacao='FUR-01',
            nome='Furadeira',
            categoria='Elétrica',
            marca_modelo='Modelo de teste',
            numero_patrimonio='PAT-001',
            estado_conservacao='Bom',
            localizacao='Almoxarifado Central',
        )


class ScannerViewTests(AssetTrackTestCase):
    def test_scanner_requires_login(self):
        response = Client().get('/painel/')

        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response['Location'])

    def test_public_home_and_documentation_are_available(self):
        client = Client()

        inicio = client.get('/')
        documentacao = client.get('/documentacao/')

        self.assertEqual(inicio.status_code, 200)
        self.assertContains(inicio, 'Controle de ativos')
        self.assertContains(inicio, 'Assistente virtual demonstrativo')
        self.assertContains(inicio, 'equipamentos/images/ctg-brasil-emblema.jpg')
        self.assertContains(inicio, 'equipamentos/images/ctg-brasil-logo-horizontal.jpg')
        self.assertContains(inicio, 'https://www.ctgbr.com.br/relatorioanual2025/')
        self.assertContains(inicio, 'https://www.instagram.com/ctgbrasil/')
        self.assertEqual(documentacao.status_code, 200)
        self.assertContains(documentacao, 'Conheça o sistema')
        self.assertContains(documentacao, 'equipamentos/images/ctg-brasil-logo-horizontal.jpg')
        self.assertContains(documentacao, 'filtro rápido de situação')
        self.assertContains(documentacao, '80 × 50 mm')

    def test_dashboard_search_and_status_filter(self):
        response = self.client.get('/painel/?q=fur&situacao=DISPONIVEL')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'FUR-01')
        self.assertEqual(response.context['total_ferramentas'], 1)
        self.assertEqual(response.context['disponiveis'], 1)

        response = self.client.get('/painel/?situacao=EMPRESTADA')
        self.assertEqual(response.context['pagina'].paginator.count, 0)

    def test_dashboard_quick_filters_and_printable_label_are_available(self):
        response = self.client.get('/painel/?codigo=FUR-01')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-quick-filter="EMPRESTADA"')
        self.assertContains(response, 'data-quick-filter="MANUTENCAO"')
        self.assertContains(response, 'data-asset-row data-situacao="DISPONIVEL"')
        self.assertContains(response, 'Imprimir etiqueta')
        self.assertContains(response, 'Código: FUR-01')
        self.assertContains(response, 'Patrimônio: PAT-001')

    def test_checkout_and_return_update_inventory_and_history(self):
        retirada = self.client.post('/painel/', {
            'acao': 'retirar',
            'ferramenta_id': self.ferramenta.pk,
            'colaborador': '  Ana Silva  ',
            'setor': 'Manutenção',
        })

        self.assertEqual(retirada.status_code, 302)
        self.ferramenta.refresh_from_db()
        self.assertEqual(self.ferramenta.situacao, 'EMPRESTADA')
        self.assertEqual(self.ferramenta.responsavel, 'Ana Silva')
        movimentacao = Movimentacao.objects.get(ferramenta=self.ferramenta)
        self.assertEqual(movimentacao.setor_destino, 'Manutenção')
        self.assertIsNone(movimentacao.data_devolucao)

        devolucao = self.client.post('/painel/', {
            'acao': 'devolver',
            'ferramenta_id': self.ferramenta.pk,
        })

        self.assertEqual(devolucao.status_code, 302)
        self.ferramenta.refresh_from_db()
        movimentacao.refresh_from_db()
        self.assertEqual(self.ferramenta.situacao, 'DISPONIVEL')
        self.assertEqual(self.ferramenta.localizacao, 'Almoxarifado Central')
        self.assertIsNotNone(movimentacao.data_devolucao)

    def test_invalid_checkout_does_not_create_movement(self):
        response = self.client.post('/painel/', {
            'acao': 'retirar',
            'ferramenta_id': self.ferramenta.pk,
            'colaborador': '   ',
            'setor': 'Manutenção',
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Movimentacao.objects.count(), 0)
        self.ferramenta.refresh_from_db()
        self.assertEqual(self.ferramenta.situacao, 'DISPONIVEL')

    def test_csv_export_escapes_spreadsheet_formulas(self):
        self.ferramenta.nome = '=1+1'
        self.ferramenta.save(update_fields=('nome',))

        response = self.client.get('/painel/?exportar=csv')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn(",'=1+1,", response.content.decode('utf-8-sig'))

    def test_api_requires_bearer_token(self):
        client = Client()
        with self.settings(ASSETTRACK_API_TOKEN='token-de-teste'):
            unauthorized = client.get('/api/ferramentas/')
            authorized = client.get(
                '/api/ferramentas/',
                HTTP_AUTHORIZATION='Bearer token-de-teste',
            )

        self.assertEqual(unauthorized.status_code, 401)
        self.assertEqual(authorized.status_code, 200)
        self.assertEqual(authorized.json()['total'], 1)

    def test_qr_code_is_not_regenerated_for_status_updates(self):
        nome_qr = self.ferramenta.qr_code.name

        self.ferramenta.situacao = 'EMPRESTADA'
        self.ferramenta.save(update_fields=('situacao',))

        self.assertEqual(self.ferramenta.qr_code.name, nome_qr)
        self.assertTrue(default_storage.exists(nome_qr))

    def test_qr_code_is_regenerated_when_identifying_data_changes(self):
        nome_qr_anterior = self.ferramenta.qr_code.name
        self.ferramenta.nome = 'Furadeira revisada'
        self.ferramenta.save(update_fields=('nome',))

        self.assertNotEqual(self.ferramenta.qr_code.name, nome_qr_anterior)
        self.assertTrue(default_storage.exists(self.ferramenta.qr_code.name))
        self.assertFalse(default_storage.exists(nome_qr_anterior))
