# ModelRadar | Atualização para a edição do pitch

Lucas Zegrine Duarte | lucas.zegrine@gmail.com

PUC Minas | Engenharia de Inteligência Artificial e MLOps | Orquestração de Workflow

## Orientação para o agente responsável pelo vídeo

Usar a versão de 5 min 11,5 s como base de edição. Manter a abertura, a autoria na tela, a demonstração do Prefect e o formato 1280 × 720 a 30 fps. Conservar a versão anterior e produzir os novos cortes em uma pasta separada. Manter o vídeo sem locução até a etapa de gravação definida pelo autor. Atualizar o roteiro, os tempos, as legendas e os arquivos de montagem juntos.

O novo argumento central é uma descoberta da coleta real. Em 22/12/2026, o repositório Qwen/Qwen-Image-2.1 ficou em 11º por downloads na amostra de imagens e em primeiro por tendência. O filtro antigo teria perdido esse candidato. Mostrar como a mudança de coleta chega ao usuário em uma pergunta feita a dois agentes e em um e-mail semanal.

## Melhorias desde a v2

1. Ampliar a coleta de seis para 18 consultas. Preservar o Top 10 de downloads por categoria e incluir tendências e criações recentes.
2. Apresentar a Bronze em JSON, o histórico em `dados/silver` e os indicadores em `dados/gold`. Demonstrar 178 registros únicos a partir de lotes de 172.
3. Distinguir novidade de crescimento. Houve 53 repositórios criados na data. Para alta diária, mostrar um caso controlado de 10 para 30 downloads, pois a coleta real cobre um dia.
4. Trocar as telas escuras do Prefect pelas [capturas claras](../../latex/figuras/agenda.png). Mostrar os dois agendamentos e manter o disparo ao vivo.
5. Levar a suíte de 11 a 24 testes. Destacar seleção por categoria, isolamento por revisão e as versões HTML e texto do boletim.
6. Mostrar a [mesma pergunta](../../docs/testes/pergunta.txt) no Claude Code e no GPT via Codex. Exibir os cinco primeiros de cada tipo em texto, reconhecimento de fala, síntese de voz, documentos, imagens e vídeos. Ampliar uma tabela por vez.
7. Explicar diferencial, downloads, curtidas, tamanho e link. Mostrar a [conferência com a Gold](../../latex/figuras/conferencia.png) dos 30 registros de cada cliente. Evitar exibir a pontuação interna da fonte como medida de desempenho.
8. Distinguir os 11 totais SafeTensors, os 18 arquivos individuais e o caso sem tamanho disponível. Não prometer que um modelo cabe na GPU.
9. Mostrar a personalização do e-mail por categoria, indicador e quantidade. Usar a edição HTML em [desktop](../../latex/figuras/email-640.png) e [celular](../../latex/figuras/email-375.png), com o link de acesso à ficha. A entrega local tem texto alternativo e proteção contra repetição semanal.
10. Concluir com uma decisão de uso. Entre os cinco de imagem, o quarto em downloads lidera em curtidas. Abrir sua ficha e conferir se atende aos requisitos do projeto.

## Montagem sugerida

Os tempos da coluna esquerda referem-se à versão anterior. Substituir as falas correspondentes nos blocos existentes. Inserir os dois novos blocos antes das decisões técnicas. Com 45 segundos de agentes e 35 de e-mail, a duração estimada passa a 6 min 31,5 s. Medir a duração final durante a montagem.

| Posição original | Ação de edição | Evidência |
|---|---|---|
| 00:00 a 00:49 | Manter a pergunta sobre novidades e a distinção entre criação, primeira observação e revisão. Retirar promessas de horas economizadas sem medição. | Abertura e problema atuais |
| 00:49 a 01:29 | Atualizar o diagrama para seis categorias, três ordenações e dois arquivos SQLite. Mostrar o MCP e o boletim saindo da Gold. | [Consultas SQL](../../docs/guias/consultas.sql) |
| 01:29 a 01:53 | Manter o Compose principal com dois serviços. Apresentar as credenciais de e-mail e as contas de IA como opcionais. | [Instruções](../../README.md) |
| 01:53 a 02:16 | Exibir a coleta diária às 08h e o boletim às segundas-feiras às 09h, horário de São Paulo. | [Fluxos](../../latex/figuras/fluxos.png) e [agenda semanal](../../latex/figuras/agenda-semanal.png) |
| 02:16 a 02:47 | Preservar o gesto de disparo real. Se usar o vídeo antigo, identificar a execução inicial antes de cortar para a coleta ampliada. Não montar duas execuções como se fossem uma só. | [Logs da coleta ampliada](../../latex/figuras/logs-ampliados.png) |
| 02:47 a 03:16 | Mostrar a diferença entre 172 itens distintos no lote e 178 no dia. Exibir o total e a coluna de duplicatas. | [Verificação no terminal](../../latex/figuras/testes-ampliados.png) |
| 03:16 a 03:43 | Manter a recuperação das falhas HTTP 429 e 503 e o encerramento após três 503. Atualizar de 11 para 24 testes. Na simulação com uma falha inicial recuperada, são 19 chamadas para concluir 18 consultas. | [Testes do fluxo](../../tests/test_flow.py) |
| 03:43 a 04:24 | Substituir a tela antiga de 60 modelos pelo caso de imagem. Destacar o ganho de 112 modelos no último lote e o caso do 11º por downloads e 1º por tendência. | [Relatório, página 5](../../docs/ModelRadar.pdf) |
| Inserir 45 s | Mostrar as duas consultas, primeiro o Claude Code, depois o GPT no Codex. Aproximar as linhas de ferramentas e os resultados. | [Claude Code](../../latex/figuras/mcp-claude.png) e [GPT no Codex](../../latex/figuras/mcp-codex.png) |
| Inserir 35 s | Mostrar a caixa com uma mensagem e abrir o boletim. Ampliar o cabeçalho e os dois primeiros destaques. | [Caixa Mailpit](../../latex/figuras/caixa-mailpit.png) e [mensagem](../../latex/figuras/boletim-mailpit.png) |
| 04:24 a 05:11 | Atualizar as decisões e a conclusão. Manter nome, curso e instituição. Encerrar com o benefício para quem seleciona modelos. | [Relatório, páginas 6 a 9 e conclusão](../../docs/ModelRadar.pdf) |

## Falas prontas para adaptar

### Solução e coleta

“O ModelRadar acompanha seis categorias do Hugging Face. Para cada categoria, busca até dez modelos em três listas. Uma mostra os mais baixados, outra mostra as tendências do Hub e a terceira traz os repositórios criados mais recentemente. São dezoito consultas. A Bronze preserva a resposta original. A Silver reúne os identificadores e guarda o histórico diário. A Gold calcula os indicadores em um segundo arquivo SQLite e alimenta o relatório, os agentes e o boletim.”

### Demonstração e idempotência

“Aqui, a coleta trouxe 172 modelos distintos. A execução anterior também tinha 172. Seis identificadores entraram na nova seleção, enquanto seis anteriores ficaram de fora. Como o histórico conserva todos os modelos vistos naquela data, o dia chegou a 178 linhas. A consulta ao banco confirma 178 identificadores diferentes e zero duplicatas.”

### Descoberta no ranking

“Na lista de imagens, o Qwen Image 2.1 publicado pela organização Qwen ficou em décimo primeiro lugar por downloads. Na lista de tendências do Hub, ficou em primeiro na amostra. Se a equipe olhasse apenas os dez mais baixados, esse repositório passaria despercebido. A amostra também identificou 53 repositórios criados naquele dia. Para medir o crescimento dos downloads, é preciso observar o mesmo modelo em dois dias consecutivos. Essa parte foi validada com dados controlados.”

### Consulta ao Claude Code e ao GPT

“Pedi ao Claude Code e ao GPT no Codex os cinco modelos mais baixados de cada categoria. Os dois consultaram a mesma base pelo MCP. A resposta traz um diferencial, os downloads, as curtidas, o tamanho e o link. Em cada cliente, as trinta linhas coincidiram com os dados da Gold. No caso de documentos, por exemplo, o segundo modelo se destaca pela leitura de faturas. A medida de tamanho exige atenção. Em onze casos temos o total SafeTensors. Em dezoito temos um arquivo, às vezes só um componente. Em um caso a fonte não trouxe essa informação.”

### E-mail

“Posso pedir ao assistente que o boletim mostre só os cinco modelos de imagem mais baixados. Aqui está o e-mail recebido no Mailpit. O primeiro tem mais de dez milhões de downloads. Já o quarto, o Stable Diffusion XL, lidera em curtidas entre os cinco. Clico no nome para conferir a ficha e decidir qual testar. Repeti o envio para a mesma semana e a caixa continuou com uma única mensagem.”

### Decisões e encerramento

“O Prefect organiza a coleta e a rotina semanal. O SQLite mantém os dados acessíveis localmente. O boletim usa regras determinísticas e funciona sem uma API de inteligência artificial. Para explorar a amostra, os agentes recebem as informações pelas ferramentas do MCP. O ganho para a equipe é descobrir um candidato, conferir a evidência e decidir o que vale testar.”

## Cuidados de edição

- Distinguir o repositório Qwen/Qwen-Image-2.1 de Comfy-Org/Qwen-Image-2.1. São identificadores diferentes.
- Distinguir a posição nas tendências da taxa diária de crescimento. O Top 5 enviado aos provedores usa downloads.
- Informar que a janela contém um dia real. Preservar o rótulo de exemplo controlado nas comparações de datas.
- Identificar o recebimento como teste SMTP local no Mailpit. Os clientes foram testados por linha de comando. As imagens mostram o evento MCP e o Markdown renderizado da resposta. Não atribuir as capturas ao Gmail ou ao ChatGPT Web.
- Manter somente e-mail e agentes como canais do usuário. Não incluir o canal de mensageria pausado.
- Usar os prints originais, ocultar dados de sessão e nunca exibir senhas, arquivos de configuração pessoal ou conversas externas.
