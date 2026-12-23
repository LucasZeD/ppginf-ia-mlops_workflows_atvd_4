# Pitch v3 narrado · VoxCPM2, voz "produto"

Lucas Zegrine Duarte · lucas.zegrine@gmail.com · PUC Minas

Narração sintética local (VoxCPM2 2.0.3, GPU), com a voz "produto" aprovada na audição: barítono brasileiro, tom de apresentação de produto. O vídeo mudo e o roteiro são os da v3 aprovada. Nada foi enviado para serviços externos.

| Arquivo | Conteúdo |
|---|---|
| `video_pitch_narrado_voxcpm2.mp4` (fora do Git, cópia final em `docs/ModelRadar.mp4`) | 6:19 (379,0 s), H.264 1280×720 30 fps + AAC 48 kHz mono, −18,2 LUFS, sem quadros pretos |
| `video_pitch_narrado_voxcpm2.srt` | 101 legendas sincronizadas com a voz, com até 46 caracteres por linha e o texto aprovado |
| `timing_voxcpm2.json` | Relatório por fala: velocidade do vídeo (0,89× a 1,22×), semelhança no Whisper, cobertura e ganho |
| `pronuncia_voxcpm.json` | Ajustes de pronúncia. Mudam só a fala; a legenda mantém o texto aprovado |

## Verificação

- As 73 falas foram transcritas pelo Whisper small local, todas com semelhança ≥ 0,82 (mínimo exigido pela skill).
- Ajustes de pronúncia:
  - "ModelRadar" foi escrito como "Môdel Rêidar" (falas 3 e 11). Sem isso, a voz dizia algo como "modo honradar".
  - "Qwen" foi escrito como "Kuen".
  - O erro 503 foi escrito como "quinhentos e três". Com algarismos, a voz dizia "cinto três".
  - Números foram mantidos em algarismos nas falas 16, 56 e 59, para a comparação com o Whisper.
- Avisos que não bloqueiam a montagem:
  - Cobertura < 0,75 nas falas 16, 46, 48, 49 e 59, porque o Whisper escreve os números em algarismos e a legenda os traz por extenso.
  - Legendas acima de 22 caracteres por segundo nas falas 9, 80 e 84, porque a voz fala depressa nesses trechos.
- A sonoridade de saída (−21,5 LUFS) recebeu um ganho único de +3,5 dB com limitador em −1 dBFS. O vídeo foi copiado sem reprocessamento.
- Vídeo inteiro conferido pelo autor em 22/12/2026. Uma boa semelhança no Whisper não garante naturalidade. Atenção especial à fala 59 ("suíte", que o Whisper ouviu como "Switch") e à fala 85 ("lidera em curtidas").

## Como refazer

Os arquivos de trabalho ficam em `.work/narracao/voxcpm_produto` (fora do Git). O script `.work/narracao/rodar_voxcpm.sh` refaz a síntese e o alinhamento. Só as falas cujo texto ou ajuste mudou são sintetizadas de novo. Depois, rode `dublagem.py render`.
