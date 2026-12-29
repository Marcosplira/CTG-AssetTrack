# Publicação no PythonAnywhere

Este documento é um roteiro de implantação manual; o projeto **não está publicado** nem conectado a uma conta PythonAnywhere. A publicação depende de uma conta autorizada, domínio, credenciais e validação das políticas de TI aplicáveis.

## Antes de publicar

- Obtenha autorização para hospedar a aplicação e para processar os dados de inventário e responsáveis.
- Escolha uma conta e um domínio (por exemplo, `seuusuario.pythonanywhere.com`).
- Gere uma `DJANGO_SECRET_KEY` e um `ASSETTRACK_API_TOKEN` aleatórios, diferentes entre si e nunca versionados.
- Decida onde os dados serão armazenados e como os backups serão realizados e testados.
- Para ambiente multiusuário ou produção, prefira PostgreSQL gerenciado. O projeto também suporta SQLite, mas esse modo é mais apropriado para demonstração de baixo volume.

Gere valores independentes em um console privado:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Use uma saída para a chave Django e outra para o token da API.

## 1. Criar o ambiente

No painel PythonAnywhere, crie uma aplicação Web com a versão de Python compatível com a aplicação (Python 3.12 ou superior). Crie um virtualenv no mesmo runtime e instale as dependências:

```bash
cd /home/SEU_USUARIO
git clone URL_DO_REPOSITORIO ctg-assettrack
cd ctg-assettrack
python3.12 -m venv /home/SEU_USUARIO/.virtualenvs/assettrack
/home/SEU_USUARIO/.virtualenvs/assettrack/bin/pip install -r requirements.txt
```

Use um repositório privado se a política ou o conteúdo do projeto exigir. Não envie arquivos `.env`, banco local, mídia ou tokens ao Git.

## 2. Configurar o WSGI

Na aba **Web**, aponte o virtualenv criado e edite o arquivo WSGI da aplicação. Ajuste os caminhos e substitua os valores marcados. Mantenha segredos apenas na configuração privada do serviço; não os salve neste repositório.

```python
import os
import sys

project_path = "/home/SEU_USUARIO/ctg-assettrack"
if project_path not in sys.path:
    sys.path.insert(0, project_path)

os.environ["DJANGO_SETTINGS_MODULE"] = "core.settings"
os.environ["DJANGO_DEBUG"] = "false"
os.environ["DJANGO_SECRET_KEY"] = "SUA_CHAVE_LONGA_E_ALEATORIA"
os.environ["DJANGO_ALLOWED_HOSTS"] = "SEU_USUARIO.pythonanywhere.com"
os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://SEU_USUARIO.pythonanywhere.com"
os.environ["ASSETTRACK_API_TOKEN"] = "SEU_TOKEN_BEARER_LONGO_E_ALEATORIO"

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
```

Se usar PostgreSQL, configure também `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` e `POSTGRES_PORT` com os dados do provedor escolhido. Não use as credenciais locais do Compose.

## 3. Preparar banco e arquivos estáticos

No console Bash do PythonAnywhere, usando o virtualenv:

```bash
cd /home/SEU_USUARIO/ctg-assettrack
/home/SEU_USUARIO/.virtualenvs/assettrack/bin/python manage.py migrate
/home/SEU_USUARIO/.virtualenvs/assettrack/bin/python manage.py createsuperuser
/home/SEU_USUARIO/.virtualenvs/assettrack/bin/python manage.py collectstatic --noinput
/home/SEU_USUARIO/.virtualenvs/assettrack/bin/python manage.py check --deploy
```

Em **Web → Static files**, configure:

| URL | Diretório |
| --- | --- |
| `/static/` | `/home/SEU_USUARIO/ctg-assettrack/staticfiles/` |
| `/media/` | `/home/SEU_USUARIO/ctg-assettrack/media/` |

Crie a pasta `media` se necessário e confirme que o usuário da aplicação consegue gravar nela. As imagens de QR Code são armazenadas ali.

## 4. Ativar HTTPS e verificar

1. Ative HTTPS na aba **Web** do PythonAnywhere e recarregue a aplicação.
2. Confira se o host está em `DJANGO_ALLOWED_HOSTS` e a origem HTTPS em `DJANGO_CSRF_TRUSTED_ORIGINS`.
3. Leia os avisos do comando `check --deploy`; não ignore avisos sem compreender o impacto. Em particular, `security.W005` e `security.W021` tratam de HSTS para subdomínios e preload. Só habilite essas opções depois de confirmar que todos os subdomínios relevantes usam HTTPS e que a política de preload é apropriada ao domínio.
4. Entre em `/admin/`, crie contas nominais para operadores e conceda apenas as permissões necessárias.
5. Verifique a página inicial `/`, a documentação `/documentacao/`, o painel autenticado `/painel/`, uma consulta, o leitor QR (com câmera autorizada), uma retirada e devolução de teste e a API com o token.
6. Configure backups fora do diretório temporário, teste a restauração e documente quem pode acessar os dados.

Para testar a API, envie o cabeçalho `Authorization: Bearer SEU_TOKEN_BEARER_LONGO_E_ALEATORIO` para `https://SEU_USUARIO.pythonanywhere.com/api/ferramentas/`. Configure o mesmo segredo no ambiente do cliente Node, sem gravá-lo em `frontend/index.ts`.

## Limites e operação

- O Compose deste repositório é para desenvolvimento local; ele não é necessário para a aplicação PythonAnywhere.
- Este roteiro não configura domínio próprio, serviço de e-mail, rotação automática de chaves, monitoramento, backup automatizado nem integração com identidade corporativa.
- A biblioteca de leitura QR é carregada de um CDN externo. A busca manual continua disponível se o CDN falhar.
- Após atualizar o código, instale dependências se necessário, aplique `migrate`, rode `collectstatic` quando os estáticos mudarem e recarregue a aplicação no painel Web.
- Nunca publique segredos em commits, issues, logs, capturas de tela ou exemplos com valores reais.
