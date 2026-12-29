# CTG AssetTrack — Sistema de Gestão e Rastreamento de Ferramentas por QR Code

Solução desenvolvida para o controle de inventário, movimentação e rastreabilidade de ferramentas e equipamentos do almoxarifado da **CTG Brasil**, permitindo consulta e integração segura entre setores.

## Funcionalidades Principais
* **Cadastro Completo de Ativos:** Registro de código de identificação, nome, categoria, marca/modelo, número de patrimônio, estado de conservação, localização, responsável atual e situação (*Disponível, Emprestada, Em Manutenção ou Baixada*).
* **Geração Automática de QR Code:** Criação instantânea de etiquetas exclusivas em PNG ao cadastrar cada equipamento, com opção de impressão direta.
* **Leitura por Câmera e Movimentação:** Interface web com leitor óptico de QR Code integrado para registrar retiradas e devoluções em tempo real.
* **Painel de Indicadores e Filtros:** Contagem automática de ativos por status e filtros rápidos de consulta.
* **Controle de Acesso por Setores:** Perfis de permissão diferenciados para o almoxarifado (gestão completa) e demais setores da CTG Brasil (consulta).
* **Integração via API:** Endpoint REST em JSON consumido por módulo de relatórios tipado em TypeScript/Node.js.

## Arquitetura e Tecnologias Utilizadas
* **Python & Django:** Back-end principal, regras de negócio, painel administrativo, geração de QR Codes (`qrcode`/`Pillow`) e API.
* **JavaScript:** Leitor óptico de QR Code via navegador (`html5-qrcode`), filtros dinâmicos e impressão de etiquetas.
* **TypeScript & Node.js:** Módulo cliente tipado para consulta e emissão de relatórios de inventário via API.
* **PostgreSQL:** Banco de dados relacional para armazenamento seguro do cadastro e histórico de movimentações.
* **Docker & Docker Compose:** Empacotamento e orquestração dos contêineres da aplicação e do banco de dados.

## Como Executar o Projeto

### 1. Via Docker (Ambiente Completo com PostgreSQL)
Na raiz do projeto, execute:
```bash
docker-compose up --build
```

### 2. Execução Local (Desenvolvimento)
**Back-end (Python/Django):**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
Acesse `http://127.0.0` para o leitor de QR Code ou `http://127.0.0` para o painel administrativo.

**Módulo de Relatórios (Node.js/TypeScript):**
```bash
cd frontend
npm install
npx tsc
node index.js
```
