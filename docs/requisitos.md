# Trabalho final de Orquestração de Workflow

Lucas Zegrine Duarte | lucas.zegrine@gmail.com | PUC Minas

## 1. Requisitos funcionais

1. Automatizar um pipeline real de dados ou aprendizado de máquina com Prefect ou Airflow, por agenda ou evento.
2. Tratar falhas com novas tentativas ou ações de ciclo de vida.
3. Persistir resultados e expor o estado das execuções.
4. Para o ModelRadar, coletar metadados públicos por tarefa, consolidar modelos e produzir um relatório diário com histórico, indicadores e links.

## 2. Requisitos não funcionais

1. Executar a partir do repositório por comandos Docker.
2. Garantir idempotência, modularidade e legibilidade das etapas.
3. Dimensionar o escopo para trabalho individual. O enunciado admite até três integrantes e torna MLflow opcional, sempre com um orquestrador.
4. Para o ModelRadar, dispensar credenciais, limitar consultas, controlar concorrência e separar dados da aplicação dos metadados do Prefect.

## 3. Entregáveis

1. Disponibilizar o código em repositório público ou liberar visualização para `reinaldocm-prof` em repositório privado. Postar o endereço na plataforma.
2. Incluir documentação com problema, arquitetura, justificativas, execução do zero e decisões técnicas.
3. Incluir acesso a um pitch de 5 a 10 minutos com problema, solução, demonstração e decisões.
4. Complementar com fontes LaTeX, relatório em PDF, capturas e roteiro.

## 4. Critérios de aceite

| Critério | Pontos | Como conferir |
|---|---:|---|
| Pipeline | 30 | Subir pelo Compose, observar a agenda e o disparo manual, inspecionar as três tarefas e os arquivos, repetir a data, mudar a data em teste, provocar falhas e reiniciar os serviços. |
| Apresentação | 10 | Conferir duração, acesso, clareza do problema, demonstração funcional e justificativas da arquitetura. |
| Documentação | 10 | Reproduzir os comandos do README e localizar o diagrama, as decisões e as limitações. |

Os três critérios são obrigatórios. A ausência de vídeo ou documentação zera o respectivo critério. Fonte original nas seções 3, 5, 6 e 7 do [enunciado](enunciado/TRABALHO_FINAL_ORQUESTRACAO.pdf).
