# ModelRadar

**Lucas Zegrine Duarte** · lucas.zegrine@gmail.com

PUC Minas | Pós-graduação em Engenharia de Inteligência Artificial e MLOps | Orquestração de Workflow

Um modelo apareceu hoje entre os mais baixados. Quando o repositório foi criado? Ele já havia aparecido antes? Houve uma revisão? O ModelRadar consulta os metadados públicos do Hugging Face, guarda observações diárias em SQLite e produz um relatório com rankings e links. Nenhum peso de modelo é transferido.

| Entrega | Acesso |
|---|---|
| Relatório | [docs/ModelRadar.pdf](docs/ModelRadar.pdf) |
| Pitch em vídeo (6 min 19 s) | [YouTube](https://youtu.be/2-Pq48Ue7P0) · [MP4 no repositório](docs/ModelRadar.mp4) · [legendas SRT](docs/ModelRadar.srt) |
| Enunciado e requisitos | [Enunciado](docs/enunciado/TRABALHO_FINAL_ORQUESTRACAO.pdf) · [requisitos e avaliação](docs/enunciado/requisitos.md) |
| Resultados | [Top 5 por categoria](resultados/) · [capturas da execução](#capturas-da-execução) |

## O que acompanhar

| Pergunta | Sinal |
|---|---|
| Quem lidera a amostra? | Downloads informados pelo Hub |
| Quem está em evidência agora? | Pontuação positiva `trendingScore`, inclusive fora dos mais baixados |
| Quem mais cresceu? | Aumento absoluto do contador de downloads desde o dia anterior e percentual quando a base é positiva |
| Quais repositórios foram criados? | Data de criação informada pela fonte, separada da primeira observação local |

Em 22/12/2026, [Qwen/Qwen-Image-2.1](https://huggingface.co/Qwen/Qwen-Image-2.1) liderou a lista de tendências de imagens e ficou em 11º por downloads na amostra. Selecionar apenas os dez mais baixados teria deixado esse modelo de fora.

A coleta diária e a prévia semanal funcionam sem credenciais de IA. Para ativar o e-mail e consultar a Gold no Claude Code ou no Codex, seguir o [guia de integrações](docs/guias/integracoes.md).

## Pitch em vídeo

[Assistir ao pitch no YouTube](https://youtu.be/2-Pq48Ue7P0) (6 min 19 s, acesso pelo link, sem login). Uma cópia está em [docs/ModelRadar.mp4](docs/ModelRadar.mp4). Se o navegador do GitHub não exibir o vídeo, selecionar **Download raw file**. Para acompanhar com legendas, salvar o [arquivo SRT](docs/ModelRadar.srt) na mesma pasta do MP4.

O pitch apresenta o problema, a arquitetura Bronze, Silver e Gold, a execução com Docker Compose, a agenda e um disparo real no Prefect a partir de **02:15**. Em seguida, aborda a idempotência, o tratamento de falhas e os testes, a descoberta das 18 consultas, a consulta pelo Claude Code e pelo GPT no Codex via MCP, o boletim semanal e as decisões técnicas. A narração foi sintetizada localmente com VoxCPM2. O roteiro, as legendas e os tempos estão em [divulgation/pitch](divulgation/pitch/).

## Executar do zero

1. Clonar ou extrair o repositório. Iniciar o Docker com contêineres Linux e Compose. Abrir um terminal na pasta que contém `docker-compose.yml`. Garantir acesso à internet para obter as imagens, instalar as dependências da imagem e consultar a API pública. Não é necessário instalar Python no computador nem obter token.
2. Se a porta 4200 estiver ocupada, criar um arquivo `.env` com a linha `PREFECT_PORT=4210` e acessar [localhost:4210](http://localhost:4210). Sem o arquivo, usar [localhost:4200](http://localhost:4200).
3. Construir e iniciar os dois serviços.

```sh
docker compose up --build -d
docker compose ps
docker compose logs runner
```

O comando `docker compose up --build` também funciona e mantém os logs no terminal. Aguardar o servidor ficar `healthy` e o runner anunciar `ModelRadar/diario`. A inicialização registra o agendamento. Para obter dados imediatamente, disparar uma execução.

4. Na interface, abrir **Deployments > diario > Run > Quick run**. Selecionar **View run** e observar **Logs** e **Task Runs** até as três tarefas ficarem em `Completed`. Como alternativa, executar o primeiro comando abaixo. O segundo consulta o banco após a conclusão.

```sh
docker compose exec runner prefect deployment run ModelRadar/diario --watch
docker compose exec runner python -m src.check
```

5. Abrir no computador os arquivos do dia, substituindo `AAAA-MM-DD` pela data UTC indicada nos logs.

| Caminho | Conteúdo |
|---|---|
| `dados/bronze/AAAA-MM-DD.json` | Data, limite e respostas originais por filtro da última coleta completa |
| `dados/silver/radar.sqlite` | Catálogo e observações diárias |
| `dados/gold/radar.sqlite` | Indicadores e visões SQL de tendências, crescimento e lançamentos |
| `dados/gold/semana-AAAA-MM-DD.html` e `.txt` | Boletim criado pelo fluxo semanal ou por `docker compose exec runner python -m src.briefing` |
| `dados/gold/AAAA-MM-DD.md` | Cobertura, ranking, comparação histórica e links dos modelos |

Para encerrar, executar `docker compose down`. O volume nomeado conserva o histórico do Prefect e a pasta `dados/` continua no computador. O agendamento depende dos serviços em execução. Evitar a opção `-v` para preservar o volume.

## Arquitetura e decisões

```mermaid
flowchart LR
    H[API do Hugging Face] --> B[Bronze]
    B --> J[JSON diário]
    J --> S[Silver]
    S --> D[(SQLite Silver)]
    D --> G[Gold]
    G --> M[Relatório Markdown]
    G --> A[(SQLite Gold)]
    A --> R[Boletim semanal]
    A --> C[Claude Code e Codex via MCP]
    R --> E[SMTP opcional]
    P[Prefect] -.-> B
    P -.-> S
    P -.-> G
```

- **Orquestração**. [src/flow.py](src/flow.py) fixa a referência UTC no início. O servidor hospeda a API e a interface. O runner usa `serve` para registrar e executar o fluxo em processos locais. Prefect 3.7.6 com Python 3.12 nos dois serviços permite incluir agenda, estados e novas tentativas no código Python. O limite global e o limite local são um para serializar gravações.
- **Bronze**. [src/bronze.py](src/bronze.py) usa HTTPX para consultar `GET https://huggingface.co/api/models` com `pipeline_tag`, `sort` alternando entre `downloads`, `trendingScore` e `createdAt`, `direction=-1`, `limit` e `expand`. Há tempo limite de 20 segundos por operação de rede. Falhas de transporte, HTTP 408, 429 e 5xx permitem duas novas tentativas do lote, após 3 e 10 segundos. Uma resposta vazia, inválida ou sem identificador interrompe a coleta. Após 18 consultas válidas, substituir o JSON por meio de arquivo temporário.
- **Silver**. [src/silver.py](src/silver.py) trata datas, contadores, tags e categorias. Em caso de sobreposição, usar os metadados da primeira leitura e manter todas as associações do lote. Licenças e formatos são extraídos de tags explícitas. Contadores desconhecidos ficam nulos. Uma transação executa UPSERT em `models` por `model_id` e em `model_snapshots` por `(model_id, reference_date)`. Referências anteriores preservam o estado mais recente. O modelo continua no histórico se sair da amostra.
- **Gold**. [src/gold.py](src/gold.py) consulta a última observação estritamente anterior de cada modelo. Ordenar por downloads, curtidas e identificador torna o ranking determinístico para os mesmos dados. Na primeira data, apresentar a linha de base. Nas demais, separar entrada no histórico, criação do repositório, mudança de revisão, metadados e variações dos contadores. O Markdown também é substituído por meio de arquivo temporário.

SQLite mantém a solução local simples, com um único escritor. A transação cobre as duas tabelas. Cada arquivo tem substituição individual. Se a Gold falhar depois da gravação do banco, corrigir a causa, reexecutar a mesma data e conferir o estado no Prefect antes de usar o relatório.

### Consultar as camadas no SQLite

A primeira gravação da Silver migra automaticamente o antigo `dados/radar.sqlite` após verificar a integridade. Parar o gravador antigo antes da atualização. Se existirem dois bancos ou arquivos de transação antigos, a migração é interrompida para evitar sobrescrita. O JSON permanece na Bronze para conservar os dados de origem.

Usar [ATTACH DATABASE](https://www.sqlite.org/lang_attach.html) em uma conexão vazia, a partir da raiz, para acessar os dois arquivos pelos nomes `silver` e `gold`. Esses nomes duram enquanto a conexão estiver aberta. As tabelas e visões persistem nos arquivos. O [roteiro SQL](docs/guias/consultas.sql) inclui exemplos de comparação entre as camadas.

```sql
ATTACH DATABASE 'dados/silver/radar.sqlite' AS silver;
ATTACH DATABASE 'dados/gold/radar.sqlite' AS gold;
SELECT * FROM silver.models LIMIT 5;
SELECT * FROM gold.tendencias ORDER BY reference_date DESC, trending_score DESC LIMIT 10;
```

A Gold recalcula os indicadores do histórico local em uma transação para refletir eventuais datas retroativas. A tabela `indicadores` possui uma linha por data, tarefa e modelo. A visão `crescimento` requer dois dias consecutivos. Após uma lacuna, o Markdown ainda compara com a última leitura conhecida na seção completa, mas exclui esse intervalo do ranking de alta diária. A variação do contador pode incluir a saída de downloads antigos da janela da fonte. A visão `lancamentos` inclui repositórios criados no dia observado. O boletim pesquisa criações nos sete dias do período.

## Agenda e parâmetros

| Configuração | Padrão | Como alterar |
|---|---|---|
| Agenda | 08h em America/Sao_Paulo | Definir `RADAR_CRON=0 9 * * *` em `.env` para executar às 09h e aplicar `docker compose up -d` |
| Boletim | Segunda às 09h em America/Sao_Paulo | Configurar `BOLETIM_CRON`. O envio por SMTP fica desativado até configurar `RADAR_EMAIL=1` |
| Porta da interface | 4200 | Usar `PREFECT_PORT` em `.env` e recriar com `docker compose up -d` |
| `limit` | 10 por categoria e ordenação | Em **Custom run**, informar um inteiro entre 1 e 100 |
| `reference_date` | Dia UTC da execução | Em **Custom run**, indicar uma data ISO como `2026-12-22` somente se desejar rotular a consulta atual com essa referência |

Alterar a referência não reconstrói o catálogo de outra data. Para validar dias diferentes sem contaminar o histórico real, usar os testes com a amostra local.

## Interpretar a amostra

| Categoria | Filtro aplicado |
|---|---|
| Geração de texto | `text-generation` |
| Reconhecimento de fala | `automatic-speech-recognition` |
| Síntese de voz | `text-to-speech` |
| Perguntas sobre documentos | `document-question-answering` |
| Geração de imagens | `text-to-image` |
| Geração de vídeos | `text-to-video` |

A categoria documental cobre perguntas sobre documentos e não identifica todos os modelos de OCR. Apenas os primeiros resultados de cada uma das três ordenações são coletados. Em categorias muito ativas, podem ocorrer mais lançamentos do que o limite entre duas coletas. A criação de um repositório pode anteceder sua publicação. Uma revisão pode alterar apenas a documentação. Downloads e curtidas não medem precisão ou compatibilidade com GPU.

A primeira coleta real de 22/12/2026 encontrou 60 modelos distintos. [openai-community/gpt2](https://huggingface.co/openai-community/gpt2) liderou a categoria de texto com 28.017.476 downloads e 3.811 curtidas na consulta. A repetição do dia pode atualizar contadores e acrescentar modelos. O JSON representa o último lote completo, enquanto a Gold reúne as últimas observações dos modelos vistos no dia. Por isso o total diário pode superar o limite de uma consulta.

Após ampliar a coleta, a execução `attentive-kittiwake` registrou 172 modelos distintos. A seguinte, `nickel-sparrow`, também trouxe 172, dos quais seis ainda não constavam na data. O total diário foi de 178 identificadores sem duplicatas. A captura a seguir documenta a primeira versão.

![Prévia da cobertura diária e do ranking de geração de texto](latex/figuras/gold.png)

## Explorar o Top 5 e o boletim

Após a coleta, executar `docker compose exec runner python -m src.sizes` para completar os tamanhos ausentes no Top 5 a partir do inventário público da revisão. Executar `docker compose exec runner python -m src.briefing` e abrir o HTML da semana em `dados/gold`. O boletim preserva a versão em texto e o destinatário configurado localmente.

Pedir aos agentes a [mesma consulta](docs/testes/pergunta.txt). Consultar as [seis tabelas de resultados](resultados/) ou conferir as respostas completas do [Claude Code](docs/testes/claude.md) e do [GPT no Codex](docs/testes/codex.md). O critério é o maior contador de downloads observado na janela, com desempate por curtidas e identificador. O tamanho corresponde ao total SafeTensors ou a um arquivo identificado, que pode ser só um componente. A estimativa de VRAM exige considerar a execução.

## Verificar o funcionamento

Executar a suíte na imagem construída. Os testes usam [amostra controlada](tests/amostra.json), diretórios temporários e um servidor Prefect de teste. Acionar uma das opções abaixo.

```sh
docker compose exec runner python -m pytest -q
docker run --rm --network none -e PREFECT_SERVER_ANALYTICS_ENABLED=false modelradar-runner python -m pytest -q
```

A segunda opção supõe o nome padrão do projeto Compose. Para inspecionar os estados esperados de falha, executar `docker compose exec runner python -m pytest -q -s tests/test_flow.py`. Nos cenários simulados, os logs de erro são intencionais. Conferir o resultado final do Pytest.

| Verificação | Resultado de 22/12/2026 |
|---|---|
| Versão inicial, CLI e interface | Quatro execuções concluídas. [Agenda](latex/figuras/agenda.png), [tarefas](latex/figuras/tarefas.png) e [logs](latex/figuras/logs.png) |
| Disparo automático em cópia limpa | Usar em ambiente isolado `RADAR_CRON=* * * * *` durante a verificação. Às 15h29 de São Paulo, a execução automática `determined-bustard` concluiu as três tarefas com 60 modelos. O projeto principal manteve a agenda diária |
| Versão inicial, repetir a data e consultar `python -m src.check` | 60 linhas, 60 identificadores distintos e 0 duplicatas |
| Executar `docker compose up --force-recreate -d` | As quatro execuções persistiram. Os hashes SHA-256 de SQLite, JSON e Markdown permaneceram iguais |
| Histórico controlado | Mesmo modelo em datas diferentes, atualização no mesmo dia, retorno após ausência e preservação do estado atual |
| Respostas HTTP controladas | Recuperação de 503 e 429. Três 503 consecutivos encerraram o fluxo em `Failed`. HTTP 400 e lista vazia falharam sem repetição |
| Coleta ampliada | 178 identificadores distintos no dia e 53 repositórios com data de criação em 22/12. Uma única data real, sem ranking local de crescimento |
| Boletim semanal | Execução `immortal-crow` concluída com prévia local. No ensaio SMTP com TLS, o [Mailpit recebeu um boletim](latex/figuras/boletim-mailpit.png) em duas solicitações na mesma semana |
| Agentes via MCP | [Claude Code](latex/figuras/mcp-claude.png) e [GPT no Codex](latex/figuras/mcp-codex.png) retornaram cinco modelos por categoria. [30 linhas conferidas por cliente](latex/figuras/conferencia.png) |
| Suíte ampliada sem rede | [24 testes aprovados em 16,78 s](latex/figuras/testes-ampliados.png), incluindo migração, comparação entre datas e MCP por stdio |
| Clone limpo do GitHub | Em 23/12/2026 (UTC), `docker compose up --build -d` em uma pasta nova, com projeto e porta próprios. Duas coletas reais (`attentive-lizard` e `outgoing-crayfish`) concluídas. `src.check` retornou 172 observações, 172 distintos e 0 duplicatas após cada uma |

Para repetir a consulta nos dois clientes e receber o boletim em uma caixa local sem credenciais pessoais de e-mail, seguir o [guia de testes e capturas](docs/testes/validacao.md).

Se o deployment não aparecer, conferir `docker compose logs prefect-server runner` e verificar a porta configurada. Em caso de falha na Bronze, verificar o código HTTP e a conectividade do contêiner. Uma coleta malsucedida conserva os arquivos anteriores. Conferir a data e o estado da execução antes de interpretar o resultado.

## Relatório e referências

Para recompilar com TeX Live, entrar em [latex](latex/) e executar `latexmk -pdf main.tex`. O comando resolve as citações de [refs.bib](latex/refs.bib) com BibTeX e aplica o estilo `apalike-sol` do modelo REIC. Para compilar manualmente, executar `pdflatex main.tex`, depois `bibtex main` e mais duas vezes `pdflatex main.tex`. Após a conferência, copiar `main.pdf` para `docs/ModelRadar.pdf`.

Consultar a [listagem de modelos do Hub](https://huggingface.co/docs/huggingface_hub/en/package_reference/hf_api#huggingface_hub.HfApi.list_models), o [catálogo de tarefas](https://huggingface.co/tasks), a [execução local do Prefect](https://docs.prefect.io/v3/how-to-guides/deployment_infra/run-flows-in-local-processes), o [Docker Compose](https://docs.docker.com/compose/) e o [UPSERT do SQLite](https://www.sqlite.org/lang_upsert.html).

## Capturas da execução

Imagens de 22/12/2026, também usadas no [relatório](docs/ModelRadar.pdf). O [guia de testes e capturas](docs/testes/validacao.md) descreve como reproduzir cada uma.

**Deployments no Prefect.** Coleta diária às 08h e boletim às segundas-feiras às 09h, horário de São Paulo.

![Fluxos ModelRadar/diario e Boletim/semanal no Prefect](latex/figuras/fluxos.png)

**Execução diária.** Tarefas Bronze, Silver e Gold concluídas.

![Task Runs de uma execução concluída](latex/figuras/tarefas.png)

**Coleta ampliada.** 172 modelos no lote e 178 identificadores no dia.

![Logs da execução nickel-sparrow](latex/figuras/logs-ampliados.png)

**Integridade e testes.** Bancos íntegros, zero duplicatas e 24 testes aprovados sem rede.

![Verificação SQLite e Pytest no terminal](latex/figuras/testes-ampliados.png)

**Agentes via MCP.** Claude Code e GPT no Codex consultando a ferramenta `destaques`.

![Consulta pelo Claude Code](latex/figuras/mcp-claude.png)

![Consulta pelo GPT no Codex](latex/figuras/mcp-codex.png)

**Boletim semanal.** Mensagem recebida no Mailpit pelo ensaio SMTP com TLS.

![Boletim aberto no Mailpit](latex/figuras/boletim-mailpit.png)
