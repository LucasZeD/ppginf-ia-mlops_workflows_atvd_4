# Roteiro do pitch do ModelRadar

Lucas Zegrine Duarte | lucas.zegrine@gmail.com | PUC Minas

[Abrir o vídeo](ModelRadar.mp4). Narração sintética local em português com Piper, voz pt_BR-faber-medium. A demonstração usa uma gravação da interface real.

## 00:00  ModelRadar

*Apresentar a pergunta inicial e a autoria.*

Como saber se um modelo de inteligência artificial acabou de ser publicado, ou se ele apenas apareceu hoje entre os mais baixados? Essa é a pergunta que motiva o Model Radar, projeto de Lucas Zegrine Duarte para a disciplina de Orquestração de Workflow, na PUC Minas. O objetivo é transformar consultas ao catálogo público da Hugging Face em um histórico diário que possa ser conferido e reproduzido.

## 00:24  O problema da primeira observação

*Distinguir três tipos de evento.*

Imagine uma equipe que procura modelos para transcrever entrevistas. Hoje ela anota dez opções, mas amanhã um nome diferente aparece no topo da lista. Sem guardar as consultas anteriores, fica difícil dizer o que aconteceu. O radar registra quando o modelo foi visto pela primeira vez, a data de criação informada pela fonte e as mudanças de revisão. São três evidências diferentes para orientar a investigação.

## 00:49  Seis recortes do catálogo

*Indicar as tarefas e os limites de consulta.*

A coleta cobre geração de texto, reconhecimento e síntese de fala, perguntas sobre documentos, geração de imagens e de vídeos. Para documentos, a tarefa é responder a perguntas com base no conteúdo de uma página. Esse filtro não cobre todo o universo de reconhecimento óptico de caracteres. O limite padrão é de dez resultados por consulta. Os dados vêm ordenados por downloads, e apenas os metadados são transferidos.

## 01:17  Três etapas, uma referência diária

*Percorrer o fluxo de dados.*

O fluxo segue a arquitetura medalhão. A camada bronze conserva as respostas em um arquivo por dia. A camada prata, chamada Silver no código, valida os registros e consolida o histórico em um banco local. Por último, a camada ouro, ou Gold, gera o relatório para leitura. A data de referência é definida uma única vez, em tempo universal, para que uma execução iniciada perto da meia-noite não crie arquivos de dias diferentes.

## 01:44  Do repositório ao agendamento

*Executar `docker compose up --build -d` e `docker compose ps`.*

Para reproduzir o projeto, basta abrir um terminal na raiz do repositório e subir os serviços com o comando exibido na tela. O servidor do Prefect mantém a agenda, a interface e o histórico operacional. Assim que a verificação de saúde responde, o segundo contêiner registra o fluxo e passa a aguardar trabalho. Essa divisão permite usar a mesma versão do Prefect nos dois serviços e dispensa uma fila externa.

## 02:09  Uma execução por vez

*Abrir Deployments, diario e conferir Schedules.*

Na tela de agendamentos, a próxima execução aparece em amarelo. A chave verde à direita confirma que a agenda está ativa, todos os dias às oito da manhã, no horário de São Paulo. Mais abaixo, o limite de concorrência é um. Desse modo, se houver dois pedidos de execução, o segundo aguarda. Essa decisão simplifica o acesso ao banco e protege a substituição dos arquivos do dia.

## 02:34  Demonstração pelo Prefect

*Selecionar Run, Quick run e View run. Acompanhar Logs e Task Runs.*

Nesta gravação, a opção de execução rápida cria uma nova rodada com os parâmetros padrão. Ao abrir a notificação, aparece primeiro o estado agendado. Em seguida, o executor assume o trabalho. Observe a passagem pelas três tarefas no gráfico. Nos registros, é possível conferir a quantidade de cada consulta, o total gravado no banco e o caminho do relatório produzido. Ao final, as três tarefas aparecem concluídas.

## 03:02  Como ler os registros

*Conferir os registros da execução fancy-jacamar.*

Vamos conferir o que acabou de acontecer. A primeira linha de controle registra a data e o limite. Em seguida, a camada bronze registra dez itens por categoria. Se uma consulta falhasse, o arquivo anterior seria preservado. Só depois de obter o lote completo é que a aplicação publica o novo arquivo. A etapa seguinte informa sessenta identificadores distintos, e a última confirma o processamento desses mesmos sessenta modelos.

## 03:29  Um registro por modelo e dia

*Explicar as chaves do SQLite.*

No banco de dados, cada modelo tem uma linha de estado atual, com primeira e última observação. Já na tabela de histórico, a chave combina identificador e data. Se o contador mudar durante o dia, uma nova coleta atualiza a linha correspondente. Em outra data, ela cria uma nova linha. Um modelo que sai da lista continua no histórico. As duas tabelas são atualizadas na mesma transação.

## 03:55  Como conferir a idempotência

*Executar `docker compose exec runner python -m src.check`.*

Na primeira coleta real, o banco registrou sessenta modelos. Depois de quatro execuções concluídas para a mesma data, a consulta encontrou sessenta linhas e sessenta identificadores distintos. A diferença foi zero. Também foram recriados os dois contêineres. O banco e os arquivos conservaram o mesmo conteúdo, e as quatro execuções permaneceram na interface. Assim é possível separar o número de execuções da quantidade de observações.

## 04:24  O que fazer quando a fonte falha

*Exibir os resultados de `docker compose exec runner python -m pytest -q -s`.*

Para testar a recuperação sem provocar erros no serviço público, os testes controlam as respostas de rede e executam o motor real de orquestração. Quando a primeira chamada retorna erro quinhentos e três, a nova tentativa funciona. O mesmo ocorre com o limite de acesso, código quatrocentos e vinte e nove. Com três erros seguidos, a execução termina em falha. O teste também confere que o arquivo anterior permanece intacto e que nenhum relatório novo é publicado.

## 04:53  O resultado da coleta

*Abrir o arquivo diário em dados/gold.*

Este é o arquivo produzido pela camada final. A tabela mostra os seis filtros e a cobertura de cada um. Como só existe uma data real no histórico, a indicação é de linha de base. Seria incorreto chamar os sessenta modelos de lançamentos. A comparação entre dias foi validada separadamente com uma amostra controlada, inclusive com um modelo que desaparece da seleção e volta depois.

## 05:19  Como interpretar o ranking

*Mostrar a classificação de texto e os links.*

Na categoria de geração de texto, o primeiro resultado foi o GPT dois, com mais de vinte e oito milhões de downloads registrados pela fonte. Cada nome leva à página original do modelo. A posição mostra popularidade dentro do recorte. Ela não informa se um modelo cabe na memória de uma placa de vídeo, tampouco se terá boa precisão em uma aplicação específica. Para decidir, ainda é necessário avaliar a tarefa e consultar a documentação do modelo.

## 05:48  Da observação à decisão

*Retomar a pergunta e concluir.*

Voltando à pergunta inicial, a entrada de um nome na lista é apenas a primeira evidência. Com o histórico, é possível verificar se o repositório já existia, se houve uma revisão ou se apenas os contadores mudaram. O resultado é uma lista rastreável para decidir o que investigar. O repositório inclui os comandos, os testes e um relatório de aula para reproduzir cada etapa do experimento.
