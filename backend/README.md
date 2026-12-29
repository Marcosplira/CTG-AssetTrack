# CTG AssetTrack

Aplicação web demonstrativa para cadastro, consulta e rastreabilidade de ferramentas e equipamentos. A interface combina leitura de QR Code, controle de retiradas/devoluções, indicadores do inventário e exportação CSV.

> **Nota:** projeto independente para demonstração e aprendizado. Não é um sistema oficial nem representa uma solução homologada pela CTG Brasil. Antes de usar dados ou infraestrutura corporativa, obtenha autorização da empresa e valide os requisitos de TI e segurança.

## Funcionalidades

- Cadastro de ferramentas e geração de QR Code pelo Django Admin.
- Pesquisa por código, nome, patrimônio, localização e responsável.
- Filtros por situação e categoria, com paginação, além de filtros rápidos sem recarregar a página atual.
- Resumo de itens disponíveis, emprestados, em manutenção e baixados.
- Impressão de etiqueta QR do ativo selecionado em formato compacto de 80 × 50 mm.
- Impressão em lote das etiquetas QR cadastradas, organizadas em folhas A4.
- Ficha imprimível por ativo com seus dados cadastrados, QR Code e históricos recentes.
- Registro autenticado de retiradas e devoluções, com identificação dos operadores de cada etapa.
- Fluxo de manutenção com motivo, responsável pelo registro, conclusão e liberação auditada.
- Alertas visuais, histórico recente de movimentações e manutenções e exportação CSV.
- Exportação CSV do inventário filtrado e de relatórios dos últimos 30 dias, com proteção contra fórmulas de planilha.
- API JSON protegida por token Bearer para integração com Node.js/TypeScript.
- Página pública de apresentação e documentação navegável do sistema.
- Identidade visual com os logos fornecidos e links para os canais públicos da CTG Brasil.
- Assistente demonstrativo de perguntas frequentes, executado localmente sem enviar mensagens ou dados a provedores externos.
- Configuração por variáveis de ambiente para desenvolvimento, PostgreSQL e deploy.

## Tecnologias

| Camada | Tecnologia |
| --- | --- |
| Aplicação web e API | Python 3.12+, Django |
| Interface | Templates Django, HTML, CSS e JavaScript |
| Leitura de QR Code | html5-qrcode 2.3.8 (carregado do unpkg) |
| Cliente de relatórios | Node.js 18+ e TypeScript |
| Desenvolvimento local | SQLite |
| Execução via Compose | PostgreSQL 16 e Docker Compose |
| Hospedagem documentada | PythonAnywhere (guia; não implantado automaticamente) |

## Início rápido no Windows

Na pasta raiz do projeto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abra `http://127.0.0.1:8000/` para ver a página inicial pública. O painel operacional fica em `http://127.0.0.1:8000/painel/` e solicita autenticação; o painel administrativo fica em `http://127.0.0.1:8000/admin/`.

Para abrir a tela de operação a outro usuário, crie-o no Admin e marque-o como **equipe (staff)**. Conceda somente as permissões administrativas necessárias; o acesso à tela de operação exige autenticação.

### Testes

```powershell
python manage.py test equipamentos
python manage.py check
```

### Cliente Node.js/TypeScript

Em um segundo terminal:

```powershell
cd frontend
npm install
npx tsc
$env:ASSETTRACK_API_TOKEN = "o-mesmo-token-configurado-no-Django"
node index.js
```

O token deve ser gerado e mantido em segredo; não o publique no repositório nem o envie em capturas de tela. Para consultar outro endereço, configure `ASSETTRACK_API_URL`, por exemplo `https://seu-dominio/api/ferramentas/`.

Para execução local da API, configure o mesmo token **antes** de iniciar o Django e antes de executar o cliente:

```powershell
$env:ASSETTRACK_API_TOKEN = "seu-token-local"
python manage.py runserver
```

### Docker Compose com PostgreSQL

1. Copie `.env.example` para `.env`.
2. Preencha `DJANGO_SECRET_KEY`, `ASSETTRACK_API_TOKEN` e `POSTGRES_PASSWORD` com valores aleatórios exclusivos.
3. Inicie os serviços:

```powershell
docker compose up --build
```

O Compose aplica as migrações e inicia o servidor de desenvolvimento em `http://127.0.0.1:8000/`. **Esse comando não é uma configuração de produção.** Não use `runserver` exposto à internet.

## Estrutura do projeto

```text
core/                         Configurações Django, URLs e WSGI
equipamentos/
  forms.py                    Validação de retiradas e manutenção
  models.py                   Ferramentas, movimentações e manutenção
  views.py                    Painel, relatórios, impressão e API
  templates/equipamentos/     Páginas, documentação e componentes
  static/equipamentos/        CSS e JavaScript da interface, impressão e FAQ
frontend/                     Cliente TypeScript para a API
GUIA_DO_USUARIO.md            Operação do sistema
DEPLOY_PYTHONANYWHERE.md      Roteiro de publicação
docker-compose.yml            Desenvolvimento com PostgreSQL
```

## Dados e segurança

- O painel `/painel/` exige autenticação Django e redireciona ao login em `/admin/login/`; a administração das contas fica em `/admin/`.
- A página inicial e a documentação são públicas; o inventário e o histórico ficam em `/painel/`, protegido por login.
- A impressão de etiquetas em lote (`/etiquetas/`) e a ficha de cada ativo também exigem login. Os relatórios de movimentações e manutenções incluem apenas registros dos últimos 30 dias.
- O fluxo de manutenção só permite enviar ferramentas disponíveis e bloqueia sua retirada até a conclusão. Os registros guardam o operador que enviou e o que liberou o ativo; registros antigos podem não ter operador associado.
- A ficha imprime somente os campos atualmente cadastrados (incluindo patrimônio, categoria, conservação, localização, responsável, QR e históricos). O projeto não mantém quantidade, valor de aquisição, nota fiscal ou foto do ativo.
- A API `GET /api/ferramentas/` exige `Authorization: Bearer <token>`. O token vem de `ASSETTRACK_API_TOKEN`.
- A resposta da API contém dados de inventário e responsável. Use HTTPS, controle a distribuição do token e confirme autorização antes de integrar ou publicar esses dados.
- `DJANGO_DEBUG=false`, uma chave secreta exclusiva (mínimo de 50 caracteres), um token da API (mínimo de 32 caracteres) e `DJANGO_ALLOWED_HOSTS` adequado são obrigatórios em produção. As configurações seguras de cookies e redirecionamento HTTPS são ativadas nesse modo.
- SQLite é prático para desenvolvimento e demonstração. Para uso simultâneo ou produção, prefira banco gerenciado PostgreSQL, backups testados e revisão das permissões e políticas internas.
- Não há integração com sistemas corporativos, serviço de identidade, monitoramento ou backup automático neste repositório.
- O assistente é um FAQ local determinístico, não um modelo de IA generativa. Uma integração real requer aprovação do provedor e revisão de privacidade, segurança e tratamento dos dados.

## Documentação

- [Guia do usuário](GUIA_DO_USUARIO.md)
- [Hospedagem no PythonAnywhere](DEPLOY_PYTHONANYWHERE.md)
