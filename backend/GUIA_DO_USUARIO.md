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
6. Selecione **Imprimir etiqueta** para imprimir a etiqueta individual (80 × 50 mm), ou **Etiquetas em lote** para montar folhas A4 com os ativos cadastrados.
7. Na janela de impressão em lote, use papel A4, orientação retrato e escala de 100%. Faça uma impressão de teste antes de usar papel adesivo.
8. Para consultar os dados e históricos de um ativo em uma página própria, abra **Ficha** na tabela ou **Abrir ficha completa do ativo** após localizar a ferramenta.

O código de identificação e o número de patrimônio devem ser únicos. Se alterar código, nome ou patrimônio, o QR Code é atualizado para refletir os novos dados. A ficha e as etiquetas usam apenas os dados que o sistema já cadastra; não há campos de foto, valor ou aquisição.

## 3. Consultar o inventário

- Use a busca para localizar por código, nome, patrimônio, localização ou responsável.
- Digite na busca para filtrar automaticamente; a situação e a categoria também atualizam o resultado sem botão **Filtrar**.
- Use as pílulas de situação para pesquisar todo o inventário, não apenas a página visível. Os filtros não alteram os dados cadastrados.
- Use **Limpar** para retornar à lista completa.
- Se houver mais de 25 resultados, navegue pelas páginas no rodapé da tabela.
- **Inventário CSV** exporta os resultados correspondentes aos filtros atuais.
- **Movimentações CSV** e **Manutenções CSV** baixam relatórios dos últimos 30 dias. As exportações neutralizam células que poderiam ser interpretadas como fórmulas por planilhas.

Os cards no topo mostram o total cadastrado, disponíveis, emprestados, em manutenção e baixados. As tabelas inferiores apresentam movimentações e manutenções dos últimos 30 dias, com limite de 50 registros de cada tipo.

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

## 6. Enviar e liberar uma ferramenta para manutenção

1. Localize uma ferramenta com situação **Disponível**.
2. Expanda **Enviar para manutenção**, descreva o defeito ou motivo e confirme.
3. A situação passa para **Em manutenção**, a ocorrência fica registrada com o usuário autenticado e o painel exibe um alerta. O item não pode ser retirado enquanto estiver nessa situação.
4. Após o serviço, localize a ferramenta, informe opcionalmente o serviço realizado e selecione **Concluir e liberar**. A ocorrência recebe data e operador de liberação, e a ferramenta volta para **Disponível**.

O sistema não altera automaticamente conservação ou localização ao liberar a manutenção. Avalie esses dados e atualize-os no cadastro conforme o resultado do serviço.

Uma ferramenta emprestada deve ser devolvida antes de ser enviada para manutenção. A situação **Baixada** continua sendo administrada no Django Admin. Alterar manualmente a situação de manutenção pelo Admin não cria nem conclui um registro de manutenção; prefira os controles do painel.

## 7. Ficha e histórico de auditoria

- A **Ficha do ativo** reúne os dados cadastrados, QR Code, as dez movimentações mais recentes e as dez ocorrências de manutenção mais recentes; use **Imprimir ficha** para gerar uma cópia.
- O painel mostra até 50 movimentações e 50 manutenções dos últimos 30 dias. Cada retirada e devolução associa o usuário autenticado que a registrou; cada envio e liberação de manutenção também guarda o operador.
- Registros anteriores à inclusão da auditoria podem aparecer como **Registro legado**, pois o sistema não consegue deduzir quem executou operações passadas.

## 8. Exportar dados

Os arquivos CSV podem ser abertos em planilhas. O inventário respeita os filtros de busca, situação e categoria; os relatórios de movimentações e manutenções abrangem os últimos 30 dias. Trate os arquivos como informação operacional: armazene-os em local autorizado e evite encaminhá-los a pessoas sem necessidade de acesso.

## 9. Mensagens comuns

- **Ferramenta não encontrada:** confirme o código e se o registro foi cadastrado.
- **Ferramenta não está disponível para retirada:** atualize a página e confira o status atual antes de tentar novamente.
- **Retirada em aberto não encontrada:** solicite ao administrador que verifique a situação da ferramenta e o histórico de movimentações.
- **Ferramenta não pode ser retirada:** confira se está disponível ou se existe uma manutenção em aberto. Conclua o reparo antes de liberá-la.
- **Ferramenta em manutenção sem ocorrência aberta:** não altere a situação manualmente; peça ao administrador para revisar o histórico e regularizar o cadastro.
- **Leitor indisponível:** verifique a conexão com a biblioteca do leitor ou utilize a busca manual.
- **Não consigo acessar a tela:** confirme se está autenticado e se sua conta foi autorizada pelo administrador.

## 10. Assistente virtual demonstrativo

O botão **Assistente virtual** na página inicial, documentação e painel abre respostas para dúvidas comuns. Você pode escolher uma sugestão ou digitar uma pergunta.

Este é um exemplo local com respostas predefinidas, não uma IA generativa. As mensagens não consultam o inventário, não são enviadas a serviços externos e desaparecem ao fechar/recarregar a página. Não inclua informações pessoais ou internas na conversa.
