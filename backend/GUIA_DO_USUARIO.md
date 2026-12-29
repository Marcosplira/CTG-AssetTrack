# Guia do usuário — CTG AssetTrack

Este guia descreve o uso da aplicação demonstrativa. Para informações técnicas e instalação, consulte o [README](README.md).

## 1. Entrar no sistema

1. Abra o endereço fornecido pelo responsável pela instalação. A página inicial e a documentação apresentam o projeto.
2. Selecione **Acessar sistema** ou abra `/painel/`; você será direcionado ao login.
3. Entre com sua conta autorizada. Se não tiver uma conta, solicite ao administrador. Não compartilhe senhas ou tokens.

## 2. Cadastrar uma ferramenta

1. Acesse **Administração** na barra superior ou abra `/admin/`.
2. Entre em **Ferramentas** e selecione **Adicionar ferramenta**.
3. Preencha código de identificação, nome, categoria, marca/modelo, patrimônio, conservação e localização.
4. Salve. O sistema gera o QR Code do ativo automaticamente.
5. No painel, pesquise pelo código e selecione **Abrir**. A etiqueta do ativo apresenta o QR Code, o nome, o código de identificação e o patrimônio.
6. Selecione **Imprimir etiqueta** e, na janela de impressão, confira o tamanho e a escala antes de imprimir em papel adesivo. O formato configurado é compacto (80 × 50 mm); ajuste a impressora conforme o material disponível.

O código de identificação e o número de patrimônio devem ser únicos. Se alterar código, nome ou patrimônio, o QR Code é atualizado para refletir os novos dados.

## 3. Consultar o inventário

- Use a busca para localizar por código, nome, patrimônio, localização ou responsável.
- Combine os filtros de **Situação** e **Categoria** para pesquisar todo o inventário.
- Use os botões de **Filtro rápido** para ocultar linhas instantaneamente na página atual. Eles não substituem a busca completa e não alteram os dados.
- Use **Limpar** para retornar à lista completa.
- Se houver mais de 25 resultados, navegue pelas páginas no rodapé da tabela.
- **Baixar inventário CSV** exporta os resultados correspondentes aos filtros atuais.

Os cards no topo mostram o total cadastrado, disponíveis, emprestados, em manutenção e baixados. A tabela inferior apresenta até oito movimentações mais recentes.

## 4. Ler o QR Code e registrar uma retirada

1. Na seção **Localizar ferramenta**, permita o acesso à câmera ou digite o código manualmente.
2. Confira nome, patrimônio, conservação, localização e situação do ativo.
3. Para um item disponível, informe o nome do responsável e o setor de destino.
4. Selecione **Registrar retirada** e confira a confirmação.

A câmera exige permissão do navegador e conexão HTTPS. Em desenvolvimento, `localhost` também é aceito. Se a câmera ou a biblioteca externa não estiver disponível, use a busca manual.

## 5. Registrar uma devolução

1. Localize a ferramenta pelo QR Code ou código de identificação.
2. Confira se o status está como **Emprestada**.
3. Selecione **Registrar devolução**.

A devolução encerra a movimentação em aberto e atualiza o status e a localização para **Disponível** e **Almoxarifado Central**.

## 6. Manutenção, baixa e histórico

- A situação **Em manutenção** ou **Baixada** pode ser ajustada por um usuário com permissão no Admin.
- O histórico completo está disponível em **Movimentações** no Admin; o painel operacional exibe as oito mais recentes.
- Registre alterações administrativas de forma consistente com os procedimentos da unidade. Alterar a situação diretamente no Admin não cria automaticamente uma movimentação.

## 7. Exportar dados

O CSV pode ser aberto em planilhas. A exportação respeita os filtros de busca, situação e categoria. Trate o arquivo como informação operacional: armazene-o em local autorizado e evite encaminhá-lo a pessoas sem necessidade de acesso.

## 8. Mensagens comuns

- **Ferramenta não encontrada:** confirme o código e se o registro foi cadastrado.
- **Ferramenta não está disponível para retirada:** atualize a página e confira o status atual antes de tentar novamente.
- **Retirada em aberto não encontrada:** solicite ao administrador que verifique a situação da ferramenta e o histórico de movimentações.
- **Leitor indisponível:** verifique a conexão com a biblioteca do leitor ou utilize a busca manual.
- **Não consigo acessar a tela:** confirme se está autenticado e se sua conta foi autorizada pelo administrador.

## 9. Assistente virtual demonstrativo

O botão **Assistente virtual** na página inicial, documentação e painel abre respostas para dúvidas comuns. Você pode escolher uma sugestão ou digitar uma pergunta.

Este é um exemplo local com respostas predefinidas, não uma IA generativa. As mensagens não consultam o inventário, não são enviadas a serviços externos e desaparecem ao fechar/recarregar a página. Não inclua informações pessoais ou internas na conversa.
