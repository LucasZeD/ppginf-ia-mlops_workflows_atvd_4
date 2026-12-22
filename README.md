# ModelRadar

**Lucas Zegrine Duarte** · lucas.zegrine@gmail.com

PUC Minas | Pós-graduação em Engenharia de Inteligência Artificial e MLOps | Orquestração de Workflow

Um modelo apareceu hoje entre os mais baixados. Quando o repositório foi criado? Ele já havia aparecido antes? Houve uma revisão? O ModelRadar consulta os metadados públicos do Hugging Face, guarda observações diárias em SQLite e produz um relatório com rankings e links. Nenhum peso de modelo é transferido.

[Relatório da atividade](ModelRadar.pdf) · [Requisitos e avaliação](docs/requisitos.md) · [Roteiro com marcações de tempo](divulgation/roteiro.md)

## Pitch em vídeo

[Abrir ou baixar o pitch de 6 min 12 s](divulgation/ModelRadar.mp4). Se o navegador do repositório não exibir o vídeo, selecionar **Download raw file** ou abrir `divulgation/ModelRadar.mp4` após clonar o projeto. O MP4 contém vídeo H.264 e áudio AAC. O acesso acompanha o do repositório. A narração é sintética em português, produzida localmente com Piper. A gravação do disparo real começa em **02:34**.

## Executar do zero

1. Clonar ou extrair o repositório. Iniciar o Docker com contêineres Linux e Compose. Abrir um terminal na pasta que contém `docker-compose.yml`. Garantir acesso à internet para obter as imagens, instalar as dependências da imagem e consultar a API pública. Não é necessário instalar Python no computador nem obter token.
2. Se a porta 4200 estiver ocupada, criar um arquivo `.env` com a linha `PREFECT_PORT=4210` e acessar [localhost:4210](http://localhost:4210). Essa foi a configuração da demonstração. Sem o arquivo, usar [localhost:4200](http://localhost:4200).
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
| `dados/radar.sqlite` | Catálogo e observações diárias |
| `dados/gold/AAAA-MM-DD.md` | Cobertura, ranking, comparação histórica e links dos modelos |

Para encerrar, executar `docker compose down`. O volume nomeado conserva o histórico do Prefect e a pasta `dados/` continua no computador. O agendamento depende dos serviços em execução. Evitar a opção `-v` para preservar o volume.

## Arquitetura e decisões

```mermaid
flowchart LR
    H[API do Hugging Face] --> B[Bronze]
    B --> J[JSON diário]
    J --> S[Silver]
    S --> D[(SQLite)]
    D --> G[Gold]
    G --> M[Relatório Markdown]
    P[Prefect] -.-> B
    P -.-> S
    P -.-> G
```

- **Orquestração**. [src/flow.py](src/flow.py) fixa a referência UTC no início. O servidor hospeda a API e a interface. O runner usa `serve` para registrar e executar o fluxo em processos locais. Prefect 3.7.6 com Python 3.12 nos dois serviços permite incluir agenda, estados e novas tentativas no código Python. O limite global e o limite local são um para serializar gravações.
- **Bronze**. [src/bronze.py](src/bronze.py) usa HTTPX para consultar `GET https://huggingface.co/api/models` com `pipeline_tag`, `sort=downloads`, `direction=-1`, `limit` e `expand`. Há tempo limite de 20 segundos por operação de rede. Falhas de transporte, HTTP 408, 429 e 5xx permitem duas novas tentativas do lote, após 3 e 10 segundos. Uma resposta vazia, inválida ou sem identificador interrompe a coleta. Após seis consultas válidas, substituir o JSON por meio de arquivo temporário.
- **Silver**. [src/silver.py](src/silver.py) trata datas, contadores, tags e categorias. Em caso de sobreposição, usar os metadados da primeira leitura e manter todas as associações do lote. Licenças e formatos são extraídos de tags explícitas. Contadores desconhecidos ficam nulos. Uma transação executa UPSERT em `models` por `model_id` e em `model_snapshots` por `(model_id, reference_date)`. Referências anteriores preservam o estado mais recente. O modelo continua no histórico se sair da amostra.
- **Gold**. [src/gold.py](src/gold.py) consulta a última observação estritamente anterior de cada modelo. Ordenar por downloads, curtidas e identificador torna o ranking determinístico para os mesmos dados. Na primeira data, apresentar a linha de base. Nas demais, separar entrada no histórico, criação do repositório, mudança de revisão, metadados e variações dos contadores. O Markdown também é substituído por meio de arquivo temporário.

SQLite mantém a solução local simples, com um único escritor. A transação cobre as duas tabelas. Cada arquivo tem substituição individual. Se a Gold falhar depois da gravação do banco, corrigir a causa, reexecutar a mesma data e conferir o estado no Prefect antes de usar o relatório.

## Agenda e parâmetros

| Configuração | Padrão | Como alterar |
|---|---|---|
| Agenda | 08h em America/Sao_Paulo | Definir `RADAR_CRON=0 9 * * *` em `.env` para executar às 09h e aplicar `docker compose up -d` |
| Porta da interface | 4200 | Usar `PREFECT_PORT` em `.env` e recriar com `docker compose up -d` |
| `limit` | 10 por categoria | Em **Custom run**, informar um inteiro entre 1 e 100 |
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

A categoria documental cobre perguntas sobre documentos e não identifica todos os modelos de OCR. O recorte por downloads favorece modelos populares. A criação de um repositório pode anteceder sua publicação. Uma revisão pode alterar apenas a documentação. Downloads e curtidas não medem precisão ou compatibilidade com GPU.

A primeira coleta real de 22/12/2026 encontrou 60 modelos distintos. [openai-community/gpt2](https://huggingface.co/openai-community/gpt2) liderou a categoria de texto com 28.017.476 downloads e 3.811 curtidas na consulta. A repetição do dia pode atualizar contadores e acrescentar modelos. O JSON representa o último lote completo, enquanto a Gold reúne as últimas observações dos modelos vistos no dia. Por isso o total diário pode superar o limite de uma consulta.

![Prévia da cobertura diária e do ranking de geração de texto](latex/figuras/gold.png)

## Verificar o funcionamento

Executar a suíte na imagem construída. Os testes usam [amostra controlada](tests/amostra.json), diretórios temporários e um servidor Prefect de teste. Acionar uma das opções abaixo.

```sh
docker compose exec runner python -m pytest -q
docker run --rm --network none -e PREFECT_SERVER_ANALYTICS_ENABLED=false modelradar-runner python -m pytest -q
```

A segunda opção supõe o nome padrão do projeto Compose. Para inspecionar os estados esperados de falha, executar `docker compose exec runner python -m pytest -q -s tests/test_flow.py`. Nos cenários simulados, os logs de erro são intencionais. Conferir o resultado final do Pytest.

| Verificação | Resultado de 22/12/2026 |
|---|---|
| Disparo manual pela CLI e pela interface | Quatro execuções concluídas. [Agenda](latex/figuras/agenda.png), [tarefas](latex/figuras/tarefas.png) e [logs](latex/figuras/logs.png) |
| Disparo automático em cópia limpa | Usar em ambiente isolado `RADAR_CRON=* * * * *` durante a verificação. Às 15h29 de São Paulo, a execução automática `determined-bustard` concluiu as três tarefas com 60 modelos. O projeto principal manteve a agenda diária |
| Repetir a data e consultar `python -m src.check` | 60 linhas, 60 identificadores distintos e 0 duplicatas |
| Executar `docker compose up --force-recreate -d` | As quatro execuções persistiram. Os hashes SHA-256 de SQLite, JSON e Markdown permaneceram iguais |
| Histórico controlado | Mesmo modelo em datas diferentes, atualização no mesmo dia, retorno após ausência e preservação do estado atual |
| Respostas HTTP controladas | Recuperação de 503 e 429. Três 503 consecutivos encerraram o fluxo em `Failed`. HTTP 400 e lista vazia falharam sem repetição |
| Suíte sem rede | 11 testes aprovados em 15,56 s |

Se o deployment não aparecer, conferir `docker compose logs prefect-server runner` e verificar a porta configurada. Em caso de falha na Bronze, verificar o código HTTP e a conectividade do contêiner. Uma coleta malsucedida conserva os arquivos anteriores. Conferir a data e o estado da execução antes de interpretar o resultado.

## Relatório e referências

Para recompilar com TeX Live, entrar em [latex](latex/), executar `pdflatex main.tex` duas vezes e copiar `main.pdf` para a raiz como `ModelRadar.pdf`. A classe SBC 2025 do modelo REIC e as capturas acompanham o fonte.

Consultar a [listagem de modelos do Hub](https://huggingface.co/docs/huggingface_hub/en/package_reference/hf_api#huggingface_hub.HfApi.list_models), o [catálogo de tarefas](https://huggingface.co/tasks), a [execução local do Prefect](https://docs.prefect.io/v3/how-to-guides/deployment_infra/run-flows-in-local-processes), o [Docker Compose](https://docs.docker.com/compose/) e o [UPSERT do SQLite](https://www.sqlite.org/lang_upsert.html).
