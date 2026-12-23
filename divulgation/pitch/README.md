# Pitch do ModelRadar

Lucas Zegrine Duarte | lucas.zegrine@gmail.com | PUC Minas

Versão definitiva do pitch (terceira versão do roteiro), produzida com a skill `product-pitch` a partir das orientações de [atualizacao_pitch.md](atualizacao_pitch.md). O vídeo final tem narração sintética local com VoxCPM2 e dura 6 min 19 s. Ele está em [docs/ModelRadar.mp4](../../docs/ModelRadar.mp4), com legendas em [docs/ModelRadar.srt](../../docs/ModelRadar.srt), e publicado no [YouTube](https://youtu.be/2-Pq48Ue7P0).

## Arquivos

| Caminho | Conteúdo | No Git |
|---|---|---|
| `narrado/voxcpm2/` | Legenda, tempos e ajustes de pronúncia da narração final | Sim, sem o MP4, que está em `docs/` |
| `legendas/video_pitch_completo_falas.srt` | 73 falas com os tempos do vídeo mudo | Sim |
| `legendas/video_<bloco>.srt`, `legendas/video_pitch_completo.srt` | Saída do helper de tempos, com marcadores `[hold]` nos fades e nas pausas | Sim |
| `pitch_offsets.json` | Início e duração de cada bloco no vídeo mudo | Sim |
| `timeline.json` | Roteiro com falas, durações e ações visuais | Sim |
| `videos/` | Treze blocos mudos e o vídeo mudo completo (6 min 50,5 s) | Não, arquivos intermediários |
| `narrado/piper/`, `narrado/teste_voxcpm2/` | Narração alternativa com Piper e testes de voz não adotados | Não |

Formato do vídeo final: H.264 1280×720 a 30 fps, com áudio AAC mono. A duração respeita a faixa de 5 a 10 minutos de [docs/enunciado/requisitos.md](../../docs/enunciado/requisitos.md). Os tempos da tabela de blocos abaixo são do vídeo mudo. Na versão narrada, a velocidade de cada trecho foi ajustada à voz, e a demonstração do Prefect começa em 02:15.

## Melhorias e uso no pitch

| Melhoria desde a v2 | Uso no pitch |
|---|---|
| Ampliação de 6 para 18 consultas | Entra nos blocos 02 e 05 e é a base da descoberta do bloco 08 |
| Silver e Gold separadas | Entra nos blocos 02, 06 e 11, com um arquivo SQLite por camada |
| Tendências, crescimento e lançamentos | Entra no bloco 08 com o caso Qwen/Qwen-Image-2.1 e 53 criações. O crescimento aparece como exemplo controlado |
| MCP com Claude e GPT | Bloco 09 novo, com os eventos MCP dos dois clientes e a conferência de 30 linhas |
| Top 5 das seis categorias | Aparece no bloco 09 por meio de uma tabela, a de documentos, e das colunas da resposta. As seis tabelas completas não entram |
| Tamanho dos modelos | Entra no bloco 09 com 11 ST, 18 ARQ e 1 n/d e a ressalva de que tamanho não equivale a VRAM. A ferramenta `estimar_vram` não aparece |
| Personalização pelos agentes | Entra no bloco 10 pela ferramenta `alterar_regras` e pelo rodapé do e-mail. O vídeo não afirma que o agente alterou o ensaio |
| E-mail HTML responsivo e envio único | Bloco 10 novo, com as capturas do Mailpit em 640 e 375 px e a caixa com uma única mensagem |
| Prefect em tema claro | Todas as capturas do Prefect estão em tema claro. O tema não é citado na fala |
| De 11 para 24 testes | Entra no bloco 07 com a captura de 24 testes aprovados em 16,78 s |

O canal pausado de mensageria fica fora do pitch, conforme as orientações.

## Blocos

| Início | Bloco | Duração | Prova visual |
|---:|---|---:|---|
| 0:00 | 00_abertura | 17,7 s | Pergunta, nome do projeto e autoria (somente na tela) |
| 0:17 | 01_problema | 30,2 s | Top 10 real de fala, troca ilustrativa rotulada e corte do top 10 de imagens |
| 0:47 | 02_solucao | 44,5 s | Seis categorias × três listas, dois bancos SQLite e três saídas da Gold |
| 1:32 | 03_reproduzir | 25,1 s | `docker compose up`, `ps` e `logs runner` com os dois deployments |
| 1:57 | 04_agenda | 30,4 s | Capturas claras de `fluxos`, `agenda` e `agenda-semanal` |
| 2:27 | 05_demo | 27,7 s | Quick run real `steel-stallion` em tema claro, estados da API, Task Runs e Logs |
| 2:55 | 06_idempotencia | 39,4 s | Logs de `nickel-sparrow` (172 e 178), integridade sem duplicatas e esquema da Silver |
| 3:35 | 07_falhas | 37,1 s | Retentativas (19 chamadas para 18 consultas) e suíte com 24 testes |
| 4:12 | 08_descoberta | 35,9 s | Qwen/Qwen-Image-2.1: 11º em downloads e 1º em tendência. 53 lançamentos e crescimento controlado |
| 4:48 | 09_agentes | 40,9 s | Claude Code e GPT no Codex via MCP, conferência 30 de 30 e tamanhos |
| 5:28 | 10_boletim | 30,6 s | `alterar_regras`, Mailpit, e-mail em 640 e 375 px e envio único por semana |
| 5:59 | 11_decisoes | 30,3 s | Cinco decisões técnicas |
| 6:29 | 99_final | 20,7 s | Benefícios por perfil, próximo passo e autoria |

## Origem das evidências

- **Capturas do Prefect (bloco 05).** São do Quick run real `steel-stallion`, executado em 22/12/2026 às 17h44 com o código atual de 18 consultas. A interface foi fotografada em tema claro após a execução. Os estados mostrados vêm da API do Prefect: Scheduled, Pending após 8,9 s, Running após 9,8 s e Completed após 12,8 s. O vídeo mostra apenas as linhas com dez registros por consulta. O total diário dessa execução não aparece.
- **Dados.** `dados/` foi copiado antes da execução e restaurado depois. Os sete arquivos conferiram com os hashes SHA-256, e a Gold voltou a 178 registros em 22/12/2026.
- **Números de 172 e 178 (bloco 06).** Vêm da captura `latex/figuras/logs-ampliados.png` da execução `nickel-sparrow`, identificada na tela, e de `testes-ampliados.png`.
- **Rankings do bloco 08.** Foram consultados na tabela `indicadores` da Gold de 22/12/2026. A posição em tendência segue a ordenação do Hub, e a pontuação não é exibida como medida de desempenho.
- **Agentes e e-mail.** As imagens vêm das capturas do relatório (`mcp-claude`, `mcp-codex`, `conferencia`, `caixa-mailpit`, `email-640` e `email-375`). A tabela de documentos reproduz `docs/testes/claude.md`.
- **Envio único.** As respostas "Boletim enviado." e "Boletim já enviado nesta semana." reproduzem as mensagens de `src/briefing.py` documentadas em `docs/testes/validacao.md`. Elas não foram capturadas em tela.

## Limitações

- O vídeo não mostra o toast entre o clique em Quick run e a página da execução. Na primeira tentativa de gravação ao vivo, o Prefect manteve o tema escuro. Para não criar outra execução, a execução clara foi fotografada já concluída.
- O tempo de cada fala segue a estimativa de cerca de 65 ms por caractere. Medir a voz do Piper antes de sincronizar a narração.
- O crescimento diário foi validado apenas com dados controlados, porque existe uma única data real.

## Status

| Etapa | Situação |
|---|---|
| Roteiro v3 | Aprovado pelo autor em 22/12/2026 |
| Blocos e vídeo completo | Aprovados pelo autor em 22/12/2026 |
| Narração (Piper local) | Versão completa em `narrado/piper/`, não adotada |
| Teste VoxCPM2 | Amostras e piloto do bloco 08 em `narrado/teste_voxcpm2/` |
| Narração VoxCPM2, voz "produto" | Versão final (6:19), conferida pelo autor e publicada em `docs/ModelRadar.mp4` e no YouTube |
| Legendas | Arquivos externos prontos. Nada foi gravado na imagem nem enviado ao HeyGen |
| PPTX | Não solicitado |
