# Testes de interface e guia de capturas do ModelRadar

Lucas Zegrine Duarte | lucas.zegrine@gmail.com | PUC Minas

## Evidências disponíveis

| Interface | Como conferir | Captura de 22/12/2026 |
|---|---|---|
| Prefect | Dois fluxos disponíveis. Coleta às 08h, boletim às segundas-feiras às 09h, horário de São Paulo | [Painel](../../latex/figuras/fluxos.png) e [agenda semanal](../../latex/figuras/agenda-semanal.png) |
| Execução diária | 172 modelos no segundo lote ampliado, 178 no histórico do dia | [Logs](../../latex/figuras/logs-ampliados.png) |
| SQLite e Pytest | Integridade dos dois bancos, zero duplicatas, 24 testes aprovados sem rede | [Terminal](../../latex/figuras/testes-ampliados.png) |
| Claude Code | Chamada a `destaques` e [resposta completa](claude.md) | [Claude Code](../../latex/figuras/mcp-claude.png) |
| GPT no Codex | Chamada a `destaques` e [resposta completa](codex.md) | [Codex](../../latex/figuras/mcp-codex.png) |
| SMTP com TLS | Um boletim recebido no Mailpit após duas solicitações | [Caixa de entrada](../../latex/figuras/caixa-mailpit.png) e [mensagem aberta](../../latex/figuras/boletim-mailpit.png) |

O Claude Code e o Codex foram executados em sessões de linha de comando com acesso apenas à ferramenta `destaques`. As figuras exibem o evento MCP e a primeira tabela das respostas em Markdown renderizado. Os registros de teste mostram a saída dos comandos. A suíte offline é independente das consultas aos provedores.

## 1. Preparar uma coleta

Na raiz do projeto, executar os comandos abaixo. Se já houver uma Gold recente, começar pela verificação de integridade para preservar a coleta usada nas capturas.

```sh
docker compose up --build -d
docker compose logs runner
docker compose exec runner prefect deployment run ModelRadar/diario --watch
docker compose exec runner python -m src.sizes
docker compose exec runner python -m src.check
docker run --rm --network none -e PREFECT_SERVER_ANALYTICS_ENABLED=false modelradar-runner python -m pytest -q
```

Aguardar o registro dos fluxos antes de disparar o deployment. Acessar o Prefect na porta configurada em `.env`, 4210 na demonstração e 4200 por padrão. Abrir **Deployments**, selecionar o fluxo e conferir **Logs**. Os valores de uma coleta futura podem mudar.

## 2. Repetir a pergunta nos dois clientes

Com o runner ativo, abrir a pasta da atividade. Confirmar com `docker compose ps` que o nome do contêiner é `modelradar-runner-1`. Os clientes usam os respectivos planos e podem consumir cota. A consulta envia os dados retornados pelas ferramentas ao provedor escolhido.

Após a coleta, executar `docker compose exec runner python -m src.sizes`. O comando atualiza a Gold a partir da Silver e tenta completar os tamanhos ausentes com o maior arquivo de pesos elegível da revisão. Em outra data, os modelos e medidas podem mudar.

Copiar a [pergunta integral](pergunta.txt) nos dois clientes.

> Quais os cinco modelos mais baixados de cada tipo? Para cada modelo, incluir um diferencial breve, os downloads, as curtidas, o tamanho e o link. Informar a cobertura.

Na coleta de 22/12/2026, há um dia de dados na janela. Foram identificados 11 totais SafeTensors (ST), 18 arquivos individuais (ARQ) e um caso sem medida (n/d). Em `Comfy-Org/Qwen-Image-2.1`, 16,33 GiB medem o codificador de texto. Não interpretar esse valor como consumo total de VRAM.

### Claude Code

Entrar na conta no Claude Code e revisar [a configuração](../../.mcp.json). Em sessão interativa, usar `/mcp` para localizar o servidor. Para limitar a ferramenta por sessão, executar no PowerShell o comando a seguir. O filtro preserva a chamada e a resposta final.

```powershell
$env:PYTHONUTF8='1'
$pergunta = Get-Content -Raw -Encoding UTF8 docs/testes/pergunta.txt
claude -p --verbose --output-format stream-json --no-session-persistence --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__modelradar__destaques -- $pergunta | python scripts/eventos_claude.py
```

No ensaio foi usado também `--tools ""` para desabilitar ferramentas internas. No Windows, usar um terminal que preserve argumentos vazios, como o PowerShell 7.3 ou mais recente com tratamento padrão de argumentos nativos.

### GPT no Codex

Verificar a sessão com `codex login status`. Se necessário, executar `codex login` e selecionar o acesso pelo ChatGPT. Os parâmetros abaixo reproduzem a configuração do projeto descrita no [guia de integrações](../guias/integracoes.md). Para repetir a consulta sem alterar a configuração persistente, executar no PowerShell e verificar a conclusão de `modelradar/destaques`.

```powershell
$pergunta = Get-Content -Raw -Encoding UTF8 docs/testes/pergunta.txt
codex exec --ignore-user-config --ephemeral -s read-only `
  -c "mcp_servers.modelradar.command='docker'" `
  -c "mcp_servers.modelradar.args=['exec','-i','modelradar-runner-1','python','-m','src.mcp_server']" `
  -c "mcp_servers.modelradar.enabled_tools=['destaques']" `
  $pergunta
```

### Conferir as tabelas

Com a mesma coleta usada nas respostas, executar o comando a seguir. O script lê as duas respostas arquivadas, verifica a ordem das seis categorias e compara cinco linhas por categoria com a Gold. Conferir identificador, URL, posição, downloads, curtidas, tamanho, indicação de origem e presença do diferencial. Avaliar o conteúdo das descrições separadamente. Para novas coletas, salvar somente as respostas Markdown em novos arquivos dentro de `docs/testes` e passar os dois caminhos após o nome do script. Manter o formato das tabelas de exemplo.

```sh
docker compose run --rm --no-deps -v ./scripts:/app/scripts:ro -v ./docs/testes:/app/docs/testes:ro runner python scripts/conferir_respostas.py
```

[Resultado da conferência das duas respostas](../../latex/figuras/conferencia.png).

## 3. Receber o e-mail de teste sem usar a caixa pessoal

Se a caixa do ensaio anterior ainda ocupar a porta 8025, interromper apenas o serviço antigo com `docker compose -p modelradar-email -f compose.email.yml stop mailpit`. A edição HTML usa o projeto `modelradar-boletim`.

O [Compose de demonstração](../../compose.email.yml) inicia uma caixa Mailpit local. O certificado de laboratório e os dados de teste têm volumes próprios. A configuração utiliza endereços de teste e uma cópia da Gold. Não altera o destinatário, as preferências nem a reserva de envio do serviço principal.

```sh
docker compose -f compose.email.yml up -d mailpit
docker compose -f compose.email.yml run --no-deps --rm --build boletim
docker compose -f compose.email.yml run --no-deps --rm boletim
```

1. Conferir a resposta `Boletim enviado.` na primeira execução e `Boletim já enviado nesta semana.` na segunda. Se o ensaio já tiver ocorrido na mesma semana, abrir a caixa existente.
2. Abrir [Mailpit](http://127.0.0.1:8025) e conferir a quantidade de mensagens. Abrir o assunto **ModelRadar | Destaques de AAAA-WSS**.
3. Conferir a janela UTC, a cobertura, os cinco mais baixados de imagem, downloads, curtidas, links e tamanhos. Verificar a aba HTML e a alternativa em texto. Comparar a mensagem em [375 pixels](../../latex/figuras/email-375.png) e [640 pixels](../../latex/figuras/email-640.png). A consulta usa os sete dias anteriores incluindo o dia atual, por isso exige ao menos uma coleta nesse intervalo.
4. Para encerrar e limpar **apenas o laboratório**, após guardar os prints, executar `docker compose -f compose.email.yml down -v`. O comando exclui as mensagens, o certificado e a reserva desse ensaio. O certificado dura dois dias. Usar um laboratório novo para repetir o teste do zero.

Referência do [Mailpit para autenticação e TLS](https://mailpit.axllent.org/docs/configuration/runtime-options/).

## 4. Capturas complementares que dependem da conta

As etapas abaixo só são necessárias para comprovar recebimento externo ou mostrar as interfaces gráficas. As páginas 7 e 8 do relatório apresentam as consultas via MCP e o teste de entrega local.

### Caixa de e-mail pessoal

1. Usar credencial específica de aplicativo compatível com o provedor e SMTP com TLS implícito. Para Gmail, verificar a [disponibilidade de senhas de app](https://support.google.com/accounts/answer/185833?hl=pt-BR) após ativar a verificação em duas etapas. Se a conta não oferecer essa opção, usar um provedor compatível ou manter o Mailpit. Não fornecer a senha principal da conta.
2. Editar localmente o arquivo `.env` sem substituir a porta do Prefect. Preencher `SMTP_HOST` (`smtp.gmail.com` para Gmail), `SMTP_PORT=465`, `SMTP_USER` com o remetente, `SMTP_PASSWORD` com a credencial de aplicativo e `RADAR_TO` com seu próprio endereço. Manter `RADAR_EMAIL=0` até concluir a conferência.
3. Executar `docker compose exec runner python -m src.briefing` e ler o arquivo `dados/gold/semana-AAAA-MM-DD.txt`. Para reproduzir o filtro do laboratório, pedir ao agente “Mantenha somente os cinco mais baixados em imagem e gere a prévia”. Isso muda as preferências reais.
4. Quando desejar enviar, definir `RADAR_EMAIL=1`, executar `docker compose up -d runner` e aguardar o registro do fluxo. Executar `docker compose exec runner prefect deployment run Boletim/semanal --watch`. O comando envia a mensagem real e ocupa a reserva da semana. Não repetir o teste após um envio incerto sem conferir o provedor.
5. Abrir a caixa, procurar o assunto e conferir também o spam. Para desligar futuros envios, voltar a `RADAR_EMAIL=0` e executar `docker compose up -d runner`.

**Print complementar**. Salvar como `email-pessoal.png` com assunto, data, cobertura e dois modelos visíveis. Ocultar outros e-mails e endereços pessoais. Nunca capturar o arquivo `.env`, a credencial ou o resultado expandido de `docker compose config`.

### Claude Desktop

1. Acessar **Settings > Developer > Edit Config** no menu do aplicativo. No Windows, a configuração fica em `%APPDATA%\Claude\claude_desktop_config.json`.
2. Dentro de `mcpServers`, incorporar a entrada `modelradar` do [arquivo do projeto](../../.mcp.json), preservando outros servidores. Usar os campos `command` e `args`.
3. Reiniciar totalmente o aplicativo, conferir o servidor, fazer a pergunta da seção 2 e aprovar apenas a consulta de destaques. Seguir o [guia de conexão local](https://modelcontextprotocol.io/docs/develop/connect-local-servers) caso o servidor não apareça.

**Print complementar**. Salvar como `claude-desktop.png` com a pergunta, a ferramenta expandida e a resposta. Ocultar o menu de conversas anteriores.

### ChatGPT Web

O cliente web não executa diretamente o comando Docker local. A consulta no Codex já comprova o uso de GPT via MCP. Para obter uma captura especificamente no navegador, verificar se a conta permite um [servidor MCP personalizado](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) e se há autorização para configurar um [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). Essa rota requer permissões e uma credencial de execução próprias. Conferir condições e custos antes de ativá-la.

1. No painel da plataforma, criar ou selecionar um túnel privado acessível à conta e instalar o cliente oficial no computador com Docker. Configurar a credencial segundo o guia do provedor. Não publicar portas nem gravar credenciais no repositório.
2. Somente em ambiente pessoal autorizado, com o envio real desligado, associar o comando local ao túnel. Substituir `ID_DO_TUNEL` pelo identificador fornecido na plataforma.

```sh
tunnel-client init --sample sample_mcp_stdio_local --profile modelradar --tunnel-id ID_DO_TUNEL --mcp-command "docker exec -i modelradar-runner-1 python -m src.mcp_server"
tunnel-client doctor --profile modelradar --explain
tunnel-client run --profile modelradar
```

3. Manter o cliente ativo. Em **Plugins**, escolher **Add custom MCP server**, usar **Connection > Tunnel** e selecionar o túnel autorizado. Conferir a autenticação, as permissões e as ferramentas antes de criar a integração privada. O servidor completo também possui ferramentas que alteram preferências. Não compartilhar o acesso com terceiros.
4. Fazer a pergunta da seção 2. Aprovar somente as operações de leitura. Encerrar o cliente do túnel após a demonstração.

**Print complementar**. Salvar como `chatgpt-web.png` com a pergunta, o uso do ModelRadar e a resposta. Ocultar a barra lateral, identificadores do túnel e dados da conta. Se o plano não oferecer a integração, usar a captura do Codex com a legenda original.
