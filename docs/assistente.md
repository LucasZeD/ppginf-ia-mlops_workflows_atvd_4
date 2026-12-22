# Consultas e boletim do ModelRadar

Lucas Zegrine Duarte | lucas.zegrine@gmail.com | PUC Minas

## Primeira consulta

Com o Compose ativo e a primeira coleta concluída, gerar uma prévia local. Esse comando nunca envia e-mail.

```sh
docker compose exec runner python -m src.briefing
```

Abrir `dados/gold/semana-AAAA-MM-DD.txt`. O intervalo inclui a data UTC atual e os seis dias anteriores. O cabeçalho informa quantos dias possuem registros. A falta de dados durante a semana inteira interrompe a publicação. Os destaques usam o maior valor de cada modelo no período. A alta é a maior variação positiva entre dias consecutivos, sem somar variações ou comparar intervalos de durações diferentes. As seções sem resultados ficam de fora.

A descrição de cada tarefa, a linhagem e os usos reconhecidos nas tags ajudam a escolher o que investigar. A referência é o líder de downloads da categoria na amostra. Comparar o score de dois modelos exige uma observação na mesma data. Um ganho nessa pontuação não demonstra superioridade em qualidade, latência ou custo. Não há dados privados de modelos comerciais no catálogo local.

## Claude Code e OpenAI Codex

O servidor [MCP](../src/mcp_server.py) roda sob demanda por entrada e saída padrão no runner. Os arquivos [.mcp.json](../.mcp.json) e [.codex/config.toml](../.codex/config.toml) descrevem o mesmo comando. Os dois clientes precisam ter acesso ao Docker na máquina do projeto.

1. Abrir a pasta da atividade como raiz no cliente. Conferir a configuração antes de aprovar o servidor no Claude Code ou confiar no projeto no Codex.
2. Conferir `claude mcp get modelradar` ou `codex mcp get modelradar` no terminal. Dentro do cliente, conferir as ferramentas com `/mcp`.
3. Se o cliente ignorar a configuração de projeto, registrar manualmente somente no cliente desejado. O cadastro via CLI do Codex fica no perfil do usuário. Evitar cadastrar em dois escopos ao mesmo tempo.

```sh
claude mcp add --scope local --transport stdio modelradar -- docker exec -i modelradar-runner-1 python -m src.mcp_server
codex mcp add modelradar -- docker exec -i modelradar-runner-1 python -m src.mcp_server
```

O comando supõe o nome padrão do contêiner. Conferir com `docker compose ps` se o nome do projeto foi alterado. A interface foi projetada para os clientes locais Claude Code e Codex. Não é preciso publicar um servidor HTTP. Cada provedor pode aplicar limites ou cobrar pelo próprio plano. O pipeline não usa chaves da Anthropic ou da OpenAI. Ao pedir análise a um cliente remoto, os resultados consultados poderão ser processados pelo provedor escolhido.

### Exemplos de conversa

- “Use o ModelRadar e mostre três tendências de imagem na última semana. Compare com os mais baixados e cite as datas.”
- “Quero parar de receber STT e focar em modelos de imagem. Mantenha apenas tendências e lançamentos, dois de cada. Mostre a prévia antes de enviar.”
- “Estime o tamanho dos pesos de Qwen/Qwen-Image-2.1 em 4 e 8 bits. O que ainda preciso medir para usar uma placa de 16 GB?”

| Ferramenta | Ação |
|---|---|
| `consultar` | Buscar categoria e indicador nos últimos 1 a 30 dias até a data mais recente da Gold. Devolver até 20 resultados com links |
| `estimar_vram` | Consultar o modelo pelo identificador completo e estimar os pesos |
| `regras` | Consultar as preferências persistentes |
| `alterar_regras` | Substituir apenas os campos informados e validar os valores |
| `previa_semanal` | Ler o boletim da semana corrente com as regras atuais |
| `enviar_boletim` | Exigir confirmação explícita, SMTP habilitado e destinatário fixo |

As categorias disponíveis são `llm`, `stt`, `tts`, `docs`, `imagem` e `video`. Os indicadores são `popularidade`, `tendencias`, `crescimento` e `lancamentos`. O limite é de 1 a 5 resultados por categoria e indicador. A alteração vale para a próxima prévia e o próximo envio. A coleta permanece completa para permitir mudanças de foco sem lacunas. As preferências são compartilhadas por uma única pessoa entre os canais.

Para testar o mesmo comportamento sem um cliente de IA, executar o exemplo abaixo. O comando altera as preferências locais.

```sh
docker compose exec runner python -c "from src.briefing import preferences; print(preferences(['imagem'], ['tendencias', 'lancamentos'], 2))"
docker compose exec runner python -m src.briefing
```

Para restaurar as seis categorias e os quatro indicadores, executar `docker compose exec runner python -c "from src.briefing import preferences, DEFAULTS; print(preferences(**DEFAULTS))"`.

### Memória

Sem precisão solicitada, usar o tamanho total de arquivos SafeTensors informado no Hub. Para uma hipótese de quantização, multiplicar o total de parâmetros informado por 4, 8, 16 ou 32 bits, dividir por oito e converter para GiB. Caso faltem dados, registrar a impossibilidade de estimar. Adaptadores e repositórios com múltiplos componentes podem representar apenas parte do sistema ou conter cópias. Memória de contexto, ativações, sobrecarga de quantização e runtime exigem medição específica.

## E-mail semanal

O fluxo `Boletim/semanal` roda às segundas-feiras às 09h de São Paulo. Por padrão, apenas grava a prévia. Para habilitar a entrega, completar o arquivo local `.env` conforme [.env.example](../.env.example), preservando a porta já utilizada.

1. Preencher `SMTP_HOST`, `SMTP_PORT` (465 por padrão), `SMTP_USER` (endereço remetente), `SMTP_PASSWORD` e `RADAR_TO` (destinatário único). Utilizar SMTP com TLS implícito e uma credencial de aplicação compatível. Não colocar segredos em commits ou conversas.
2. Após conferir a prévia, definir `RADAR_EMAIL=1` e executar `docker compose up -d runner`. Definir `BOLETIM_CRON` para trocar o horário. Reaplicar o Compose após mudanças no arquivo.
3. Para antecipar a entrega, disparar `docker compose exec runner prefect deployment run Boletim/semanal --watch`. Com envio ativo, esse comando envia um e-mail real e consome a entrega da semana.

A reserva em `dados/config/alertas.sqlite` limita o envio a uma mensagem por semana ISO, incluindo disparos manuais e MCP. Se o SMTP falhar antes da submissão, a reserva é liberada. Se a entrega ficar incerta, conferir o servidor antes de ajustar a linha em `deliveries`. Isso evita duplicações quando a confirmação de recebimento se perde. Um envio manual nesta semana impede outro na mesma semana, mesmo após mudança das regras.

## Telegram e perguntas locais

Criar um bot com o [BotFather](https://core.telegram.org/bots/features#botfather), informar `TELEGRAM_TOKEN` e o ID numérico da conta autorizada em `TELEGRAM_USER_ID`. Usar um bot dedicado, sem webhook ativo, pois o processo consulta `getUpdates`. Só mensagens privadas dessa conta são atendidas.

```sh
docker compose --profile telegram up --build -d telegram
docker compose logs telegram
```

| Mensagem | Resultado |
|---|---|
| `/top imagem tendencias` | Ver destaques, datas e links |
| `/foco imagem video` | Manter somente imagem e vídeo no boletim |
| `/indicadores crescimento lancamentos` | Selecionar duas seções |
| `/limite 2` | Selecionar dois resultados por seção |
| `/regras` e `/semana` | Conferir preferências e boletim |
| `/vram Qwen/Qwen-Image-2.1 4` | Simular pesos em 4 bits |

O bot reconhece pedidos simples como “Quero focar em modelos de imagem”. Para perguntas livres, executar um modelo local no [Ollama](https://docs.ollama.com/api/chat), definir `OLLAMA_MODEL` com o nome instalado e recriar o serviço Telegram. O contêiner deve conseguir alcançar `host.docker.internal:11434`. Manter o servidor restrito à máquina e à rede Docker. O modelo recebe a pergunta e o boletim filtrado, sem histórico de conversas nem permissão de envio. As mensagens ainda passam pelo Telegram. Para desligar o canal, executar `docker compose --profile telegram stop telegram`.

## Alcance da validação

Validar o protocolo com o cliente Python MCP e os comandos das duas configurações locais. O teste automatizado inicia um servidor real, altera o foco em banco temporário e confere a prévia. Validar o SMTP com TLS em loopback e testar autorização, comandos e respostas simuladas do Ollama. A ativação nos clientes pessoais, o envio a uma caixa real, o bot conectado e a inferência no modelo escolhido dependem da configuração do usuário.

Referências de integração disponíveis na documentação do [Codex](https://developers.openai.com/codex/mcp/), [Claude Code](https://code.claude.com/docs/en/mcp) e [Telegram Bot API](https://core.telegram.org/bots/api#getupdates).
